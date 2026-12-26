from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from pydantic import BaseModel, Field


REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
DB_PATH = STATE_DIR / "memory.sqlite3"


class MemoryEntry(BaseModel):
    kind: str
    score: float = 0.0
    hook: str = ""
    cta: str = ""
    format: str = ""
    platform: str = ""
    source: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    outcome: str = ""
    note: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass(slots=True)
class TrainingMix:
    winners: list[dict[str, Any]]
    rejected: list[dict[str, Any]]
    positive_ratio: float


def _connect() -> sqlite3.Connection:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_memory_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS winners (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                score REAL NOT NULL DEFAULT 0,
                hook TEXT NOT NULL DEFAULT '',
                cta TEXT NOT NULL DEFAULT '',
                format TEXT NOT NULL DEFAULT '',
                platform TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT '',
                payload_json TEXT NOT NULL DEFAULT '{}',
                outcome TEXT NOT NULL DEFAULT '',
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rejected (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                score REAL NOT NULL DEFAULT 0,
                hook TEXT NOT NULL DEFAULT '',
                cta TEXT NOT NULL DEFAULT '',
                format TEXT NOT NULL DEFAULT '',
                platform TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT '',
                payload_json TEXT NOT NULL DEFAULT '{}',
                outcome TEXT NOT NULL DEFAULT '',
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def _insert(table: str, entry: MemoryEntry) -> MemoryEntry:
    init_memory_db()
    with _connect() as conn:
        conn.execute(
            f"""
            INSERT INTO {table}
                (kind, score, hook, cta, format, platform, source, payload_json, outcome, note, created_at)
            VALUES
                (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.kind,
                entry.score,
                entry.hook,
                entry.cta,
                entry.format,
                entry.platform,
                entry.source,
                json.dumps(entry.payload, ensure_ascii=False),
                entry.outcome,
                entry.note,
                entry.created_at,
            ),
        )
        conn.commit()
    return entry


def remember_winner(
    *,
    kind: str,
    score: float,
    hook: str = "",
    cta: str = "",
    format: str = "",
    platform: str = "",
    source: str = "",
    payload: dict[str, Any] | None = None,
    outcome: str = "",
    note: str = "",
) -> MemoryEntry:
    entry = MemoryEntry(
        kind=kind,
        score=score,
        hook=hook,
        cta=cta,
        format=format,
        platform=platform,
        source=source,
        payload=payload or {},
        outcome=outcome,
        note=note,
    )
    return _insert("winners", entry)


def remember_rejected(
    *,
    kind: str,
    score: float,
    hook: str = "",
    cta: str = "",
    format: str = "",
    platform: str = "",
    source: str = "",
    payload: dict[str, Any] | None = None,
    outcome: str = "rejected",
    note: str = "",
) -> MemoryEntry:
    entry = MemoryEntry(
        kind=kind,
        score=score,
        hook=hook,
        cta=cta,
        format=format,
        platform=platform,
        source=source,
        payload=payload or {},
        outcome=outcome,
        note=note,
    )
    return _insert("rejected", entry)


def _rows(table: str, limit: int = 50, kind: str | None = None) -> list[dict[str, Any]]:
    init_memory_db()
    query = f"SELECT * FROM {table}"
    params: list[Any] = []
    if kind:
        query += " WHERE kind = ?"
        params.append(kind)
    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()
    out: list[dict[str, Any]] = []
    for row in rows:
        payload = {}
        try:
            payload = json.loads(row["payload_json"]) if row["payload_json"] else {}
        except Exception:
            payload = {}
        out.append(
            {
                "kind": row["kind"],
                "score": row["score"],
                "hook": row["hook"],
                "cta": row["cta"],
                "format": row["format"],
                "platform": row["platform"],
                "source": row["source"],
                "payload": payload,
                "outcome": row["outcome"],
                "note": row["note"],
                "created_at": row["created_at"],
            }
        )
    return out


def sample_winners(limit: int = 20, kind: str | None = None) -> list[dict[str, Any]]:
    return _rows("winners", limit=limit, kind=kind)


def sample_rejected(limit: int = 20, kind: str | None = None) -> list[dict[str, Any]]:
    return _rows("rejected", limit=limit, kind=kind)


def build_training_mix(limit: int = 20, positive_ratio: float = 0.7) -> TrainingMix:
    pos_limit = max(1, int(limit * positive_ratio))
    neg_limit = max(1, limit - pos_limit)
    return TrainingMix(
        winners=sample_winners(pos_limit),
        rejected=sample_rejected(neg_limit),
        positive_ratio=positive_ratio,
    )


def top_patterns(kind: str | None = None, limit: int = 10) -> list[dict[str, Any]]:
    winners = sample_winners(limit=100, kind=kind)
    patterns: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in winners:
        key = (row.get("hook", ""), row.get("cta", ""), row.get("format", ""))
        bucket = patterns.setdefault(
            key,
            {
                "hook": row.get("hook", ""),
                "cta": row.get("cta", ""),
                "format": row.get("format", ""),
                "platform": row.get("platform", ""),
                "count": 0,
                "best_score": 0,
            },
        )
        bucket["count"] += 1
        bucket["best_score"] = max(bucket["best_score"], float(row.get("score", 0) or 0))
    ranked = sorted(patterns.values(), key=lambda item: (item["best_score"], item["count"]), reverse=True)
    return ranked[:limit]
