"""FM-349 to FM-359: the declared formula of each equation term gives what the running code gives.

Registered 2026-12-24 for the terms of docs/architecture/execution_state_equation.md (Cards 6 and 9) that
had no id. Expected values below are written from the ontology formulas, not from the producers. This is
synthetic-input agreement only; it is not the dual proof that would set semantic_equality to EQUAL.
"""
from __future__ import annotations

import ast
import math
import random
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
NAMES = {
    "FM-349": "crt_parent_bias_gate", "FM-350": "crt_entry_location_gate", "FM-351": "crt_session_admission_gate",
    "FM-352": "crt_vote_score", "FM-353": "ema_momentum_kernel_score", "FM-354": "zone_cluster_vote_score",
    "FM-355": "strategy_consensus_vote", "FM-356": "fusion_weighted_score", "FM-357": "fusion_direction_conflict",
    "FM-358": "convergence_variance_penalty", "FM-359": "final_decision_admission",
}
VOTES = ("crt", "ema_momentum_kernel", "feature_cluster_similarity", "candle_commitment")


def clip(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def sig(v, k, t):
    return 1.0 / (1.0 + math.exp(-k * (v - t)))


def test_ids_are_registered_and_cited_in_the_equation():
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    text = (ROOT / "configs/formulas/market_ontology.yaml").read_text(encoding="utf-8")
    formulas = yaml.load(text, Loader=loader)["decision_chain_formulas"]
    assert {fid: name for name, s in formulas.items() if (fid := s["id"]) in NAMES} == NAMES
    doc = (ROOT / "docs/architecture/execution_state_equation.md").read_text(encoding="utf-8")
    assert [fid for fid in NAMES if fid not in doc] == []


@pytest.fixture(scope="module")
def gate_tests():
    """The refusal conditions of CRTEngine.process_candle, compiled from its source."""
    tree = ast.parse((ROOT / "src/config_layer/crt_engine_v2.py").read_text(encoding="utf-8"))
    engine = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "CRTEngine")
    method = next(n for n in engine.body if isinstance(n, ast.FunctionDef) and n.name == "process_candle")
    tests = [n.test for n in ast.walk(method) if isinstance(n, ast.If)]

    def pick(*tokens):
        hits = [t for t in tests if all(tok in ast.unparse(t) for tok in tokens)]
        assert len(hits) == 1, (tokens, len(hits))
        return compile(ast.Expression(hits[0]), "process_candle", "eval")

    return {"long": pick("Direction.LONG", "entry_price > mid"), "short": pick("Direction.SHORT", "entry_price < mid"),
            "bias": pick("self._parent_crt_enabled", "self.state.direction != parent_state"),
            "session": pick("_sess_name not in self.config.allowed_sessions")}


def test_fm_340_parent_bias(gate_tests):
    D = NS(LONG="LONG", SHORT="SHORT", NONE="NONE")
    for enabled in (True, False):
        for d in (D.LONG, D.SHORT):
            for b in (None, D.NONE, D.LONG, D.SHORT):
                env = {"self": NS(_parent_crt_enabled=enabled, state=NS(direction=d)), "parent_state": b, "Direction": D}
                assert (not eval(gate_tests["bias"], env)) == ((not enabled) or b in (None, D.NONE) or b == d)


def test_fm_341_entry_location(gate_tests):
    D = NS(LONG=1, SHORT=-1)
    h, l = 110.0, 100.0
    for d in (1, -1):
        for e in (100.0, 104.9, 105.0, 105.1, 110.0):
            env = {"self": NS(state=NS(direction=d)), "Direction": D, "entry_price": e, "mid": (h + l) / 2}
            refused = eval(gate_tests["long"], env) or eval(gate_tests["short"], env)
            assert (not refused) == (d * (e - (h + l) / 2) <= 0)


def test_fm_342_session(gate_tests):
    from datetime import datetime, time
    from config_layer.crt_engine_v2 import CRTEngine

    windows = {"LONDON": (time(7), time(9, 59)), "NEWYORK": (time(13), time(15, 59)), "ASIA": (time(0), time(2, 59))}
    cfg = NS(session_windows=windows, allowed_sessions=("LONDON", "NEWYORK", "OVERLAP"))
    engine = NS(_exchange_windows=None, config=cfg)
    for hour in range(24):
        for minute in (0, 15, 30, 45, 59):
            t = time(hour, minute)
            label = next((n for n, (a, b) in windows.items() if a <= t <= b), "OFF_SESSION")
            got = CRTEngine._session_name_at(engine, NS(timestamp=datetime(2026, 1, 5, hour, minute)))
            assert got == label
            assert (not eval(gate_tests["session"], {"self": engine, "_sess_name": got})) == (label in cfg.allowed_sessions)


def test_fm_343_crt_vote(monkeypatch):
    from engines import scoring_engine as se

    k = dict(time_decay_lambda=.05, sweep_single_score=.7, breakout_body_weight=.5, breakout_disp_weight=.5,
             breakout_disp_cap=2., retest_center=.5, retest_variance=.04)
    monkeypatch.setattr(se, "_cfg", lambda: k)
    r, w = random.Random(343), (.35, .25, .2, .2)
    for _ in range(300):
        body, disp, depth, age = r.random(), r.uniform(0, 3), r.random(), r.randrange(60)
        sweep, dbl = r.random() < .6, r.random() < .3
        a = 0. if not sweep else 1. if dbl else .7
        want = (w[0] * a + w[1] * (.5 * min(body, 1) + .5 * min(disp / 2, 1))
                + w[2] * math.exp(-(depth - .5) ** 2 / .04) + w[3] * math.exp(-.05 * age))
        got = se.compute_scores(body, disp, .001, depth, age, sweep, dbl, score_weights=w)["final"]
        assert got == pytest.approx(want, abs=5.1e-5)


def test_fm_344_kernel():
    from engines.ema_momentum_kernel import CANONICAL_FEATURES, EmaMomentumKernel

    kernel = EmaMomentumKernel({"gaussian_mu": 0.0, "gaussian_sigma": 1.0}, instrument="XAUUSD")
    r, base = random.Random(344), {name: 0.0 for name in CANONICAL_FEATURES}
    for _ in range(300):
        f, s, m = r.uniform(1900, 2100), r.uniform(1900, 2100), r.uniform(-3, 3)
        x = ((f - s) / s + math.tanh(m)) / 2
        got = kernel.compute({**base, "ema_fast": f, "ema_slow": s, "momentum_score": m})["score"]
        assert got == pytest.approx(math.exp(-x * x / 2), abs=5.1e-5)


def test_fm_345_zone(monkeypatch):
    from engines import zone_cluster_score as z

    monkeypatch.setattr(z, "run_feature_cluster_similarity",
                        lambda model_fn, threshold, **kw: {"score": model_fn([]), "passed": model_fn([]) >= threshold})
    r = random.Random(345)
    for _ in range(300):
        top = [clip(.6 + r.uniform(-.12, .12)) for _ in range(r.choice((1, 2, 3)))]
        best = max(top)
        gate = NS(check=lambda vector: {"top_scores": top, "score": best})
        want = best if len(top) < 2 else 0. if best - min(top) > .15 else clip(sum(t * t for t in top) / sum(top))
        got = z.score_zone_cluster({}, gate, feature_cluster_similarity_cluster_threshold=.25, cluster_min_n=2,
                                   cluster_spread_max=.15)
        assert got["score"] == pytest.approx(want, abs=1e-12) and got["passed"] == (want >= .25)


def test_fm_346_consensus(monkeypatch):
    from strategies import strategy_orchestrator as so

    monkeypatch.setattr(so, "_append_audit", lambda record: None)
    monkeypatch.setattr(so, "_build_audit_record", lambda result: {})
    monkeypatch.setattr(so, "StrategyIntentBuilder", lambda: NS(build=lambda res, feat: None))
    r = random.Random(346)
    for _ in range(300):
        rows = [NS(strategy_id=f"S{i}", signal=r.choice(("BUY", "SELL", "NO_TRADE")), score=r.random(),
                   confidence=r.uniform(.1, 1), intent_obj=None) for i in range(1, 7)]
        for row in rows:
            row.is_actionable = lambda row=row: row.signal != "NO_TRADE"
        weights = r.choice(({}, {"S1": .5, "S2": .1}))
        orch = NS(_cfg={"min_signal_strategies": 2, "min_agreement_ratio": .6, "weights": weights},
                  pair="XAUUSD", timeframe="M15")
        context = so.StrategyOrchestrator._aggregate(orch, rows, 0.0).to_fusion_context()
        buys, sells = ([x for x in rows if x.signal == s] for s in ("BUY", "SELL"))
        side = buys if len(buys) >= len(sells) else sells
        n = len(buys) + len(sells)
        if n < 2 or len(side) / n < .6:
            assert context == {}
            continue
        w = [weights.get(x.strategy_id, 1 / len(side)) for x in side]
        want = min(1., sum(a * x.score for a, x in zip(w, side)) / sum(w))
        assert context["strategy_consensus_score"] == pytest.approx(want, abs=1e-12)
        assert context["strategy_consensus_direction"] == (1 if side is buys else -1)


def _fusion(policy="conservative"):
    from core.fusion_engine import FusionEngine

    trending = dict(zip(VOTES + ("strategy_consensus",), (.38, .2, .12, .2, .1)))
    cfg = NS(regime_fusion_weights={"TRENDING": trending}, conflict_resolution_policy=policy, enable_llm=False)
    return FusionEngine(gaussian_adapter=None, config=cfg), trending


def test_fm_347_weighted_vote():
    r = random.Random(347)
    fusion, w = _fusion()
    for _ in range(200):
        s = {k: r.uniform(.05, 1) for k in w}
        results = {k: {"score": v} for k, v in s.items()}
        if r.random() < .5:                      # a missing consensus keeps its weight and scores 0
            del results["strategy_consensus"]
            s["strategy_consensus"] = 0.
        want = clip(sum(w[k] * s[k] for k in w) / sum(w.values()))
        assert fusion.compute(results, regime="trend")["weight_audit"]["weighted_score"] == pytest.approx(want, abs=1e-12)


def test_fm_348_direction_conflict():
    r = random.Random(348)
    fusion, _ = _fusion()
    for _ in range(200):
        dirs = [r.choice((-1, 0, 1)) for _ in VOTES]
        out = fusion.compute({k: {"score": .8, "direction": d} for k, d in zip(VOTES, dirs)}, regime="trend")
        conflict = 1 in dirs and -1 in dirs
        assert (out.get("reason") == "directional_conflict") == conflict
        assert (out["final_score"] == 0.0) == conflict


def test_fm_349_variance_penalty(monkeypatch):
    from core import convergence_controller as cc

    monkeypatch.setattr(cc, "neutral_score", lambda: .5)
    ctrl = cc.ConvergenceController(warmup_bars=10, sig_k=8., sig_t=.6, penalty_sig_k=8., penalty_sig_t=.5,
                                    zone_dampening_power=4.)
    r = random.Random(349)
    s = {k: r.random() for k in VOTES}
    assert ctrl.apply(s, weighted_score=.7)["final_score"] == .7      # no penalty before the warm-up
    for _ in range(10):
        ctrl.record_outcome(False)
    for _ in range(300):
        s, f0 = {k: r.random() for k in VOTES}, r.random()
        z = s["feature_cluster_similarity"]
        cal = [sig(v, 8., .6) for v in {**s, "feature_cluster_similarity": z ** 4 if z > .5 else z}.values()]
        mean = sum(cal) / 4
        penalty = sig(sum((c - mean) ** 2 for c in cal) / 4, 8., .5)
        assert ctrl.apply(s, weighted_score=f0)["final_score"] == pytest.approx(clip(f0 * (1 - penalty)), abs=5.1e-5)


@pytest.mark.parametrize("bounds", [(.55, .55), (.45, .65)])
def test_fm_350_final_decision(bounds):
    from core.decision_engine import DecisionEngine

    lo, hi = bounds
    cfg = dict(score_threshold=.45, p_win_threshold=.4, weak_link_weight=.3, weak_component_threshold=.4,
               threshold_percentile=85, threshold_min=lo, threshold_max=hi, threshold_window=1000, fallback_top_n=3)
    engine, r, history = DecisionEngine(cfg), random.Random(350), []
    for _ in range(400):
        f, kernel, zone_ok = r.uniform(.4, .8), r.uniform(.2, 1), r.random() < .8
        n = len(history)
        tau = clip(sorted(history)[min(int(n * 85 / 100), n - 1)], lo, hi) if n else (lo + hi) / 2
        got = engine.evaluate(f, kernel, {"valid": zone_ok}, {"weak_component": max(0., 1 - f)}, cfg)
        assert got["threshold_used"] == round(tau, 4)
        assert (got["decision"] == "execute") == (zone_ok and f >= tau and kernel >= .4 and 1 - f <= .4)
        history.append(f)
