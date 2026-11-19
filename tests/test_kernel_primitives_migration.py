"""Compatibility, import direction and behavioral preservation for the kernel move."""
from __future__ import annotations

import ast
import importlib
import json
import pickle
import subprocess
import sys
import types
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "5ed88e0f"
MODULES = {
    "research.costs": "costs",
    "research.contracts": "contracts",
    "research.measurement.forward_walk": "forward_walk",
    "research.oracle.multi_tp_walk": "multi_tp_walk",
    "research.oracle.stop_policy": "stop_policy",
    "research.oracle.crt_exit_walk": "crt_exit_walk",
}


@pytest.mark.parametrize("legacy,name", MODULES.items())
def test_legacy_import_is_the_canonical_module(legacy, name, monkeypatch):
    old = importlib.import_module(legacy)
    new = importlib.import_module("execution.primitives." + name)
    assert old is new
    monkeypatch.setattr(old, "_migration_probe", object(), raising=False)
    assert new._migration_probe is old._migration_probe
    if name == "forward_walk":
        assert old._stop_fill is new._stop_fill


def test_legacy_pickle_and_current_pickle_resolve_the_same_class():
    from execution.primitives.contracts import Signal
    from execution.primitives.costs import CostModel

    signal = Signal("XAUUSD", datetime(2026, 1, 1), 0, "long", 2000., 1., 2., 10.)
    for value, legacy in ((signal, "research.contracts"), (CostModel(), "research.costs")):
        current = pickle.dumps(value, protocol=0)
        historical = current.replace(value.__class__.__module__.encode(), legacy.encode())
        for payload in (current, historical):
            loaded = pickle.loads(payload)
            assert type(loaded) is type(value)
            assert loaded == value


def test_fresh_kernel_imports_are_lazy_and_exclude_migrated_research_modules():
    code = '''
import importlib, sys
import execution.primitives
assert "config_layer.crt_engine_v2" not in sys.modules
for name in ("costs", "contracts", "forward_walk", "multi_tp_walk", "stop_policy"):
    importlib.import_module("execution.primitives." + name)
assert "config_layer.crt_engine_v2" not in sys.modules
importlib.import_module("execution.primitives.crt_exit_walk")
# CRT's existing registry -> passive_benchmark exception is outside this move.
# None of the six compatibility aliases may be loaded by canonical consumers.
loaded = {name for name in sys.modules if name == "research" or name.startswith("research.")}
assert loaded <= {"research", "research.passive_benchmark"}, loaded
'''
    subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, "
                    + repr(str(ROOT / "src")) + ");\n" + code], cwd=ROOT, check=True)


class _ExecutableBody(ast.NodeTransformer):
    """Ignore relocation-only imports and documentation, retain all executable math."""
    def visit_Import(self, node):
        return None

    def visit_ImportFrom(self, node):
        return None

    def visit_Expr(self, node):
        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            return None
        return self.generic_visit(node)


def test_migration_crosswalk_matches_canonical_source_and_preserves_research_bindings():
    import hashlib

    crosswalk = json.loads((ROOT / "docs/governance/kernel_primitives_migration_crosswalk.json").read_text())
    assert len(crosswalk["modules"]) == len(MODULES)
    for row in crosswalk["modules"]:
        raw = (ROOT / row["canonical_path"]).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(raw).hexdigest() == row["after_sha256_lf"]
    inventory = json.loads((ROOT / "docs/governance/kernel_primitives_reference_inventory.json").read_text())
    for row in inventory["references"]:
        if row["disposition"] != "preserved_research_binding_requires_revalidation_before_reexecution":
            continue
        raw = (ROOT / row["file"]).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(raw).hexdigest() == row["baseline_sha256_lf"], row["file"]


@pytest.mark.parametrize("legacy,name", MODULES.items())
def test_executable_bodies_match_the_pre_move_revision(legacy, name):
    old_path = "src/" + legacy.replace(".", "/") + ".py"
    before = subprocess.check_output(["git", "show", BASELINE + ":" + old_path], cwd=ROOT).decode("utf-8")
    after = (ROOT / "src/execution/primitives" / (name + ".py")).read_text(encoding="utf-8")
    assert ast.dump(_ExecutableBody().visit(ast.parse(before))) == ast.dump(
        _ExecutableBody().visit(ast.parse(after)))


def _baseline_module(path, name):
    module = types.ModuleType(name)
    module.__file__ = str(ROOT / path)
    sys.modules[name] = module
    source = subprocess.check_output(["git", "show", BASELINE + ":" + path], cwd=ROOT)
    exec(compile(source, module.__file__, "exec"), module.__dict__)
    return module


@pytest.mark.parametrize("instrument,entry,risk,pip", [
    ("XAUUSD", 2000., 10., .01), ("BTCUSDT", 60000., 1000., 1.),
])
def test_two_instrument_journals_are_byte_identical(instrument, entry, risk, pip):
    """Compare actual account-ledger serialization against pre-move journal/cost code."""
    from config_layer.crt_engine_v2 import Candle, Direction, Trade
    from core.position_sizing import NetTargetPolicy
    from execution.primitives.costs import CostModel
    from features.feature_schema import CANONICAL_FEATURES
    from runtime import backtest_v2 as current

    previous = _baseline_module("src/runtime/backtest_v2.py", "_kernel_move_old_backtest")
    old_costs = _baseline_module("src/research/costs.py", "_kernel_move_old_costs")
    version = (ROOT / "configs/production/ACTIVE_VERSION").read_text().strip()
    cfg = json.loads((ROOT / "configs/production" / (version + ".json")).read_text(encoding="utf-8"))
    specs = {instrument: cfg["instrument_specs"][instrument]}
    policy = NetTargetPolicy.from_capital_management(cfg["capital_management"], consumer="migration_test")

    def ledger(module, costs):
        cap = module.CapitalCurve(100_000., .03, True, instrument=instrument,
                                 instrument_specs=specs, usd_inr_rate=84.)
        journal = module.TradeJournal(instrument, pip, module.SlippageModel(0., 42), cap,
                                      sl_atr_buffer=.2, net_target_policy=policy,
                                      instrument_specs=specs, usd_inr_rate=84., tp1_fraction=0.)
        rows = []
        for index, (side, multiplier, reason) in enumerate([
            (Direction.LONG, 2., "TP2"), (Direction.SHORT, 2., "TP2"),
            (Direction.LONG, -1., "STOPPED"), (Direction.SHORT, -1., "STOPPED"),
        ]):
            sign = 1 if side == Direction.LONG else -1
            trade = Trade(id="migration-" + str(index), direction=side, entry_price=entry,
                          sl_price=entry-sign*risk, tp1_price=entry+sign*risk,
                          tp2_price=entry+sign*2*risk)
            bar = Candle(timestamp=datetime(2026, 3, 2, 10+index), open=entry,
                         high=entry+risk, low=entry-risk, close=entry)
            journal.on_trade_opened(trade, bar, index*2, .5, ["RETEST"], "H1", "LONDON",
                                    atr=risk/2, spread_half=0.,
                                    feature_vector=[0.] * len(CANONICAL_FEATURES))
            assert journal.open_trade is not None, journal.rejections
            rec = journal.on_trade_closed(trade, entry+sign*multiplier*risk, reason,
                                          bar, index*2+1, atr=risk/2, spread_half=0.)
            rows.append(asdict(rec))
        rows.append({"cost_r": costs.cost_r(entry, risk)})
        # Existing journal records use NaN for absent optional measurements. Keep
        # their stable serialization in this parity witness rather than coercing it.
        return json.dumps(rows, sort_keys=True, default=str, allow_nan=True).encode()

    try:
        assert ledger(previous, old_costs.CostModel()) == ledger(current, CostModel())
    finally:
        sys.modules.pop("_kernel_move_old_backtest", None)
        sys.modules.pop("_kernel_move_old_costs", None)
