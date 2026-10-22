"""Floor for the EPIC-86 flow-review instrument: call-flow generator + packet renderer.

A fixture mini-repo with a known call graph pins: proven vs inferred vs unresolved edges,
exactly-once homing, the MAX_FLOW cap, determinism, tiering, and packet content.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, _ROOT / "scripts" / "analysis" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


gcf = _load("gen_call_flows")
pfr = _load("pack_flow_review")

_PAD = "    a = 1\n    b = 2\n    c = a + b\n    d = c * 2\n"        # keeps a def above TRIVIAL_LINES
_PAD8 = _PAD.replace("    ", "        ")                                 # same, inside a method


def _fn(name: str, body: str = "", args: str = "") -> str:
    return f"def {name}({args}):\n{_PAD}{body}    return d\n\n\n"


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    src = tmp_path / "src"
    (src / "core").mkdir(parents=True)
    (src / "agent").mkdir()
    (tmp_path / "scripts").mkdir()
    (src / "core" / "__init__.py").write_text("from .util import helper\n", encoding="utf-8")
    (src / "core" / "util.py").write_text(
        _fn("helper") + _fn("unused_leaf"), encoding="utf-8")
    (src / "core" / "engine.py").write_text(
        "from core import helper\n"
        "from . import util\n\n\n"
        "class Engine:\n"
        "    def __init__(self):\n        self.x = 1\n        self.y = 2\n        self.z = 3\n        self.w = 4\n\n"
        "    def process_bar(self, path):\n"
        f"{_PAD8}"
        "        helper()\n"            # proven (re-export through package __init__)
        "        util.unused_leaf()\n"  # proven (module alias)
        "        self.step()\n"         # proven (self method)
        "        self.only_here()\n"    # inferred (unique name) via self? -> self.step proven; only_here is a method
        "        path.exists()\n"       # stdlib-ish name: must NOT be inferred
        "        path.split()\n"
        "        return d\n\n"
        "    def step(self):\n" + _PAD8 + "        return d\n\n"
        "    def only_here(self):\n" + _PAD8 + "        return d\n\n\n"
        "def make():\n" + _PAD + "    e = Engine()\n    e.process_bar('p')\n    e.nothing_defined_here()\n    return e\n",
        encoding="utf-8")
    (src / "agent" / "tool.py").write_text(
        "class A:\n    def go(self):\n" + _PAD8 + "        return d\n\n"
        "class B:\n    def go(self):\n" + _PAD8 + "        return d\n\n\n"
        "def call(o):\n" + _PAD + "    o.go()\n    return d\n",       # ambiguous 'go' -> unresolved
        encoding="utf-8")
    # 20-function chain to exercise the MAX_FLOW cap
    chain = "".join(_fn(f"f{i}", body=f"    f{i + 1}()\n") for i in range(19)) + _fn("f19")
    (src / "core" / "chain.py").write_text(chain, encoding="utf-8")
    (tmp_path / "scripts" / "run.py").write_text(
        "from core.engine import make\n\n\n" + _fn("main", body="    make()\n"), encoding="utf-8")
    return tmp_path


def test_edges_proven_inferred_unresolved(repo):
    flows, funcs, callers, cov = gcf.build(repo)
    run = funcs["core.engine:Engine.process_bar"]
    assert "core.util:helper" in run["calls"]                    # via package re-export
    assert "core.util:unused_leaf" in run["calls"]               # via module alias
    assert "core.engine:Engine.step" in run["calls"]             # self method
    assert not any("exists" in c or "split" in c for c in run["calls"] + run["inferred"])
    assert "core.engine:Engine.__init__" in funcs["core.engine:make"]["calls"]   # Class() -> __init__
    assert "core.engine:Engine.process_bar" in funcs["core.engine:make"]["inferred"]     # e.process_bar: unique method name
    assert funcs["agent.tool:call"]["unresolved"] == ["?.go[2]"]                  # ambiguous, never guessed
    assert "scripts.run:main" in callers.get("core.engine:make", [])


def test_every_function_homed_exactly_once_and_flow_cap(repo):
    flows, funcs, _, cov = gcf.build(repo)
    homed = [q for f in flows for q in f["functions"]]
    assert sorted(homed) == sorted(funcs)                        # exactly once, none missing
    assert all(len(f["functions"]) <= gcf.MAX_FLOW for f in flows)
    assert all(c["homed_pct"] == 100.0 for c in cov.values())
    chain_flows = [f for f in flows if f["root"].startswith("core.chain:f0")]
    assert chain_flows and chain_flows[0]["functions"][:3] == ["core.chain:f0", "core.chain:f1", "core.chain:f2"]


def test_tiering_and_trivial_skip(repo):
    flows, funcs, _, _ = gcf.build(repo)
    by_q = {q: f["tier"] for f in flows for q in f["functions"]}
    assert by_q["core.engine:make"] == "A"                       # core -> decision spine
    assert by_q["agent.tool:call"] == "C"
    assert by_q["scripts.run:main"] == "D"
    assert funcs["core.engine:Engine.__init__"]["skip"] is True    # 5-line def <= TRIVIAL_LINES
    assert funcs["core.engine:Engine.process_bar"]["skip"] is False
    assert gcf.tier_of("research.x") == "B"


def test_deterministic_outputs(repo, tmp_path):
    o1, o2 = tmp_path / "o1", tmp_path / "o2"
    assert gcf.main(["--root", str(repo), "--out", str(o1)]) == 0
    assert gcf.main(["--root", str(repo), "--out", str(o2)]) == 0
    for name in ("flows", "functions", "callers", "coverage"):
        assert (o1 / f"{name}.json").read_bytes() == (o2 / f"{name}.json").read_bytes()


def test_packet_contents(repo, tmp_path):
    out = repo / "flow_review"
    gcf.main(["--root", str(repo), "--out", str(out)])
    p = pfr.Pack(repo, out)
    fid = next(f["id"] for f in p.flows if "core.engine:Engine.process_bar" in f["functions"])
    txt = p.render_flow(fid)
    assert "SPEC: UNKNOWN" in txt and "DOCUMENTATION GAP" in txt
    assert "core.engine:Engine.process_bar" in txt and "helper()" in txt   # code with source
    assert "OUTPUT (table)" in txt and "Need to see" in txt
    # spec cards are picked by module prefix
    (out / "specs").mkdir()
    (out / "specs" / "a.yaml").write_text(
        "- match: core\n  authority: unit-test\n  spec:\n    - process_bar must call helper first\n", encoding="utf-8")
    txt2 = pfr.Pack(repo, out).render_flow(fid)
    assert "process_bar must call helper first" in txt2 and "SPEC: UNKNOWN" not in txt2
    assert "Do not add new issues" in pfr.Pack(repo, out).render_crosscheck(fid, "| 1 | x |")


def test_trivial_only_flow_not_reviewable(repo):
    (repo / "src" / "core" / "tiny.py").write_text("def one():\n    return 1\n", encoding="utf-8")
    out = repo / "flow_review"
    gcf.main(["--root", str(repo), "--out", str(out)])
    p = pfr.Pack(repo, out)
    tiny = next(f for f in p.flows if f["functions"] == ["core.tiny:one"])
    assert not p.reviewable(tiny)
    assert json.loads((out / "coverage.json").read_text())["A"]["skip_trivial"] >= 1
