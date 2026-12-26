"""Tests for teehistorian_py.stats: counts, ticks, player time and the command line."""

import json
from pathlib import Path

import pytest
import teehistorian_py as th
from teehistorian_py import stats


def write_file(path: Path) -> Path:
    """Player 0 is there from tick 5 to 51, player 1 from tick 6 to the end at tick 100.

    Ticks 6 and 7 have no TickSkip: their first player record has a client id that is not above the last one before.
    """
    with th.create(server_name="test") as writer:
        writer.write(th.TickSkip(4))  # tick 5
        writer.write(th.Join(0))
        writer.write(th.InputNew(0, bytes(40)))
        writer.write(th.PlayerDiff(0, 1, 1))
        writer.write(th.PlayerDiff(1, 1, 1))
        writer.write(th.PlayerDiff(0, 1, 1))  # tick 6
        writer.write(th.Join(1))
        writer.write(th.PlayerDiff(1, 1, 1))
        writer.write(th.PlayerDiff(0, 1, 1))  # tick 7
        writer.write(th.TickSkip(43))  # tick 51
        writer.write(th.Drop(0, "bye"))
        writer.write(th.TickSkip(48))  # tick 100
        writer.write(th.InputDiff(1, bytes(4)))
    writer.save(str(path))
    return path


def test_counts_ticks_and_player_time(tmp_path: Path) -> None:
    result = stats.summarize(write_file(tmp_path / "a.teehistorian"))
    assert result.ticks == 96
    assert result.players == 2
    assert result.player_ticks == (51 - 5) + (100 - 6)
    assert result.by_type["Join"] == 2
    assert result.by_type["TickSkip"] == 3
    assert result.by_type["PlayerDiff"] == 5
    assert result.by_type["InputNew"] == 1
    assert result.chunks == sum(result.by_type.values())


def test_rates(tmp_path: Path) -> None:
    result = stats.summarize(write_file(tmp_path / "a.teehistorian"), tick_rate=50)
    assert result.duration_seconds == pytest.approx(96 / 50)
    assert result.player_hours == pytest.approx(140 / 50 / 3600)
    assert result.bytes_per_player_hour == pytest.approx(result.file_bytes / result.player_hours)
    assert result.file_bytes == (tmp_path / "a.teehistorian").stat().st_size


def test_no_players_has_no_rate_per_player(tmp_path: Path) -> None:
    with th.create() as writer:
        writer.write(th.TickSkip(9))
    path = tmp_path / "empty.teehistorian"
    writer.save(str(path))
    result = stats.summarize(path)
    assert result.players == 0
    assert result.bytes_per_player_hour is None
    assert result.bytes_per_hour is not None


def test_rejects_a_zero_tick_rate(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        stats.summarize(write_file(tmp_path / "a.teehistorian"), tick_rate=0)


def test_rejects_a_file_that_is_not_teehistorian(tmp_path: Path) -> None:
    path = tmp_path / "junk.teehistorian"
    path.write_bytes(b"not a recording")
    with pytest.raises(th.TeehistorianError):
        stats.summarize(path)


def test_command_line_report_and_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = write_file(tmp_path / "a.teehistorian")
    assert stats.main([str(path)]) == 0
    report = capsys.readouterr().out
    assert "2 joined" in report
    assert "TickSkip" in report
    assert stats.main([str(path), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["players"] == 2
    assert data["ticks"] == 96
