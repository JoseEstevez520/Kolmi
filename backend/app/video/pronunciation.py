"""How a text is said, kept apart from how it is written on screen.

A voice reads the written form badly in a few predictable places (an acronym spelled as a word, a
symbol). The lists are per language and only change what is spoken: the screen shows the text as
planned. Grow a list when a take's transcription shows a word read wrongly.
"""

from __future__ import annotations

import re

SPOKEN = {
    "es": {"IA": "ía", "API": "a pe i", "JSON": "yéison", "HTML": "hache te eme ele", "CSS": "ce ese ese", "SQL": "ese cu ele"},
    "en": {"JSON": "jay son", "SQL": "sequel"},
}


def for_speech(text: str, language: str) -> str:
    for written, said in SPOKEN.get(language, {}).items():
        text = re.sub(rf"(?<![\w]){re.escape(written)}(?![\w])", said, text)
    return text
