"""Narrated educational-video generation.

The voice layer (text-to-speech) lives here, in `voice.py`, with one module per provider
(`piper.py`, `google.py`, `monid.py`, `fake.py`). The rest of the pipeline (rendering, jobs)
is added by other modules next to these.
"""
