from __future__ import annotations

import datetime
from collections import Counter
from pathlib import Path
from typing import Any

from runtime import ensure_dir, read_json, write_json, write_text


STATE_FILES = {
    "runs": Path("state") / "runs.json",
    "learnings": Path("state") / "learnings.json",
}


def _read(path: Path) -> Any:
    data = read_json(path, [])
    return data


def _avg(rows: list[dict[str, Any]], key: str) -> float:
    values = [float(row.get(key, 0) or 0) for row in rows if isinstance(row, dict)]
    return round(sum(values) / len(values), 2) if values else 0.0


def build_loop(
    runs: list[dict[str, Any]],
    manifest: dict[str, Any],
    revenue_pack: dict[str, Any],
    product_pack: dict[str, Any],
    strategy_pack: dict[str, Any],
) -> dict[str, Any]:
    recent = runs[-14:] if isinstance(runs, list) else []
    topic_counter = Counter(item.get("content_topic", "") for item in recent if isinstance(item, dict) and item.get("content_topic"))

    avg_content = _avg(recent, "content_quality")
    avg_review = _avg(recent, "content_review_score")
    avg_revenue = _avg(recent, "revenue_score")
    avg_strategy = _avg(recent, "strategy_score")
    avg_leads = _avg(recent, "lead_count")
    avg_deals = _avg(recent, "deals_count")
    avg_campaign_days = _avg(recent, "campaign_days")

    current_topic = str((manifest.get("content", {}) or {}).get("topic") or revenue_pack.get("focus_topic") or "organik büyüme")
    current_sector = str(revenue_pack.get("focus_sector") or (manifest.get("focus_plan", {}) or {}).get("top_sector") or "SME")
    revenue_lane = str(revenue_pack.get("primary_lane") or "service")
    strategy_score = int(strategy_pack.get("score", 0) or 0)
    revenue_score = int(revenue_pack.get("revenue_score", 0) or 0)
    review_score = int((manifest.get("content_review", {}) or {}).get("score", 0) or 0)
    product_count = len(product_pack.get("products", [])) if isinstance(product_pack.get("products", []), list) else 0

    lessons: list[str] = []
    if avg_review < avg_content:
        lessons.append("Review skoru content quality'nin altinda; hook ve CTA sadeleşmeli.")
    if avg_revenue < 60:
        lessons.append("Gelir odağı zayıf; tek teklif ve tek CTA ile ilerle.")
    if avg_leads > avg_deals:
        lessons.append("Lead var ama kapanış zayıf; follow-up sırası güçlendirilmeli.")
    if strategy_score >= 80 and revenue_score < 70:
        lessons.append("Strateji güçlü ama gelir üretimi zayıf; ürün paketi ve fiyat testi lazım.")
    if not lessons:
        lessons.append("Sistem dengeli; aynı odakla küçük iyileştirmeler yap.")

    keep = [
        f"Odak: {current_topic}",
        f"Sektör: {current_sector}",
        f"Gelir lane: {revenue_lane}",
        f"Ürün sayısı: {product_count}",
    ]
    stop = [
        "Dağınık niş açma",
        "Tek CTA yerine çok CTA kullanma",
        "Review düşükken kampanya şişirme",
    ]
    if review_score >= 85:
        stop.remove("Review düşükken kampanya şişirme")

    next_experiments = [
        "Aynı konunun 3 hook varyantını test et",
        "En iyi ürün için farklı fiyat noktaları dene",
        "Lead follow-up mesajını 2 tonla A/B test et",
    ]
    if revenue_lane == "product_launch":
        next_experiments.insert(0, "Ürün satış sayfasında tek fiyat vs bundle fiyatı test et")
    elif revenue_lane == "lead_followup":
        next_experiments.insert(0, "Takip mesajını 24 saat / 72 saat / 5 gün sıralamasıyla test et")

    focus_shift = "same_focus"
    if avg_revenue < 55:
        focus_shift = "increase_product_and_followup"
    elif avg_review < 70:
        focus_shift = "tighten_content_quality"
    elif avg_strategy >= 80 and avg_revenue >= 70:
        focus_shift = "scale_current_winner"

    return {
        "date": str(manifest.get("date") or datetime.date.today().isoformat()),
        "14d": {
            "avg_content_quality": avg_content,
            "avg_review_score": avg_review,
            "avg_revenue_score": avg_revenue,
            "avg_strategy_score": avg_strategy,
            "avg_leads": avg_leads,
            "avg_deals": avg_deals,
            "avg_campaign_days": avg_campaign_days,
            "run_count": len(recent),
        },
        "top_topics": topic_counter.most_common(10),
        "current_topic": current_topic,
        "current_sector": current_sector,
        "revenue_lane": revenue_lane,
        "strategy_score": strategy_score,
        "revenue_score": revenue_score,
        "review_score": review_score,
        "product_count": product_count,
        "lessons": lessons,
        "keep": keep,
        "stop": stop,
        "next_experiments": next_experiments,
        "focus_shift": focus_shift,
        "system_rule": "Tek niş + tek teklif + tek CTA + hızlı öğrenme.",
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    runs = _read(STATE_FILES["runs"])
    if not isinstance(runs, list):
        runs = []

    manifest = read_json(Path("output") / f"manifest_{today}.json", {})
    revenue_pack = read_json(Path("output") / f"revenue_optimizer_{today}.json", {})
    product_pack = read_json(Path("output") / f"product_factory_{today}.json", {})
    strategy_pack = read_json(Path("output") / f"strategy_report_{today}.json", {})

    manifest = manifest if isinstance(manifest, dict) else {}
    revenue_pack = revenue_pack if isinstance(revenue_pack, dict) else {}
    product_pack = product_pack if isinstance(product_pack, dict) else {}
    strategy_pack = strategy_pack if isinstance(strategy_pack, dict) else {}

    payload = build_loop(runs, manifest, revenue_pack, product_pack, strategy_pack)

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"learning_loop_{today}.json"
    md_path = out_dir / f"learning_loop_{today}.md"
    write_json(json_path, payload)
    write_json(STATE_FILES["learnings"], payload)

    lines = [f"# Learning Loop ({today})\n"]
    lines.append(f"- Focus shift: {payload['focus_shift']}")
    lines.append(f"- Revenue lane: {payload['revenue_lane']}")
    lines.append(f"- System rule: {payload['system_rule']}\n")
    lines.append("## Lessons")
    for item in payload.get("lessons", []):
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Keep")
    for item in payload.get("keep", []):
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Stop")
    for item in payload.get("stop", []):
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Next experiments")
    for item in payload.get("next_experiments", []):
        lines.append(f"- {item}")
    write_text(md_path, "\n".join(lines))
    print(f"Learning loop yazildi: {json_path}")


if __name__ == "__main__":
    main()
