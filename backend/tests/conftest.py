"""Test defaults: no external image lookups unless a test explicitly turns them on."""

import os

os.environ.setdefault("EXPLORE_OPEN_IMAGES", "false")
