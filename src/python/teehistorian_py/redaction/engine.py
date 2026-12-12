"""``redact(data, policy)``: a derived copy of a recording, never an edit of it.

Only the payloads of chat lines and console commands are replaced. Every other
chunk is carried over byte for byte; the run fails if it cannot prove that.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import teehistorian_py as th

from .policy import Mode, Policy, Redact

MANIFEST_SCHEMA = 1
NETMSGTYPE_CL_SAY = 17
CL_SAY_ID = NETMSGTYPE_CL_SAY << 1
WHISPER_COMMANDS = frozenset({"w", "whisper", "c", "converse"})
_UUID_BYTES = 16


class RedactionError(Exception):
    """The derived copy could not be made or could not be verified."""


def pack_int(value: int) -> bytes:
    """Teeworlds variable-length integer."""
    sign = value < 0
    if sign:
        value = ~value
    first = (value & 0x3F) | (0x40 if sign else 0)
    value >>= 6
    out = bytearray()
    if value:
        first |= 0x80
    out.append(first)
    while value:
        byte = value & 0x7F
        value >>= 7
        if value:
            byte |= 0x80
        out.append(byte)
    return bytes(out)


def unpack_int(buffer: bytes, position: int) -> tuple[int, int]:
    """Return (value, next position); raise ValueError on a truncated or overlong integer."""
    if position >= len(buffer):
        raise ValueError("truncated integer")
    byte = buffer[position]
    position += 1
    sign = (byte >> 6) & 1
    value = byte & 0x3F
    shift = 6
    while byte & 0x80:
        if position >= len(buffer) or shift > 27:
            raise ValueError("bad integer")
        byte = buffer[position]
        position += 1
        value |= (byte & 0x7F) << shift
        shift += 7
    return (~value if sign else value), position


def pack_say(team: int, text: str) -> bytes:
    return pack_int(CL_SAY_ID) + pack_int(team) + text.encode("utf-8") + b"\0"


def unpack_say(message: bytes) -> tuple[int, str] | None:
    """The (team, text) of a ``Cl_Say`` message, None for any other message.

    Raises ValueError when it is a ``Cl_Say`` that does not parse cleanly.
    """
    try:
        message_id, position = unpack_int(message, 0)
    except ValueError:
        return None
    if message_id != CL_SAY_ID:
        return None
    team, position = unpack_int(message, position)
    end = message.find(b"\0", position)
    if end != len(message) - 1:
        raise ValueError("Cl_Say does not end with its text")
    return team, message[position:end].decode("utf-8")


@dataclass
class Counts:
    """What was replaced, for the sidecar manifest."""

    by_class: dict[str, int] = field(default_factory=dict)
    by_rule: dict[str, int] = field(default_factory=dict)
    malformed: int = 0

    def add(self, kind: Redact, rule: str) -> None:
        self.by_class[kind.value] = self.by_class.get(kind.value, 0) + 1
        self.by_rule[rule] = self.by_rule.get(rule, 0) + 1


@dataclass(frozen=True)
class Redacted:
    data: bytes
    manifest: dict[str, Any]


def _chat_decision(text: str, policy: Policy) -> tuple[Redact, str, str] | None:
    """(class, rule, replacement text) when the line is to be replaced."""
    if text.startswith("/"):
        parts = text.split(None, 1)
        word = parts[0] if parts else "/"
        name = word[1:].lower()
        if len(parts) < 2:
            return None
        if name in WHISPER_COMMANDS:
            if policy.whisper is Mode.REDACT:
                return Redact.WHISPER, "whisper-command", word + " " + Redact.WHISPER.placeholder
            return None
        if policy.command_mode(name) is Mode.REDACT:
            return (
                Redact.COMMAND_ARGS,
                "command:" + name,
                word + " " + Redact.COMMAND_ARGS.placeholder,
            )
        return None
    if policy.chat is Mode.REDACT:
        return Redact.CHAT, "chat", Redact.CHAT.placeholder
    return None


def _redact_message(chunk: Any, policy: Policy, counts: Counts) -> Any | None:
    try:
        said = unpack_say(bytes(chunk.msg))
    except ValueError:
        counts.malformed += 1
        counts.add(Redact.CHAT, "malformed")
        return th.NetMessage(chunk.client_id, pack_say(0, Redact.CHAT.placeholder))
    if said is None:
        return None
    team, text = said
    decision = _chat_decision(text, policy)
    if decision is None:
        return None
    kind, rule, replacement = decision
    counts.add(kind, rule)
    return th.NetMessage(chunk.client_id, pack_say(team, replacement))


def _redact_command(chunk: Any, policy: Policy, counts: Counts) -> Any | None:
    args = list(chunk.args)
    if not args:
        return None
    name = str(chunk.cmd).lower()
    if name in WHISPER_COMMANDS:
        if policy.whisper is not Mode.REDACT:
            return None
        kind, rule = Redact.WHISPER, "whisper-command"
    else:
        if policy.command_mode(name) is not Mode.REDACT:
            return None
        kind, rule = Redact.COMMAND_ARGS, "command:" + name
    counts.add(kind, rule)
    return th.ConsoleCommand(
        chunk.client_id, chunk.flags, chunk.cmd, [kind.placeholder] * len(args)
    )


def _redact_chunk(chunk: Any, policy: Policy, counts: Counts) -> Any | None:
    if isinstance(chunk, th.NetMessage):
        return _redact_message(chunk, policy, counts)
    if isinstance(chunk, th.ConsoleCommand):
        return _redact_command(chunk, policy, counts)
    return None


def _split_prefix(data: bytes) -> int:
    """The length of the UUID and header, copied verbatim into the derived copy."""
    parser = th.Teehistorian(data)
    header = bytes(parser.header())
    end = _UUID_BYTES + len(header)
    if data[_UUID_BYTES:end] != header or data[end : end + 1] != b"\0":
        raise RedactionError("the header is not stored the way the parser reports it")
    return end + 1


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def redact(data: bytes, policy: Policy) -> Redacted:
    """A redacted copy of ``data`` and the manifest that describes it. ``data`` is never modified."""
    prefix_end = _split_prefix(data)
    counts = Counts()
    original: list[bytes] = []
    derived: list[bytes] = []
    changed = 0
    for chunk in th.Teehistorian(data):
        encoded = bytes(chunk.write_to_buffer())
        original.append(encoded)
        replacement = _redact_chunk(chunk, policy, counts)
        if replacement is None:
            derived.append(encoded)
        else:
            changed += 1
            derived.append(bytes(replacement.write_to_buffer()))

    body = b"".join(original)
    tail = data[prefix_end:]
    if not tail.startswith(body):
        raise RedactionError("the stream does not re-encode to itself; refusing to guess")
    trailing = tail[len(body) :]
    output = data[:prefix_end] + b"".join(derived) + trailing

    manifest: dict[str, Any] = {
        "schema": MANIFEST_SCHEMA,
        "tool": "teehistorian-py " + th.__version__,
        "policy": policy.summary(),
        "input": {"sha256": _sha256(data), "bytes": len(data)},
        "output": {"sha256": _sha256(output), "bytes": len(output)},
        "chunks": {"total": len(original), "changed": changed},
        "trailing_bytes": len(trailing),
        "redacted": dict(sorted(counts.by_class.items())),
        "rules": dict(sorted(counts.by_rule.items())),
        "malformed": counts.malformed,
        "verified": False,
    }
    verify(data, output, policy)
    manifest["verified"] = True
    return Redacted(output, manifest)


def verify(original: bytes, derived: bytes, policy: Policy) -> None:
    """Re-parse both files and check that only the allowed payloads differ."""
    prefix_end = _split_prefix(original)
    if derived[:prefix_end] != original[:prefix_end]:
        raise RedactionError("the header differs")
    before = list(th.Teehistorian(original))
    after = list(th.Teehistorian(derived))
    if len(before) != len(after):
        raise RedactionError("the number of chunks differs")
    for index, (a, b) in enumerate(zip(before, after)):
        if type(a) is not type(b):
            raise RedactionError(f"chunk {index}: the type changed")
        if a.to_dict() == b.to_dict():
            continue
        if isinstance(a, th.NetMessage):
            _check_say(index, a, b)
        elif isinstance(a, th.ConsoleCommand):
            _check_command(index, a, b)
        else:
            raise RedactionError(f"chunk {index}: a {type(a).__name__} changed")


def _check_say(index: int, a: Any, b: Any) -> None:
    try:
        said_b = unpack_say(bytes(b.msg))
    except ValueError:
        said_b = None
    if a.client_id != b.client_id or said_b is None:
        raise RedactionError(f"chunk {index}: a message changed that is not a chat line")
    try:
        said_a = unpack_say(bytes(a.msg))
    except ValueError:
        said_a = None
    if said_a is not None and said_a[0] != said_b[0]:
        raise RedactionError(f"chunk {index}: the team of a chat line changed")
    if not any(said_b[1].endswith(kind.placeholder) for kind in Redact):
        raise RedactionError(f"chunk {index}: a chat line changed without a placeholder")


def _check_command(index: int, a: Any, b: Any) -> None:
    same = (a.client_id, a.flags, a.cmd) == (b.client_id, b.flags, b.cmd)
    if not same or len(a.args) != len(b.args):
        raise RedactionError(f"chunk {index}: the shape of a command changed")
    allowed = {Redact.WHISPER.placeholder, Redact.COMMAND_ARGS.placeholder}
    if any(arg not in allowed for arg in b.args):
        raise RedactionError(f"chunk {index}: a command argument changed without a placeholder")


def redact_file(
    source: str | os.PathLike[str],
    destination: str | os.PathLike[str],
    policy: Policy,
    manifest_path: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Write a redacted copy and its manifest; the source is opened read-only.

    Refuses to write over any existing file, and refuses when the destination is the source.
    """
    src, dst = Path(source), Path(destination)
    side = (
        Path(manifest_path)
        if manifest_path is not None
        else dst.with_name(dst.name + ".redaction.json")
    )
    for target in (dst, side):
        if target.exists() or target.is_symlink():
            raise RedactionError(f"{target} exists; nothing is overwritten")
    if dst.resolve() == src.resolve():
        raise RedactionError("the destination is the source")
    with open(src, "rb") as handle:
        data = handle.read()
    result = redact(data, policy)
    manifest = result.manifest
    manifest["input"]["name"] = src.name
    manifest["output"]["name"] = dst.name
    _create_new(dst, result.data)
    _create_new(side, (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
    return manifest


def _create_new(path: Path, data: bytes) -> None:
    """Write ``path`` completely or not at all, never over an existing file."""
    temporary = path.with_name(path.name + f".tmp{os.getpid()}")
    try:
        with open(temporary, "xb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
