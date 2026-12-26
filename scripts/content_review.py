from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from quality_gate import score_content
from runtime import ensure_dir, normalize_whitespace, read_json, write_json, write_text


VOICE_HINTS = {
    "premium": ["premium", "kurumsal", "güven", "net"],
    "direct": ["tek mesaj", "tek fayda", "tek cta", "kısa"],
    "friendly": ["samimi", "yumuşak", "insan", "destek"],
}


def _read(path: Path) -> dict[str, Any]:
    data = read_json(path, {})
    return data if isinstance(data, dict) else {}


def _match_voice(text: str, voice: dict[str, Any]) -> tuple[list[str], list[str]]:
    normalized = normalize_whitespace(text).lower()
    issues: list[str] = []
    positives: list[str] = []

    avoid = voice.get("avoid", []) if isinstance(voice, dict) else []
    for item in avoid if isinstance(avoid, list) else []:
        if item and item.lower() in normalized:
            issues.append(f"Avoid listesine takıldı: {item}")

    for label, keywords in VOICE_HINTS.items():
        if any(keyword in normalized for keyword in keywords):
            positives.append(label)

    if not positives:
        issues.append("Ton çok genel kaldı")

    if len(normalized) < 80:
        issues.append("Metin kısa")

    return issues, positives


def review(content: dict[str, Any], voice: dict[str, Any]) -> dict[str, Any]:
    script = str(content.get("script", ""))
    caption = str(content.get("caption", ""))
    cta = str(content.get("cta", ""))
    joined = f"{script}\n{caption}\n{cta}"

    content_score = score_content(content)
    voice_issues, positives = _match_voice(joined, voice)
    score = int(content_score.get("score", 0))

    if positives:
        score += min(10, len(positives) * 3)
    if voice_issues:
        score -= min(24, len(voice_issues) * 6)

    if not content.get("topic"):
        score -= 20
        voice_issues.append("Konu boş")

    score = max(0, min(100, score))
    recommendations = [
        "Hook'u daha somut yap",
        "CTA'yı tek aksiyona indir",
        "Caption'ı daha net fayda ile bitir",
    ]
    if score >= 85:
        recommendations = ["Yayınlanabilir", "A/B test için ikinci varyant çıkar"]

    return {
        "score": score,
        "content_quality": content_score,
        "voice_issues": voice_issues,
        "voice_hits": positives,
        "recommendations": recommendations,
        "summary": " / ".join(voice_issues[:3]) if voice_issues else "Uyumlu",
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    content = _read(Path("output") / f"content_{today}.json")
    voice_pack = _read(Path("output") / f"brand_voice_{today}.json")
    voice = voice_pack.get("voice", {}) if isinstance(voice_pack, dict) else {}
    if not isinstance(voice, dict):
        voice = {}

    if not content:
        result = {
            "date": today,
            "score": 0,
            "summary": "Content output bulunamadi",
            "voice_issues": ["content missing"],
            "voice_hits": [],
            "recommendations": ["Önce content_factory çalıştır"],
        }
    else:
        result = {"date": today, **review(content, voice)}

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"content_review_{today}.json"
    md_path = out_dir / f"content_review_{today}.md"
    write_json(json_path, result)

    lines = [f"# Content Review ({today})\n"]
    lines.append(f"- Score: {result.get('score', 0)}")
    lines.append(f"- Summary: {result.get('summary', '')}\n")
    if result.get("voice_hits"):
        lines.append("## Voice hits")
        for hit in result["voice_hits"]:
            lines.append(f"- {hit}")
        lines.append("")
    if result.get("voice_issues"):
        lines.append("## Voice issues")
        for issue in result["voice_issues"]:
            lines.append(f"- {issue}")
        lines.append("")
    if result.get("recommendations"):
        lines.append("## Recommendations")
        for rec in result["recommendations"]:
            lines.append(f"- {rec}")
        lines.append("")
    write_text(md_path, "\n".join(lines))
    print(f"Content review yazildi: {json_path}")


if __name__ == "__main__":
    main()
