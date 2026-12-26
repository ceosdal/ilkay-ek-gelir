from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from runtime import clamp_text, ensure_dir, read_json, write_json, write_text


def _read(path: Path) -> dict[str, Any]:
    data = read_json(path, {})
    return data if isinstance(data, dict) else {}


def _base_topic(manifest: dict[str, Any]) -> str:
    focus = manifest.get("focus_plan", {}) if isinstance(manifest, dict) else {}
    content = manifest.get("content", {}) if isinstance(manifest, dict) else {}
    strategy = manifest.get("strategy_report", {}) if isinstance(manifest, dict) else {}
    for candidate in [focus.get("top_topic"), content.get("topic"), strategy.get("top_topic"), "organik büyüme"]:
        text = str(candidate or "").strip()
        if text:
            return text
    return "organik büyüme"


def _base_sector(manifest: dict[str, Any]) -> str:
    focus = manifest.get("focus_plan", {}) if isinstance(manifest, dict) else {}
    strategy = manifest.get("strategy_report", {}) if isinstance(manifest, dict) else {}
    for candidate in [focus.get("top_sector"), strategy.get("top_sector"), "SME"]:
        text = str(candidate or "").strip()
        if text:
            return text
    return "SME"


def build_products(manifest: dict[str, Any], voice_pack: dict[str, Any], review_pack: dict[str, Any]) -> dict[str, Any]:
    voice = voice_pack.get("voice", {}) if isinstance(voice_pack, dict) else {}
    if not isinstance(voice, dict):
        voice = {}

    topic = _base_topic(manifest)
    sector = _base_sector(manifest)
    tone = str(voice.get("tone", "güven veren, net, premium ama samimi")).strip()
    review_score = int(review_pack.get("score", 0) or 0)
    strategy_score = int((manifest.get("strategy_report", {}) or {}).get("score", 0) or 0)
    lead_count = int((manifest.get("outreach", {}) or {}).get("count", 0) or 0)
    deal_count = int((manifest.get("deals", {}) or {}).get("count", 0) or 0)

    premium_boost = 1 if strategy_score >= 80 else 0
    trust_boost = 1 if review_score >= 80 else 0
    urgency_boost = 1 if lead_count > deal_count else 0

    products = [
        {
            "name": f"{topic} Hızlı Başlangıç Paketi",
            "format": "done-for-you service",
            "audience": sector,
            "promise": f"{sector} için {topic} etrafında hızlı kurulum, içerik ve satış mesajı paketi",
            "includes": [
                "1 niş seçimi",
                "3 içerik hook'u",
                "1 DM / teklif taslağı",
                "1 haftalık mini plan",
            ],
            "price_tl": 2490 + premium_boost * 510,
            "channel": "Instagram DM / WhatsApp",
            "sales_hook": f"{tone} bir başlangıçla 7 günde görünür bir sistem kur",
            "launch_steps": [
                "Örnek post paylaş",
                "Önce / sonra çıktısı göster",
                "Kısa form ile başvuru al",
            ],
        },
        {
            "name": f"{topic} İçerik Şablon Seti",
            "format": "digital product",
            "audience": f"{sector} kurucuları ve solo girişimciler",
            "promise": "Her gün sıfırdan düşünmeden üretim yapmayı sağlayan şablon paketi",
            "includes": [
                "Carousel şablonları",
                "Short video hook kalıpları",
                "CTA bankası",
                "Hashtag / başlık varyantları",
            ],
            "price_tl": 490 + trust_boost * 210,
            "channel": "Gumroad / Shopify / Link in bio",
            "sales_hook": "Kopyala, yapıştır, yayınla",
            "launch_steps": [
                "3 örnek ekran görüntüsü hazırla",
                "Mini demo PDF yayınla",
                "İlk 10 kullanıcıya giriş fiyatı ver",
            ],
        },
        {
            "name": f"{topic} Growth Sprint Bundle",
            "format": "bundle",
            "audience": f"{sector} için hızlı büyüme isteyen ekipler",
            "promise": "İçerik + lead + teklif + takip paketini tek bundle olarak toplar",
            "includes": [
                "Hızlı başlangıç paketi",
                "Şablon seti",
                "Takip mesajları",
                "7 günlük kampanya planı",
            ],
            "price_tl": 3990 + urgency_boost * 610,
            "channel": "Shopify mağaza / manuel kapatma",
            "sales_hook": "Tek tek uğraşmak yerine tek paket al",
            "launch_steps": [
                "Bundle sayfası oluştur",
                "İki farklı fiyat testi yap",
                "Kısıtlı kontenjan vurgula",
            ],
        },
    ]

    return {
        "date": str(manifest.get("date") or datetime.date.today().isoformat()),
        "topic": topic,
        "sector": sector,
        "tone": tone,
        "review_score": review_score,
        "strategy_score": strategy_score,
        "lead_count": lead_count,
        "deal_count": deal_count,
        "products": products,
        "primary_product": products[0],
        "recommended_launch": "Önce hizmet paketini sat, sonra dijital ürünü düşük fiyatla aç, ardından bundle'a yükselt.",
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    manifest = _read(Path("output") / f"manifest_{today}.json")
    voice_pack = _read(Path("output") / f"brand_voice_{today}.json")
    review_pack = _read(Path("output") / f"content_review_{today}.json")

    payload = build_products(manifest, voice_pack, review_pack)
    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"product_factory_{today}.json"
    md_path = out_dir / f"product_factory_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Product Factory ({today})\n"]
    lines.append(f"- Topic: {payload['topic']}")
    lines.append(f"- Sector: {payload['sector']}")
    lines.append(f"- Tone: {payload['tone']}")
    lines.append(f"- Review score: {payload['review_score']}")
    lines.append(f"- Strategy score: {payload['strategy_score']}\n")
    for item in payload.get("products", []):
        lines.append(f"## {item.get('name', '')}")
        lines.append(f"- Format: {item.get('format', '')}")
        lines.append(f"- Audience: {item.get('audience', '')}")
        lines.append(f"- Promise: {item.get('promise', '')}")
        lines.append(f"- Price TL: {item.get('price_tl', 0)}")
        lines.append(f"- Channel: {item.get('channel', '')}")
        lines.append(f"- Hook: {item.get('sales_hook', '')}")
        lines.append("")
    lines.append(f"## Recommendation\n- {payload['recommended_launch']}")
    write_text(md_path, "\n".join(lines))
    print(f"Product factory yazildi: {json_path}")


if __name__ == "__main__":
    main()
