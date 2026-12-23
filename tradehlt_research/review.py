"""Human review of measured hypotheses: hold-out check, then admit or reject.

The model never runs these commands. A person checks a frozen, measured
hypothesis on separate hold-out trades, then records a decision in an
append-only JSONL log whose lines are hash-chained. Runs of the backtest
honesty gate (src/research/honesty_gate) are lines in the same log, so the
reviewer and the research agent read one record. Admission records a
reviewed research candidate only; it changes no configuration and grants no
trading authority.
"""
import json
import os
import random
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

from .admission import receipt
from .evidence import HEX, digest, parse, read_sample
from .experiments import is_feature
from .loop import save_once
from .tools import evaluate, short_text

POLICY = Path(__file__).with_name("review_policy.json")
GATE_RUN = "HONESTY_GATE_RUN"
RULES_TRIED = "RULES_TRIED"           # written by rule_count before a gate run scores anything
KINDS = {"admit": "HYPOTHESIS_ADMITTED", "reject": "HYPOTHESIS_REJECTED"}


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def policy():
    doc = parse(POLICY.read_bytes())
    expected = {"schema_version", "holdout_permutations", "holdout_seed", "holdout_max_p_value",
                "decision_log", "next_gate"}
    if not isinstance(doc, dict) or set(doc) != expected or doc["schema_version"] != 1:
        raise ValueError("Malformed review policy")
    if (type(doc["holdout_permutations"]) is not int or doc["holdout_permutations"] < 100
            or type(doc["holdout_seed"]) is not int
            or not isinstance(doc["holdout_max_p_value"], float) or not 0 < doc["holdout_max_p_value"] < 1
            or not isinstance(doc["decision_log"], str) or not isinstance(doc["next_gate"], str)):
        raise ValueError("Invalid review policy values")
    return doc


def relative(root, path):
    try:
        return str(Path(path).resolve().relative_to(root))
    except ValueError:
        return str(Path(path).resolve())


def companion(plan_path, suffix):
    plan_path = Path(plan_path)
    if not plan_path.name.endswith(".plan.json"):
        raise ValueError("Expected a NNNNNN.plan.json research plan")
    return plan_path.with_name(plan_path.name[:-len(".plan.json")] + suffix)


def measured_plan(plan_path):
    """Return the frozen plan and its result, refusing anything edited after freezing."""
    plan_path = Path(plan_path)
    if plan_path.is_symlink():
        raise ValueError("Refusing symlinked plan")
    raw = plan_path.read_bytes()
    plan = parse(raw)
    result_path = companion(plan_path, ".result.json")
    if not result_path.is_file() or result_path.is_symlink():
        raise ValueError("Plan has no measured result yet")
    result_raw = result_path.read_bytes()
    result = parse(result_raw)
    if result.get("plan_sha256") != digest(raw):
        raise ValueError("Result does not belong to this plan, or the plan changed")
    return plan, digest(raw), result, digest(result_raw)


def comparison(plan):
    """The group comparison a plan froze, in one shape for V1 and V2 plans."""
    h = plan.get("hypothesis")
    if not isinstance(h, dict) or is_feature(h):
        raise ValueError("Hold-out check covers group comparisons only, not feature experiments")
    if "pair" in h:
        field, left, right = h["pair"]
        stratum = None
    else:
        field, left, right, stratum = h["field"], h["left"], h["right"], h["stratum"]
    if h["prediction"] not in ("higher", "lower"):
        raise ValueError("Invalid frozen prediction")
    return {"field": field, "left": left, "right": right, "stratum": stratum, "prediction": h["prediction"]}


def signed_delta(rows, spec, values):
    """Left minus right mean (equal-weight across strata), signed so larger supports the prediction."""
    deltas = []
    for members in rows:
        left = [values[i] for i in members["left"]]
        right = [values[i] for i in members["right"]]
        deltas.append(sum(left) / len(left) - sum(right) / len(right))
    delta = sum(deltas) / len(deltas)
    return delta if spec["prediction"] == "higher" else -delta


def null_p_value(sample, spec, minimum, settings):
    """Zero-edge baseline: shuffle net R between the two groups (within each stratum) and
    count how often a shuffle supports the prediction at least as strongly as the real data."""
    labels = [row[1] for row in sample.rows]
    values = [Fraction(row[2]) for row in sample.rows]
    strata = [None] if spec["stratum"] is None else sorted(sample.groups[spec["stratum"]])
    blocks = []
    for label in strata:
        inside = [i for i, lab in enumerate(labels) if label is None or lab[spec["stratum"]] == label]
        left = [i for i in inside if labels[i][spec["field"]] == spec["left"]]
        right = [i for i in inside if labels[i][spec["field"]] == spec["right"]]
        if min(len(left), len(right)) >= minimum:
            blocks.append({"left": left, "right": right})
    if not blocks:
        return None
    observed = signed_delta(blocks, spec, values)
    rng = random.Random(settings["holdout_seed"])
    shuffled = list(values)
    hits = 0
    for _ in range(settings["holdout_permutations"]):
        for block in blocks:
            members = block["left"] + block["right"]
            pool = [values[i] for i in members]
            rng.shuffle(pool)
            for i, v in zip(members, pool):
                shuffled[i] = v
        if signed_delta(blocks, spec, shuffled) >= observed:
            hits += 1
    return (hits + 1) / (settings["holdout_permutations"] + 1)


def holdout_check(root, plan_path, holdout_path, holdout_manifest):
    settings = policy()
    plan, plan_sha, result, result_sha = measured_plan(plan_path)
    spec = comparison(plan)
    if result["measurement"].get("outcome") != "direction_matched":
        raise ValueError("Discovery result did not match its prediction; nothing to confirm")
    discovery = plan.get("admission") or {}
    if not isinstance(discovery.get("path"), str):
        raise ValueError("Plan has no reviewed discovery path; trade overlap cannot be checked")
    found = read_sample(discovery["path"], plan["source"]["sha256"])
    ticket = receipt(holdout_path, holdout_manifest, root, role="holdout")
    if ticket["sha256"] == plan["source"]["sha256"]:
        raise ValueError("Hold-out file is the discovery file")
    held = read_sample(holdout_path, ticket["sha256"])
    if held.source["instrument"] != plan["source"]["instrument"]:
        raise ValueError("Hold-out instrument differs from discovery")
    overlap = {row[0] for row in found.rows} & {row[0] for row in held.rows}
    if overlap:
        raise ValueError(f"Hold-out shares {len(overlap)} trade IDs with discovery")
    for name in filter(None, (spec["field"], spec["stratum"])):
        if name not in held.groups:
            raise ValueError(f"Hold-out trades do not carry usable {name} groups")
    if not {spec["left"], spec["right"]} <= set(held.groups[spec["field"]]):
        raise ValueError("Hold-out trades lack one of the compared groups")
    minimum = plan["minimum_per_group"]
    measurement = evaluate(held, spec, minimum)
    p_value = null_p_value(held, spec, minimum, settings)
    passed = (measurement["outcome"] == "direction_matched" and p_value is not None
              and p_value <= settings["holdout_max_p_value"])
    record = {"kind": "HOLDOUT_CHECK", "schema_version": 1, "checked_utc": now(),
              "plan_file": relative(root, plan_path), "plan_sha256": plan_sha, "result_sha256": result_sha,
              "discovery_sha256": plan["source"]["sha256"],
              "holdout": {"dataset_id": ticket["dataset_id"], "sha256": ticket["sha256"],
                          "receipt_sha256": ticket["receipt_sha256"], "trades": held.source["trades"]},
              "comparison": spec, "minimum_per_group": minimum, "measurement": measurement,
              "zero_edge_baseline": {"method": "net_r_shuffled_between_groups_within_strata",
                                     "permutations": settings["holdout_permutations"],
                                     "seed": settings["holdout_seed"], "p_value": p_value,
                                     "max_p_value": settings["holdout_max_p_value"]},
              "passed": passed,
              "scope": "Hold-out replication of one descriptive comparison. Not a profitability claim."}
    target = companion(plan_path, ".holdout.json")
    save_once(target, record)
    return {**record, "holdout_file": str(target)}


def read_log(path):
    """Verify every line's hash and its link to the line before."""
    records, previous = [], None
    if not path.exists():
        return records
    if path.is_symlink():
        raise ValueError("Refusing symlinked decision log")
    for number, line in enumerate(path.read_bytes().splitlines(), 1):
        record = parse(line)
        claimed = record.pop("record_sha256", None)
        if not isinstance(claimed, str) or not HEX.fullmatch(claimed) or digest(canonical(record)) != claimed:
            raise ValueError(f"Decision log line {number} was edited")
        if record.get("prev_sha256") != previous:
            raise ValueError(f"Decision log chain breaks at line {number}")
        records.append({**record, "record_sha256": claimed})
        previous = claimed
    return records


def log(root):
    settings = policy()
    path = Path(root) / settings["decision_log"]
    records = read_log(path)
    return {"status": "chain_intact", "decisions": len(records),
            "admitted": sum(r["kind"] == KINDS["admit"] for r in records),
            "rejected": sum(r["kind"] == KINDS["reject"] for r in records),
            "gate_runs": sum(r["kind"] == GATE_RUN for r in records),
            "rule_counts": sum(r["kind"] == RULES_TRIED for r in records), "records": records}


def append(path, records, record):
    """Chain one line onto the records just read from the log."""
    record["prev_sha256"] = records[-1]["record_sha256"] if records else None
    record["record_sha256"] = digest(canonical(record))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as stream:
        stream.write(canonical(record) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())
    if read_log(path)[-1]["record_sha256"] != record["record_sha256"]:
        raise ValueError("Concurrent record written; inspect review-log")
    return record


def log_path(root):
    path = Path(root) / policy()["decision_log"]
    for folder in (path.parent, path.parent.parent):
        if folder.is_symlink():
            raise ValueError("Refusing symlinked decision log folder")
    return path


def gate_run(root, evidence_path):
    """Judge an honesty-gate evidence file again and record the verdict, once per file and policy.

    The verdict is recomputed from the recorded trades; the stored verdict.json is not read. A run whose
    declared number of rules tried is lower than the log says cannot pass (rule_count).
    """
    try:
        from research.honesty_gate.contracts import Evidence
        from research.honesty_gate.gate import POLICY_PATH, judge
        from .rule_count import check, corrected
    except ImportError as error:
        raise ValueError(f"The honesty gate is not installed ({error}); "
                         "run pip install -e .[honesty_gate] in the TradeHlt checkout") from None
    evidence_path = Path(evidence_path)
    if evidence_path.is_symlink():
        raise ValueError("Refusing symlinked evidence")
    raw = evidence_path.read_bytes()
    evidence = Evidence.model_validate(parse(raw))
    verdict, given, out = judge(evidence), evidence.input, evidence.output
    policy_sha = digest(POLICY_PATH.read_bytes().replace(b"\r\n", b"\n"))
    path = log_path(root)
    records = read_log(path)
    for old in records:
        if old["kind"] == GATE_RUN and (old["evidence_sha256"], old["policy_sha256"]) == (digest(raw), policy_sha):
            before = old.get("judged_status", old["status"])
            if before != verdict.status:
                raise ValueError(f"The gate now says {verdict.status} but {before} is on record; "
                                 "the gate's code changed, so run the backtest again")
            return old
    score = None if out is None else out.significance
    judged, count = verdict.status, check(records, evidence, digest(raw))
    verdict = corrected(verdict, count)
    return append(path, records, {
        "kind": GATE_RUN, "schema_version": 1, "timestamp": now(),
        "evidence_file": relative(Path(root).resolve(), evidence_path), "evidence_sha256": digest(raw),
        "policy_sha256": policy_sha, "input_id": given.fingerprint, "corpus_sha256": evidence.corpus_sha256,
        "code_sha256": evidence.code_sha256, "strategy_id": given.strategy_id, "instrument": given.instrument,
        "timeframe": given.timeframe, "status": verdict.status, "judged_status": judged,
        "evidence_kind": verdict.evidence_kind, **count, "reasons": list(verdict.reasons), "candidate_rules": evidence.candidate_rules,
        "rules_tried_total": given.search.rules_tried_total,
        "trades": 0 if out is None else out.n_trades, "mean_r": None if out is None else out.mean_r,
        "ci_low": score and score.ci_low, "ci_high": score and score.ci_high,
        "deflated_sharpe": score and score.deflated_sharpe, "rules_counted": score and score.rules_counted})


VERDICT_FIELDS = ("strategy_id", "instrument", "timeframe", "status", "evidence_kind", "reasons", "trades",
                  "mean_r", "ci_low", "ci_high", "deflated_sharpe", "rules_counted", "rules_tried_total")


def gate_verdicts(root):
    """Recorded gate verdicts for the research agent. Decisions and hold-out results stay out."""
    return [{"id": f"G-{r['record_sha256'][:12]}", **{k: r[k] for k in VERDICT_FIELDS}}
            for r in read_log(log_path(root)) if r["kind"] == GATE_RUN]


def decide(root, plan_path, decision, reason, reviewer, evidence_path=None):
    settings = policy()
    root = Path(root)
    plan, plan_sha, result, result_sha = measured_plan(plan_path)
    reason, reviewer = short_text(reason, 500), short_text(reviewer, 80)
    holdout_path = companion(plan_path, ".holdout.json")
    holdout, holdout_sha = None, None
    if holdout_path.is_file() and not holdout_path.is_symlink():
        raw = holdout_path.read_bytes()
        holdout, holdout_sha = parse(raw), digest(raw)
        if holdout.get("plan_sha256") != plan_sha or holdout.get("result_sha256") != result_sha:
            raise ValueError("Hold-out check belongs to another plan or result")
    if decision == "admit" and (holdout is None or holdout.get("passed") is not True):
        raise ValueError("Admit needs a passed hold-out check for this plan; run holdout-check first")
    path = log_path(root)
    if any(r["kind"] in KINDS.values() and r["plan_sha256"] == plan_sha for r in read_log(path)):
        raise ValueError("This plan already has a decision; decisions are not overwritten")
    gate = None if evidence_path is None else gate_run(root, evidence_path)
    if gate is not None and gate["instrument"] != plan["source"]["instrument"]:
        raise ValueError("Honesty-gate evidence is for another instrument than the plan")
    if decision == "admit" and gate is not None and gate["status"] != "PASS":
        raise ValueError(f"The honesty gate says {gate['status']} for {gate['strategy_id']}: "
                         + "; ".join(gate["reasons"]))
    record = {"kind": KINDS[decision], "schema_version": 1, "timestamp": now(),
              "plan_file": relative(root, plan_path), "plan_sha256": plan_sha, "result_sha256": result_sha,
              "holdout_sha256": holdout_sha, "hypothesis": plan["hypothesis"],
              "discovery_outcome": result["measurement"].get("outcome"),
              "holdout_p_value": None if holdout is None else holdout["zero_edge_baseline"]["p_value"],
              "honesty_gate": {"status": "NOT_SUPPLIED"} if gate is None else
                              {k: gate[k] for k in ("status", "evidence_kind", "strategy_id", "record_sha256")},
              "reviewer": reviewer, "reason": reason, "next_gate": settings["next_gate"]}
    return append(path, read_log(path), record)
