from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from runtime import ensure_dir, read_json, write_json, write_text


def _load_json(prefix: str, today: str) -> dict[str, Any]:
    path = Path("output") / f"{prefix}_{today}.json"
    data = read_json(path, {})
    return data if isinstance(data, dict) else {}


def build_publish_plan(content: dict[str, Any], schedule: dict[str, Any], repurpose: dict[str, Any]) -> dict[str, Any]:
    variants = content.get("platform_variants", {}) if isinstance(content, dict) else {}
    if not isinstance(variants, dict):
        variants = {}

    schedule_rows = schedule.get("schedule", []) if isinstance(schedule, dict) else []
    if not isinstance(schedule_rows, list):
        schedule_rows = []

    items: list[dict[str, Any]] = []
    for row in schedule_rows:
        if not isinstance(row, dict):
            continue
        key_map = {
            "Instagram": "instagram",
            "TikTok": "tiktok",
            "LinkedIn": "linkedin",
            "X": "x",
            "YouTube Shorts": "youtube_shorts",
        }
        variant = variants.get(key_map.get(str(row.get("platform", "")), ""), {}) if isinstance(variants, dict) else {}
        if not isinstance(variant, dict):
            variant = {}

        items.append(
            {
                "platform": row.get("platform", ""),
                "date": row.get("date", ""),
                "time": row.get("time", ""),
                "format": row.get("format", variant.get("format", "post")),
                "title": content.get("topic", ""),
                "hook": variant.get("hook", content.get("hook", "")),
                "caption": variant.get("caption", content.get("caption", "")),
                "cta": variant.get("cta", content.get("cta", "")),
                "hashtags": variant.get("hashtags", content.get("hashtags", [])),
                "visual_direction": variant.get("visual_direction", ""),
                "status": "ready",
            }
        )

    return {
        "topic": content.get("topic", ""),
        "format": content.get("format", "short_video"),
        "item_count": len(items),
        "items": items,
        "repurpose_preview": repurpose,
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    content = _load_json("content", today)
    schedule = _load_json("schedule", today)
    repurpose = _load_json("repurpose", today)
    plan = build_publish_plan(content, schedule, repurpose)

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"publish_plan_{today}.json"
    md_path = out_dir / f"publish_plan_{today}.md"
    write_json(json_path, plan)

    lines = [f"# Publish Plan ({today})\n"]
    for item in plan.get("items", []):
        lines.append(f"## {item.get('platform', '')} | {item.get('date', '')} {item.get('time', '')}")
        lines.append(f"- Hook: {item.get('hook', '')}")
        lines.append(f"- Caption: {item.get('caption', '')}")
        lines.append(f"- CTA: {item.get('cta', '')}")
        lines.append(f"- Hashtags: {', '.join(item.get('hashtags', [])) if isinstance(item.get('hashtags', []), list) else ''}\n")
    write_text(md_path, "\n".join(lines))
    print(f"Publish plan yazildi: {json_path}")


if __name__ == "__main__":
    main()
