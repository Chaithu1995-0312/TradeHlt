reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed and no tests or scripts were run. Findings below are verified by source reading; execution of the proposed regression tests and occurrence in existing artifacts remain **UNVERIFIED**.

## PACKET B-0296

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/ohlcv_volume_semantics.py:128–145 | Returns BOUND whenever ≥99% of usable samples match, even with one usable sample or repeated timestamps. | Enforce preregistration §5: at least 20 bars spread across the frozen corpus range before claiming BOUND. | Twenty requested samples, nineteen unavailable, one exact match: returns BOUND with `test2_n_sampled=1`. | High | 100 | Validate distinct usable sample count and coverage before evaluating the binding threshold; report insufficient coverage explicitly. |
| 2 | src/research/ohlcv_volume_semantics.py:148–151 | Removes exact matches before testing whether differences form a constant offset. Thus identical corrections affecting only a minority become a “systematic offset.” | Distinguish a constant offset across sampled pairs from scattered history revisions, which preregistration §5 assigns UNCONFIRMED. | Twenty samples: eighteen differences of zero and two differences of +5. Match rate is 90%; returns CONTRADICTED with `constant_offset_5`. | Med | 98 | Test the offset model against all usable pairs, retaining zero differences. |

**Need to see**

- None for the reported logic defects. Whether existing captures trigger them is **UNVERIFIED**.

**Proposed pytest for High issue #1 — not run; expected failure inferred from source**

```python
def test_test2_cannot_bind_from_one_usable_sample():
    from datetime import datetime, timedelta, timezone
    from research.ohlcv_volume_semantics import (
        BINDING_BOUND,
        _score_test2,
    )

    start = datetime(2024, 5, 22, 1, tzinfo=timezone.utc)
    samples = [
        {
            "T": start + timedelta(days=35 * i),
            "frozen_volume": 100,
            "refetched_tick_volume": 100 if i == 0 else None,
        }
        for i in range(20)
    ]

    assert _score_test2(samples)["artifact_binding"] != BINDING_BOUND
```

## PACKET B-0297

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/ohlcv_volume_semantics.py:427–434 | Keys frozen volumes by corpus `timestamp`, now canonical UTC, but looks them up using broker-time snapshot `T` without conversion. It can compare different bars or drop valid samples. | Compare timestamps on the same clock. `AdmittedCorpus.records()` explicitly supplies `source_timestamp` for broker-time comparisons (`src/data_ingestion/corpus_store.py:611`). | A captured broker bar at `2025-07-07T03:00:00+00:00` has volume 10 and corpus UTC timestamp `00:00:00`. Lookup instead selects the UTC `03:00:00` bar, whose volume is 99. | High | 100 | Use the corpus source timestamp for this broker-clock join, or normalize snapshot timestamps through the configured clock authority. |
| 2 | src/research/ohlcv_volume_semantics.py:422–439 | Allows `--admitted-csv` to supply comparison volumes, but calls the scorer without carrying that artifact identity. `base_report()` verifies the fixed canonical CSV independently. | Bind the report’s artifact identity and hash verification to the corpus actually compared, or reject alternative inference targets. | Pass an alternative corpus whose volumes match the snapshot while the canonical CSV also exists and passes its independent hash check. Report metadata names the canonical artifact although comparison volumes came from the alternative. | Med | 99 | Propagate and verify the selected corpus identity, or restrict this preregistered probe to the named admitted artifact. |

**Need to see**

- None for these code paths. Actual capture results and on-disk artifact hashes are **UNVERIFIED**.
- Clock evidence: `AdmittedCorpus.records()` documents canonical UTC plus `source_timestamp`; the canonical XAUUSD registry entry declares broker-server time and clock ID `mt5_icmarkets_xau`.

**Proposed pytest for High issue #1 — not run; expected failure inferred from source**

```python
def test_score_cli_joins_snapshot_to_source_timestamp(monkeypatch):
    import json
    from types import SimpleNamespace
    import data_ingestion.corpus_store as store
    import research.ohlcv_volume_semantics as vm

    raw = {
        "ok": True,
        "fetched_at": "2025-07-07T04:00:00+00:00",
        "symbol": "XAUUSD",
        "source": "live_mt5",
        "clock_basis": "broker_local",
        "wall_clock_skew_seconds": -10800,
        "payload": {
            "test1_bars": [],
            "test2_samples": [{
                "T": "2025-07-07T03:00:00+00:00",
                "refetched_tick_volume": 10,
            }],
        },
    }
    rows = [
        {
            "timestamp": "2025-07-07 00:00:00",
            "source_timestamp": "2025-07-07 03:00:00",
            "volume": "10",
        },
        {
            "timestamp": "2025-07-07 03:00:00",
            "source_timestamp": "2025-07-07 06:00:00",
            "volume": "99",
        },
    ]
    observed = {}

    monkeypatch.setattr(
        vm.Path, "read_text", lambda self, **kwargs: json.dumps(raw)
    )
    monkeypatch.setattr(vm.Path, "is_file", lambda self: True)
    monkeypatch.setattr(
        store, "load",
        lambda *args, **kwargs: SimpleNamespace(records=lambda: rows),
    )

    def observe(snap):
        observed["volume"] = snap.payload["test2_samples"][0]["frozen_volume"]
        return {}

    monkeypatch.setattr(vm, "score_volume_semantics", observe)
    monkeypatch.setattr(vm, "_write_json", lambda *args: None)

    vm.main(["score", "--snapshot", "snapshot.json"])
    assert observed["volume"] == 10
```

## PACKET B-0298

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/opportunity_bands.py:113–117 | Treats rounded stored MFE as sufficient to recover whether the kernel armed its trail. The scanner rounds MFE to six decimals before storing it. | Preserve the distinction between an exact kernel state and a threshold classification reconstructed from rounded data. | Kernel inputs: long, entry 100, SL 99, risk 1, next high `100.4999996`, low 98. Trail never arms; scanner emits `SL_HIT`, RR −1, rounded MFE 0.5. Derivation returns `ORIGINAL_STOP_EXIT` together with `TRAIL_ARMED`. | Med | 99 | Use an explicit stored arming flag where available; otherwise handle the rounding uncertainty near the boundary and use independently recoverable outcome information. |
| 2 | src/research/opportunity_bands.py:107–119; src/research/band_tables.py:149–171 | Does not reject non-finite source quantities before deriving state. An infinite MFE passes the guards and yields zero capture, classified as ordinary GIVEBACK. | Fail closed on invalid source quantities instead of emitting ordinary trail/capture states. | `{"outcome":"TIMEOUT","rr_achieved":0.1,"entry":100,"sl":99,"mfe":float("inf"),"mae":0}` produces infinite `mfe_r`, `TRAIL_ARMED`, and `CAPTURE_GIVEBACK` with capture zero. | Med | 99 | Validate finite prices, excursions, RR, and positive finite risk distance before arithmetic; reject or explicitly classify invalid inputs. |

**Need to see**

- None for the examples. Scanner rounding is visible at `scripts/research/opportunity_scanner.py:128–130`.
- Whether existing rows fall within the rounding ambiguity or contain non-finite values is **UNVERIFIED**.

**Pytest per High issue:** None; no High issues reported.

## PACKET B-0299

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see**

- None. The constants and `derive_file()` caller were read; the supplied implementation shows no verified semantic discrepancy.
- Provenance accuracy of previously generated sidecars is **UNVERIFIED**.

**Pytest per High issue:** None.

## PACKET B-0314

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see**

- None for the supplied producer/caller contract. `BarStructureEmitter` emits WARMUP and LIVE rows, and the loader excludes WARMUP.
- Duplicate indices, mixed runs, or malformed records in existing input files are **UNVERIFIED**; no such occurrence is asserted.

**Pytest per High issue:** None.

## PACKET B-0315

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/research/probes/corpus.py:51–63 | Skips absent OHLC fields and treats NaN comparisons as non-mismatches. A joined row can therefore report zero OHLC mismatches without a valid OHLC comparison. | Distinguish verified agreement from missing or invalid verification data; make incomplete verification visible to callers. | Matching timestamp with `resolver.feature_vector=None`, `{}`, or all four OHLC fields set to NaN: row is appended with `ohlc_mismatches=0`. | Med | 100 | Require complete finite OHLC values for verification, or return an explicit unverified/invalid count that callers must handle. |

**Need to see**

- None for the reported behavior. `src/runtime/crt_construction_trace.py:477` can emit `resolver.feature_vector=None`.
- Callers were checked: `build_decision_atlas.py:413` rejects reported mismatches/unmatched rows, but the cases above increment neither counter.
- Occurrence in existing trace artifacts is **UNVERIFIED**.

**Pytest per High issue:** None; no High issues reported.

---

SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: T-grok-321 batch34 semantic review  
Decision/Output: Reviewed all six packets using file reads and searches; full reply returned here.  
Belief Update / ROI / Goal: Source contracts expose sampling, clock, rounding, and verification gaps.  
Open Questions: Runtime reproduction and existing-artifact incidence remain UNVERIFIED.  
Next Step: Review findings; proposed tests remain unexecuted.

STATUS: DONE

checked: 2026-10-26
