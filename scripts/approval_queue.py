from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

from runtime import ensure_dir, read_json, write_json, write_text


QUEUE_PATH = Path("state") / "approval_queue.json"


def load_queue() -> list[dict[str, Any]]:
    data = read_json(QUEUE_PATH, [])
    return data if isinstance(data, list) else []


def save_queue(items: list[dict[str, Any]]) -> None:
    write_json(QUEUE_PATH, items)


def add_item(item: dict[str, Any]) -> dict[str, Any]:
    queue = load_queue()
    item_id = str(item.get("id") or f"item-{len(queue)+1}")
    normalized = {
        "id": item_id,
        "created_at": item.get("created_at") or datetime.datetime.utcnow().isoformat() + "Z",
        "status": item.get("status", "pending"),
        **item,
    }

    replaced = False
    for index, existing in enumerate(queue):
        if str(existing.get("id")) == item_id:
            queue[index] = normalized
            replaced = True
            break
    if not replaced:
        queue.append(normalized)
    save_queue(queue[-500:])
    return normalized


def mark_item(item_id: str, status: str, note: str | None = None) -> bool:
    queue = load_queue()
    changed = False
    for item in queue:
        if str(item.get("id")) == str(item_id):
            item["status"] = status
            if note:
                item["note"] = note
            item["updated_at"] = datetime.datetime.utcnow().isoformat() + "Z"
            changed = True
    if changed:
        save_queue(queue)
    return changed


def build_summary() -> dict[str, Any]:
    queue = load_queue()
    pending = [item for item in queue if item.get("status") == "pending"]
    approved = [item for item in queue if item.get("status") == "approved"]
    rejected = [item for item in queue if item.get("status") == "rejected"]
    return {
        "count": len(queue),
        "pending": pending,
        "approved": approved,
        "rejected": rejected,
    }


def main() -> None:
    summary = build_summary()
    out_dir = ensure_dir(Path("output"))
    json_path = out_dir / f"approval_queue_{datetime.date.today().isoformat()}.json"
    md_path = out_dir / f"approval_queue_{datetime.date.today().isoformat()}.md"
    write_json(json_path, summary)
    lines = ["# Approval Queue\n", f"- Pending: {len(summary['pending'])}", f"- Approved: {len(summary['approved'])}", f"- Rejected: {len(summary['rejected'])}"]
    for item in summary["pending"][:20]:
        lines.append(f"- {item.get('id')} | {item.get('title', item.get('platform', 'item'))}")
    write_text(md_path, "\n".join(lines))
    print(f"Approval queue yazildi: {json_path}")


if __name__ == "__main__":
    main()
