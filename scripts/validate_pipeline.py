from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from runtime import read_json, write_text


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def validate(today: str) -> dict[str, Any]:
    output_dir = Path("output")
    manifest = read_json(output_dir / f"manifest_{today}.json", {})
    _assert(isinstance(manifest, dict), "manifest missing or invalid")

    required_sections = [
        "brands",
        "signals",
        "content",
        "repurpose",
        "schedule",
        "publish_plan",
        "deals",
        "outreach",
        "inbox",
        "approvals",
        "analytics",
        "focus_plan",
        "healthcheck",
    ]
    for section in required_sections:
        _assert(section in manifest, f"manifest missing section: {section}")

    content = manifest.get("content", {})
    publish_plan = manifest.get("publish_plan", {})
    approvals = manifest.get("approvals", {})
    focus_plan = manifest.get("focus_plan", {})
    healthcheck = manifest.get("healthcheck", {})

    _assert(isinstance(content, dict), "content section invalid")
    _assert(bool(content.get("topic")), "content topic missing")
    _assert(manifest.get("content_quality", {}).get("score", 0) >= 0, "content score invalid")
    _assert(isinstance(publish_plan.get("items", []), list), "publish_plan items invalid")
    _assert(
        publish_plan.get("item_count", len(publish_plan.get("items", []))) == len(publish_plan.get("items", [])),
        "publish_plan count mismatch",
    )
    _assert(isinstance(approvals.get("pending", []), list), "approval queue invalid")
    _assert(isinstance(focus_plan.get("plan", []), list), "focus plan invalid")
    _assert(len(focus_plan.get("plan", [])) == 7, "focus plan should contain 7 days")
    _assert("ok" in healthcheck, "healthcheck missing ok flag")

    return {
        "date": today,
        "valid": True,
        "manifest_keys": sorted(manifest.keys()),
        "publish_item_count": len(publish_plan.get("items", [])),
        "approval_pending": len(approvals.get("pending", [])),
        "focus_days": len(focus_plan.get("plan", [])),
        "healthcheck_ok": bool(healthcheck.get("ok", False)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the pipeline outputs for a given date.")
    parser.add_argument("--date", required=True, help="Processing date in YYYY-MM-DD format.")
    args = parser.parse_args()

    result = validate(args.date)
    out_path = Path("output") / f"validation_{args.date}.json"
    out_md = Path("output") / f"validation_{args.date}.md"
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    write_text(
        out_md,
        "\n".join(
            [
                f"# Validation ({args.date})",
                "",
                f"- valid: {result['valid']}",
                f"- publish items: {result['publish_item_count']}",
                f"- approval pending: {result['approval_pending']}",
                f"- focus days: {result['focus_days']}",
                f"- healthcheck ok: {result['healthcheck_ok']}",
            ]
        )
        + "\n",
    )
    print(f"Validation OK: {out_path}")


if __name__ == "__main__":
    main()
