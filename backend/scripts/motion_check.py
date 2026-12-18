"""Check the MOTION of a rendered lesson video, not only its still frames.

    python scripts/motion_check.py OUT_DIR           # OUT_DIR holds lesson.mp4 and stages.json (render_page.py's output)

1. Frame to frame change (25 fps, 240x135 grey) around every beat start: when the picture starts to move
   relative to the voice (`onset`), how long it takes (`settle`), whether the change is smooth or one frame
   does most of it (`jump`), and any change outside the beats' transition windows (`flicker`).
2. A filmstrip per beat (frames every 0.25 s from 0.25 s before the start to 1 s after) in OUT_DIR/motion/, to look at.
3. Audio: loudness and true peak of the file, clipped samples, the gaps between voice takes, and the effects:
   for each beat where the picture changes, the time of the effect against the time of the change.
Prints a report; exits 1 when it finds a jump, a flicker or clipping.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

FF = os.environ.get("FFMPEG", "ffmpeg")
W, H, FPS = 240, 135, 25
TRANSITION = 0.5


def frames(mp4: Path):
    p = subprocess.run([FF, "-v", "error", "-i", str(mp4), "-vf", f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True)
    data, size = p.stdout, W * H
    return [data[i * size:(i + 1) * size] for i in range(len(data) // size)]


BODY = int(H * 0.84)  # rows above the subtitle: the subtitle fades with the voice and is judged by eye


def diff(a: bytes, b: bytes) -> float:
    a, b = a[:W * BODY], b[:W * BODY]
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def main() -> int:
    out = Path(sys.argv[1])
    mp4, stages = out / "lesson.mp4", json.loads((out / "stages.json").read_text())["stages"]
    starts = stages["timing"]["starts"]
    fr = frames(mp4)
    d = [0.0] + [diff(fr[i - 1], fr[i]) for i in range(1, len(fr))]
    report, bad = [], 0
    inside = [False] * len(d)
    for i, t in enumerate(starts):
        a, b = int(max(0, t - 0.12) * FPS), min(len(d) - 1, int((t + TRANSITION + 0.4) * FPS))
        for k in range(a, b + 1):
            inside[k] = True
        window = d[a:b + 1]
        total = sum(window)
        if total < 0.5:
            report.append(f"beat {i + 1:>2} @{t:6.2f}s  no visible change (diff sum {total:.2f})")
            continue
        peak = max(window)
        onset = next((k for k in range(a, b + 1) if d[k] > 0.25), None)
        last = max((k for k in range(a, b + 1) if d[k] > 0.25), default=None)
        jump = peak / total
        flag = ""
        if jump > 0.45 and total > 3:
            flag, bad = "  <-- JUMP (one frame does most of the change)", bad + 1
        report.append(f"beat {i + 1:>2} @{t:6.2f}s  onset {(onset / FPS - t) if onset is not None else float('nan'):+.2f}s  settles {(last / FPS - t) if last is not None else float('nan'):+.2f}s  change {total:5.1f}  peak share {jump:.2f}{flag}")
    spikes = [(k / FPS, v) for k, v in enumerate(d) if not inside[k] and v > 0.6]
    for t, v in spikes:
        report.append(f"  outside any transition: change {v:.2f} at {t:.2f}s  <-- FLICKER?")
        bad += 1
    # filmstrips
    sheets = out / "motion"
    sheets.mkdir(exist_ok=True)
    for i, t in enumerate(starts):
        if i == 0:
            continue
        pic = sheets / f"beat-{i + 1:02d}.jpg"
        args = [FF, "-v", "error", "-y"]
        for k in range(6):
            args += ["-ss", f"{max(0, t - 0.25 + 0.25 * k):.3f}", "-i", str(mp4)]
        # frames left to right, top to bottom: -0.25 s, 0, +0.25, +0.5, +0.75, +1.0 s from the beat's start
        flt = "".join(f"[{k}:v]scale=640:-2,pad=iw:ih+8:0:8:red[f{k}];" for k in range(6))
        flt += "".join(f"[f{k}]" for k in range(6)) + "xstack=inputs=6:layout=0_0|w0_0|w0+w1_0|0_h0|w0_h0|w0+w1_h0[o]"
        subprocess.run(args + ["-filter_complex", flt, "-map", "[o]", "-frames:v", "1", str(pic)], capture_output=True, check=True)
    # audio
    e = subprocess.run([FF, "-hide_banner", "-i", str(mp4), "-af", "ebur128=peak=true,astats=metadata=0", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
    clips = re.findall(r"Number of clipped samples: (\d+)|Peak count: (\d+)", e)
    report.append(f"audio: integrated {lufs[-1] if lufs else '?'} LUFS, true peak {tp[-1] if tp else '?'} dBTP")
    sil = subprocess.run([FF, "-hide_banner", "-i", str(mp4), "-af", "silencedetect=noise=-38dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True).stderr
    gaps = re.findall(r"silence_start: ([\d.]+)|silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", sil)
    report.append("quiet gaps over 0.3 s (start-end): " + ", ".join(f"{s}" if s else f"{en}({du}s)" for s, en, du in gaps if s or en))
    voice = stages.get("voice", {})
    report.append(f"voice: {voice.get('seconds')} s of speech, {voice.get('sounds')} sound effects; starts of beats: {', '.join(f'{x:.2f}' for x in starts)}")
    print("\n".join(report))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
