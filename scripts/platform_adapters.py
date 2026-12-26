from __future__ import annotations

from typing import Any

from runtime import clamp_text, normalize_whitespace, slugify


DEFAULT_HASHTAGS = ["#uretim", "#otomasyon", "#gelir", "#icerikkutusu", "#sosyalmedya"]


def _topic(payload: dict[str, Any]) -> str:
    return normalize_whitespace(str(payload.get("topic", ""))) or "içerik"


def _hook(topic: str) -> str:
    return f"{topic} icin en hizli organik test modeli nedir?"


def _base_caption(payload: dict[str, Any]) -> str:
    caption = normalize_whitespace(str(payload.get("caption", "")))
    if caption:
        return caption
    topic = _topic(payload)
    return f"{topic} icin net, hizli ve guven veren bir sistem kur."


def _base_cta(payload: dict[str, Any]) -> str:
    cta = normalize_whitespace(str(payload.get("cta", "")))
    if cta:
        return cta
    return "Detaylar icin baglantiyi kontrol et."


def _hashtags(payload: dict[str, Any]) -> list[str]:
    tags = payload.get("hashtags", [])
    if not isinstance(tags, list):
        tags = []
    cleaned = [slugify(str(tag)).replace("-", "") for tag in tags if str(tag).strip()]
    cleaned = [f"#{tag}" if not tag.startswith("#") else tag for tag in cleaned]
    if not cleaned:
        cleaned = DEFAULT_HASHTAGS
    return cleaned[:5]


def build_platform_variants(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    topic = _topic(payload)
    hook = str(payload.get("hook", "")).strip() or _hook(topic)
    base_caption = _base_caption(payload)
    cta = _base_cta(payload)
    hashtags = _hashtags(payload)
    script = normalize_whitespace(str(payload.get("script", "")))
    offer = normalize_whitespace(str(payload.get("offer", ""))) or "deger odakli hizmet"

    instagram = {
        "platform": "Instagram",
        "format": "reel",
        "hook": hook,
        "caption": clamp_text(f"{base_caption} {cta}", 240),
        "cta": cta,
        "hashtags": hashtags,
        "visual_direction": f"Clean, premium ve hizli anlatimli {topic} sahneleri.",
    }

    tiktok = {
        "platform": "TikTok",
        "format": "short_video",
        "hook": hook,
        "caption": clamp_text(f"{topic} icin 15 saniyelik net fark: {offer}.", 220),
        "cta": "Profildeki linkten ornekleri kontrol et.",
        "hashtags": hashtags[:4],
        "visual_direction": "Hizli kesmeler, ekranda buyuk yazilar, sosyal kanit ve tek fayda.",
    }

    linkedin = {
        "platform": "LinkedIn",
        "format": "text_post",
        "hook": f"{topic} icin operasyonel ders:",
        "caption": clamp_text(
            f"Bugun {topic} uzerinden en onemli ders: guven, hiz ve tekrar edilebilirlik. {script[:240]}",
            520,
        ),
        "cta": "Yorumda veya mesajda detay iste.",
        "hashtags": ["#growth", "#marketing", "#automation", "#sales"],
        "visual_direction": "Sadelik, veri, guven ve profesyonel anlatim.",
    }

    x_post = {
        "platform": "X",
        "format": "thread_starter",
        "hook": hook,
        "caption": clamp_text(f"{topic} icin 3 maddelik hizli sistem: fark et, paketle, yayinla.", 280),
        "cta": "Devamini isteyenler icin thread hazirlanabilir.",
        "hashtags": hashtags[:3],
        "visual_direction": "Kisa, keskin, tek fikir odakli metin.",
    }

    youtube = {
        "platform": "YouTube Shorts",
        "format": "short_video",
        "hook": hook,
        "caption": clamp_text(f"{topic} icin 30 saniyede ozetlenmis guclu bir teklif modeli.", 240),
        "cta": "Daha fazla pratik ornek icin kanali takip et.",
        "hashtags": hashtags,
        "visual_direction": "Net altyazi, buyuk baslik, premium demonstrasyon.",
    }

    return {
        "instagram": instagram,
        "tiktok": tiktok,
        "linkedin": linkedin,
        "x": x_post,
        "youtube_shorts": youtube,
    }


def build_channel_plan(payload: dict[str, Any]) -> list[dict[str, str]]:
    variants = build_platform_variants(payload)
    plan: list[dict[str, str]] = []
    for key in ["instagram", "tiktok", "linkedin", "x", "youtube_shorts"]:
        item = variants[key]
        plan.append(
            {
                "platform": item["platform"],
                "format": item["format"],
                "angle": item["hook"],
            }
        )
    return plan
