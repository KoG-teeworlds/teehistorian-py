"""The ``teehistorian-py redact`` command."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import teehistorian_py as th
from redaction_fixtures import SECRET, build, sample_chunks
from teehistorian_py.cli import main

POLICY = Path(__file__).resolve().parent.parent / "policies" / "shared.json"


@pytest.fixture
def raw(tmp_path: Path) -> Path:
    path = tmp_path / "a.teehistorian"
    path.write_bytes(build(sample_chunks()))
    return path


def test_redact_writes_copy_and_manifest(
    raw: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = raw.read_bytes()
    out = tmp_path / "out.teehistorian"
    assert main(["redact", str(raw), str(out), "--policy", str(POLICY)]) == 0
    assert raw.read_bytes() == before
    assert SECRET.encode() not in out.read_bytes()
    assert len(list(th.Teehistorian(out.read_bytes()))) == len(list(th.Teehistorian(before)))
    manifest = json.loads((tmp_path / "out.teehistorian.redaction.json").read_text())
    assert manifest["verified"] is True and manifest["policy"]["id"] == "shared"
    assert "policy shared v1" in capsys.readouterr().out


def test_second_run_refuses_to_overwrite(
    raw: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out.teehistorian"
    assert main(["redact", str(raw), str(out), "--policy", str(POLICY)]) == 0
    first = out.read_bytes()
    assert main(["redact", str(raw), str(out), "--policy", str(POLICY)]) == 1
    assert out.read_bytes() == first
    assert "nothing is overwritten" in capsys.readouterr().err


def test_bad_policy_and_bad_input(raw: Path, tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{}")
    out = tmp_path / "out.teehistorian"
    assert main(["redact", str(raw), str(out), "--policy", str(bad)]) == 1
    junk = tmp_path / "junk.teehistorian"
    junk.write_bytes(b"invalid data")
    assert main(["redact", str(junk), str(out), "--policy", str(POLICY)]) == 1
    assert main(["redact", str(tmp_path / "missing"), str(out), "--policy", str(POLICY)]) == 1
    assert not out.exists()


def test_module_entry_point(raw: Path, tmp_path: Path) -> None:
    out = tmp_path / "m.teehistorian"
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "teehistorian_py",
            "redact",
            str(raw),
            str(out),
            "--policy",
            str(POLICY),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    assert out.exists()
