"""Pydantic schemas. *LLM classes are what the model must return; the others are what the app uses."""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class Requirement(BaseModel):
    skill: str = Field(..., description="Short skill or requirement name, e.g. 'SQL'")
    importance: Literal["must", "nice"] = "must"


class RequirementList(BaseModel):
    requirements: List[Requirement]


class MatchLLM(BaseModel):
    """What the LLM returns for one requirement."""
    requirement: str
    status: Literal["matched", "weak", "missing"]
    evidence: str = ""
    reason: str = ""


class Match(BaseModel):
    """Final, verified result for one requirement (built in code, not by the LLM)."""
    requirement: str
    importance: Literal["must", "nice"] = "must"
    status: Literal["matched", "weak", "missing"]
    # explicit = the skill is written in the resume; inferred = only implied by a project description
    evidence_type: Literal["explicit", "inferred", "none"] = "none"
    evidence: str = ""          # exact quote from the resume
    page: Optional[int] = None  # page the quote came from
    reason: str = ""


class LearningStepLLM(BaseModel):
    skill: str
    what_to_learn: str
    mini_project: str


class LearningPlanLLM(BaseModel):
    steps: List[LearningStepLLM]


class Resource(BaseModel):
    name: str
    url: Optional[str] = None


class LearningStep(BaseModel):
    skill: str
    what_to_learn: str
    mini_project: str
    resources: List[Resource] = Field(default_factory=list)


class LearningPlan(BaseModel):
    steps: List[LearningStep]
