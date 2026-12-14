"""What the course agents hand each other: only the fields the next stage needs. Everything else
travels as free text in a `brief`."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from .skills import FOCUSES, SESSIONS

SETTING_KEYS = ("subject", "topic", "session", "focus")


class CourseSettings(BaseModel):
    """The four settings of a course. None is "Kolmi decides"."""

    subject: str | None = Field(None, max_length=200)
    topic: str | None = Field(None, max_length=200)
    session: str | None = None
    focus: str | None = None

    @field_validator("subject", "topic", mode="before")
    @classmethod
    def _text(cls, value: Any) -> str | None:
        if value is None:
            return None
        value = str(value).strip()
        return value or None

    @field_validator("session")
    @classmethod
    def _session(cls, value: str | None) -> str | None:
        if value is not None and value not in SESSIONS:
            raise ValueError(f"session is one of {', '.join(SESSIONS)}")
        return value

    @field_validator("focus")
    @classmethod
    def _focus(cls, value: str | None) -> str | None:
        if value is not None and value not in FOCUSES:
            raise ValueError(f"focus is one of {', '.join(FOCUSES)}")
        return value


class Config(BaseModel):
    """Stage 1: the settings filled in, the pages to learn from and what the student wants."""

    settings: CourseSettings
    # The settings the model filled in, so the screen can tell them apart.
    filled: list[str] = Field(default_factory=list)
    sources: list[int] = Field(default_factory=list)
    title: str = ""
    brief: str = ""


class Step(BaseModel):
    title: str = Field(..., min_length=1)
    brief: str = ""


class Plan(BaseModel):
    """Stage 2: the course's mini steps, in order."""

    title: str = Field(..., min_length=1)
    description: str = ""
    steps: list[Step] = Field(..., min_length=1, max_length=20)


class Redo(BaseModel):
    step: int
    note: str = ""


class Review(BaseModel):
    """Stage 4: the screens to send back, each with a short note, the ones to leave out, and what
    the reviewer thought."""

    redo: list[Redo] = Field(default_factory=list)
    drop: list[int] = Field(default_factory=list)
    notes: str = ""
