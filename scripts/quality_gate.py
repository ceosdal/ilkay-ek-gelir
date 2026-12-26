from __future__ import annotations

import re
from typing import Any

from runtime import clamp_text, normalize_whitespace


SPAM_PATTERNS = [
    r"\bbedava\b",
    r"\bgaranti\b",
    r"\bhızlı para\b",
    r"\bkolay para\b",
    r"\bspam\b",
    r"\bşimdi satın al\b",
    r"\bsen de kazan\b",
]

CONTENT_GAPS = {
    "script": 280,
    "caption": 240,
    "cta": 120,
}


def has_spam_language(text: str) -> bool:
    normalized = normalize_whitespace(text).lower()
    return any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in SPAM_PATTERNS)


def score_content(payload: dict[str, Any]) -> dict[str, Any]:
    warnings: list[str] = []
    score = 100

    script = clamp_text(str(payload.get("script", "")), 10000)
    caption = clamp_text(str(payload.get("caption", "")), 1000)
    cta = clamp_text(str(payload.get("cta", "")), 300)
    hashtags = payload.get("hashtags", [])

    if len(script) < 80:
        score -= 25
        warnings.append("Script kısa")
    if len(caption) < 40:
        score -= 10
        warnings.append("Caption kısa")
    if len(cta) < 12:
        score -= 10
        warnings.append("CTA zayıf")
    if isinstance(hashtags, list) and len(hashtags) > 8:
        score -= 5
        warnings.append("Hashtag fazla")
    if has_spam_language(f"{script} {caption} {cta}"):
        score -= 35
        warnings.append("Spam dili tespit edildi")

    if not script:
        score -= 50
        warnings.append("Script yok")

    score = max(0, min(100, score))
    return {"score": score, "warnings": warnings}


def score_lead(item: dict[str, Any]) -> dict[str, Any]:
    score = 50
    warnings: list[str] = []

    sector = normalize_whitespace(str(item.get("sektor", "")))
    district = normalize_whitespace(str(item.get("ilce", "")))
    gap = normalize_whitespace(str(item.get("eksik", "")))
    contact = normalize_whitespace(str(item.get("iletisim", "")))

    if sector:
        score += 10
    else:
        warnings.append("Sektör boş")
    if district:
        score += 5
    if gap:
        score += 15
    else:
        warnings.append("Eksik sinyali boş")
    if contact:
        score += 10
    else:
        warnings.append("İletişim boş")

    normalized_gap = gap.lower()
    if any(keyword in normalized_gap for keyword in ["web", "site", "shopify", "instagram", "google", "harita", "seo"]):
        score += 10

    score = max(0, min(100, score))
    return {"score": score, "warnings": warnings}


def score_deal(item: dict[str, Any]) -> dict[str, Any]:
    title = normalize_whitespace(str(item.get("title", ""))).lower()
    score = 50
    warnings: list[str] = []

    if title:
        score += 10
    else:
        warnings.append("Başlık boş")

    if any(keyword in title for keyword in ["ai", "tool", "automation", "growth", "content", "marketing", "sales"]):
        score += 15
    if any(keyword in title for keyword in ["free", "discount", "trial", "template", "guide"]):
        score += 10

    score = max(0, min(100, score))
    return {"score": score, "warnings": warnings}
