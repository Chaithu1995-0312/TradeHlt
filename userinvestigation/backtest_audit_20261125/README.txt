Backtest edge audit 2026-11-25. Report: HtmlArtifacts/backtest_edge_audit_20261125.html
Run from the repository root with venv\Scripts\python.exe, in this order: ledger.py, audit_math.py, audit_tp2.py,
audit_wf.py, audit_wf.py correct, audit_checks.py, audit_regime_tp2.py (each writes next to itself).
audit_math.out is the as-studied run; audit_tp2.out is the TP2-only run. audit_checks.out and the regime/Kelly output
of audit_regime_tp2.py were printed to the console only. Research only.
Follow-up: ENGINE_EXIT_PROTOCOL.md, then engine_exit_run.py parity, then engine_exit_run.py pools (engine_exit_parity.json, engine_exit_pools.json/.out, engine_exit_pool.csv).
Component numerics: engine_numerics.py <empty scratch dir>, then engine_stats.py (engine_gate_calls.json/.csv, engine_scores_pool.csv, engine_stats.out). The CRT funnel and live-path counts were console only.
