"""Check pages of a course as the seed would, without any credentials.

    python scripts/check_route_content.py ~/course/spring-boot/t14.json ~/course/spring-boot/p14.json
    python scripts/check_route_content.py ~/course/spring-boot        # every page of a folder

Prints what is wrong with each page and exits with 1 if anything is.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


def _seed():
    spec = importlib.util.spec_from_file_location("seed_routes", Path(__file__).parent / "seed_routes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(args: list[str]) -> int:
    seed = _seed()
    files: list[Path] = []
    for arg in args:
        path = Path(arg).expanduser()
        files += sorted(p for p in path.glob("[tp][0-9]*.json")) if path.is_dir() else [path]
    bad = 0
    for path in files:
        try:
            found = seed.problems(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as error:
            found = [f"cannot be read: {error}"]
        if found:
            bad += 1
            print(f"{path.name}: " + "; ".join(found))
    print(f"{len(files)} pages checked, {bad} with problems.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
