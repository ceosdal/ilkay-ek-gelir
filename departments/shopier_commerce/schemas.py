from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class ShopierProduct(BaseModel):
    id: str
    name: str
    slug: str
    category: str = "digital_product"
    price_tl: int = 0
    currency: str = "TRY"
    target_audience: str = ""
    pain_point: str = ""
    short_description: str = ""
    long_description: str = ""
    includes: list[str] = Field(default_factory=list)
    faq: list[dict[str, str]] = Field(default_factory=list)
    conversion_url: str = ""
    conversion_keyword: str = ""
    soft_sell_hint: str = ""
    page_title: str = ""
    page_subtitle: str = ""
    page_cta: str = ""
    bundle_paths: list[str] = Field(default_factory=list)
    performance: dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ShopierCatalog(BaseModel):
    version: str = "1.0"
    generated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    products: list[ShopierProduct] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
