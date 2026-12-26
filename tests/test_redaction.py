"""Redaction: what changes, what must not, and that the raw file is never touched."""

from __future__ import annotations

import hashlib
import json
import os
import random
import stat
from pathlib import Path
from typing import Any

import pytest
import teehistorian_py as th
from redaction_fixtures import SECRET, build, random_chunks, sample_chunks
from teehistorian_py.redaction import (
    Policy,
    PolicyError,
    RedactionError,
    load_policy,
    policy_from_dict,
    redact,
    redact_file,
    verify,
)
from teehistorian_py.redaction.engine import pack_int, pack_say, unpack_int, unpack_say

POLICIES = Path(__file__).resolve().parent.parent / "policies"


def document(**changes: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "schema": 1,
        "id": "test",
        "version": 1,
        "description": "test policy",
        "chat": "redact",
        "whisper": "redact",
        "commands": {"default": "redact"},
    }
    base.update(changes)
    return base


@pytest.fixture
def shared() -> Policy:
    return load_policy(POLICIES / "shared.json")


@pytest.fixture
def keep_all() -> Policy:
    return policy_from_dict(document(chat="keep", whisper="keep", commands={"default": "keep"}))


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class TestCodec:
    def test_integers_round_trip(self) -> None:
        rng = random.Random(1)
        for value in [0, 1, -1, 63, 64, -64, -65, 2**31 - 1, -(2**31)] + [
            rng.randrange(-(2**31), 2**31) for _ in range(500)
        ]:
            packed = pack_int(value)
            assert unpack_int(packed, 0) == (value, len(packed))

    def test_say_round_trip_and_other_messages(self) -> None:
        assert unpack_say(pack_say(1, "hi ä")) == (1, "hi ä")
        assert unpack_say(pack_int(18 << 1)) is None
        with pytest.raises(ValueError):
            unpack_say(pack_int(17 << 1) + pack_int(0) + b"no terminator")


class TestPolicy:
    def test_shipped_policy_loads(self, shared: Policy) -> None:
        assert (shared.id, shared.version) == ("shared", 1)
        assert len(shared.sha256) == 64

    def test_hash_ignores_key_order(self) -> None:
        a = policy_from_dict(document())
        b = policy_from_dict(dict(reversed(list(document().items()))))
        assert a.sha256 == b.sha256

    @pytest.mark.parametrize(
        "bad",
        [
            {"extra": 1},
            {"schema": 2},
            {"chat": "maybe"},
            {"version": 0},
            {"version": True},
            {"id": "has space"},
            {"description": " "},
            {"commands": {}},
            {"commands": {"default": "keep", "keep": ["a"], "redact": ["A"]}},
            {"commands": {"default": "keep", "what": []}},
        ],
    )
    def test_invalid_policies_are_rejected(self, bad: dict[str, Any]) -> None:
        with pytest.raises(PolicyError):
            policy_from_dict(document(**bad))

    def test_missing_key_and_non_object(self) -> None:
        doc = document()
        del doc["chat"]
        with pytest.raises(PolicyError):
            policy_from_dict(doc)
        with pytest.raises(PolicyError):
            policy_from_dict([])

    def test_bad_json_file(self, tmp_path: Path) -> None:
        path = tmp_path / "p.json"
        path.write_text("{nope")
        with pytest.raises(PolicyError):
            load_policy(path)


class TestRedact:
    def test_keep_everything_is_byte_identical(self, keep_all: Policy) -> None:
        data = build(sample_chunks())
        result = redact(data, keep_all)
        assert result.data == data
        assert result.manifest["redacted"] == {}
        assert result.manifest["chunks"]["changed"] == 0

    def test_sensitive_payloads_are_replaced(self, shared: Policy) -> None:
        data = build(sample_chunks())
        result = redact(data, shared)
        assert SECRET.encode() not in result.data
        assert b"gg everyone" not in result.data
        assert result.manifest["redacted"] == {"chat": 2, "command_args": 2, "whisper": 2}
        assert result.manifest["rules"] == {
            "chat": 2,
            "command:login": 2,
            "whisper-command": 2,
        }
        assert result.manifest["verified"] is True

    def test_exactly_the_sensitive_chunks_change(self, shared: Policy) -> None:
        before = list(th.Teehistorian(build(sample_chunks())))
        after = list(th.Teehistorian(redact(build(sample_chunks()), shared).data))
        changed = [i for i, (a, b) in enumerate(zip(before, after)) if a.to_dict() != b.to_dict()]
        assert changed == [9, 10, 11, 12, 15, 16]
        assert after[9].msg == pack_say(0, "[redacted:chat]")
        assert unpack_say(after[10].msg) == (1, "[redacted:chat]")
        assert unpack_say(after[11].msg) == (0, "/login [redacted:command_args]")
        assert unpack_say(after[12].msg) == (0, "/w [redacted:whisper]")
        assert after[15].args == ["[redacted:command_args]"]
        assert after[16].args == ["[redacted:whisper]"] * 2
        assert (after[16].client_id, after[16].flags, after[16].cmd) == (1, 1, "w")

    def test_header_is_carried_verbatim(self, shared: Policy) -> None:
        data = build(sample_chunks(), {"map_name": "m", "comment": "c", "zzz": "last", "aaa": "x"})
        result = redact(data, shared)
        end = data.index(b"\0", 16) + 1
        assert result.data[:end] == data[:end]

    def test_command_overrides(self) -> None:
        policy = policy_from_dict(
            document(commands={"default": "redact", "keep": ["rank", "KILL"]})
        )
        out = list(th.Teehistorian(redact(build(sample_chunks()), policy).data))
        assert unpack_say(out[13].msg) == (0, "/rank")
        assert unpack_say(out[11].msg) == (0, "/login [redacted:command_args]")

    def test_commands_kept_but_chat_redacted(self) -> None:
        policy = policy_from_dict(document(whisper="keep", commands={"default": "keep"}))
        text = redact(build(sample_chunks()), policy).data
        assert b"gg everyone" not in text
        assert SECRET.encode() in text

    def test_malformed_say_fails_closed(self, shared: Policy) -> None:
        bad = pack_int(17 << 1) + pack_int(0) + SECRET.encode()
        data = build([th.Join(0), th.NetMessage(0, bad), th.Eos()])
        result = redact(data, shared)
        assert SECRET.encode() not in result.data
        assert result.manifest["malformed"] == 1

    def test_idempotent(self, shared: Policy) -> None:
        once = redact(build(sample_chunks()), shared).data
        assert redact(once, shared).data == once

    def test_deterministic(self, shared: Policy) -> None:
        data = build(sample_chunks())
        first, second = redact(data, shared), redact(data, shared)
        assert first.data == second.data and first.manifest == second.manifest

    def test_not_a_recording(self, shared: Policy) -> None:
        with pytest.raises(th.TeehistorianError):
            redact(b"invalid data", shared)

    def test_verify_catches_a_changed_input(self, shared: Policy) -> None:
        data = build(sample_chunks())
        tampered = build([c for c in sample_chunks() if not isinstance(c, th.InputNew)])
        with pytest.raises(RedactionError):
            verify(data, tampered, shared)

    def test_verify_catches_a_text_without_placeholder(self, shared: Policy) -> None:
        chunks = sample_chunks()
        data = build(chunks)
        chunks[9] = th.NetMessage(0, pack_say(0, "something else"))
        with pytest.raises(RedactionError):
            verify(data, build(chunks), shared)


class TestFiles:
    def test_raw_file_is_never_modified(self, tmp_path: Path, shared: Policy) -> None:
        raw = tmp_path / "raw" / "a.teehistorian"
        raw.parent.mkdir()
        raw.write_bytes(build(sample_chunks()))
        raw.chmod(0o444)
        raw.parent.chmod(0o555)
        before = (raw.read_bytes(), raw.stat().st_mtime_ns, stat.S_IMODE(raw.stat().st_mode))
        try:
            manifest = redact_file(raw, tmp_path / "a.shared.teehistorian", shared)
        finally:
            raw.parent.chmod(0o755)
        assert (
            raw.read_bytes(),
            raw.stat().st_mtime_ns,
            stat.S_IMODE(raw.stat().st_mode),
        ) == before
        assert manifest["input"]["sha256"] == sha(before[0])
        out = (tmp_path / "a.shared.teehistorian").read_bytes()
        assert manifest["output"]["sha256"] == sha(out)
        side = json.loads((tmp_path / "a.shared.teehistorian.redaction.json").read_text())
        assert side == manifest
        assert side["policy"]["id"] == "shared" and side["input"]["name"] == "a.teehistorian"
        assert sorted(p.name for p in tmp_path.iterdir() if p.is_file()) == [
            "a.shared.teehistorian",
            "a.shared.teehistorian.redaction.json",
        ]

    def test_never_overwrites(self, tmp_path: Path, shared: Policy) -> None:
        raw = tmp_path / "a.teehistorian"
        raw.write_bytes(build(sample_chunks()))
        existing = tmp_path / "out.teehistorian"
        existing.write_bytes(b"keep me")
        with pytest.raises(RedactionError):
            redact_file(raw, existing, shared)
        assert existing.read_bytes() == b"keep me"
        with pytest.raises(RedactionError):
            redact_file(raw, raw, shared)
        link = tmp_path / "link.teehistorian"
        os.symlink(raw, link)
        with pytest.raises(RedactionError):
            redact_file(raw, tmp_path / "x", shared, manifest_path=link)

    def test_failure_leaves_nothing_behind(self, tmp_path: Path, shared: Policy) -> None:
        raw = tmp_path / "bad.teehistorian"
        raw.write_bytes(b"invalid data")
        with pytest.raises(th.TeehistorianError):
            redact_file(raw, tmp_path / "out.teehistorian", shared)
        assert [p.name for p in tmp_path.iterdir()] == ["bad.teehistorian"]


class TestProperties:
    @pytest.mark.parametrize("seed", range(40))
    def test_random_recordings(self, seed: int, shared: Policy, keep_all: Policy) -> None:
        rng = random.Random(seed)
        chunks = random_chunks(rng, rng.randrange(1, 80))
        data = build(chunks)
        assert redact(data, keep_all).data == data
        out = redact(data, shared).data
        assert b"SECRET" not in out
        before, after = list(th.Teehistorian(data)), list(th.Teehistorian(out))
        assert len(before) == len(after)
        for a, b in zip(before, after):
            if a.to_dict() != b.to_dict():
                assert isinstance(a, (th.NetMessage, th.ConsoleCommand))
                assert a.client_id == b.client_id
            else:
                assert a.write_to_buffer() == b.write_to_buffer()
        assert redact(out, shared).data == out
