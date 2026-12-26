from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Any

from approval_queue import add_item as queue_add_item, build_summary as build_approval_summary
from quality_gate import score_content, score_deal, score_lead
from runtime import OUTPUT_DIR, REPO_ROOT, STATE_DIR, ensure_dir, read_json, write_json, write_text, utc_today
from state_store import append_run, remember_deals, remember_inbox, remember_leads, remember_learnings, remember_signals, remember_topic

SCRIPTS = [
    "brand_registry.py",
    "brand_voice.py",
    "social_accounts.py",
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
    "product_factory.py",
    "revenue_optimizer.py",
    "learning_loop.py",
    "strategy_report.py",
]


def run_script(script_name: str, *args: str) -> None:
    script_path = REPO_ROOT / "scripts" / script_name
    subprocess.run([sys.executable, str(script_path), *args], check=True, cwd=str(REPO_ROOT))


def load_today_json(prefix: str, today: str) -> dict[str, Any]:
    data = read_json(OUTPUT_DIR / f"{prefix}_{today}.json", {})
    return data if isinstance(data, dict) else {}


def summarize_rows(rows: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    scored: list[dict[str, Any]] = []
    for row in rows:
        if isinstance(row, dict):
            quality = score_lead(row) if kind == "lead" else score_deal(row)
            scored.append({**row, "quality": quality})
    scored.sort(key=lambda row: row.get("quality", {}).get("score", 0), reverse=True)
    return scored


def build_summary_md(manifest: dict[str, Any]) -> str:
    campaign_days = len(manifest.get("campaign_plan", {}).get("campaign", [])) if isinstance(manifest.get("campaign_plan", {}).get("campaign", []), list) else 0
    product_name = manifest.get("product_factory", {}).get("primary_product", {}).get("name", "yok")
    revenue_score = manifest.get("revenue_optimizer", {}).get("revenue_score", 0)
    strategy_score = manifest.get("strategy_report", {}).get("score", 0)
    review_score = manifest.get("content_review", {}).get("score", 0)
    lines = [
        f"# Yildiz Automation Hub — Gunluk Ozet ({manifest['date']})",
        "",
        f"- Icerik: {manifest.get('content', {}).get('topic', 'yok')}",
        f"- Review: {review_score}",
        f"- Revenue: {revenue_score}",
        f"- Product: {product_name}",
        f"- Strategy: {strategy_score}",
        f"- Kampanya gunu: {campaign_days}",
        f"- Next: {manifest.get('next_best_action', '')}",
        "",
        "## Ozet",
        f"- Lead: {manifest.get('outreach', {}).get('count', 0)}",
        f"- Firsat: {manifest.get('deals', {}).get('count', 0)}",
        f"- Signal: {manifest.get('signals', {}).get('count', 0)}",
        f"- Inbox: {manifest.get('inbox', {}).get('count', 0)}",
    ]
    if manifest.get("warnings"):
        lines += ["", "## Uyarilar"] + [f"- {warning}" for warning in manifest["warnings"]]
    return "\n".join(lines).strip() + "\n"


def seed_queue(
    content: dict[str, Any],
    repurpose: dict[str, Any],
    schedule: dict[str, Any],
    inbox: dict[str, Any],
    signals: dict[str, Any],
    leads: dict[str, Any],
    publish_plan: dict[str, Any],
    campaign_plan: dict[str, Any],
    product_factory: dict[str, Any],
    revenue_optimizer: dict[str, Any],
    learning_loop: dict[str, Any],
) -> list[dict[str, Any]]:
    seeded: list[dict[str, Any]] = []

    pv = content.get("platform_variants", {}) if isinstance(content, dict) else {}
    for key in ["instagram", "tiktok", "linkedin"]:
        item = pv.get(key, {}) if isinstance(pv, dict) else {}
        if isinstance(item, dict):
            title = "{} post".format(item.get("platform", key))
            seeded.append(
                queue_add_item(
                    {
                        "id": f"content-{key}",
                        "type": "content",
                        "title": title,
                        "platform": item.get("platform", key),
                        "preview": item.get("caption", ""),
                    }
                )
            )
            break

    signal_items = signals.get("signals", []) if isinstance(signals, dict) else []
    lead_items = leads.get("leads", []) if isinstance(leads, dict) else []
    for label, items in [("signal", signal_items[:1]), ("lead", lead_items[:1])]:
        for item in items:
            if isinstance(item, dict):
                title = item.get("title", item.get("isletme_adi", label.title()))
                preview = item.get("recommended_action", item.get("teklif", ""))
                seeded.append(
                    queue_add_item(
                        {
                            "id": f"{label}-{len(seeded)+1}",
                            "type": label,
                            "title": title,
                            "preview": preview,
                        }
                    )
                )

    if isinstance(product_factory, dict):
        product = product_factory.get("primary_product", {})
        if isinstance(product, dict) and product:
            seeded.append(
                queue_add_item(
                    {
                        "id": f"product-{len(seeded)+1}",
                        "type": "product",
                        "title": product.get("name", "Product"),
                        "preview": product.get("sales_hook", ""),
                    }
                )
            )

    if isinstance(revenue_optimizer, dict):
        actions = revenue_optimizer.get("actions", []) if isinstance(revenue_optimizer.get("actions", []), list) else []
        if actions:
            action = actions[0]
            if isinstance(action, dict):
                seeded.append(
                    queue_add_item(
                        {
                            "id": f"revenue-{len(seeded)+1}",
                            "type": "revenue",
                            "title": action.get("action", "Revenue action"),
                            "preview": action.get("why_now", ""),
                        }
                    )
                )

    if isinstance(learning_loop, dict):
        experiments = learning_loop.get("next_experiments", []) if isinstance(learning_loop.get("next_experiments", []), list) else []
        if experiments:
            seeded.append(
                queue_add_item(
                    {
                        "id": f"learning-{len(seeded)+1}",
                        "type": "learning",
                        "title": "Learning loop",
                        "preview": str(experiments[0]),
                    }
                )
            )

    if isinstance(campaign_plan, dict):
        campaign = campaign_plan.get("campaign", []) if isinstance(campaign_plan.get("campaign", []), list) else []
        if campaign:
            seeded.append(
                queue_add_item(
                    {
                        "id": f"campaign-{len(seeded)+1}",
                        "type": "campaign",
                        "title": "{} campaign".format(campaign_plan.get("top_topic", "Campaign")),
                        "preview": "{} gun plan".format(len(campaign)),
                    }
                )
            )

    if isinstance(repurpose, dict):
        carousel = repurpose.get("carousel", {})
        if isinstance(carousel, dict):
            slides = carousel.get("slides", []) if isinstance(carousel.get("slides", []), list) else []
            seeded.append(
                queue_add_item(
                    {
                        "id": f"repurpose-{len(seeded)+1}",
                        "type": "repurpose",
                        "title": carousel.get("title", "Carousel"),
                        "preview": ", ".join(slides[:2]),
                    }
                )
            )

    if isinstance(schedule, dict):
        queue_size = len(schedule.get("schedule", [])) if isinstance(schedule.get("schedule", []), list) else 0
        seeded.append(
            queue_add_item(
                {
                    "id": f"schedule-{len(seeded)+1}",
                    "type": "schedule",
                    "title": "Publishing schedule",
                    "preview": "{} items queued".format(queue_size),
                }
            )
        )

    if isinstance(publish_plan, dict):
        publish_count = len(publish_plan.get("items", [])) if isinstance(publish_plan.get("items", []), list) else 0
        seeded.append(
            queue_add_item(
                {
                    "id": f"publish-{len(seeded)+1}",
                    "type": "publish",
                    "title": "Publish-ready bundle",
                    "preview": "{} platform item".format(publish_count),
                }
            )
        )

    if isinstance(inbox, dict):
        messages = inbox.get("messages", []) if isinstance(inbox.get("messages", []), list) else []
        for msg in messages[:1]:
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
    today = parser.parse_args().date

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
    social_accounts = load_today_json("social_accounts", today)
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
    product_factory = load_today_json("product_factory", today)
    revenue_optimizer = load_today_json("revenue_optimizer", today)
    learning_loop = load_today_json("learning_loop", today)

    content_quality = score_content(content) if content else {"score": 0, "warnings": ["Content missing"]}
    scored_deals = summarize_rows(deals.get("items", []) if isinstance(deals.get("items", []), list) else [], "deal")
    scored_leads = summarize_rows(outreach.get("leads", []) if isinstance(outreach.get("leads", []), list) else [], "lead")

    if content and content.get("topic"):
        remember_topic(str(content.get("topic")), str(content.get("source", "unknown")))
    if scored_deals:
        remember_deals(scored_deals)
    if scored_leads:
        remember_leads(scored_leads)
    if isinstance(signals, dict) and signals.get("signals"):
        remember_signals(signals["signals"])
    if isinstance(inbox, dict) and inbox.get("messages"):
        remember_inbox(inbox["messages"])
    if isinstance(learning_loop, dict) and learning_loop:
        remember_learnings([learning_loop])

    approvals = build_approval_summary()
    seeded = seed_queue(content, repurpose, schedule, inbox, signals, outreach, publish_plan, campaign_plan, product_factory, revenue_optimizer, learning_loop)

    warnings: list[str] = []
    for step in step_results:
        if not step.get("ok"):
            warnings.append(f"{step['step']} calisamadi: {step.get('error', 'unknown error')}")
    warnings += content_quality.get("warnings", [])
    warnings += content_review.get("voice_issues", [])

    campaign_days = len(campaign_plan.get("campaign", [])) if isinstance(campaign_plan.get("campaign", []), list) else 0
    product_count = len(product_factory.get("products", [])) if isinstance(product_factory.get("products", []), list) else 0
    revenue_score = int(revenue_optimizer.get("revenue_score", 0) or 0)
    strategy_score = int(strategy_report.get("score", 0) or 0)
    review_score = int(content_review.get("score", 0) or 0)
    lead_count = int(outreach.get("count", 0) or 0)
    deal_count = int(deals.get("count", 0) or 0)
    signal_count = int(signals.get("count", 0) or 0)
    inbox_count = int(inbox.get("count", 0) or 0)

    if revenue_optimizer.get("recommendation"):
        next_best_action = str(revenue_optimizer["recommendation"])
    elif review_score < 75:
        next_best_action = "Oncelik: content review skorunu yuksel, hook ve CTA yi daha net yap."
    elif isinstance(focus_plan, dict) and focus_plan.get("plan"):
        next_best_action = f"Oncelik: {focus_plan.get('plan', [{}])[0].get('action', 'odak planini uygula')}"
    elif inbox_count > 0:
        next_best_action = "Oncelik: inbox taki en sicak 5 yanita kisa ve guven veren donus yap ve bunlari approval queue ya bagla."
    else:
        next_best_action = "Oncelik: en sicak lead ve en iyi urun uzerinden satisa kilitlen."

    overall_note = (
        "Hedef: tek niche odaklanan, organik buyuyen ve satisa kapanan bir icerik + gelir makinesi. "
        f"Bugun {review_score} review, {revenue_score} revenue, {campaign_days} kampanya gunu ve {product_count} urun fikri islendi."
    )

    manifest = {
        "date": today,
        "step_results": step_results,
        "brands": brands,
        "brand_voice": brand_voice,
        "social_accounts": social_accounts,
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
        "product_factory": product_factory,
        "revenue_optimizer": revenue_optimizer,
        "learning_loop": learning_loop,
        "approvals": {**approvals, "seeded_today": len(seeded), "pending_count": len(approvals.get("pending", []))},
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
    except Exception as exc:
        warnings.append(f"notifier calisamadi: {exc}")
        manifest["warnings"] = warnings
        write_json(manifest_path, manifest)

    append_run(
        {
            "date": today,
            "content_topic": content.get("topic") if isinstance(content, dict) else None,
            "content_quality": content_quality.get("score", 0),
            "content_review_score": review_score,
            "strategy_score": strategy_score,
            "revenue_score": revenue_score,
            "campaign_days": campaign_days,
            "product_count": product_count,
            "deals_count": deal_count,
            "lead_count": lead_count,
            "signal_count": signal_count,
            "inbox_count": inbox_count,
            "warnings": warnings,
        }
    )

    print(f"[ok] manifest: {manifest_path}")
    print(f"[ok] summary:   {summary_path}")


if __name__ == "__main__":
    main()
