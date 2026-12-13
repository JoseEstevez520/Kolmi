"""Pieces run before they are kept (app/agents/piece_run): what throws only when it runs."""

import pytest

pytest.importorskip("py_mini_racer")

from app.agents.piece_run import run_problems  # noqa: E402

USE_STEP = """function useStep() {
  const step = ref(0)
  onMounted(() => {
    window.addEventListener('message', (e) => {
      if (e.data && e.data.type === 'kolmi:props') step.value = e.data.step || 0
    })
  })
  return step
}"""


def piece(template: str, setup: str, imports: str = "ref, onMounted") -> str:
    return (
        f"<template>{template}</template>\n<script>\nimport {{ {imports} }} from 'vue'\n"
        f"import {{ Button }} from '@joseestevez/vue-elastic-ui'\n{USE_STEP}\n"
        f"export default {{ setup() {{ {setup} }} }}\n</script>\n<style>.a {{ color: red }}</style>"
    )


def test_a_piece_that_runs_has_no_problems():
    good = piece('<div><Button @click="n++">{{ n }}</Button><p v-if="step >= 1">{{ rows[step].name }}</p></div>',
                 "const step = useStep(); const n = ref(0); const rows = [{name: 'a'}, {name: 'b'}, {name: 'c'}]; return { step, n, rows }")
    assert run_problems(good, steps=3) == []


def test_a_value_read_off_undefined_is_caught():
    bad = piece("<p>{{ item.kind }}</p>", "const item = undefined; return { item }")
    assert any("reading 'kind'" in p for p in run_problems(bad))


def test_a_mistake_that_shows_only_at_a_later_step_is_caught():
    bad = piece("<p>{{ rows[step].name }}</p>", "const step = useStep(); const rows = [{name: 'a'}, {name: 'b'}]; return { step, rows }")
    assert run_problems(bad, steps=2) == []
    assert any("reading 'name'" in p for p in run_problems(bad, steps=3))


def test_a_handler_that_throws_is_caught():
    bad = piece('<button @click="go">Go</button>', "const go = () => { null.x }; return { go }", imports="ref, onMounted")
    assert any("click" in p for p in run_problems(bad))


def test_a_name_never_imported_is_caught():
    bad = piece("<p>{{ n }}</p>", "const n = computed(() => 1); return { n }")
    assert any("computed is not defined" in p for p in run_problems(bad))


def test_a_piece_that_never_stops_is_cut_short():
    bad = piece("<p>x</p>", "while (true) {} ; return {}")
    assert any("does not finish" in p for p in run_problems(bad))
