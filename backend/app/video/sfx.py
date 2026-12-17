"""Light sound effects, synthesised with FFmpeg: no third-party audio, so nothing to license.

Three sounds, placed from what changes between beats (the stage reports which one belongs to each
beat): `tick` (a piece appears or a line is lit), `swap` (the code screen changes), `ok` (a result
that closes a screen). They sit in the pauses where they can and are pushed down while the voice
speaks (see audio.mix). Modelled on the effects of a reference series of study videos; the
expressions are theirs in spirit (sines and noise with envelopes) and written here from scratch.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

# [expression, duration s, gain dB, offset s]. tick: from the beat's start; swap: ends at the cut
# (sounds in the silence before it); ok: after the last word of the beat, in its pause.
SOUNDS = {
    "tick": ["(sin(2*PI*1650*t)+0.35*sin(2*PI*3300*t)+0.2*sin(2*PI*940*t))*exp(-t*75)*min(1,t/0.0015)", 0.09, -27, 0.0],
    "swap": ["(random(0)*2-1)*pow(min(t/0.26,1),2.2)*min(1,(0.34-t)/0.08)", 0.34, -29, -0.34],
    "ok": ["(sin(2*PI*1318.5*t)*exp(-t*14)+ if(gte(t,0.075),0.85*sin(2*PI*1975.5*(t-0.075))*exp(-(t-0.075)*11),0))*min(1,t/0.003)*min(1,(0.5-t)/0.05)", 0.5, -26, 0.06],
}
FILTER = {"swap": "highpass=f=700,lowpass=f=3800,", "tick": "", "ok": ""}


def load(ffmpeg: str, rate: int, tmp: Path) -> dict[str, bytes]:
    """Each effect as mono s16le PCM."""
    tmp.mkdir(parents=True, exist_ok=True)
    out: dict[str, bytes] = {}
    for name, (expr, dur, db, _) in SOUNDS.items():
        raw = tmp / f"sfx-{name}-{rate}.raw"
        subprocess.run(
            [ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc=exprs='{expr}':s={rate}:d={dur}",
             "-af", f"{FILTER[name]}volume={db}dB,afade=t=out:st={dur - 0.01}:d=0.01", "-f", "s16le", "-ac", "1", str(raw)],
            check=True, capture_output=True,
        )
        out[name] = raw.read_bytes()
    return out


def track(events: list[str | None], voice_starts: list[float], voice_lengths: list[float], pcm: dict[str, bytes], rate: int, samples: int) -> bytes:
    """A mono s16le track of `samples` samples with each beat's effect placed where it belongs."""
    import array

    out = array.array("h", [0]) * samples
    for i, kind in enumerate(events):
        if not kind or kind not in pcm:
            continue
        src = array.array("h")
        src.frombytes(pcm[kind])
        at = voice_starts[i] + voice_lengths[i] if kind == "ok" else voice_starts[i]
        start = round((at + SOUNDS[kind][3]) * rate)
        for j, v in enumerate(src):
            n = start + j
            if 0 <= n < samples:
                out[n] = max(-32768, min(32767, out[n] + v))
    return out.tobytes()
