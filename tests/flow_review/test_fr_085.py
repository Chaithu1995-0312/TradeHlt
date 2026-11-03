"""Group 7a regression evidence; all runtime writes are redirected to pytest temp paths."""
import logging
from types import SimpleNamespace

import pytest


def _runtime(monkeypatch):
    # backtest_v2 installs a FileHandler during import; never open its real log.
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **kw: logging.NullHandler())
    from pathlib import Path
    mkdir = Path.mkdir
    def safe_mkdir(path, *args, **kwargs):
        if path.name == "logs":
            return None
        return mkdir(path, *args, **kwargs)
    monkeypatch.setattr(Path, "mkdir", safe_mkdir)
    from runtime import backtest_v2
    return backtest_v2


def _cli(monkeypatch, tmp_path, extra=(), filename="XAUUSD_M15.csv"):
    import sys
    bt = _runtime(monkeypatch)
    cfg = SimpleNamespace(
        instrument="XAUUSD", pip_size=0.01, slippage_enabled=True,
        slippage_atr_fraction=0.1, slippage_seed=7, simulated_spread_pct=0.2,
    )
    cfg.cost_model_params_hash = bt._cost_params_hash(True, 0.1, 7, 0.2)
    cfg.events = []
    cfg.sections = {
        "market_router": {"symbol_map": {"XAUUSD": "METALS", "EURUSD": "FOREX", "BNBUSDT": "CRYPTO"}},
        "instrument_specs": {"XAUUSD": {"contract_size": 100.0, "lot_step": 0.01,
                                      "lot_min": 0.01, "lot_max": 50.0}},
    }
    monkeypatch.setattr(bt, "get_prod_section", lambda section, **kw: cfg.sections[section])
    monkeypatch.setattr(bt, "load_bound_datasets", lambda: {})
    def load_config(version, instrument):
        cfg.events.append(("production", instrument))
        return object()
    monkeypatch.setattr(bt, "load_prod_config_from_registry", load_config)
    def from_production(**kw):
        cfg.events.append(("backtest", kw["instrument"], kw["pip_size"]))
        cfg.instrument, cfg.pip_size = kw["instrument"], kw["pip_size"]
        return cfg
    monkeypatch.setattr(bt.BacktestConfig, "from_prod_config", from_production)
    def preflight(path, symbol, log):
        cfg.events.append(("preflight", symbol))
        return True
    monkeypatch.setattr(bt, "_preflight_dataset", preflight)
    monkeypatch.setattr(bt, "_validate_htf_clock", lambda *a: None)
    def loader(path, symbol):
        cfg.events.append(("loader", symbol))
        return SimpleNamespace(filepath=path, stream=lambda: iter(()), count=lambda: 0)
    monkeypatch.setattr(bt, "CandleLoader", loader)
    seen = []
    def runner(config, **kw):
        seen.append(config)
        cfg.events.append(("runner", config.instrument, config.pip_size))
        return SimpleNamespace(run=lambda *a: None)
    monkeypatch.setattr(bt, "BacktestRunner", runner)
    monkeypatch.setattr(sys, "argv", ["backtest_v2", "--csv",
        str(tmp_path / filename), "--output", str(tmp_path), *extra])
    return bt, cfg, seen


def test_auto_instrument_resolves_symbol_and_pip(monkeypatch, tmp_path):
    bt, cfg, seen = _cli(monkeypatch, tmp_path)
    bt.main()
    assert seen == [cfg]
    assert (cfg.instrument, cfg.pip_size) == ("XAUUSD", 0.01)
    assert cfg.events == [
        ("production", "XAUUSD"), ("backtest", "XAUUSD", 0.01),
        ("preflight", "XAUUSD"), ("loader", "XAUUSD"), ("runner", "XAUUSD", 0.01)]



@pytest.mark.parametrize("filename,flags", [
    ("XAUUSD.csv", ()),
    ("xauusd_m15.csv", ()),
    ("XAUUSD_M15.csv", ("--instrument", " xauusd ")),
    ("opaque.csv", ("--instrument", "XAUUSD")),
])
def test_canonical_symbol_reaches_all_consumers(monkeypatch, tmp_path, filename, flags):
    bt, cfg, seen = _cli(monkeypatch, tmp_path, flags, filename)
    bt.main()
    assert seen == [cfg]
    assert cfg.events == [
        ("production", "XAUUSD"), ("backtest", "XAUUSD", 0.01),
        ("preflight", "XAUUSD"), ("loader", "XAUUSD"), ("runner", "XAUUSD", 0.01)]


@pytest.mark.parametrize("filename,flags", [
    ("XAUUSD_M15_2026.csv", ()),
    ("PREFIX_XAUUSD_M15.csv", ()),
    ("XAUUSD_.csv", ()),
    ("_M15.csv", ()),
    ("unknown.csv", ()),
    ("XAUUSD_M15.csv", ("--instrument", "XAUUSD_M15")),
    ("XAUUSD_M15.csv", ("--instrument", "EURUSD")),
    ("XAUUSD_M15.csv", ("--instrument", "")),
])
def test_unresolved_or_conflicting_identity_stops_before_config(
        monkeypatch, tmp_path, filename, flags):
    bt, cfg, seen = _cli(monkeypatch, tmp_path, flags, filename)
    with pytest.raises(SystemExit) as exc:
        bt.main()
    assert exc.value.code == 2
    assert cfg.events == []
    assert seen == []


@pytest.mark.parametrize("missing", ["router", "pip", "spec", "spec_field"])
def test_missing_declarations_never_use_defaults(monkeypatch, tmp_path, missing):
    bt, cfg, seen = _cli(monkeypatch, tmp_path)
    if missing == "router":
        cfg.sections["market_router"]["symbol_map"].pop("XAUUSD")
    elif missing == "pip":
        monkeypatch.delitem(bt.MultiInstrumentRunner.INSTRUMENT_PIP, "XAUUSD")
    elif missing == "spec":
        cfg.sections["instrument_specs"].pop("XAUUSD")
    else:
        cfg.sections["instrument_specs"]["XAUUSD"].pop("lot_step")
    with pytest.raises(SystemExit) as exc:
        bt.main()
    assert exc.value.code == 2
    assert cfg.events == []
    assert seen == []


@pytest.mark.parametrize("pip", [0.0, -0.01, float("nan"), float("inf")])
def test_invalid_declared_pip_errors_before_config(monkeypatch, tmp_path, pip):
    bt, cfg, seen = _cli(monkeypatch, tmp_path)
    monkeypatch.setitem(bt.MultiInstrumentRunner.INSTRUMENT_PIP, "XAUUSD", pip)
    with pytest.raises(SystemExit) as exc:
        bt.main()
    assert exc.value.code == 2
    assert cfg.events == []
    assert seen == []


@pytest.mark.parametrize("record_symbol,ambiguous", [("EURUSD", False), ("XAUUSD", True)])
def test_registered_path_conflict_or_ambiguity_stops_before_config(
        monkeypatch, tmp_path, record_symbol, ambiguous):
    bt, cfg, seen = _cli(monkeypatch, tmp_path, ("--instrument", "XAUUSD"), "opaque.csv")
    record = {"symbol": record_symbol,
              "canonical_artifact": {"path": str(tmp_path / "opaque.csv")}}
    records = {"one": record}
    if ambiguous:
        records["two"] = dict(record)
    monkeypatch.setattr(bt, "load_bound_datasets", lambda: records)
    with pytest.raises(SystemExit) as exc:
        bt.main()
    assert exc.value.code == 2
    assert cfg.events == []
    assert seen == []


def test_matching_registered_identity_keeps_requested_path(monkeypatch, tmp_path):
    bt, cfg, seen = _cli(monkeypatch, tmp_path, ("--instrument", "XAUUSD"), "opaque.csv")
    monkeypatch.setattr(bt, "load_bound_datasets", lambda: {
        "one": {"symbol": "XAUUSD",
                "canonical_artifact": {"path": str(tmp_path / "opaque.csv")}}})
    bt.main()
    assert seen == [cfg]
    assert cfg.instrument == "XAUUSD"


def test_dataset_authority_failure_is_not_bypassed(monkeypatch, tmp_path):
    bt, cfg, seen = _cli(monkeypatch, tmp_path)
    def reject():
        raise bt.DatasetAdmissionError("dataset authority unavailable")
    monkeypatch.setattr(bt, "load_bound_datasets", reject)
    with pytest.raises(SystemExit) as exc:
        bt.main()
    assert exc.value.code == 2
    assert cfg.events == []
    assert seen == []


@pytest.mark.parametrize("flags", [(), ("--instrument", "ALL")])
def test_batch_keeps_existing_route(monkeypatch, tmp_path, flags):
    bt, cfg, seen = _cli(monkeypatch, tmp_path, flags)
    import sys
    argv = ["backtest_v2", "--csv", str(tmp_path), "--output", str(tmp_path / "out"), *flags]
    monkeypatch.setattr(sys, "argv", argv)
    def forbidden(*a, **kw):
        raise AssertionError("single-file resolver must not run for a batch")
    monkeypatch.setattr(bt, "_resolve_single_instrument", forbidden)
    batches = []
    monkeypatch.setattr(bt.MultiInstrumentRunner, "run_all", lambda self: batches.append(self))
    bt.main()
    assert seen == []
    assert len(batches) == 1
    assert batches[0].bt_config is cfg
    assert cfg.events[:2] == [("production", "EURUSD"), ("backtest", "EURUSD", 0.0001)]


def test_strict_symbol_selects_declared_money_sizing(monkeypatch, tmp_path):
    bt, cfg, _seen = _cli(monkeypatch, tmp_path)
    symbol, pip = bt._resolve_single_instrument(tmp_path / "XAUUSD_M15.csv", "AUTO")
    # The real sizing boundary must recognize the exact resolved key.
    spec = bt.instrument_spec(cfg.sections["instrument_specs"], symbol)
    assert symbol == "XAUUSD"
    assert pip == 0.01
    assert spec["contract_size"] == 100.0
    assert bt.has_instrument_spec(cfg.sections["instrument_specs"], symbol)
    assert not bt.has_instrument_spec(cfg.sections["instrument_specs"], "XAUUSD_M15")
    cap = bt.CapitalCurve(
        initial_capital=100000.0, risk_pct=0.01, compounding=False,
        instrument=symbol, instrument_specs=cfg.sections["instrument_specs"],
        usd_inr_rate=83.0,
    )
    assert cap.sizing_basis == "lots_inr"
