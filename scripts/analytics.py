from __future__ import annotations

import datetime
from collections import Counter
from pathlib import Path
from typing import Any

from runtime import ensure_dir, read_json, write_json, write_text


STATE_FILES = {
    "runs": Path("state") / "runs.json",
    "topics": Path("state") / "topics.json",
    "leads": Path("state") / "leads.json",
    "deals": Path("state") / "deals.json",
    "signals": Path("state") / "signals.json",
}


def _list_payload(path: Path) -> list[dict[str, Any]]:
    data = read_json(path, [])
    return data if isinstance(data, list) else []


def _score_average(items: list[dict[str, Any]], key: str = "content_quality") -> float:
    values = [float(item.get(key, 0) or 0) for item in items if isinstance(item, dict)]
    return round(sum(values) / len(values), 2) if values else 0.0


def main() -> None:
    today = datetime.date.today().isoformat()
    runs = _list_payload(STATE_FILES["runs"])
    topics = _list_payload(STATE_FILES["topics"])
    leads = _list_payload(STATE_FILES["leads"])
    deals = _list_payload(STATE_FILES["deals"])
    signals = _list_payload(STATE_FILES["signals"])

    topic_counter = Counter(item.get("topic", "") for item in topics if isinstance(item, dict) and item.get("topic"))
    sector_counter = Counter(item.get("sektor", "") for item in leads if isinstance(item, dict) and item.get("sektor"))
    source_counter = Counter(item.get("source", "") for item in signals if isinstance(item, dict) and item.get("source"))
    deal_titles = Counter(item.get("title", "") for item in deals if isinstance(item, dict) and item.get("title"))

    recent_runs = runs[-14:] if isinstance(runs, list) else []
    avg_content_score = _score_average(recent_runs, "content_quality")
    avg_deals = round(sum(float(item.get("deals_count", 0) or 0) for item in recent_runs) / len(recent_runs), 2) if recent_runs else 0.0
    avg_leads = round(sum(float(item.get("lead_count", 0) or 0) for item in recent_runs) / len(recent_runs), 2) if recent_runs else 0.0

    payload = {
        "date": today,
        "14d": {
            "run_count": len(recent_runs),
            "avg_content_score": avg_content_score,
            "avg_deals": avg_deals,
            "avg_leads": avg_leads,
        },
        "top_topics": topic_counter.most_common(10),
        "top_sectors": sector_counter.most_common(10),
        "top_signal_sources": source_counter.most_common(10),
        "top_deal_titles": deal_titles.most_common(10),
        "recommendation": "En guclu sinyal, en yuksek quality score alan konu ve sektöre odaklan; sonraki 7 gunu onun etrafinda kur.",
    }

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"analytics_{today}.json"
    md_path = out_dir / f"analytics_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Analytics Snapshot ({today})\n"]
    lines.append(f"- 14 gun ortalama icerik skoru: {avg_content_score}")
    lines.append(f"- 14 gun ortalama fırsat sayisi: {avg_deals}")
    lines.append(f"- 14 gun ortalama lead sayisi: {avg_leads}\n")
    lines.append("## Top Topics")
    for topic, count in payload["top_topics"][:10]:
        lines.append(f"- {topic}: {count}")
    lines.append("")
    lines.append("## Top Sectors")
    for sector, count in payload["top_sectors"][:10]:
        lines.append(f"- {sector}: {count}")
    lines.append("")
    lines.append(f"## Recommendation\n- {payload['recommendation']}")
    write_text(md_path, "\n".join(lines))
    print(f"Analytics yazildi: {json_path}")


if __name__ == "__main__":
    main()
