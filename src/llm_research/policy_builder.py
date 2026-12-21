# policy_builder.py — converts frozen ExtractedPolicy → deterministic Python filter/booster
# No LLM involvement. Policy must be frozen (saved) before this runs.
# Output is a callable PolicyEngine used by ForwardTester.
#
import logging
from src.llm_research import safe_expr
from src.llm_research.pattern_extractor import ExtractedPolicy
from src.config_layer.strict_config import tunables as _tunables

# Config-first (2026-10-21): thresholds / token budgets / fallback policy live in the top-level `llm_research_params` section.
_LR = _tunables("llm_research_params", ("policy_default_factor", "factor_cap", "neutral_confidence", "tier1_confidence", "tier2_confidence", ), consumer="llm_research")


log = logging.getLogger(__name__)


class PolicyEngine:
    """
    Deterministic filter/booster engine built from frozen ExtractedPolicy.

    Usage:
        engine = PolicyEngine.from_policy(policy)
        decision = engine.evaluate(features)
        # decision: {"tier": "TIER_1|TIER_2|TIER_3", "action": "TRADE|BLOCK", "factor": float}
    """

    def __init__(self, filters: list, boosters: list, tier_rules: dict, confidence_formula: str,
                 source: str = ""):
        self._filters = filters
        self._boosters = boosters
        self._tier_rules = tier_rules
        self._confidence_formula = confidence_formula
        self._source = source   # read by forward_tester.run_forward_test (ForwardTestReport.policy_source)
        # Parsed once; an expression outside safe_expr's grammar stays None and never matches.
        self._formula_tree = (safe_expr.try_parse(confidence_formula, kind="formula")
                              if confidence_formula else None)

    @classmethod
    def from_policy(cls, policy: ExtractedPolicy) -> "PolicyEngine":
        return cls(
            filters=policy.filters,
            boosters=policy.boosters,
            tier_rules=policy.tier_rules,
            confidence_formula=policy.confidence_formula,
            source=policy.source,
        )

    def evaluate(self, features: dict) -> dict:
        """
        Evaluate a feature dict against the policy.
        Returns:
            {
                "tier": "TIER_1" | "TIER_2" | "TIER_3",
                "action": "TRADE" | "BLOCK",
                "factor": float (1.0 = normal size),
                "confidence": float,
                "blocked_by": str (if blocked),
            }
        """
        # ── Compute confidence score ───────────────────────────────────────
        confidence = self._compute_confidence(features)

        # ── Apply filters (BLOCK gates) ────────────────────────────────────
        for f in self._filters:
            if _eval_condition(f.get("condition", ""), features):
                return {
                    "tier": "TIER_3",
                    "action": "BLOCK",
                    "factor": 0.0,
                    "confidence": confidence,
                    "blocked_by": f.get("condition", "unknown"),
                }

        # ── Determine tier ─────────────────────────────────────────────────
        tier = self._classify_tier(features, confidence)

        if tier == "TIER_3":
            return {"tier": "TIER_3", "action": "BLOCK", "factor": 0.0, "confidence": confidence, "blocked_by": "tier_3"}

        # ── Apply boosters ─────────────────────────────────────────────────
        factor = _LR["policy_default_factor"]
        for b in self._boosters:
            if _eval_condition(b.get("condition", ""), features):
                factor = max(factor, float(b.get("factor", _LR["policy_default_factor"])))

        return {
            "tier": tier,
            "action": "TRADE",
            "factor": min(factor, _LR["factor_cap"]),  # cap (llm_research_params.factor_cap)
            "confidence": confidence,
            "blocked_by": None,
        }

    def _compute_confidence(self, features: dict) -> float:
        """Evaluate the LLM-provided confidence formula against features."""
        if not self._confidence_formula:
            return _LR["neutral_confidence"]
        if self._formula_tree is None:
            return _LR["neutral_confidence"]
        try:
            return max(0.0, min(1.0, float(safe_expr.evaluate(self._formula_tree, features))))
        except (KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError):
            return _LR["neutral_confidence"]

    def _classify_tier(self, features: dict, confidence: float) -> str:
        """Classify into TIER_1/TIER_2/TIER_3 based on confidence formula thresholds."""
        # If tier_rules contain conditions, try to evaluate them
        t1 = self._tier_rules.get("TIER_1", "")
        t2 = self._tier_rules.get("TIER_2", "")

        if t1 and _eval_condition(t1, features):
            return "TIER_1"
        if t2 and _eval_condition(t2, features):
            return "TIER_2"

        # Fallback: confidence-based tiering
        if confidence >= _LR["tier1_confidence"]:
            return "TIER_1"
        elif confidence >= _LR["tier2_confidence"]:
            return "TIER_2"
        return "TIER_3"


def _eval_condition(condition: str, features: dict) -> bool:
    """
    Evaluate a simple feature condition string through safe_expr (never eval()).
    Supports: comparisons (<, >, <=, >=, ==, !=) over feature names, numbers and + - * /,
    joined by AND / OR. Returns False when the text is outside that grammar or a named
    feature is missing / non-numeric in `features` (safe default).
    """
    if not condition or condition.lower() in ("everything else", ""):
        return False
    tree = safe_expr.try_parse(condition, kind="condition")
    if tree is None:
        return False
    try:
        return bool(safe_expr.evaluate(tree, features))
    except (KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError):
        return False