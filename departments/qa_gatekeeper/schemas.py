from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


class CandidateAsset(BaseModel):
    name: str
    kind: str = "image"
    path: str | None = None
    url: str | None = None
    alt_text: str = ""
    width: int | None = None
    height: int | None = None
    note: str = ""


class PublishCandidate(BaseModel):
    id: str
    title: str
    platform: str = "general"
    language: str = "tr"
    content: str
    caption: str = ""
    cta: str = ""
    hooks: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    assets: list[CandidateAsset] = Field(default_factory=list)
    links: list[str] = Field(default_factory=list)
    source: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class CriticReport(BaseModel):
    brand_voice: int = 0
    language: int = 0
    spam: int = 0
    hallucination: int = 0
    link_health: int = 0
    overall: int = 0
    passed: bool = False
    issues: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    diagnostics: dict[str, Any] = Field(default_factory=dict)


class GateDecision(BaseModel):
    id: str
    status: Literal["ready_to_publish", "needs_revision", "quarantine"]
    attempts: int = 1
    report: CriticReport
    candidate: PublishCandidate
    decision_reason: str = ""
    quarantined: bool = False
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
