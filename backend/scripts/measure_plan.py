"""The browser layout report of a plan, without voice or render: overflow, overlaps and text that is
too small to read on a phone (390 px wide). For tuning the engine by hand.

    VIDEO_DIST=... VIDEO_MEASURE=... python scripts/measure_plan.py plan.oui [--subject educational] [--seconds 40]
"""

import argparse
import json
import os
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
    ap.add_argument("plan"); ap.add_argument("--subject", default="educational")
    ap.add_argument("--images", default="", help="comma-separated image ids the plan may use")
    args = ap.parse_args()
    source = Path(args.plan).read_text(encoding="utf-8")
    ids = [i for i in args.images.split(",") if i] or None
    checked = validate.validate_plan(source, args.subject, images=ids)
    estimate, at = [], audio.LEAD
    for text in checked["says"]:
        estimate.append(at)
        at += len(text) / 15 + audio.PAUSE
    with tempfile.TemporaryDirectory(prefix="kolmi-measure-") as root:
        render.prepare(Path(root), source=source, subject=args.subject, starts=render.visual_starts(estimate), total=at, subtitles=checked.get("subtitles", False), lead=audio.LEAD, images={})
        report = render.layout(Path(root))
    print(json.dumps({"valid": checked["ok"], "errors": checked["errors"], "layout": {k: report.get(k) for k in ("problems", "overflow", "overlaps", "small", "legibility")}}, indent=1)[:4000])


if __name__ == "__main__":
    main()
