from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from runtime import ensure_dir, read_json, write_json, write_text
from state_store import remember_plans


PLATFORM_SEQUENCE = ["Instagram", "TikTok", "LinkedIn", "X", "YouTube Shorts", "Instagram", "LinkedIn"]
FORMAT_SEQUENCE = ["reel", "short_video", "text_post", "thread", "short_video", "carousel", "lead_post"]
GOAL_SEQUENCE = [
    "awareness",
    "attention",
    "authority",
    "conversation",
    "reach",
    "trust",
    "conversion",
]


def _top_item(items: Any, default: str) -> str:
    if isinstance(items, list) and items:
        first = items[0]
        if isinstance(first, (list, tuple)) and first:
            candidate = str(first[0]).strip()
            if candidate:
                return candidate
        if isinstance(first, dict):
            for key in ["topic", "sector", "source", "title"]:
                candidate = str(first.get(key, "")).strip()
                if candidate:
                    return candidate
        candidate = str(first).strip()
        if candidate:
            return candidate
    return default


def build_focus_plan(analytics: dict[str, Any], manifest: dict[str, Any]) -> dict[str, Any]:
    content = manifest.get("content", {}) if isinstance(manifest, dict) else {}
    if not isinstance(content, dict):
        content = {}

    top_topic = str(content.get("topic", "")).strip() or _top_item(analytics.get("top_topics", []), "organik büyüme")
    top_sector = _top_item(analytics.get("top_sectors", []), "SME")
    top_signal_source = _top_item(analytics.get("top_signal_sources", []), "manual")
    recommendation = str(analytics.get("recommendation", "")).strip() or "En güçlü sinyalin etrafında içerik yoğunlaştır."
    lead_count = int(manifest.get("outreach", {}).get("count", 0) or 0)
    deal_count = int(manifest.get("deals", {}).get("count", 0) or 0)

    base_date = datetime.date.fromisoformat(str(manifest.get("date") or datetime.date.today().isoformat()))
    plan = []
    for idx in range(7):
        platform = PLATFORM_SEQUENCE[idx]
        fmt = FORMAT_SEQUENCE[idx]
        goal = GOAL_SEQUENCE[idx]
        day = base_date + datetime.timedelta(days=idx + 1)
        angle = f"{top_topic} | {top_sector} | {goal}"
        if idx == 0:
            action = f"İlk test: {top_topic} etrafında 1 güçlü hook ve 1 CTA üret."
        elif idx == 1:
            action = "En iyi performanslı hook'u kısa video varyantına çevir."
        elif idx == 2:
            action = f"LinkedIn'de {top_sector} için güven veren case-study paylaş."
        elif idx == 3:
            action = f"{top_signal_source} sinyalinden gelen fırsatı kısa thread'e çevir."
        elif idx == 4:
            action = "YouTube Shorts için aynı mesajı hızlı kanıt formatına dönüştür."
        elif idx == 5:
            action = "Carousel ile 5 slaytta problemi, çözümü ve CTA'yı anlat."
        else:
            action = f"Lead odaklı kapanış: {lead_count} lead ve {deal_count} fırsat üzerinden teklif teklifini sadeleştir."

        plan.append(
            {
                "day": day.isoformat(),
                "platform": platform,
                "format": fmt,
                "goal": goal,
                "theme": top_topic,
                "sector": top_sector,
                "angle": angle,
                "action": action,
                "kpi": {
                    "primary": "saves" if platform in {"Instagram", "TikTok", "YouTube Shorts"} else "replies",
                    "secondary": "profile_clicks" if idx < 4 else "dm_starts",
                },
            }
        )

    return {
        "date": str(manifest.get("date") or base_date.isoformat()),
        "top_topic": top_topic,
        "top_sector": top_sector,
        "top_signal_source": top_signal_source,
        "recommendation": recommendation,
        "plan": plan,
        "lead_count": lead_count,
        "deal_count": deal_count,
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    analytics_path = Path("output") / f"analytics_{today}.json"
    manifest_path = Path("output") / f"manifest_{today}.json"

    analytics = read_json(analytics_path, {})
    manifest = read_json(manifest_path, {})
    analytics = analytics if isinstance(analytics, dict) else {}
    manifest = manifest if isinstance(manifest, dict) else {}

    payload = build_focus_plan(analytics, manifest)
    remember_plans([{"topic": payload.get("top_topic", ""), "sector": payload.get("top_sector", ""), "source": payload.get("top_signal_source", "") }])

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"focus_plan_{today}.json"
    md_path = out_dir / f"focus_plan_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Focus Plan ({today})\n"]
    lines.append(f"- Top topic: {payload['top_topic']}")
    lines.append(f"- Top sector: {payload['top_sector']}")
    lines.append(f"- Recommendation: {payload['recommendation']}\n")
    for item in payload.get("plan", []):
        lines.append(f"## {item.get('day', '')} | {item.get('platform', '')} | {item.get('format', '')}")
        lines.append(f"- Goal: {item.get('goal', '')}")
        lines.append(f"- Angle: {item.get('angle', '')}")
        lines.append(f"- Action: {item.get('action', '')}")
        kpi = item.get("kpi", {}) if isinstance(item.get("kpi", {}), dict) else {}
        lines.append(f"- KPI: {kpi.get('primary', '')} / {kpi.get('secondary', '')}\n")

    write_text(md_path, "\n".join(lines))
    print(f"Focus plan yazildi: {json_path}")


if __name__ == "__main__":
    main()
