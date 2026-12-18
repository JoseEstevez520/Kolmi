"""Enlarged crops (2x) of what a plan draws at each beat, to inspect highlight states closely.

    python scripts/crop_plan.py plan.oui OUT_DIR [--subject educational] [--images id1,id2]

Needs VIDEO_DIST and VIDEO_MEASURE (as the worker does) and a Chrome. Nothing is rendered or spoken.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "x")
os.environ.setdefault("CLASS_CODE", "x")

from app.video import audio, render, validate  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"); ap.add_argument("out")
    ap.add_argument("--subject", default="educational"); ap.add_argument("--images", default="")
    args = ap.parse_args()
    source = Path(args.plan).read_text(encoding="utf-8")
    ids = [i for i in args.images.split(",") if i] or None
    checked = validate.validate_plan(source, args.subject, images=ids)
    if not checked["ok"]:
        sys.exit("the plan does not validate: " + json.dumps(checked["errors"])[:500])
    starts, at = [], audio.LEAD
    for _ in checked["says"]:
        starts.append(at)
        at += 4.0
    with tempfile.TemporaryDirectory(prefix="kolmi-crops-") as root:
        work = Path(root)
        render.prepare(work, source=source, subject=args.subject, starts=render.visual_starts(starts), total=at, subtitles=checked.get("subtitles", False), lead=audio.LEAD, images={})
        (work / "starts.json").write_text(json.dumps(render.visual_starts(starts)))
        script = Path(render.measure_script()).with_name("crops.mjs")
        subprocess.run(["node", str(script), str(work), args.out, str(work / "starts.json")], check=True)


if __name__ == "__main__":
    main()
