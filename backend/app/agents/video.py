"""Draft an educational video from a course page, without publishing it."""
from pydantic import BaseModel, ConfigDict, Field

from . import openui


class VideoScene(BaseModel):
    model_config = ConfigDict(extra="forbid")
    narration: str = Field(min_length=1, max_length=600)
    visual: str = Field(min_length=1, max_length=4000)


class VideoPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=200)
    scenes: list[VideoScene] = Field(min_length=1, max_length=8)


def validate_visual(source: str) -> None:
    page = openui.parse(source)
    if len(page.args) != 1 or not isinstance(page.args[0], list) or not 1 <= len(page.args[0]) <= 8:
        raise ValueError("Page must contain one to eight parts")
    for node in page.args[0]:
        if not isinstance(node, openui.Node) or node.name not in {"Title", "Code", "Array"} or len(node.args) != 1:
            raise ValueError("Only Title, Code and Array are supported")
        arg = node.args[0]
        if node.name == "Array":
            if not isinstance(arg, list) or not 1 <= len(arg) <= 12 or any(not isinstance(x, str) or len(x) > 80 for x in arg):
                raise ValueError("Array needs one to twelve short strings")
        elif not isinstance(arg, str) or not 1 <= len(arg) <= 500:
            raise ValueError("Title and Code need a short string")


def plan_video(llm, *, title: str, content: str, instruction: str) -> VideoPlan:
    result = llm.complete_json(
        "You are an educational video author. Use only the supplied course material. "
        "Return JSON with title and scenes, each with narration and visual. "
        "The visual is OpenUI Lang: root = Page([Title(\"...\"), Code(\"...\"), "
        "Array([\"...\"])]) with any combination of these optional parts. "
        "Use 1 to 8 scenes, short spoken narration, and the course language. "
        "Do not require diagrams, code, or arrays when they do not suit the material. "
        "Do not invent facts; keep each visual aligned with its narration.",
        f"Page title: {title}\nRequest: {instruction}\nCourse material:\n{content}",
    )
    plan = VideoPlan.model_validate(result)
    for scene in plan.scenes:
        validate_visual(scene.visual)
    return plan
