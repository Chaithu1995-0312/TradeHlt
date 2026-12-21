# pattern_extractor.py — LLM-based pattern extraction from historical trade data
# Used OFFLINE only. Output (policy.json) is frozen before any forward test.
# LLM extracts rules + weights from past trades; does NOT predict future trades.
#
import csv
import json
import logging
from pathlib import Path
from dataclasses import dataclass, field
from src.config_layer.strict_config import tunables as _tunables
from src.llm_research import safe_expr

# Config-first (2026-10-21): thresholds / token budgets / fallback policy live in the top-level `llm_research_params` section.
_LR = _tunables("llm_research_params", ("extract_max_tokens", "extract_temperature", "fallback_booster_factor", "fallback_weights", "factor_cap", ), consumer="llm_research")

# Structural limits of the policy shape (also stated in the prompt). Not tunables: they define
# what a policy IS, and a reply that breaks them is rejected and retried, never truncated.
MAX_FILTERS = 5
MAX_BOOSTERS = 3
MAX_ATTEMPTS = 2          # first reply + one retry with the validation errors
_POLICY_KEYS = {"rules", "filters", "boosters", "weights", "confidence_formula", "tier_rules"}


log = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are a quantitative trading analyst. Analyze the provided historical trade data and
extract pattern rules that explain wins vs losses. 

OUTPUT JSON only:
{
  "rules": [
    "<condition that correlates with losses — avoid>",
    "<condition that correlates with wins — prefer>"
  ],
  "filters": [
    {"condition": "<feature_expr>", "action": "BLOCK", "reason": "<why>"}
  ],
  "boosters": [
    {"condition": "<feature_expr>", "action": "INCREASE_SIZE", "factor": <float>, "reason": "<why>"}
  ],
  "weights": {
    "<feature_name>": <0.0–1.0 importance weight>
  },
  "confidence_formula": "<e.g.: 0.4 * fusion_score + 0.3 * feature_cluster_similarity + 0.3 * rr>",
  "tier_rules": {
    "TIER_1": "<condition for high-confidence trades>",
    "TIER_2": "<condition for medium-confidence trades>",
    "TIER_3": "everything else — skip"
  }
}

RULES:
- Base rules on feature correlations you observe in the data
- Filters must reference actual feature names from the data (listed in feature_columns)
- A condition is comparisons joined by AND / OR, e.g. "fusion_score > 0.7 AND rr >= 2.0".
  Only feature names, numbers, + - * / and < <= > >= == != are allowed.
- A BLOCK filter must match trades that lose more often than average; an INCREASE_SIZE
  booster must match trades that win more often than average. Both are checked against the
  trades; any that are not supported are removed.
- Weights must sum to approximately 1.0
- Do not overfit — prefer general patterns over specific values
- Maximum 5 filters, 3 boosters
"""


@dataclass
class ExtractedPolicy:
    """Policy extracted from historical trade data by LLM."""
    rules: list[str]
    filters: list[dict]
    boosters: list[dict]
    weights: dict
    confidence_formula: str
    tier_rules: dict
    source: str     # "llm" | "fallback"
    trade_count_analyzed: int
    # How the policy was checked: attempts, validation errors per attempt, and per filter/booster
    # the matched trades and win rate vs the overall win rate (see verify_policy). Additive; a
    # policy.json frozen before this field existed loads with {}.
    verification: dict = field(default_factory=dict)


class PolicyValidationError(ValueError):
    """The LLM reply is not a policy in the documented shape; `errors` lists every problem."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def extract_patterns(
    trades_csv: str,
    config: dict = None,
    max_trades: int = 500,
) -> ExtractedPolicy:
    """
    Load historical trades, call LLM to extract patterns, return policy.

    Args:
        trades_csv: path to CSV with historical trades + outcomes
        config: optional config dict (unused but available for context)
        max_trades: max rows to send to LLM (cost/token control)
    Returns:
        ExtractedPolicy
    """
    trades = _load_trades(trades_csv, max_rows=max_trades)
    log.info("PatternExtractor: loaded %d trades from %s", len(trades), trades_csv)

    try:
        from src.config_layer.llm_inference_client import llm_chat
        policy = _llm_extract(trades, llm_chat)
        policy.trade_count_analyzed = len(trades)
        return policy
    except Exception as exc:
        log.warning("LLM pattern extraction failed: %s — using fallback policy", exc)
        policy = _fallback_policy(trades)
        policy.verification = {"llm_error": str(exc)}   # why the frozen policy is the fallback
        return policy


def _load_trades(csv_path: str, max_rows: int = 500) -> list[dict]:
    """Load trade CSV; return list of row dicts (capped at max_rows)."""
    trades = []
    try:
        with open(csv_path, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                trades.append(dict(row))
                if len(trades) >= max_rows:
                    break
    except FileNotFoundError:
        log.error("Trades CSV not found: %s", csv_path)
    return trades


def _llm_extract(trades: list[dict], llm_chat) -> ExtractedPolicy:
    """Send trades to LLM, validate the reply, retry once with the errors, then recheck the
    filters/boosters against the trades. Raises when no valid policy came back."""
    # Summarize trades for LLM (avoid sending raw CSV rows — too noisy)
    summary = _summarize_trades(trades)
    columns = summary["feature_columns"]
    user_msg = f"Historical trade data summary:\n{json.dumps(summary, indent=2)}\n\nExtract pattern rules."
    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_msg},
    ]

    attempts: list[dict] = []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        resp = llm_chat(
            messages,
            max_tokens=_LR["extract_max_tokens"],
            temperature=_LR["extract_temperature"],
        )
        if not resp:
            attempts.append({"attempt": attempt, "errors": ["empty LLM response"]})
            break   # transport failure (all backends down): a retry would not help
        try:
            policy = _parse_policy(resp, columns)
        except PolicyValidationError as exc:
            attempts.append({"attempt": attempt, "errors": exc.errors})
            log.warning("LLM policy rejected (attempt %d/%d): %s", attempt, MAX_ATTEMPTS, exc)
            messages = messages + [
                {"role": "assistant", "content": resp},
                {"role": "user", "content": "Your reply was rejected:\n- " + "\n- ".join(exc.errors)
                 + "\nReturn the corrected JSON object only."},
            ]
            continue
        attempts.append({"attempt": attempt, "errors": []})
        policy.trade_count_analyzed = len(trades)
        policy = verify_policy(policy, trades)
        policy.verification["attempts"] = attempts
        return policy

    raise RuntimeError(f"no valid LLM policy after {len(attempts)} attempt(s): {attempts}")


def _summarize_trades(trades: list[dict]) -> dict:
    """Compute aggregate stats for LLM context (not raw rows)."""
    wins = [t for t in trades if float(t.get("pnl_rr_net", t.get("pnl", 0))) > 0]
    losses = [t for t in trades if float(t.get("pnl_rr_net", t.get("pnl", 0))) <= 0]

    def avg(rows, key):
        vals = [float(r.get(key, 0)) for r in rows if r.get(key) not in (None, "")]
        return sum(vals) / len(vals) if vals else 0.0

    numeric_keys = ["fusion_score", "feature_cluster_similarity", "rr", "body_ratio", "retest_depth",
                    "disp_strength", "pnl_rr_net"]

    summary = {
        "total_trades": len(trades),
        "win_count": len(wins),
        "loss_count": len(losses),
        "win_rate": len(wins) / len(trades) if trades else 0.0,
        "win_averages": {k: avg(wins, k) for k in numeric_keys},
        "loss_averages": {k: avg(losses, k) for k in numeric_keys},
        "feature_columns": list(trades[0].keys()) if trades else [],
    }
    return summary


def _strip_fences(resp: str) -> str:
    text = resp.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
    text = text.strip()
    if not text.startswith("{"):
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise PolicyValidationError(["no JSON object in the reply"])
        text = text[start:end + 1]
    return text


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _parse_policy(resp: str, feature_columns: list[str]) -> ExtractedPolicy:
    """Parse the reply as ONE policy object and validate every field. Collects all problems
    and raises PolicyValidationError with the full list; never truncates or fills defaults."""
    try:
        data = json.loads(_strip_fences(resp))
    except json.JSONDecodeError as exc:
        raise PolicyValidationError([f"not valid JSON: {exc.msg} at char {exc.pos}"]) from None
    if not isinstance(data, dict):
        raise PolicyValidationError(["top level must be a JSON object"])

    cols = set(feature_columns)
    errs: list[str] = []
    missing = sorted(_POLICY_KEYS - set(data))
    extra = sorted(set(data) - _POLICY_KEYS)
    if missing:
        errs.append(f"missing keys: {missing}")
    if extra:
        errs.append(f"unexpected keys: {extra}")

    def cond(text, where):
        try:
            safe_expr.parse(text, cols, kind="condition")
        except safe_expr.ExprError as exc:
            errs.append(f"{where}: {exc}")

    rules = data.get("rules", [])
    if not isinstance(rules, list) or not rules or not all(isinstance(r, str) and r.strip() for r in rules):
        errs.append("rules must be a non-empty list of non-empty strings")

    filters = data.get("filters", [])
    if not isinstance(filters, list):
        errs.append("filters must be a list")
        filters = []
    elif len(filters) > MAX_FILTERS:
        errs.append(f"filters has {len(filters)} items, max {MAX_FILTERS}")
    for i, f in enumerate(filters):
        if not isinstance(f, dict) or set(f) != {"condition", "action", "reason"}:
            errs.append(f"filters[{i}] must have exactly condition, action, reason")
            continue
        cond(f["condition"], f"filters[{i}].condition")
        if f["action"] != "BLOCK":
            errs.append(f"filters[{i}].action must be BLOCK")
        if not isinstance(f["reason"], str) or not f["reason"].strip():
            errs.append(f"filters[{i}].reason must be a non-empty string")

    boosters = data.get("boosters", [])
    cap = float(_LR["factor_cap"])
    if not isinstance(boosters, list):
        errs.append("boosters must be a list")
        boosters = []
    elif len(boosters) > MAX_BOOSTERS:
        errs.append(f"boosters has {len(boosters)} items, max {MAX_BOOSTERS}")
    for i, b in enumerate(boosters):
        if not isinstance(b, dict) or set(b) != {"condition", "action", "factor", "reason"}:
            errs.append(f"boosters[{i}] must have exactly condition, action, factor, reason")
            continue
        cond(b["condition"], f"boosters[{i}].condition")
        if b["action"] != "INCREASE_SIZE":
            errs.append(f"boosters[{i}].action must be INCREASE_SIZE")
        if not _is_number(b["factor"]) or not (1.0 < float(b["factor"]) <= cap):
            errs.append(f"boosters[{i}].factor must be a number in (1.0, {cap}]")
        if not isinstance(b["reason"], str) or not b["reason"].strip():
            errs.append(f"boosters[{i}].reason must be a non-empty string")

    weights = data.get("weights", {})
    if not isinstance(weights, dict):
        errs.append("weights must be an object")
    else:
        for k, v in weights.items():
            if k not in cols:
                errs.append(f"weights uses unknown feature {k!r}")
            if not _is_number(v) or not (0.0 <= float(v) <= 1.0):
                errs.append(f"weights[{k!r}] must be a number in [0, 1]")

    formula = data.get("confidence_formula", "")
    if not isinstance(formula, str):
        errs.append("confidence_formula must be a string")
    elif formula.strip():
        try:
            safe_expr.parse(formula, cols, kind="formula")
        except safe_expr.ExprError as exc:
            errs.append(f"confidence_formula: {exc}")

    tiers = data.get("tier_rules", {})
    if not isinstance(tiers, dict) or not {"TIER_1", "TIER_2"} <= set(tiers) \
            or not set(tiers) <= {"TIER_1", "TIER_2", "TIER_3"}:
        errs.append("tier_rules must have TIER_1 and TIER_2 (and optionally TIER_3)")
    else:
        for t in ("TIER_1", "TIER_2"):
            if isinstance(tiers[t], str):
                cond(tiers[t], f"tier_rules.{t}")
            else:
                errs.append(f"tier_rules.{t} must be a string")

    if errs:
        raise PolicyValidationError(errs)
    return ExtractedPolicy(
        rules=rules,
        filters=filters,
        boosters=boosters,
        weights=weights,
        confidence_formula=formula,
        tier_rules=tiers,
        source="llm",
        trade_count_analyzed=0,
    )


def _trade_won(t: dict) -> bool:
    return float(t.get("pnl_rr_net", t.get("pnl", 0))) > 0   # same rule as _summarize_trades


def verify_policy(policy: ExtractedPolicy, trades: list[dict]) -> ExtractedPolicy:
    """Recheck each filter/booster against the trades it was derived from.

    A BLOCK filter is SUPPORTED when the trades it matches win less often than all trades;
    an INCREASE_SIZE booster when they win more often. Items that match no trade, or that
    the trades contradict, are removed from the policy and listed with their numbers.
    This is an in-sample consistency check, not evidence of an edge: the forward test is
    still the only out-of-sample judge."""
    scored = []
    for t in trades:
        try:
            scored.append((t, _trade_won(t)))
        except (TypeError, ValueError):
            continue
    overall = sum(w for _, w in scored) / len(scored) if scored else 0.0
    columns = set(trades[0].keys()) if trades else set()

    def check(item: dict, kind: str) -> dict:
        tree = safe_expr.parse(item["condition"], columns, kind="condition")
        hits = []
        for t, won in scored:
            try:
                if safe_expr.evaluate(tree, t):
                    hits.append(won)
            except (KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError):
                continue
        n = len(hits)
        rate = sum(hits) / n if n else None
        if n == 0:
            status = "NO_MATCH"
        elif (kind == "filter" and rate < overall) or (kind == "booster" and rate > overall):
            status = "SUPPORTED"
        else:
            status = "CONTRADICTED"
        return {"kind": kind, "condition": item["condition"], "matched": n,
                "win_rate": rate, "overall_win_rate": overall, "status": status}

    f_checks = [check(f, "filter") for f in policy.filters]
    b_checks = [check(b, "booster") for b in policy.boosters]
    checks = f_checks + b_checks
    policy.filters = [f for f, c in zip(policy.filters, f_checks) if c["status"] == "SUPPORTED"]
    policy.boosters = [b for b, c in zip(policy.boosters, b_checks) if c["status"] == "SUPPORTED"]
    policy.verification = {
        "trades_checked": len(scored),
        "overall_win_rate": overall,
        "checks": checks,
        "removed": [c for c in checks if c["status"] != "SUPPORTED"],
    }
    return policy


def _fallback_policy(trades: list[dict]) -> ExtractedPolicy:
    """
    Minimal deterministic fallback policy when LLM is unavailable.
    Uses simple threshold rules observed in data.
    """
    log.info("Using fallback policy (LLM unavailable)")
    return ExtractedPolicy(
        rules=[
            "avoid trades when feature_cluster_similarity < 0.6",
            "prefer trades when fusion_score > 0.7",
        ],
        filters=[
            {"condition": "feature_cluster_similarity < 0.5", "action": "BLOCK", "reason": "weak zone"},
        ],
        boosters=[
            {"condition": "fusion_score > 0.75 AND rr > 2.5", "action": "INCREASE_SIZE",
             "factor": _LR["fallback_booster_factor"], "reason": "high confidence setup"},
        ],
        weights=dict(_LR["fallback_weights"]),
        confidence_formula="0.4 * fusion_score + 0.35 * feature_cluster_similarity + 0.25 * rr",
        tier_rules={
            "TIER_1": "fusion_score > 0.70 AND feature_cluster_similarity > 0.65",
            "TIER_2": "fusion_score > 0.55 AND feature_cluster_similarity > 0.50",
            "TIER_3": "everything else",
        },
        source="fallback",
        trade_count_analyzed=len(trades),
    )


def save_policy(policy: ExtractedPolicy, path: str = "results/llm_research/policy.json"):
    """Persist policy to disk (FREEZE before forward test)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(policy.__dict__, f, indent=2)
    log.info("Policy saved (frozen): %s (source=%s)", path, policy.source)


def load_policy(path: str = "results/llm_research/policy.json") -> ExtractedPolicy:
    """Load a previously frozen policy."""
    with open(path) as f:
        data = json.load(f)
    return ExtractedPolicy(**data)