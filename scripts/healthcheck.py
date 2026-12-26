from __future__ import annotations

import argparse
import datetime
from pathlib import Path
from typing import Any

from runtime import read_json, write_json, write_text


REQUIRED_OUTPUTS = [
    "brands",
    "brand_voice",
    "signals",
    "content",
    "content_review",
    "repurpose",
    "schedule",
    "publish_plan",
    "campaign_plan",
    "deals",
    "outreach",
    "inbox",
    "approval_queue",
    "analytics",
    "focus_plan",
    "strategy_report",
    "manifest",
    "daily_summary",
]


def _path(prefix: str, today: str) -> Path:
    if prefix == "daily_summary":
        return Path("output") / f"daily_summary_{today}.md"
    return Path("output") / f"{prefix}_{today}.json"


def healthcheck(today: str) -> dict[str, Any]:
    issues: list[str] = []
    warnings: list[str] = []
    files: dict[str, dict[str, Any]] = {}

    for prefix in REQUIRED_OUTPUTS:
        path = _path(prefix, today)
        exists = path.exists()
        files[prefix] = {"path": str(path), "exists": exists}
        if not exists:
            issues.append(f"missing: {prefix}")

    manifest_path = _path("manifest", today)
    manifest = read_json(manifest_path, {})
    if isinstance(manifest, dict) and manifest:
        content = manifest.get("content", {}) if isinstance(manifest.get("content", {}), dict) else {}
        approvals = manifest.get("approvals", {}) if isinstance(manifest.get("approvals", {}), dict) else {}
        if not content.get("topic"):
            issues.append("manifest content topic missing")
        if len(approvals.get("pending", [])) == 0:
            warnings.append("approval queue empty")
        if not manifest.get("content_review", {}).get("score", 0):
            warnings.append("content review score missing")
    else:
        issues.append("manifest invalid")

    ok = len(issues) == 0
    recommendation = (
        "Pipeline sağlıklı ve çıktı üretiyor."
        if ok
        else "Eksik artefact'leri tamamla ve manifest şemasını kontrol et."
    )
    return {
        "date": today,
        "ok": ok,
        "issues": issues,
        "warnings": warnings,
        "files": files,
        "recommendation": recommendation,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a daily healthcheck for pipeline outputs.")
    parser.add_argument("--date", default=datetime.date.today().isoformat(), help="Processing date in YYYY-MM-DD format.")
    args = parser.parse_args()

    result = healthcheck(args.date)
    out_dir = Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"healthcheck_{args.date}.json"
    md_path = out_dir / f"healthcheck_{args.date}.md"
    write_json(json_path, result)

    lines = [f"# Healthcheck ({args.date})\n", f"- ok: {result['ok']}"]
    if result.get("issues"):
        lines.append("## Issues")
        for issue in result["issues"]:
            lines.append(f"- {issue}")
    if result.get("warnings"):
        lines.append("## Warnings")
        for warning in result["warnings"]:
            lines.append(f"- {warning}")
    lines.append(f"\n- Recommendation: {result['recommendation']}")
    write_text(md_path, "\n".join(lines))
    print(f"Healthcheck yazildi: {json_path}")


if __name__ == "__main__":
    main()
