from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from core.memory.store import remember_rejected, remember_winner

from .critic_core import evaluate_candidate
from .schemas import GateDecision, PublishCandidate


REPO_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = REPO_ROOT / "state"
OUTPUT_DIR = REPO_ROOT / "output"


class AutoGatekeeper:
    """High-precision, zero-touch gatekeeper for publishable outputs."""

    def __init__(self, max_attempts: int = 3) -> None:
        self.max_attempts = max(1, max_attempts)
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self.audit_path = STATE_DIR / "gatekeeper_audit.jsonl"
        self.quarantine_path = STATE_DIR / "quarantine.jsonl"

    def _write_jsonl(self, path: Path, payload: dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def _coerce_candidate(self, candidate: PublishCandidate | dict[str, Any]) -> PublishCandidate:
        if isinstance(candidate, PublishCandidate):
            return candidate
        return PublishCandidate.model_validate(candidate)

    def _quarantine(self, candidate: PublishCandidate, report: Any, reason: str, attempt: int) -> GateDecision:
        print("=== QUARANTINE DETAY ===", "reason:", reason, "report:", report.model_dump() if hasattr(report, "model_dump") else report)
        remember_rejected(
            kind="publish_candidate",
            score=float(report.overall),
            hook=(candidate.hooks[0] if candidate.hooks else ""),
            cta=candidate.cta,
            format=candidate.metadata.get("format", "") if isinstance(candidate.metadata, dict) else "",
            platform=candidate.platform,
            source=candidate.source,
            payload=candidate.model_dump(),
            outcome="quarantine",
            note=reason,
        )
        payload = {
            "candidate_id": candidate.id,
            "status": "quarantine",
            "reason": reason,
            "attempt": attempt,
            "report": report.model_dump() if hasattr(report, "model_dump") else asdict(report),
            "candidate": candidate.model_dump(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._write_jsonl(self.quarantine_path, payload)
        self._write_jsonl(self.audit_path, payload)
        return GateDecision(
            id=candidate.id,
            status="quarantine",
            attempts=attempt,
            report=report,
            candidate=candidate,
            decision_reason=reason,
            quarantined=True,
        )

    def review(
        self,
        candidate: PublishCandidate | dict[str, Any],
        voice_pack: dict[str, Any] | None = None,
        revise_fn: Callable[[PublishCandidate, Any], PublishCandidate | dict[str, Any] | None] | None = None,
    ) -> GateDecision:
        current = self._coerce_candidate(candidate)
        last_report = None

        for attempt in range(1, self.max_attempts + 1):
            report = evaluate_candidate(current, voice_pack=voice_pack)
            last_report = report
            audit_payload = {
                "candidate_id": current.id,
                "attempt": attempt,
                "candidate": current.model_dump(),
                "report": report.model_dump(),
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            self._write_jsonl(self.audit_path, audit_payload)

            if report.passed:
                remember_winner(
                    kind="publish_candidate",
                    score=float(report.overall),
                    hook=(current.hooks[0] if current.hooks else ""),
                    cta=current.cta,
                    format=current.metadata.get("format", "") if isinstance(current.metadata, dict) else "",
                    platform=current.platform,
                    source=current.source,
                    payload=current.model_dump(),
                    outcome="ready_to_publish",
                    note="passed gatekeeper",
                )
                return GateDecision(
                    id=current.id,
                    status="ready_to_publish",
                    attempts=attempt,
                    report=report,
                    candidate=current,
                    decision_reason="passed all gates",
                    quarantined=False,
                )

            if attempt < self.max_attempts and revise_fn is not None:
                revised = revise_fn(current, report)
                if revised is not None:
                    current = self._coerce_candidate(revised)
                    continue

        assert last_report is not None
        return self._quarantine(
            current,
            last_report,
            reason="3 attempts sonunda kalite barajı geçilemedi",
            attempt=self.max_attempts,
        )



def gate(candidate: PublishCandidate | dict[str, Any], voice_pack: dict[str, Any] | None = None, revise_fn=None) -> GateDecision:
    return AutoGatekeeper().review(candidate, voice_pack=voice_pack, revise_fn=revise_fn)
