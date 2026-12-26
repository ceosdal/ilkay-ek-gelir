from __future__ import annotations

import csv
import datetime
from pathlib import Path
from typing import Any

from runtime import clamp_text, ensure_dir, normalize_whitespace, write_json, write_text


DEFAULT_VOICE = {
    "tone": "güven veren, net, premium ama samimi",
    "style": ["kısa cümleler", "tek ana fikir", "yüksek güven", "somut fayda"],
    "cta_rules": ["tek aksiyon", "yumuşak kapanış", "abartısız çağrı"],
    "avoid": ["spam dili", "garanti vaadi", "aşırı emoji", "gereksiz iddia"],
}


def _load_brands(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append({k: normalize_whitespace(str(v or "")) for k, v in row.items()})
    return rows


def build_voice(brands: list[dict[str, Any]]) -> dict[str, Any]:
    active = [row for row in brands if row.get("active", "").lower() in {"1", "true", "yes", "y"}]
    rows = active or brands or []
    brand_names = [row.get("brand_name", "") for row in rows if row.get("brand_name")]
    voices = [row.get("voice", "") for row in rows if row.get("voice")]
    industries = [row.get("industry", "") for row in rows if row.get("industry")]

    tone = DEFAULT_VOICE["tone"]
    if voices:
        tone = clamp_text("; ".join(dict.fromkeys(v for v in voices if v)), 180)

    if any("premium" in (v or "").lower() for v in voices):
        tone = f"premium, {tone}"

    hooks = [
        f"{name} için tek mesaj, tek fayda, tek CTA" for name in brand_names[:5]
    ] or ["Tek konu, net fayda, güvenli CTA"]

    return {
        "tone": tone,
        "style": DEFAULT_VOICE["style"],
        "cta_rules": DEFAULT_VOICE["cta_rules"],
        "avoid": DEFAULT_VOICE["avoid"],
        "brand_names": brand_names,
        "industries": industries,
        "hooks": hooks,
        "active_brand_count": len(active),
        "brand_count": len(brands),
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    brands = _load_brands(Path("data/brands.csv"))
    voice = build_voice(brands)
    payload = {"date": today, "voice": voice, "brands": brands}

    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"brand_voice_{today}.json"
    md_path = out_dir / f"brand_voice_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Brand Voice ({today})\n"]
    lines.append(f"- Tone: {voice['tone']}")
    lines.append(f"- Active brand count: {voice['active_brand_count']}")
    lines.append(f"- Brand count: {voice['brand_count']}\n")
    lines.append("## Style")
    for item in voice["style"]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## CTA rules")
    for item in voice["cta_rules"]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Avoid")
    for item in voice["avoid"]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("## Hooks")
    for hook in voice["hooks"]:
        lines.append(f"- {hook}")

    write_text(md_path, "\n".join(lines))
    print(f"Brand voice yazildi: {json_path}")


if __name__ == "__main__":
    main()
