from __future__ import annotations

from pathlib import Path
from typing import Any

from runtime import STATE_DIR, read_json, write_json, utc_today


STATE_FILES = {
    "runs": STATE_DIR / "runs.json",
    "topics": STATE_DIR / "topics.json",
    "leads": STATE_DIR / "leads.json",
    "deals": STATE_DIR / "deals.json",
    "signals": STATE_DIR / "signals.json",
    "inbox": STATE_DIR / "inbox.json",
    "approvals": STATE_DIR / "approvals.json",
    "plans": STATE_DIR / "plans.json",
    "learnings": STATE_DIR / "learnings.json",
}


def load_state(name: str, default: Any) -> Any:
    return read_json(STATE_FILES[name], default)


def save_state(name: str, payload: Any) -> None:
    write_json(STATE_FILES[name], payload)


def append_run(entry: dict[str, Any]) -> dict[str, Any]:
    runs = load_state("runs", [])
    if not isinstance(runs, list):
        runs = []
    runs.append(entry)
    runs = runs[-90:]
    save_state("runs", runs)
    return entry


def remember_topic(topic: str, source: str) -> None:
    topics = load_state("topics", [])
    if not isinstance(topics, list):
        topics = []
    topic_key = topic.strip().lower()
    topics = [item for item in topics if isinstance(item, dict) and item.get("topic", "").strip().lower() != topic_key]
    topics.append({"topic": topic.strip(), "source": source, "date": utc_today()})
    save_state("topics", topics[-120:])


def remember_leads(items: list[dict[str, Any]]) -> None:
    leads = load_state("leads", [])
    if not isinstance(leads, list):
        leads = []
    seen = set()
    deduped = []
    for item in leads:
        if isinstance(item, dict):
            key = (item.get("isletme_adi", "") + "|" + item.get("iletisim", "")).strip().lower()
            if key and key not in seen:
                seen.add(key)
                deduped.append(item)
    for item in items:
        if isinstance(item, dict):
            key = (item.get("isletme_adi", "") + "|" + item.get("iletisim", "")).strip().lower()
            if key and key not in seen:
                seen.add(key)
                deduped.append(item)
    save_state("leads", deduped[-1000:])


def remember_deals(items: list[dict[str, Any]]) -> None:
    deals = load_state("deals", [])
    if not isinstance(deals, list):
        deals = []
    seen = set()
    deduped = []
    for item in deals:
        if isinstance(item, dict):
            key = (item.get("title", "") + "|" + item.get("link", "")).strip().lower()
            if key and key not in seen:
                seen.add(key)
                deduped.append(item)
    for item in items:
        if isinstance(item, dict):
            key = (item.get("title", "") + "|" + item.get("link", "")).strip().lower()
            if key and key not in seen:
                seen.add(key)
                deduped.append(item)
    save_state("deals", deduped[-1000:])


def remember_signals(items: list[dict[str, Any]]) -> None:
    signals = load_state("signals", [])
    if not isinstance(signals, list):
        signals = []
    seen = set()
    deduped = []
    for item in signals:
        if isinstance(item, dict):
            key = (item.get("title", "") + "|" + item.get("source", "")).strip().lower()
            if key and key not in seen:
                seen.add(key)
                deduped.append(item)
    for item in items:
        if isinstance(item, dict):
            key = (item.get("title", "") + "|" + item.get("source", "")).strip().lower()
            if key and key not in seen:
                seen.add(key)
                deduped.append(item)
    save_state("signals", deduped[-1000:])


def remember_inbox(items: list[dict[str, Any]]) -> None:
    inbox = load_state("inbox", [])
    if not isinstance(inbox, list):
        inbox = []
    inbox.extend(items)
    save_state("inbox", inbox[-1000:])


def remember_approvals(items: list[dict[str, Any]]) -> None:
    approvals = load_state("approvals", [])
    if not isinstance(approvals, list):
        approvals = []
    approvals.extend(items)
    save_state("approvals", approvals[-1000:])


def remember_plans(items: list[dict[str, Any]]) -> None:
    plans = load_state("plans", [])
    if not isinstance(plans, list):
        plans = []
    plans.extend(items)
    save_state("plans", plans[-500:])


def remember_learnings(items: list[dict[str, Any]]) -> None:
    learnings = load_state("learnings", [])
    if not isinstance(learnings, list):
        learnings = []
    seen = set()
    deduped = []
    for item in learnings:
        if isinstance(item, dict):
            key = (item.get("focus_shift", "") + "|" + item.get("system_rule", "")).strip().lower()
            if key and key not in seen:
                seen.add(key)
                deduped.append(item)
    for item in items:
        if isinstance(item, dict):
            key = (item.get("focus_shift", "") + "|" + item.get("system_rule", "")).strip().lower()
            if key and key not in seen:
                seen.add(key)
                deduped.append(item)
    save_state("learnings", deduped[-200:])
