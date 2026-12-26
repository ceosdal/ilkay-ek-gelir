from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from runtime import ensure_dir, read_json, write_json, write_text


def _read(path: Path) -> dict[str, Any]:
    data = read_json(path, {})
    return data if isinstance(data, dict) else {}


def _best_product(product_pack: dict[str, Any]) -> dict[str, Any]:
    products = product_pack.get("products", []) if isinstance(product_pack, dict) else []
    if not isinstance(products, list) or not products:
        return {}
    sorted_products = sorted(
        [item for item in products if isinstance(item, dict)],
        key=lambda row: float(row.get("price_tl", 0) or 0),
        reverse=True,
    )
    return sorted_products[0] if sorted_products else {}


def build_plan(manifest: dict[str, Any], product_pack: dict[str, Any], strategy_pack: dict[str, Any]) -> dict[str, Any]:
    content_review = manifest.get("content_review", {}) if isinstance(manifest, dict) else {}
    healthcheck = manifest.get("healthcheck", {}) if isinstance(manifest, dict) else {}
    approvals = manifest.get("approvals", {}) if isinstance(manifest, dict) else {}
    outreach = manifest.get("outreach", {}) if isinstance(manifest, dict) else {}
    deals = manifest.get("deals", {}) if isinstance(manifest, dict) else {}
    focus = manifest.get("focus_plan", {}) if isinstance(manifest, dict) else {}
    campaign = manifest.get("campaign_plan", {}) if isinstance(manifest, dict) else {}
    strategy_report = manifest.get("strategy_report", {}) if isinstance(manifest, dict) else {}

    review_score = int(content_review.get("score", 0) or 0)
    strategy_score = int(strategy_report.get("score", 0) or strategy_pack.get("score", 0) or 0)
    lead_count = int(outreach.get("count", 0) or 0)
    deal_count = int(deals.get("count", 0) or 0)
    approval_pending = int(approvals.get("pending_count", 0) or 0)
    campaign_days = len(campaign.get("campaign", [])) if isinstance(campaign.get("campaign", []), list) else 0
    product_count = len(product_pack.get("products", [])) if isinstance(product_pack.get("products", []), list) else 0

    revenue_score = 45
    revenue_score += min(15, review_score // 8)
    revenue_score += min(10, strategy_score // 10)
    revenue_score += min(10, lead_count * 2)
    revenue_score += min(8, deal_count * 2)
    revenue_score += min(6, approval_pending)
    revenue_score += 4 if healthcheck.get("ok") else -8
    revenue_score = max(0, min(100, revenue_score))

    primary_lane = "service"
    if review_score < 75:
        primary_lane = "content_fix"
    elif lead_count >= 5 and deal_count < 3:
        primary_lane = "lead_followup"
    elif product_count > 0:
        primary_lane = "product_launch"
    elif strategy_score >= 80:
        primary_lane = "bundle_offer"

    best_product = _best_product(product_pack)
    best_product_name = best_product.get("name", "") if isinstance(best_product, dict) else ""

    actions = [
        {
            "priority": 1,
            "lane": primary_lane,
            "action": "Bugün tek bir gelir hattına odaklan",
            "why_now": "Dağınık hareket etmek yerine tek CTA ve tek teklif ile dönüşüm şansını artırır.",
            "channel": "Instagram DM / WhatsApp / LinkedIn",
            "kpi": "reply_rate",
        },
        {
            "priority": 2,
            "lane": "lead_followup",
            "action": "En sıcak 10 lead için kişiselleştirilmiş takip mesajı hazırla",
            "why_now": "Hazır ilgi, en hızlı nakde dönüşen sinyaldir.",
            "channel": "DM / Email",
            "kpi": "positive_replies",
        },
        {
            "priority": 3,
            "lane": "product_launch",
            "action": "İlk dijital ürününü düşük fiyatlı giriş paketi olarak aç",
            "why_now": "Hızlı karar verdiren düşük bariyerli ürün, ilk satışları hızlandırır.",
            "channel": "Shopify / Link in bio",
            "kpi": "checkouts",
        },
    ]

    if best_product_name:
        actions.insert(
            0,
            {
                "priority": 0,
                "lane": "product_launch",
                "action": f"Öncelik ürünü: {best_product_name}",
                "why_now": "En yüksek gelir potansiyeli olan ürünün etrafında içerik ve satış planı kurulur.",
                "channel": best_product.get("channel", "Shopify"),
                "kpi": "product_clicks",
            },
        )

    if approval_pending > 0:
        actions.insert(
            1,
            {
                "priority": 1,
                "lane": "approval",
                "action": "Yayın bekleyen içerikleri onay kuyruğundan geçir",
                "why_now": "Onaylanmamış içerik yayınlanmaz; akışı açmak gerekir.",
                "channel": "Approval queue",
                "kpi": "approved_items",
            },
        )

    focus_topic = str((focus or {}).get("top_topic") or manifest.get("content", {}).get("topic", "organik büyüme"))
    focus_sector = str((focus or {}).get("top_sector") or "SME")

    recommendation = (
        f"Bugün gelir odağı: {primary_lane}. "
        f"Konu: {focus_topic}. Sektör: {focus_sector}."
    )
    if revenue_score >= 80:
        recommendation += " Bu gün yeni ürün/test satış günü olmalı."
    elif revenue_score >= 60:
        recommendation += " Öncelik: lead follow-up ve küçük ürün lansmanı."
    else:
        recommendation += " Önce mesaj ve teklif netliğini güçlendir."

    return {
        "date": str(manifest.get("date") or datetime.date.today().isoformat()),
        "revenue_score": revenue_score,
        "primary_lane": primary_lane,
        "focus_topic": focus_topic,
        "focus_sector": focus_sector,
        "review_score": review_score,
        "strategy_score": strategy_score,
        "lead_count": lead_count,
        "deal_count": deal_count,
        "approval_pending": approval_pending,
        "campaign_days": campaign_days,
        "product_count": product_count,
        "best_product": best_product,
        "actions": actions,
        "recommendation": recommendation,
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    manifest = _read(Path("output") / f"manifest_{today}.json")
    product_pack = _read(Path("output") / f"product_factory_{today}.json")
    strategy_pack = _read(Path("output") / f"strategy_report_{today}.json")

    payload = build_plan(manifest, product_pack, strategy_pack)
    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"revenue_optimizer_{today}.json"
    md_path = out_dir / f"revenue_optimizer_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Revenue Optimizer ({today})\n"]
    lines.append(f"- Revenue score: {payload['revenue_score']}")
    lines.append(f"- Primary lane: {payload['primary_lane']}")
    lines.append(f"- Focus topic: {payload['focus_topic']}")
    lines.append(f"- Focus sector: {payload['focus_sector']}")
    lines.append(f"- Recommendation: {payload['recommendation']}\n")
    if payload.get("best_product"):
        lines.append("## Best product")
        lines.append(f"- Name: {payload['best_product'].get('name', '')}")
        lines.append(f"- Channel: {payload['best_product'].get('channel', '')}")
        lines.append(f"- Price TL: {payload['best_product'].get('price_tl', 0)}")
        lines.append("")
    lines.append("## Actions")
    for item in payload.get("actions", []):
        lines.append(f"- [{item.get('priority', 0)}] {item.get('action', '')}")
        lines.append(f"  - Why now: {item.get('why_now', '')}")
        lines.append(f"  - Channel: {item.get('channel', '')}")
        lines.append(f"  - KPI: {item.get('kpi', '')}")
    write_text(md_path, "\n".join(lines))
    print(f"Revenue optimizer yazildi: {json_path}")


if __name__ == "__main__":
    main()
