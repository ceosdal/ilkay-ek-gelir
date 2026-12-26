from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Any

from approval_queue import add_item as queue_add_item, build_summary as build_approval_summary
from quality_gate import score_content, score_deal, score_lead
from runtime import OUTPUT_DIR, REPO_ROOT, STATE_DIR, ensure_dir, read_json, write_json, write_text, utc_today
from state_store import append_run, remember_deals, remember_inbox, remember_leads, remember_signals, remember_topic


SCRIPTS = [
    "brand_registry.py",
    "brand_voice.py",
    "social_signals.py",
    "content_factory.py",
    "content_review.py",
    "repurpose_engine.py",
    "scheduler.py",
    "publisher.py",
    "campaign_planner.py",
    "deals_digest.py",
    "lead_outreach.py",
    "inbox.py",
    "approval_queue.py",
    "analytics.py",
    "focus_planner.py",
    "healthcheck.py",
    "strategy_report.py",
]


def run_script(script_name: str, *args: str) -> None:
    script_path = REPO_ROOT / "scripts" / script_name
    subprocess.run([sys.executable, str(script_path), *args], check=True, cwd=str(REPO_ROOT))


def load_today_json(prefix: str, today: str) -> dict[str, Any]:
    path = OUTPUT_DIR / f"{prefix}_{today}.json"
    data = read_json(path, {})
    return data if isinstance(data, dict) else {}


def build_summary_md(manifest: dict[str, Any]) -> str:
    lines = []
    lines.append(f"# Yildiz Automation Hub — Gunluk Ozet ({manifest['date']})")
    lines.append("")
    lines.append(f"- Marka sayisi: {manifest.get('brands', {}).get('brand_count', 0)}")
    lines.append(f"- Signal sayisi: {manifest.get('signals', {}).get('count', 0)}")
    lines.append(f"- Icerik konusu: {manifest.get('content', {}).get('topic', 'yok')}")
    lines.append(f"- Icerik kalite puani: {manifest.get('content_quality', {}).get('score', 0)}")
    lines.append(f"- Content review skoru: {manifest.get('content_review', {}).get('score', 0)}")
    lines.append(f"- Firsat sayisi: {manifest.get('deals', {}).get('count', 0)}")
    lines.append(f"- Teklif sayisi: {manifest.get('outreach', {}).get('count', 0)}")
    lines.append(f"- Publish item sayisi: {manifest.get('publish_plan', {}).get('item_count', 0)}")
    lines.append(f"- Inbox kaydi: {manifest.get('inbox', {}).get('count', 0)}")
    lines.append(f"- Bekleyen approval: {manifest.get('approvals', {}).get('pending_count', 0)}")
    lines.append(f"- Healthcheck durumu: {manifest.get('healthcheck', {}).get('ok', False)}")
    lines.append(f"- Odak konusu: {manifest.get('focus_plan', {}).get('top_topic', 'yok')}")
    lines.append(f"- Kampanya günleri: {len(manifest.get('campaign_plan', {}).get('campaign', [])) if isinstance(manifest.get('campaign_plan', {}).get('campaign', []), list) else 0}")
    lines.append(f"- Strateji skoru: {manifest.get('strategy_report', {}).get('score', 0)}")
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


def seed_approval_queue(content: dict[str, Any], repurpose: dict[str, Any], schedule: dict[str, Any], inbox: dict[str, Any], signals: dict[str, Any], leads: dict[str, Any], publish_plan: dict[str, Any], campaign_plan: dict[str, Any]) -> list[dict[str, Any]]:
    seeded: list[dict[str, Any]] = []

    platform_variants = content.get("platform_variants", {}) if isinstance(content, dict) else {}
    if isinstance(platform_variants, dict):
        for key in ["instagram", "tiktok", "linkedin"]:
            item = platform_variants.get(key, {})
            if isinstance(item, dict):
                seeded.append(
                    queue_add_item(
                        {
                            "id": f"content-{key}",
                            "type": "content",
                            "title": f"{item.get('platform', key)} post",
                            "platform": item.get("platform", key),
                            "preview": item.get("caption", ""),
                        }
                    )
                )
                if len(seeded) >= 3:
                    break

    top_signal = (signals.get("signals", []) if isinstance(signals, dict) else [])[:1]
    for signal in top_signal:
        if isinstance(signal, dict):
            seeded.append(
                queue_add_item(
                    {
                        "id": f"signal-{len(seeded)+1}",
                        "type": "signal",
                        "title": signal.get("title", "Signal"),
                        "preview": signal.get("recommended_action", ""),
                    }
                )
            )

    top_leads = (leads.get("leads", []) if isinstance(leads, dict) else [])[:1]
    for lead in top_leads:
        if isinstance(lead, dict):
            seeded.append(
                queue_add_item(
                    {
                        "id": f"lead-{len(seeded)+1}",
                        "type": "lead",
                        "title": lead.get("isletme_adi", "Lead"),
                        "preview": lead.get("teklif", ""),
                    }
                )
            )

    if isinstance(repurpose, dict):
        carousel = repurpose.get("carousel", {})
        if isinstance(carousel, dict):
            seeded.append(
                queue_add_item(
                    {
                        "id": f"repurpose-{len(seeded)+1}",
                        "type": "repurpose",
                        "title": carousel.get("title", "Carousel"),
                        "preview": ", ".join(carousel.get("slides", [])[:2]) if isinstance(carousel.get("slides", []), list) else "",
                    }
                )
            )

    if isinstance(schedule, dict):
        seeded.append(
            queue_add_item(
                {
                    "id": f"schedule-{len(seeded)+1}",
                    "type": "schedule",
                    "title": "Publishing schedule",
                    "preview": f"{len(schedule.get('schedule', [])) if isinstance(schedule.get('schedule', []), list) else 0} items queued",
                }
            )
        )

    if isinstance(publish_plan, dict):
        seeded.append(
            queue_add_item(
                {
                    "id": f"publish-{len(seeded)+1}",
                    "type": "publish",
                    "title": "Publish-ready bundle",
                    "preview": f"{len(publish_plan.get('items', [])) if isinstance(publish_plan.get('items', []), list) else 0} platform item",
                }
            )
        )

    if isinstance(campaign_plan, dict):
        seeded.append(
            queue_add_item(
                {
                    "id": f"campaign-{len(seeded)+1}",
                    "type": "campaign",
                    "title": f"{campaign_plan.get('top_topic', 'Campaign')} campaign",
                    "preview": f"{len(campaign_plan.get('campaign', [])) if isinstance(campaign_plan.get('campaign', []), list) else 0} gün plan",
                }
            )
        )

    if isinstance(inbox, dict):
        first_msg = (inbox.get("messages", []) if isinstance(inbox.get("messages", []), list) else [])[:1]
        for msg in first_msg:
            if isinstance(msg, dict):
                seeded.append(
                    queue_add_item(
                        {
                            "id": f"inbox-{len(seeded)+1}",
                            "type": "inbox",
                            "title": msg.get("sender", "Inbox reply"),
                            "preview": msg.get("short_reply", ""),
                        }
                    )
                )

    return seeded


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

    brands = load_today_json("brands", today)
    brand_voice = load_today_json("brand_voice", today)
    signals = load_today_json("signals", today)
    content = load_today_json("content", today)
    content_review = load_today_json("content_review", today)
    repurpose = load_today_json("repurpose", today)
    schedule = load_today_json("schedule", today)
    publish_plan = load_today_json("publish_plan", today)
    campaign_plan = load_today_json("campaign_plan", today)
    deals = load_today_json("deals", today)
    outreach = load_today_json("outreach", today)
    inbox = load_today_json("inbox", today)
    analytics = load_today_json("analytics", today)
    focus_plan = load_today_json("focus_plan", today)
    healthcheck = load_today_json("healthcheck", today)
    strategy_report = load_today_json("strategy_report", today)

    content_quality = score_content(content) if content else {"score": 0, "warnings": ["Content missing"]}
    scored_deals = summarize_deals(deals.get("items", []) if isinstance(deals.get("items", []), list) else [])
    scored_leads = summarize_leads(outreach.get("leads", []) if isinstance(outreach.get("leads", []), list) else [])

    if content and content.get("topic"):
        remember_topic(str(content.get("topic")), str(content.get("source", "unknown")))
    if scored_deals:
        remember_deals(scored_deals)
    if scored_leads:
        remember_leads(scored_leads)
    if isinstance(signals, dict) and signals.get("signals"):
        remember_signals(signals.get("signals", []))
    if isinstance(inbox, dict) and inbox.get("messages"):
        remember_inbox(inbox.get("messages", []))

    seeded_approvals = seed_approval_queue(content, repurpose, schedule, inbox, signals, outreach, publish_plan, campaign_plan)
    approval_summary = build_approval_summary()

    warnings: list[str] = []
    for step in step_results:
        if not step.get("ok"):
            warnings.append(f"{step['step']} calisamadi: {step.get('error', 'unknown error')}")
    warnings.extend(content_quality.get("warnings", []))
    warnings.extend(content_review.get("voice_issues", []))

    content_count = 1 if content else 0
    deal_count = int(deals.get("count", len(scored_deals)) or 0)
    lead_count = int(outreach.get("count", len(scored_leads)) or 0)
    signal_count = int(signals.get("count", len(signals.get("signals", []))) if isinstance(signals, dict) else 0)
    inbox_count = int(inbox.get("count", 0) if isinstance(inbox, dict) else 0)
    campaign_days = len(campaign_plan.get("campaign", [])) if isinstance(campaign_plan.get("campaign", []), list) else 0

    if content_review.get("score", 0) < 75:
        next_best_action = "Öncelik: content review skorunu yükselt, hook ve CTA'yı daha net yap."
    elif isinstance(focus_plan, dict) and focus_plan.get("plan"):
        next_best_action = f"Öncelik: {focus_plan.get('plan', [{}])[0].get('action', 'odak planını uygula')}"
    elif inbox_count > 0:
        next_best_action = "Öncelik: inbox'taki en sıcak 5 yanıta kısa ve güven veren dönüş yap ve bunları approval queue'ya bağla."
    elif approval_summary.get("pending"):
        next_best_action = "Öncelik: bekleyen approval queue öğelerini gözden geçir ve en güçlü 3 içeriği yayınlamaya hazırla."
    elif lead_count > 0:
        next_best_action = "Öncelik: en yüksek skorlu 10 lead için kişiselleştirilmiş DM / e-posta taslağını hazırla ve manuel gönderim kuyruğuna al."
    elif content_count > 0:
        next_best_action = "Öncelik: içerik seri üretimini artır ve aynı içeriği kısa video + carousel + metin olarak yeniden paketle."
    else:
        next_best_action = "Öncelik: veri kaynaklarını genişlet ve yeni lead / içerik akışlarını bağla."

    overall_note = (
        "Hedef: tek nişe odaklanan, organik büyüyen ve satışa kapanan bir içerik + lead makinesi. "
        f"Bugün {content_count} içerik, {deal_count} fırsat, {lead_count} lead, {signal_count} sinyal ve {campaign_days} günlük kampanya planı işlendi."
    )

    manifest = {
        "date": today,
        "step_results": step_results,
        "brands": brands,
        "brand_voice": brand_voice,
        "signals": signals,
        "content": content,
        "content_quality": content_quality,
        "content_review": content_review,
        "repurpose": repurpose,
        "schedule": schedule,
        "publish_plan": publish_plan,
        "campaign_plan": campaign_plan,
        "deals": {**deals, "items": scored_deals, "count": deal_count},
        "outreach": {**outreach, "leads": scored_leads, "count": lead_count},
        "inbox": inbox,
        "analytics": analytics,
        "focus_plan": focus_plan,
        "healthcheck": healthcheck,
        "strategy_report": strategy_report,
        "approvals": {"pending_count": len(approval_summary.get("pending", [])), "seeded_today": len(seeded_approvals), **approval_summary},
        "warnings": warnings,
        "next_best_action": next_best_action,
        "overall_note": overall_note,
    }

    manifest_path = OUTPUT_DIR / f"manifest_{today}.json"
    summary_path = OUTPUT_DIR / f"daily_summary_{today}.md"
    write_json(manifest_path, manifest)
    write_text(summary_path, build_summary_md(manifest))

    try:
        run_script("notifier.py", "--date", today)
    except subprocess.CalledProcessError as exc:
        warnings.append(f"notifier calisamadi: exit={exc.returncode}")
    except Exception as exc:
        warnings.append(f"notifier calisamadi: {exc}")
        manifest["warnings"] = warnings
        write_json(manifest_path, manifest)

    append_run(
        {
            "date": today,
            "content_topic": content.get("topic") if isinstance(content, dict) else None,
            "content_quality": content_quality.get("score", 0),
            "content_review_score": content_review.get("score", 0),
            "deals_count": deal_count,
            "lead_count": lead_count,
            "signal_count": signal_count,
            "inbox_count": inbox_count,
            "warnings": warnings,
        }
    )

    print(f"[ok] manifest: {manifest_path}")
    print(f"[ok] summary:   {summary_path}")
    print(f"[ok] content={content_count} deals={deal_count} leads={lead_count} signals={signal_count} inbox={inbox_count}")


if __name__ == "__main__":
    main()
