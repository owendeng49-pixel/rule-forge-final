from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    template_id: str | None = None
    definition: dict[str, Any] | None = None


class ProjectUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    definition: dict[str, Any]
    tests: list[dict[str, Any]] = Field(default_factory=list)
    version: int = Field(ge=1)


class ScenarioRequest(BaseModel):
    scenario: dict[str, Any] = Field(default_factory=dict)


class TestRequest(BaseModel):
    tests: list[dict[str, Any]] = Field(default_factory=list)
