"""Effects land on the picture: each one is placed from the beat's start, which is also when the stage starts to change."""

from __future__ import annotations

import array

from app.video import sfx

RATE = 48000


def _pcm(n: int) -> dict[str, bytes]:
    one = array.array("h", [1000] * n).tobytes()
    return {"tick": one, "swap": one, "ok": one}


def _onset(track: bytes) -> int:
    a = array.array("h")
    a.frombytes(track)
    return next(i for i, v in enumerate(a) if v)


def test_a_tick_starts_with_the_beat():
    out = sfx.track(["tick"], [2.0], [3.0], _pcm(100), RATE, RATE * 8)
    assert _onset(out) == round(2.0 * RATE)


def test_a_swap_ends_at_the_cut():
    n = round(0.34 * RATE)
    out = sfx.track(["swap"], [5.0], [3.0], _pcm(n), RATE, RATE * 8)
    assert _onset(out) + n == round(5.0 * RATE) or abs(_onset(out) + n - round(5.0 * RATE)) <= 1


def test_an_ok_comes_after_the_last_word():
    out = sfx.track(["ok"], [1.0], [2.5], _pcm(100), RATE, RATE * 8)
    assert abs(_onset(out) - round((3.5 + sfx.SOUNDS["ok"][3]) * RATE)) <= 1
