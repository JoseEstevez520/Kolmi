"""Experimental, offline OpenUI Lang to HyperFrames composition compiler.

This is deliberately not a Kolmi action: it does not generate narration or publish files.
"""
import html
import importlib.util
import math
import sys
from pathlib import Path

parser_path = Path(__file__).resolve().parents[2] / 'backend/app/agents/openui/__init__.py'
spec = importlib.util.spec_from_file_location('kolmi_openui', parser_path)
parser = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = parser
spec.loader.exec_module(parser)
Node, ParseError, parse = parser.Node, parser.ParseError, parser.parse


def render_parts(source: str) -> list[str]:
    root = parse(source)
    if len(root.args) != 1 or not isinstance(root.args[0], list):
        raise ValueError('Page requires one list of parts')
    parts = root.args[0]
    if not 1 <= len(parts) <= 8:
        raise ValueError('A scene needs one to eight parts')
    elements = []
    for part in parts:
        if not isinstance(part, Node) or part.name not in {'Title', 'Code', 'Array'} or len(part.args) != 1:
            raise ValueError('Expected Title, Code or Array with one argument')
        value = part.args[0]
        if part.name == 'Array':
            if not isinstance(value, list) or not 1 <= len(value) <= 12 or any(not isinstance(x, str) or len(x) > 80 for x in value):
                raise ValueError('Array requires one to twelve short strings')
            body = ''.join('<span>' + html.escape(x) + '</span>' for x in value)
            elements.append('<div class="array">' + body + '</div>')
        else:
            if not isinstance(value, str) or not value or len(value) > 500:
                raise ValueError('Title and Code require short strings')
            tag = 'h1' if part.name == 'Title' else 'pre'
            elements.append(f'<{tag}>' + html.escape(value) + f'</{tag}>')
    return elements


def compile_scene(source: str, audio_durations: list[float] | None = None) -> str:
    elements = render_parts(source)
    if audio_durations is not None:
        if len(audio_durations) != len(elements) or any(
            not math.isfinite(x) or x <= 0 or x > 120 for x in audio_durations
        ):
            raise ValueError('Each part needs a valid measured audio duration')
        starts = [sum(audio_durations[:i]) for i in range(len(elements))]
        duration = sum(audio_durations)
        content = '\n'.join(f'<div id="part{i}">{element}</div>' for i, element in enumerate(elements))
        audio = '\n'.join(
            f'<audio id="voice{i}" src="voice{i}.mp3" data-start="{start:.6f}" '
            f'data-duration="{length:.6f}" data-track-index="1"></audio>'
            for i, (start, length) in enumerate(zip(starts, audio_durations))
        )
        animation = ''.join(
            f"tl.from('#part{i}', {{opacity:0, duration:0.2}}, {start:.6f});"
            for i, start in enumerate(starts)
        )
    else:
        duration = 6
        content = '\n'.join(elements)
        audio = ''
        animation = ''
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box }} body {{ margin: 0 }}
[data-composition-id] {{ width: 1280px; height: 720px; padding: 75px 100px; background: #101c30; color: #eef4ff; font: 32px sans-serif; overflow: hidden }}
h1 {{ font-size: 55px }} pre {{ padding: 28px; background: #22324b; white-space: pre-wrap; font-size: 36px }}
.array {{ display: flex; gap: 12px; margin-bottom: 24px }} .array span {{ padding: 18px 30px; border: 2px solid #6be4bf; border-radius: 8px }}
</style><script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script></head><body>
<div data-composition-id="main" data-width="1280" data-height="720" data-start="0" data-duration="{duration:.6f}">{content}{audio}</div>
<script>window.__timelines = window.__timelines || {{}}; const tl = gsap.timeline({{paused:true}}); {animation} tl.to({{}}, {{duration:{duration:.6f}}}, 0); window.__timelines.main = tl;</script>
</body></html>'''


STYLE = """* { box-sizing: border-box } body { margin: 0 }
[data-composition-id] { width: 1280px; height: 720px; background: #101c30; color: #eef4ff; font: 32px sans-serif; overflow: hidden }
.scene { position: absolute; inset: 0; padding: 75px 100px; display: flex; flex-direction: column; gap: 24px }
h1 { font-size: 55px; margin: 0 } pre { margin: 0; padding: 28px; background: #22324b; white-space: pre-wrap; font-size: 36px }
.array { display: flex; gap: 12px } .array span { padding: 18px 30px; border: 2px solid #6be4bf; border-radius: 8px }"""


def compile_plan(scenes: list[dict]) -> str:
    """Compile a whole plan. Each scene is {"visual", "duration", "cues"}: `duration` is the
    measured length of its narration clip (`voice{i}.mp3` beside the output) and `cues` the
    start of each spoken sentence, used to reveal the scene's parts as they are talked about."""
    if not 1 <= len(scenes) <= 8:
        raise ValueError('A plan needs one to eight scenes')
    clips, audio, animation, start = [], [], [], 0.0
    for i, scene in enumerate(scenes):
        length = scene['duration']
        if not math.isfinite(length) or not 0 < length <= 120:
            raise ValueError('Each scene needs a valid measured audio duration')
        parts = render_parts(scene['visual'])
        cues = scene.get('cues') or []
        body = []
        for j, element in enumerate(parts):
            # part j appears with sentence j; with fewer sentences than parts they are spread evenly
            offset = cues[j] if len(cues) >= len(parts) else length * 0.8 * j / len(parts)
            at = start + min(max(offset, 0.0), length)
            body.append(f'<div id="s{i}p{j}">{element}</div>')
            animation.append(f"tl.from('#s{i}p{j}', {{opacity:0, y:16, duration:0.35}}, {at:.3f});")
        clips.append(f'<div class="scene clip" id="scene{i}" data-start="{start:.6f}" data-duration="{length:.6f}" data-track-index="0">{"".join(body)}</div>')
        audio.append(f'<audio id="voice{i}" src="voice{i}.mp3" data-start="{start:.6f}" data-duration="{length:.6f}" data-track-index="1"></audio>')
        start += length
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{STYLE}</style><script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script></head><body>
<div data-composition-id="main" data-width="1280" data-height="720" data-start="0" data-duration="{start:.6f}">{"".join(clips)}{"".join(audio)}</div>
<script>window.__timelines = window.__timelines || {{}}; const tl = gsap.timeline({{paused:true}}); {"".join(animation)} tl.to({{}}, {{duration:{start:.6f}}}, 0); window.__timelines.main = tl;</script>
</body></html>'''


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit('Usage: python adapter.py scene.openui output/index.html [duration ...]')
    try:
        result = compile_scene(Path(sys.argv[1]).read_text(encoding='utf-8'), [float(x) for x in sys.argv[3:]] or None)
        Path(sys.argv[2]).write_text(result, encoding='utf-8')
    except (ValueError, ParseError) as error:
        raise SystemExit(str(error)) from error
