"""
gen_call_flows.py
=================
Function-level call flows for the flow-by-flow semantic review (EPIC-86).

WHY: `gen_code_map.py` / `gen_flow_graphs.py` give MODULE import graphs; a semantic review needs
the chain of FUNCTIONS an entry point actually runs. pyan output was already rejected as too
large, so this is stdlib `ast` only: a deliberately conservative resolver (anything it cannot
prove is recorded as `unresolved`, never guessed) feeding a grouping step that homes every
function in exactly ONE flow of <= MAX_FLOW functions. A function is therefore reviewed once;
elsewhere it appears only as a stub (signature + docstring).

Outputs (deterministic, sorted -> byte-identical reruns), default dir `flow_review/`:
  flows.json      [{id, tier, root, functions:[qualname,...]}]
  functions.json  {qualname: {file, line, end, skip, calls:[proven], inferred:[unique-method-name guess], unresolved:[ambiguous repo calls]}}
  callers.json    {qualname: [caller qualname,...]}
  coverage.json   per-tier homed / skip / unresolved counts

Qualname = "<dotted module>:<Class.method | function>". Modules under src/ use their src-relative
dotted name; scripts/ and tools/ are prefixed ("scripts.analysis.x").

Usage:
  python scripts/analysis/gen_call_flows.py [--root <repo>] [--out <dir>]
"""
from __future__ import annotations

import argparse
import ast
import builtins
import json
from pathlib import Path

MAX_FLOW = 8
TRIVIAL_LINES = 4          # def spanning <= this many lines beyond the header => homed but `skip`
_SKIP_PARTS = {"__pycache__", "logs", "archive", "Archieve", "Backup", "venv", ".venv"}
_BUILTINS = set(dir(builtins))


def _common_methods() -> frozenset:
    """Method names of stdlib/numpy/pandas objects: `x.split()` must never infer a repo method."""
    import collections
    import datetime
    import io
    import logging
    import pathlib
    import threading
    names: set[str] = set()
    for t in (str, bytes, list, dict, set, frozenset, tuple, int, float, complex, bool,
              pathlib.Path, datetime.datetime, datetime.date, datetime.timedelta, io.StringIO,
              io.BytesIO, logging.Logger, threading.Thread, threading.Lock, collections.deque,
              collections.OrderedDict, collections.Counter):
        names.update(n for n in dir(t) if not n.startswith("_"))
    names.update(("load dump loads dumps read write open close flush seek tell get put info warning "
                  "error debug exception critical mean sum std var min max astype reshape fillna dropna "
                  "iloc loc rolling shift diff apply groupby merge concat to_numpy values tolist "
                  "sort_values reset_index head tail where clip abs round cumsum cumprod argmax argmin "
                  "argsort any all flatten ravel transpose dot isnull notnull isna to_csv to_json "
                  "to_dict to_parquet read_csv from_dict add_argument parse_args add_parser "
                  "set_defaults print_help execute fetchall fetchone commit cursor connect run start "
                  "stop join result submit shutdown fit predict transform score").split())
    return frozenset(names)


_COMMON = _common_methods()

TIER_ORDER = ["A", "B", "C", "D"]
_TIER_PKGS = {
    "A": "runtime core engines features config_layer execution inout live strategies structure regime portfolio",
    "B": "research data_ingestion identity journal governance validation_access semantics events",
}
_PKG_TIER = {p: t for t, pk in _TIER_PKGS.items() for p in pk.split()}


def tier_of(module: str) -> str:
    top = module.split(".")[0]
    if top in ("scripts", "tools"):
        return "D"
    return _PKG_TIER.get(top, "C")


def _module_files(root: Path):
    """Yield (dotted_module, package_context_parts, path) for src, scripts, tools."""
    for base, prefix in (("src", ""), ("scripts", "scripts"), ("tools", "tools")):
        b = root / base
        if not b.is_dir():
            continue
        for path in sorted(b.rglob("*.py")):
            rel = path.relative_to(b).with_suffix("").parts
            if any(p in _SKIP_PARTS or p.endswith(".egg-info") for p in rel):
                continue
            parts = ((prefix,) if prefix else ()) + rel
            if parts[-1] == "__init__":
                parts = parts[:-1]
                if not parts:
                    continue
                ctx = parts
            else:
                ctx = parts[:-1]
            yield ".".join(parts), list(ctx), path


class _Unit:
    __slots__ = ("qual", "module", "cls", "node", "file")

    def __init__(self, qual, module, cls, node, file):
        self.qual, self.module, self.cls, self.node, self.file = qual, module, cls, node, file


def _parse(path: Path):
    try:
        return ast.parse(path.read_text(encoding="utf-8-sig"), str(path))
    except Exception:
        return None


def _units(module: str, tree: ast.AST, file: str):
    out = []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append(_Unit(f"{module}:{n.name}", module, None, n, file))
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out.append(_Unit(f"{module}:{n.name}.{m.name}", module, n.name, m, file))
    return out


def _import_map(tree: ast.AST, ctx: list[str], modules: set[str]):
    """name -> ('mod', module) | ('attr', module, attr). Includes imports nested in functions."""
    imap: dict[str, tuple] = {}

    def norm(d: str) -> str:
        return d[4:] if d.startswith("src.") else d

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                d = norm(a.name)
                if a.asname and d in modules:
                    imap[a.asname] = ("mod", d)
                elif not a.asname and "." not in d and d in modules:
                    imap[d] = ("mod", d)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = list(ctx[: len(ctx) - (node.level - 1)]) if node.level - 1 <= len(ctx) else []
                bd = ".".join(base + (node.module.split(".") if node.module else []))
            else:
                bd = norm(node.module or "")
            for a in node.names:
                nm = a.asname or a.name
                sub = f"{bd}.{a.name}" if bd else a.name
                if sub in modules:
                    imap[nm] = ("mod", sub)
                elif bd in modules:
                    imap[nm] = ("attr", bd, a.name)
    return imap


def build(root: Path):
    files = list(_module_files(root))
    modules = {m for m, _, _ in files}
    units: dict[str, _Unit] = {}
    imaps: dict[str, dict] = {}
    classes: dict[tuple, bool] = {}
    for module, ctx, path in files:
        tree = _parse(path)
        if tree is None:
            continue
        rel = path.relative_to(root).as_posix()
        imaps[module] = _import_map(tree, ctx, modules)
        for u in _units(module, tree, rel):
            units[u.qual] = u
        for n in tree.body:
            if isinstance(n, ast.ClassDef):
                classes[(module, n.name)] = True

    def export(mod: str, attr: str, depth: int = 0):
        """Resolve module attr to a qualname (function or class __init__), following re-exports."""
        q = f"{mod}:{attr}"
        if q in units:
            return q
        if (mod, attr) in classes:
            qi = f"{mod}:{attr}.__init__"
            return qi if qi in units else None
        if depth < 3:
            hop = imaps.get(mod, {}).get(attr)
            if hop and hop[0] == "attr":
                return export(hop[1], hop[2], depth + 1)
        return None

    def resolve(u: _Unit, call: ast.Call):
        f, imap = call.func, imaps.get(u.module, {})
        if isinstance(f, ast.Name):
            n = f.id
            if f"{u.module}:{n}" in units:
                return f"{u.module}:{n}", None
            if (u.module, n) in classes:
                qi = f"{u.module}:{n}.__init__"
                return (qi, None) if qi in units else (None, None)
            hop = imap.get(n)
            if hop and hop[0] == "attr":
                r = export(hop[1], hop[2])
                return (r, None) if r else (None, f"{hop[1]}.{hop[2]}")
            if n in _BUILTINS:
                return None, None
            return None, n
        if isinstance(f, ast.Attribute):
            v = f.value
            if isinstance(v, ast.Name):
                if v.id in ("self", "cls") and u.cls:
                    q = f"{u.module}:{u.cls}.{f.attr}"
                    return (q, None) if q in units else (None, f"self.{f.attr}")
                hop = imap.get(v.id)
                if hop and hop[0] == "mod":
                    r = export(hop[1], f.attr)
                    return (r, None) if r else (None, f"{hop[1]}.{f.attr}")
                if (u.module, v.id) in classes:       # ClassName.static()
                    q = f"{u.module}:{v.id}.{f.attr}"
                    return (q, None) if q in units else (None, f"{v.id}.{f.attr}")
            return None, f"?.{f.attr}"
        return None, None

    method_index: dict[str, list[str]] = {}
    func_names: set[str] = set()
    for q, u in units.items():
        if u.cls:
            method_index.setdefault(u.node.name, []).append(q)
        else:
            func_names.add(u.node.name)

    calls: dict[str, list[str]] = {}
    inferred: dict[str, list[str]] = {}
    unres: dict[str, list[str]] = {}
    for q, u in sorted(units.items()):
        seen, inf, uns = [], [], set()
        calls_nodes = sorted((n for n in ast.walk(u.node) if isinstance(n, ast.Call)),
                             key=lambda n: (n.lineno, n.col_offset))
        for c in calls_nodes:
            r, bad = resolve(u, c)
            if r and r != q and r not in seen:
                seen.append(r)
            if not bad:
                continue
            if bad.startswith("?.") or bad.startswith("self."):
                attr = bad.split(".", 1)[1]
                if attr in _COMMON:
                    continue
                cands = method_index.get(attr, [])
                if len(cands) == 1:                       # unique method name repo-wide: inferred
                    if cands[0] != q and cands[0] not in seen and cands[0] not in inf:
                        inf.append(cands[0])
                elif len(cands) > 1:
                    uns.add(f"?.{attr}[{len(cands)}]")
                # 0 candidates -> external (stdlib/3rd party): not repo-relevant, dropped
            elif "." in bad:
                uns.add(bad)
            elif bad in func_names:
                uns.add(bad)
        calls[q], inferred[q], unres[q] = seen, inf, sorted(uns)

    callers: dict[str, list[str]] = {q: [] for q in units}
    for q in calls:
        for c in calls[q] + inferred[q]:
            callers[c].append(q)
    callers = {k: sorted(v) for k, v in callers.items()}

    def trivial(u: _Unit) -> bool:
        return (getattr(u.node, "end_lineno", u.node.lineno) - u.node.lineno) <= TRIVIAL_LINES

    homed: dict[str, str] = {}
    raw: list[tuple[str, str, list[str]]] = []      # (tier, root, chain)

    def emit(tier: str, root: str, chain: list[str]):
        for i in range(0, len(chain), MAX_FLOW):
            raw.append((tier, root, chain[i:i + MAX_FLOW]))

    placed: set[str] = set()
    for tier in TIER_ORDER:
        tq = sorted(q for q in units if tier_of(units[q].module) == tier)
        roots = [q for q in tq if not any(tier_of(units[c].module) == tier for c in callers[q])]

        def dfs(start: str):
            order, stack = [], [start]
            while stack:
                x = stack.pop()
                if x in placed or x in order or tier_of(units[x].module) != tier:
                    continue
                order.append(x)
                stack.extend(reversed(calls[x] + inferred[x]))
            return order

        for r in roots + tq:                # tq tail = cycles with no external caller
            if r not in placed:
                chain = dfs(r)
                placed.update(chain)
                emit(tier, r, chain)

    # Pack small same-module flows (<= MAX_FLOW//2 functions) in line order: fewer, fuller packets.
    small = {}
    kept = []
    for tier, root, chain in raw:
        mods = {units[q].module for q in chain}
        if len(chain) <= MAX_FLOW // 2 and len(mods) == 1:
            small.setdefault((tier, next(iter(mods))), []).append((root, chain))
        else:
            kept.append((tier, root, chain))
    for (tier, mod), items in sorted(small.items()):
        items.sort(key=lambda it: units[it[1][0]].node.lineno)
        cur, cur_root = [], None
        for root, chain in items:
            if cur and len(cur) + len(chain) > MAX_FLOW:
                kept.append((tier, cur_root, cur))
                cur, cur_root = [], None
            cur_root = cur_root or root
            cur = cur + chain
        if cur:
            kept.append((tier, cur_root, cur))
    kept.sort(key=lambda k: (TIER_ORDER.index(k[0]), units[k[2][0]].module, units[k[2][0]].node.lineno, k[1]))
    flows = []
    counter = {t: 0 for t in TIER_ORDER}
    for tier, root, chain in kept:
        counter[tier] += 1
        fid = f"{tier}-{counter[tier]:04d}"
        for q in chain:
            homed[q] = fid
        flows.append({"id": fid, "tier": tier, "root": root, "functions": chain})

    functions = {
        q: {"file": u.file, "line": u.node.lineno, "end": getattr(u.node, "end_lineno", u.node.lineno),
            "skip": trivial(u), "calls": calls[q], "inferred": inferred[q],
            "unresolved": unres[q]}
        for q, u in sorted(units.items())
    }
    cov = {}
    for t in TIER_ORDER:
        qs = [q for q in units if tier_of(units[q].module) == t]
        n_res = sum(len(calls[q]) + len(inferred[q]) for q in qs)
        n_un = sum(len(unres[q]) for q in qs)
        cov[t] = {
            "functions": len(qs), "homed": sum(1 for q in qs if q in homed),
            "homed_pct": round(100.0 * sum(1 for q in qs if q in homed) / len(qs), 2) if qs else 100.0,
            "skip_trivial": sum(1 for q in qs if functions[q]["skip"]),
            "flows": counter[t], "resolved_edges": n_res, "unresolved_names": n_un,
            "unresolved_pct": round(100.0 * n_un / (n_un + n_res), 2) if (n_un + n_res) else 0.0,
        }
    return flows, functions, callers, cov


def _dump(path: Path, obj):
    path.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    out = Path(a.out) if a.out else root / "flow_review"
    out.mkdir(parents=True, exist_ok=True)
    flows, functions, callers, cov = build(root)
    _dump(out / "flows.json", flows)
    _dump(out / "functions.json", functions)
    _dump(out / "callers.json", callers)
    _dump(out / "coverage.json", cov)
    for t, c in cov.items():
        print(f"tier {t}: {c['functions']} funcs, {c['flows']} flows, homed {c['homed_pct']}%, "
              f"skip {c['skip_trivial']}, unresolved {c['unresolved_pct']}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
