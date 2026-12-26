from __future__ import annotations

import datetime
import json
import os
from pathlib import Path
from typing import Any

import feedparser

from quality_gate import score_deal
from runtime import clamp_text, ensure_dir, normalize_whitespace, write_json, write_text


def parse_feed_entry(entry: Any, source_url: str) -> dict[str, Any]:
    title = normalize_whitespace(str(entry.get("title", "") or ""))
    link = normalize_whitespace(str(entry.get("link", "") or ""))
    summary = normalize_whitespace(str(entry.get("summary", "") or entry.get("description", "") or ""))
    published = normalize_whitespace(str(entry.get("published", "") or entry.get("updated", "") or ""))
    return {
        "title": title,
        "link": link,
        "summary": clamp_text(summary, 260),
        "published": published,
        "source": source_url,
    }


def main() -> None:
    raw_feeds = os.getenv("DEAL_FEEDS", "").strip()
    feeds = [u.strip() for u in raw_feeds.split(",") if u.strip()]
    items: list[dict[str, Any]] = []

    for url in feeds:
        parsed = feedparser.parse(url)
        for entry in parsed.entries[:8]:
            item = parse_feed_entry(entry, url)
            item["quality"] = score_deal(item)
            items.append(item)

    items.sort(key=lambda row: row.get("quality", {}).get("score", 0), reverse=True)

    today = datetime.date.today().isoformat()
    out_dir = ensure_dir(Path("output"))
    out_file = out_dir / f"deals_{today}.json"
    payload = {"date": today, "count": len(items), "items": items}
    write_json(out_file, payload)

    md_lines = [f"# Firsat Akisi ({today})\n"]
    for item in items:
        md_lines.append(f"## {item['title'] or 'Baslik yok'}")
        md_lines.append(f"- Kaynak: {item['source'] or '-'}")
        md_lines.append(f"- Tarih: {item['published'] or '-'}")
        md_lines.append(f"- Skor: {item.get('quality', {}).get('score', 0)}")
        if item.get("summary"):
            md_lines.append(f"- Ozet: {item['summary']}")
        if item.get("link"):
            md_lines.append(f"- Link: {item['link']}")
        md_lines.append("")

    md_path = out_dir / f"deals_{today}.md"
    write_text(md_path, "\n".join(md_lines))
    print(f"{len(items)} firsat kaydi {out_file} dosyasina yazildi.")


if __name__ == "__main__":
    main()
