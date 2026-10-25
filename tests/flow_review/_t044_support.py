"""T-codex-044 isolation; production code runs only against temporary output paths."""
import importlib
import json
import logging
import shutil
from pathlib import Path

import pytest


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "configs" / "production"
    dest = tmp_path / "configs" / "production"
    dest.mkdir(parents=True)
    version = (source / "ACTIVE_VERSION").read_text(encoding="utf-8").strip()
    for name in ("ACTIVE_VERSION", version + ".json"):
        shutil.copyfile(source / name, dest / name)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture(autouse=True)
def fr006_temp_patch():
    """These utility probes do not run or copy the backtest engine."""
    previous = logging.root.manager.disable
    logging.disable(logging.NOTSET)
    try:
        yield
    finally:
        logging.disable(previous)


@pytest.fixture
def coin_logging(sandbox, monkeypatch):
    m = importlib.import_module("utils.logging_config")
    loggers = {}
    monkeypatch.setattr(m.logging, "getLogger", lambda name=None: loggers.setdefault(name, logging.Logger(name or "root")))
    monkeypatch.setattr(m, "LOG_DIR", sandbox / "logs")
    monkeypatch.setattr(m, "_coin_file_handlers", {})
    yield m, loggers
    for logger in loggers.values():
        for handler in list(logger.handlers):
            logger.removeHandler(handler)
            handler.close()


def completeness(m, **changes):
    args = dict(range_high=110., range_low=100., candle_open=108.,
                candle_high=112., candle_low=105., candle_close=109.,
                penetration_points=2., penetration_atr=.5, decision="SWEEP",
                state_before="RANGE", state_after="SWEEP", expired=False)
    args.update(changes)
    return m._data_completeness(**args)


def list_roundtrip(sandbox, values):
    from utils import parquet_store as m
    source = sandbox / "source.jsonl"
    source.write_text(json.dumps({"values": values}) + "\n", encoding="utf-8")
    plan = m._build_plan(m._scan_source(source, None))
    columns = m._encode_chunk([{"values": values}], plan)
    row = {key: value[0] for key, value in columns.items()}
    return m._decode_row(row, plan, plan.keys())["values"]
