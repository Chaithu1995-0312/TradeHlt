"""Hard-code ratchet (2026-10-21, user: "no hardcodes / defaults in code; tunables live in config").

``scripts/analysis/behavior_census.py`` counts, for every src package except the sealed ``research``
and the ``uat`` harness, (a) numeric literals used inside function bodies and (b) hidden
``.get(key, <number>)`` defaults. The per-file count (debt) is pinned in
``docs/governance/hardcode_baseline.json`` and may only SHRINK:

  * a new hard-coded behavioral number, or a new ``.get(key, default)`` that hides a missing input,
    fails this test: put the value in the config (strict read) or, for a true identity, mark the line
    ``# structural: <reason>``;
  * after migrating values to config, lower the baseline with
    ``python scripts/analysis/behavior_census.py --write-baseline`` (it refuses to raise a count).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("behavior_census", ROOT / "scripts" / "analysis" / "behavior_census.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def report(tool):
    return tool.build_inline_report()


def test_no_file_grew_its_hardcoded_debt(tool, report):
    problems = tool.check_inline(report)
    assert not problems, "hard-coded literals / defaults grew:\n  " + "\n  ".join(problems)


def test_baseline_is_not_stale_upwards(tool, report):
    """The baseline may be ABOVE the real debt (migration done, baseline not lowered yet) but never
    below: a lowered real count must be pinned so it cannot silently grow back."""
    base = json.loads(tool.INLINE_BASELINE.read_text(encoding="utf-8"))["files"]
    slack = {rel: base[rel] - report["files"].get(rel, {"debt": 0})["debt"] for rel in base}
    stale = {rel: s for rel, s in slack.items() if s > 0}
    assert not stale, ("debt shrank but the baseline was not lowered (run "
                       "`behavior_census.py --write-baseline`): " + ", ".join(f"{k} -{v}" for k, v in sorted(stale.items())[:10]))


def test_strategy_layer_stays_config_driven(report):
    """The strategies were fully de-hardcoded on 2026-10-21; keep them at zero."""
    dirty = {rel: d["debt"] for rel, d in report["files"].items() if rel.startswith("strategies/") and d["debt"]}
    assert not dirty, dirty


def test_structural_marker_needs_a_reason(tool):
    import ast
    src = "def f(x):\n    return x * 3.7  # structural: unit conversion\n"
    items = tool._collect_inline(ast.parse(src), src.splitlines(), "x.py")
    assert items and items[0]["verdict"] == "STRUCTURAL"
    bare = "def f(x):\n    return x * 3.7  # structural:\n"
    assert tool._collect_inline(ast.parse(bare), bare.splitlines(), "x.py")[0]["verdict"] != "STRUCTURAL"


def test_get_default_is_always_debt(tool):
    import ast
    src = "def f(d):\n    return d.get('rsi_14', 50.0)\n"
    items = tool._collect_inline(ast.parse(src), src.splitlines(), "x.py")
    assert [i["verdict"] for i in items] == ["GET_DEFAULT"]
