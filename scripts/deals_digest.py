import datetime
import json
import os
from pathlib import Path
import feedparser

def main() -> None:
    raw_feeds = os.getenv("DEAL_FEEDS", "").strip()
    feeds = [u.strip() for u in raw_feeds.split(",") if u.strip()]
    items = []

    for url in feeds:
        parsed = feedparser.parse(url)
        for entry in parsed.entries[:5]:
            items.append({
                "title": entry.get("title", "").strip(),
                "link": entry.get("link", "").strip(),
            })

    today = datetime.date.today().isoformat()
    out_file = Path("output") / f"deals_{today}.json"
    out_file.write_text(
        json.dumps({"date": today, "count": len(items), "items": items}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"{len(items)} firsat kaydi {out_file} dosyasina yazildi.")

if __name__ == "__main__":
    main()
