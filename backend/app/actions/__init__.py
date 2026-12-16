from .registry import Action, action, get_action, get_registry, has_role, invoke

# Importing the modules registers their actions.
from . import api_tokens, bugs, chat, content, courses, doctor, explore, exports, files, first_steps, live_notes, notes, notifications, pages, passes, profile, routes, schedule, settings, users  # noqa: F401

__all__ = ["Action", "action", "get_action", "get_registry", "has_role", "invoke"]
