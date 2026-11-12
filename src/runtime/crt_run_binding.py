"""Bind selected CRT research routes to their actual per-run inputs; no production grant."""
from pathlib import Path

from governance.run_identity import (
    CandleFeedIdentity, build_crt_run_binding, callable_fingerprint, dataset_hash, identity_digest,
)
from runtime.crt_replay_source import require_utc_corpus

_ROOT = Path(__file__).resolve().parents[2]
# Deliberately declared package scope, not a claim about every transitive Python import.
_CODE_PATHS = (
    "src/governance/run_identity.py", "src/runtime/backtest_v2.py", "src/runtime/crt_run_binding.py",
    "src/config_layer/setup.py",
    "src/runtime/crt_bar_driver.py", "src/runtime/crt_replay_source.py", "src/runtime/parent_crt_feed.py",
    "src/data_ingestion/corpus_store.py", "src/data_ingestion/clock_contract.py",
    "src/data_ingestion/ohlcv_schema.py", "src/charts/recorded_foundings.py",
    "src/features/crt_construction_resolver.py", "src/features/candle_math.py",
    "src/features/derived_math.py", "src/features/feature_pipeline.py", "src/features/bar_feature_frame.py",
)
_SECTIONS = ("setup", "backtest", "crt_engine", "parent_crt", "execution_planner", "feature_monitor",
             "phase5_calibration", "capital_management", "instrument_specs", "engine_runner",
             "fusion_engine", "decision_engine")


class CRTRunBinding:
    """Run-start/end drift checks plus ordered feed admission before each driver advance.

    Config/feature/code changes persisting to finalization fail closed. This is not a
    sandbox for transient monkeypatches or mutable global/closure state. Eligibility
    remains false. The listed package files and actual bound service methods are pinned.
    """
    def __init__(self, runner, driver, run_id, total_candles, resolved):
        from runtime.backtest_v2 import CandleLoader
        self.runner, self.driver, self.run_id = runner, driver, run_id
        self.resolved = resolved
        self.route = ("recorded_replay" if runner._recorded_founding_source is not None else "shared_native")
        provenance = require_utc_corpus(runner.corpus)
        if (provenance["instrument"] != runner.cfg.instrument or provenance["timeframe"] != runner.cfg.timeframe
                or total_candles != runner.corpus.n_rows or type(total_candles) is not int):
            raise ValueError("CRT binding requires this instrument/timeframe and the full admitted feed count")
        self.feed = CandleFeedIdentity(CandleLoader.from_admitted_corpus(runner.corpus).stream(),
                                       corpus_sha256=runner.corpus.sha256, rows=total_candles)
        self.components = self._snapshot()
        self._initial_implementation = self._implementation

    def _snapshot(self):
        from config_layer.crt_identity_schema import validate_crt_identity_file, composed_entry_variant
        from config_layer.production_config import get_full_config_dict, get_prod_section, get_prod_metadata
        engine, runner = self.driver.engine, self.runner
        identity = validate_crt_identity_file()
        composed = composed_entry_variant(identity["constructors"]["composed"], engine.entry_semantics)
        route = composed["parameterization"]["invocation"]["routes"][self.route]
        if (engine.decider != route["decider"] or engine.constructor.profile != route["profile"]
                or engine.entry_semantics != route["entry_semantics"]
                or runner.cfg.decider != route["decider"] or runner.cfg.entry_semantics != route["entry_semantics"]):
            raise ValueError("selected CRT route/profile/entry semantics differ from declaration")
        if engine.constructor._host is not engine or any(
                service.config is not engine.config for service in (engine.detector, engine.sm, engine.risk, engine.executor, engine.reset_lg)):
            raise ValueError("CRT service configuration or shared constructor host binding changed")
        if self.route == "shared_native" and (not runner._shared_construction_selected
                                               or runner._recorded_founding_source is not None):
            raise ValueError("shared-native CRT route selection changed")
        if self.route == "recorded_replay" and (runner._recorded_founding_source is None
                                                 or runner._shared_construction_selected):
            raise ValueError("recorded CRT route selection changed")
        if self.route == "shared_native" and (engine._construction_resolver is None
                or engine._construction_resolver._host is not engine):
            raise ValueError("shared-native CRT route requires the selected shared adapter")
        if self.route == "recorded_replay" and engine._typed_founding_schedule is None:
            raise ValueError("recorded CRT route requires the selected typed schedule")
        self.selection = {"constructor_id": composed["parameterization"]["constructor_id"],
                          "profile": engine.constructor.profile, "source": None}
        paths = sorted(set(_CODE_PATHS) | {p.relative_to(_ROOT).as_posix()
                       for p in (_ROOT / "src/config_layer").glob("crt_*.py")})
        methods = {"constructor": engine.constructor.step, "process": engine.process_candle,
                   "confirmation": engine._begin_confirmation, "approval": engine.risk.approve_with_soft_conf,
                   "trade": engine.executor.build_trade, "position": engine.executor.update_trade,
                   "position_advance": engine.advance_position,
                   "reset": engine.sm.reset_to_range, "advance": self.driver.advance,
                   "driver_process": self.driver.process, "bar_features": runner._bar_features_for}
        if engine._construction_resolver is not None:
            methods["adapter"] = engine._construction_resolver.resolve
        source = runner._typed_founding_provenance
        source_files = {}
        if source is not None:
            # Snapshot the exact detached source selected before the walk, not a later path guess.
            import json
            manifest = Path(source["source_manifest"])
            source_files["manifest"] = dataset_hash(manifest)
            events = Path(json.loads(manifest.read_text(encoding="utf-8"))["artifacts"]["events"])
            events = events if events.is_absolute() else _ROOT / events
            source_files["events"] = dataset_hash(events)
            if (source_files["manifest"] != source["source_manifest_sha256"]
                    or source_files["events"] != source["source_events_sha256"]):
                raise ValueError("selected CRT source artifacts changed")
        # Read the same section accessors runtime consumers use, including caller projections.
        driver_config = {k: getattr(self.driver, k) for k in (
            "_warmup_candles", "_htf_candles_per_range", "_bar_minutes", "_spread_pct")}
        driver_config["htf"] = {k: getattr(self.driver.htf, k) for k in (
            "candles_per_htf", "instrument", "_clock_basis", "_calendar_rule", "_calendar")}
        driver_config["gap"] = {"minutes": self.driver.gap_detector.gap_minutes,
                                "enabled": self.driver.gap_detector.enabled}
        driver_config["parent"] = (None if self.driver.parent_feed is None else
                                   {"rule": self.driver.parent_feed._rule,
                                    "thresholds": self.driver.parent_feed._thresholds,
                                    "calendar": self.driver.parent_feed._builder.calendar})
        configuration = {"backtest": runner.cfg, "driver": driver_config,
                         "calendar": runner.calendar, "corpus_provenance": runner.corpus.provenance(), "crt": engine.config, "registry": get_full_config_dict(),
                         "metadata": get_prod_metadata(), "sections": {k: get_prod_section(k) for k in _SECTIONS},
                         "overrides": runner._overrides, "resolved": self.resolved,
                         "engine": {k: getattr(engine, k) for k in ("_intrabar_exits", "entry_semantics", "decider", "trade_ttl_candles", "_retest_stop_guard", "_buffer_cap")},
                         "executor": {"sl_anchor": engine.executor.sl_anchor,
                                      "target_policy": engine.executor.target_policy},
                         "reset_exempt_sweep": engine.reset_lg.htf_reset_exempt_sweep,
                         "reset_exempt_displacement": engine.reset_lg.htf_reset_exempt_displacement,
                         "state_contracts": engine.state_contracts,
                         "runtime_transitions": {str(k): sorted(str(v) for v in values)
                                                 for k, values in engine.runtime_transitions.items()}}
        frame = getattr(runner, "_bar_feature_frame", None)
        if frame is not None and (frame._vectors is not runner.feature_vectors
                                  or frame._ts_to_idx is not runner.feature_ts_to_idx):
            raise ValueError("CRT feature reader differs from the bound feature frame")
        selection = {"route": self.route, "definition": route, "source": source,
                     "source_files": source_files, "request": runner._recorded_founding_source}
        # Schedule packets already carry canonical IDs and immutable contents. Encode without
        # serializing mapping proxies embedded in frozen dataclass objects.
        if self.route == "recorded_replay":
            self.selection["source"] = {"run_id": source["source_run_id"], "policy_id": source["source_policy_id"],
                                        "manifest_sha256": source["source_manifest_sha256"],
                                        "events_sha256": source["source_events_sha256"]}
            schedule = engine._typed_founding_schedule
            selection["schedule"] = {"source_policy_id": schedule.source_policy_id,
                                     "packets": {ts.isoformat(): packet.to_dict()
                                                 for ts, packet in schedule.packets.items()}}
        self._implementation = {"files": {p: dataset_hash(_ROOT / p) for p in paths},
                                "methods": {k: callable_fingerprint(v) for k, v in methods.items()}}
        return {"configuration": identity_digest(configuration),
                "features": identity_digest({"vectors": runner.feature_vectors, "index": runner.feature_ts_to_idx,
                                              "resolver_extra": runner._resolver_extra_arrays}),
                "capabilities": identity_digest({"declaration": composed, "policy": engine.constructor.policy,
                                                  "profile": engine.constructor.profile}),
                "implementation": identity_digest(self._implementation),
                "selection": identity_digest(selection)}

    def admit(self, candle):
        self.feed.admit(candle)

    def finish(self):
        feed = self.feed.finish()
        current = self._snapshot()
        changed = sorted(key for key in self.components if current[key] != self.components[key])
        if changed:
            detail = ""
            if "implementation" in changed:
                parts = []
                for group in ("files", "methods"):
                    original, now = self._initial_implementation[group], self._implementation[group]
                    parts.append(group + "=" + ",".join(key for key in original if original[key] != now.get(key)))
                detail = " (" + "; ".join(parts) + ")"
            raise ValueError("CRT run configuration, features, capabilities, source or implementation changed: " + ", ".join(changed) + detail)
        return build_crt_run_binding(self.run_id, self.route, self.components, feed, self.selection)
