from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Any

from quality_gate import score_content, score_deal, score_lead
from runtime import OUTPUT_DIR, REPO_ROOT, STATE_DIR, ensure_dir, read_json, write_json, write_text, utc_today
from state_store import append_run, remember_deals, remember_leads, remember_topic


SCRIPTS = ["content_factory.py", "deals_digest.py", "lead_outreach.py"]


def run_script(script_name: str) -> None:
    script_path = REPO_ROOT / "scripts" / script_name
    subprocess.run([sys.executable, str(script_path)], check=True, cwd=str(REPO_ROOT))


def load_today_json(prefix: str, today: str) -> dict[str, Any]:
    path = OUTPUT_DIR / f"{prefix}_{today}.json"
    data = read_json(path, {})
    return data if isinstance(data, dict) else {}


def build_summary_md(manifest: dict[str, Any]) -> str:
    lines = []
    lines.append(f"# Yildiz Automation Hub — Gunluk Ozet ({manifest['date']})")
    lines.append("")
    lines.append(f"- Icerik konusu: {manifest.get('content', {}).get('topic', 'yok')}")
    lines.append(f"- Icerik kalite puani: {manifest.get('content_quality', {}).get('score', 0)}")
    lines.append(f"- Firsat sayisi: {manifest.get('deals', {}).get('count', 0)}")
    lines.append(f"- Teklif sayisi: {manifest.get('outreach', {}).get('count', 0)}")
    lines.append(f"- Toplam not: {manifest.get('overall_note', '')}")
    lines.append("")
    lines.append("## Sonraki en iyi hamle")
    lines.append(manifest.get("next_best_action", "Mevcut kanallarda düzenli içerik ve lead takibini sürdür."))
    lines.append("")

    if manifest.get("warnings"):
        lines.append("## Uyarilar")
        for warning in manifest["warnings"]:
            lines.append(f"- {warning}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def summarize_leads(leads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    scored = []
    for item in leads:
        if isinstance(item, dict):
            quality = score_lead(item)
            scored.append({**item, "quality": quality})
    scored.sort(key=lambda row: row.get("quality", {}).get("score", 0), reverse=True)
    return scored


def summarize_deals(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    scored = []
    for item in items:
        if isinstance(item, dict):
            quality = score_deal(item)
            scored.append({**item, "quality": quality})
    scored.sort(key=lambda row: row.get("quality", {}).get("score", 0), reverse=True)
    return scored


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the full automation pipeline and build a daily manifest.")
    parser.add_argument("--date", default=utc_today(), help="Override the processing date (YYYY-MM-DD).")
    args = parser.parse_args()
    today = args.date

    ensure_dir(OUTPUT_DIR)
    ensure_dir(STATE_DIR)

    step_results: list[dict[str, Any]] = []
    for script_name in SCRIPTS:
        result: dict[str, Any] = {"step": script_name, "ok": False}
        try:
            run_script(script_name)
            result["ok"] = True
        except subprocess.CalledProcessError as exc:
            result["error"] = f"exit={exc.returncode}"
        except Exception as exc:
            result["error"] = str(exc)
        step_results.append(result)

    content = load_today_json("content", today)
    deals = load_today_json("deals", today)
    outreach = load_today_json("outreach", today)

    content_quality = score_content(content) if content else {"score": 0, "warnings": ["Content missing"]}
    scored_deals = summarize_deals(deals.get("items", []) if isinstance(deals.get("items", []), list) else [])
    scored_leads = summarize_leads(outreach.get("leads", []) if isinstance(outreach.get("leads", []), list) else [])

    if content and content.get("topic"):
        remember_topic(str(content.get("topic")), str(content.get("source", "unknown")))
    if scored_deals:
        remember_deals(scored_deals)
    if scored_leads:
        remember_leads(scored_leads)

    warnings: list[str] = []
    for step in step_results:
        if not step.get("ok"):
            warnings.append(f"{step['step']} calisamadi: {step.get('error', 'unknown error')}")
    warnings.extend(content_quality.get("warnings", []))

    content_count = 1 if content else 0
    deal_count = int(deals.get("count", len(scored_deals)) or 0)
    lead_count = int(outreach.get("count", len(scored_leads)) or 0)

    if lead_count > 0:
        next_best_action = "Öncelik: en yüksek skorlu 10 lead için kişiselleştirilmiş DM / e-posta taslağını hazırla ve manuel gönderim kuyruğuna al."
    elif content_count > 0:
        next_best_action = "Öncelik: içerik seri üretimini artır ve aynı içeriği kısa video + carousel + metin olarak yeniden paketle."
    else:
        next_best_action = "Öncelik: veri kaynaklarını genişlet ve yeni lead / içerik akışlarını bağla."

    overall_note = (
        "Hedef: tek nişe odaklanan, organik büyüyen ve satışa kapanan bir içerik + lead makinesi. "
        f"Bugün {content_count} içerik, {deal_count} fırsat ve {lead_count} lead işlendi."
    )

    manifest = {
        "date": today,
        "step_results": step_results,
        "content": content,
        "content_quality": content_quality,
        "deals": {**deals, "items": scored_deals, "count": deal_count},
        "outreach": {**outreach, "leads": scored_leads, "count": lead_count},
        "warnings": warnings,
        "next_best_action": next_best_action,
        "overall_note": overall_note,
    }

    manifest_path = OUTPUT_DIR / f"manifest_{today}.json"
    summary_path = OUTPUT_DIR / f"daily_summary_{today}.md"
    write_json(manifest_path, manifest)
    write_text(summary_path, build_summary_md(manifest))

    append_run(
        {
            "date": today,
            "content_topic": content.get("topic") if isinstance(content, dict) else None,
            "content_quality": content_quality.get("score", 0),
            "deals_count": deal_count,
            "lead_count": lead_count,
            "warnings": warnings,
        }
    )

    print(f"[ok] manifest: {manifest_path}")
    print(f"[ok] summary:   {summary_path}")
    print(f"[ok] content={content_count} deals={deal_count} leads={lead_count}")


if __name__ == "__main__":
    main()
