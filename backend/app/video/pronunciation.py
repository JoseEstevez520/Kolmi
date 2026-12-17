"""How a text is said, kept apart from how it is written on screen.

A voice reads the written form badly in a few predictable places (an acronym spelled as a word, a
symbol). The lists are per language and only change what is spoken: the screen shows the text as
planned. Grow a list when a take's transcription shows a word read wrongly.
"""

from __future__ import annotations

import re

# JavaScript and DOM names as a Spanish narrator should say them. Longer names come before the
# shorter ones they contain (querySelectorAll before querySelector). Adapted from a reference series
# of narrated study videos whose voice pronounced them well.
_JS_ES = {
    "createElement": "créit élement", "textContent": "text content", "innerHTML": "íner hache te eme ele",
    "querySelectorAll": "cuéri selector ol", "querySelector": "cuéri selector", "getElementById": "guet élement bai ai di",
    "addEventListener": "ad ivént lísener", "preventDefault": "privént difólt", "stopPropagation": "estop propagueishon",
    "currentTarget": "cárrent target", "localStorage": "local estórach", "sessionStorage": "seshon estórach",
    "append": "apénd", "prepend": "pripénd", "setItem": "set áitem", "getItem": "guet áitem", "removeItem": "rimúv áitem",
    "setTimeout": "set táim áut", "setInterval": "set ínterval", "clearInterval": "clíar ínterval",
    "stringify": "estrínguifai", "JSON.parse": "yeison pars", "reduce": "ridiús", "slice": "sláis",
    "split": "esplít", "join": "yoin", "padStart": "pad estart", "toFixed": "tu fixt", "indexOf": "índex of",
    "postMessage": "post mésach", "classList": "clas list", "closest": "clóusest", "checkValidity": "chek valídity",
    "setCustomValidity": "set cástom valídity", "includes": "inclúds", "getDay": "guet déi", "getDate": "guet déit",
    "getMonth": "guet monz", "setDate": "set déit", "random": "rándom", "floor": "flor", "ceil": "síl", "round": "ráund",
    "trunc": "trank", "opener": "óupener", "iframe": "i freim", "submit": "sabmít",
    "parentElement": "párent élement", "previousElementSibling": "prívius élement síbling",
    "nextElementSibling": "next élement síbling", "firstElementChild": "ferst élement chaild", "dataset": "déitaset",
    "forEach": "for ích", "getElementsByClassName": "guet élements bai clas néim",
}

SPOKEN = {
    "es": {**_JS_ES, "IA": "ía", "API": "a pe i", "JSON": "yéison", "HTML": "hache te eme ele", "CSS": "ce ese ese", "SQL": "ese cu ele", "DOM": "dom"},
    "en": {"JSON": "jay son", "SQL": "sequel"},
}


def for_speech(text: str, language: str) -> str:
    for written, said in SPOKEN.get(language, {}).items():
        text = re.sub(rf"(?<![\w]){re.escape(written)}(?![\w])", said, text)
    return text
