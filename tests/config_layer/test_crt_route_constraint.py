"""Fail-closed production route configuration and runtime downgrade checks."""
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest

from config_layer import production_config as prod
from config_layer.setup import Setup, validate_construction_route
from config_layer.strict_config import ConfigKeyMissingError
from config_layer.crt_engine_v2 import CRTEngine
from config_layer.crt_constructor import CRTConstructor
from runtime.backtest_v2 import BacktestConfig, BacktestRunner
from runtime.crt_bar_driver import CRTBarDriver
from tests.helpers.crt_config import crt_config_for_test
from tests.test_crt_constructor import _candle


def backtest_config():
    return BacktestConfig.from_prod_config(
        "XAUUSD", 0.01, crt_config=crt_config_for_test(), scorer_mode="static",
        allow_router_crt_config=False, strategy_id="")


def test_active_setup_requires_combined_and_production_factories_select_it():
    setup = Setup.from_prod_config(prod.PROD_VERSION)
    assert setup.construction_route == "shared_native"
    assert setup.decider == "engine"
    assert setup.entry_semantics == "approval_bar_close"
    assert setup.retest_stop_guard is True
    cfg = backtest_config()
    assert cfg.construction_route == setup.construction_route
    for engine in (CRTEngine.from_setup(cfg.crt_config, setup),
                   CRTEngine.from_production(cfg.crt_config),
                   CRTBarDriver.build_engine(cfg, cfg.crt_config)):
        assert engine.constructor.profile == "strict_founding_v1"
        assert engine._construction_resolver._host is engine
        assert engine._construction_resolver.constructor is engine.constructor
        assert engine._construction_resolver.context is engine.state.setup


@pytest.mark.parametrize("reader", ["setup", "backtest"])
def test_missing_required_route_cannot_fall_back(monkeypatch, reader):
    config = deepcopy(prod.get_full_config_dict())
    del config["setup"]["construction_route"]
    monkeypatch.setattr(prod, "get_full_config_dict", lambda *args, **kw: deepcopy(config))
    monkeypatch.setattr(prod, "get_prod_section", lambda name, **kw: deepcopy(config[name]))
    with pytest.raises(ConfigKeyMissingError, match="construction_route"):
        if reader == "setup":
            Setup.from_prod_config(prod.PROD_VERSION)
        else:
            backtest_config()


@pytest.mark.parametrize("route,decider,entry", [
    (None, "engine", "approval_bar_close"),
    (True, "engine", "approval_bar_close"),
    ("unknown", "engine", "approval_bar_close"),
    ("shared_native", "resolver", "approval_bar_close"),
    ("shared_native", "engine", "resting_order"),
])
def test_incompatible_route_configuration_is_rejected(route, decider, entry):
    with pytest.raises(ValueError, match="construction_route"):
        validate_construction_route(route, decider, entry)


@pytest.mark.parametrize("fault", ["missing_resolver", "wrong_profile", "wrong_host"])
def test_required_binding_failure_stops_before_driver_or_engine_mutation(fault):
    cfg = backtest_config()
    engine = CRTBarDriver.build_engine(cfg, cfg.crt_config)
    if fault == "missing_resolver":
        engine._construction_resolver = None
    elif fault == "wrong_profile":
        engine.constructor = CRTConstructor(engine)
    else:
        engine._construction_resolver._host = object()
    driver = CRTBarDriver.__new__(CRTBarDriver)
    driver.engine, driver.candle_idx = engine, 0
    bar = _candle(1, 100, 101, 99, 100)
    before = (engine.state.current_state, len(engine.candle_buffer))
    with pytest.raises(RuntimeError, match="required shared_native"):
        driver.advance(bar)
    assert driver.candle_idx == 0
    with pytest.raises(RuntimeError, match="required shared_native"):
        engine.process_candle(bar, "HTF", bar_features=None)
    assert before == (engine.state.current_state, len(engine.candle_buffer))


def test_selected_combined_engine_cannot_be_downgraded():
    cfg = backtest_config()
    engine = CRTBarDriver.build_engine(cfg, cfg.crt_config)
    with pytest.raises(ValueError, match="cannot downgrade"):
        engine.configure_construction_route("legacy")
    assert engine.constructor.profile == "strict_founding_v1"


def test_missing_runner_route_selection_refuses_before_walking():
    runner = BacktestRunner.__new__(BacktestRunner)
    runner.cfg = backtest_config()
    runner._shared_construction_selected = False
    runner._recorded_founding_source = None
    with pytest.raises(ValueError, match="required shared_native route selection"):
        runner.run(iter(()), 0)


def test_historical_profile_explicitly_retains_legacy_route():
    setup = Setup.from_prod_config("v2_htfcrt_k23_shadow_2026_09")
    assert setup.construction_route == "legacy"
    engine = CRTEngine.from_setup(crt_config_for_test(), setup)
    assert engine._construction_resolver is None


def test_automatic_combined_route_cannot_skip_corpus_admission():
    from config_layer.crt_setup_handover import HandoverError
    runner = BacktestRunner.__new__(BacktestRunner)
    runner.cfg = backtest_config()
    runner._shared_construction_selected = True
    runner._recorded_founding_source = None
    runner.corpus = None
    with pytest.raises(HandoverError, match="admitted corpus"):
        runner.run(iter(()), 0)
