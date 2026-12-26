from __future__ import annotations

import datetime
import json
import os
from pathlib import Path
from typing import Any

import requests

from platform_adapters import build_channel_plan, build_platform_variants
from runtime import clamp_text, ensure_dir, write_json

TOPICS = [
    "Shopify magaza icin 30 saniyelik urun kaniti videosu",
    "Kucuk isletmeler icin Instagram Reels ile guven olusturma",
    "LinkedIn'de B2B lead toplamanin en hizli yolu",
    "Google Haritalar'da daha fazla cagri aldiran yerel profil fikri",
    "AI ile haftalik 5 icerik seri uretimi",
    "Turkiye'de satilan dijital urun icin satis kancasi",
]


def build_fallback_payload(topic: str) -> dict[str, Any]:
    caption = (
        f"{topic} icin hizli bir sistem kur: dikkat cek, tek fayda ver, tek aksiyon iste. "
        "Bu format organik erisimde hizli test edilebilir."
    )
    hashtags = ["#icerikkutusu", "#sosyalmedya", "#shopify", "#satiskurgu", "#girisim"]
    script = (
        f"Kanca: {topic} ile ilgili en buyuk sorun, insanlarin ilk 3 saniyede durmamasidir.\n"
        "1) Tek sorun soyle.\n"
        "2) Tek cozum goster.\n"
        "3) Tek CTA ver.\n"
        "CTA: Profildeki baglantidan daha fazla ornek incele.\n"
        + " ".join(hashtags)
    )
    return {
        "format": "short_video",
        "channel_plan": ["Instagram Reels", "TikTok", "YouTube Shorts"],
        "script": script,
        "caption": caption,
        "cta": "Profildeki baglantidan ornekleri incele.",
        "hashtags": hashtags,
    }


def clean_model_text(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
    if text.lower().startswith("json"):
        text = text[4:].strip()
    return text


def parse_model_payload(text: str, topic: str) -> dict[str, Any]:
    text = clean_model_text(text)
    try:
        payload = json.loads(text)
        if isinstance(payload, dict):
            return payload
    except Exception:
        pass

    fallback = build_fallback_payload(topic)
    fallback["script"] = clamp_text(text, 4000) if text else fallback["script"]
    return fallback


def generate_with_gemini(topic: str, api_key: str) -> tuple[dict[str, Any], str]:
    models = [
        os.getenv("GEMINI_MODEL", "").strip(),
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite",
    ]
    models = [m for i, m in enumerate(models) if m and m not in models[:i]]

    prompt = (
        f"Konu: {topic}\n"
        "Bana Turkce, organik buyume odakli, guven veren ve satisa goturen bir icerik paketi uret.\n"
        "Sadece gecerli JSON dondur. Su alanlar zorunlu: format, channel_plan, script, caption, cta, hashtags.\n"
        "format alanı kisa video, carousel, linkedin_post veya email olabilir.\n"
        "script 30-45 saniyelik konusma metni olsun. caption 1-2 cumle olsun. cta tek cümle olsun.\n"
        "hashtags alanı liste olsun ve en fazla 5 etiket icersin.\n"
        "Ek alan olarak hook, angle ve offer ekleyebilirsin."
    )

    last_err: Exception | None = None
    for model in models:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        try:
            resp = requests.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=45,
            )
            resp.raise_for_status()
            data = resp.json()
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return parse_model_payload(raw_text, topic), model
        except Exception as exc:
            last_err = exc
            print(f"[warn] model={model} basarisiz: {exc}")

    fallback = build_fallback_payload(topic)
    fallback["generation_error"] = str(last_err) if last_err else "unknown error"
    return fallback, "fallback"


def build_daily_content(today: str, topic: str, source: str, payload: dict[str, Any]) -> dict[str, Any]:
    script = clamp_text(str(payload.get("script", "")).strip(), 4000)
    caption = clamp_text(str(payload.get("caption", "")).strip(), 500)
    cta = clamp_text(str(payload.get("cta", "")).strip(), 200)
    hashtags = payload.get("hashtags", [])
    if not isinstance(hashtags, list):
        hashtags = []
    hashtags = [clamp_text(str(tag).strip(), 40) for tag in hashtags if str(tag).strip()]
    hashtags = hashtags[:5]
    channel_plan = payload.get("channel_plan", build_channel_plan(payload))
    if not isinstance(channel_plan, list):
        channel_plan = build_channel_plan(payload)

    platform_variants = build_platform_variants({**payload, "topic": topic, "script": script, "caption": caption, "cta": cta, "hashtags": hashtags})

    return {
        "date": today,
        "source": source,
        "topic": topic,
        "format": payload.get("format", "short_video"),
        "angle": payload.get("angle", "organic growth"),
        "offer": payload.get("offer", "trusted automation and growth support"),
        "hook": payload.get("hook", script.split("\n", 1)[0] if script else ""),
        "script": script,
        "caption": caption,
        "cta": cta,
        "hashtags": hashtags,
        "channel_plan": channel_plan,
        "platform_variants": platform_variants,
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    idx = datetime.date.today().toordinal() % len(TOPICS)
    topic = TOPICS[idx]
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    payload: dict[str, Any]
    source = "fallback"
    if api_key:
        try:
            payload, model = generate_with_gemini(topic, api_key)
            source = f"gemini:{model}"
        except Exception as exc:
            print(f"[warn] fallback moduna gecildi: {exc}")
            payload = build_fallback_payload(topic)
    else:
        payload = build_fallback_payload(topic)

    daily = build_daily_content(today, topic, source, payload)

    out_dir = ensure_dir(Path("output"))
    out_file = out_dir / f"content_{today}.json"
    write_json(out_file, daily)
    print(f"[{source}] {out_file} yazildi.")


if __name__ == "__main__":
    main()
