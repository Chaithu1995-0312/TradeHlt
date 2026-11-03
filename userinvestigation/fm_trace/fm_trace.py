"""FM-id trace of the canonical vector on the CURRENT working tree + a pipeline re-run.

Per slot: ontology owner (FM id), the FM id the ACTIVE config actually emits (via replaces/
config_key), source consumers (string-literal reads, bucketed by subsystem), and re-run stats
on a 2-month XAUUSD M15 slice. Also compares the slot map against HEAD's ontology and the
stored lineage artifacts the feature_surface_query tool joins.
"""
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(r"D:\Tradelatest")
sys.path.insert(0, str(ROOT / "src"))
OUT = Path(sys.argv[1])

from features.feature_schema import (CANONICAL_FEATURE_ORDER, SCHEMA_VERSION,  # noqa: E402
                                     FEATURE_ORDER_HASH)
from features.registry import _ITERATED_SECTIONS  # noqa: E402

git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
active = (ROOT / "configs/production/ACTIVE_VERSION").read_text().strip()
cfg = json.loads((ROOT / f"configs/production/{active}.json").read_text(encoding="utf-8"))
fp = cfg["feature_pipeline"]


def slot_map(ont):
    out = {}
    for sec in _ITERATED_SECTIONS:
        for name, spec in (ont.get(sec) or {}).items():
            lin = (spec or {}).get("lineage") or {}
            if isinstance(lin.get("vector_key"), str) and lin["vector_key"]:
                out[lin["vector_index"]] = (lin["vector_key"], spec.get("id"), sec, name, spec)
    return out


ont_wt = yaml.safe_load((ROOT / "configs/formulas/market_ontology.yaml").read_text(encoding="utf-8"))
ont_head = yaml.safe_load(git("show", "HEAD:configs/formulas/market_ontology.yaml"))
wt, hd = slot_map(ont_wt), slot_map(ont_head)
head_diff = [i for i in sorted(set(wt) | set(hd)) if (wt.get(i) or (None,))[:2] != (hd.get(i) or (None,))[:2]]

# every ontology entry, by id, + replacement chains selected by a config_key
by_id, replacers = {}, defaultdict(list)
for sec in ont_wt:
    if not isinstance(ont_wt[sec], dict):
        continue
    for name, spec in ont_wt[sec].items():
        if isinstance(spec, dict) and isinstance(spec.get("id"), str):
            by_id[spec["id"]] = (sec, name, spec)
            if spec.get("replaces") and spec.get("config_key"):
                m = re.search(r"==\s*'([a-z0-9_]+)'", str(spec.get("formula", "")))
                val = m.group(1) if m else spec.get(spec["config_key"].split(".")[-1])
                replacers[spec["replaces"]].append((spec["id"], spec["config_key"], val, spec.get("active")))


def emitted(fm):
    chain, flag_drift = [fm], []
    for new, key, val, act in replacers.get(fm, []):
        live = fp.get(key.split(".")[-1])
        if live == val:
            if act is False:
                flag_drift.append(f"{new} active:false but {key}={live} selects it")
            sub, d = emitted(new)
            return sub, flag_drift + d
    return fm, flag_drift


# consumers: string literal reads of the slot name, bucketed
BUCKETS = [("crt_engine", "src/config_layer/crt_engine_v2.py"), ("planner", "src/config_layer/execution_planner.py"),
           ("core_gates", "src/core/"), ("engines", "src/engines/"), ("strategies", "src/strategies/"),
           ("backtest", "src/runtime/backtest_v2.py"), ("runtime_other", "src/runtime/"), ("live", "src/live/"), ("inout", "src/inout/"),
           ("features", "src/features/"), ("structure", "src/structure/"), ("semantics", "src/semantics/")]
py = [p for p in (ROOT / "src").rglob("*.py") if "__pycache__" not in p.parts]
texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in py}
states_yaml = (ROOT / "configs/formulas/market_crt_states.yaml").read_text(encoding="utf-8")


def consumers(name):
    pat = re.compile(r"""["']%s["']""" % re.escape(name))
    hits = defaultdict(set)
    for p, t in texts.items():
        if pat.search(t):
            rel = p.relative_to(ROOT).as_posix()
            b = next((k for k, pre in BUCKETS if rel.startswith(pre)), "other")
            hits[b].add(rel)
    return hits


when_names = set(re.findall(r"\b([a-z_0-9]+)\s*:", "\n".join(
    l for l in states_yaml.splitlines() if l.strip() and not l.strip().startswith("#"))))

# re-run: pipeline on the current tree, active config, last ~2 months of XAUUSD M15
from data_ingestion.corpus_store import load as corpus_load  # noqa: E402
from config_layer.production_config import get_prod_section  # noqa: E402
from features.feature_pipeline import FeaturePipeline  # noqa: E402

corpus = corpus_load(str(ROOT / "data/mt5/XAUUSD_M15.csv"), "XAUUSD")
raw = corpus.frame(parse_dates=["timestamp"])
raw = raw[raw.timestamp >= raw.timestamp.iloc[-1] - np.timedelta64(61, "D")].reset_index(drop=True)
raw.attrs["instrument"] = "XAUUSD"
print("rerun slice", corpus.path, corpus.sha256[:16], len(raw), raw.timestamp.iloc[0], "->", raw.timestamp.iloc[-1])
enriched, vectors = FeaturePipeline(raw.copy(), cfg=get_prod_section("feature_pipeline"), timeframe="M15").run()
V = np.asarray(vectors, dtype=float)
assert V.shape[1] == len(CANONICAL_FEATURE_ORDER), V.shape

rows = []
for i, name in enumerate(CANONICAL_FEATURE_ORDER):
    vk, owner, sec, ent, spec = wt.get(i, (None, None, None, None, {}))
    em, drift = emitted(owner) if owner else (None, [])
    col = V[:, i]
    fin = np.isfinite(col)
    c = consumers(name)
    rows.append({
        "idx": i, "name": name, "owner_fm": owner, "section": sec, "entry": ent,
        "owner_active": spec.get("active"), "lifecycle": spec.get("lifecycle"),
        "emitted_fm": em, "flag_drift": drift, "in_states_when": name in when_names,
        "consumers": {k: sorted(v) for k, v in c.items()},
        "decision_buckets": sorted(k for k in c if k in ("crt_engine", "planner", "core_gates", "engines", "strategies", "backtest", "live", "inout")),
        "rerun": {"nan_pct": round(100 * (1 - fin.mean()), 2),
                  "nonzero_pct": round(100 * float((col[fin] != 0).mean()), 2) if fin.any() else None,
                  "distinct": int(len(np.unique(col[fin]))) if fin.any() else 0},
    })

# stored artifacts the lineage tool joins: what schema dim did they see?
stored = {}
for rel in ["docs/governance/feature_38_lineage_census-2026-09-09.json",
            "docs/governance/feature_surface_closure_audit-2026-07-31.json",
            "docs/governance/phase1_feature_identity_registry-2026-07-10.json"]:
    try:
        d = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        stored[rel] = {k: d.get(k) for k in ("schema_version", "generated_at", "active_version", "n_features", "vector_dim") if k in d}
    except Exception as e:  # noqa: BLE001
        stored[rel] = {"error": str(e)[:80]}

res = {
    "head": git("rev-parse", "--short", "HEAD").strip(),
    "dirty_feature_files": git("status", "--porcelain", "src/features", "configs/formulas/market_ontology.yaml").splitlines(),
    "active_version": active, "schema_version": SCHEMA_VERSION, "dim": len(CANONICAL_FEATURE_ORDER),
    "feature_order_hash": FEATURE_ORDER_HASH,
    "switches": {k: fp.get(k) for k in ("normalization_basis", "sweep_semantics")},
    "slot_map_diff_vs_head": head_diff,
    "rerun": {"corpus": corpus.path, "sha256": corpus.sha256, "rows": len(raw), "vector_rows": int(V.shape[0]),
              "start": str(raw.timestamp.iloc[0]), "end": str(raw.timestamp.iloc[-1])},
    "stored_artifacts": stored, "slots": rows,
}
OUT.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
print("written", OUT)
