from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from runtime import ensure_dir, read_json, write_json, write_text


def _read(path: Path) -> dict[str, Any]:
    data = read_json(path, {})
    return data if isinstance(data, dict) else {}


def build_report(manifest: dict[str, Any], brand_voice: dict[str, Any], content_review: dict[str, Any], campaign_plan: dict[str, Any]) -> dict[str, Any]:
    content = manifest.get("content", {}) if isinstance(manifest, dict) else {}
    focus = manifest.get("focus_plan", {}) if isinstance(manifest, dict) else {}
    health = manifest.get("healthcheck", {}) if isinstance(manifest, dict) else {}
    approvals = manifest.get("approvals", {}) if isinstance(manifest, dict) else {}
    warnings = list(manifest.get("warnings", [])) if isinstance(manifest.get("warnings", []), list) else []

    score = 100
    score -= min(30, len(warnings) * 3)
    score += min(10, int(content_review.get("score", 0) // 10))
    score += 5 if health.get("ok") else -15
    score += 5 if approvals.get("pending_count", 0) > 0 else -5
    score = max(0, min(100, score))

    top_topic = str(focus.get("top_topic") or content.get("topic") or "organik büyüme")
    top_sector = str(focus.get("top_sector") or "SME")
    tone = str(brand_voice.get("voice", {}).get("tone", "güven veren, net")) if isinstance(brand_voice, dict) else "güven veren, net"

    strengths = [
        f"Odak konusu: {top_topic}",
        f"Sektör odağı: {top_sector}",
        f"Marka tonu: {tone}",
    ]
    bottlenecks = []
    if warnings:
        bottlenecks.append(f"{len(warnings)} uyarı üretildi")
    if not health.get("ok"):
        bottlenecks.append("Healthcheck tam değil")
    if content_review.get("score", 0) < 80:
        bottlenecks.append("Content review daha sıkı olabilir")

    next_steps = [
        "En iyi performanslı hook'u 3 varyanta böl",
        "Aynı mesajı video + carousel + thread olarak yeniden paketle",
        "Lead için kişiselleştirilmiş follow-up kuyruğu oluştur",
    ]
    if campaign_plan.get("campaign"):
        first = campaign_plan["campaign"][0]
        next_steps.insert(0, f"İlk kampanya günü: {first.get('platform', '')} / {first.get('theme', '')}")

    return {
        "date": manifest.get("date"),
        "score": score,
        "top_topic": top_topic,
        "top_sector": top_sector,
        "tone": tone,
        "strengths": strengths,
        "bottlenecks": bottlenecks,
        "next_steps": next_steps,
        "content_quality": content_review.get("score", 0),
        "healthcheck_ok": bool(health.get("ok", False)),
        "approval_pending": int(approvals.get("pending_count", 0) or 0),
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    manifest = _read(Path("output") / f"manifest_{today}.json")
    brand_voice = _read(Path("output") / f"brand_voice_{today}.json")
    content_review = _read(Path("output") / f"content_review_{today}.json")
    campaign_plan = _read(Path("output") / f"campaign_plan_{today}.json")

    report = build_report(manifest, brand_voice, content_review, campaign_plan)
    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"strategy_report_{today}.json"
    md_path = out_dir / f"strategy_report_{today}.md"
    write_json(json_path, report)

    lines = [f"# Strategy Report ({today})\n"]
    lines.append(f"- Score: {report['score']}")
    lines.append(f"- Top topic: {report['top_topic']}")
    lines.append(f"- Top sector: {report['top_sector']}")
    lines.append(f"- Tone: {report['tone']}")
    lines.append("")
    lines.append("## Strengths")
    for item in report.get("strengths", []):
        lines.append(f"- {item}")
    lines.append("")
    if report.get("bottlenecks"):
        lines.append("## Bottlenecks")
        for item in report["bottlenecks"]:
            lines.append(f"- {item}")
        lines.append("")
    lines.append("## Next steps")
    for item in report.get("next_steps", []):
        lines.append(f"- {item}")
    lines.append("")
    lines.append(f"- Content quality: {report['content_quality']}")
    lines.append(f"- Healthcheck ok: {report['healthcheck_ok']}")
    lines.append(f"- Approval pending: {report['approval_pending']}")
    write_text(md_path, "\n".join(lines))
    print(f"Strategy report yazildi: {json_path}")


if __name__ == "__main__":
    main()
