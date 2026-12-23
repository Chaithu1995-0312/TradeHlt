"""How many rules were ever tried on a candle file, counted instead of typed from memory.

The honesty gate corrects a result for luck with `rules_tried_total`. Too low a number lets a lucky rule
pass, so the number is checked here before any rule is scored.

The record is the review log (hash-chained). MLflow only shows a copy and is never read back. The number
of tries made before counting began is in configs/research/rules_tried.json, which is in git: a file that
is not listed there is refused, so exporting candles again cannot restart the count.
"""
import json

from research.honesty_gate.gate import ROOT

from .evidence import HEX, digest
from .review import GATE_RUN, RULES_TRIED, append, log_path, now, read_log

STARTING_COUNTS = ROOT / "configs" / "research" / "rules_tried.json"


class RuleCountError(ValueError):
    """The declared number of rules tried cannot be right."""


def data_sets():
    """The candle files that share a count, checked for mistakes that would restart one."""
    doc = json.loads(STARTING_COUNTS.read_text(encoding="utf-8"))
    files, instruments = set(), set()
    for item in doc["data_sets"]:
        name = item["name"]
        if type(item["rules_tried_before_counting"]) is not int or item["rules_tried_before_counting"] < 0:
            raise ValueError(f"{name}: rules_tried_before_counting must be a whole number, 0 or more")
        if not item["source"].strip() or not item["not_included"].strip():
            raise ValueError(f"{name}: say where the starting count comes from and what it leaves out")
        hashes = [f["sha256"] for f in item["files"]]
        if not hashes or not all(HEX.fullmatch(h) for h in [*hashes, *item["runs_included"]]):
            raise ValueError(f"{name}: files and runs_included need full SHA-256 hashes")
        if len(set(hashes)) != len(hashes) or files & set(hashes):
            raise ValueError(f"{name}: a candle file is listed twice")
        if item["instrument"] in instruments and not item.get("separate_because", "").strip():
            raise ValueError(f"{name}: {item['instrument']} already has a count. Add the file to it, or say in "
                             "separate_because why these candles are different ones")
        files |= set(hashes)
        instruments.add(item["instrument"])
    return doc["data_sets"]


def data_set(corpus_sha256):
    for item in data_sets():
        if corpus_sha256 in {f["sha256"] for f in item["files"]}:
            return item
    return None


def tally(records, item):
    """Total rules tried on these candles so far, and the fingerprints of the rules counted by the gate."""
    files, total = {f["sha256"] for f in item["files"]}, item["rules_tried_before_counting"]
    known, seen = set(), set(item["runs_included"])
    for r in records:
        if r["kind"] not in (RULES_TRIED, GATE_RUN) or r["corpus_sha256"] not in files:
            continue
        if r["kind"] == RULES_TRIED:
            total += r["rules_added"]
            known |= set(r["new_rules"])
        elif r["evidence_sha256"] not in seen:
            seen.add(r["evidence_sha256"])
            # Lines written before counting existed do not say; every rule in them is taken as a new one.
            total += r.get("rules_added", r["candidate_rules"])
    return total, known


def claim(root, *, corpus_sha256, input_id, code_sha256, declared, rules, extra_tries=None):
    """Count a run's rules before any of them is scored. Refuses a wrong total and then counts nothing.

    `rules` are fingerprints of what each rule trades, so the same rule under a new name is not a new try.
    """
    item = data_set(corpus_sha256)
    if item is None:
        raise RuleCountError(
            f"candle file {corpus_sha256[:12]} has no starting count. Add its SHA-256 to {STARTING_COUNTS.name}: "
            f"to the entry it overlaps, or to a new one. Full hash: {corpus_sha256}")
    path = log_path(root)
    records = read_log(path)
    total, known = tally(records, item)
    new = sorted(set(rules) - known)
    needed = max(total + len(new), len(rules))
    if declared < needed:
        raise RuleCountError(f"rules_tried_total is {declared}, but {total} rules were already tried on these candles "
                             f"and this run adds {len(new)}. Set it to {needed}. Nothing was scored or counted.")
    if declared > needed and not (extra_tries or "").strip():
        raise RuleCountError(f"rules_tried_total is {declared}, but {needed} are on record including this run. Set it to "
                             f"{needed}, or name the {declared - needed} tries made elsewhere with --extra-tries \"...\". "
                             "Nothing was scored or counted.")
    line = {"corpus_sha256": corpus_sha256, "input_id": input_id, "code_sha256": code_sha256,
            "candidate_rules": len(rules)}
    if declared == total and any(r["kind"] == RULES_TRIED and all(r[k] == v for k, v in line.items()) for r in records):
        return declared         # the same run again, for example after a crash
    append(path, records, {"kind": RULES_TRIED, "schema_version": 1, "timestamp": now(), "data_set": item["name"], **line,
                           "new_rules": new, "rules_added": declared - total, "rules_tried_total": declared,
                           "extra_tries": extra_tries if declared > needed else None})
    return declared


def check(records, evidence, evidence_sha256):
    """Was this run's declared total right? Returns count_status, rules_added and a reason if it was not."""
    for r in records:
        if r["kind"] == GATE_RUN and r["evidence_sha256"] == evidence_sha256 and "count_status" in r:
            return {"count_status": r["count_status"], "rules_added": 0, "count_problem": r["count_problem"]}
    item, declared = data_set(evidence.corpus_sha256), evidence.input.search.rules_tried_total
    if item is None:
        return {"count_status": "NO_STARTING_COUNT", "rules_added": evidence.candidate_rules,
                "count_problem": f"the number of rules tried cannot be checked: candle file {evidence.corpus_sha256[:12]} "
                                 f"is not in {STARTING_COUNTS.name}"}
    if evidence_sha256 in item["runs_included"]:
        return {"count_status": "IN_STARTING_COUNT", "rules_added": 0, "count_problem": None}
    mine = (evidence.corpus_sha256, evidence.input.fingerprint, evidence.code_sha256, evidence.candidate_rules)
    if any(r["kind"] == RULES_TRIED and
           (r["corpus_sha256"], r["input_id"], r["code_sha256"], r["candidate_rules"]) == mine for r in records):
        return {"count_status": "COUNTED", "rules_added": 0, "count_problem": None}
    # Run in another checkout: which of its rules are new is not known here, so all of them count.
    total, _ = tally(records, item)
    needed = total + evidence.candidate_rules
    return {"count_status": "COUNTED_AFTERWARDS", "rules_added": max(evidence.candidate_rules, declared - total),
            "count_problem": None if declared >= needed else
            f"{declared} rules are declared, but {total} were already on record for these candles and this run tested "
            f"{evidence.candidate_rules}, so at least {needed} are needed"}


def corrected(verdict, count):
    """The gate's verdict with the count taken into account: a miscounted run cannot pass."""
    if count["count_problem"] is None:
        return verdict
    return verdict.model_copy(update={"status": "FAIL" if verdict.status == "PASS" else verdict.status,
                                      "reasons": (*verdict.reasons, count["count_problem"])})


def checked(root, verdict, evidence, raw):
    """`corrected` for an evidence file that is only being read, not recorded."""
    return corrected(verdict, check(read_log(log_path(root)), evidence, digest(raw)))


def totals(root):
    records = read_log(log_path(root))
    return [{"data_set": item["name"], "instrument": item["instrument"], "rules_tried_total": tally(records, item)[0],
             "before_counting": item["rules_tried_before_counting"], "not_included": item["not_included"]}
            for item in data_sets()]
