from __future__ import annotations

import csv
import datetime
from pathlib import Path
from typing import Any

from runtime import clamp_text, ensure_dir, normalize_whitespace, read_json, write_json, write_text
from state_store import remember_inbox


KEYWORDS = {
    "positive": ["interested", "fiyat", "price", "details", "send", "oru", "tamam", "evet"],
    "later": ["later", "sonra", "hafta", "next week", "bir ara"],
    "not_now": ["not now", "şu an", "not interested", "gerek yok"],
    "wrong_person": ["wrong person", "yanlış kişi", "not me", "ben değilim"],
}


def classify_message(text: str) -> dict[str, Any]:
    normalized = normalize_whitespace(text).lower()
    for label, words in KEYWORDS.items():
        if any(word in normalized for word in words):
            return {"label": label, "confidence": 0.75, "reason": f"matched {label} keywords"}
    if any(term in normalized for term in ["how much", "kaç para", "ücret", "cost"]):
        return {"label": "price", "confidence": 0.8, "reason": "pricing intent"}
    return {"label": "unknown", "confidence": 0.45, "reason": "no obvious intent"}


def suggestion_for(label: str) -> str:
    mapping = {
        "positive": "Teşekkür et, kısa örnek gönder ve 1 sonraki adımı öner.",
        "price": "Fiyat aralığını netleştir ve paket seçeneklerini paylaş.",
        "later": "Hatırlatma için tarih öner ve kısa follow-up planla.",
        "not_now": "Nazikçe kapat ve kapıyı açık bırak.",
        "wrong_person": "Doğru kişiyi sor ve iletişimi uygun kişiye yönlendir.",
        "unknown": "Kısa, güven veren bir açıklama iste.",
    }
    return mapping.get(label, mapping["unknown"])


def load_messages() -> list[dict[str, Any]]:
    csv_path = Path("data/inbox_messages.csv")
    messages: list[dict[str, Any]] = []
    if csv_path.exists():
        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                raw = normalize_whitespace(str(row.get("message", "") or row.get("text", "") or ""))
                if raw:
                    messages.append(
                        {
                            "source": normalize_whitespace(str(row.get("source", "") or "manual")),
                            "sender": normalize_whitespace(str(row.get("sender", "") or "")),
                            "message": raw,
                        }
                    )

    json_path = Path("state") / "inbox_incoming.json"
    if json_path.exists():
        data = read_json(json_path, [])
        if isinstance(data, list):
            for row in data:
                if isinstance(row, dict):
                    raw = normalize_whitespace(str(row.get("message", "") or ""))
                    if raw:
                        messages.append(
                            {
                                "source": normalize_whitespace(str(row.get("source", "") or "state")),
                                "sender": normalize_whitespace(str(row.get("sender", "") or "")),
                                "message": raw,
                            }
                        )
    return messages


def main() -> None:
    today = datetime.date.today().isoformat()
    messages = load_messages()
    processed: list[dict[str, Any]] = []

    for msg in messages:
        classification = classify_message(msg.get("message", ""))
        processed.append(
            {
                **msg,
                "classification": classification,
                "suggested_reply": suggestion_for(str(classification.get("label", "unknown"))),
                "short_reply": clamp_text(
                    f"{suggestion_for(str(classification.get('label', 'unknown')))} | Mesaj: {msg.get('message', '')}",
                    220,
                ),
            }
        )

    processed.sort(key=lambda item: item.get("classification", {}).get("confidence", 0), reverse=True)

    payload = {"date": today, "count": len(processed), "messages": processed}
    remember_inbox(processed)
    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"inbox_{today}.json"
    md_path = out_dir / f"inbox_{today}.md"
    write_json(json_path, payload)

    lines = [f"# Unified Inbox ({today})\n"]
    for item in processed:
        cls = item.get("classification", {})
        lines.append(f"## {item.get('sender') or 'Unknown'}")
        lines.append(f"- Source: {item.get('source') or '-'}")
        lines.append(f"- Label: {cls.get('label', 'unknown')} ({cls.get('confidence', 0)})")
        lines.append(f"- Message: {item.get('message', '')}")
        lines.append(f"- Suggested reply: {item.get('suggested_reply', '')}\n")
    write_text(md_path, "\n".join(lines))
    print(f"Inbox yazildi: {json_path}")


if __name__ == "__main__":
    main()
