# FM residual semantic fixes — 2026-11-02

Scope: CR-01..CR-05 from the independent review of the combined Codex/Claude fix batch.
Acceptance is independent meaning, validity, causality and quantity-weighted accounting.
Historical output parity is not an acceptance requirement. No account threshold, named-session
rule interface, model selection or original model artifact is changed.

| Finding | Correction | Meaning contract |
|---|---|---|
| CR-01, FM-182 | Reject invalid portfolio values before numeric comparisons or integer coercion; require nonnegative integral counts. | Unknown capital, exposure or loss does not establish permission to trade. |
| CR-02, FM-154/251 | Forced-close callers identify a remaining-quantity price; the journal preserves the actual TP1 fill and applies exit costs/carry per quantity/date. The CPU oracle and array end-of-feed path use the same accounting identity. | A filled partial remains realized when the runner closes; no target fill is invented for an unfilled partial. |
| CR-03, FM-243/167 | Enabled BitNet requires the existing semantic compatibility authority against the selected artifact's own declaration and registered feature order/fingerprint. | Artifact existence, names and dimensions are not training/producer measurement evidence. Missing or unverified declarations remain refused. |
| CR-04, FM-167 | Always score current inputs; reset removes the historical diagnostic score. Same-path composition replacement reloads by artifact fingerprint. | Setup, input age and artifact changes cannot reuse an earlier measurement. |
| CR-05 | Regenerate static and interactive atlas definitions and source fingerprints after metadata synchronization. | A new timestamp on old embedded definitions is not a current publication. |

FM-154, FM-182, FM-167 and FM-243 declarations advance to version 2. FM-251's currency
conversion formula is unchanged; its input P&L now retains the filled partial. No new FM
identity or vector slot is added. Producer evidence refresh is separate from semantic
certification; unresolved conformance flags stay unverified.

Regression floor: `tests/test_fm_residual_fixes.py`, with additional end-of-feed cases in
`tests/research/test_crt_exit_walk.py` and the updated selected-but-unverified refusal case
in `tests/test_bitnet_registry_governance.py`. Cases are synthetic and place no orders.
Current artifacts are not made compatible by injecting a declaration from current source.

Preserve the approved named session representation for rules; the model projection owns
its ordinal conversion. External MT5 clock/history/volume provenance and trained-model
evidence remain separate open obligations. Full repository completion is governed by
`docs/governance/build_manifests/fm_residual_fixes_20261102.impact.json`; focused passes do
not waive pre-existing repository failures.
