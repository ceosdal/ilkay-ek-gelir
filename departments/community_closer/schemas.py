from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


class CommunityItem(BaseModel):
    channel: Literal["comment", "dm", "inbox", "facebook_comment", "instagram_comment", "linkedin_comment", "x_reply"]
    sender: str = ""
    text: str
    source_url: str = ""
    platform: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class CommunityAction(BaseModel):
    channel: str
    category: Literal["Sıcak Satış", "Soru", "İş Birliği", "Spam", "Diğer"]
    reply: str = ""
    shopier_url: str = ""
    keyword: str = ""
    dry_run: bool = True
    notes: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
