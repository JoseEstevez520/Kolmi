"""The course generator: four agents in a row turn what a student asks for into a Route.

See `pipeline.py` for the chain and `skills/` for the judgement each kind of course gets.
"""

from .pipeline import Agents, run_course
from .schemas import CourseSettings

__all__ = ["Agents", "CourseSettings", "run_course"]
