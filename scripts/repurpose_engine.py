from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from platform_adapters import build_platform_variants
from runtime import clamp_text, ensure_dir, normalize_whitespace, write_json, write_text


REUSE_FORMATS = ["carousel", "newsletter", "email", "thread", "story", "thumbnail", "first_comment"]


def _base_topic(payload: dict[str, Any]) -> str:
    return normalize_whitespace(str(payload.get("topic", ""))) or "icerik"


def build_repurpose_bundle(payload: dict[str, Any]) -> dict[str, Any]:
    topic = _base_topic(payload)
    script = normalize_whitespace(str(payload.get("script", "")))
    caption = normalize_whitespace(str(payload.get("caption", "")))
    variants = build_platform_variants(payload)

    return {
        "carousel": {
            "title": f"{topic} icin 5 slaytlik anlatim",
            "slides": [
                f"Sorun: {topic} neden onemli?",
                "Neden calisiyor?",
                "1. adim: net teklif",
                "2. adim: guven sinyali",
                "3. adim: tek CTA",
            ],
        },
        "newsletter": {
            "subject": f"Bugunun en etkili {topic} fikri",
            "body": clamp_text(
                f"Bugun {topic} icin basit ama etkili bir sistem kuruyoruz. {script[:380]}",
                1200,
            ),
        },
        "email": {
            "subject": f"{topic} icin hizli teklif",
            "body": clamp_text(
                f"Merhaba, {topic} odakli hizli bir fayda paketi hazirladim. {caption} Detaylar icin iletisime gecebiliriz.",
                900,
            ),
        },
        "thread": {
            "hook": f"{topic} uzerinden 3 adimli sistem:",
            "points": [
                "Tek sorun sec",
                "Tek fayda paketle",
                "Tek kanalda yayina ver",
            ],
        },
        "story": {
            "frames": [
                f"{topic} neden önemli?",
                "Sorun burada",
                "Cozum burada",
                "Fazla detay yok",
                "Tek CTA",
            ],
        },
        "thumbnail": {
            "title": f"{topic} icin hizli sistem",
            "text": "Kisa, net, premium",
        },
        "first_comment": {
            "text": f"Isteyenler icin {topic} versiyonunu paylasabilirim.",
        },
        "platform_variants": variants,
        "source_caption": caption,
    }


def main() -> None:
    today = datetime.date.today().isoformat()
    input_path = Path("output") / f"content_{today}.json"
    if not input_path.exists():
        print(f"[warn] {input_path} bulunamadi.")
        return

    import json

    payload = json.loads(input_path.read_text(encoding="utf-8"))
    bundle = build_repurpose_bundle(payload if isinstance(payload, dict) else {})
    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"repurpose_{today}.json"
    md_path = out_dir / f"repurpose_{today}.md"
    write_json(json_path, bundle)

    lines = [f"# Repurpose Pack ({today})\n"]
    for key in REUSE_FORMATS:
        item = bundle.get(key, {})
        lines.append(f"## {key}")
        for sub_key, value in item.items():
            if isinstance(value, list):
                lines.append(f"- {sub_key}: {', '.join(map(str, value))}")
            else:
                lines.append(f"- {sub_key}: {value}")
        lines.append("")
    write_text(md_path, "\n".join(lines))
    print(f"Repurpose bundle yazildi: {json_path}")


if __name__ == "__main__":
    main()
