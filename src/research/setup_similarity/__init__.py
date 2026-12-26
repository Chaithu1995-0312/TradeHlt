"""research.setup_similarity — causal nearest-neighbour score for CRT trade candidates (research only).

See gate.py. Nothing here is imported by the engine, the production config or any gate.
"""
from research.setup_similarity.gate import (
    COLD,
    SCORED,
    Candidate,
    GateDecision,
    SetupMemory,
    SimilarityConfig,
    SimilarityGate,
    load_candidates,
    replay,
)

__all__ = [
    "COLD",
    "SCORED",
    "Candidate",
    "GateDecision",
    "SetupMemory",
    "SimilarityConfig",
    "SimilarityGate",
    "load_candidates",
    "replay",
]
