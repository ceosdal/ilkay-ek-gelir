from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from core import LLMRouter
from departments.media_factory import build_media_bundle
from departments.qa_gatekeeper.gatekeeper_core import AutoGatekeeper
from departments.qa_gatekeeper.schemas import CandidateAsset, PublishCandidate
from departments.shopier_commerce import attach_soft_sell_bridge, build_product_page_copy, sync_catalog
from quality_gate import score_content, score_deal, score_lead
from runtime import OUTPUT_DIR, REPO_ROOT, STATE_DIR, ensure_dir, read_json, write_json, write_text, utc_today
from state_store import append_run, remember_deals, remember_inbox, remember_leads, remember_learnings, remember_plans, remember_signals, remember_topic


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
    "analytics.py",
    "focus_planner.py",
    "healthcheck.py",
    "product_factory.py",
    "revenue_optimizer.py",
    "learning_loop.py",
    "strategy_report.py",
]


READY_DIR = OUTPUT_DIR / "ready_to_publish"
QUARANTINE_DIR = OUTPUT_DIR / "quarantine"
MEDIA_ROOT = OUTPUT_DIR / "media_assets"
READY_INDEX = READY_DIR / "index.json"
QUARANTINE_INDEX = QUARANTINE_DIR / "index.json"
LEGACY_APPROVAL_PATH = OUTPUT_DIR / "approval_queue.json"


router = LLMRouter.from_env()



def run_script(script_name: str, *args: str) -> None:
    script_path = REPO_ROOT / "scripts" / script_name
    subprocess.run([sys.executable, str(script_path), *args], check=True, cwd=str(REPO_ROOT))



def load_today_json(prefix: str, today: str) -> dict[str, Any]:
    data = read_json(OUTPUT_DIR / f"{prefix}_{today}.json", {})
    return data if isinstance(data, dict) else {}



def load_social_accounts() -> list[dict[str, Any]]:
    path = REPO_ROOT / "data" / "social_accounts.csv"
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append({k: str(v or "").strip() for k, v in row.items()})
    return rows



def summarize_rows(rows: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    scored: list[dict[str, Any]] = []
    for row in rows:
        if isinstance(row, dict):
            quality = score_lead(row) if kind == "lead" else score_deal(row)
            scored.append({**row, "quality": quality})
    scored.sort(key=lambda row: row.get("quality", {}).get("score", 0), reverse=True)
    return scored



def build_summary_md(manifest: dict[str, Any]) -> str:
    date = manifest.get("date", utc_today())
    ready = manifest.get("gatekeeper", {}).get("ready_to_publish", 0)
    quarantine = manifest.get("gatekeeper", {}).get("quarantine", 0)
    product_name = manifest.get("shopier", {}).get("primary_product", {}).get("name", "yok")
    lines = [
        f"# Yildiz Automation Hub — Gunluk Ozet ({date})",
        "",
        f"- Icerik: {manifest.get('content', {}).get('topic', 'yok')}",
        f"- Review: {manifest.get('content_review', {}).get('score', 0)}",
        f"- Revenue: {manifest.get('revenue_optimizer', {}).get('revenue_score', 0)}",
        f"- Product: {product_name}",
        f"- Strategy: {manifest.get('strategy_report', {}).get('score', 0)}",
        f"- Ready to publish: {ready}",
        f"- Quarantine: {quarantine}",
        f"- Next: {manifest.get('next_best_action', '')}",
        "",
        "## Ozet",
        f"- Lead: {manifest.get('outreach', {}).get('count', 0)}",
        f"- Firsat: {manifest.get('deals', {}).get('count', 0)}",
        f"- Signal: {manifest.get('signals', {}).get('count', 0)}",
        f"- Inbox: {manifest.get('inbox', {}).get('count', 0)}",
        f"- Social hesap: {manifest.get('social_accounts', {}).get('count', 0)}",
    ]
    if manifest.get("warnings"):
        lines += ["", "## Uyarilar"] + [f"- {warning}" for warning in manifest["warnings"]]
    return "\n".join(lines).strip() + "\n"



def _build_revision_candidate(current: PublishCandidate, report: Any, voice_pack: dict[str, Any] | None) -> PublishCandidate:
    prompt = (
        "Aşağıdaki yayın adayını sadece geçerli JSON olarak iyileştir. "
        "Marka sesi, doğal Türkçe, spam'siz ve halüsinasyonsuz olsun. "
        "Alanlar: title, content, caption, cta, hooks, hashtags, links, source, metadata. "
        f"\n\nREPORT: {report.model_dump() if hasattr(report, 'model_dump') else report}\n\n"
        f"CANDIDATE: {current.model_dump()}"
    )
    system_prompt = "You are a publication rewrite assistant. Return only valid JSON." 
    try:
        response = router.generate_json(
            prompt,
            system_prompt=system_prompt,
            schema_hint='{"title":"", "content":"", "caption":"", "cta":"", "hooks":[], "hashtags":[], "links":[], "metadata":{}}',
            temperature=0.2,
            max_output_tokens=1200,
        )
        data = response.data or {}
        if isinstance(data, dict):
            merged = current.model_dump()
            for key in ["title", "content", "caption", "cta", "hooks", "hashtags", "links", "source", "metadata"]:
                if key in data and data[key]:
                    merged[key] = data[key]
            merged["metadata"] = {**merged.get("metadata", {}), "revision_provider": response.provider, "revision_model": response.model}
            return PublishCandidate.model_validate(merged)
    except Exception:
        pass

    cleaned_content = current.content
    for bad in ["kesin", "garanti", "bedava", "hızlı para", "kolay para", "%100"]:
        cleaned_content = cleaned_content.replace(bad, "")
    cleaned_caption = current.caption or current.title
    fallback = current.model_copy(
        update={
            "content": cleaned_content.strip() or current.content,
            "caption": cleaned_caption[:260],
            "cta": current.cta[:120] if current.cta else "Detaylar için bağlantıyı kontrol et.",
            "hooks": current.hooks[:2] if current.hooks else [current.title[:72]],
            "hashtags": current.hashtags[:5] if current.hashtags else ["#icerik", "#growth", "#sosyalmedya"],
        }
    )
    return fallback



def _copy_assets(bundle_dir: Path, media_bundle: Any) -> list[str]:
    asset_dir = ensure_dir(bundle_dir / "assets")
    copied: list[str] = []
    candidate_paths = [
        getattr(media_bundle, "cover_png", ""),
        getattr(media_bundle, "story_png", ""),
        getattr(media_bundle, "square_png", ""),
        getattr(media_bundle, "pdf_path", ""),
    ]
    candidate_paths.extend(getattr(media_bundle, "carousel_pngs", []))
    for item in candidate_paths:
        if not item:
            continue
        src = Path(item)
        if not src.exists():
            continue
        dest = asset_dir / src.name
        shutil.copy2(src, dest)
        copied.append(str(dest))
    return copied



def _materialize_result(
    today: str,
    decision: Any,
    content: dict[str, Any],
    voice_pack: dict[str, Any] | None,
    shopier_pack: dict[str, Any],
    media_bundle: Any,
    soft_sell_bridge: dict[str, Any] | None,
) -> dict[str, Any]:
    root = READY_DIR if decision.status == "ready_to_publish" else QUARANTINE_DIR
    package_dir = ensure_dir(root / today / decision.id)
    assets = _copy_assets(package_dir, media_bundle)
    payload = {
        "date": today,
        "decision": decision.model_dump() if hasattr(decision, "model_dump") else decision,
        "content": content,
        "voice_pack": voice_pack or {},
        "shopier": shopier_pack,
        "media_bundle": media_bundle.model_dump() if hasattr(media_bundle, "model_dump") else {},
        "soft_sell_bridge": soft_sell_bridge or {},
        "assets": assets,
    }
    write_json(package_dir / "manifest.json", payload)
    write_json(package_dir / "decision.json", payload["decision"])
    write_json(package_dir / "content.json", content)
    write_json(package_dir / "shopier.json", shopier_pack)
    write_json(package_dir / "media.json", payload["media_bundle"])
    write_json(package_dir / "soft_sell_bridge.json", payload["soft_sell_bridge"])
    write_text(package_dir / "summary.md", build_summary_md({
        "date": today,
        "content": content,
        "content_review": content.get("content_review", {}),
        "revenue_optimizer": content.get("revenue_optimizer", {}),
        "strategy_report": content.get("strategy_report", {}),
        "gatekeeper": {"ready_to_publish": 1 if decision.status == "ready_to_publish" else 0, "quarantine": 1 if decision.status == "quarantine" else 0},
        "shopier": shopier_pack,
        "social_accounts": content.get("social_accounts", {}),
        "outreach": content.get("outreach", {}),
        "deals": content.get("deals", {}),
        "signals": content.get("signals", {}),
        "inbox": content.get("inbox", {}),
        "warnings": content.get("warnings", []),
        "next_best_action": content.get("next_best_action", ""),
    }))
    return payload



def _update_indexes(today: str, package: dict[str, Any], decision: Any) -> None:
    index_path = READY_INDEX if decision.status == "ready_to_publish" else QUARANTINE_INDEX
    current = read_json(index_path, {})
    if not isinstance(current, dict):
        current = {}
    date_bucket = current.get(today, [])
    if not isinstance(date_bucket, list):
        date_bucket = []
    date_bucket.append({
        "id": decision.id,
        "status": decision.status,
        "decision_reason": getattr(decision, "decision_reason", ""),
        "package_dir": str((READY_DIR if decision.status == "ready_to_publish" else QUARANTINE_DIR) / today / decision.id),
    })
    current[today] = date_bucket
    write_json(index_path, current)



def _legacy_approval_summary(today: str, decision: Any) -> None:
    legacy = {
        "date": today,
        "pending_count": 0,
        "approved_count": 1 if decision.status == "ready_to_publish" else 0,
        "quarantine_count": 1 if decision.status == "quarantine" else 0,
        "items": [
            {
                "id": decision.id,
                "status": decision.status,
                "decision_reason": getattr(decision, "decision_reason", ""),
                "attempts": getattr(decision, "attempts", 1),
            }
        ],
    }
    write_json(LEGACY_APPROVAL_PATH, legacy)



def _read_social_accounts() -> list[dict[str, Any]]:
    path = REPO_ROOT / "data" / "social_accounts.csv"
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append({k: str(v or "").strip() for k, v in row.items()})
    return rows



def main() -> None:
    parser = argparse.ArgumentParser(description="Run the full automation pipeline and build a daily manifest.")
    parser.add_argument("--date", default=utc_today(), help="Override the processing date (YYYY-MM-DD).")
    today = parser.parse_args().date

    ensure_dir(OUTPUT_DIR)
    ensure_dir(STATE_DIR)
    ensure_dir(READY_DIR)
    ensure_dir(QUARANTINE_DIR)
    ensure_dir(MEDIA_ROOT)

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
    social_accounts_output = load_today_json("social_accounts", today)
    social_accounts = social_accounts_output.get("accounts", []) if isinstance(social_accounts_output, dict) else []
    if not social_accounts:
        social_accounts = _read_social_accounts()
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
    if isinstance(focus_plan, dict) and focus_plan:
        remember_plans([{"topic": focus_plan.get("top_topic", ""), "sector": focus_plan.get("top_sector", ""), "source": focus_plan.get("top_signal_source", "") }])

    shopier_bundle = sync_catalog(content, brand_voice, content_review, None, index=len(read_json(OUTPUT_DIR / "shopier_catalog.json", {}).get("products", [])) + 1)
    product_page = shopier_bundle.get("page", {}) if isinstance(shopier_bundle, dict) else {}
    media_bundle = build_media_bundle(content, brand_voice, product_page, out_dir=MEDIA_ROOT / today / str(content.get("topic", "content"))[:64])

    product_model = shopier_bundle.get("primary_product", {}) if isinstance(shopier_bundle, dict) else {}
    product_obj = None
    try:
        from departments.shopier_commerce.schemas import ShopierProduct
        product_obj = ShopierProduct.model_validate(product_model) if product_model else None
    except Exception:
        product_obj = None

    content_index = len(read_json(REPO_ROOT / "data" / "shopier_catalog.json", {}).get("products", []))
    soft_sell_bridge = attach_soft_sell_bridge(content_index, product_obj, caption=str(content.get("caption", ""))) if product_obj else None

    candidate_assets = [
        CandidateAsset(name="cover", kind="image", path=media_bundle.cover_png, alt_text=f"{content.get('topic', 'content')} cover"),
        CandidateAsset(name="story", kind="image", path=media_bundle.story_png, alt_text=f"{content.get('topic', 'content')} story"),
        CandidateAsset(name="square", kind="image", path=media_bundle.square_png, alt_text=f"{content.get('topic', 'content')} square"),
        CandidateAsset(name="brand_kit", kind="pdf", path=media_bundle.pdf_path, alt_text=f"{content.get('topic', 'content')} brand kit"),
    ]
    candidate_assets.extend(
        [
            CandidateAsset(name=Path(path).stem, kind="image", path=path, alt_text=f"{content.get('topic', 'content')} carousel" )
            for path in media_bundle.carousel_pngs
        ]
    )

    candidate_links = [product_page.get("conversion_url", "")] if isinstance(product_page, dict) and product_page.get("conversion_url") else []
    candidate = PublishCandidate(
        id=f"{today}-{str(content.get('topic', 'content')).lower().replace(' ', '-')[:60]}",
        title=str(product_page.get("title") or content.get("topic") or "İçerik paketi"),
        platform="multi_platform",
        language="tr",
        content=str(content.get("script", "")),
        caption=str(content.get("caption", "")),
        cta=str(product_page.get("cta") or content.get("cta") or "Detaylar için bağlantıyı incele."),
        hooks=[str(content.get("hook", ""))] if content.get("hook") else [],
        hashtags=[str(tag) for tag in content.get("hashtags", []) if str(tag).strip()],
        assets=candidate_assets,
        links=candidate_links,
        source=str(content.get("source", "pipeline")),
        metadata={
            "format": content.get("format", ""),
            "product_slug": product_model.get("slug", "") if isinstance(product_model, dict) else "",
            "product_name": product_model.get("name", "") if isinstance(product_model, dict) else "",
            "content_quality": content_quality,
            "content_review": content_review,
            "campaign_days": len(campaign_plan.get("campaign", [])) if isinstance(campaign_plan.get("campaign", []), list) else 0,
            "social_accounts": social_accounts,
            "soft_sell_bridge": soft_sell_bridge or {},
        },
    )

    def revise_fn(current: PublishCandidate, report: Any) -> PublishCandidate | None:
        return _build_revision_candidate(current, report, brand_voice)

    gatekeeper = AutoGatekeeper(max_attempts=3)
    decision = gatekeeper.review(candidate, voice_pack=brand_voice, revise_fn=revise_fn)

    package = _materialize_result(today, decision, content, brand_voice, shopier_bundle, media_bundle, soft_sell_bridge)
    _update_indexes(today, package, decision)
    _legacy_approval_summary(today, decision)

    warnings: list[str] = []
    for step in step_results:
        if not step.get("ok"):
            warnings.append(f"{step['step']} calisamadi: {step.get('error', 'unknown error')}")
    warnings += content_quality.get("warnings", [])
    warnings += content_review.get("voice_issues", [])
    if not decision.report.passed:
        warnings += decision.report.issues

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
        next_best_action = "Oncelik: inbox taki en sicak 5 yanita kisa ve guven veren donus yap ve bunlari publish paketine bagla."
    else:
        next_best_action = "Oncelik: en sicak lead ve en iyi urun uzerinden satisa kilitlen."

    overall_note = (
        "Hedef: tek niche odaklanan, organik buyuyen ve satisa kapanan bir icerik + gelir makinesi. "
        f"Bugun {review_score} review, {revenue_score} revenue, {campaign_days} kampanya gunu, {product_count} urun fikri ve gatekeeper statusu {decision.status}."
    )

    manifest = {
        "date": today,
        "step_results": step_results,
        "brands": brands,
        "brand_voice": brand_voice,
        "social_accounts": {"count": len(social_accounts), "accounts": social_accounts},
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
        "shopier": shopier_bundle,
        "gatekeeper": {
            "status": decision.status,
            "attempts": decision.attempts,
            "decision_reason": decision.decision_reason,
            "ready_to_publish": 1 if decision.status == "ready_to_publish" else 0,
            "quarantine": 1 if decision.status == "quarantine" else 0,
            "report": decision.report.model_dump() if hasattr(decision.report, "model_dump") else {},
        },
        "warnings": warnings,
        "next_best_action": next_best_action,
        "overall_note": overall_note,
        "soft_sell_bridge": soft_sell_bridge or {},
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
            "gatekeeper_status": decision.status,
            "warnings": warnings,
        }
    )

    print(f"[ok] manifest: {manifest_path}")
    print(f"[ok] summary:   {summary_path}")
    print(f"[ok] gatekeeper: {decision.status}")


if __name__ == "__main__":
    main()
