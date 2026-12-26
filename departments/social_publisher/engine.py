from __future__ import annotations

import json
import os
import random
import re
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests
from pydantic import BaseModel, Field

from runtime import ensure_dir, normalize_whitespace, slugify, write_json, write_text

from .schemas import PlatformPublishResult, PublishQueueItem


REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
OUTPUT_DIR = REPO_ROOT / "output"
SOCIAL_DIR = OUTPUT_DIR / "social_publisher"


PLATFORM_ORDER = ["facebook", "instagram", "tiktok", "linkedin", "x", "youtube_shorts"]


class PublishBundle(BaseModel):
    date: str
    queue: list[PublishQueueItem] = Field(default_factory=list)
    results: list[PlatformPublishResult] = Field(default_factory=list)
    dry_run: bool = True
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    warnings: list[str] = Field(default_factory=list)



def _state_path() -> Path:
    return ensure_dir(STATE_DIR) / "social_publish_state.json"



def _log_path() -> Path:
    return ensure_dir(STATE_DIR) / "social_publish_log.jsonl"



def _load_state() -> dict[str, Any]:
    path = _state_path()
    if not path.exists():
        return {
            "last_posts": [],
            "daily_counts": {},
            "hourly_counts": {},
            "last_hashtags": [],
            "last_emojis": [],
            "last_run_at": "",
        }
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}



def _save_state(state: dict[str, Any]) -> None:
    _state_path().write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")



def _log_event(payload: dict[str, Any]) -> None:
    with _log_path().open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")



def _today_key() -> str:
    return datetime.now(timezone.utc).date().isoformat()



def _hour_key() -> str:
    now = datetime.now(timezone.utc)
    return f"{now.date().isoformat()}T{now.hour:02d}"



def _jitter_seconds(min_seconds: int = 12, max_seconds: int = 58) -> int:
    return random.randint(min_seconds, max_seconds)



def _strip_duplicate_hashtags(hashtags: list[str], previous: list[str]) -> list[str]:
    previous_set = {tag.lower() for tag in previous}
    result: list[str] = []
    for tag in hashtags:
        clean = tag.strip()
        if not clean:
            continue
        lowered = clean.lower()
        if lowered in previous_set:
            continue
        result.append(clean)
    return result



def _strip_duplicate_emojis(text: str, previous: list[str]) -> str:
    if not previous:
        return text
    cleaned = text
    for emoji in previous:
        if emoji and emoji in cleaned:
            cleaned = cleaned.replace(emoji, "")
    return normalize_whitespace(cleaned)



def _rate_limit_guard(state: dict[str, Any], platform: str, max_daily: int = 6, max_hourly: int = 2) -> tuple[bool, str]:
    daily = state.setdefault("daily_counts", {})
    hourly = state.setdefault("hourly_counts", {})
    today = _today_key()
    hour = _hour_key()
    daily_count = int(daily.get(f"{platform}:{today}", 0) or 0)
    hourly_count = int(hourly.get(f"{platform}:{hour}", 0) or 0)
    if daily_count >= max_daily:
        return False, f"daily limit reached for {platform}"
    if hourly_count >= max_hourly:
        return False, f"hourly limit reached for {platform}"
    daily[f"{platform}:{today}"] = daily_count + 1
    hourly[f"{platform}:{hour}"] = hourly_count + 1
    return True, "ok"



def _platform_emoji(platform: str) -> str:
    mapping = {
        "facebook": "💙",
        "instagram": "✨",
        "tiktok": "🎬",
        "linkedin": "💼",
        "x": "⚡",
        "youtube_shorts": "▶️",
    }
    return mapping.get(platform, "✨")



def _platform_hashtags(base_hashtags: list[str], platform: str, state: dict[str, Any]) -> list[str]:
    previous = state.get("last_hashtags", []) if isinstance(state.get("last_hashtags", []), list) else []
    cleaned = _strip_duplicate_hashtags(base_hashtags, previous)
    if platform == "linkedin":
        cleaned = cleaned[:5]
    elif platform == "x":
        cleaned = cleaned[:3]
    else:
        cleaned = cleaned[:6]
    if not cleaned:
        cleaned = ["#growth", "#icerik"]
    state["last_hashtags"] = cleaned[:6]
    return cleaned



def _platform_copy(manifest: dict[str, Any], platform: str, shopier: dict[str, Any], index: int, state: dict[str, Any]) -> PublishQueueItem:
    topic = normalize_whitespace(str(manifest.get("content", {}).get("topic", "İçerik paketi")))
    caption = normalize_whitespace(str(manifest.get("content", {}).get("caption", "")))
    cta = normalize_whitespace(str(manifest.get("content", {}).get("cta", "")))
    page = shopier.get("page", {}) if isinstance(shopier, dict) else {}
    product = shopier.get("primary_product", {}) if isinstance(shopier, dict) else {}
    product_name = normalize_whitespace(str(product.get("name", topic or "Ürün")))
    conversion_url = normalize_whitespace(str(page.get("conversion_url", product.get("conversion_url", ""))))
    short_description = normalize_whitespace(str(page.get("short_description", product.get("short_description", ""))))
    hashtags = manifest.get("content", {}).get("hashtags", []) if isinstance(manifest.get("content", {}).get("hashtags", []), list) else []
    hashtags = [f"#{slugify(tag).replace('-', '')}" if not str(tag).startswith("#") else str(tag) for tag in hashtags]
    hashtags = _platform_hashtags(hashtags, platform, state)
    emoji = _platform_emoji(platform)
    state_last_emojis = state.get("last_emojis", []) if isinstance(state.get("last_emojis", []), list) else []
    if emoji in state_last_emojis:
        emoji = ""
    state["last_emojis"] = [emoji] if emoji else []

    if platform == "facebook":
        text = f"{emoji} {topic}\n\n{caption or short_description or product_name}\n\n{cta or 'Detaylar için bağlantıyı incele.'}".strip()
    elif platform == "instagram":
        text = f"{emoji} {topic}\n\n{caption or short_description}\n\nYorumlara KİT yaz, detayları gönderelim.".strip()
    elif platform == "tiktok":
        text = f"{emoji} {topic}\n\n{caption or short_description}\n\nKısa ve net. {cta or 'Profilde link var.'}".strip()
    elif platform == "linkedin":
        text = f"{topic}\n\n{caption or short_description or 'Profesyonel ve net bir paket.'}\n\n{cta or 'Ayrıntılar için profildeki bağlantı.'}".strip()
    elif platform == "x":
        text = f"{emoji} {topic} | {caption[:180] or short_description[:180] or 'Kısa ve etkili.'}".strip()
    else:
        text = f"{emoji} {topic}\n\n{short_description or caption or 'Shorts için hazır paket.'}".strip()

    text = _strip_duplicate_emojis(text, state.get("last_emojis", []))
    asset_path = str(manifest.get("video_bundle", {}).get("video_path", "")) if platform in {"tiktok", "youtube_shorts", "instagram"} else str(manifest.get("media_bundle", {}).get("cover_png", ""))
    asset_kind = "video" if platform in {"tiktok", "youtube_shorts"} and asset_path else "image"
    return PublishQueueItem(
        platform=platform,
        text=text,
        hashtags=hashtags,
        emoji=emoji,
        link=conversion_url,
        asset_path=asset_path,
        asset_kind=asset_kind,
        schedule_hint=str(manifest.get("schedule", {}).get("schedule", [])[index].get("publish_at", "")) if isinstance(manifest.get("schedule", {}).get("schedule", []), list) and index < len(manifest.get("schedule", {}).get("schedule", [])) else "",
        dry_run=True,
        metadata={
            "topic": topic,
            "product_name": product_name,
            "short_description": short_description,
        },
    )



def render_platform_copy(manifest: dict[str, Any], shopier: dict[str, Any], social_accounts: list[dict[str, Any]] | None = None) -> list[PublishQueueItem]:
    state = _load_state()
    queue: list[PublishQueueItem] = []
    for index, platform in enumerate(PLATFORM_ORDER):
        queue.append(_platform_copy(manifest, platform, shopier, index, state))
    _save_state(state)
    return queue



def build_publish_queue(manifest: dict[str, Any], shopier: dict[str, Any], social_accounts: list[dict[str, Any]] | None = None) -> list[PublishQueueItem]:
    return render_platform_copy(manifest, shopier, social_accounts=social_accounts)



def publish_facebook_post(item: PublishQueueItem, *, dry_run: bool = True) -> PlatformPublishResult:
    page_id = os.getenv("FACEBOOK_PAGE_ID", "").strip()
    token = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip()
    if dry_run or not page_id or not token:
        message = "Facebook dry-run: token/page_id missing or dry_run enabled"
        warnings = []
        if not page_id or not token:
            warnings.append("Set FACEBOOK_PAGE_ID and FACEBOOK_PAGE_ACCESS_TOKEN in env")
        return PlatformPublishResult(
            platform="facebook",
            status="dry_run",
            dry_run=True,
            message=message,
            provider="facebook_graph_api",
            payload=item.model_dump(),
            warnings=warnings,
        )

    endpoint = f"https://graph.facebook.com/v19.0/{page_id}/feed"
    payload = {
        "message": item.text,
        "access_token": token,
    }
    if item.link:
        payload["link"] = item.link
    response = requests.post(endpoint, data=payload, timeout=45)
    if response.status_code >= 400:
        return PlatformPublishResult(
            platform="facebook",
            status="failed",
            dry_run=False,
            message=f"Facebook HTTP {response.status_code}",
            provider="facebook_graph_api",
            payload={"request": payload, "response": response.text[:500]},
            warnings=["Posting failed; keeping dry-run fallback locally"],
        )

    data = response.json() if response.content else {}
    post_id = str(data.get("id", ""))
    return PlatformPublishResult(
        platform="facebook",
        status="published",
        dry_run=False,
        message="Facebook post published",
        published_url=f"https://www.facebook.com/{post_id}" if post_id else "",
        provider="facebook_graph_api",
        payload=data if isinstance(data, dict) else {"raw": str(data)},
    )



def _publish_dry_run(item: PublishQueueItem, platform: str) -> PlatformPublishResult:
    return PlatformPublishResult(
        platform=platform,
        status="dry_run",
        dry_run=True,
        message=f"{platform} adapter ready (dry-run)",
        provider=f"{platform}_adapter",
        payload=item.model_dump(),
        warnings=["No direct API token configured; dry-run only"],
    )



def _apply_rate_limit(platform: str) -> tuple[bool, str]:
    state = _load_state()
    ok, reason = _rate_limit_guard(state, platform)
    _save_state(state)
    return ok, reason



def publish_bundle(manifest: dict[str, Any], shopier: dict[str, Any], social_accounts: list[dict[str, Any]] | None = None, *, dry_run: bool | None = None) -> PublishBundle:
    social_accounts = social_accounts or []
    queue = build_publish_queue(manifest, shopier, social_accounts=social_accounts)
    state = _load_state()
    results: list[PlatformPublishResult] = []
    warnings: list[str] = []

    fb_ready = bool(os.getenv("FACEBOOK_PAGE_ID", "").strip() and os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "").strip())
    if dry_run is None:
        dry_run = not fb_ready

    for item in queue:
        allowed, reason = _rate_limit_guard(state, item.platform)
        if not allowed:
            result = PlatformPublishResult(
                platform=item.platform,
                status="skipped",
                dry_run=True,
                message=reason,
                provider=f"{item.platform}_rate_limiter",
                payload=item.model_dump(),
                warnings=[reason],
            )
            results.append(result)
            warnings.append(reason)
            _log_event(result.model_dump())
            continue

        jitter = _jitter_seconds()
        state.setdefault("last_run_at", datetime.now(timezone.utc).isoformat())
        state.setdefault("jitter_seconds", [])
        if isinstance(state["jitter_seconds"], list):
            state["jitter_seconds"].append({"platform": item.platform, "seconds": jitter, "at": datetime.now(timezone.utc).isoformat()})
        _save_state(state)
        if not dry_run:
            time.sleep(min(jitter, 3))

        if item.platform == "facebook":
            result = publish_facebook_post(item, dry_run=dry_run)
        else:
            result = _publish_dry_run(item, item.platform)
        results.append(result)
        _log_event(result.model_dump())

    bundle = PublishBundle(date=str(manifest.get("date", datetime.now(timezone.utc).date().isoformat())), queue=queue, results=results, dry_run=dry_run, warnings=warnings)
    out_dir = ensure_dir(SOCIAL_DIR)
    json_path = out_dir / f"social_publish_{bundle.date}.json"
    md_path = out_dir / f"social_publish_{bundle.date}.md"
    write_json(json_path, bundle.model_dump())
    write_text(md_path, "\n".join([
        f"# Social Publish ({bundle.date})",
        f"- dry_run: {bundle.dry_run}",
        f"- queue: {len(bundle.queue)}",
        f"- results: {len(bundle.results)}",
        *[f"- {result.platform}: {result.status}" for result in bundle.results],
    ]) + "\n")
    return bundle
