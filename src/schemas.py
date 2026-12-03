"""Pydantic schemas: force the LLM to return clean, validated JSON."""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class Requirement(BaseModel):
    skill: str = Field(..., description="Short skill or requirement name, e.g. 'SQL'")
    importance: Literal["must", "nice"] = "must"


class RequirementList(BaseModel):
    requirements: List[Requirement]


class Match(BaseModel):
    requirement: str
    status: Literal["matched", "weak", "missing"]
    evidence: str = ""          # exact quote from the resume
    page: Optional[int] = None  # page the quote came from
    reason: str = ""


class LearningStep(BaseModel):
    skill: str
    what_to_learn: str
    mini_project: str


class LearningPlan(BaseModel):
    steps: List[LearningStep]
