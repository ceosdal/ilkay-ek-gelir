from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from runtime import ensure_dir, read_json, write_json, write_text


PLATFORMS = ["Instagram", "TikTok", "LinkedIn", "X", "YouTube Shorts", "Instagram", "LinkedIn"]
GOALS = ["awareness", "reach", "authority", "conversation", "trust", "conversion", "follow-up"]
FORMATS = ["short_video", "short_video", "text_post", "thread", "short_video", "carousel", "lead_post"]


def _read(path: Path) -> dict[str, Any]:
    data = read_json(path, {})
    return data if isinstance(data, dict) else {}


def build_campaign(manifest: dict[str, Any], voice_pack: dict[str, Any], review_pack: dict[str, Any]) -> dict[str, Any]:
    focus = manifest.get("focus_plan", {}) if isinstance(manifest, dict) else {}
    analytics = manifest.get("analytics", {}) if isinstance(manifest, dict) else {}
    voice = voice_pack.get("voice", {}) if isinstance(voice_pack, dict) else {}
    if not isinstance(focus, dict):
        focus = {}
    if not isinstance(analytics, dict):
        analytics = {}
    if not isinstance(voice, dict):
        voice = {}

    top_topic = str(focus.get("top_topic") or manifest.get("content", {}).get("topic", "organik büyüme")).strip()
    sector = str(focus.get("top_sector") or "SME").strip()
    tone = str(voice.get("tone", "güven veren, net")).strip()
    review_score = int(review_pack.get("score", 0) or 0)

    base_date = datetime.date.fromisoformat(str(manifest.get("date") or datetime.date.today().isoformat()))
    plan = []
    for idx in range(7):
        day = base_date + datetime.timedelta(days=idx + 1)
        platform = PLATFORMS[idx]
        goal = GOALS[idx]
        fmt = FORMATS[idx]

        if idx == 0:
            theme = f"{top_topic} için net ilk hook"
        elif idx == 1:
            theme = f"{sector} için sosyal kanıt"
        elif idx == 2:
            theme = "Problem / çözüm karşılaştırması"
        elif idx == 3:
            theme = "Soru-cevap ve güven sinyali"
        elif idx == 4:
            theme = f"{top_topic} üzerine mini case-study"
        elif idx == 5:
            theme = "Carousel ile karar kolaylaştırma"
        else:
            theme = "Lead kapanış ve takip"

        plan.append(
            {
                "day": day.isoformat(),
                "platform": platform,
                "format": fmt,
                "goal": goal,
                "theme": theme,
                "angle": f"{top_topic} | {sector} | {tone}",
                "primary_message": top_topic,
                "cta": "Kısa örnek için iletişime geç",
                "kpi": {
                    "primary": "saves" if platform in {"Instagram", "TikTok", "YouTube Shorts"} else "replies",
                    "secondary": "dm_starts" if idx >= 4 else "profile_clicks",
                },
            }
        )

    return {
        "date": str(manifest.get("date") or base_date.isoformat()),
        "top_topic": top_topic,
        "sector": sector,
        "tone": tone,
        "review_score": review_score,
        "campaign": plan,
        "overall_recommendation": analytics.get("recommendation", "Tek odak, tek CTA, tek kanal önceliği."),
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    manifest = _read(Path("output") / f"manifest_{today}.json")
    voice_pack = _read(Path("output") / f"brand_voice_{today}.json")
    review_pack = _read(Path("output") / f"content_review_{today}.json")

    payload = build_campaign(manifest, voice_pack, review_pack)
    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"campaign_plan_{today}.json"
    md_path = out_dir / f"campaign_plan_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Campaign Plan ({today})\n"]
    lines.append(f"- Topic: {payload['top_topic']}")
    lines.append(f"- Sector: {payload['sector']}")
    lines.append(f"- Tone: {payload['tone']}")
    lines.append(f"- Review score: {payload['review_score']}\n")
    for item in payload.get("campaign", []):
        lines.append(f"## {item.get('day', '')} | {item.get('platform', '')} | {item.get('format', '')}")
        lines.append(f"- Goal: {item.get('goal', '')}")
        lines.append(f"- Theme: {item.get('theme', '')}")
        lines.append(f"- Angle: {item.get('angle', '')}")
        lines.append(f"- CTA: {item.get('cta', '')}")
        kpi = item.get("kpi", {}) if isinstance(item.get("kpi", {}), dict) else {}
        lines.append(f"- KPI: {kpi.get('primary', '')} / {kpi.get('secondary', '')}\n")

    write_text(md_path, "\n".join(lines))
    print(f"Campaign plan yazildi: {json_path}")


if __name__ == "__main__":
    main()
