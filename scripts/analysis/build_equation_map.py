"""Build the joined equation map (user design 2026-11-02).

One chain, each layer's inputs are the previous layer's outputs:

    candles -> FM features -> feature states -> CRT state -> strategy signal
            -> trade plan + account -> exit walk -> goal (net money, active account)

Read-only. Every equation is taken from its own source of truth on each run, so the map
cannot drift from the code:

* FM formulas            configs/formulas/market_ontology.yaml (FM-* nodes)
* feature states, CRT    configs/formulas/market_crt_states.yaml
* walk cards             docs/architecture/execution_state_equation.md section 12
* strategy equations     src/strategies/s*.py compute() (AST: conditions, assignments,
                         feature reads, config reads) + the thresholds each strategy holds
* account / exit         core.position_sizing (active account), execution.primitives.multi_tp_walk,
                         research.gpu.exit_parity

Also reports the joins (which strategy condition uses the same FM as a CRT state rule) and
the gaps (a read with no registered FM id, an FM input that is not itself an FM or a candle
field). Writes JSON only; no economic claim, no authority.

Usage:
    python scripts/analysis/build_equation_map.py [--out results/equation_map/equation_map.json]
    python scripts/analysis/build_equation_map.py --publish          # HtmlArtifacts/equation_map.html
    python scripts/analysis/build_equation_map.py --check-published  # exit 1 if that page is stale

The published page drops the build time and the local GPU status so it is reproducible; it links
each FM row to its definition in HtmlArtifacts/fm_schema_names_aliases_formulas.html.
"""
from __future__ import annotations

import argparse
import ast
import inspect
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
for _p in (REPO / "src", REPO):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

ONTOLOGY = REPO / "configs" / "formulas" / "market_ontology.yaml"
CRT_STATES = REPO / "configs" / "formulas" / "market_crt_states.yaml"
CARDS_DOC = REPO / "docs" / "architecture" / "execution_state_equation.md"
STRATEGY_DIR = REPO / "src" / "strategies"
CANDLE_FIELDS = ("open", "high", "low", "close", "volume", "timestamp")
#: Names a strategy's compute() uses for the features mapping / candle / config.
_FEATURE_HOLDERS = {"features", "feat", "candle"}
_FEATURE_GETTERS = {"f", "_x", "_f", "_feature"}
_KEEP_ASSIGN_MAX = 220


def _rel(path: Path) -> str:
    return path.resolve().relative_to(REPO).as_posix()


def _citation(obj) -> str:
    """``path:line · Name`` for a function or class."""
    lines = inspect.getsourcelines(obj)[1]
    return f"{_rel(Path(inspect.getsourcefile(obj)))}:{lines} · {obj.__qualname__}"


# ── layer 1: FM features ──────────────────────────────────────────────────────

_TEMPLATE_KINDS = re.compile(r"\bFor kind in \{([^}]*)\}")
_TEMPLATE_SUFFIX = re.compile(r"\{kind\}(_\w+)")
_ID_SHAPE = re.compile(r"[A-Z]{2,4}-\d{3}")


def _templated_names(formula) -> list[str]:
    """Column names a templated formula produces: `For kind in {a, b}: {kind}_x ...` -> a_x, b_x."""
    if not isinstance(formula, str):
        return []
    m = _TEMPLATE_KINDS.search(formula)
    if not m:
        return []
    kinds = [k.strip() for k in m.group(1).split(",") if k.strip()]
    return [f"{k}{s}" for k in kinds for s in sorted(set(_TEMPLATE_SUFFIX.findall(formula)))]


def declared_ids(ontology) -> set[str]:
    """Every id the ontology declares with an `id:` key (FM-*, SP-*, ...), at any depth."""
    out: set[str] = set()
    stack = [ontology]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if isinstance(node.get("id"), str) and _ID_SHAPE.fullmatch(node["id"]):
                out.add(node["id"])
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return out


def fm_layer(ontology: dict, canonical: list[str]) -> tuple[list[dict], dict[str, str]]:
    """Every FM-* node, and an index name/alias/vector_key -> FM id."""
    nodes: list[dict] = []
    index: dict[str, str] = {}

    def visit(section: str, key, node) -> None:
        if isinstance(node, dict):
            fid = node.get("id")
            # Only named entries are FM nodes; an id inside a list (e.g. `distinct_from: [{id: FM-011}]`)
            # is a cross-reference to another entry, not a second definition.
            if isinstance(fid, str) and fid.startswith("FM-") and isinstance(key, str):
                lineage = node.get("lineage") or {}
                vector_key = lineage.get("vector_key") if isinstance(lineage, dict) else None
                name = key if isinstance(key, str) else (node.get("name") or fid)
                slot_name = vector_key if vector_key in canonical else (name if name in canonical else None)
                nodes.append({
                    "id": fid, "name": name, "section": section,
                    "formula": node.get("formula") or node.get("expression"),
                    "depends_on": list(node.get("depends_on") or []),
                    "lifecycle": node.get("lifecycle"), "active": node.get("active"),
                    "impl": node.get("impl"), "config_keys": list(node.get("config_keys") or []),
                    "vector_slot": canonical.index(slot_name) if slot_name else None,
                    "vector_key": slot_name,
                })
                # The id itself is a valid reference (many `depends_on` lists name inputs by id), as are
                # the per-kind columns of a templated formula ("For kind in {a, b}: {kind}_zone_side ...").
                for alias in [name, vector_key, fid, *(node.get("aliases") or []),
                              *_templated_names(node.get("formula"))]:
                    if isinstance(alias, str):
                        index.setdefault(alias, fid)
            for k, v in node.items():
                visit(section, k, v)
        elif isinstance(node, list):
            for v in node:
                visit(section, None, v)

    for section, body in ontology.items():
        visit(section, None, body)
    return nodes, index


# ── layers 2-3: feature states and CRT states ─────────────────────────────────

def crt_layer(contract: dict, fm_index: dict[str, str]) -> dict:
    feature_states = []
    for name, body in (contract.get("feature_states") or {}).items():
        labels = body if isinstance(body, list) else (body.get("states") if isinstance(body, dict) else body)
        feature_states.append({"name": name, "fm_id": fm_index.get(name), "states": labels,
                               "detail": body if isinstance(body, dict) else None})
    states = []
    raw = contract.get("states") or {}
    items = raw.items() if isinstance(raw, dict) else [(s.get("name"), s) for s in raw]
    for name, body in items:
        when = (body or {}).get("when") if isinstance(body, dict) else None
        inputs = sorted(when) if isinstance(when, dict) else []
        states.append({"name": name, "when": when, "inputs": inputs,
                       "input_fm_ids": {i: fm_index.get(i) for i in inputs}})
    return {"feature_states": feature_states, "states": states,
            "valid_transitions": contract.get("valid_transitions"),
            "thresholds": contract.get("thresholds"), "threshold_refs": contract.get("threshold_refs")}


# ── walk cards ────────────────────────────────────────────────────────────────

def walk_cards(doc: Path) -> list[dict]:
    text = doc.read_text(encoding="utf-8").splitlines()
    cards, current = [], None
    for n, line in enumerate(text, start=1):
        m = re.match(r"^### (Card \d+) — (.+)$", line)
        if m:
            current = {"card": m.group(1), "title": m.group(2).strip(), "line": n, "body": []}
            cards.append(current)
        elif line.startswith("#") and current is not None:
            current = None
        elif current is not None and line.strip():
            current["body"].append(line.rstrip())
    for card in cards:
        card["body"] = "\n".join(card["body"])
        card["citation"] = f"{_rel(doc)}:{card['line']}"
    return cards


# ── layer 4: strategy equations (from source) ─────────────────────────────────

def _const_str(node) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _reads(node: ast.AST) -> tuple[set[str], set[str]]:
    """(feature keys, config keys) read anywhere under ``node``."""
    feats, cfgs = set(), set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Subscript) and isinstance(sub.value, ast.Name):
            key = _const_str(sub.slice)
            if key and sub.value.id in _FEATURE_HOLDERS:
                feats.add(key)
            elif key and sub.value.id == "cfg":
                cfgs.add(key)
        elif isinstance(sub, ast.Call):
            func = sub.func
            name = func.id if isinstance(func, ast.Name) else (func.attr if isinstance(func, ast.Attribute) else None)
            holder = func.value.id if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) else None
            strs = [s for s in (_const_str(a) for a in sub.args) if s]
            if name in _FEATURE_GETTERS or (name == "get" and holder in _FEATURE_HOLDERS):
                feats.update(strs[:1])
            elif name == "get" and holder == "cfg":
                cfgs.update(strs[:1])
    return feats, cfgs


def _methods(cls_node: ast.ClassDef) -> dict[str, ast.FunctionDef]:
    return {n.name: n for n in cls_node.body if isinstance(n, ast.FunctionDef)}


def _function_pool(cls) -> tuple[dict[str, ast.FunctionDef], set[str]]:
    """Methods along the strategy's MRO (subclass wins) plus the module functions it can call.

    Returns (pool, own) where ``own`` names the strategy class's own methods.
    """
    import types

    pool: dict[str, ast.FunctionDef] = {}
    own: set[str] = set()
    for base in reversed(cls.__mro__):
        if not base.__module__.startswith("strategies"):
            continue
        tree = ast.parse(Path(inspect.getsourcefile(base)).read_text(encoding="utf-8"))
        node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == base.__name__)
        pool.update(_methods(node))
        if base is cls:
            own = set(_methods(node))
    for name, obj in vars(sys.modules[cls.__module__]).items():
        if (isinstance(obj, types.FunctionType) and obj.__module__.startswith("strategies")
                and name not in pool):
            fn = ast.parse(inspect.getsource(obj).lstrip()).body[0]
            if isinstance(fn, ast.FunctionDef):
                pool[name] = fn
    return pool, own


def _called_helpers(start: str, pool: dict, own: set[str]) -> list[str]:
    """``compute`` plus the helpers it calls (transitively). An inherited or module helper is
    kept only when it reads features, so sizing/bookkeeping helpers do not crowd the signal."""
    seen, todo = [], [start]
    while todo:
        name = todo.pop()
        if name in seen or name not in pool:
            continue
        if name != start and name not in own and not _reads(pool[name])[0]:
            continue
        seen.append(name)
        for sub in ast.walk(pool[name]):
            if not isinstance(sub, ast.Call):
                continue
            if isinstance(sub.func, ast.Attribute) and isinstance(sub.func.value, ast.Name):
                todo.append(sub.func.attr)
            elif isinstance(sub.func, ast.Name):
                todo.append(sub.func.id)
    return seen


def strategy_layer(fm_index: dict[str, str], canonical: list[str], crt: dict) -> list[dict]:
    from strategies.strategy_orchestrator import _STRATEGY_CLASSES

    crt_inputs = {}
    for st in crt["states"]:
        for i in st["inputs"]:
            crt_inputs.setdefault(i, []).append(st["name"])
    out = []
    for sid, cls in _STRATEGY_CLASSES.items():
        path = Path(inspect.getsourcefile(cls))
        source = path.read_text(encoding="utf-8")
        cls_node = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == cls.__name__)
        methods = _methods(cls_node)
        pool, own = _function_pool(cls)
        used = _called_helpers("compute", pool, own) if "compute" in methods else []
        conditions, assignments, feats, cfgs = [], [], set(), set()
        for name in used:
            fn = pool[name]
            f, c = _reads(fn)
            feats |= f
            cfgs |= c
            for sub in ast.walk(fn):
                if isinstance(sub, (ast.If, ast.While, ast.IfExp)):
                    conditions.append({"method": name, "line": sub.lineno, "expr": ast.unparse(sub.test)})
                elif isinstance(sub, ast.Assign) and not isinstance(sub.value, ast.Constant):
                    expr = f"{', '.join(ast.unparse(t) for t in sub.targets)} = {ast.unparse(sub.value)}"
                    if len(expr) <= _KEEP_ASSIGN_MAX:
                        assignments.append({"method": name, "line": sub.lineno, "expr": expr})
        # thresholds the strategy actually holds (instantiated, so the real config path is used)
        held, held_error = {}, None
        try:
            inst = cls("XAUUSD", "M15")
            # S1-S10 carry BaseStrategy's capital-management dict as `_cfg` next to their own
            # `_cfg_sN`; taking the first `_cfg*` dict read the wrong one (every threshold None).
            # Pick the dict that holds the most of the keys this strategy actually reads.
            pools = [v for k, v in vars(inst).items() if k.startswith("_cfg") and isinstance(v, dict)]
            pools += [getattr(cls, k) for k in dir(cls)
                      if k.startswith("_cfg") and isinstance(getattr(cls, k, None), dict)]
            cfg = max(pools, key=lambda p: sum(k in p for k in cfgs), default=None)
            held = {k: cfg.get(k) for k in sorted(cfgs)} if isinstance(cfg, dict) else {}
        except Exception as exc:  # reported in the map, never silently dropped
            held_error = f"{type(exc).__name__}: {exc}"
        inputs = []
        for key in sorted(feats):
            fid = fm_index.get(key)
            inputs.append({"name": key, "fm_id": fid,
                           "vector_slot": canonical.index(key) if key in canonical else None,
                           "candle_field": key in CANDLE_FIELDS,
                           "crt_states_using_it": crt_inputs.get(key, []),
                           "status": "FM" if fid else ("CANDLE" if key in CANDLE_FIELDS else
                                                       ("VECTOR_ONLY" if key in canonical else "UNREGISTERED"))})
        doc = (ast.get_docstring(cls_node) or "").strip().splitlines()
        out.append({
            "id": sid, "class": cls.__name__, "summary": doc[0] if doc else "",
            "citation": f"{_rel(path)}:{methods['compute'].lineno if 'compute' in methods else cls_node.lineno} · {cls.__name__}.compute",
            "methods": used, "inputs": inputs, "config": held, "config_error": held_error,
            "conditions": conditions, "assignments": assignments,
            "uses_crt_engine": bool(re.search(r"crt_engine|CRTState|process_candle", source)),
        })
    return out


# ── layers 5-7: account, exit, goal ───────────────────────────────────────────

def account_layer() -> dict:
    from config_layer.production_config import get_active_version, get_prod_section
    from core import position_sizing as ps
    from core.ultron_risk_gate import UltronRiskGate

    cm = get_prod_section("capital_management")
    gate = get_prod_section("ultron_risk_gate")
    rules = ps.AccountRules.from_capital_management(cm, consumer="equation_map")
    policy = ps.NetTargetPolicy.from_capital_management(cm, consumer="equation_map")
    fx = float(cm["usd_to_inr_rate"])
    eq = [
        ("K", "accounts[active].total_capital_inr", rules.capital_inr),
        ("I", "per_trade_investment_pct · K", rules.investment_inr),
        ("SL_max", "max_sl_fraction_of_trade · I  (all-in: stop distance + stop round-trip cost)", rules.max_sl_inr),
        ("lots", "floor_to_lot_step(SL_max / ((|entry − sl| + c_stop) · contract_size · usd_to_inr))", None),
        ("net_min", "min_net_target_fraction_of_trade · I  (after round-trip cost and tax)",
         None if policy is None else policy.min_net_target_inr(rules.capital_inr)),
        ("admit", "(TP2 − entry)·lots·contract·fx − cost − tax(31.2% of a gain) ≥ net_min", None),
        ("day_stop_pct", "trades stop when daily loss % ≥ this", rules.gate_limit("max_daily_loss_pct", gate)),
        ("open_risk_pct", "open risk % + SL_max/K % ≤ this", rules.gate_limit("max_portfolio_risk_pct", gate)),
    ]
    percent = {"day_stop_pct", "open_risk_pct"}
    return {
        "active_version": get_active_version(), "active_account": rules.account_id,
        "usd_to_inr_rate": fx,
        "equations": [{"symbol": s, "equation": e,
                       "value_pct": v if s in percent else None,
                       "value_inr": None if s in percent else v,
                       "value_usd": None if (v is None or s in percent) else round(v / fx, 2)}
                      for s, e, v in eq],
        "tax_rate_on_profit": None if policy is None else policy.tax_rate_on_profit,
        "citations": [_citation(ps.AccountRules), _citation(ps.size_trade_lots),
                      _citation(ps.stop_round_trip_cost_per_unit), _citation(ps.evaluate_net_target),
                      _citation(UltronRiskGate.gate_limit)],
    }


def exit_layer() -> dict:
    from config_layer.production_config import get_prod_section
    from research.gpu import exit_parity
    from execution.primitives.multi_tp_walk import multi_tp_walk

    planner = get_prod_section("execution_planner")
    return {
        "policy": "TP2 is the only target (partial_tp_breakeven_enabled="
                  f"{planner.get('partial_tp_breakeven_enabled')}); intrabar stop wins ties; "
                  "structural exit when the close crosses the displacement origin; timeout.",
        "cpu_reference": _citation(multi_tp_walk),
        "array_kernel": _citation(exit_parity.walk_cases),
        "backend_status": exit_parity.backend_status(),
        "gpu_route": "Kaggle Tesla T4 via D:/kagglemcpserver (HTTP service); local NumPy is the reference "
                     "(precedent: docs/analysis/xauusd-history-kaggle-gpu-2026-10-27.md).",
    }


# ── joins and gaps ────────────────────────────────────────────────────────────

def joins_and_gaps(fm: list[dict], fm_index: dict, crt: dict, strategies: list[dict],
                   known_ids: set[str] | None = None, base_inputs: set[str] | None = None) -> dict:
    fm_names = set(fm_index)
    known_ids = known_ids or set()
    # `base_inputs` is the ontology's own list of declared leaves of the dependency DAG (OHLCV plus
    # event-bound candle references such as disp_open / retest_close, bar counters, trade-bracket
    # prices). The registry's validators already treat it as known; so must the gap check.
    base_inputs = base_inputs or set()
    gaps, seen_fm = [], set()
    for node in fm:
        if node["id"] in seen_fm:          # an FM listed in two ontology sections
            continue
        seen_fm.add(node["id"])
        for dep in node["depends_on"]:
            if dep in fm_names or dep in CANDLE_FIELDS or dep in known_ids or dep in base_inputs:
                continue
            gap = (f"references id {dep}, which no registry entry declares" if _ID_SHAPE.fullmatch(dep)
                   else "depends_on is neither an FM name/alias nor a candle field")
            gaps.append({"layer": "FM", "where": node["id"], "item": dep, "gap": gap})
    for fs in crt["feature_states"]:
        if not fs["fm_id"]:
            gaps.append({"layer": "FEATURE_STATE", "where": fs["name"], "item": fs["name"],
                         "gap": "feature state has no FM id"})
    for s in strategies:
        for i in s["inputs"]:
            if i["status"] in ("UNREGISTERED", "VECTOR_ONLY"):
                gaps.append({"layer": "STRATEGY", "where": s["id"], "item": i["name"],
                             "gap": "read is not a registered FM" + (" (vector slot only)" if i["status"] == "VECTOR_ONLY" else "")})
        if s["config_error"]:
            gaps.append({"layer": "STRATEGY", "where": s["id"], "item": "config",
                         "gap": f"thresholds unreadable: {s['config_error']}"})
    alignment = []
    for s in strategies:
        shared = [i for i in s["inputs"] if i["crt_states_using_it"]]
        alignment.append({"strategy": s["id"], "uses_crt_engine": s["uses_crt_engine"],
                          "shared_with_crt": [{"input": i["name"], "fm_id": i["fm_id"],
                                               "crt_states": i["crt_states_using_it"]} for i in shared]})
    edges = []
    for node in fm:
        edges += [{"from": fm_index.get(d, d), "to": node["id"], "kind": "fm_depends_on"} for d in node["depends_on"]]
    for st in crt["states"]:
        edges += [{"from": fid or name, "to": f"CRT:{st['name']}", "kind": "crt_predicate"}
                  for name, fid in st["input_fm_ids"].items()]
    for s in strategies:
        edges += [{"from": i["fm_id"] or i["name"], "to": s["id"], "kind": "strategy_input"} for i in s["inputs"]]
        edges.append({"from": s["id"], "to": "ACCOUNT", "kind": "trade_plan"})
    edges.append({"from": "ACCOUNT", "to": "EXIT", "kind": "booked_trade"})
    return {"gaps": gaps, "crt_alignment": alignment, "edges": edges}


def event_bound_layer(ontology: dict, fm: list[dict]) -> tuple[dict, list[dict]]:
    """The ontology's `event_bound_inputs` bindings, plus the CRT-state -> FM edge each one creates.

    A bound input is a value the CRT engine records at an event, so an FM that reads it depends on CRT
    state: the REVERSE of the declared chain (candle -> feature -> CRT state). The edge is drawn here
    rather than left implicit. `via` names the input; a bar-scoped binding (no CRT state) hangs off
    the engine's per-bar tick instead.
    """
    bound = {k: dict(v) for k, v in (ontology.get("event_bound_inputs") or {}).items()}
    readers: dict[str, list[str]] = {k: [] for k in bound}
    for node in fm:
        for dep in node["depends_on"]:
            if dep in readers and node["id"] not in readers[dep]:
                readers[dep].append(node["id"])
    edges = []
    for name, spec in sorted(bound.items()):
        spec["read_by_fm"] = sorted(readers[name])
        state = spec["event"]["state"]
        src = f"CRT:{state}" if state else "CRT:process_candle"
        edges += [{"from": src, "to": fid, "kind": "event_bound_input", "via": name}
                  for fid in spec["read_by_fm"]]
    return bound, edges


def build() -> dict:
    import yaml
    from features.feature_schema import CANONICAL_FEATURES

    canonical = list(CANONICAL_FEATURES)
    ontology = yaml.safe_load(ONTOLOGY.read_text(encoding="utf-8"))
    fm, fm_index = fm_layer(ontology, canonical)
    crt = crt_layer(yaml.safe_load(CRT_STATES.read_text(encoding="utf-8")), fm_index)
    strategies = strategy_layer(fm_index, canonical, crt)
    result = {
        "built_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "chain": ["candles", "fm_features", "feature_states", "crt_state", "strategy_signal",
                  "trade_plan_account", "exit_walk", "goal"],
        "sources": {"ontology": _rel(ONTOLOGY), "crt_states": _rel(CRT_STATES),
                    "walk_cards": _rel(CARDS_DOC), "strategies": _rel(STRATEGY_DIR)},
        "canonical_vector": canonical,
        "fm": fm,
        "crt": crt,
        "walk_cards": walk_cards(CARDS_DOC),
        "strategies": strategies,
        "account": account_layer(),
        "exit": exit_layer(),
    }
    result.update(joins_and_gaps(fm, fm_index, crt, strategies, known_ids=declared_ids(ontology),
                                 base_inputs=set(ontology.get("base_inputs") or ())))
    result["event_bound"], bound_edges = event_bound_layer(ontology, fm)
    result["edges"] += bound_edges
    result["counts"] = {
        "fm": len(fm), "fm_with_formula": sum(1 for n in fm if n["formula"]),
        "vector_slots": len(canonical),
        "vector_slots_with_fm": len({n["vector_slot"] for n in fm if n["vector_slot"] is not None}),
        "feature_states": len(crt["feature_states"]), "crt_states": len(crt["states"]),
        "walk_cards": len(result["walk_cards"]), "strategies": len(strategies),
        "gaps": len(result["gaps"]), "edges": len(result["edges"]),
    }
    return result


TEMPLATE = REPO / "tools" / "equation_map" / "template.html"


def render_html(result: dict) -> str:
    """The equation map page: the template with this run's JSON embedded (no network fetch)."""
    payload = json.dumps(result, default=str).replace("</", "<\\/")
    return TEMPLATE.read_text(encoding="utf-8").replace("__EQUATION_MAP_JSON__", payload)


#: The tracked, linkable copy of the page (research pages link here; results/ is gitignored).
PUBLISHED_PAGE = REPO / "HtmlArtifacts" / "equation_map.html"
_NAV_RE = re.compile(r"<!-- research-nav:start -->.*?<!-- research-nav:end -->", re.S)


def publishable(result: dict) -> dict:
    """The result without machine/time-specific fields, so the published page is reproducible."""
    out = json.loads(json.dumps(result, default=str))
    out["built_at_utc"] = None
    out["exit"]["backend_status"] = None
    out["published"] = True
    return out


def render_published(result: dict, page: Path = PUBLISHED_PAGE) -> str:
    """Published page: deterministic content, plus the shared research-nav strip carried over verbatim."""
    html = render_html(publishable(result))
    nav = ""
    if page.exists():
        m = _NAV_RE.search(page.read_text(encoding="utf-8", errors="replace"))
        nav = m.group(0) if m else ""
    head = ("<!-- GENERATED by scripts/analysis/build_equation_map.py --publish; edit the sources, "
            "not this file -->\n")
    return head + html.replace('<div class="wrap">', f'{nav}\n<div class="wrap">', 1)


def published_is_current(result: dict, page: Path = PUBLISHED_PAGE) -> bool:
    if not page.exists():
        return False
    norm = lambda s: s.replace("\r\n", "\n")  # noqa: E731 - autocrlf checkouts
    return norm(page.read_text(encoding="utf-8")) == norm(render_published(result, page))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(REPO / "results" / "equation_map" / "equation_map.json"))
    ap.add_argument("--html", default=None, help="also write the page (default: next to --out)")
    pub = ap.add_mutually_exclusive_group()
    pub.add_argument("--publish", action="store_true",
                     help=f"write only the tracked page {_rel(PUBLISHED_PAGE)} (no timestamp, no local GPU status)")
    pub.add_argument("--check-published", action="store_true",
                     help=f"exit 1 if {_rel(PUBLISHED_PAGE)} differs from what the sources give now")
    args = ap.parse_args(argv)
    result = build()
    if args.check_published:
        ok = published_is_current(result)
        print("OK" if ok else f"STALE {_rel(PUBLISHED_PAGE)}; run --publish")
        return 0 if ok else 1
    if args.publish:
        text = render_published(result)
        PUBLISHED_PAGE.write_text(text, encoding="utf-8", newline="\n")
        print(json.dumps(result["counts"]))
        print(f"wrote {_rel(PUBLISHED_PAGE)}")
        return 0
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    html = Path(args.html) if args.html else out.with_suffix(".html")
    html.write_text(render_html(result), encoding="utf-8")
    print(json.dumps(result["counts"]))
    print(f"wrote {out} and {html}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
