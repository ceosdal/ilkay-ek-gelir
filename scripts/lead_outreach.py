import csv
import datetime
import json
from pathlib import Path

def build_pitch(row: dict) -> str:
    name = row.get("isletme_adi", "").strip()
    sector = row.get("sektor", "").strip()
    district = row.get("ilce", "").strip()
    gap = row.get("eksik", "").strip()
    return (
        f"Merhaba {name} ekibi, {district} bolgesindeki {sector.lower()} aramalarinda "
        f"on plana cikabileceginiz bir detay fark ettim: {gap}. "
        "Isterseniz 1 haftalik Google Haritalar + hazir yanit/icerik taslagini "
        "hizlica toparlayip size teslim edebilirim. Uygun olursaniz kisa bir ornek gondereyim."
    )

def main() -> None:
    today = datetime.date.today().isoformat()
    csv_path = Path("data/leads.csv")
    leads = []

    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if not any(v.strip() for v in row.values() if v):
                    continue
                leads.append({
                    "isletme_adi": row.get("isletme_adi", "").strip(),
                    "sektor": row.get("sektor", "").strip(),
                    "ilce": row.get("ilce", "").strip(),
                    "eksik": row.get("eksik", "").strip(),
                    "iletisim": row.get("iletisim", "").strip(),
                    "teklif": build_pitch(row),
                })

    out_dir = Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / f"outreach_{today}.json"
    json_path.write_text(
        json.dumps({"date": today, "count": len(leads), "leads": leads}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    md_lines = [f"# Yerel Isletme Teklif Taslaklari ({today})\n"]
    for item in leads:
        md_lines.append(f"## {item['isletme_adi']} ({item['ilce']} - {item['sektor']})")
        md_lines.append(f"- Iletisim: {item['iletisim']}")
        md_lines.append(f"- Teklif: {item['teklif']}\n")

    md_path = out_dir / f"outreach_{today}.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"{len(leads)} isletme icin teklif uretildi: {json_path}, {md_path}")

if __name__ == "__main__":
    main()