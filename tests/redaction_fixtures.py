"""Synthetic recordings for the redaction tests. Nothing here is real player data."""

from __future__ import annotations

import random
from typing import Any

import teehistorian_py as th
from teehistorian_py.redaction.engine import pack_int, pack_say

SECRET = "hunter2-SECRET"
OTHER_MESSAGE = pack_int(18 << 1) + pack_int(1)


def sample_chunks() -> list[Any]:
    return [
        th.Join(0),
        th.PlayerName(0, "Alice"),
        th.PlayerNew(0, 100, 200),
        th.Join(1),
        th.PlayerName(1, "Bob"),
        th.PlayerNew(1, 300, 400),
        th.TickSkip(4),
        th.InputNew(0, [1, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
        th.PlayerDiff(0, 3, -2),
        th.NetMessage(0, pack_say(0, "gg everyone")),
        th.NetMessage(1, pack_say(1, "team only, " + SECRET)),
        th.NetMessage(0, pack_say(0, "/login " + SECRET)),
        th.NetMessage(0, pack_say(0, '/w "Bob" ' + SECRET)),
        th.NetMessage(0, pack_say(0, "/rank")),
        th.NetMessage(0, OTHER_MESSAGE),
        th.ConsoleCommand(0, 1, "login", [SECRET]),
        th.ConsoleCommand(1, 1, "w", ["Alice", SECRET]),
        th.ConsoleCommand(1, 1, "kill", []),
        th.AuthLogin(0, 2, "alice-admin"),
        th.TickSkip(1),
        th.InputDiff(0, [0, 1, 0, 0, 0, 0, 0, 0, 0, 0]),
        th.Unknown("11111111-2222-3333-4444-555555555555", b"\x01\x02\x03"),
        th.Drop(1, "quit"),
        th.Eos(),
    ]


def build(chunks: list[Any], header: dict[str, str] | None = None) -> bytes:
    writer = th.TeehistorianWriter()
    for key, value in (header or {"comment": "fixture", "map_name": "test_map"}).items():
        writer.set_header(key, value)
    for chunk in chunks:
        writer.write(chunk)
    return writer.getvalue()


def random_chunks(rng: random.Random, count: int) -> list[Any]:
    chunks: list[Any] = [th.Join(0), th.PlayerName(0, "Zed")]
    words = ["gg", "hello", "/login", "/w", "/c", "/rank", "/Team", "/", "x y z", "ä ö ü", "/pause"]
    for _ in range(count):
        kind = rng.randrange(6)
        cid = rng.randrange(4)
        token = "SECRET" + f"{rng.getrandbits(32):08x}"
        if kind == 0:
            chunks.append(
                th.NetMessage(cid, pack_say(rng.randrange(2), rng.choice(words) + " " + token))
            )
        elif kind == 1:
            chunks.append(th.NetMessage(cid, pack_say(0, rng.choice(words))))
        elif kind == 2:
            name = rng.choice(["login", "w", "whisper", "C", "kill", "team", "auth_add"])
            chunks.append(
                th.ConsoleCommand(cid, rng.randrange(8), name, [token] * rng.randrange(3))
            )
        elif kind == 3:
            chunks.append(th.InputNew(cid, [rng.randrange(-5, 5) for _ in range(10)]))
        elif kind == 4:
            chunks.append(th.TickSkip(rng.randrange(1, 50)))
        else:
            chunks.append(
                th.NetMessage(
                    cid, pack_int(rng.randrange(1, 16) << 1) + bytes([rng.randrange(1, 128)])
                )
            )
    chunks.append(th.Eos())
    return chunks
