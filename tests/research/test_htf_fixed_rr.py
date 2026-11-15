"""Phase, quote-side, cost, censoring and causal witnesses for the frozen HTF adapter."""
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
import json
import pytest

from config_layer.crt_engine_v2 import Candle, Direction
from research.oracle import htf_fixed_rr as h

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = json.loads((ROOT / "docs/research/short-break-retest-v1/validation-plan.json").read_text(encoding="utf-8"))["cost_scenarios"]


def setup(side="LONG", multiple=1.5, scenario=None, at=None):
    policy = h.policy_from(ROOT, scenario or SCENARIOS[0])
    direction = Direction.LONG if side == "LONG" else Direction.SHORT
    entry = policy.prices(100, direction)[0]
    stop = 99 if side == "LONG" else 101.09
    fees = 2 * policy.cost.commission
    row = dict(id="fixture", direction=side, entry=entry, stop=stop,
               ordinary_loss_price=abs(entry-stop)+policy.cost.stop_slippage+fees,
               features={"atr_abs": 2})
    plan = h.plan_candidate(row, 100, multiple, policy, 0)
    row["entry_at"] = (at or datetime(2026, 7, 8, 23, 45)).isoformat()
    return policy, row, plan["target"]


def bar(policy, row, target, i=0, hit="NONE", open_quote=None):
    short = row["direction"] == "SHORT"
    offset = 2*policy.cost.half_spread if short else 0
    qopen = 100+offset if open_quote is None else open_quote
    low, high = qopen-.1, qopen+.1
    if hit in ("SL", "BOTH"):
        if short: high=max(high,row["stop"]+.2)
        else: low=min(low,row["stop"]-.2)
    if hit in ("TP", "BOTH"):
        if short: low=min(low,target-.2)
        else: high=max(high,target+.2)
    at=datetime.fromisoformat(row["entry_at"])+timedelta(minutes=15*i)
    return Candle(at,qopen-offset,high-offset,low-offset,qopen-offset,index=i)


@pytest.mark.parametrize("side",["LONG","SHORT"])
@pytest.mark.parametrize("rr",[1.5,3,5])
@pytest.mark.parametrize("scenario",SCENARIOS,ids=lambda x:x["id"])
def test_planned_and_realized_net_target(side,rr,scenario):
    pol,row,tp=setup(side,rr,scenario)
    got=h.walk(row,tp,[bar(pol,row,tp,hit="TP")],0,pol)
    assert got["net_ordinary_r"]==pytest.approx(rr,abs=1e-10)
    assert got["ledger"]["commission_price"]==pytest.approx(.08)
    assert got["exit_slip"]==pytest.approx(scenario["market_exit_slip"])
    assert got["native_rr_gross"] is None
    assert got["oracle_steps"]==0


@pytest.mark.parametrize("side",["LONG","SHORT"])
@pytest.mark.parametrize("hit",["SL","TP","BOTH","NONE"])
def test_entry_bar_owner_and_literal(side,hit):
    pol,row,tp=setup(side)
    got=h.walk(row,tp,[bar(pol,row,tp,hit=hit)],0,pol)
    if hit=="NONE":
        assert got["status"]=="UNRESOLVED"
        assert got["net_ordinary_r"] is None
    else:
        assert got["exit_index"]==0
        assert got["exit_kind"]==("TP_MARKET" if hit=="TP" else "SL_HIT")
        assert got["event_owner"]=="ReviewedExecution.manage+independent_literal"
        assert got["ambiguous_candles"]==int(hit=="BOTH")
        if hit in ("SL","BOTH"):assert got["net_ordinary_r"]==pytest.approx(-1)
    assert got["oracle_steps"]==0
    assert got["native_rr_gross"] is None


@pytest.mark.parametrize("side",["LONG","SHORT"])
@pytest.mark.parametrize("hit",["SL","TP","BOTH","NONE"])
def test_later_bar_oracle_and_real_indices(side,hit,monkeypatch):
    pol,row,tp=setup(side)
    seen=[];real=h.multi_tp_walk
    def spy(*args,**kw):
        seen.append((kw["entry_index"],[b.index for b in args[5]]))
        return real(*args,**kw)
    monkeypatch.setattr(h,"multi_tp_walk",spy)
    got=h.walk(row,tp,[bar(pol,row,tp),bar(pol,row,tp,1,hit)],0,pol)
    assert all(e==0 and all(j>e for j in future) for e,future in seen)
    assert got["oracle_steps"]==1
    if hit=="NONE":assert got["status"]=="UNRESOLVED"
    else:
        assert got["event_owner"]=="multi_tp_walk+reference_walk"
        assert got["exit_index"]==1
        assert got["native_rr_gross"] is not None
        if hit=="BOTH":
            assert got["ordinary_r_band"][0]==pytest.approx(-1+got["carry_price"]/row["ordinary_loss_price"])
            # Wednesday funding remains explicitly in the realized bound.
            assert got["ordinary_r_band"][1]==pytest.approx(1.5+got["carry_price"]/row["ordinary_loss_price"])


@pytest.mark.parametrize("side",["LONG","SHORT"])
@pytest.mark.parametrize("which",["TP","SL"])
def test_open_gap_precedes_opposite_later_extreme(side,which):
    pol,row,tp=setup(side)
    d=1 if side=="LONG" else -1
    level=tp if which=="TP" else row["stop"]
    qopen=level+(d*.5 if which=="TP" else -d*.5)
    b=bar(pol,row,tp,1,"BOTH",qopen)
    got=h.walk(row,tp,[bar(pol,row,tp),b],0,pol)
    assert got["exit_phase"]=="OPEN"
    assert got["exit_kind"]==("TP_MARKET" if which=="TP" else "SL_HIT")
    expected_ref=tp if which=="TP" else qopen
    assert got["exit_reference"]==pytest.approx(expected_ref)
    assert got["exit_fill"]==pytest.approx(expected_ref-d*.09)
    assert got["native_rr_gross"] is None
    assert got["oracle_steps"]==0
    assert got["ambiguous_candles"]==0


@pytest.mark.parametrize("side",["LONG","SHORT"])
def test_wednesday_funding_once_and_credit_removal(side):
    pol,row,tp=setup(side)
    got=h.walk(row,tp,[bar(pol,row,tp),bar(pol,row,tp,1,"TP")],0,pol)
    assert got["weighted_nights"]==3
    carry=3*(-.5759 if side=="LONG" else .39793)
    assert got["carry_price"]==pytest.approx(carry)
    assert got["net_ordinary_r"]==pytest.approx(1.5+carry/row["ordinary_loss_price"])
    assert got["zero_credit_net_price"]==pytest.approx(got["net_price"]-max(carry,0))


def test_one_step_timeouts_continue_past_forty_bars():
    pol,row,tp=setup()
    rows=[bar(pol,row,tp,i) for i in range(45)]
    unresolved=h.walk(row,tp,rows,0,pol)
    assert unresolved["status"]=="UNRESOLVED"
    rows.append(bar(pol,row,tp,45,"TP"))
    settled=h.walk(row,tp,rows,0,pol)
    assert settled["exit_index"]==45 and settled["oracle_steps"]==45


@pytest.mark.parametrize("side",["LONG","SHORT"])
def test_prefix_result_is_immutable_after_exit(side):
    pol,row,tp=setup(side)
    prefix=[bar(pol,row,tp),bar(pol,row,tp,1,"TP")]
    first=h.walk(row,tp,prefix,0,pol)
    assert first==h.walk(row,tp,prefix+[bar(pol,row,tp,2,"SL")],0,pol)


def test_invalid_indices_and_rr_are_rejected():
    pol,row,tp=setup()
    with pytest.raises(ValueError,match="entry index"):h.walk(row,tp,[],0,pol)
    b=bar(pol,row,tp);b.index=10
    with pytest.raises(ValueError,match="real entry index"):h.walk(row,tp,[b],0,pol)
    with pytest.raises(ValueError,match="frozen grid"):h.plan_candidate(row,100,10,pol,0)


def test_composed_basis_and_normalization_cannot_be_aliased():
    pol,row,tp=setup()
    got=h.walk(row,tp,[bar(pol,row,tp),bar(pol,row,tp,1,"SL")],0,pol)
    assert got["net_ordinary_r"]==pytest.approx(-1+got["carry_price"]/row["ordinary_loss_price"])
    assert got["net_raw_r"]!=got["net_ordinary_r"]
    assert h.require_matching_measurement(got,got,"net_ordinary_r")
    changed=deepcopy(got);changed["walk_params"]["entry_bar_owner"]="native"
    with pytest.raises(ValueError,match="parameter mismatch"):h.require_matching_measurement(got,changed,"net_ordinary_r")
    changed=deepcopy(got);changed["adapter_id"]="multi_tp_walk"
    with pytest.raises(ValueError,match="identity mismatch"):h.require_matching_measurement(got,changed,"net_ordinary_r")


def test_source_extension_preserves_frozen_input_contract():
    parent={"source_commit":"old","source_sha256_lf":{"src/identity/tokens.py":"a","src/features/candle_math.py":"b"},"candidate_count":666}
    new=deepcopy(parent);new["source_commit"]="new";new["source_sha256_lf"]["src/identity/tokens.py"]="c";new["source_sha256_lf"]["src/research/oracle/htf_fixed_rr.py"]="d"
    assert h.validate_source_extension(parent,new)
    bad=deepcopy(new);bad["candidate_count"]=667
    with pytest.raises(ValueError,match="input contract changed"):h.validate_source_extension(parent,bad)
    bad=deepcopy(new);bad["source_sha256_lf"]["src/features/candle_math.py"]="altered"
    with pytest.raises(ValueError,match="producer/source change"):h.validate_source_extension(parent,bad)


@pytest.mark.parametrize("path", [
    "src/governance/__init__.py",
    "src/governance/orchestrator.py",
    "src/governance/bitnet_governance_executor.py",
    "src/governance/reflection_buffer_advanced.py",
    "src/governance/shadow_promotion_gate.py",
])
def test_reviewed_governance_dependencies_can_be_source_bound(path):
    parent = {"source_commit": "old", "source_sha256_lf": {}, "candidate_count": 666}
    current = deepcopy(parent)
    current["source_commit"] = "new"
    current["source_sha256_lf"][path] = "committed-hash"
    assert h.validate_source_extension(parent, current)


def test_unreviewed_dependency_cannot_extend_source_inventory():
    parent = {"source_commit": "old", "source_sha256_lf": {}, "candidate_count": 666}
    current = deepcopy(parent)
    current["source_sha256_lf"]["src/governance/promotion_manager.py"] = "other-hash"
    with pytest.raises(ValueError, match="unapproved executable source extension"):
        h.validate_source_extension(parent, current)


def test_source_extension_cannot_remove_old_pin():
    parent = {"source_commit": "old", "source_sha256_lf": {"src/features/candle_math.py": "a"}}
    current = deepcopy(parent)
    current["source_sha256_lf"].clear()
    with pytest.raises(ValueError, match="parent source pin removed"):
        h.validate_source_extension(parent, current)


@pytest.mark.parametrize("pins,message", [
    ({}, "unpinned loaded executable: src/governance/orchestrator.py"),
    ({"src/governance/orchestrator.py": "before-import"}, "loaded executable hash drift: src/governance/orchestrator.py"),
])
def test_loaded_source_requires_exact_pin_and_post_import_hash(pins, message):
    with pytest.raises(ValueError, match=message):
        h._require_loaded_sources({"src/governance/orchestrator.py": "after-import"}, pins)


def test_loaded_sources_accept_matching_bytes_and_unused_pins():
    assert h._require_loaded_sources(
        {"src/governance/orchestrator.py": "same"},
        {"src/governance/orchestrator.py": "same", "src/features/candle_math.py": "unused"},
    ) is None
