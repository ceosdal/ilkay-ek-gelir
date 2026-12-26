from __future__ import annotations

import csv
import datetime
from pathlib import Path
from typing import Any

from runtime import ensure_dir, normalize_whitespace, write_json, write_text


def _load_accounts(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append({k: normalize_whitespace(str(v or "")) for k, v in row.items()})
    return rows


def _is_active(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "y", "active"}


def build_registry(accounts: list[dict[str, Any]]) -> dict[str, Any]:
    active = [row for row in accounts if _is_active(row.get("active", ""))]
    inactive = [row for row in accounts if row not in active]

    by_platform: dict[str, list[dict[str, Any]]] = {}
    for row in accounts:
        platform = row.get("platform", "") or "Unknown"
        by_platform.setdefault(platform, []).append(row)

    missing_handle = [row for row in accounts if not row.get("handle")]
    missing_url = [row for row in accounts if not row.get("profile_url")]

    return {
        "total_accounts": len(accounts),
        "active_accounts": len(active),
        "inactive_accounts": len(inactive),
        "by_platform": by_platform,
        "missing_handle_count": len(missing_handle),
        "missing_url_count": len(missing_url),
        "accounts": accounts,
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    accounts = _load_accounts(Path("data/social_accounts.csv"))
    registry = build_registry(accounts)
    payload = {"date": today, **registry}

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"social_accounts_{today}.json"
    md_path = out_dir / f"social_accounts_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Social Accounts ({today})\n"]
    lines.append(f"- Total accounts: {registry['total_accounts']}")
    lines.append(f"- Active accounts: {registry['active_accounts']}")
    lines.append(f"- Missing handles: {registry['missing_handle_count']}")
    lines.append(f"- Missing profile URLs: {registry['missing_url_count']}\n")
    for platform, rows in registry["by_platform"].items():
        lines.append(f"## {platform}")
        for row in rows:
            status = "active" if _is_active(row.get("active", "")) else "inactive"
            lines.append(
                f"- {row.get('handle') or '[handle missing]'} | {row.get('profile_url') or '[url missing]'} | {status} | {row.get('purpose') or ''}"
            )
        lines.append("")

    write_text(md_path, "\n".join(lines))
    print(f"Social accounts registry yazildi: {json_path}")


if __name__ == "__main__":
    main()
