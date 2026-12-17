"""A course page to an MP4 with the app's own steps, without a database: plan with the model (choosing free-licence
images with context), then the worker (download, layout, voice, render, gates). For trying the whole path by hand.

    NEBIUS_API_KEY=... [VISION_MODEL=.. VISION_BASE_URL=.. VISION_API_KEY=..] python scripts/render_page.py page.md OUT_DIR [--subject educational] [--voice piper]

Calls Wikimedia Commons and Openverse (generic client name) and the models; nothing is written to any server.
"""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "x")
os.environ.setdefault("CLASS_CODE", "x")

from app.agents.client import OpenAILLM  # noqa: E402
from app.agents.video import find_images, plan_video  # noqa: E402
from app.video import jobs, worker  # noqa: E402
from render_sample import EdgeVoice, Query, Table  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("page"); ap.add_argument("out")
    ap.add_argument("--subject", default="educational"); ap.add_argument("--voice", default="piper")
    ap.add_argument("--no-images", action="store_true")
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    content = Path(args.page).read_text(encoding="utf-8")
    title = Path(args.page).stem.replace("-", " ")
    llm = OpenAILLM(api_key=os.environ.get("GEN_API_KEY") or os.environ["NEBIUS_API_KEY"], base_url=os.environ.get("GEN_BASE_URL", "https://api.tokenfactory.nebius.com/v1"), model=os.environ.get("GEN_MODEL", "deepseek-ai/DeepSeek-V4.1-Flash-1017"))
    uploads: dict[str, bytes] = {}
    stored: dict[str, bytes] = {}
    tables = {"settings": [{"id": 1, "class_language": "es"}], "video_jobs": [], "files": [], "nodes": []}

    class Bucket:
        def upload(self, path, data, opts): uploads[path] = data; stored[path] = data
        def download(self, path):
            if path in stored: return stored[path]
            raise KeyError(path)
    client = SimpleNamespace(table=lambda n: Table(tables[n]), storage=SimpleNamespace(from_=lambda _b: Bucket()))

    chosen = []
    if not args.no_images:
        from app.video import images as imgs
        chosen = find_images(llm, imgs.judge_image, client, 0, title, content)
        print("candidates kept:", [(c.id, c.license) for c in chosen])
    from app.agents.video import PlanFailed
    try:
        plan = plan_video(llm, title=title, content=content, instruction="Explain this page as a short video.", subject=args.subject, images=chosen or None)
    except PlanFailed as e:
        print("PLAN FAILED:", json.dumps(getattr(e, "errors", None), indent=1, default=str)[:3000])
        raise
    print("plan attempts", plan.attempts, "images used", [c.id for c in plan.images], "tokens", plan.usage)
    (out / "plan.oui").write_text(plan.source, encoding="utf-8")
    from app.actions.video import _image_stages
    job = jobs.create(client, user_id="u", node_id=1, subject=plan.subject, title=plan.title, source=plan.source, status="rendering", stage="layout", stages={"images": _image_stages(plan.images)} if plan.images else {})
    if args.voice == "piper":
        from app.config import get_settings
        from app.video.voice import get_voice
        voice = get_voice(get_settings())
    else:
        voice = EdgeVoice(args.voice)
    with tempfile.TemporaryDirectory(prefix="kolmi-page-") as root:
        worker.run_job(client, job, voice, Path(root))
    row = jobs.get(client, job["id"])
    (out / "stages.json").write_text(json.dumps({"status": row["status"], "error": row.get("error"), "stages": row.get("stages")}, indent=1, default=str))
    for path, data in uploads.items():
        if not path.endswith((".jpg", ".png", ".webp")):
            (out / Path(path).name).write_bytes(data)
    print(row["status"], row.get("error") or "")


if __name__ == "__main__":
    main()
