"""Auto gatekeeper for content and commerce outputs."""

from .critic import evaluate_candidate
from .gatekeeper import AutoGatekeeper, gate
from .schemas import CandidateAsset, CriticReport, GateDecision, PublishCandidate

__all__ = [
    "AutoGatekeeper",
    "gate",
    "GateDecision",
    "CriticReport",
    "evaluate_candidate",
    "CandidateAsset",
    "PublishCandidate",
]
