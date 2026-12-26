"""Auto gatekeeper for content and commerce outputs."""

from .critic_core import evaluate_candidate
from .gatekeeper_core import AutoGatekeeper, gate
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
