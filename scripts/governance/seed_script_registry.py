"""Thin CLI + PRIMARY overlays for SITS seed (PR-6: merge engine in src/governance/script_seed.py).

Overlay list below is hand-maintained PRIMARY truth. Core merge lives under src/.

    python scripts/governance/seed_script_registry.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from governance.script_registry import ScriptRegistry  # noqa: E402
from governance.script_seed import apply_overlays, build_records  # noqa: E402
from utils.jsonl_writer import read_jsonl  # noqa: E402

DEFAULT_STUBS = _ROOT / "docs" / "governance" / "script_registry_stubs.jsonl"
OUT = _ROOT / "data" / "script_registry.jsonl"

# PRIMARY curated refinements (K11). Match by path or id. Overlay fields win.
OVERLAYS: list[dict[str, Any]] = [
    # FM governance closure: source-reviewed inventory, never execution/promote authority.
    {
        'path': 'scripts/analysis/gen_call_flows.py',
        'category': 'DIAGNOSTIC', 'lifecycle': 'ACTIVE',
        'implementation_status': 'LOGIC_IN_SCRIPT', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'FM governance source review',
        'purpose': 'Extract function call-flow JSON from Python AST for bounded source review; preserve proven, inferred and unresolved edge categories.',
        'task_refs': ['fm_governance_closure_20261102', 'SITS'],
        'notes': 'Source reviewed. Writes review graph artifacts to the selected output directory. Inferred/static edges are not runtime reachability or semantic-equality proof. Inventory only.',
        'last_validated': '2026-11-02T00:00:00Z',
    },
    {
        'path': 'scripts/analysis/pack_flow_review.py',
        'category': 'DIAGNOSTIC', 'lifecycle': 'ACTIVE',
        'implementation_status': 'LOGIC_IN_SCRIPT', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'FM governance source review',
        'purpose': 'Read graph/source snapshots and print bounded review or cross-check packets; preserve unresolved intended behavior and inferred-edge caveats.',
        'task_refs': ['fm_governance_closure_20261102', 'SITS'],
        'notes': 'Source reviewed. Packet construction is not proof that a flow executes or that measurements are semantically equal. No external messaging or model promotion is authorized by this record.',
        'last_validated': '2026-11-02T00:00:00Z',
    },
    {
        'path': 'scripts/check_tag.py',
        'category': 'DIAGNOSTIC', 'lifecycle': 'EPHEMERAL',
        'implementation_status': 'CLOSED_EPHEMERAL', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'Historical atlas inventory review',
        'purpose': 'Historical read-only inspection of atlas-data wrapper offsets at a fixed local atlas path; retained as source evidence, not a current semantic gate.',
        'task_refs': ['fm_governance_closure_20261102', 'SITS'],
        'notes': 'Top-level file read/printing on import. Source reviewed; not executed during inventory admission. Current publication uses scripts/atlas_update.py and its source fingerprints.',
        'last_validated': '2026-11-02T00:00:00Z',
    },
    {
        'path': 'scripts/final_verify.py',
        'category': 'DIAGNOSTIC', 'lifecycle': 'EPHEMERAL',
        'implementation_status': 'CLOSED_EPHEMERAL', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'Historical atlas inventory review',
        'purpose': 'Historical atlas wrapper, JSON and artifact-presence diagnostics using literal October dates; not a current publication or measurement acceptance check.',
        'task_refs': ['fm_governance_closure_20261102', 'SITS'],
        'notes': 'Source reviewed; stale date assumptions are preserved as historical scope. Top-level reads/prints on import. Not executed or promoted to an approval gate.',
        'last_validated': '2026-11-02T00:00:00Z',
    },
    {
        'path': 'scripts/verify_update.py',
        'category': 'DIAGNOSTIC', 'lifecycle': 'EPHEMERAL',
        'implementation_status': 'CLOSED_EPHEMERAL', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'Historical atlas inventory review',
        'purpose': 'Historical atlas date/path/string checks for an October update; literal labels and SHA-entry counts do not establish current semantic freshness.',
        'task_refs': ['fm_governance_closure_20261102', 'SITS'],
        'notes': 'Source reviewed, retained for audit. Top-level reads/prints on import. Not executed during registration; use the current atlas generator and source-hash verification for current evidence.',
        'last_validated': '2026-11-02T00:00:00Z',
    },
    {
        'path': 'scripts/fix_tags.py',
        'category': 'MAINTENANCE', 'lifecycle': 'EPHEMERAL',
        'implementation_status': 'CLOSED_EPHEMERAL', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'Historical atlas inventory review',
        'purpose': 'RESTRICTED REFERENCE ONLY: obsolete direct atlas-wrapper mutator retained for source audit; do not execute or import. Current maintenance uses scripts/atlas_update.py.',
        'task_refs': ['fm_governance_closure_20261102', 'SITS'],
        'notes': 'Policy restriction, not a runtime sandbox: source still contains top-level atlas writes under obsolete wrapper assumptions. No repair was executed. EPHEMERAL keeps this on-disk path inventoried; CLOSED_EPHEMERAL records the finished historical task. Registration grants no execution authority.',
        'last_validated': '2026-11-02T00:00:00Z',
    },
    {
        'path': 'audit_artifacts.py',
        'category': 'DIAGNOSTIC', 'lifecycle': 'EPHEMERAL',
        'implementation_status': 'CLOSED_EPHEMERAL', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'Historical atlas inventory review (2026-11-03)',
        'purpose': 'Historical one-off: regex-scrape the atlas artifact catalog cards and check each named HTML file exists under HtmlArtifacts/ or docs/artifacts/; writes artifact_audit.json at the repo root.',
        'task_refs': ['SITS'],
        'notes': 'Source reviewed, not executed during registration. Hard-coded d:/Tradelatest paths and the literal catalog heading "All 35 existing HTML files"; top-level reads/writes on import. Presence check only, no semantic or freshness claim.',
        'last_validated': '2026-11-04T00:00:00Z',
    },
    {
        'path': 'build_fm_vocab.py',
        'category': 'DIAGNOSTIC', 'lifecycle': 'EPHEMERAL',
        'implementation_status': 'CLOSED_EPHEMERAL', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'Historical atlas inventory review (2026-11-03)',
        'purpose': 'Historical one-off: tokenise the FM formulas in HtmlArtifacts/fm_id_values.html into a word -> FM-id vocabulary (unambiguous / ambiguous); writes fm_vocab.json at the repo root.',
        'task_refs': ['SITS'],
        'notes': 'Source reviewed, not executed during registration. Word matching on rendered formula text, not the ontology; a name match is not identity. Hard-coded d:/Tradelatest paths; top-level reads/writes on import.',
        'last_validated': '2026-11-04T00:00:00Z',
    },
    {
        'path': 'scan_region.py',
        'category': 'DIAGNOSTIC', 'lifecycle': 'EPHEMERAL',
        'implementation_status': 'CLOSED_EPHEMERAL', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'Historical atlas inventory review (2026-11-03)',
        'purpose': 'Historical one-off: print which fm_vocab.json unambiguous names occur in a fixed 40,000-character window after the atlas artifact catalog heading.',
        'task_refs': ['SITS'],
        'notes': 'Source reviewed, not executed during registration. Read-only, prints only; depends on fm_vocab.json from build_fm_vocab.py and hard-coded d:/Tradelatest paths.',
        'last_validated': '2026-11-04T00:00:00Z',
    },
    {
        'path': 'scan_vars.py',
        'category': 'DIAGNOSTIC', 'lifecycle': 'EPHEMERAL',
        'implementation_status': 'CLOSED_EPHEMERAL', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'Historical atlas inventory review (2026-11-03)',
        'purpose': 'Historical one-off: print every whole-word occurrence of a curated list of FM variable names across the atlas HTML, flagging those near the artifact catalog.',
        'task_refs': ['SITS'],
        'notes': 'Source reviewed, not executed during registration. Read-only, prints only; curated name list is hand-picked, not derived from the ontology. Hard-coded d:/Tradelatest paths.',
        'last_validated': '2026-11-04T00:00:00Z',
    },
    {
        'path': 'scripts/atlas_update.py', 'category': 'DIAGNOSTIC', 'lifecycle': 'ACTIVE',
        'implementation_status': 'LOGIC_IN_SCRIPT', 'logic_in_script': True,
        'owner_kind': 'AGENT', 'owner_ref': 'FM structural alignment',
        'purpose': 'Regenerate static and interactive FM contracts, states, current resolver declarations, bounded source-bound strategy references, counts and fingerprints in the system-flow atlas; retain historical snapshot.',
        'task_refs': ['fm_structural_alignment_20261102', 'atlas_feature_usage_20261102'],
        'tests': ['tests/test_fm_structural_alignment.py', 'tests/test_atlas_feature_usage.py'],
        'config_keys': ['configs/formulas/market_ontology.yaml', 'configs/formulas/market_crt_states.yaml'],
        'notes': 'Read-only AST inspection of registered strategy classes and base helpers; no strategy import or instantiation. Ambiguous aliases and dynamic reads remain unresolved. Source references grant no semantic, runtime, model-promotion or economic authority.',
    },
    {'path': 'scripts/research/mode_c_btcusdt_h4_study.py', 'category': 'RESEARCH_RUNNER', 'lifecycle': 'ACTIVE', 'implementation_status': 'LOGIC_IN_SCRIPT', 'logic_in_script': True, 'purpose': 'Bounded two-month BTCUSDT native H4 research: default strict shared-native packets feed migrated typed Mode C; explicit legacy diagnostic remains available. Canonical features and engine entry/SL/TP only; static trace and provenance.', 'task_refs': ['CH-mode-c-btcusdt-h4-research-20261019', 'CH-mode-c-migrated-h4-20261019'], 'notes': 'Research only; explicit H4 typed route with unchanged strict feed/ATR/config admission and no CSV fallback. Rebuild-verified bounded source cache inherits reviewed parent UTC clock. No production or economic authority.'},
    {'path': 'write_html.py', 'category': 'ORPHAN', 'lifecycle': 'EPHEMERAL', 'implementation_status': 'N_A', 'logic_in_script': False, 'purpose': 'UTF-8 BOM-only local placeholder: no Python statements or executable logic exist in the inspected file. Inventory visibility only; intended future use UNKNOWN.', 'notes': 'Source verified 2026-10-15: exactly efbbbf (3 bytes). Re-review purpose if content changes. This admission grants no execution, production or economic authority.', 'task_refs': ['CH-btc-construction-blocker-repair-v1']},
    # CH-trade-chart-tab: offline precompute for the dashboard's Trade Chart tab.
    {
        "path": "scripts/analysis/build_resolver_overlay.py",
        "category": "DATA",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/charts/resolver_overlay.py"],
        "purpose": (
            "Precompute the CRTStateResolver per-bar track over a full M15 corpus "
            "(FeaturePipeline + CRTStateResolver, multi-minute pass) and cache it under "
            "results/charts/_resolver_cache/<INSTR>__<corpus_sha8>__<variant>/. "
            "src/control_plane/server.py's /api/chart_series endpoint (charts.chart_api."
            "chart_payload) reads this cache to render the dashboard's Trade Chart tab "
            "resolver ribbon; it NEVER computes the track in-request. The cache is keyed "
            "on the corpus's sha256, so re-run this after the corpus file changes."
        ),
        "task_refs": ["CH-trade-chart-tab", "F-069", "SITS"],
        "notes": (
            "Thin wrapper — all logic lives in src/charts/resolver_overlay.py (PR-6 "
            "pattern). Descriptive only, no economic claim, no G001, no promotion "
            "(CLAUDE.md §6.5). The resolver track is a DIFFERENT CONSTRUCTION from the "
            "engine (spine) track the same tab also shows — F-069 measured only 88.16% "
            "agreement / 10.77% EXPANSION recall between the two; never merge them."
        ),
    },
    # Semantic OS v2 meaning plane: integration run (engine observed bar by bar vs concept contracts).
    {
        "path": "scripts/governance/semantic_os_integration.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": [
            "src/semantics/integration/observe.py",
            "src/semantics/integration/checks.py",
            "src/semantics/integration/report.py",
        ],
        "purpose": (
            "Semantic OS integration run: runs the real backtest twice on one XAUUSD corpus "
            "(default the one-month slice), refuses to judge unless the observed and plain "
            "event streams are identical, then compares every observed bar with the v2 concept "
            "contracts (AGREE / EXPECTED_DIVERGENCE / UNEXPLAINED / NOT_CHECKABLE) and writes "
            "results/semantic_os_integration/<stamp>/ with a D-level table per concept."
        ),
        "task_refs": ["SEMANTIC_OS_V2_MEANING_PLANE", "SITS"],
        "notes": (
            "Thin wrapper — logic lives in src/semantics/integration/. Observation only: the "
            "engine is wrapped per instance, never edited. Not a performance run: no P&L, "
            "expectancy or win rate. Meaning authority only (CLAUDE.md §6.5/§6.6)."
        ),
    },
    # Semantic OS v2 R1-C: deterministic trade-exercising corpus window for the integration run.
    {
        "path": "scripts/governance/semantic_os_trade_window.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/semantics/integration/select_window.py"],
        "purpose": (
            "R1-C: from a plain full-corpus XAUUSD backtest (engine trades CSV + events.jsonl only, "
            "never a Semantic OS verdict) pick the smallest contiguous window with the widest trade "
            "lifecycle coverage (trade, LONG, SHORT, stop exit, TP1, TP2, >=2 trades), cut it "
            "verbatim to data/mt5/XAUUSD_W<start>-to-<end>.csv, verify the engine reproduces the "
            "same trades on the slice, and write results/semantic_os_integration/r1c_scan/selection.json."
        ),
        "task_refs": ["SEMANTIC_OS_V2_MEANING_PLANE", "R1-C", "SITS"],
        "notes": (
            "Thin wrapper — logic lives in src/semantics/integration/select_window.py. Selection "
            "provenance is engine output only, so the integration experiment is not contaminated "
            "by its own verdicts. No P&L is read or reported."
        ),
    },
    # CH-semantic-os-v2: Semantic OS build 1 (L1 concept/boundary/journey registry).
    {
        "path": "scripts/governance/seed_semantic_os.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/governance/semantic_os.py"],
        "purpose": (
            "Compile the hand-authored Semantic OS YAMLs (docs/governance/semantic_os/"
            "concepts|boundaries|journeys.yaml — the PRIMARY truth) into the gitignored "
            "data/semantic_os/*.jsonl projection. Validates all 14 graph-integrity "
            "checks first and refuses to write on any error. Pinned timestamps make "
            "reruns byte-identical (pinned by tests/test_semantic_os.py)."
        ),
        "task_refs": ["CH-semantic-os-v2", "SITS"],
        "notes": (
            "Thin wrapper — registry/validator logic lives in src/governance/semantic_os.py "
            "(PR-6 pattern). ADVISORY authority only (CLAUDE.md §6.5): grants no production "
            "authority."
        ),
    },
    {
        "path": "scripts/governance/enrich_workbooks_with_semantic_identity.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": (
            "Append Semantic File Identity columns (Semantic ID / Semantic Name / Filename "
            "Semantic Status / Identity Tier / Identity Provenance) to scripts_business_"
            "functionality.xlsx and results/analysis/src_business_functionality.xlsx, and a "
            "Covers-Semantic-ID coverage pointer (derived from Referred files) to docs/analysis/"
            "tests_functionality_inventory.xlsx. Reads the GENERATED data/semantic_os/"
            "file_identities.jsonl projection (fails loudly if absent). Additive-only: never "
            "renames a file, never touches columns A-C/A-F, idempotent column reuse on rerun."
        ),
        "task_refs": ["CH-semantic-file-identity", "SITS"],
        "notes": (
            "Part of the Semantic File Identity Layer — see docs/governance/"
            "SEMANTIC_FILE_IDENTITY_REPORT.md. ADVISORY authority only (CLAUDE.md §6.5): "
            "grants no rename/promotion/production authority."
        ),
    },
    {
        "path": "scripts/research/crt_resolver_economic_comparison.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "One-off economic comparison: CRTStateResolver (EXPANSION-entry, "
            "relaxed trigger, no execution authority) vs BacktestRunner's real "
            "ExecutionEngine.build_trade() trades. Descriptive only — see F-069 "
            "for why resolver EXECUTION-rule trades are structurally impossible; "
            "both arms report INSUFFICIENT (n<15) for any economic conclusion."
        ),
        "task_refs": ["F-069", "SITS"],
        "notes": "wontfix:reason=research economic comparison, no promotion authority, n expected tiny",
    },
    {
        "path": "scripts/research/run_candidate_comparison.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "ttl_days": 90,
        "purpose": (
            "Thin CLI over research.candidate_comparison.run: prices every-bar, structural and "
            "soft-confirmation candidates at a fixed 1xATR stop / 2xATR target (FM-074 "
            "atr_14_raw, 40-bar horizon, same-bar touches ambiguous) and walks the engine's own "
            "CRT exit policy. Gross R, diagnostic only, no promotion authority."
        ),
        "task_refs": ["SITS"],
        "notes": "wontfix:reason=research comparison, no promotion authority",
    },
    # EPIC-84 F2: census of every silent default / fallback in src/ (no-defaults rule 2026-09-28).
    {
        "path": "scripts/analysis/config_fallback_census.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "AST census of every site in src/ where a value can come from a code literal instead "
            "of a loaded config (.get/getattr defaults, DEFAULT_* merges, `or` literals, "
            "config-dataclass field defaults, env defaults), classified CONFIG/PARAM_DEFAULT/ENV/"
            "DATA/UNCLASSIFIED. Writes docs/research-readiness/config-fallback-census.{json,md}; "
            "the EPIC-84 lane work list and (Wave 2) the blocking ratchet input."
        ),
        "task_refs": ["EPIC-84", "SITS"],
        "notes": "wontfix:reason=read-only census, no economic claim, no promotion authority",
    },
    # EPIC-83 STORY-83.6 (WP-F): five-way parity of the v5 shadow config vs the active config.
    {
        "path": "scripts/research/parity_v5.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "Five-way XAUUSD parity of configs/production/v5_htfcrt_sot_dual_k23_2026_09 vs the "
            "active v2_htfcrt_2026_08: trade ledger, engine events/telemetry, resolver states.csv, "
            "layer_trace, oracle labels. Each arm runs in its own isolated_config_root (own "
            "ACTIVE_VERSION copy); reuses v3_config_parity.compare. Declared/volatile fields: "
            "config_hash, run_id, artifact_timestamp, resolver meta built_at/corpus_path, "
            "execution_intent_id (uuid minted per trade)."
        ),
        "task_refs": ["STORY-83.6", "EPIC-83", "SITS"],
        "notes": "wontfix:reason=parity instrument only, no economic claim, no promotion authority",
    },
    {
        "path": "scripts/governance/construction_protocol.py",
        "implementation_status": "ACCEPTED_COLOCATED",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "logic_in_script": True,
        "purpose": (
            "Gate-6 construction protocol validator "
            "(accepted colocated governance tooling — not a thin wrapper)."
        ),
        "notes": (
            "Logic intentionally under scripts/governance/; listed in "
            "docs/governance/script_colocated_allowlist.json."
        ),
        "task_refs": ["SITS", "Gate-6"],
    },
    # F-069 program: CRT Semantic Parity (CRTStateResolver vs BacktestRunner, config-only)
    {
        "path": "scripts/research/crt_state_confusion_matrix.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "Bar-aligned CRT resolver-vs-engine confusion-matrix instrument. Extended "
            "this session (F-069) with an explicit injection axis (none/reset/state_to/"
            "full — 'none' is config-only, the program's primary metric), a reusable "
            "run_once()/prepare_engine_context() core, and an enriched-frame cache seam "
            "for sweep reuse. Was pre-existing untracked (GRANDFATHER_UNCLASSIFIED stub "
            "SCR-259, created 2026-08-02); reclassified with a real purpose here."
        ),
        "task_refs": ["F-069", "SITS"],
        "notes": "wontfix:reason=research instrument, extended not extracted; no promotion authority",
    },
    {
        "path": "scripts/research/crt_parity_sweep.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "Stage A/B sweep driver for CRT semantic parity: coordinate-descent over "
            "resolver-only config (Stage A) and one-way engine-sensitivity diagnostic "
            "(Stage B). Never writes to a tracked config path (F-069)."
        ),
        "task_refs": ["F-069", "SITS"],
        "notes": "wontfix:reason=research sweep driver for F-069, no promotion authority",
    },
    {
        "path": "scripts/research/crt_parity_classifier.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "Pure mismatch classifier (A/B/C/D taxonomy) for CRT semantic parity "
            "confusion-matrix cells; zero I/O, synthetically drivable (F-069)."
        ),
        "task_refs": ["F-069", "SITS"],
        "notes": "wontfix:reason=pure research diagnostic for F-069, reused by Phase-2 vision program",
    },
    {
        "path": "scripts/research/crt_parity_report.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "Generates reports/crt_semantic_parity_report.md from the Stage-A sweep "
            "ledger + crt_parity_classifier.py classifications (F-069)."
        ),
        "task_refs": ["F-069", "SITS"],
        "notes": "wontfix:reason=research report generator for F-069",
    },
    # PR-5 curated TTL debt tracking
    {
        "path": "scripts/analysis/rr_confidence_probe.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": "In-sample RR Mahalanobis confidence distribution probe (F-044).",
        "task_refs": ["F-044", "SITS"],
        "notes": (
            "wontfix:reason=research diagnostic for F-044 gate mis-scale; "
            "no extract until rr_fusion re-enabled under §6.5"
        ),
    },
    # Pre-existing untracked one-shot inventory tools, swept into scope by this session's
    # full-repo `--write-stubs` regeneration (working tree has known untracked divergence —
    # see project_untracked_tree_divergence memory). Not authored this session; purposes
    # below are restated verbatim from each script's own docstring, not invented.
    {
        "path": "_scripts_functionality_export.py",
        "category": "MAINTENANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "purpose": "One-shot exporter: scripts/**/*.py -> Excel (name, summary, project imports).",
        "task_refs": ["SITS"],
        "notes": "wontfix:reason=repo-root one-shot inventory tool, pre-existing untracked",
    },
    {
        "path": "scripts/analysis/src_business_functionality_inventory.py",
        "category": "MAINTENANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "purpose": "Inventory business functionality of every src/**/*.py file -> xlsx.",
        "task_refs": ["SITS"],
        "notes": "wontfix:reason=one-shot inventory tool, pre-existing untracked",
    },
    {
        "path": "scripts/analysis/test_functionality_excel.py",
        "category": "MAINTENANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "purpose": "Build an Excel inventory of tests/**/*.py business functionality (read-only).",
        "task_refs": ["SITS"],
        "notes": "wontfix:reason=one-shot inventory tool, pre-existing untracked",
    },
    {
        "path": "scripts/analysis/research_workflow_census.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/study/registry.py"],
        "tests": ["tests/research/test_study_registry.py"],
        "purpose": "Regenerate/check the study registry: every research, training and analysis script with its workflow (W1-W10), stages, data loading and envelope status (AST only).",
        "task_refs": ["SITS", "CH-study-envelope-20261119"],
        "notes": "",
    },
    {
        "path": "scripts/maintenance/record_test_timings.py",
        "category": "MAINTENANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/study/test_timing.py"],
        "tests": ["tests/research/test_test_timing.py"],
        "purpose": "Measure per-test-class run time from pytest JUnit output and record it in docs/reference/test-class-timings.json, flagging slow classes.",
        "task_refs": ["SITS", "CH-study-envelope-20261119"],
        "notes": "",
    },
    {
        "path": "scripts/analysis/soft_conf_ema_double_update_probe.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "OBSERVATION_ONLY probe (F-067): measures the CRT soft-confirmation double "
            "EngineState.update_emas call — spread-compression magnitude + tier-flip count "
            "on XAUUSD, no src/ edit."
        ),
        "task_refs": ["F-067", "SEM-006", "SITS"],
        "notes": (
            "wontfix:reason=research diagnostic pending a separate BEHAVIOR_CHANGE_AUTHORIZED "
            "decision on whether to remove the duplicate update_emas call; no extract until then"
        ),
    },
    {
        "path": "scripts/analysis/build_equation_map.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "Read-only joined equation map (user design 2026-11-02): FM formulas, CRT feature "
            "states and state rules, walk cards, S1-S17 strategy conditions (AST of compute), "
            "account and exit equations, with links and gaps; writes results/equation_map/ "
            "JSON + HTML page. Reference evaluator: src/research/equation_chain.py. --publish writes the "
            "tracked, reproducible HtmlArtifacts/equation_map.html (no timestamp / local GPU status), linked "
            "both ways with the generated FM definition pages; --check-published exits 1 when it is stale."
        ),
        "task_refs": ["SITS", "Definition pages from registry 2026-11-04"],
        "tests": ["tests/test_equation_chain.py", "tests/test_equation_map_published.py"],
        "notes": "wontfix:reason=research navigation tool; logic is extraction only, no runtime consumer",
    },
    {
        "path": "scripts/analysis/set2_consumer_scale_probe.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "OBSERVATION_ONLY probe (F-061/F-064/F-109, Set-2 consumer-scale program): runs a XAUUSD "
            "M15 window through FeaturePipeline under both normalization_basis values and reports "
            "regime / breakout / vol-score / kernel distributions; changes no config or code."
        ),
        "task_refs": ["F-061", "F-064", "F-109", "SITS"],
        "notes": (
            "wontfix:reason=before/after measurement instrument for the 2026-10-07 basis activation; "
            "no extract until a second consumer needs it"
        ),
    },
    {
        "path": "scripts/analysis/training_live_parity.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 180,
        "purpose": (
            "OBSERVATION_ONLY training/live parity probe (F-131): feeds batch FeaturePipeline rows "
            "through live_engine_hook -> FeatureStore (warmed with the batch warm-up bars) and "
            "reports every canonical feature that differs; exits 1 on any mismatch. Writes only --out."
        ),
        "task_refs": ["F-131", "SITS"],
        "tests": ["tests/test_training_live_parity.py"],
        "notes": (
            "wontfix:reason=measurement instrument for the live boundary; run_parity is imported by "
            "its floor test, no runtime consumer"
        ),
    },
    {
        "path": "scripts/analysis/crt_canonical_ema_f_mom_delta_probe.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 180,
        "purpose": (
            "OBSERVATION_ONLY (F-132): on the same XAUUSD M15 bars, compares the CRT soft-confirmation "
            "momentum input f_mom under the old engine EMA(2/5) and the canonical FM-043/FM-044 (9/21) "
            "that CRT now consumes; prints sign agreement and f_mom distributions. Writes nothing."
        ),
        "task_refs": ["F-132", "CH-crt-canonical-ema-20261021", "SITS"],
        "notes": (
            "wontfix:reason=one-shot measurement of the canonical-EMA adoption; no extract until a "
            "second consumer needs it"
        ),
    },
    # 2026-11-16: hand-execution sheet for the active account (automated orders are not allowed).
    {
        "path": "scripts/live/hand_execution_sheet.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/hand_execution.py"],
        "purpose": (
            "Prints the hand-execution sheet for one finished backtest_v2 run: the trade the engine "
            "path left open on the last closed bar (direction, entry reference, stop, TP2 read from "
            "the run's TRADE_OPENED event), lots from core.position_sizing.size_trade_lots for the "
            "active account, and core.firm_rules.admission on the account's current equity and "
            "today's closed result. Places no order; writes only when --out is given."
        ),
        "task_refs": ["SITS"],
    },
    {
        "path": "scripts/research/crt_range_rebuild_probe.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "OBSERVATION_ONLY probe: classifies residual SWEEP<->RANGE disagreement after B1 "
            "by comparing an engine-like reconstructed active_range against CRTStateResolver's "
            "range memory. Does not modify production spine or defaults."
        ),
        "task_refs": ["SITS"],
        "notes": (
            "wontfix:reason=pre-existing untracked one-shot probe, incidentally swept in by a "
            "later --write-stubs census; not authored in this session, purpose restated from "
            "its own docstring"
        ),
    },
    {
        "path": "scripts/research/xauusd_mt5_cost_calibration.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "ZONE-X O-1 diagnostic: extracts real spread/commission/slippage/swap for XAUUSD "
            "from a locally running MT5 terminal. READ-ONLY, never places or modifies an order."
        ),
        "task_refs": ["SITS"],
        "notes": (
            "wontfix:reason=pre-existing untracked research diagnostic, incidentally swept in "
            "by a later --write-stubs census; not authored in this session; requires a local "
            "MT5 desktop terminal, not CI-runnable"
        ),
    },
    {
        "path": "scripts/research/xauusd_mt5_cost_seed_stops.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "ZONE-X O-1 DEMO-ONLY helper: places near-market STOP orders on XAUUSD so a "
            "companion script can measure stop-order fill vs requested price. Multi-layer "
            "demo-account safety gate (trade_mode re-check, account-hash pin, lot cap, "
            "symbol allowlist, cleanup of MAGIC-tagged orders/positions)."
        ),
        "task_refs": ["SITS"],
        "notes": (
            "wontfix:reason=pre-existing untracked demo-only helper, incidentally swept in by "
            "a later --write-stubs census; not authored in this session; never runs on real "
            "accounts, not CI-runnable"
        ),
    },
    {
        "path": "scripts/research/zone_x_o4_gap_study.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": (
            "ZONE-X O-4 DESCRIPTIVE gap-penalty study: on XAUUSD M15, how realized adverse "
            "excursion compares to nominal stop distance when a stop resolves on a bar that "
            "gaps from the prior close. Does not seek region class X, unseal the test year, "
            "or grant production/ontology authority."
        ),
        "task_refs": ["SITS"],
        "notes": (
            "wontfix:reason=pre-existing untracked descriptive study, incidentally swept in "
            "by a later --write-stubs census; not authored in this session, purpose restated "
            "from its own docstring"
        ),
    },
    {
        "path": "scripts/research/gate_measurement_m_gate_01.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 180,
        "purpose": (
            "M-GATE-01 SCOPE measurement (authority: NONE): two-arm gate-OFF vs gate-ON "
            "re-measurement of the CRT spine via ProductionSpineSource, quantifying the "
            "F-037 (pre-2026-07-23, gate-OFF) vs F-058 (active config, gate-ON) epoch delta "
            "across crypto majors, with a hard non-vacuity guard on EngineRunner.run() call "
            "count and reconciliation against F-037's recorded 13->11 / 7->6 figures."
        ),
        "task_refs": ["F-037", "F-058", "RF-CRT-STRUCTURE", "SITS"],
        "notes": (
            "wontfix:reason=research measurement runner, no extract; reuses "
            "ProductionSpineSource unmodified, writes results/research/"
            "gate_measurement_2026_08_06/summary.json"
        ),
    },
    {
        "path": "scripts/governance/crt_config_construction_census.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 180,
        "purpose": (
            "P1 OBSERVE census of CRTConfig construction: static AST scan for "
            "ConfigBuilder.build / load_prod_config_from_registry / CRTConfig( call sites, "
            "plus an optional live three-way SCHEMA / ROUTER_BASE / PRODUCTION_MERGED "
            "fingerprint demonstrating the F-057 programmatic split-brain. Does not "
            "fail-closed. Protocol: docs/governance/CRT_CONFIG_CONSTRUCTION_PROTOCOL.md"
        ),
        "task_refs": ["F-057", "SITS"],
        "notes": (
            "wontfix:reason=pre-existing untracked governance census, appeared on disk "
            "mid-session 2026-08-06 and was incidentally swept in by a --write-stubs run; "
            "NOT authored by that session, purpose restated verbatim from its own docstring"
        ),
    },
    {
        "path": "scripts/governance/validation_access_cli.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 180,
        "purpose": (
            "VA-XAUUSD-M15 dual-surface validation access: Surface A human CLI ladder "
            "(stdout + ladder_cli.md), Surface B LLM evidence pack under "
            "results/validation_access/xauusd_m15/<run_id>/, gated in S -> I -> F -> E "
            "sequence. Authority: access/packaging only — no promotion. Design freeze: "
            "docs/governance/VALIDATION_ACCESS_VA_XAUUSD_M15.md"
        ),
        "task_refs": ["SITS"],
        "notes": (
            "wontfix:reason=pre-existing untracked governance access CLI, appeared on disk "
            "mid-session 2026-08-06 and was incidentally swept in by a --write-stubs run; "
            "NOT authored by that session, purpose restated verbatim from its own docstring"
        ),
    },
    {
        "path": "scripts/governance/_build_doc_tracking_index.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 180,
        "purpose": (
            "Build DOC_TRACKING_INDEX.xlsx — a metadata-only inventory of docs/ (path, "
            "topic bucket, mtime), explicitly performing no content reads."
        ),
        "task_refs": ["SITS"],
        "notes": (
            "wontfix:reason=pre-existing untracked doc-inventory generator, appeared on disk "
            "mid-session 2026-08-06 and was incidentally swept in by a --write-stubs run; "
            "NOT authored by that session, purpose restated verbatim from its own docstring"
        ),
    },
    {
        "path": "scripts/analysis/feature_math_lint.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 180,
        "purpose": "Ownership lint for feature-math re-derivation (semantics-not-syntax).",
        "task_refs": ["F-047", "SITS"],
        "dest_modules": ["src/features/registry/", "scripts/analysis/feature_math_lint.py"],
        "notes": (
            "Promotion plan: keep as governed analysis CLI; core lint rules already "
            "mirrored under features registry floors — no further extract required."
        ),
    },
    {
        "path": "scripts/analysis/behavior_census.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 180,
        "purpose": "AST behavior-census for config-first maturity (HARD_CODED→CONFIG_DRIVEN).",
        "task_refs": ["SITS", "config-first"],
        "dest_modules": ["scripts/analysis/behavior_census.py"],
        "notes": (
            "Promotion plan: analysis entry point stays in scripts/; maturity pins live "
            "in tests/test_behavior_census.py."
        ),
    },
    {
        "path": "scripts/analysis/gate2b_adjudication.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": "Gate-2b feature-math divergence adjudication ledger helper.",
        "task_refs": ["F-047", "SITS"],
        "notes": (
            "wontfix:reason=point-in-time adjudication artifact generator; "
            "durable ledger is docs/analysis/feature-math-divergence-adjudication.md"
        ),
    },
    {
        "path": "scripts/analysis/zone_assignment_parity_probe.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "ttl_days": 90,
        "purpose": "ZoneGate assignment parity probe (F-041 runtime↔label).",
        "task_refs": ["F-041", "SITS"],
        "notes": (
            "wontfix:reason=one-shot parity probe; ZoneGate lineage is AUDITED not CLOSED"
        ),
    },
    # PR-6 extract wave — SITS cores productized under src/governance/
    {
        "path": "scripts/analysis/script_census.py",
        "category": "CANONICAL_CLI",
        "lifecycle": "ACTIVE",
        "implementation_status": "TESTED",
        "logic_in_script": False,
        "control_plane_id": "governance.script_census",
        "purpose": "Thin CLI for SITS census; core in src/governance/script_census.py.",
        "dest_modules": ["src/governance/script_census.py"],
        "tests": ["tests/test_script_registry.py"],
        "task_refs": ["SITS", "PR-6"],
        "notes": (
            "PR-6 extract: discover_paths/write_stubs moved to src/governance/script_census.py; "
            "this file is thin argparse only."
        ),
    },
    {
        "path": "scripts/analysis/module_census.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "TESTED",
        "logic_in_script": False,
        "purpose": (
            "Module attribution census: enumerate src/**/*.py and report closure-surface "
            "coverage; core in src/governance/module_census.py."
        ),
        "dest_modules": [
            "src/governance/module_census.py",
            "src/governance/module_attribution.py",
        ],
        "tests": ["tests/test_module_attribution.py"],
        "task_refs": ["SITS", "CLOSURE-100"],
        "notes": (
            "Phase 1 of the module attribution ledger. Enumeration is enforced hard; "
            "attribution is a monotonic ratchet (see tests/test_module_attribution.py)."
        ),
    },
    {
        "path": "scripts/governance/seed_script_registry.py",
        "category": "CANONICAL_CLI",
        "lifecycle": "ACTIVE",
        "implementation_status": "TESTED",
        "logic_in_script": False,
        "control_plane_id": "governance.seed_script_registry",
        "purpose": "Thin CLI + PRIMARY overlays; merge engine in src/governance/script_seed.py.",
        "dest_modules": ["src/governance/script_seed.py"],
        "tests": ["tests/test_script_registry.py"],
        "task_refs": ["SITS", "PR-6"],
        "notes": (
            "PR-6 extract: apply_overlays/build_records moved to src/governance/script_seed.py; "
            "OVERLAYS list remains PRIMARY here."
        ),
    },
    {
        "path": "scripts/governance/query_scripts.py",
        "category": "CANONICAL_CLI",
        "lifecycle": "ACTIVE",
        "implementation_status": "WIRED",
        "logic_in_script": False,
        "control_plane_id": "governance.query_scripts",
        "purpose": "Thin CLI over ScriptRegistry query/debt/parity APIs.",
        "dest_modules": ["src/governance/script_registry.py"],
        "tests": ["tests/test_script_registry.py"],
        "task_refs": ["SITS", "PR-6"],
        "notes": (
            "PR-6: query surface already library-backed by ScriptRegistry; CLI is argparse only."
        ),
    },
    # -- CH-trace-parquet-duckdb-query: DuckDB over Trace/research Parquet sidecars --
    {
        "path": "scripts/analysis/query_trace.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [
            "src/utils/duckdb_query.py",
            "src/utils/parquet_store.py",
            "scripts/maintenance/jsonl_to_parquet.py",
        ],
        "config_keys": [],
        "purpose": (
            "READ-ONLY DuckDB query surface over Trace/research Parquet projections "
            "(crt_construction, crt_telemetry, events, opportunities, clean_labels, "
            "bar_structure) via src/utils/duckdb_query.open_views. JSONL remains system "
            "of record; projections are regenerable sidecars from jsonl_to_parquet. "
            "Accepts --list / --family / --sql. DESCRIPTIVE ONLY; no p-value/verdict/"
            "economic claim. Does not replace query_decision_atlas.py."
        ),
    },

    # -- 2026-09-14 research-framework consolidation Phase 0: archive ledger verifier --
    {
        "path": "scripts/maintenance/verify_archive_manifests.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/governance/archive_manifest.py"],
        "config_keys": [],
        "tests": ["tests/governance/test_archive_manifests.py"],
        "purpose": (
            "Archive ledger verifier (zero-loss promise of the research-framework consolidation): "
            "every file under archive/ must be named by a SHA-256-matching archive-copy manifest row, "
            "no live original may disappear, every batch dir must be in archive/ARCHIVE_INDEX.md. "
            "`backfill [--apply]` appends rows for archived files that have none (append-only). "
            "Thin CLI; logic in src/governance/archive_manifest.py. Grants no authority."
        ),
    },

    # -- 2026-09-09 overlay clear: classify census-fresh scripts (purpose ≠ GRANDFATHER_UNCLASSIFIED) --
    {
        "path": "scripts/analysis/analytics_evidence_class_census.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": (
            "EC-001 observation-only evidence-class census over analytics lineage rows "
            "(CORPUS_VERIFIED/CODE_VERIFIED/DECLARED_ONLY/UNKNOWN). Does not mutate either "
            "analytics registry."
        ),
        "task_refs": ["EC-001"],
    },
    {
        "path": "scripts/research/jse001_crt_context_join.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": (
            "JSE-001 measure-only: engine_state_asof vs joint-state membership (BNB-only). "
            "NOT a CRT claim; no L-003 doctrine reopen; no src/ edits."
        ),
        "task_refs": ["JSE-001"],
    },
    {
        "path": "scripts/research/jse002_engine_state_path_geometry.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": (
            "JSE-002 measure-only: does engine_state_asof predict path geometry (BNB-only). "
            "Same join as JSE-001; not CRT Context; no L-003 doctrine reopen."
        ),
        "task_refs": ["JSE-002"],
    },
    {
        "path": "scripts/research/jse003_engine_context_history_path_geometry.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": (
            "JSE-003 measure-only: engine_context_history vs path geometry (BNB-only). "
            "Compares asof-only baseline vs history features; not CRT unless declared."
        ),
        "task_refs": ["JSE-003"],
    },
    {
        "path": "scripts/research/l003h_trail_exit_transition_replay.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": (
            "L-003H measure-only candle replay for trail/exit transition events "
            "(standalone duplicate of scanner/forward_walk hooks). No src/ edits."
        ),
        "task_refs": ["L-003H"],
    },
    {
        "path": "scripts/research/l003i_trail_baseline_inversion.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": (
            "L-003I measure-only baseline direction / base-rate inversion derived from "
            "L-003H JSON artifact. No src/ edits."
        ),
        "task_refs": ["L-003I"],
    },
    {
        "path": "scripts/analysis/corpus_read_census.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": (
            "PHASE 0 census (single-corpus-read-seam program): AST scan of src/scripts/"
            "tools/tests for direct OHLCV-corpus reads (read_csv/read_excel/load_workbook/"
            "csv.reader/open), classified CORPUS/DERIVED/GATED/UNKNOWN via literal-path "
            "rules plus intra-function/self-attr taint tracing back to corpus_gate."
            "admit_corpus / dataset_registry.admit_csv_path. Read-only; writes only its "
            "own JSON manifest under docs/governance/build_manifests/. No src/ edits, no "
            "corpus mutation, no migration performed."
        ),
        "task_refs": ["CORPUS-READ-SEAM-P0"],
    },
    {
        "path": "scripts/analysis/corpus_read_lint.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": (
            "PHASE 3 enforcement (single-corpus-read-seam program): shrink-only ratchet "
            "over corpus_read_census.py's CORPUS/UNKNOWN findings against the frozen "
            "docs/governance/corpus_read_allowlist.json snapshot, matched by durable_key "
            "(AST-content hash, not line number). Fails only on a genuinely NEW direct "
            "corpus read; a migrated/reclassified site is reported SHRUNK, never a "
            "failure. --regenerate re-snapshots the allowlist after a real migration. "
            "Wired into scripts/maintenance/check_governance_invariants.py GREEN_FLOOR."
        ),
        "task_refs": ["CORPUS-READ-SEAM-P3"],
    },
    {
        "path": "scripts/research/derive_opportunity_rr_bands.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/opportunity_bands.py", "src/research/band_tables.py"],
        "purpose": (
            "Phase 1 of the layered-outcome-ontology plan: a READ-ONLY arithmetic deriver "
            "over an existing opportunity_scanner.py (SEM-037) run. Writes the sidecar "
            "opportunities_rr_bands.jsonl (registered STR-OPP-RR-BAND-SIDECAR, "
            "docs/governance/jsonl_claim_catalog.yaml) carrying exit_mechanism/trail_state/"
            "risk_distance/mfe_r/mae_r/exit_bounded_capture/capture_state/rr_band, every "
            "field CC-OPP-BAND-RESTATEMENT admissible and CC-OPP-BAND-NOT-ECONOMIC refuses "
            "any economic reading of. Does not re-simulate the kernel; does not touch the "
            "source file (verified: source sha256 unchanged, matches run_linkage_registry.json "
            "A1). Fails closed on an unknown outcome literal, a non-positive risk_distance, "
            "or an SL_HIT row with rr_achieved < -1.0 (adverse fill outside the documented "
            "arming identity) rather than silently mislabeling it."
        ),
        "task_refs": ["SEM-037", "SEM-020", "CC-OPP-BAND-RESTATEMENT", "SITS"],
        "notes": (
            "Thin wrapper — all classification logic lives in src/research/opportunity_bands.py "
            "and src/research/band_tables.py (PR-6 pattern). Descriptive only, no economic "
            "claim, no G001, no promotion (CLAUDE.md 6.5). economic_claims_allowed stays false "
            "on AN-PIPEB-STRAT-XAUUSD-M15-V1; this script does not change that."
        ),
    },

    # MC-STATEENTRY-XAUUSD-M15-V1 (2026-10-05): CRT engine transition events as entries.
    {
        "path": "scripts/research/state_entry_walk.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": [
            "src/research/state_entry/extract.py",
            "src/research/state_entry/walk.py",
            "src/research/state_entry/evaluate.py",
        ],
        "purpose": (
            "Measures every CRT ENGINE state-transition event (SWEEP, SHADOW_PENDING, "
            "DISPLACEMENT, EXPANSION, RETEST, the traded EXECUTION and the refused "
            "confirmations) as a hypothetical entry under multi_tp_walk (SEM-017) over "
            "4..480 forward bars, close-only exits primary and SL-first reference, with a "
            "70/30 chronological split, BH-FDR and long_only/random_entry controls. Reads "
            "one unmodified ACTIVE-config backtest's events.jsonl, joined to the corpus by "
            "timestamp."
        ),
        "task_refs": ["MC-STATEENTRY-XAUUSD-M15-V1", "SEM-017", "SITS"],
        "tests": ["tests/research/test_state_entry_walk.py"],
        "notes": (
            "Thin wrapper (PR-6 pattern). Diagnostic only: economic_claims_allowed false, "
            "no promotion, no G001, no ACTIVE_VERSION change (CLAUDE.md 6.5)."
        ),
    },

    # STORY-12.3: asset-coverage census + PRIMARY seed (P0, no src/ edit).
    {
        "path": "scripts/analysis/asset_writer_census.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "purpose": (
            "AST census of write-shaped calls in src/ and scripts/ "
            "(open in write mode, write_text, write_bytes, dump, to_csv, to_parquet, writelines). "
            "Emits the writer-symbol set the asset-coverage UNREGISTERED pin is checked against. "
            "Observation only. Does not register coverage rows and does not edit src/."
        ),
        "task_refs": ["STORY-12.3"],
        "tests": ["tests/test_asset_coverage.py"],
        "notes": (
            "P0 of docs/implementation_plan/run-trace-coverage-schema-2026-09-17.md. "
            "Stdout is JSONL. The count comment goes to stderr."
        ),
    },
    {
        "path": "scripts/governance/seed_asset_coverage.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "purpose": (
            "PRIMARY seed for asset_coverage_v1. Writes the eight hand rows RTC-001..RTC-008 "
            "(backtest writers plus the paper-rail audit writer) and fills evidence lines from the AST. "
            "data/asset_coverage.jsonl is generated. Do not hand-edit it."
        ),
        "task_refs": ["STORY-12.3"],
        "tests": ["tests/test_asset_coverage.py"],
        "notes": (
            "Register this script and scripts/analysis/asset_writer_census.py the same turn "
            "or the SITS disk-coverage floor fails."
        ),
    },
    # Market-language census: deterministic vocabulary extractor (S1..S8) for the
    # Run/Trace identity design — no new engineering words, every row is cited to an authority.
    {
        "path": "scripts/analysis/market_language_census.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "purpose": (
            "Deterministic read-only census of the EXISTING market-language vocabulary across "
            "the five authority files (market_ontology.yaml, market_crt_states.yaml, "
            "crt_state_identity.yaml, market_shapes.yaml, feature_schema.py) plus the trade "
            "sources (src/journal/schema.py, execution_planner.py, crt_engine_v2.py). Emits "
            "S1 feature schema, S2 four DISTINCT state vocabularies (crt_machine / "
            "feature_enum / smc_choch / trade_execution), S3 hierarchy, S4 trade schema, S5 "
            "traceable ontology, S6 exact + concept-token overlaps (e.g. the sweep 3+ way "
            "overlap), S7 orphans, S8 canonical vocabulary table to "
            "docs/research-readiness/market_language_census_report.json(.md). Never invents "
            "or normalises a word; used to fix the Run/Trace identity vocabulary."
        ),
        "task_refs": ["RUN-TRACE-IDENTITY", "MARKET-LANGUAGE-CENSUS"],
        "tests": [],
        "notes": (
            "Volatile (opinionated analysis report) surface — census output is not a governed "
            "schema, only a citation-backed inventory. No G001, no promotion, no production "
            "behaviour. See docs/governance/REPOSITORY_CONSTRUCTION_PROTOCOL.md."
        ),
    },
    # CH-identity-chain-closure-v1: Phase 3 closed identity chain, 7-invariant checker CLI.
    {
        "path": "scripts/governance/identity_chain_check.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": False,
        "dest_modules": ["src/governance/identity_chain.py", "src/governance/identity_spine.py"],
        "purpose": (
            "Thin CLI wrapper (report-only authority) over governance.identity_chain.check_run: "
            "verifies the 7 closed-identity-chain invariants (telemetry envelope uniformity, "
            "ACCEPTED lifecycle completeness, bar-clock monotonicity, trades<->lifecycle "
            "bidirectional closure, strict ACCEPTED.trade_id resolution across trades.csv AND "
            "L8 on the same bar_open_ts, L8 set closure, label provenance) across the Spine "
            "journal, Oracle labeler, layer-trace, and engine telemetry streams, joined only "
            "through the canonical bar-clock bridge (bar_identity.jsonl). --require-all treats "
            "every SKIP (an invariant whose input was not supplied) as a violation; without it, "
            "a partially-wired run can still exit 0, and the printed summary discloses that "
            "partiality explicitly (\"PARTIAL\") so the exit code is never misread alone."
        ),
        "task_refs": ["CH-identity-chain-closure-v1"],
        "tests": ["tests/test_identity_chain.py"],
        "notes": (
            "Grants nothing and changes nothing — verifies identity joins only, no market "
            "quantity. production_behavior_changed: NO."
        ),
    },

    # -- 2026-10-09 XAUUSD candle-theory / feature-decode session (scratchpad -> repo; rule + result in each docstring) --
    {
        "path": "scripts/research/xau_1009_pattern_pay_test.py",
        "category": "RESEARCH_RUNNER", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Exploratory: does each candle-pattern flag pay alone on XAUUSD M15 (1 ATR stop, 2 ATR target, 16 bars) vs random bars. Observation only.",
    },
    {
        "path": "scripts/research/xau_1009_pattern_info_test.py",
        "category": "RESEARCH_RUNNER", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Exploratory: do candle-pattern flags add information beyond random bars matched on hour, bar size and colour (XAUUSD M15). Observation only.",
    },
    {
        "path": "scripts/research/xau_1009_h4_next_high_walk.py",
        "category": "RESEARCH_RUNNER", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Exploratory: every XAUUSD H4 bar walked forward with the stop at its own low/high; best move before the stop, by pattern, vs same-stop-size bars.",
    },
    {
        "path": "scripts/research/xau_1009_mt5_page_extract.py",
        "category": "DIAGNOSTIC", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Helper: prints the data embedded in a saved XAUUSD Bar Features artifact page (path as argv[1]). Read-only.",
    },
    {
        "path": "scripts/research/xau_1009_prereg_h4_lowerwick_3r.py",
        "category": "RESEARCH_RUNNER", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Pre-registered: H4 pin_lower|hammer long, stop bar low, 3R; out-of-sample 22 May-6 Oct 2026. Result INSUFFICIENT (n=14). Do not re-tune on those months.",
    },
    {
        "path": "scripts/research/xau_1009_prereg_h1_pdl_sweep_3r.py",
        "category": "RESEARCH_RUNNER", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Pre-registered: H1 sweep of prior-day low closing back above, long, 3R; out-of-sample 22 May-6 Oct 2026. Result FAIL (n=67, -0.26R).",
    },
    {
        "path": "scripts/research/xau_1009_prereg_feature_direction_decode.py",
        "category": "RESEARCH_RUNNER", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Pre-registered: all 67 canonical features vs next-4h H1 direction, walk-forward boosted + tree. Result NOT FOUND (AUC 0.496).",
    },
    {
        "path": "scripts/research/xau_1009_prereg_range_decode.py",
        "category": "RESEARCH_RUNNER", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Pre-registered: do 67 features predict next-4h range beyond a 5-feature volatility/time baseline. Result NO ADDED INFORMATION (baseline R^2 0.38).",
    },
    {
        "path": "scripts/research/xau_1009_prereg_vol_sizing.py",
        "category": "RESEARCH_RUNNER", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Pre-registered: long gold in 4h blocks, constant vs forecast-range vs 1/ATR sizing. Result SIZING HELPS (Sharpe 0.008 -> 0.037; 1/ATR alone 0.040). No authority.",
    },
    {
        "path": "scripts/research/xau_1009_winner_feature_repeat.py",
        "category": "RESEARCH_RUNNER", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Descriptive: do the 67 feature values of winning H4 lower-wick 3R trades repeat (per-feature AUC vs shuffle max; nearest-neighbour share)? Hindsight by construction, no rule.",
    },
    {
        "path": "scripts/research/sujan_trade_decode.py",
        "category": "DIAGNOSTIC", "lifecycle": "ACTIVE", "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "purpose": "Read-only: candidate levels for Sujan's 2026-09-25 XAU chart (red lines vs week/day opens, 1H C1/C2 around BUY 4276.30). Candidates only, UNVALIDATED; drift log Record 9. No authority.",
    },
    {
        "path": "scripts/data/mt5_history_probe.py",
        "category": "DATA",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "purpose": (
            "Program 12 Step 2a: read-only MT5 history-availability probe. Per symbol x "
            "timeframe: resolved broker symbol, earliest/latest bar (broker-server time), bar "
            "count, Max-bars truncation flag, gap histogram; per symbol: digits, point, spread, "
            "contract size, recent tick count, broker clock offset. Writes a JSON report only."
        ),
        "task_refs": ["Program-12"],
        "notes": (
            "wontfix:reason=one-shot external-data probe; runs only on Windows with a "
            "MetaTrader 5 terminal. Writes no market data. production_behavior_changed: NO."
        ),
    },
    {
        "path": "scripts/research/program12_parity_one_month.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/timeframe_ladder/parity.py"],
        "purpose": (
            "Program 12 Slice 1: one-month XAUUSD projector parity. Loads "
            "data/XAUUSD_M15.csv by explicit path (no CandleLoader / admit_csv_path), "
            "projects H1/H4 with research.resample, compares to native H1/H4 on "
            "2026-07-07..2026-08-06 using the F-080 method (exact OHLC; daily-open "
            "slot classified). Certifies the projector. Not the ladder population."
        ),
        "task_refs": ["Program-12", "CH-program12-step2a", "F-080"],
        "tests": ["tests/research/test_program12_parity_one_month.py"],
        "notes": (
            "Thin CLI. production_behavior_changed: NO. Grants no G001. Native HTF "
            "stays FORENSIC."
        ),
    },
    {
        "path": "scripts/research/timeframe_ladder.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": [
            "src/research/timeframe_ladder/run.py",
            "src/research/timeframe_ladder/config_clone.py",
            "src/research/timeframe_ladder/stop_floor.py",
            "src/research/timeframe_ladder/clusters.py",
            "src/research/timeframe_ladder/controls.py",
        ],
        "purpose": (
            "Program 12 Slice 2: H1/H4 ladder on the sealed one-month XAUUSD parent. "
            "Loads data/XAUUSD_M15.csv by explicit path, projects with research.resample, "
            "writes ladder_bars.csv, declares that clock, and runs the research clone. "
            "Reports a funnel. Below 30 clusters the label is INSUFFICIENT."
        ),
        "task_refs": ["Program-12", "CH-program12-slice2"],
        "tests": ["tests/research/test_timeframe_ladder.py"],
        "notes": (
            "Thin CLI. production_behavior_changed: NO. Grants no G001. "
            "economic_claims_allowed stays false. No D1 ladder."
        ),
    },
    {
        "path": "scripts/research/btc_exit_fit.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/btc_exit_fit/run.py", "src/research/btc_exit_fit/walk.py"],
        "purpose": (
            "One-month BTCUSDT (2026-09-08..10-08) stop/target fit: every M15 bar and H4 signals "
            "walked on M15 over a 5x4x3 stop/target/horizon grid, each cell against the passive "
            "same-side hold (block bootstrap), then entry-feature AUC with BH-FDR on the best cell. "
            "Declaration hashed before results. Costs: gross, measured MT5 BTCUSD spread (lower "
            "bound), flat 12 bps. Writes results/btc_exit_fit/month_<utc>/."
        ),
        "task_refs": ["CH-btc-exit-fit-month-v1"],
        "tests": ["tests/research/test_btc_exit_fit.py"],
        "notes": "Thin CLI. Descriptive month, no holdout claim, no G001.",
    },
    {
        "path": "scripts/research/run_bar_pipeline.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": [
            "src/research/bar_pipeline/run.py",
            "src/research/bar_pipeline/htf.py",
            "src/research/bar_pipeline/fixed_rr.py",
            "src/research/bar_pipeline/engine_trace.py",
            "src/research/bar_pipeline/config_scope.py",
        ],
        "purpose": (
            "One repeatable research pass: corpus_store load -> CRT engine layer-trace run -> "
            "SEM-018 bar matrix (features + resolver/engine states) -> H1/H4/D1 layer joined by "
            "completion time -> fixed-RR oracle (multi_tp_walk + reference_walk twin, open-gap "
            "first, no timeout, UNRESOLVED kept). Writes results/bar_pipeline/<run>/. First used "
            "on the MT5 BTCUSD pool under the non-promoted v2_htfcrt_btcusd_shadow_2026_10."
        ),
        "task_refs": ["CH-bar-pipeline-v1"],
        "tests": ["tests/research/test_bar_pipeline.py"],
        "notes": (
            "Thin CLI. production_behavior_changed: NO. Gross R only (BTCUSD costs unmeasured). "
            "Grants no G001."
        ),
    },
    # Research Navigator v0.1 — read-only derived index over the research/documentation
    # source inventories (spec §11 Phase 1; SSOT ARCHITECTURE.md "read-only overlap map").
    {
        "path": "scripts/governance/nav_reconcile.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "purpose": (
            "Research Navigator Phase-1 source reconciliation (READ-ONLY). Reads the declared "
            "research/documentation inventories (DOC_TRACKING_INDEX.xlsx, "
            "RESEARCH_SCRIPTS_INTENT_TRACKER.csv, scripts_business_functionality.xlsx, "
            "Infrastructure Inventory.xlsx, optional SSOT inventory.jsonl) and emits a DERIVED "
            "index under data/nav_index/ (artifacts.jsonl, relationships.jsonl, "
            "reconciliation.json, index.html). Mutates no source workbook/document/config; joins ONLY on "
            "equal normalized full POSIX path (basename/semantic similarity = inferred_candidate, "
            "never a verified join); preserves conflicting identities; makes no economic/trading "
            "claim and no G001 assertion. Descriptive only (CLAUDE.md §6.5)."
        ),
        "task_refs": ["Research Navigator v0.1", "SITS"],
        "tests": ["tests/test_nav_reconcile.py"],
        "notes": (
            "Self-contained governance CLI, logic genuinely in-script (dest_modules=[]). "
            "Read-only, production_behavior_changed: NO, no promotion. Derived outputs land under "
            "gitignored data/nav_index/ (not a governed surface), including a self-contained "
            "index.html that does not record decisions. Registered SCR-515."
        ),
    },
    # Definition pages (2026-11-04): four HtmlArtifacts registry views generated from their sources.
    {
        "path": "scripts/governance/build_definition_pages.py",
        "category": "GOVERNANCE",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "purpose": (
            "Generates HtmlArtifacts/fm_id_values.html, fm_schema_names_aliases_formulas.html, "
            "fm_formula_hardcoded_constants.html and mkt_semantic_formulas.html from "
            "configs/formulas/market_ontology.yaml, fm_review_ledger.yaml, concept_contracts.yaml and the "
            "active production config, so those pages cannot drift from the registry. --write rebuilds, "
            "--check exits 1 on a stale page. Each FM row links to HtmlArtifacts/equation_map.html (the trade "
            "flow that reads it). Keeps the shared research-nav strip verbatim. Reads sources "
            "only; makes no economic claim and no G001 assertion (CLAUDE.md §6.5)."
        ),
        "task_refs": ["Definition pages from registry 2026-11-04", "SITS"],
        "tests": ["tests/governance/test_definition_pages.py"],
        "notes": (
            "Self-contained page builder, logic in-script (dest_modules=[]). production_behavior_changed: NO. "
            "Writes only the four HtmlArtifacts pages it owns. Registered SCR-533."
        ),
    },
    # EPIC-85 L-C / STORY-85.3 — inline-literal threshold catalog + ratchet.
    {
        "path": "scripts/analysis/threshold_catalog.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "purpose": (
            "AST catalog of numeric literals in comparisons, arithmetic, call arguments, "
            "assignments and indexes across the wave-1 decision-chain modules. "
            "threshold_id is TH- plus the first 10 hex of sha256(fingerprint). "
            "search_range stays null (range_status UNDECLARED). The pin fails on a new "
            "fingerprint and reports a removed one without failing. Observation-only: "
            "does not edit src/, production config, or ontology. Grants no G001."
        ),
        "task_refs": ["STORY-85.3", "EPIC-85", "SITS"],
        "tests": ["tests/test_threshold_catalog.py"],
        "notes": (
            "Closes the behavior_census blind spot (named constants only). Pin lives at "
            "scripts/analysis/threshold_catalog.pin.json. BTCUSD checks DEFERRED at BASE "
            "75ef95ed (clock record uncommitted)."
        ),
    },
    # Equation validation (2026-10-29): one row per execution-equation term from a real run.
    {
        "path": "scripts/analysis/equation_validation.py",
        "category": "DIAGNOSTIC",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "purpose": (
            "Execution-equation validation (OBSERVATION ONLY). `run` executes the real "
            "BacktestRunner on a declared short XAUUSD window corpus exactly as backtest_v2.main "
            "builds it; `check` reads that run's manifest, summary, events and its rows of the "
            "shared layer trace, and emits one PASS/FAIL/NOT_REACHED row per EQ-T* term of "
            "docs/architecture/execution_state_equation.md. Never recomputes a formula: each "
            "check compares two values the real code wrote, or one against a real authority "
            "(VALID_TRANSITIONS, required_warmup_rows). No economic claim, no G001, no authority."
        ),
        "task_refs": ["execution_state_equation tracker", "SITS"],
        "tests": [],
        "notes": (
            "Outputs under results/equation_validation/<date>/. The shared layer-trace file is "
            "read only; this run's rows are cached beside the run as layer_trace.jsonl."
        ),
    },
    # Stack strategy searches (2026-11-24/25): full grid (F-139/F-140) and staged (F-141).
    {
        "path": "scripts/research/stack_search.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/study/stack_search.py"],
        "tests": ["tests/research/test_stack_search.py"],
        "purpose": (
            "Full-grid strategy search over the timeframe stack (context, setup, trigger) with the "
            "account D payout goal: --phase frames builds one train window's frames, --phase search "
            "runs over the frames runs. The holdout window is named but not read."
        ),
        "task_refs": ["SITS", "F-139", "F-140"],
        "notes": "Rule in src; the script keeps the train-freeze, input and account checks. Research only.",
    },
    {
        "path": "scripts/research/stack_staged.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/study/stack_staged.py"],
        "tests": ["tests/research/test_stack_staged.py"],
        "purpose": (
            "Staged stack search (window split, null-calibrated pass bars) over stack_search frames "
            "runs, with the account D payout goal. The holdout window is named but not read."
        ),
        "task_refs": ["SITS", "F-141"],
        "notes": "Reuses stack_search.py's train-freeze and account checks. Research only.",
    },
    {
        "path": "scripts/research/stack_staged_tree.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/study/stack_staged_tree.py"],
        "tests": ["tests/research/test_stack_staged_tree.py"],
        "purpose": (
            "Track A staged search (context, setup, CRT entry kind) on all train windows with a "
            "whole-tree rotation null, over stack_search frames runs, with the account D payout goal. "
            "The holdout window is named but not read."
        ),
        "task_refs": ["SITS"],
        "notes": "Reuses stack_search.py's train-freeze and account checks. Research only.",
    },
    # Timeframe stack + FM input selection (2026-11-20..23), classified 2026-11-29 (floor repair).
    {
        "path": "scripts/research/fm_input_selection.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/study/input_selection.py"],
        "tests": ["tests/research/test_input_selection.py"],
        "purpose": (
            "FM walk-through step 3: which per-candle inputs separate better trades from worse, with "
            "every-bar control entries and cross-validated input combinations, one train window per run."
        ),
        "task_refs": ["SITS"],
        "notes": "Rule in research.study.input_selection. Research only.",
    },
    {
        "path": "scripts/research/timeframe_stack.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/study/timeframe_stack.py"],
        "tests": ["tests/research/test_timeframe_stack.py"],
        "purpose": (
            "The five-timeframe bar and feature set (W1 D1 H4 H1 M15) of one study window: bars, "
            "features, the CRT engine per timeframe and its events walked as entries."
        ),
        "task_refs": ["SITS"],
        "notes": "Owner ruling 2026-11-20: every study run covers all five timeframes. Research only.",
    },
    {
        "path": "scripts/research/timeframe_stack_pooled.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "EXTRACTED_TO_SRC",
        "logic_in_script": False,
        "dest_modules": ["src/research/study/stack_pooled.py"],
        "tests": ["tests/research/test_stack_pooled.py"],
        "purpose": (
            "Option-B train/holdout for the five-timeframe stack: train phase reads only the train runs "
            "and reserves the holdout window without running it."
        ),
        "task_refs": ["SITS"],
        "notes": "Owner ruling 2026-11-23. Research only.",
    },
    # One-shot pre-registered entry probes (2026-11-29): F-145, F-146, F-147.
    {
        "path": "scripts/research/timing_flow_entry_probe.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "tests": [],
        "purpose": (
            "TFE-20261129 one-shot probe: gold daily-timing-flow entries vs the every-bar entry on "
            "stack_search frames; every run writes a manifest (script / input sha256, git commit)."
        ),
        "task_refs": ["SITS", "F-145"],
        "notes": "Pre-registered: docs/implementation_plan/timing-flow-entry-prereg-2026-11-29.md. Holdout not read. Research only.",
    },
    {
        "path": "scripts/research/buy_the_dip_probe.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "tests": [],
        "purpose": (
            "BTD-20261129 one-shot probe: first dip of the day inside a D1/W1 uptrend vs the every-bar "
            "long; reuses timing_flow_entry_probe.py loaders and checks."
        ),
        "task_refs": ["SITS", "F-146"],
        "notes": "Pre-registered: docs/implementation_plan/buy-the-dip-uptrend-prereg-2026-11-29.md. Holdout not read. Research only.",
    },
    {
        "path": "scripts/research/day_open_trend_probe.py",
        "category": "RESEARCH_RUNNER",
        "lifecycle": "ACTIVE",
        "implementation_status": "LOGIC_IN_SCRIPT",
        "logic_in_script": True,
        "dest_modules": [],
        "tests": [],
        "purpose": (
            "DOT-20261129 one-shot probe: long at the day open in a D1 uptrend with a D1-sized exit and "
            "a swap-matched control; refuses a second --period test run."
        ),
        "task_refs": ["SITS", "F-147"],
        "notes": "Pre-registered: docs/implementation_plan/day-open-d1-trend-long-prereg-2026-11-29.md. Holdout not read. Research only.",
    },
]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Seed data/script_registry.jsonl (SITS)")
    ap.add_argument("--stubs", default=str(DEFAULT_STUBS), help="PRIMARY stubs JSONL path")
    ap.add_argument("--out", default=str(OUT), help="Generated registry JSONL path")
    ap.add_argument(
        "--no-control-plane-link",
        action="store_true",
        help="Skip CommandSpec reverse-map (debug / unit isolation)",
    )
    args = ap.parse_args(argv)

    if args.no_control_plane_link:
        stubs = read_jsonl(Path(args.stubs)) if Path(args.stubs).exists() else []
        records = apply_overlays(stubs, OVERLAYS)
    else:
        records = build_records(
            Path(args.stubs),
            OVERLAYS,
            link_control_plane=True,
        )
    n = ScriptRegistry.dump(args.out, records)
    print(f"Seeded {n} script records -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
