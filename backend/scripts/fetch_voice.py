#!/usr/bin/env python3
"""Download the Piper Spanish voice (es_ES-davefx-medium, CC0) into a directory.

The two files (the .onnx model and its .onnx.json config) come from
huggingface.co/rhasspy/piper-voices, under es/es_ES/davefx/medium. The voice's model card
records its dataset licence as CC0; the Piper engine that reads it is GPL-3.0 — see
docs/video-voice.md.

Usage:
    python scripts/fetch_voice.py [directory]

``directory`` defaults to ``voices`` under the script's directory. Point ``PIPER_VOICE_DIR``
at it afterwards.
"""

from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium"
FILES = ("es_ES-davefx-medium.onnx", "es_ES-davefx-medium.onnx.json")
#: Below these sizes the download is treated as a failure (the model is ~63 MB, the config ~6 KB).
MIN_BYTES = {"es_ES-davefx-medium.onnx": 1_000_000, "es_ES-davefx-medium.onnx.json": 100}


def fetch(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        url = f"{BASE}/{name}"
        dest = directory / name
        print(f"downloading {url} -> {dest}")
        urllib.request.urlretrieve(url, dest)
        size = dest.stat().st_size
        if size < MIN_BYTES[name]:
            dest.unlink(missing_ok=True)
            raise SystemExit(f"refusing to keep {name}: only {size} bytes")
        print(f"  {name}: {size} bytes")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", default=Path(__file__).resolve().parent.parent / "voices")
    args = parser.parse_args()
    fetch(Path(args.directory))
    return 0


if __name__ == "__main__":
    sys.exit(main())
