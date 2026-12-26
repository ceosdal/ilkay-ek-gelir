from __future__ import annotations

import csv
import datetime
import json
from pathlib import Path
from typing import Any

from quality_gate import score_lead
from runtime import clamp_text, ensure_dir, normalize_whitespace, write_json, write_text


def safe_value(row: dict[str, Any], key: str) -> str:
    return normalize_whitespace(str(row.get(key, "") or ""))


def recommended_channel(sector: str, gap: str) -> str:
    text = f"{sector} {gap}".lower()
    if any(keyword in text for keyword in ["shopify", "e-ticaret", "magaza", "ürün", "urun"]):
        return "Instagram DM"
    if any(keyword in text for keyword in ["danisman", "ajans", "yazilim", "software", "b2b", "linkedin"]):
        return "LinkedIn"
    if any(keyword in text for keyword in ["klinik", "dis", "estetik", "muayene", "hizmet"]):
        return "WhatsApp"
    return "Email"


def build_pitch(row: dict[str, Any]) -> str:
    name = safe_value(row, "isletme_adi") or "ekibiniz"
    sector = safe_value(row, "sektor")
    district = safe_value(row, "ilce")
    gap = safe_value(row, "eksik")
    channel = recommended_channel(sector, gap)
    return (
        f"Merhaba {name} ekibi, {district} bolgesindeki {sector.lower() or 'isletme'} aramalarinda "
        f"on plana cikmanizi zorlastiran nokta: {gap or 'görünürlük eksikliği'}. "
        f"Size 1 haftalik, {channel} odakli hizli bir icerik + iletişim paketi hazirlayabilirim. "
        "Uygun olursa kisa bir ornek gondereyim."
    )


def build_variants(row: dict[str, Any]) -> list[dict[str, str]]:
    name = safe_value(row, "isletme_adi") or "ekibiniz"
    sector = safe_value(row, "sektor") or "isletme"
    district = safe_value(row, "ilce")
    gap = safe_value(row, "eksik") or "görünürlük eksikliği"
    channel = recommended_channel(sector, gap)

    return [
        {
            "title": "Kısa",
            "text": clamp_text(
                f"Merhaba {name}, {district} tarafında {sector.lower()} için {gap} fark ettim. {channel} odaklı 1 haftalık hızlı bir paket hazırlayabilirim.",
                320,
            ),
        },
        {
            "title": "Değer",
            "text": clamp_text(
                f"Merhaba {name} ekibi, {district} bölgesinde {sector.lower()} aramalarında görünürlüğünüzü artıracak kısa bir içerik ve iletişim planı hazırladım. {gap} üzerine odaklanarak hızlıca örnek paylaşabilirim.",
                380,
            ),
        },
        {
            "title": "Yumuşak",
            "text": clamp_text(
                f"Merhaba {name}, {district} için küçük bir fırsat not ettim. {sector.lower()} tarafında {gap} çözülürse sonuçlar hızlanabilir. Uygun olursa örnek bir taslak göndereyim.",
                320,
            ),
        },
    ]


def main() -> None:
    today = datetime.date.today().isoformat()
    csv_path = Path("data/leads.csv")
    leads: list[dict[str, Any]] = []

    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if not any(normalize_whitespace(str(v or "")) for v in row.values()):
                    continue

                item = {
                    "isletme_adi": safe_value(row, "isletme_adi"),
                    "sektor": safe_value(row, "sektor"),
                    "ilce": safe_value(row, "ilce"),
                    "eksik": safe_value(row, "eksik"),
                    "iletisim": safe_value(row, "iletisim"),
                }
                quality = score_lead(item)
                item.update(
                    {
                        "quality": quality,
                        "recommended_channel": recommended_channel(item["sektor"], item["eksik"]),
                        "teklif": build_pitch(item),
                        "message_variants": build_variants(item),
                    }
                )
                leads.append(item)

    leads.sort(key=lambda x: x.get("quality", {}).get("score", 0), reverse=True)

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"outreach_{today}.json"
    payload = {"date": today, "count": len(leads), "leads": leads}
    write_json(json_path, payload)

    md_lines = [f"# Yerel Isletme Teklif Taslaklari ({today})\n"]
    for item in leads:
        md_lines.append(f"## {item['isletme_adi'] or 'Isletme'} ({item['ilce'] or '-'} - {item['sektor'] or '-'})")
        md_lines.append(f"- Iletisim: {item['iletisim'] or '-'}")
        md_lines.append(f"- Skor: {item.get('quality', {}).get('score', 0)}")
        md_lines.append(f"- Kanal: {item.get('recommended_channel', '-')}")
        md_lines.append(f"- Teklif: {item['teklif']}\n")
        variants = item.get("message_variants", [])
        for variant in variants:
            md_lines.append(f"  - {variant['title']}: {variant['text']}")
        md_lines.append("")

    md_path = out_dir / f"outreach_{today}.md"
    write_text(md_path, "\n".join(md_lines))
    print(f"{len(leads)} isletme icin teklif uretildi: {json_path}, {md_path}")


if __name__ == "__main__":
    main()
