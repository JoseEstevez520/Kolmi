"""Experimental: turn a `plan_educational_video` result into a narrated MP4.

plan.json -> one Edge TTS clip per scene (measured with ffprobe, sentence timings kept)
          -> HyperFrames composition (adapter.compile_plan) -> lint -> render.
Not a Kolmi action: it needs network (TTS, GSAP CDN), a browser and FFmpeg, and runs for a while.
"""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import edge_tts

sys.path.insert(0, str(Path(__file__).parent))
from adapter import compile_plan  # noqa: E402

VOICE = 'es-ES-AlvaroNeural'
TICKS = 10_000_000  # Edge TTS offsets are in 100 ns units


async def speak(text: str, path: Path) -> list[float]:
    cues = []
    with path.open('wb') as out:
        async for chunk in edge_tts.Communicate(text, VOICE, boundary='SentenceBoundary').stream():
            if chunk['type'] == 'audio':
                out.write(chunk['data'])
            elif chunk['type'] == 'SentenceBoundary':
                cues.append(chunk['offset'] / TICKS)
    return cues


def measure(path: Path) -> float:
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                         check=True, capture_output=True, text=True).stdout
    return float(out)


def main(plan_path: str, out_dir: str) -> None:
    plan = json.loads(Path(plan_path).read_text(encoding='utf-8'))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    scenes = []
    for i, scene in enumerate(plan['scenes']):
        cues = asyncio.run(speak(scene['narration'], out / f'voice{i}.mp3'))
        duration = measure(out / f'voice{i}.mp3')
        print(f'scene {i}: {duration:.2f}s, sentence cues {[round(c, 2) for c in cues]}')
        scenes.append({'visual': scene['visual'], 'duration': duration, 'cues': cues})
    (out / 'index.html').write_text(compile_plan(scenes), encoding='utf-8')
    print(f'composition: {sum(s["duration"] for s in scenes):.2f}s')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python pipeline.py plan.json output_dir')
    main(*sys.argv[1:])
