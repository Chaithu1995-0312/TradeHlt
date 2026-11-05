# 02 · Current State

> **GENERATED — do not edit by hand.** Regenerate with `python scripts/context/build_context.py` (the `Compile` trigger).
>
> A *derived view*, not a source of truth (MULTI_LLM_PROTOCOL.md §2: Shared Context is never authoritative on conflict). Edit the source, then re-Compile.
>
> **Sources:** configs/production/ACTIVE_VERSION, assistant_project.md, multi_llm/build_queue.jsonl


## Runtime truth (Tier 0)

- **ACTIVE_VERSION:** `v2_htfcrt_2026_08`  (branch-scoped — see CLAUDE.md §4.0)
- **git branch:** `lane/wp85-la`


## Recent SESSION LOG (last 5)

- **2026-10-15** — Plan: config-gated live SL anchor aligned to the backtest displacement anchor
  - next: User approval, then implement per the plan.
- **2026-10-15** — CH-live-sl-anchor: config-gated live SL anchor + shared CRT bar driver
  - next: User decision on activation; commit when asked.
- **2026-10-15 23:27 IST** — FM review rounds 1-4 adjudicated and registered (CH-fm-review-adjudication-20261015)
  - next: Owner review of the 92 unresolved names; collect Gemini's round-4 CSV.
- **2026-10-16 IST** — Unresolved review names cut from 109 to 45 records; remainder mapped to the GPU study design
  - next: User decisions on the four, then register through the ontology.
- **2026-10-16 IST** — GPU-design decisions applied to the review ledger (CH-fm-review-gpu-pass-20261016)
  - next: Continue the GPU study design (entry convention for completed-candle events is the pending question in the conversation record).

## NEXT_10_STEPS (from multi_llm/build_queue.jsonl)

- `STORY-2.1` (Epic 2) Wire `capital_management` into UltronRiskGate · conf 85%
- `STORY-2.2` (Epic 2) Remove `data_ingestion` Config Section · conf 95%
- `STORY-2.3` (Epic 2) Wire or Remove `gate_intelligence` · conf 60%
- `STORY-2.4` (Epic 2) Verify StrategyOrchestrator Invocation · conf 75%
- `STORY-2.5` (Epic 2) Wire `regime_fusion_weights` into FusionEngine · conf 70%
- `STORY-3.1` (Epic 3) Registry Schema + Python Module · conf 90%
- `STORY-3.2` (Epic 3) Seed Registry from Codebase · conf 85%
- `STORY-3.3` (Epic 3) CLI Query Tool · conf 90%
- `STORY-3.4` (Epic 3) Registry Report Generator · conf 85%
- `STORY-3.5` (Epic 3) Findings Applier Module · conf 75%
