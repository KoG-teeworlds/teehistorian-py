"""Size and volume statistics of teehistorian files.

Answers "how big is a recording per player and hour" and "how long does it take to read one"
without interpreting what the players did. Read-only: the file is parsed, never written.

Command line::

    python -m teehistorian_py.stats recording.teehistorian [more files ...] [--json]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from . import Teehistorian

DEFAULT_TICK_RATE = 50
BATCH = 4096
_PLAYER_CHUNKS = frozenset({"PlayerNew", "PlayerDiff", "PlayerOld"})


@dataclass
class Stats:
    """What one file holds and how long it took to read."""

    path: str
    file_bytes: int
    tick_rate: int
    chunks: int = 0
    by_type: Dict[str, int] = field(default_factory=dict)
    ticks: int = 0
    players: int = 0
    player_ticks: int = 0
    parse_seconds: float = 0.0

    @property
    def duration_seconds(self) -> float:
        """Length of the recording in game time."""
        return self.ticks / self.tick_rate

    @property
    def player_hours(self) -> float:
        """Connected player time, summed over players, in hours (Join until Drop or the end)."""
        return self.player_ticks / self.tick_rate / 3600

    @property
    def bytes_per_player_hour(self) -> Optional[float]:
        hours = self.player_hours
        return self.file_bytes / hours if hours > 0 else None

    @property
    def bytes_per_hour(self) -> Optional[float]:
        hours = self.duration_seconds / 3600
        return self.file_bytes / hours if hours > 0 else None

    @property
    def chunks_per_second(self) -> Optional[float]:
        """Parse speed, including the Python loop that counts the chunks."""
        return self.chunks / self.parse_seconds if self.parse_seconds > 0 else None

    def to_dict(self) -> Dict[str, object]:
        data: Dict[str, object] = asdict(self)
        data["duration_seconds"] = self.duration_seconds
        data["player_hours"] = self.player_hours
        data["bytes_per_player_hour"] = self.bytes_per_player_hour
        data["bytes_per_hour"] = self.bytes_per_hour
        data["chunks_per_second"] = self.chunks_per_second
        return data


def _name(chunk: object) -> str:
    """The chunk class name without the ``Py`` prefix the extension gives its classes."""
    name = type(chunk).__name__
    return name[2:] if name.startswith("Py") and len(name) > 2 else name


def summarize(path: str | Path, tick_rate: int = DEFAULT_TICK_RATE) -> Stats:
    """Read a teehistorian file once and count what is in it.

    The recording is a sequence of ticks. A ``TickSkip`` moves to tick ``last + dt + 1``. A tick whose player
    records start with a client id that is not above the highest one of the tick before has no ``TickSkip``
    of its own (the server leaves it out): it is the next tick. A player counts from its ``Join`` to its
    ``Drop``, or to the last tick when the file ends first.
    """
    if tick_rate <= 0:
        raise ValueError("tick_rate must be positive")
    file = Path(path)
    data = file.read_bytes()
    stats = Stats(path=str(file), file_bytes=len(data), tick_rate=tick_rate)
    counts: Counter[str] = Counter()
    joined: Dict[int, int] = {}
    tick = 0
    first: Optional[int] = None
    highest = -1
    start = time.perf_counter()
    parser = Teehistorian(data)
    while True:
        batch = parser.next_batch(BATCH)
        if not batch:
            break
        for chunk in batch:
            name = _name(chunk)
            counts[name] += 1
            if name == "TickSkip":
                tick += chunk.dt + 1
                highest = -1
                if first is None:
                    first = tick
            elif name in _PLAYER_CHUNKS:
                if first is None:
                    first = tick
                if chunk.client_id <= highest:
                    tick += 1
                    highest = -1
                highest = chunk.client_id
            elif name == "Join" or name == "JoinVer6":
                if chunk.client_id not in joined:
                    joined[chunk.client_id] = tick
                    stats.players += 1
            elif name == "Drop":
                began = joined.pop(chunk.client_id, None)
                if began is not None:
                    stats.player_ticks += tick - began
    stats.parse_seconds = time.perf_counter() - start
    for began in joined.values():
        stats.player_ticks += tick - began
    stats.chunks = sum(counts.values())
    stats.by_type = dict(counts.most_common())
    stats.ticks = tick - first + 1 if first is not None else 0
    return stats


def _number(value: Optional[float], unit: str = "") -> str:
    return "n/a" if value is None else "{:,.0f}{}".format(value, unit)


def format_report(stats: Stats) -> str:
    lines = [
        stats.path,
        "  size            {:,} bytes".format(stats.file_bytes),
        "  game time       {:.1f} s ({:,} ticks at {} per second)".format(
            stats.duration_seconds, stats.ticks, stats.tick_rate
        ),
        "  players         {} joined, {:.3f} connected player hours".format(
            stats.players, stats.player_hours
        ),
        "  per hour        {} bytes per server hour, {} bytes per player hour".format(
            _number(stats.bytes_per_hour), _number(stats.bytes_per_player_hour)
        ),
        "  read            {:,} chunks in {:.3f} s ({} chunks per second)".format(
            stats.chunks, stats.parse_seconds, _number(stats.chunks_per_second)
        ),
        "  chunks by type",
    ]
    for name, count in stats.by_type.items():
        lines.append("    {:<22}{:>12,}".format(name, count))
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m teehistorian_py.stats",
        description="Size and volume statistics of teehistorian files.",
    )
    parser.add_argument("files", nargs="+", type=Path, help="teehistorian files")
    parser.add_argument(
        "--tick-rate", type=int, default=DEFAULT_TICK_RATE, help="ticks per second (default 50)"
    )
    parser.add_argument(
        "--json", action="store_true", help="one JSON object per file instead of the report"
    )
    args = parser.parse_args(argv)
    results: List[Stats] = []
    for file in args.files:
        results.append(summarize(file, args.tick_rate))
    for stats in results:
        print(json.dumps(stats.to_dict()) if args.json else format_report(stats))
    return 0


if __name__ == "__main__":
    sys.exit(main())
