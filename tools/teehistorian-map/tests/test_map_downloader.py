"""Regression tests for saving downloaded maps."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from teehistorian_map import map_downloader


class FakeS3:
    def __init__(self) -> None:
        self.calls = 0

    def get_object(self, Bucket: str, Key: str) -> dict[str, Any]:
        self.calls += 1

        class Body:
            def read(self) -> bytes:
                return b"map-bytes"

        return {"Body": Body()}


@pytest.fixture
def s3(monkeypatch: pytest.MonkeyPatch) -> FakeS3:
    fake = FakeS3()
    monkeypatch.setattr(map_downloader, "_create_s3_client", lambda **_: fake)
    return fake


def download(header: dict[str, Any], out_dir: Path) -> Path | bytes:
    return map_downloader.download_map(
        header,
        save=True,
        output_dir=out_dir,
        endpoint="http://s3.invalid",
        access_key="a",
        secret_key="b",
        bucket="maps",
    )


def test_saves_under_output_dir(tmp_path: Path, s3: FakeS3) -> None:
    out = tmp_path / "out"
    path = download({"map_name": "Gores", "map_sha256": "ab"}, out)
    assert path == out / "Gores.map"
    assert path.read_bytes() == b"map-bytes"


@pytest.mark.parametrize(
    "name",
    ["../../evil", "..", ".", "", "/etc/evil", "a/b", "a\\b", "a\0b", None, 7],
)
def test_rejects_unsafe_map_names(tmp_path: Path, s3: FakeS3, name: object) -> None:
    out = tmp_path / "out"
    with pytest.raises(ValueError):
        download({"map_name": name, "map_sha256": "ab"}, out)
    assert s3.calls == 0
    assert not out.exists()
    assert list(tmp_path.iterdir()) == []


def test_unsafe_name_is_fine_when_not_saving(tmp_path: Path, s3: FakeS3) -> None:
    data = map_downloader.download_map(
        {"map_name": "../x", "map_sha256": "ab"},
        endpoint="http://s3.invalid",
        access_key="a",
        secret_key="b",
        bucket="maps",
    )
    assert data == b"map-bytes"
