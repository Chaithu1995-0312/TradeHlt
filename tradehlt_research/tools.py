"""Restricted model-directed tool registry for recorded research, never shell execution."""
from collections import Counter
from fractions import Fraction
from .evidence import measure

# Protocol shapes are given to the model as ordinary JSON instructions.
CATALOG = {
    "inspect_dataset": {},
    "search_research": {"query": "text", "limit": "integer 1..5"},
    "read_history": {},
    "read_gate_verdicts": {},
    "propose_experiment": {
        "field": "direction/session/day_of_week",
        "left": "observed group", "right": "different observed group",
        "stratum": "another observed field or null",
        "prediction": "higher/lower", "reason": "mechanism",
        "confounder": "alternative explanation", "evidence_ids": ["retrieved M-*, H-* or G-* IDs"],
    },
    "stop": {"reason": "why no defensible new comparison is available"},
}

def short_text(value, maximum=400):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= maximum or not value.isprintable():
        raise ValueError("Expected nonempty bounded text")
    return value.strip()


def identity(h):
    return (h["field"], *sorted((h["left"], h["right"])), h["stratum"])


def validate_hypothesis(args, sample, seen, known):
    if not isinstance(args, dict) or set(args) != set(CATALOG["propose_experiment"]):
        raise ValueError("Invalid experiment fields")
    field, a, b, stratum = (args[k] for k in ("field", "left", "right", "stratum"))
    if not isinstance(field, str) or field not in sample.groups or not isinstance(a, str) or not isinstance(b, str) or a == b or not {a,b} <= set(sample.groups[field]):
        raise ValueError("Choose observed groups")
    if stratum is not None and (not isinstance(stratum, str) or stratum == field or stratum not in sample.groups):
        raise ValueError("Stratum must be a different observed field or null")
    if args["prediction"] not in ("higher", "lower"):
        raise ValueError("Invalid prediction")
    ids = args["evidence_ids"]
    if (not isinstance(ids, list) or len(ids) > 5 or any(not isinstance(x,str) or x not in known for x in ids) or len(ids)!=len(set(ids))):
        raise ValueError("Cite only retrieved evidence IDs")
    for key in ("reason", "confounder"):
        short_text(args[key])
    if identity(args) in seen:
        raise ValueError("Comparison already attempted (including reverse order)")
    return args


def evaluate(sample, h, minimum):
    pair = [h["field"], h["left"], h["right"]]
    if h["stratum"] is None:
        return measure(sample, pair, h["prediction"], minimum)
    # Compare recorded outcomes separately within each common category. Equal-weight
    # average of within-stratum differences, exploratory descriptive statistic only.
    rows = []
    deltas = []
    for label in sorted(sample.groups[h["stratum"]]):
        sub = [r for r in sample.rows if r[1][h["stratum"]] == label]
        counts = Counter(r[1][h["field"]] for r in sub)
        if min(counts[h["left"]], counts[h["right"]]) < minimum:
            rows.append({"stratum": label, "left_n": counts[h["left"]], "right_n": counts[h["right"]], "status": "insufficient_sample"})
            continue
        values = [[Fraction(r[2]) for r in sub if r[1][h["field"]] == side] for side in pair[1:]]
        delta = sum(values[0])/len(values[0]) - sum(values[1])/len(values[1])
        deltas.append(delta)
        rows.append({"stratum": label,"left_n": len(values[0]),"right_n": len(values[1]),
                     "delta_r": float(delta),"status":"measured"})
    delta = sum(deltas)/len(deltas) if deltas else None
    observed = None if delta is None else "higher" if delta > 0 else "lower" if delta < 0 else "equal"
    return {"strata":rows, "included_strata":len(deltas), "total_strata":len(rows),
            "equal_weight_delta_r":None if delta is None else float(delta), "observed":observed,
            "outcome":"insufficient_sample" if delta is None else "direction_matched" if observed==h["prediction"] else "direction_not_matched",
            "scope":"Descriptive within-category discovery; excluded small strata, equal weights, no causal or validation claim."}
