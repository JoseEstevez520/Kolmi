"""Render one plan through the real worker, with an Edge TTS voice, to compare the pictures against a
reference video. Edge TTS is an unofficial endpoint: this is a one-off tool for comparing looks, not
a voice provider of the app. Usage (from backend/, with `pip install edge-tts`):

    python scripts/render_sample.py plan.oui OUT_DIR [--subject general] [--voice es-ES-AlvaroNeural|piper]

Needs a built video/ (npm run build), FFmpeg, Node and Chrome as the worker does. Writes
OUT_DIR/lesson.mp4 and OUT_DIR/contact-sheet.jpg, plus the job's stages as OUT_DIR/stages.json.
"""

import argparse
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "x")
os.environ.setdefault("CLASS_CODE", "x")

from app.video import jobs, worker  # noqa: E402


class EdgeVoice:
    name = "edge-sample"

    def __init__(self, voice: str) -> None:
        self.voice = voice

    def synth_sentence(self, text: str, out: Path, *, language: str) -> None:
        import edge_tts

        asyncio.run(edge_tts.Communicate(text, self.voice).save(str(out)))


class Table:
    def __init__(self, rows): self.rows = rows
    def _q(self): return Query(self.rows)
    def select(self, *_): return self._q()
    def update(self, d): return self._q().update(d)
    def insert(self, d): return self._q().insert(d)


class Query:
    def __init__(self, rows): self.rows, self.f, self.op, self.d = rows, [], "select", None
    def update(self, d): self.op, self.d = "update", d; return self
    def insert(self, d): self.op, self.d = "insert", d; return self
    def eq(self, c, v): self.f.append((c, v)); return self
    def in_(self, c, v): self.f.append((c, tuple(v))); return self
    def order(self, *_a, **_k): return self
    def limit(self, _n): return self
    def execute(self):
        hit = [r for r in self.rows if all((r.get(c) in v) if isinstance(v, tuple) else r.get(c) == v for c, v in self.f)]
        if self.op == "insert":
            self.rows.append({"id": len(self.rows) + 1, **self.d}); hit = [self.rows[-1]]
        elif self.op == "update":
            for r in hit: r.update(self.d)
        return SimpleNamespace(data=[dict(r) for r in hit])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"); ap.add_argument("out")
    ap.add_argument("--subject", default="general"); ap.add_argument("--voice", default="es-ES-AlvaroNeural", help="an Edge voice name, or `piper` for the configured local voice (PIPER_VOICE_DIR)")
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    uploads: dict[str, bytes] = {}
    tables = {"settings": [{"id": 1, "class_language": "es"}], "video_jobs": []}

    class Bucket:
        def upload(self, path, data, opts): uploads[path] = data
    client = SimpleNamespace(table=lambda n: Table(tables[n]), storage=SimpleNamespace(from_=lambda _b: Bucket()))
    job = jobs.create(client, user_id="u", node_id=1, subject=args.subject, title="sample", source=Path(args.plan).read_text(encoding="utf-8"),
                      status="rendering", stage="layout", stages={})
    with tempfile.TemporaryDirectory(prefix="kolmi-sample-") as root:
        if args.voice == "piper":
            from app.config import get_settings
            from app.video.voice import get_voice

            voice = get_voice(get_settings())
        else:
            voice = EdgeVoice(args.voice)
        worker.run_job(client, job, voice, Path(root))
    row = jobs.get(client, job["id"])
    (out / "stages.json").write_text(json.dumps({"status": row["status"], "error": row.get("error"), "stages": row.get("stages")}, indent=1, default=str))
    for path, data in uploads.items():
        (out / Path(path).name).write_bytes(data)
    print(row["status"], row.get("error") or "", json.dumps(row.get("stages", {}).get("gate", {})))


if __name__ == "__main__":
    main()
