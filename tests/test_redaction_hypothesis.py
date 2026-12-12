"""Property tests with hypothesis (skipped where it is not installed)."""

from __future__ import annotations

from typing import Any

import pytest
import teehistorian_py as th
from redaction_fixtures import build
from teehistorian_py.redaction import policy_from_dict, redact
from teehistorian_py.redaction.engine import pack_int, pack_say, unpack_int

hypothesis = pytest.importorskip("hypothesis")
st = pytest.importorskip("hypothesis.strategies")

POLICY = policy_from_dict(
    {
        "schema": 1,
        "id": "test",
        "version": 1,
        "description": "test policy",
        "chat": "redact",
        "whisper": "redact",
        "commands": {"default": "redact"},
    }
)


@hypothesis.given(
    st.lists(
        st.tuples(st.integers(0, 3), st.integers(0, 1), st.text(max_size=40)),
        max_size=30,
    )
)
@hypothesis.settings(max_examples=200, deadline=None)
def test_any_chat_text_survives_the_round_trip(items: Any) -> None:
    policy = POLICY
    chunks = [th.NetMessage(c, pack_say(t, text.replace("\0", ""))) for c, t, text in items]
    data = build([th.Join(0)] + chunks + [th.Eos()])
    out = redact(data, policy)
    assert redact(out.data, policy).data == out.data
    assert len(list(th.Teehistorian(out.data))) == len(chunks) + 2


@hypothesis.given(st.integers(-(2**31), 2**31 - 1))
def test_integer_codec(value: int) -> None:
    packed = pack_int(value)
    assert unpack_int(packed, 0) == (value, len(packed))
