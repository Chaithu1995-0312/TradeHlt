"""bar_pipeline — one repeatable research pass: candles -> features -> states -> oracle.

Built 2026-10-15 so an idea can be tested without a one-off script per study. It composes
EXISTING authorities and adds only two things that did not exist on this branch:

  * an HTF layer: H1/H4/D1 candles built from the execution (M15) corpus by the one
    merging authority (`research.resample`), each attached to M15 bars by the time it was
    COMPLETE (`available_at`), never by its open time;
  * a fixed-RR oracle for HTF signal candles (`fixed_rr`), walked on M15 through
    `multi_tp_walk` one bar at a time with an opening-quote prepass, with the independent
    `reference_walk` twin run on every candidate.

Stages (each is an existing authority unless marked NEW):
  1. load      `data_ingestion.corpus_store.load` (F-119 SSOT, F-120 UTC clock)
  2. features  `FeaturePipeline` (inside SEM-018 `build_bar_matrix`)
  3. states    `build_bar_matrix`: resolver `ontology_state`, engine `engine_state_after`
               (joined from a layer-trace run made by `engine_trace`), feature-state
               families, parent/HTF states
  4. htf       NEW `htf.build_htf_layer`
  5. oracle    NEW `fixed_rr.label_htf_candidates` (on `multi_tp_walk` + `reference_walk`)
  6. output    `run.run_pipeline` -> results/bar_pipeline/<run_id>/ + manifest

The design ideas for stage 5 (opening quotes settle first, SL-first inside a bar, no
artificial timeout, open-at-file-end kept UNRESOLVED) come from Codex's XAUUSD HTF RR grid
(`codex/crt-replay-match-design`, not merged). No code from that branch is used.

Research only. Writes nothing but its own run directory. Grants no authority (CLAUDE.md 6.5).
"""
