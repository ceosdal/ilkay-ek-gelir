from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from runtime import ensure_dir, write_json, write_text


DEFAULT_TIMES = {
    "Instagram": "12:30",
    "TikTok": "18:30",
    "LinkedIn": "09:00",
    "X": "10:00",
    "YouTube Shorts": "20:00",
}


def _pick_time(platform: str, day_index: int) -> str:
    base = DEFAULT_TIMES.get(platform, "11:00")
    hour, minute = [int(part) for part in base.split(":")]
    hour = max(6, min(22, hour + (day_index % 3) - 1))
    return f"{hour:02d}:{minute:02d}"


def build_schedule(payload: dict[str, Any], start_date: str | None = None) -> list[dict[str, Any]]:
    date_obj = datetime.date.fromisoformat(start_date) if start_date else datetime.date.today()
    variants = payload.get("platform_variants", {}) if isinstance(payload, dict) else {}
    if not isinstance(variants, dict):
        variants = {}

    schedule: list[dict[str, Any]] = []
    ordered = ["instagram", "tiktok", "linkedin", "x", "youtube_shorts"]
    for idx, key in enumerate(ordered):
        item = variants.get(key, {}) if isinstance(variants, dict) else {}
        if not isinstance(item, dict):
            item = {}
        platform = str(item.get("platform", key)).strip()
        publish_time = _pick_time(platform, idx)
        schedule.append(
            {
                "day_offset": idx,
                "date": (date_obj + datetime.timedelta(days=idx)).isoformat(),
                "platform": platform,
                "time": publish_time,
                "format": item.get("format", "post"),
                "hook": item.get("hook", ""),
            }
        )
    return schedule


def main() -> None:
    today = datetime.date.today().isoformat()
    input_path = Path("output") / f"content_{today}.json"
    if not input_path.exists():
        print(f"[warn] {input_path} bulunamadi.")
        return

    import json

    payload = json.loads(input_path.read_text(encoding="utf-8"))
    schedule = build_schedule(payload if isinstance(payload, dict) else {}, today)
    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"schedule_{today}.json"
    md_path = out_dir / f"schedule_{today}.md"
    write_json(json_path, {"date": today, "schedule": schedule})

    lines = [f"# Publishing Schedule ({today})\n"]
    for row in schedule:
        lines.append(f"- {row['date']} {row['time']} | {row['platform']} | {row['format']}")
    write_text(md_path, "\n".join(lines))
    print(f"Schedule yazildi: {json_path}")


if __name__ == "__main__":
    main()
