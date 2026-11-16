import json
import sys
from pathlib import Path

import pytest

# Tests for inout.config / inout.probability_engine are skipped until those
# modules ship (inout/runner.py is not yet in the main branch).
collect_ignore = [
    "inout/test_inout-1.py",
    "inout/test_probability_engine.py",
]

# Add src/ to sys.path so all packages resolve without a 'src.' prefix
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


def pytest_addoption(parser):
    parser.addoption(
        "--run-measurement", action="store_true", default=False,
        help="run @pytest.mark.measurement tests (they read gitignored results/ evidence)",
    )


def pytest_collection_modifyitems(config, items):
    """Measurement tests are owner-run on demand (edge-research-platform-testing-plan.md §2/§9).

    They read evidence under gitignored results/, which only exists on the machine that ran the
    study, so by default they SKIP with a reason instead of failing. Opt in with
    `--run-measurement` or by selecting them: `pytest -m measurement`.
    """
    if config.getoption("--run-measurement") or "measurement" in (config.getoption("-m") or ""):
        return
    skip = pytest.mark.skip(reason="measurement test: needs results/ evidence; run with --run-measurement")
    for item in items:
        if item.get_closest_marker("measurement") is not None:
            item.add_marker(skip)


@pytest.fixture(scope="session", autouse=True)
def _declare_synthetic_corpus_clocks(tmp_path_factory):
    """Phase-3 clock provenance for test-built corpora.

    `ohlcv_schema.require_reviewed_clock` refuses to read any OHLCV file whose timezone has not
    been human-reviewed (see data_ingestion/clock_registry.py). That gate is about corpora that
    ARRIVE from outside with an unknown clock — it is not about a 6-row CSV a test writes into
    tmp_path and deletes on teardown, whose clock the test itself chose.

    So the harness declares its own scratch tree (configured clock `constructed_utc`), in
    process, once. This is a CALL in test
    infrastructure — not an env var, not a config flag, and never persisted to the registry — and
    `test_ohlcv_clock_provenance.py::test_no_production_module_declares_in_process` fails the build
    if any module under `src/` tries the same trick.
    """
    from data_ingestion.clock_registry import declare_tree_in_process
    declare_tree_in_process(
        tmp_path_factory.getbasetemp(), "constructed_utc",
        reason="pytest tmp tree: corpora are constructed by the test that reads them",
    )


@pytest.fixture(autouse=True)
def _isolate_safety_state_file(tmp_path, monkeypatch):
    """Tests never read or write the operator's real kill-switch file.

    `logs/kill_switch_state.json` is live safety state: an operator halt set from the dashboard
    stays on disk until the operator clears it. Without this fixture a gate built in a test
    read that file (so every approval test failed while a halt was set) and wrote consumer
    rows and resets into it. Each test gets its own empty state file; a test that passes
    `safety_state_path` explicitly is unaffected.
    """
    path = tmp_path / "kill_switch_state.json"
    import core.ultron_risk_gate as _gate
    monkeypatch.setattr(_gate, "_KS_STATE_PATH", path)
    try:
        import uat.safety_state as _safety
    except ImportError:
        _safety = None
    if _safety is not None and hasattr(_safety, "DEFAULT_PATH"):
        monkeypatch.setattr(_safety, "DEFAULT_PATH", path)
    yield


@pytest.fixture(scope="session", autouse=True)
def _mock_unreviewed_real_corpus_clocks():
    """Mock clock for REAL corpora that tests read but a human has not reviewed yet.

    Tests that replay data/BNBUSDT_M15.csv or data/mt5/EURUSD_*.csv check determinism and parity
    (run A == run B), not which clock the stamps are on. Blocking them on the human review would
    make the suite wait on a governance decision it is not testing. So the harness mocks the clock
    in process, by acquisition family: crypto USDT pairs are exchange UTC, data/mt5/ is broker time.

    Scope is deliberately narrow:
      - only registry records that declare no configured clock (unreviewed, or reviewed legacy
        records without a clock_id); records naming a clock keep the real SHA/identity check;
      - never persisted — configs/data_provenance/ohlcv_clock_registry.json is untouched, and
        production still refuses these files until the review CLI is run;
      - test_ohlcv_clock_provenance.py isolates itself from in-process declarations, so the gate
        itself is still tested for real.
    """
    from data_ingestion import clock_registry as cr

    root = cr.repo_root()
    for key, rec in cr.load_registry().items():
        # records that already name a configured clock keep the real gate; unreviewed records AND
        # reviewed-but-clock-less legacy records (no clock_id declared yet) are mocked.
        if (rec.user_reviewed and rec.clock_id) or not key.endswith(".csv"):
            continue
        name = Path(key).name.upper()
        if key.startswith("data/mt5/"):
            tz = "mt5_icmarkets_xau"      # configured clock ids; in-process only, a mock not a review
        elif "USDT" in name:
            tz = "binance_utc"
        elif key.startswith("data/") and "/" not in key[5:] and name.endswith("_M15.CSV"):
            tz = "mt5_icmarkets_xau"      # data/{FX}_M15.csv: MT5 acquisitions (F-035), broker clock
        else:
            continue
        cr.declare_in_process(root / key, tz,
                              reason="pytest mock clock: unreviewed real corpus, not a review")


_FIXTURE_PATH = Path(__file__).parent / "fixtures" / "test_vectors.json"


@pytest.fixture(scope="session")
def canonical_vectors():
    """200 deterministic seed-42 synthetic 35-dim feature records.

    Generated by scripts/data/generate_vectors.py.
    Re-run that script whenever CANONICAL_FEATURE_ORDER changes.
    """
    assert _FIXTURE_PATH.exists(), (
        f"Fixture missing: {_FIXTURE_PATH}\n"
        "Run: python scripts/data/generate_vectors.py"
    )
    return json.loads(_FIXTURE_PATH.read_text())


# --- archived audit ledgers (2026-11-15, user decision) -----------------------------------------
# These append-only ledgers were moved to D:\_stale_archives on 2026-11-13 (see
# docs/jsonl-archive-report-2026-11-13.md) and are deliberately NOT restored to save local disk.
# Tests that read them must not fail: they WARN and SKIP, and every pytest run ends with a banner.
ARCHIVED_LEDGERS = (
    "configs/promotion_log.jsonl",
    "configs/research/measurement_result_log.jsonl",
    "configs/research/provenance_ledger.jsonl",
)
_ARCHIVED_HITS: list = []


def require_archived_ledger(path, who: str = "") -> None:
    """If `path` is absent because it was archived, warn + skip (never fail). No-op when it exists."""
    import warnings

    p = Path(path)
    if p.exists():
        return
    msg = f"ARCHIVED LEDGER MISSING: {p.as_posix()} (archived 2026-11-13) - check not run: {who}"
    _ARCHIVED_HITS.append(msg)
    warnings.warn(msg, UserWarning, stacklevel=2)
    pytest.skip(msg)


def pytest_terminal_summary(terminalreporter):
    missing = [p for p in ARCHIVED_LEDGERS if not (Path(__file__).parent.parent / p).exists()]
    if not (missing or _ARCHIVED_HITS):
        return
    tr = terminalreporter
    tr.section("ARCHIVED LEDGER ALERT", sep="!", yellow=True, bold=True)
    for p in missing:
        tr.write_line(f"  missing (archived, not restored): {p}", yellow=True)
    tr.write_line(f"  {len(_ARCHIVED_HITS)} check(s) skipped because of it; they are NOT passing, they did not run.", yellow=True)
    tr.write_line(r"  Archive: D:\_stale_archives\tradelatest_jsonl_untouched_before_2026-11-03", yellow=True)
