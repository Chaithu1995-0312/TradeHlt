"""Execute exact AST blocks from the requested tree, without importing the runner.

This isolates the post-TRADE_OPENED gate; it is not a full runner/replay test.
No production statement is replaced. Collaborators are controlled test objects.
"""
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src/runtime/backtest_v2.py"


def blocks():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "BacktestRunner")
    # The per-bar loop is iter_steps; run() only wraps it (the gate moved when run was split).
    run = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "iter_steps")
    for parent in ast.walk(run):
        body = getattr(parent, "body", None)
        if not isinstance(body, list):
            continue
        for i, node in enumerate(body):
            if (isinstance(node, ast.Assign) and
                    any(isinstance(t, ast.Name) and t.id == "_drift_vetoed" for t in node.targets)):
                monitor = ast.Module(body=body[i:i + 2], type_ignores=[])
                cooldown = next(n for n in body if isinstance(n, ast.If) and
                                ast.unparse(n.test) == "_drift_pause_remaining > 0")
                return (compile(monitor, str(SOURCE), "exec"),
                        compile(ast.Module(body=[cooldown], type_ignores=[]), str(SOURCE), "exec"))
    raise AssertionError("Cannot locate original drift gate; update the probe explicitly")


def environment(monitor):
    names = ["retest_depth", "body_ratio", "disp_strength"]
    return dict(self=SimpleNamespace(_monitor_available=True, _monitor=monitor,
                                    log=Mock(), cfg=SimpleNamespace(instrument="XAUUSD"),
                                    _episode_summarizer=Mock()),
                CANONICAL_FEATURES=names, feature_vector=[0.3, 0.5, 0.8],
                _p5_rejected=False, _drift_pause_enabled=True, _drift_cooldown=3,
                _drift_pause_remaining=0, _hard_drift_pauses=0,
                journal=Mock(), candle_idx=1, candle=SimpleNamespace(timestamp="2026-04-01 10:00:00"),
                state_path=[])
