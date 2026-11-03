"""Read-only evidence-readiness workspaces; never run or certify an experiment.

The filesystem contract is scoped to an explicitly selected saved run. Observing
an input is not a statistical pass, a measured broker match or a live heartbeat.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from src.control_plane import dashboard_api

METHODS = {
    "strategy_backtest": {"name": "Strategy / FM backtest readiness", "requirements": [
        ("hypothesis", "Frozen strategy/FM/direction hypothesis with registry and config identity"),
        ("execution", "Runner supporting that strategy and canonical account/cost journal"),
        ("evaluation", "Hypothesis-attributed trades, rejected setups and account reconciliation")],
        "next_action": "Connect a hypothesis-bound strategy runner; the active-config backtest launcher cannot substitute for another strategy."},
    "scanner_attribution": {"name": "Scanner-to-hypothesis attribution", "requirements": [
        ("hypothesis", "Frozen strategy/FM hypothesis and source identities"),
        ("lineage", "Each scanner record bound to strategy, FM, config, bar and dataset identity"),
        ("evaluation", "Recorded outcomes with verified attribution and account-policy boundaries")],
        "next_action": "Record explicit scanner attribution before using instrument-wide outcomes as evidence for a strategy/FM hypothesis."},
    "holdout": {"name": "Frozen holdout validation", "requirements": [
        ("protocol", "Frozen hypothesis, rule/config identity and declared variants"),
        ("chronology", "Design and untouched evaluation boundaries, freeze time and usage history"),
        ("evaluation", "Hypothesis-bound holdout outcomes with costs and account rules")],
        "next_action": "Freeze the hypothesis and dataset chronology before an authorized holdout run."},
    "retrained_walkforward": {"name": "Retrained walk-forward validation", "requirements": [
        ("protocol", "Declared train/refit/test windows and purge/embargo policy"),
        ("lineage", "Model/config identity and training cutoff for each fold"),
        ("evaluation", "Out-of-sample trades and account results from every refitted fold")],
        "next_action": "Connect the refit runner and record its per-fold lineage; calendar buckets are insufficient."},
    "cpcv": {"name": "CPCV validation", "requirements": [
        ("protocol", "Declared chronological groups, test combinations and purge/embargo rules"),
        ("intervals", "Label start/end intervals used to remove overlapping observations"),
        ("evaluation", "Fold membership, model cutoffs and path-level out-of-sample outcomes")],
        "next_action": "Attach a purged combinatorial evaluation; ordinary train/test splits are insufficient."},
    "cscv": {"name": "CSCV / backtest overfitting assessment", "requirements": [
        ("protocol", "Frozen variant universe and balanced partition plan"),
        ("matrix", "Aligned return matrix for every evaluated variant"),
        ("evaluation", "In-sample selections, out-of-sample ranks and overfitting assessment")],
        "next_action": "Record all evaluated variants, including losing and discarded variants."},
    "multiple_testing": {"name": "Multiple-testing and leakage controls", "requirements": [
        ("protocol", "Preregistered family, hypothesis count and correction method"),
        ("variants", "Complete variant/cohort ledger and raw p-values"),
        ("evaluation", "Corrected decisions, leakage audit and freeze provenance")],
        "next_action": "Bind the complete search cohort to canonical qualification/FDR evidence."},
    "cost_stress": {"name": "Cost / spread / slippage sensitivity", "requirements": [
        ("protocol", "Fixed scenario grid and unchanged entry/exit/account policy"),
        ("costs", "Measured, dated instrument cost components and units"),
        ("evaluation", "Matched reruns and booked outcomes for every cost scenario")],
        "next_action": "Attach measured instrument costs and matched reruns; do not subtract invented flat fees."},
    "parameter_sensitivity": {"name": "Parameter sensitivity study", "requirements": [
        ("protocol", "Frozen parameter grid, bounds and selection criteria"),
        ("variants", "Canonical config hashes and all attempted parameter variants"),
        ("evaluation", "Matched-run results and selection/multiple-testing accounting")],
        "next_action": "Connect bounded canonical-config reruns and retain all attempted variants."},
    "broker_reconciliation": {"name": "Backtest-to-broker reconciliation", "requirements": [
        ("protocol", "Declared matching keys, tolerances and clock convention"),
        ("broker", "Actual broker fills, fees, swaps and account transactions"),
        ("evaluation", "Matched expected/booked/live amounts and unmatched-record explanations")],
        "next_action": "Supply real broker records from a supported trading rail; estimates are insufficient."},
    "feature_drift": {"name": "Live feature-distribution monitoring", "requirements": [
        ("protocol", "Frozen feature identities, baseline window and alarm thresholds"),
        ("baseline", "Baseline feature observations with schema/config/source hashes"),
        ("evaluation", "Measured live observations and feature-monitor output on the same identities")],
        "next_action": "Connect actual live observations to FeatureMonitor; replay drift is a separate audit."},
    "live_heartbeat": {"name": "Live-feed heartbeat validation", "requirements": [
        ("protocol", "Feed identity, calendar, expected cadence and freshness limits"),
        ("feed", "Observed source/receive timestamps from a live feed"),
        ("evaluation", "Measured freshness/gap results and observation time")],
        "next_action": "Connect an actual live-feed probe; source-file modification times do not prove feed health."},
}
MAX_RECEIPT_BYTES = 1024 * 1024
MAX_SOURCE_BYTES_PER_AUDIT = 64 * 1024 * 1024


def _receipt(path: Path, root: Path, context: dict, budget: dict) -> dict:
    """Fixed paths only. Refuse traversal/symlinks, oversized/corrupt/misattributed data."""
    relative = path.relative_to(root).as_posix()
    item = {"path": relative, "status": "missing"}
    try:
        if not path.resolve().is_relative_to(root.resolve()):
            return {**item, "status": "refused", "reason": "Evidence path escapes selected run"}
        if not path.is_file():
            return item
        if path.stat().st_size > MAX_RECEIPT_BYTES:
            return {**item, "status": "invalid", "reason": "Evidence receipt exceeds size limit"}
        with path.open("rb") as handle:
            raw = handle.read(MAX_RECEIPT_BYTES + 1)
        if len(raw) > MAX_RECEIPT_BYTES:
            raise ValueError("Evidence receipt exceeds size limit")
        payload = json.loads(raw)
        if not isinstance(payload, dict) or payload.get("schema") != "research_evidence_receipt_v1":
            raise ValueError("Expected research_evidence_receipt_v1")
        if any(payload.get(key) != value for key, value in context.items()):
            raise ValueError("Evidence belongs to another method, run, direction or instrument")
        if not isinstance(payload.get("recorded_at"), str):
            raise ValueError("Missing recorded_at")
        if datetime.fromisoformat(payload["recorded_at"].replace("Z", "+00:00")).tzinfo is None:
            raise ValueError("recorded_at must carry a timezone")
        sources = payload.get("sources")
        if not isinstance(sources, list) or not sources or len(sources) > 100:
            raise ValueError("Receipt must identify 1–100 source artifacts")
        verified = []
        for source in sources:
            if not isinstance(source, dict) or not isinstance(source.get("path"), str):
                raise ValueError("Invalid source reference")
            source_name = source["path"].replace("\\", "/")
            if re.match(r"^[A-Za-z]:", source_name) or source_name.startswith("/") or ".." in source_name.split("/"):
                raise ValueError("Source must be relative to this saved run")
            target = root / source_name
            if not target.resolve().is_relative_to(root.resolve()) or not target.is_file() or target == path:
                raise ValueError("Source missing or outside this saved run")
            size = target.stat().st_size
            if size > budget["remaining"]:
                raise ValueError("Source verification exceeds this audit's byte limit")
            digest = hashlib.sha256()
            with target.open("rb") as handle:
                for chunk in iter(lambda: handle.read(65536), b""):
                    if len(chunk) > budget["remaining"]:
                        raise ValueError("Source verification exceeds this audit's byte limit")
                    budget["remaining"] -= len(chunk)
                    digest.update(chunk)
            if digest.hexdigest() != source.get("sha256"):
                raise ValueError("Source hash mismatch; evidence is stale")
            verified.append({"path": source_name, "sha256": digest.hexdigest()})
        return {**item, "status": "recorded", "sha256": hashlib.sha256(raw).hexdigest(),
                "recorded_at": payload["recorded_at"], "sources": verified,
                "meaning": "Source references verified; scientific validity is not certified"}
    except (OSError, ValueError, TypeError) as exc:
        return {**item, "status": "invalid", "reason": str(exc)}


def research_readiness(instrument: str, run_id: str, method: str, direction: str = "LONG") -> dict:
    if method not in METHODS:
        raise ValueError("Unknown validation method")
    if not re.fullmatch(r"[A-Z0-9_.-]+", instrument) or direction not in ("LONG", "SHORT"):
        raise ValueError("Invalid instrument or direction")
    if not run_id or ".." in run_id.replace("\\", "/").split("/") or "\\" in run_id:
        raise ValueError("Select an explicit saved run")
    run = dashboard_api._resolve_run(instrument, run_id)
    if run is None:
        return {"ok": False, "error": "Saved run not found for this instrument"}
    context = {"instrument": instrument, "run_id": run.run_id, "method": method, "direction": direction}
    spec = METHODS[method]
    root = run.run_dir
    requirements = []
    budget = {"remaining": MAX_SOURCE_BYTES_PER_AUDIT}
    for name, label in spec["requirements"]:
        path = root / "research_validation" / method / direction.lower() / f"{name}.json"
        requirements.append({"id": name, "label": label, **_receipt(path, root, context, budget)})
    missing = [item["id"] for item in requirements if item["status"] != "recorded"]
    return {"ok": True, "schema": "research_readiness_audit_v1", **context,
            "name": spec["name"], "observed_at": datetime.now(timezone.utc).isoformat(),
            "status": "MISSING_OR_INVALID_EVIDENCE" if missing else "INPUTS_RECORDED_REVIEW_REQUIRED",
            "requirements": requirements, "missing_requirements": missing,
            "next_action": spec["next_action"], "execution_available": False,
            "validation": "NOT_VALIDATED", "account_policy": "Current account restrictions remain unchanged",
            "limits": "This is an evidence-readiness audit. No trades, training, holdout use or experimental verdict is produced."}
