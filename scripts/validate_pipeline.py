from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from runtime import read_json, write_text

REQUIRED_FILES = [
    "brands",
    "signals",
    "content",
    "repurpose",
    "schedule",
    "publish_plan",
    "deals",
    "outreach",
    "inbox",
    "approval_queue",
    "analytics",
    "manifest",
    "daily_summary",
]


def _path(prefix: str, today: str) -> Path:
    suffix = "md" if prefix in {"daily_summary", "approval_queue", "signals", "content", "repurpose", "schedule", "publish_plan", "deals", "outreach", "inbox", "analytics", "brands"} else "json"
    if prefix == "daily_summary":
        return Path("output") / f"daily_summary_{today}.md"
    return Path("output") / f"{prefix}_{today}.json"


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def validate(today: str) -> dict[str, Any]:
    output_dir = Path("output")
    manifest = read_json(output_dir / f"manifest_{today}.json", {})
    _assert(isinstance(manifest, dict), "manifest missing or invalid")

    required_sections = ["brands", "signals", "content", "repurpose", "schedule", "publish_plan", "deals", "outreach", "inbox", "approvals", "analytics"]
    for section in required_sections:
        _assert(section in manifest, f"manifest missing section: {section}")

    _assert(manifest.get("content", {}).get("topic"), "content topic missing")
    _assert(manifest.get("content_quality", {}).get("score", 0) >= 0, "content score invalid")
    _assert(isinstance(manifest.get("publish_plan", {}).get("items", []), list), "publish_plan items invalid")
    _assert(manifest.get("publish_plan", {}).get("item_count", len(manifest.get("publish_plan", {}).get("items", []))) == len(manifest.get("publish_plan", {}).get("items", [])), "publish_plan count mismatch")
    _assert(isinstance(manifest.get("approvals", {}).get("pending", []), list), "approval queue invalid")

    out = {
        "date": today,
        "valid": True,
        "manifest_keys": sorted(manifest.keys()),
        "publish_item_count": len(manifest.get("publish_plan", {}).get("items", [])),
        "approval_pending": len(manifest.get("approvals", {}).get("pending", [])),
    }
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the pipeline outputs for a given date.")
    parser.add_argument("--date", required=True, help="Processing date in YYYY-MM-DD format.")
    args = parser.parse_args()

    result = validate(args.date)
    out_path = Path("output") / f"validation_{args.date}.json"
    out_md = Path("output") / f"validation_{args.date}.md"
    out_path.write_text(__import__("json").dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    write_text(
        out_md,
        "\n".join(
            [
                f"# Validation ({args.date})",
                "",
                f"- valid: {result['valid']}",
                f"- publish items: {result['publish_item_count']}",
                f"- approval pending: {result['approval_pending']}",
            ]
        ) + "\n",
    )
    print(f"Validation OK: {out_path}")


if __name__ == "__main__":
    main()
