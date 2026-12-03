import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("seed_routes", Path(__file__).parent.parent / "scripts" / "seed_routes.py")
seed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seed)


def _page(*blocks):
    return {"blocks": list(blocks)}


def _block(id="a", **more):
    return {"type": "block", "id": id, "title": "A block", "children": [], **more}


def test_a_well_formed_page_has_no_problems():
    scene = {"type": "scene", "id": "s", "title": "Scene", "says": ["One."], "figure": "x.y"}
    assert seed.problems(_page(_block(), scene, _block("b", gate="q1", total=2))) == []


def test_what_is_wrong_is_said_in_plain_terms():
    assert seed.problems({}) and seed.problems({"blocks": []})
    assert any("repeated" in p for p in seed.problems(_page(_block("a"), _block("a"))))
    assert any("`says`" in p for p in seed.problems(_page({"type": "scene", "id": "s", "title": "S", "figure": "x"})))
    assert any("figure" in p for p in seed.problems(_page({"type": "scene", "id": "s", "title": "S", "says": ["a"]})))
    assert any("exercise" in p for p in seed.problems(_page(_block("a", gate="q"), _block("b", gate="q"))))
    assert any("type" in p for p in seed.problems(_page({"type": "other", "id": "a", "title": "A"})))


def test_the_text_of_a_page_is_taken_from_its_data():
    page = _page(_block(children=[{"type": "text", "text": "Hello."}, {"type": "quiz", "question": "Why?", "options": [{"text": "Because", "ok": True, "why": "Yes."}]}]))
    text = seed.derive_text(page)
    assert "Hello." in text and "Why?" in text and "Because" in text and "Yes." in text


def test_an_optional_exercise_says_true_or_false():
    assert seed.problems(_page(_block("a", gate="q", optional=True))) == []
    assert any("optional" in p for p in seed.problems(_page(_block("a", gate="q", optional="yes"))))


def test_a_group_says_whether_it_is_extra():
    assert seed.group_data({"title": "A"}) is None
    assert seed.group_data({"title": "A", "extra": False}) is None
    assert seed.group_data({"title": "A", "extra": True}) == {"extra": True}
    with pytest.raises(SystemExit):
        seed.group_data({"title": "A", "extra": "yes"})
