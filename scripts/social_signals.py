from __future__ import annotations

import datetime
import os
from pathlib import Path
from typing import Any

import feedparser

from runtime import clamp_text, ensure_dir, normalize_whitespace, write_json, write_text
from state_store import remember_signals


DEFAULT_KEYWORDS = [
    "shopify",
    "reels",
    "linkedin",
    "lead",
    "automation",
    "tiktok",
    "instagram",
    "ai",
    "content",
    "sales",
    "growth",
]


def _load_keywords() -> list[str]:
    raw = os.getenv("TREND_KEYWORDS", "").strip()
    if raw:
        items = [normalize_whitespace(item) for item in raw.split(",") if normalize_whitespace(item)]
        return items or DEFAULT_KEYWORDS

    keyword_file = Path("data/trend_keywords.txt")
    if keyword_file.exists():
        items = [normalize_whitespace(line) for line in keyword_file.read_text(encoding="utf-8").splitlines() if normalize_whitespace(line)]
        if items:
            return items
    return DEFAULT_KEYWORDS


def _load_feeds() -> list[str]:
    env_values = []
    for var in ["SOCIAL_FEEDS", "TREND_FEEDS", "DEAL_FEEDS"]:
        raw = os.getenv(var, "").strip()
        if raw:
            env_values.extend([item.strip() for item in raw.split(",") if item.strip()])
    if env_values:
        return env_values

    source_file = Path("data/trend_feeds.txt")
    if source_file.exists():
        items = [normalize_whitespace(line) for line in source_file.read_text(encoding="utf-8").splitlines() if normalize_whitespace(line)]
        if items:
            return items
    return []


def _score_text(text: str, keywords: list[str]) -> dict[str, Any]:
    lower = text.lower()
    matched = [kw for kw in keywords if kw.lower() in lower]
    score = 20 + len(matched) * 12
    if any(term in lower for term in ["how to", "guide", "template", "checklist", "free", "build"]):
        score += 8
    return {"score": min(100, score), "matched_keywords": matched}


def _build_action(topic: str) -> str:
    lower = topic.lower()
    if any(k in lower for k in ["shopify", "e-ticaret", "commerce", "store"]):
        return "Bu konuyu 30 saniyelik urun kaniti videosuna cevir."
    if any(k in lower for k in ["linkedin", "lead", "b2b"]):
        return "Bunu bir LinkedIn lead magnet postuna ve DM teklifine dönüştür."
    if any(k in lower for k in ["instagram", "reels", "tiktok", "shorts"]):
        return "Bunu kisa video kancasi ve ilk 3 saniye akisi olarak paketle."
    return "Bunu tek fayda / tek kanit / tek CTA formatina indir."


def main() -> None:
    today = datetime.date.today().isoformat()
    keywords = _load_keywords()
    feeds = _load_feeds()

    signals: list[dict[str, Any]] = []
    for url in feeds:
        parsed = feedparser.parse(url)
        for entry in parsed.entries[:10]:
            title = normalize_whitespace(str(entry.get("title", "") or ""))
            summary = normalize_whitespace(str(entry.get("summary", "") or entry.get("description", "") or ""))
            published = normalize_whitespace(str(entry.get("published", "") or entry.get("updated", "") or ""))
            source_text = f"{title} {summary}"
            score_info = _score_text(source_text, keywords)
            signals.append(
                {
                    "title": title,
                    "summary": clamp_text(summary, 260),
                    "published": published,
                    "source": url,
                    "score": score_info["score"],
                    "matched_keywords": score_info["matched_keywords"],
                    "recommended_action": _build_action(source_text),
                }
            )

    if not signals:
        for keyword in keywords[:8]:
            signals.append(
                {
                    "title": f"{keyword} trend opportunity",
                    "summary": f"{keyword} etrafinda bir içerik ve teklif fırsatı bulunabilir.",
                    "published": today,
                    "source": "local_keyword_fallback",
                    "score": 40,
                    "matched_keywords": [keyword],
                    "recommended_action": _build_action(keyword),
                }
            )

    signals.sort(key=lambda item: item.get("score", 0), reverse=True)
    top_topics = []
    seen = set()
    for item in signals:
        title = item.get("title", "")
        key = title.lower().strip()
        if key and key not in seen:
            seen.add(key)
            top_topics.append(title)
        if len(top_topics) >= 10:
            break

    payload = {
        "date": today,
        "keyword_source": keywords,
        "count": len(signals),
        "top_topics": top_topics,
        "signals": signals,
    }

    remember_signals(signals)

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"signals_{today}.json"
    md_path = out_dir / f"signals_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Social Signal Radar ({today})\n"]
    for item in signals[:20]:
        lines.append(f"## {item['title'] or 'Baslik yok'}")
        lines.append(f"- Skor: {item['score']}")
        lines.append(f"- Kaynak: {item['source']}")
        lines.append(f"- Eslestigi anahtarlar: {', '.join(item.get('matched_keywords', [])) or '-'}")
        lines.append(f"- Aksiyon: {item['recommended_action']}")
        if item.get('summary'):
            lines.append(f"- Ozet: {item['summary']}")
        lines.append("")
    write_text(md_path, "\n".join(lines))
    print(f"{len(signals)} signal yazildi: {json_path}")


if __name__ == "__main__":
    main()
