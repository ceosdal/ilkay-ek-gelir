from __future__ import annotations

import csv
import datetime
from pathlib import Path
from typing import Any

from runtime import ensure_dir, normalize_whitespace, read_json, write_json, write_text


def _load_csv(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append({k: normalize_whitespace(str(v or "")) for k, v in row.items()})
    return rows


def _pick_active_brands(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    active = [row for row in rows if row.get("active", "").lower() in {"1", "true", "yes", "y"}]
    if active:
        return active
    return rows[:3]


def main() -> None:
    today = datetime.date.today().isoformat()
    rows = _load_csv(Path("data/brands.csv"))
    payload = {
        "date": today,
        "brand_count": len(rows),
        "active_brands": _pick_active_brands(rows),
        "brands": rows,
        "note": "Brands CSV yoksa sistem tek marka varsayimiyla calisir; cok marka destegi eklendi.",
    }

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"brands_{today}.json"
    md_path = out_dir / f"brands_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Brand Registry ({today})\n"]
    if rows:
        for row in rows:
            lines.append(f"- {row.get('brand_name', 'brand')} | {row.get('industry', '-') } | {row.get('voice', '-')}")
    else:
        lines.append("- No brand file found; using default single-brand workflow.")
    write_text(md_path, "\n".join(lines))
    print(f"Brand registry yazildi: {json_path}")


if __name__ == "__main__":
    main()
