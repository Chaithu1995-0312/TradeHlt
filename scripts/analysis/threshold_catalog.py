#!/usr/bin/env python3
"""AST catalog of inline numeric literals in the decision-chain modules.

behavior_census.py classifies named constants, so it reports crt_engine_v2 as
CONFIG_DRIVEN while `_derive_trade_intent` still compares against inline
0.3 / 0.7 / 5 / 0.6. This catalog is that missing instrument.

STORY-85.3 / EPIC-85 L-C. Read-only on src/. Does not edit production config
or the ontology. Grants no G001.

Identity
    fingerprint = repo-relative file + enclosing qualname + AST context
                  (parent type, operator, operand position) + literal value
                  + ordinal among identical tuples in that function.
    threshold_id = "TH-" + first 10 hex of sha256(fingerprint).
    name = "<module>.<qualname>.<ast_kind>.<value>".
    file:line is recorded as data and is not part of the id.

search_range is always null and range_status is UNDECLARED. tunable is the
CLAUDE.md §6.5 class and is independent of search_range.

Ratchet: a fingerprint that is not in the frozen pin fails. A pin fingerprint
that the scan no longer emits is reported and does not fail.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_ROOT = Path(__file__).resolve().parents[2]
_SRC = _ROOT / "src"
_PIN = Path(__file__).with_name("threshold_catalog.pin.json")
_UNIT_REGISTRY = _ROOT / "docs" / "governance" / "config_unit_registry.json"
_REACHABILITY = Path(__file__).with_name("config_reachability.py")
_ONTOLOGY = _ROOT / "configs" / "formulas" / "market_ontology.yaml"
_OPS_FILE = _ROOT / "src" / "config_layer" / "crt_transition_ops.py"
_DESIGN = _ROOT / "docs" / "research" / "semantic_decision_chain_design.md"

SCHEMA = "threshold_catalog.v2"
PIN_SCHEMA = "threshold_catalog.pin.v2"
RANGE_STATUS = "UNDECLARED"
RANGE_REASON = "no range declared in source or config"
_RELATION_ABS = 1e-12

DECISION_CHAIN_MODULES: tuple[str, ...] = (
    "src/config_layer/crt_engine_v2.py",
    "src/config_layer/crt_constructor.py",
    "src/config_layer/crt_transition_ops.py",
    "src/config_layer/retest_geometry.py",
    "src/config_layer/expansion_geometry.py",
    "src/config_layer/reset_geometry.py",
    "src/core/position_sizing.py",
    "src/core/ultron_risk_gate.py",
    "src/core/gate_intelligence.py",
    "src/config_layer/execution_planner.py",
    "src/runtime/backtest_v2.py",
    "src/runtime/live_engine_hook.py",
)

_UNIT_CONVERSION_VALUES = {24, 60, 100, 1000, 3600, 86400, 1_000_000}
_STRUCTURAL_CALLS = {
    "range", "enumerate", "len", "print", "int", "float", "bool", "str",
    "round", "abs", "hash", "id", "hex", "format", "zfill",
}
_PERIOD_NAME_TOKENS = ("period", "window", "span", "lookback", "maxlen", "max_len")
_SIGN_NAMES = {"sign", "direction", "pnl_direction"}


def _posix(rel: str) -> str:
    return rel.replace("\\", "/")


def _value_token(value: Any) -> str:
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        # 5.0 from a float literal stays distinguishable from int 5 via repr.
        return repr(value)
    return repr(value)


def _unwrap_literal(node: Optional[ast.AST]) -> Optional[tuple[Any, ast.AST]]:
    """Return (signed value, constant node) for a numeric literal, including -N."""
    if node is None:
        return None
    if (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, (ast.UAdd, ast.USub))
        and isinstance(node.operand, ast.Constant)
        and isinstance(node.operand.value, (int, float))
        and not isinstance(node.operand.value, bool)
    ):
        value = node.operand.value
        if isinstance(node.op, ast.USub):
            value = -value
        return value, node.operand
    if (
        isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    ):
        return node.value, node
    return None


def _qualname(class_stack: list[str], func_stack: list[str]) -> str:
    parts = class_stack + func_stack
    return ".".join(parts) if parts else "<module>"


def _expr_names(node: Optional[ast.AST]) -> list[str]:
    if node is None:
        return []
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Attribute):
        return [node.attr]
    if isinstance(node, ast.Subscript):
        return _expr_names(node.value)
    if isinstance(node, ast.Call):
        return _expr_names(node.func)
    if isinstance(node, ast.UnaryOp):
        return _expr_names(node.operand)
    if isinstance(node, (ast.BinOp, ast.BoolOp, ast.Compare)):
        names: list[str] = []
        if isinstance(node, ast.BinOp):
            names.extend(_expr_names(node.left))
            names.extend(_expr_names(node.right))
        elif isinstance(node, ast.Compare):
            names.extend(_expr_names(node.left))
            for item in node.comparators:
                names.extend(_expr_names(item))
        return names
    return []


def _call_func_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


def _string_const(node: Optional[ast.AST]) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _find_dict(node: ast.AST) -> Optional[ast.Dict]:
    if isinstance(node, ast.Dict):
        return node
    if isinstance(node, ast.Call):
        for arg in node.args:
            found = _find_dict(arg)
            if found is not None:
                return found
    return None


class _FunctionIndex(ast.NodeVisitor):
    """Config-key names read inside each function, plus assign targets."""

    def __init__(self) -> None:
        self.class_stack: list[str] = []
        self.func_stack: list[str] = []
        self.keys: dict[str, set[str]] = {}

    def _fn(self) -> str:
        return _qualname(self.class_stack, self.func_stack)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.class_stack.append(node.name)
        self.generic_visit(node)
        self.class_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.func_stack.append(node.name)
        self.generic_visit(node)
        self.func_stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr and not node.attr.startswith("_"):
            self.keys.setdefault(self._fn(), set()).add(node.attr)
        self.generic_visit(node)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        key = _string_const(node.slice)
        if key:
            self.keys.setdefault(self._fn(), set()).add(key)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = _call_func_name(node)
        if name in {"_require", "_require_cfg", "_require_bt_cfg", "_cfg_require", "get"}:
            if len(node.args) >= 2:
                key = _string_const(node.args[1])
                if key:
                    self.keys.setdefault(self._fn(), set()).add(key)
            for kw in node.keywords:
                key = _string_const(kw.value)
                if key and kw.arg in {None, "key"}:
                    self.keys.setdefault(self._fn(), set()).add(key)
        self.generic_visit(node)


class _LiteralCollector(ast.NodeVisitor):
    def __init__(self, source: str, rel: str) -> None:
        self.source = source
        self.rel = rel
        self.class_stack: list[str] = []
        self.func_stack: list[str] = []
        self.hits: list[dict[str, Any]] = []
        self._current_call: list[str] = []

    def _fn(self) -> str:
        return _qualname(self.class_stack, self.func_stack)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.class_stack.append(node.name)
        self.generic_visit(node)
        self.class_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.func_stack.append(node.name)
        self.generic_visit(node)
        self.func_stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def _record(
        self,
        value: Any,
        const_node: ast.AST,
        *,
        kind: str,
        parent_type: str,
        operator: str,
        operand_pos: str,
        compared: Iterable[str] = (),
        targets: Iterable[str] = (),
        display: Optional[ast.AST] = None,
    ) -> None:
        shown = display or const_node
        text = ast.get_source_segment(self.source, shown) or _value_token(value)
        self.hits.append(
            {
                "file": self.rel,
                "lineno": getattr(const_node, "lineno", 0),
                "col": getattr(const_node, "col_offset", 0),
                "kind": kind,
                "value": value,
                "source_text": text.strip(),
                "function": self._fn(),
                "parent_type": parent_type,
                "operator": operator,
                "operand_pos": operand_pos,
                "compared": list(compared),
                "targets": list(targets),
                "call_name": self._current_call[-1] if self._current_call else "",
            }
        )

    def _record_if_literal(
        self,
        node: Optional[ast.AST],
        *,
        kind: str,
        parent_type: str,
        operator: str,
        operand_pos: str,
        compared: Iterable[str] = (),
        targets: Iterable[str] = (),
    ) -> None:
        parsed = _unwrap_literal(node)
        if parsed is None or node is None:
            return
        value, const_node = parsed
        self._record(
            value,
            const_node,
            kind=kind,
            parent_type=parent_type,
            operator=operator,
            operand_pos=operand_pos,
            compared=compared,
            targets=targets,
            display=node,
        )

    def visit_Compare(self, node: ast.Compare) -> None:
        names = _expr_names(node.left)
        for item in node.comparators:
            names.extend(_expr_names(item))
        op_names = [type(op).__name__ for op in node.ops]
        self._record_if_literal(
            node.left,
            kind="compare",
            parent_type="Compare",
            operator=",".join(op_names),
            operand_pos="left",
            compared=names,
        )
        for index, item in enumerate(node.comparators):
            self._record_if_literal(
                item,
                kind="compare",
                parent_type="Compare",
                operator=op_names[index],
                operand_pos=f"comparator[{index}]",
                compared=names,
            )
        self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp) -> None:
        names = _expr_names(node.left) + _expr_names(node.right)
        operator = type(node.op).__name__
        self._record_if_literal(
            node.left, kind="arithmetic", parent_type="BinOp",
            operator=operator, operand_pos="left", compared=names,
        )
        self._record_if_literal(
            node.right, kind="arithmetic", parent_type="BinOp",
            operator=operator, operand_pos="right", compared=names,
        )
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        self._record_if_literal(
            node.value,
            kind="arithmetic",
            parent_type="AugAssign",
            operator=type(node.op).__name__,
            operand_pos="value",
            compared=_expr_names(node.target),
            targets=_expr_names(node.target),
        )
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        targets: list[str] = []
        for target in node.targets:
            targets.extend(_expr_names(target))
        self._record_if_literal(
            node.value,
            kind="assign",
            parent_type="Assign",
            operator="Assign",
            operand_pos="value",
            targets=targets,
        )
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value is not None:
            self._record_if_literal(
                node.value,
                kind="assign",
                parent_type="AnnAssign",
                operator="AnnAssign",
                operand_pos="value",
                targets=_expr_names(node.target),
            )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = _call_func_name(node)
        self._current_call.append(name)
        for index, arg in enumerate(node.args):
            self._record_if_literal(
                arg,
                kind="call_arg",
                parent_type="Call",
                operator=name or "Call",
                operand_pos=f"arg[{index}]",
            )
        for kw in node.keywords:
            pos = "arg[*]" if kw.arg is None else f"kw:{kw.arg}"
            self._record_if_literal(
                kw.value,
                kind="call_arg",
                parent_type="Call",
                operator=name or "Call",
                operand_pos=pos,
            )
        self.generic_visit(node)
        self._current_call.pop()

    def visit_Subscript(self, node: ast.Subscript) -> None:
        slice_node = node.slice
        if isinstance(slice_node, ast.Slice):
            for pos, part in (
                ("lower", slice_node.lower),
                ("upper", slice_node.upper),
                ("step", slice_node.step),
            ):
                self._record_if_literal(
                    part,
                    kind="index",
                    parent_type="Subscript",
                    operator="Slice",
                    operand_pos=pos,
                )
        else:
            self._record_if_literal(
                slice_node,
                kind="index",
                parent_type="Subscript",
                operator="Index",
                operand_pos="slice",
            )
        self.generic_visit(node)


def assign_ordinals(hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ordinal is source order among identical context tuples in one function."""
    ordered = sorted(
        hits,
        key=lambda hit: (hit["file"], hit["function"], hit["lineno"], hit["col"], hit["operand_pos"]),
    )
    seen: dict[tuple[Any, ...], int] = {}
    for hit in ordered:
        key = (
            hit["file"],
            hit["function"],
            hit["parent_type"],
            hit["operator"],
            hit["operand_pos"],
            _value_token(hit["value"]),
        )
        ordinal = seen.get(key, 0)
        seen[key] = ordinal + 1
        hit["ordinal"] = ordinal
        hit["fingerprint"] = "|".join(
            (
                hit["file"],
                hit["function"],
                hit["parent_type"],
                hit["operator"],
                hit["operand_pos"],
                _value_token(hit["value"]),
                str(ordinal),
            )
        )
    return ordered


def threshold_id_for(fingerprint: str) -> str:
    digest = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:10]
    return f"TH-{digest}"


def human_name(hit: dict[str, Any]) -> str:
    module = Path(hit["file"]).stem
    return f"{module}.{hit['function']}.{hit['kind']}.{_value_token(hit['value'])}"


def classify_tunable(hit: dict[str, Any]) -> tuple[bool, Optional[str]]:
    """§6.5 class. STRUCTURAL -> False + reason. BEHAVIORAL -> True.

    search_range is not derived from this flag.
    """
    value = hit["value"]
    kind = hit["kind"]
    operator = hit["operator"]
    call_name = hit.get("call_name") or ""
    targets = [name.lower() for name in hit.get("targets") or []]

    if kind == "index":
        return False, "index or dimension"
    if kind == "call_arg" and call_name in _STRUCTURAL_CALLS:
        return False, f"argument to {call_name}"
    if kind == "arithmetic" and operator in {"Mult", "Div", "FloorDiv"} and value in _UNIT_CONVERSION_VALUES:
        return False, "unit conversion"
    if kind == "arithmetic" and operator in {"Add", "Sub"} and value in {0, 0.0}:
        return False, "additive identity"
    if kind == "arithmetic" and operator in {"Mult", "Div", "FloorDiv"} and value in {1, 1.0, -1, -1.0}:
        return False, "multiplicative identity"
    if kind == "compare" and value in {0, 0.0, -1, -1.0}:
        return False, "sentinel"
    if kind == "compare" and value in {1, 1.0} and operator in {"Eq", "NotEq"}:
        return False, "sentinel"
    if kind == "assign" and value in {0, 0.0, 1, 1.0, -1, -1.0} and _SIGN_NAMES.intersection(targets):
        return False, "sign sentinel"
    if kind == "assign" and targets:
        blob = " ".join(targets)
        if any(token in blob for token in _PERIOD_NAME_TOKENS):
            if isinstance(value, int) or (isinstance(value, float) and float(value).is_integer()):
                return False, "fixed kernel period"
    return True, None


def _load_unit_registry() -> dict[str, dict[str, str]]:
    if not _UNIT_REGISTRY.is_file():
        return {}
    payload = json.loads(_UNIT_REGISTRY.read_text(encoding="utf-8"))
    out: dict[str, dict[str, str]] = {}
    for row in payload.get("keys", []):
        path = row.get("path")
        if path:
            out[path] = row
    return out


def _flatten_config(cfg: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in cfg.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(value, dict):
            flat.update(_flatten_config(value, path))
        else:
            flat[path] = value
    return flat


def _leaf_index(flat: dict[str, Any]) -> dict[str, list[str]]:
    index: dict[str, list[str]] = {}
    for path in flat:
        leaf = path.rsplit(".", 1)[-1]
        index.setdefault(leaf, []).append(path)
    return index


def load_active_config() -> tuple[str, dict[str, Any], Path]:
    pointer = _ROOT / "configs" / "production" / "ACTIVE_VERSION"
    version = pointer.read_text(encoding="utf-8").strip()
    path = _ROOT / "configs" / "production" / f"{version}.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    return version, payload, path


def cite_json_key(path: Path, key: str) -> Optional[str]:
    needle = f'"{key}"'
    rel = _posix(str(path.relative_to(_ROOT)))
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith(needle + ":") or stripped.startswith(needle + " :"):
            return f"{rel}:{lineno}"
    return None


def find_key_readers(key: str) -> list[dict[str, Any]]:
    """src/ sites where `key` is a string constant or an attribute."""
    hits: list[dict[str, Any]] = []
    for path in sorted(_SRC.rglob("*.py")):
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if key not in source:
            continue
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        rel = _posix(str(path.relative_to(_ROOT)))
        lines = source.splitlines()
        for node in ast.walk(tree):
            kind = None
            if isinstance(node, ast.Constant) and node.value == key and hasattr(node, "lineno"):
                kind = "constant"
            elif isinstance(node, ast.Attribute) and node.attr == key and hasattr(node, "lineno"):
                kind = "attribute"
            if kind is None:
                continue
            text = lines[node.lineno - 1] if node.lineno <= len(lines) else ""
            hits.append(
                {
                    "source": f"{rel}:{node.lineno}",
                    "file": rel,
                    "lineno": node.lineno,
                    "kind": kind,
                    "text": text,
                }
            )
    hits.sort(key=lambda hit: (hit["file"], 0 if hit["kind"] == "constant" else 1, hit["lineno"]))
    return hits


def _prefer_reader(hits: list[dict[str, Any]], prefer_file: str) -> Optional[str]:
    """Prefer the config subscript read in `prefer_file` over a later attribute write."""
    in_file = [hit for hit in hits if hit["file"] == prefer_file]
    pool = in_file or list(hits)
    bracket = [hit for hit in pool if hit["kind"] == "constant" and '["' in hit["text"]]
    constants = [hit for hit in pool if hit["kind"] == "constant"]
    chosen = bracket or constants or pool
    chosen = sorted(chosen, key=lambda hit: hit["lineno"])
    return chosen[0]["source"] if chosen else None


def load_op_index() -> dict[tuple[str, str], str]:
    """Map (repo-relative file, function leaf) to an existing op.* id.

    Ids are the keys of crt_transition_ops.OPS. Nothing is minted.
    """
    if not _OPS_FILE.is_file():
        return {}
    tree = ast.parse(_OPS_FILE.read_text(encoding="utf-8"), filename=str(_OPS_FILE))
    imported: dict[str, str] = {}
    local: set[str] = set()
    ops: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module:
            rel = "src/" + node.module.replace(".", "/") + ".py"
            for alias in node.names:
                imported[alias.asname or alias.name] = rel
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            local.add(node.name)
        else:
            value_node: Optional[ast.AST] = None
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "OPS" for target in node.targets
            ):
                value_node = node.value
            elif (
                isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)
                and node.target.id == "OPS"
                and node.value is not None
            ):
                value_node = node.value
            if value_node is None:
                continue
            mapping = _find_dict(value_node)
            if mapping is None:
                continue
            for key_node, func_node in zip(mapping.keys, mapping.values):
                op_id = _string_const(key_node)
                if not op_id or not isinstance(func_node, ast.Name):
                    continue
                ops[func_node.id] = op_id
    index: dict[tuple[str, str], str] = {}
    for func_name, op_id in ops.items():
        if func_name in local:
            index[("src/config_layer/crt_transition_ops.py", func_name)] = op_id
        elif func_name in imported:
            index[(imported[func_name], func_name)] = op_id
    return index


def sem017_present() -> bool:
    if not _ONTOLOGY.is_file():
        return False
    for line in _ONTOLOGY.read_text(encoding="utf-8").splitlines():
        if line.strip() == "id: SEM-017":
            return True
    return False


def gated_rule_for(
    hit: dict[str, Any],
    op_index: dict[tuple[str, str], str],
    *,
    sem017: bool,
) -> str:
    leaf = hit["function"].split(".")[-1]
    op_id = op_index.get((hit["file"], leaf))
    if op_id:
        return op_id
    if (
        sem017
        and hit["file"] == "src/config_layer/crt_engine_v2.py"
        and hit["function"].endswith("update_trade")
        and hit["kind"] == "arithmetic"
        and hit["operator"] == "Mult"
        and hit["value"] == 0.5
    ):
        return "SEM-017"
    return "NEEDS_ID"


def _infer_unit(value: Any, joined_unit: Optional[str], compared: list[str]) -> str:
    if joined_unit:
        return joined_unit
    blob = " ".join(compared).lower()
    if any(token in blob for token in ("candle", "age", "bars", "since")):
        return "bars"
    if isinstance(value, float) and 0 < abs(value) < 1:
        return "fraction"
    return "UNVERIFIED"


def _join_config(
    hit: dict[str, Any],
    index: _FunctionIndex,
    flat: dict[str, Any],
    leaves: dict[str, list[str]],
    units: dict[str, dict[str, str]],
    reach_by_path: dict[str, dict[str, Any]],
) -> tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
    """Unique same-function config key whose active value equals the literal."""
    candidates: list[str] = []
    for leaf in sorted(index.keys.get(hit["function"], ())):
        for path in leaves.get(leaf, []):
            active = flat.get(path)
            if isinstance(active, bool) or not isinstance(active, (int, float)):
                continue
            if active == hit["value"]:
                candidates.append(path)
    if len(candidates) != 1:
        return None, None, None, None
    path = candidates[0]
    if "." not in path:
        section, key = None, path
    else:
        section, key = path.split(".", 1)
    unit_row = units.get(path)
    unit = unit_row.get("unit") if unit_row else None
    verdict = (reach_by_path.get(path) or {}).get("verdict")
    return section, key, unit, verdict


def _load_reachability() -> dict[str, Any]:
    previous = Path.cwd()
    os.chdir(_ROOT)
    try:
        spec = importlib.util.spec_from_file_location("config_reachability", _REACHABILITY)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"cannot load {_REACHABILITY}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.build_report()
    finally:
        os.chdir(previous)


def scan_file(path: Path, rel: str) -> tuple[list[dict[str, Any]], _FunctionIndex]:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=rel)
    index = _FunctionIndex()
    index.visit(tree)
    collector = _LiteralCollector(source, rel)
    collector.visit(tree)
    return assign_ordinals(collector.hits), index


def relation_status(
    per_trade_investment_pct: Optional[float],
    max_sl_fraction_of_trade: Optional[float],
    risk_pct_per_trade: Optional[float],
) -> str:
    """CONSISTENT only when all three active values exist and the product matches."""
    if (
        per_trade_investment_pct is None
        or max_sl_fraction_of_trade is None
        or risk_pct_per_trade is None
    ):
        return "INCONSISTENT"
    product = float(per_trade_investment_pct) * float(max_sl_fraction_of_trade)
    if abs(product - float(risk_pct_per_trade)) <= _RELATION_ABS:
        return "CONSISTENT"
    return "INCONSISTENT"


def _design_max_sl() -> tuple[Optional[float], Optional[str]]:
    """0.3 is the design's stated fraction. Cite the file when this BASE has it."""
    stated = "STORY-85.3 stated value 0.3; file absent at BASE 75ef95ed"
    if not _DESIGN.is_file():
        return 0.3, stated
    rel = _posix(str(_DESIGN.relative_to(_ROOT)))
    for lineno, line in enumerate(_DESIGN.read_text(encoding="utf-8").splitlines(), 1):
        if "max_sl_fraction_of_trade" in line and "0.3" in line:
            return 0.3, f"{rel}:{lineno}"
    return 0.3, stated


def _as_float(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def build_account_facts(flat: dict[str, Any], config_path: Path) -> dict[str, Any]:
    risk_key = "risk_pct_per_trade"
    sl_key = "max_sl_fraction_of_trade"
    invest_key = "per_trade_investment_pct"
    risk_value = _as_float(flat.get(f"backtest.{risk_key}"))
    sl_value = _as_float(flat.get(f"capital_management.{sl_key}"))
    invest_value = _as_float(flat.get(f"capital_management.{invest_key}"))
    risk_readers = find_key_readers(risk_key)
    sl_readers = find_key_readers(sl_key)
    design_value, design_source = _design_max_sl()
    status = relation_status(invest_value, sl_value, risk_value)
    product = None
    if invest_value is not None and sl_value is not None:
        product = invest_value * sl_value
    design_product = None
    if invest_value is not None and design_value is not None:
        design_product = invest_value * design_value
    return {
        "rows": [
            {
                "kind": "config_fact",
                "name": "backtest.risk_pct_per_trade",
                "config_section": "backtest",
                "config_key": risk_key,
                "active_value": risk_value,
                "unit": "fraction",
                "reader": _prefer_reader(risk_readers, "src/runtime/backtest_v2.py"),
                "readers": [hit["source"] for hit in risk_readers],
                "source": cite_json_key(config_path, risk_key),
            },
            {
                "kind": "config_fact",
                "name": "capital_management.max_sl_fraction_of_trade",
                "config_section": "capital_management",
                "config_key": sl_key,
                "active_value": sl_value,
                "design_value": design_value,
                "design_source": design_source,
                "unit": "fraction",
                "reader": None if not sl_readers else sl_readers[0]["source"],
                "readers": [hit["source"] for hit in sl_readers],
                "source": cite_json_key(config_path, sl_key),
            },
        ],
        "relation": {
            "kind": "relation",
            "name": "per_trade_investment_pct * max_sl_fraction_of_trade = risk_pct_per_trade",
            "per_trade_investment_pct": invest_value,
            "per_trade_source": cite_json_key(config_path, invest_key),
            "max_sl_fraction_of_trade": sl_value,
            "risk_pct_per_trade": risk_value,
            "product": product,
            "design_max_sl_fraction_of_trade": design_value,
            "design_product": design_product,
            "status": status,
            "reason": (
                "Status uses only values present on the active config. "
                "A missing operand is INCONSISTENT. "
                f"design identity cited at {design_source} is not substituted in."
            ),
        },
    }


def _row_from_hit(
    hit: dict[str, Any],
    index: _FunctionIndex,
    flat: dict[str, Any],
    leaves: dict[str, list[str]],
    units: dict[str, dict[str, str]],
    reach_by_path: dict[str, dict[str, Any]],
    op_index: dict[tuple[str, str], str],
    *,
    sem017: bool,
) -> dict[str, Any]:
    tunable, reason = classify_tunable(hit)
    section, key, joined_unit, verdict = _join_config(
        hit, index, flat, leaves, units, reach_by_path
    )
    fingerprint = hit["fingerprint"]
    row = {
        "threshold_id": threshold_id_for(fingerprint),
        "name": human_name(hit),
        "unit": _infer_unit(hit["value"], joined_unit, hit.get("compared") or []),
        "gated_rule": gated_rule_for(hit, op_index, sem017=sem017),
        "config_section": section,
        "config_key": key,
        "active_value": hit["value"],
        "source": f"{hit['file']}:{hit['lineno']}",
        "search_range": None,
        "range_status": RANGE_STATUS,
        "range_reason": RANGE_REASON,
        "search_scale": None,
        "tunable": tunable,
        "tunable_reason": reason,
        "fingerprint": fingerprint,
        "kind": hit["kind"],
        "function": hit["function"],
        "parent_type": hit["parent_type"],
        "operator": hit["operator"],
        "operand_pos": hit["operand_pos"],
        "ordinal": hit["ordinal"],
        "config_verdict": verdict,
    }
    return row


def build_catalog(*, include_reachability: bool = True) -> dict[str, Any]:
    version, cfg, config_path = load_active_config()
    flat = _flatten_config(cfg)
    leaves = _leaf_index(flat)
    units = _load_unit_registry()
    op_index = load_op_index()
    sem017 = sem017_present()
    reach_by_path: dict[str, dict[str, Any]] = {}
    if include_reachability:
        report = _load_reachability()
        for item in report.get("keys", []):
            reach_by_path[f"{item.get('section')}.{item.get('key')}"] = item

    rows: list[dict[str, Any]] = []
    missing: list[str] = []
    for rel in DECISION_CHAIN_MODULES:
        path = _ROOT / rel
        if not path.is_file():
            missing.append(rel)
            continue
        hits, index = scan_file(path, _posix(rel))
        for hit in hits:
            rows.append(
                _row_from_hit(
                    hit, index, flat, leaves, units, reach_by_path, op_index, sem017=sem017,
                )
            )
    rows.sort(key=lambda row: row["fingerprint"])
    fingerprints = [row["fingerprint"] for row in rows]
    needs_id = [
        {
            "threshold_id": row["threshold_id"],
            "name": row["name"],
            "source": row["source"],
            "active_value": row["active_value"],
            "function": row["function"],
            "kind": row["kind"],
        }
        for row in rows
        if row["gated_rule"] == "NEEDS_ID"
    ]
    account = build_account_facts(flat, config_path)
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "active_version": version,
        "modules": list(DECISION_CHAIN_MODULES),
        "missing_modules": missing,
        "rows": rows,
        "needs_id": needs_id,
        "account": account,
        "btcusd": "DEFERRED",
        "btcusd_reason": (
            "BTCUSD clock records are uncommitted on another session; "
            "this lane does not load BTCUSD."
        ),
        "summary": {
            "n_rows": len(rows),
            "n_tunable": sum(1 for row in rows if row["tunable"]),
            "n_structural": sum(1 for row in rows if not row["tunable"]),
            "n_needs_id": len(needs_id),
            "n_bound": len(rows) - len(needs_id),
            "n_fingerprints": len(fingerprints),
            "account_relation_status": account["relation"]["status"],
        },
        "fingerprints": fingerprints,
    }


def load_pin(path: Path = _PIN) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"missing ratchet pin {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def pin_payload(catalog: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": PIN_SCHEMA,
        "modules": list(catalog["modules"]),
        "fingerprints": sorted(catalog["fingerprints"]),
    }


def ratchet_status(fingerprints: Iterable[str], pinned: Iterable[str]) -> dict[str, Any]:
    """New fingerprints fail. Removed fingerprints are reported and do not fail."""
    live = set(fingerprints)
    pin = set(pinned)
    new = sorted(live - pin)
    removed = sorted(pin - live)
    return {
        "ok": not new,
        "new": new,
        "removed": removed,
        "n_live": len(live),
        "n_pinned": len(pin),
    }


def write_pin(catalog: dict[str, Any], path: Path = _PIN) -> Path:
    payload = pin_payload(catalog)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Decision-chain threshold catalog (inline literals).")
    parser.add_argument("--out", metavar="PATH", help="Write the catalog JSON")
    parser.add_argument("--write-pin", action="store_true", help="Refresh the ratchet pin")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit 1 if a fingerprint is missing from the pin. Removals are printed and do not fail.",
    )
    parser.add_argument(
        "--no-reachability",
        action="store_true",
        help="Skip the config_reachability join",
    )
    args = parser.parse_args(argv)

    catalog = build_catalog(include_reachability=not args.no_reachability)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {catalog['summary']['n_rows']} rows -> {out}", file=sys.stderr)
    elif not args.write_pin and not args.check:
        json.dump(catalog, sys.stdout, indent=2)
        sys.stdout.write("\n")

    if args.write_pin:
        pin_path = write_pin(catalog)
        print(
            f"Wrote pin {len(catalog['fingerprints'])} fingerprints -> {pin_path}",
            file=sys.stderr,
        )

    if args.check:
        pin = load_pin()
        status = ratchet_status(catalog["fingerprints"], pin["fingerprints"])
        if pin.get("modules") != list(catalog["modules"]):
            status["ok"] = False
            status["module_drift"] = True
        print(
            "threshold catalog ratchet "
            f"{'OK' if status['ok'] else 'FAILED'}: "
            f"new={len(status['new'])} removed={len(status['removed'])} "
            f"live={status['n_live']}",
            file=sys.stderr,
        )
        if status["removed"]:
            print(f"removed_sample={status['removed'][:5]}", file=sys.stderr)
        if not status["ok"]:
            print(f"new_sample={status['new'][:5]}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
