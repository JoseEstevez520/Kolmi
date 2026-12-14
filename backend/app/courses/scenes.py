"""A scene's figure: the drawing that stays on screen and changes with each sentence it says.

The screen's writer gives a scene its sentences (`says`) and a brief of what the drawing shows
(`visual`); here the drawing model turns that into a piece, a small Vue component that the
reader tells which step it is on, as the hand-made courses' scenes do. A scene whose drawing
can't be made is read as a block of its sentences.
"""

from __future__ import annotations

import logging
from typing import Any

from ..agents.client import LLM
from ..agents.web import _draw

log = logging.getLogger(__name__)

HEIGHT = 340

# How a piece hears the step it is on: the reader sends it in a message once the piece says
# it is ready (RPiece.vue).
USE_STEP = """\
function useStep() {
  const step = ref(0)
  onMounted(() => {
    window.addEventListener('message', (e) => {
      if (e.data && e.data.type === 'kolmi:props') step.value = e.data.step || 0
    })
    window.parent.postMessage({ type: 'kolmi:piece', event: 'ready' }, '*')
  })
  return step
}"""

BRIEF = """\
This piece is the figure of a scene, and nobody touches it. The page tells one idea in {n} \
sentences, one per scroll, and the piece follows them: at step 0 it shows what the first \
sentence says, and each step after changes what the next one adds (a part appears or lights up, \
a value changes, something travels from one place to another, a mistake turns red). What came \
before stays, dimmed or in place, so the picture builds up instead of being replaced.

It learns the step from a message. Put this function in the <script> (import ref and onMounted \
from 'vue'), call it in setup() as `const step = useStep()` and return `step`, so the template \
can read it:

{use_step}

When the idea lives in code, the clearest picture is often the code itself: the real lines, the \
one each sentence talks about lit up, and what it gives (a value, a response, a list) beside it.

Keep it readable at a glance: few parts, large text, and the colour each concept has in the \
sentences (**word|blue**) on its part of the drawing. The page already shows each sentence above \
the drawing, with the scene's title and where the student is, so the piece is only the picture: \
short labels on its parts, no sentences, title or step counter of its own.

The sentences, by step:
{says}

What the drawing shows:
{visual}"""


def pending(block: dict[str, Any]) -> bool:
    """A scene still waiting for its drawing."""
    return block.get("type") == "scene" and not block.get("piece") and not block.get("figure")


def as_text(block: dict[str, Any]) -> dict[str, Any]:
    """A scene read as a block of its sentences, for when it has nothing to show."""
    says = [s for s in block.get("says") or [] if isinstance(s, str) and s.strip()]
    return {
        "type": "block",
        "title": block.get("title") or "·",
        "layout": "center",
        "children": [{"type": "text", "text": s} for s in says],
    }


def draw_scene(llm: LLM, block: dict[str, Any], *, language: str, notes: str = "") -> str:
    """The scene's piece, or "" when it couldn't be drawn."""
    says = [s for s in block.get("says") or [] if isinstance(s, str)]
    brief = BRIEF.format(
        n=len(says),
        use_step=USE_STEP,
        says="\n".join(f"{i}. {s}" for i, s in enumerate(says)),
        visual=str(block.get("visual") or "").strip(),
    )
    piece, problem = _draw(llm, "piece", brief, str(block.get("title") or ""), notes, language, steps=len(says))
    if problem and not piece:
        log.warning("scene %r not drawn: %s", block.get("title"), problem)
    return piece
