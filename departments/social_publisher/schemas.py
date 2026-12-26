from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


class PublishQueueItem(BaseModel):
    platform: Literal["facebook", "instagram", "tiktok", "linkedin", "x", "youtube_shorts"]
    text: str
    hashtags: list[str] = Field(default_factory=list)
    emoji: str = ""
    link: str = ""
    asset_path: str = ""
    asset_kind: Literal["text", "image", "video", "link"] = "text"
    schedule_hint: str = ""
    dry_run: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class PlatformPublishResult(BaseModel):
    platform: str
    status: Literal["published", "dry_run", "skipped", "failed"]
    dry_run: bool = True
    message: str = ""
    published_url: str = ""
    provider: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
