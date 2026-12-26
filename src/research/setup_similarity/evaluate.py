"""
evaluate.py — measure the similar-setup gate against the engine's own baselines (research only).

Variants (all from backtest trades files; nothing re-runs the engine):
  baseline_run       the baseline run's trades (engine with its session filter on)
  harvest_all        every candidate of the harvest run (session filter off)
  harvest_session    harvest candidates the fallback session filter keeps
  knn_<mode>         harvest candidates the gate admits (cold start = session filter)

Each variant reports per-trade R stats, the Account D replay (core.firm_rules.replay_trials,
named trial policy, full-period starts only) and the same replay for its zero-edge twin (every
trade's R minus the variant's mean R). A gate variant also gets a random baseline: the same number
of trades drawn at random from the pool the gate chose from, over the SCORED part only (the COLD
part is identical to the session filter by construction). Optional MLflow copy: one parent run per
evaluation, one child per variant; the JSON report stays the record.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import random
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Sequence

from research.setup_similarity.gate import (
    COLD,
    Candidate,
    SetupMemory,
    SimilarityConfig,
    replay,
)

logger = logging.getLogger("research.setup_similarity.evaluate")

MLFLOW_EXPERIMENT = "tradehlt-setup-similarity"


def r_stats(rs: Sequence[float]) -> dict:
    n = len(rs)
    if n == 0:
        return {"n": 0}
    mu = math.fsum(rs) / n
    sd = math.sqrt(math.fsum((r - mu) ** 2 for r in rs) / (n - 1)) if n > 1 else 0.0
    return {"n": n, "mean_R": round(mu, 4), "sd": round(sd, 3),
            "t": round(mu / (sd / math.sqrt(n)), 2) if sd else None,
            "win_rate": round(sum(r > 0 for r in rs) / n, 3), "total_R": round(math.fsum(rs), 2)}


class AccountReplay:
    """Account D (or any account record) replay of a closed-trade list at a fixed $ risk per trade."""

    def __init__(self, account_record_path: Path | str, policy: str, risk_usd: float):
        from core.firm_rules import FirmRules, TrialPolicy
        rec = json.loads(Path(account_record_path).read_text(encoding="utf-8"))
        fr = dict(rec["firm_rules"])
        fr.setdefault("max_loss_buffer_usd", 0)
        self.firm = FirmRules.from_account({"firm_rules": fr}, account_id=rec.get("account_id", "?"),
                                           consumer="setup_similarity")
        self.policy = TrialPolicy.from_account_record(rec, policy, consumer="setup_similarity")
        self.policy_name = policy
        self.risk_usd = float(risk_usd)

    def run(self, rows: Sequence[tuple[datetime, datetime, float]], shift_r: float = 0.0) -> dict:
        from core.firm_rules import replay_trials
        if not rows:
            return {"starts": 0, "pass_rate": None}
        tr = [(o.replace(tzinfo=None), c.replace(tzinfo=None), (r - shift_r) * self.risk_usd)
              for o, c, r in sorted(rows)]
        out = replay_trials(self.firm, tr, own_daily_cap_usd=self.firm.daily_loss_limit_usd,
                            stop_budget_usd=self.risk_usd, policy=self.policy)
        fp = out["full_period"]
        n = out["full_period_starts"]
        return {"starts": n, **fp, "pass_rate": round(fp.get("PASS", 0) / n, 3) if n else None}


def _variant(name: str, cands: Sequence[Candidate], acct: Optional[AccountReplay]) -> dict:
    rs = [c.r for c in cands]
    s = r_stats(rs)
    out: dict[str, Any] = {"variant": name, "trades": s, "trade_ids": [c.trade_id for c in cands]}
    if acct is not None and cands:
        rows = [(c.opened_at, c.closed_at, c.r) for c in cands]
        out["account"] = acct.run(rows)
        out["account_twin"] = acct.run(rows, shift_r=s["mean_R"])
    return out


def random_baseline(pool: Sequence[Candidate], n_pick: int, observed_mean: float, draws: int,
                    seed: int) -> dict:
    """Share of random same-size picks from ``pool`` whose mean R is >= the gate's (one-sided p)."""
    if n_pick == 0 or n_pick > len(pool) or draws <= 0:
        return {"pool": len(pool), "picked": n_pick, "p_random_ge": None}
    rng = random.Random(seed)
    rs = [c.r for c in pool]
    ge = 0
    means = []
    for _ in range(draws):
        m = math.fsum(rng.sample(rs, n_pick)) / n_pick
        means.append(m)
        ge += m >= observed_mean - 1e-12
    means.sort()
    return {"pool": len(pool), "picked": n_pick, "draws": draws, "p_random_ge": round(ge / draws, 4),
            "random_mean_median": round(means[len(means) // 2], 4)}


def evaluate_gate(harvest: Sequence[Candidate], cfg: SimilarityConfig, *, acct: Optional[AccountReplay],
                  draws: int, seed: int) -> dict:
    decisions = replay(harvest, cfg)
    by_id = {c.trade_id: c for c in harvest}
    admitted = [by_id[d.trade_id] for d in decisions if d.admit]
    scored = [d for d in decisions if d.status != COLD]
    scored_admit = [by_id[d.trade_id] for d in scored if d.admit]
    if cfg.mode == "replace_session_filter":
        pool = [by_id[d.trade_id] for d in scored]
    else:
        pool = [by_id[d.trade_id] for d in scored if by_id[d.trade_id].session_ok]
    scored_mean = r_stats([c.r for c in scored_admit]).get("mean_R", 0.0)
    out = _variant(f"knn_{cfg.mode}", admitted, acct)
    out.update({
        "config": asdict(cfg),
        "cold_decisions": len(decisions) - len(scored),
        "scored_decisions": len(scored),
        "scored_admitted": r_stats([c.r for c in scored_admit]),
        "scored_pool": r_stats([c.r for c in pool]),
        "random_baseline_scored": random_baseline(pool, len(scored_admit), scored_mean, draws, seed),
        "first_scored_open": by_id[scored[0].trade_id].opened_at.isoformat() if scored else None,
        "backend": SetupMemory._pick_backend(cfg.backend),
        "decisions": [asdict(d) for d in decisions],
    })
    return out


def evaluate(baseline: Sequence[Candidate], harvest: Sequence[Candidate], cfg: SimilarityConfig, *,
             acct: Optional[AccountReplay], draws: int, seed: int,
             grid: Optional[dict] = None) -> dict:
    report: dict[str, Any] = {
        "kind": "setup_similarity_evaluation",
        "variants": [
            _variant("baseline_run", baseline, acct),
            _variant("harvest_all", harvest, acct),
            _variant("harvest_session", [c for c in harvest if c.session_ok], acct),
        ],
        "preregistered": [],
        "exploratory_grid": [],
    }
    for mode in ("replace_session_filter", "veto_only"):
        report["preregistered"].append(evaluate_gate(harvest, cfg.with_overrides(mode=mode), acct=acct,
                                                     draws=draws, seed=seed))
    if grid:
        for k in grid.get("k", [cfg.k]):
            for thr in grid.get("admit_threshold_r", [cfg.admit_threshold_r]):
                for mode in ("replace_session_filter", "veto_only"):
                    try:
                        c2 = cfg.with_overrides(k=int(k), admit_threshold_r=float(thr), mode=mode,
                                                min_history=max(cfg.min_history, int(k)))
                    except ValueError as exc:
                        logger.warning("grid point k=%s thr=%s skipped: %s", k, thr, exc)
                        continue
                    g = evaluate_gate(harvest, c2, acct=acct, draws=draws, seed=seed)
                    g.pop("decisions")
                    report["exploratory_grid"].append(g)
    return report


def file_sha256(path: Path | str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _flat_metrics(v: dict) -> dict[str, float]:
    m: dict[str, float] = {}
    for key in ("trades", "scored_admitted", "scored_pool"):
        for kk, vv in (v.get(key) or {}).items():
            if isinstance(vv, (int, float)) and vv is not None:
                m[f"{key}.{kk}"] = float(vv)
    for key in ("account", "account_twin"):
        for kk, vv in (v.get(key) or {}).items():
            if isinstance(vv, (int, float)) and vv is not None:
                m[f"{key}.{kk}"] = float(vv)
    rb = v.get("random_baseline_scored") or {}
    if rb.get("p_random_ge") is not None:
        m["random.p_ge"] = float(rb["p_random_ge"])
        m["random.mean_median"] = float(rb["random_mean_median"])
    return m


def log_to_mlflow(report: dict, *, tracking_uri: str, label: str) -> str:
    """Optional copy of the report into MLflow. Returns the parent run id, or 'UNAVAILABLE'."""
    try:
        import mlflow
    except Exception:
        logger.warning("mlflow not installed: report kept as JSON only")
        return "UNAVAILABLE"
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(MLFLOW_EXPERIMENT)
    with mlflow.start_run(run_name=label) as parent:
        mlflow.set_tags({f"tradehlt.{k}": str(v) for k, v in report.get("inputs", {}).items()})
        for group in ("variants", "preregistered", "exploratory_grid"):
            for v in report.get(group, []):
                name = v["variant"]
                if "config" in v:
                    name += f"_k{v['config']['k']}_thr{v['config']['admit_threshold_r']}"
                with mlflow.start_run(run_name=name, nested=True):
                    mlflow.set_tag("tradehlt.group", group)
                    if "config" in v:
                        mlflow.log_params({k: (json.dumps(x) if isinstance(x, (list, tuple)) else x)
                                           for k, x in v["config"].items()})
                    mlflow.log_metrics(_flat_metrics(v))
        return parent.info.run_id
