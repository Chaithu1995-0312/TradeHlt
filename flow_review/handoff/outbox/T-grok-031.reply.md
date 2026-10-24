I'll read the handoff and follow it with file reads and search only — no edits and no commands.The batch is six packets (C-0131 through C-0136). I’ll read the functions around the suspicious branches and check them against the code, not the spec card.Outbox file `flow_review/handoff/outbox/T-grok-031.reply.md` was not written: this session forbids edits. Execution of the snippets below is **UNVERIFIED** (no shell or pytest). Conclusions are from source reads.

## PACKET C-0131

No findings.

Need to see: none. `DisagreementRecord` fields (lines 23–30) all appear in `to_dict`. `emit_disagreement_jsonl` appends one JSON object per record and creates the parent directory. The only caller writes only when `recs` is non-empty (`scripts/analysis/run_msip_shadow.py:198-201`).

No High issues.

## PACKET C-0132

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/msip/disagreement.py:72-87` | `D-STRUCTURE-VS-SWEEP` is emitted only when `liquidity_sweep is None` and `crt_state` is neither `None` nor `"RANGE"`. The detail note is `join_only_not_identity`. | DOCUMENTATION GAP. FM-058 `liquidity_sweep` is an int8 in `{-1, 0, 1}` and `0` means no sweep (`configs/formulas/market_ontology.yaml:4033-4046`, `src/features/feature_pipeline.py:915-918`). The cited spec sentence is “pipeline liquidity_sweep vs CRT detect_sweep geometry diverge” (`docs/governance/msip_shadow_design_v1/SHADOW_COMPARISON_AND_DISAGREEMENT_SPEC_V1.md:55-57`). A present `0` during CRT `SWEEP` emits nothing; a missing key during `EXECUTION` does. Packet SPEC is UNKNOWN, so this is an unresolved contract, not a confirmed inversion. | `structure_state["liquidity_sweep"]=0`, `crt_state="SWEEP"` → no `D-STRUCTURE-VS-SWEEP`. The same call with the key absent and `crt_state="EXECUTION"` emits one. | Med | 80 | Record the chosen predicate (null join vs value `0` vs side/geometry) on the class, then test that predicate. |
| 2 | `src/msip/disagreement.py:13-19` and `:43-116` | `DISAGREEMENT_CLASSES` includes `D-SCALE-MISMATCH` and `D-SESSION-ENCODING`. `classify_disagreements` has no branch that emits either. A repo search shows no other emitter under `src/`. | DOCUMENTATION GAP. The taxonomy constant and the spec (`SHADOW_COMPARISON_AND_DISAGREEMENT_SPEC_V1.md:46-61`) name both classes. A zero count is what an unimplemented detector produces. | Any bar, including a session ordinal that differs from the CRT session path, and an ATR scale mismatch. Return value never contains those two `class_id`s. | Low | 88 | Add the two detectors, or mark the ids reserved and keep them out of reported rates until a detector exists. |

Need to see: none further. The sole caller passes `crt_state=None` and leaves `crt_used_local_math` at its default `False` (`scripts/analysis/run_msip_shadow.py:177-199`), with the comment that the default path does not co-run CRT. That leaves the CRT classes dormant on that path; the function signature allows it. `D-LIFECYCLE-ONLY` omits `SWEEP` and `DISPLACEMENT` and the parent states `RANGE_C1` / `MANIPULATION_C2` / `DISTRIBUTION_C3`. Membership authority is the same UNKNOWN spec.

No High issues.

## PACKET C-0133

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/msip/interpretation_config.py:303-308` | With `with_how_labels=True`, every `HOW_LABEL_SPEC` dimension except `structure_state` gets bands `low` if `value < 0.5`, else `high`. `session_state`’s primary is `session`. | The comment on line 304 limits the cut to a continuous twin. `structure_state` is excluded; `session` is an ordinal `{0,1,2,3,4}` with ASIA `0` (`src/features/session_classifier.py:192-199`, stored as int8 in `src/features/feature_pipeline.py:783` and `:1312`). The applicator (`src/msip/shadow_emitter.py:94-97`) then labels only ASIA as `low`. | `default_experimental_section(with_how_labels=True)` and a bar with `session=1` (LONDON) → `session_policy_label=="high"`. `session=0` → `"low"`. | Low | 85 | Skip ordinal primaries the same way as `structure_state`, or set session bands on the ordinal domain. |

Need to see: none. `Disabled.__repr__` returns `"Disabled(msip_shadow)"`. `dimension_enabled` is `bool(d and d.enabled)` (`interpretation_config.py:140-142`).

No High issues.

## PACKET C-0134

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/msip/interpretation_config.py:173-175` | After `float(lt)`, only NaN is rejected (`lt_f == lt_f` is false for NaN). `+inf` and `-inf` are stored. The error text says the bound must be finite. The schema rule is “label_bands must be monotonic finite” (`docs/governance/msip_shadow_design_v1/INTERPRETATION_CONFIG_SCHEMA_V1.json:43`). | Reject every non-finite `lt`. | `label_bands: [{"label": "all", "lt": inf}]` loads. `_apply_label_bands` (`shadow_emitter.py:98`) treats every finite value as `< inf`, so every finite input receives `"all"`. `lt: -inf` also loads; `v < -inf` never matches. | High | 96 | Use `math.isfinite(lt_f)` before updating `prev_lt`. |
| 2 | `src/msip/interpretation_config.py:205-220` | Top-level `label_bands` go through `_validate_label_bands`. `instrument_overrides` / `timeframe_overrides` only check that each entry is an object whose keys are `label_bands` and/or `enabled`. Nested bands are stored raw. `_resolve_label_bands` (`shadow_emitter.py:112-117`) replaces the validated bands with that raw object. | Run the same band validator on every override `label_bands`. | Override `{"label_bands": [{"label": "high", "lt": 1.0}, {"label": "low", "lt": 0.1}]}` loads (decreasing `lt` raises on the top-level key). A dict instead of a list, `{"label": "x", "lt": 0.2}`, becomes `tuple` of its keys and `band.get` raises `AttributeError` inside `build_market_state`. | High | 90 | Call `_validate_label_bands` on each override’s `label_bands` before storing it. |
| 3 | `src/msip/interpretation_config.py:177-178` with `shadow_emitter.py:96-97` | A band with no `lt`/`max` is stored as `lt: None` in any position. The applicator returns that band’s label immediately. | Keep a single open band, and only as the last band, so later thresholds still apply. | `[{"label": "catch"}, {"label": "low", "lt": 0.5}]` loads. Every finite value is labeled `"catch"`. `[{"label": "low", "lt": 0.2}, {"label": "mid"}, {"label": "high", "lt": 1.0}]` labels every `v >= 0.2` as `"mid"`; the `1.0` band is unused. | Med | 93 | Reject a `lt is None` band unless it is the final band, and reject more than one. |
| 4 | `src/msip/interpretation_config.py:232-242` and `:270-284` and `:185` | `bool(require(...))` / `bool(raw.get("enabled", True))`. Missing `enabled` raises `ConfigKeyMissingError` (`strict_config.py:103-108`). The string `"false"` is true because it is non-empty. A missing per-dimension `enabled` defaults to `True`. | DOCUMENTATION GAP on the missing key: the function docstring says “enabled false/missing → Disabled”; schema `enabled.default_when_absent` is false; schema `load_policy` says strict require when the section is present. Those three disagree. Separately, a bool field should accept only real booleans so the string `"false"` stays off. | `{"msip_shadow": {}}` raises. `default_experimental_section()` with `enabled` set to `"false"` returns `MsipShadowConfig` with `enabled=True`. The same coercion applies to `emit_disagreement_events`, `crt_phase_observation_enabled`, and `include_provenance`. | Med | 92 | Accept only `bool` (reject other types). Align the missing-`enabled` path with one of the two written contracts and change the other text to match. |
| 5 | `src/msip/interpretation_config.py:190-196` | `source_features` must be a list of strings and must not be CRT-local names. Any other name is kept. | DOCUMENTATION GAP. The schema rule says source features must exist in the feature pipeline (`INTERPRETATION_CONFIG_SCHEMA_V1.json:42`). Unknown names become nulls and `PARTIAL` at emit time (`shadow_emitter.py:160-165`). | `source_features: ["not_a_feature"]` loads. The emitted dimension value is `None` and status is `PARTIAL`. | Low | 78 | Fail load on names absent from the registered WHAT set, or document `PARTIAL` as the intentional outcome. |

Need to see: `?.sha256[2]` is `config_section_sha256` (`interpretation_config.py:224-226`): `json.dumps(..., sort_keys=True, default=str)` then `hashlib.sha256`. No defect found in that helper. Execution of the High cases is UNVERIFIED.

```python
def test_label_bands_reject_non_finite_lt():
    section = default_experimental_section()
    section["dimensions"]["volatility_state"]["label_bands"] = [
        {"label": "all", "lt": float("inf")},
    ]
    with pytest.raises(ValueError, match="finite"):
        load_msip_shadow_config({"msip_shadow": section})


def test_override_label_bands_use_the_same_monotonic_validator():
    section = default_experimental_section()
    section["dimensions"]["volatility_state"]["instrument_overrides"] = {
        "XAUUSD": {
            "label_bands": [
                {"label": "high", "lt": 1.0},
                {"label": "low", "lt": 0.1},
            ]
        }
    }
    with pytest.raises(ValueError, match="monotonic"):
        load_msip_shadow_config({"msip_shadow": section})
```

## PACKET C-0135

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/msip/isolation.py:57-66` | A hit requires the substring `name(` or `.name(` on one physical line. The `def {name}` exclusion is a substring of the whole line. Full-line `#` comments are skipped. | The module header says shadow code must not call those mutators (`isolation.py:3-5`). A parenthesized call with whitespace, a call split after the name, or a bare call on a line that also contains the text `def {name}` is returned as clean. | `try_sweep (\n)` → `[]`. `try_sweep()  # def try_sweep` → `[]` because `.try_sweep(` is absent and `def try_sweep` suppresses the bare match. `engine.try_sweep()` on its own line is reported. | Med | 90 | Match calls with the `ast` module (or strip comments before the `def` check, and allow whitespace before `(`). |
| 2 | `src/msip/isolation.py:58-67` | The bare test is `f"{name}(" in line`. `approve(` is true inside `disapprove(`. An end-of-line comment is still scanned. | Match a call to that name, and skip comment text. The comment on line 59 says comments may mention the name. | Source line `x = 1  # see try_sweep()` is a hit. Source line `def disapprove():` is a hit for `approve`. | Low | 95 | Tokenise identifiers, and ignore comment and string spans. |

Need to see: none. The package directory is flat (`src/msip/*.py` only), so `glob("*.py")` covers it. `isolation.py` is skipped by basename. Execution UNVERIFIED. The existing test `tests/test_msip_shadow_isolation_imports.py:15-31` uses the same `name(` substring.

No High issues.

## PACKET C-0136

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/msip/market_state_vector.py:60-63` and `:192-194` | `FIELD_AUTHORITY["crt_phase_observation"]` lists `crt_state` and `observed`. `validate_field_authorities` reports any other key except `confidence`. `CrtPhaseObservation` has `bar_index` (`:82`, serialised at `:88`). The emitter copies `bar_index` onto the dimension when it is not `None` (`shadow_emitter.py:214-215`). | `bar_index` is a field of the observation object in this module, so the authority map should list it (or the emitter should keep it off the dimension). | Dimension `{"crt_state": "SWEEP", "observed": True, "bar_index": 3}` → `["crt_phase_observation.bar_index"]`. The default build has no `bar_index`, which is why `tests/test_msip_shadow_schema_validation.py:87-89` expects `[]`. | Med | 92 | Add `bar_index` to `FIELD_AUTHORITY["crt_phase_observation"]`. |
| 2 | `src/msip/market_state_vector.py:106-113` | NumPy scalars are converted via `.item()`. Any exception, including a failed `item()` or a failed import, is swallowed and the original object is returned. | A value that cannot be converted should fail visibly at this boundary. `json.dumps` in `emit_jsonl` (`shadow_emitter.py:289`) has no `default=`. | A `np.generic` whose `.item()` raises is returned unchanged. `emit_jsonl` then raises `TypeError`. An `np.ndarray` is not `np.generic`, so it takes the same path. | Low | 85 | Re-raise after the import attempt, and reject unsupported types in `_jsonable`. |
| 3 | `src/msip/market_state_vector.py:168` | `to_dict` puts `self.provenance` into the result by reference. Dimension containers are new dicts; nested mutable values are not copied. `shadow_flags` in the result are a new dict of falses. `__post_init__` (`:141-152`) forces those three flags false; `tests/test_msip_shadow_schema_validation.py:55-73` expects that coercion, so the following `MUST_BE_FALSE` loop is unreachable and matches the test. | A serialised snapshot should be a copy of provenance. | `d = vec.to_dict(); d["provenance"]["config_id"] = "other"` changes `vec.provenance["config_id"]`. | Low | 90 | Store `copy.deepcopy(self.provenance)` (and deep-copy nested dimension values). |

Need to see: none. NaN/Inf become `None` in `_jsonable` (`:99-101`), which matches `test_nan_feature_is_partial_not_invented` (`tests/test_msip_shadow_failure_modes.py:34-61`) on the emitter path. Execution UNVERIFIED.

No High issues.

---
📝 SESSION LOG ENTRY
Date: 2026-10-24
Topic: T-grok-031 semantic review of flow_review packets C-0131..C-0136
Decision/Output: Reviewed six MSIP flows from source reads only. High: non-finite label bounds accepted; override label_bands skip the validator. Reply printed, not written to the outbox (edit ban).
Belief Update / ROI / Goal: Goal: keep shadow HOW/telemetry contracts honest before any economic use. Belief: two load-time holes can mislabel or crash a shadow run; CRT disagreement classes on the default runner stay dormant by the caller’s crt_state=None. Knowledge ROI: medium. Action: none this turn (no edits, no pytest).
Open Questions: D-STRUCTURE-VS-SWEEP null-join vs FM-058 zero; missing enabled key Disabled vs fail-closed.
Next Step: Write this reply to flow_review/handoff/outbox/T-grok-031.reply.md when edits are allowed, then run the two High tests.
---
STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
