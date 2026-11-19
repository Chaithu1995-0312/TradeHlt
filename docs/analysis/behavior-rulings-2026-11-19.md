# Behavior rulings — 2026-11-19

Scope: the six behavior groups in the external `test-validation-plan/FAILING-TESTS.md`,
reproduced against the current working tree. This is a scoped repair, not closure of the
whole failure ledger. The inspected ledger contains 745 rows, 389 open before this batch;
the user's earlier 133-row description is not a separately identified cohort in that file.

## Rulings

| Group | Contract ruling | Repair / validation |
|---|---|---|
| CONTINUATION | Classification grants no gate admission. Unsupported intents have no numeric score. | Preserve gate refusal; fix `%f` logging of None. Test LONG/SHORT rejection at threshold zero. |
| LIQ_SWEEP mode | The active config selects E01 direction alignment; legacy mode remains a supported historical/research choice. | Replace all-legacy config expectation with supported-mode validation plus the actual active E01 binding; no config edit. |
| Resolver metadata | Canonical transport keys select registered current identities; they are not aliases for older same-spelled ontology identities. | Correct test sets and supply prerequisites. Context/shape consumers now use those same bindings and attach current FM provenance. |
| Resolver geometry | Supply ATR/close to an ATR-relative reader. Missing relative ATR is not a valid way to test a distance boundary. | Correct fixture units; preserve shared expansion/displacement rules and directional rejection. |
| S7 invalid volatility | Nonfinite required measurements raise MissingStrategyInput before observation construction. Optional spread retains its local observation guard. | Pin strict exceptions without weakening finite guard boundaries or observation round trips. |
| Bare ATR readers | Interpret each use by provenance and units. Canonical ratio readers use atr_relative; internal historical oracle data may legitimately retain its original key. | Correct actual canonical frame reads/fixtures; preserve private FM-021 synthetic ratio input and do not reissue an obsolete certificate. |

## Dependent binding repair

MarketContextBuilder previously required canonical transport keys but grouped them through
old ontology names, marking current bindings optional and the actual bound names absent.
MarketShapeClassifier then rejected its default spec. Both consumers now resolve the explicit
transport binding. The legacy non-vector identity remains in the registry; a colliding legacy
name does not override current transport meaning. No feature identity, formula, slot order,
threshold, gate eligibility, active config or account restriction changed.

Legacy one-bar high/low pierce formulas are tested on the existing named non-vector columns
`high_beyond_swing_high` / `low_beyond_swing_low`. `close_beyond_swing` tests the location
formula; it is not silently equated with the later break-event slot. Canonical swing-sequence
and event tests retain their independent suites.

## Limits and next steps

The FM-021 certification battery is historical: the current retest_depth slot is FM-311
level retest, not the old EMA-distance composition. Its private synthetic `atr` key is an
explicit relative-ATR input, so renaming that key alone would not repair the mismatch.
The certification failure remains open pending a separately identified current-object
certificate; no historical evidence was overwritten or re-stamped.

The ATR source guard also found the new candidate-comparison output field. Its `atr` is
direct `atr_14_raw` in price units, not a canonical-vector ratio. It is explicitly reviewed
in the guard, with an independent scale-sensitive test: price 100 and ATR 5 produce a 5-unit
stop distance and 10-unit target distance. That key is preserved rather than mislabeled
`atr_relative`; no production value or report schema was changed.

Machine-readable counts, executed test results, retained open rows, source hashes and
publication links are in the companion JSON/HTML artifacts. Update ledger status only for
exact observed passing node IDs, preserve prior cause/message/history, and leave other
failures open. Whole-worktree completion is separate from scoped test success.
