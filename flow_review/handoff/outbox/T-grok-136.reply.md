reviewer: codex (read-only fallback while Grok balance was exhausted)

## PACKET A-0243

No findings.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No semantic mismatch established by reading. | — | — | — | — | — |

Need to see: None.

High-issue pytest tests: None.

## PACKET A-0244

The following are **DOCUMENTATION GAP** findings under the packet’s `SPEC: UNKNOWN` rule. Current mechanisms are verified from source; intended resolutions are recommendations. Runtime reproduction and test outcomes are **UNVERIFIED**.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/portfolio/replay.py:85,109–111,142–143 | Accepts equal open/close indices, but sorts that record’s CLOSE before its OPEN. CLOSE does nothing because the record is not yet allocated; OPEN subsequently registers exposure with no remaining close event. Later allocations can therefore see exposure from an already-closed trade. | DOCUMENTATION GAP: establish same-index lifetime semantics; accepted closed records should not leave permanent replay exposure. | `t0: open=0, close=0`; `t1: open=1, close=2`; both XAUUSD, confidence `0.5`, realized R `1`. The second allocation sees `t0` still registered. | Med | 100 | Define and implement same-record OPEN-before-CLOSE handling while preserving capacity release from earlier trades, or explicitly reject equal indices. |
| 2 | src/portfolio/replay.py:102–103,131–143 | Does not check trade-ID uniqueness. Allocations are tracked by record index, while positions are tracked by trade ID. Overlapping records sharing an ID overwrite the tracked position; the earlier CLOSE then removes the later trade’s exposure. | DOCUMENTATION GAP: define trade-ID uniqueness requirements and ensure record identity agrees with tracker identity. | Two records with ID `x`, intervals `[0,3]` and `[1,5]`; another trade opens at `4`. The second `x` is absent from exposure after index `3`, although its interval continues to `5`. | Med | 100 | Require unique IDs before replay, or use unique internal position IDs per ledger record. |
| 3 | src/portfolio/replay.py:93,100 | Describes replay as deterministic but constructs the default correlation engine. Correlation uses wall-clock cache expiry and daily data ending at the current UTC date, rather than a frozen replay input. Allocation reasons and sizing can change with that external state. | DOCUMENTATION GAP: reconcile the documented same-ledger determinism guarantee with the correlation dependency; establish whether historical point-in-time correlation is required. | Two overlapping, distinct symbols whose available rolling correlation changes across the policy’s correlation threshold between runs. Identical records can receive different risk sizes. | Med | 99 | Require a frozen correlation snapshot or deterministic injected engine; document all inputs needed for reproducibility. Historical correlation would also require an explicit event-time contract. |
| 4 | src/portfolio/replay.py:93,100; src/portfolio/correlation_engine.py:79–82 | The documented read-only path can invoke integrity telemetry during default correlation initialization or allocation. The telemetry implementation creates a directory and appends to `logs/integrity_events.jsonl`. | DOCUMENTATION GAP: specify whether “read-only” permits telemetry writes. | Default fetcher construction raises, invoking `CORRELATION_FETCHER_UNAVAILABLE`; alternatively, an overlapping distinct-symbol pair is missing from the rolling matrix and triggers fallback telemetry. | Low | 100 | Explicitly permit telemetry in the contract, or inject an event sink that performs no filesystem writes for strict read-only replay. |

Need to see:

- An authoritative contract for same-index trades, duplicate IDs, reproducibility inputs, and permitted replay side effects.
- Representative ledger evidence to establish whether these edge cases occur in practice: **UNVERIFIED**.
- Resolved by reading: `PortfolioAllocator.close_position` delegates to `ExposureTracker.remove_position` (`src/portfolio/allocator.py:121–123`); removal uses a trade-ID-keyed dictionary pop (`src/portfolio/exposure_tracker.py:41–43`).
- Resolved by reading: correlation uses `time.time()` and `datetime.now(timezone.utc)` (`src/portfolio/correlation_engine.py:119,186`); integrity telemetry writes files (`src/utils/integrity_events.py:85–87`).

High-issue pytest tests: None; no High issues reported. No tests or scripts were run, and no files were changed.

---
SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of A-0243 and A-0244.  
Decision/Output: A-0243: no findings. A-0244: four documentation gaps supported by source inspection.  
Belief Update / ROI / Goal: Goal: assess replay semantics. Belief: event identity and external dependencies need explicit contracts. Knowledge ROI: focused edge cases identified. Action: report without modification.  
Open Questions: Intended contracts and real-ledger occurrence remain unverified.  
Next Step: Establish contracts before authorizing implementation.
---

STATUS: DONE
checked: 2026-10-26
