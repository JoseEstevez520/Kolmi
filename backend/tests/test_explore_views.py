"""Explore's new view pieces: ImageParts, ImageCards and KeyFigures in the catalogue and sanitizer."""

from __future__ import annotations

from app.agents import openui
from app.explore import agent

ALLOWED = "https://upload.wikimedia.org/wikipedia/commons/1/10/Blausen_0657_MultipolarNeuron.png"
EVIL = "https://evil.example/x.png"


def test_new_pieces_are_in_the_page_catalogue():
    names = openui.component_names()
    assert {"ImageParts", "ImagePart", "ImageCards", "ImageCard", "KeyFigures", "KeyFigure"} <= names
    prompt = openui.full_prompt()
    assert "ImageParts(" in prompt and "KeyFigures(" in prompt and "ImageCards(" in prompt


def test_new_pieces_parse_and_keep_only_source_images_and_credits():
    source = (
        'root = Page([hero, figures, cards, intro])\n'
        f'hero = ImageParts("{ALLOWED}", "Neurona multipolar", [p1, p2], "Una neurona.", "Blausen · CC BY 3.0")\n'
        'p1 = ImagePart("Dendritas", "Reciben señales.")\n'
        'p2 = ImagePart("Axón", "Lleva el impulso.")\n'
        'figures = KeyFigures([f1, f2])\n'
        'f1 = KeyFigure("20 nm", "Hueco sináptico", "Entre dos células.")\n'
        'f2 = KeyFigure("120 m/s", "Impulso mielinizado")\n'
        f'cards = ImageCards([c1, c2])\n'
        f'c1 = ImageCard("{ALLOWED}", "La célula", "Dentro de la neurona.", "Blausen · CC BY 3.0")\n'
        f'c2 = ImageCard("{EVIL}", "Mala", "No debería quedar.", "Inventada")\n'
        'intro = Text("Una [sinapsis](concept:sinapsis) breve.")'
    )
    cleaned = agent.finalize_source(
        source,
        [{"title": "Neurona", "url": "https://commons.wikimedia.org/wiki/File:Blausen_0657_MultipolarNeuron.png", "kind": "image", "via": "wikimedia/commons", "provider": "wikimedia", "image": ALLOWED, "credit": "Blausen · CC BY 3.0"}],
    )
    assert EVIL not in cleaned
    assert ALLOWED in cleaned
    assert "ImageParts(" in cleaned and "KeyFigures(" in cleaned and "ImageCards(" in cleaned
    assert "ImagePart(\"Dendritas\"" in cleaned
    assert "KeyFigure(\"20 nm\"" in cleaned
    assert "[sinapsis](concept:sinapsis)" in cleaned
