# CRT bound-consumer validation — implementation boundary

Status: Shared-chart implementation in B6h, 2026-10-18; validation and completion status are recorded in its audit. B6g repaired only replay-source test harnesses. The policy below records the approved implementation boundary; broader consumer migration remains pending. Authority for existing identity/join semantics remains governance.run_identity; production eligibility remains false.

## Starting evidence

The [B6f audit](../analysis/crt-consumer-contract-audit-2026-10-18.md) found that selected native/replay research runs bind actual inputs, but shared chart consumption ignores the composed extension. Three replay-source tests failed because their harnesses predated run binding. B6g repairs the missing fixture state and extracts the actual loop through driver.advance, testing admission/normalization ordering, rejection before mutation and the unbound path. Execution results belong in the B6g completion manifest; the historical B6f result is not rewritten.

## First consumer scope

Migrate the recorded shared-construction chart reader first, through its existing chart_api caller. Do not switch default runner routes, rewrite the independent resolver, enable production or change trade pricing. Treat the recorded founding reader as its own next acceptance boundary; its display evidence and replay authority must remain distinct. Live/scoring/shadow paths require separate certification.

## Identity decisions

| Input evidence | Required consumer treatment |
|---|---|
| No composed extension on a historical run | Explicit LEGACY_UNBOUND evidence; preserve recorded display availability, deny composed certification and package joins |
| Extension key present but null, empty, unknown, malformed or inconsistent | Reject the bound evidence; never fall back to legacy/cache/recomputation |
| Valid extension but legacy identity UNVERIFIED | Explicit BOUND_UNVERIFIED; canonical can_join must still deny. Do not upgrade status or display a cross-artifact join as certified |
| Valid extension with VERIFIED identity and matching source artifact binding | Use the canonical can_join gate and validate content before the joined display; matching package is provenance only, never production eligibility |
| Package, route, corpus, config, run, trace profile or artifact content mismatch | Unavailable with a stable reason; no partial certified track |

These are proposed consumer policy decisions, not a new identity authority. Centralize record/package checking in governance.run_identity; do not copy digest, enum or route validation into chart code. Keep content-hash checking separate from semantic/trading approval.

## Artifact linkage required before claiming closure

The current trace contains run/config/corpus/profile evidence but no composed package proof. Checking a valid manifest extension alone cannot certify the trace belongs to that package.

Add an explicitly versioned artifact-binding envelope after writer finalization. It must reference the canonical run/package identity and the exact bytes of the declared construction trace, events and trades. Exclude the envelope, manifest and identity record from their own digest inputs to avoid cycles; the writer must fail before publishing a successful completed manifest when selected artifact sealing fails. Validate source pointers and computed content hashes on reading. Declare the envelope/schema through the existing schema registry before emission. The envelope is content provenance, not a signature, authenticity proof, market-data admission or production approval.

Use an additive manifest linkage compatible with historical six-field identities and existing run-package schema. Do not change CRT_RUN_BINDING_VERSION merely to retrofit output hashes into its pre-output package digest. Decide the exact envelope schema and failure/publication ordering in its own impact manifest before source edits.

Expose the identity evidence status through chart_api alongside source/status fields. Historical data must stay visibly historical; unknown or malformed bound evidence cannot masquerade as legacy. No fabricated fill or closed position may be projected from enum labels.

## Acceptance checks for that source batch

- Reproduce the B6f invalid-extension chart probe as a committed rejection test.
- Positive bound/verified fixture plus negative cases for null/unknown extension, route/profile/run/config/corpus/package mismatch, one-sided or changed identities and UNVERIFIED joins.
- Tampered trace/event/trade bytes, stale envelope digests, mixed artifact pointers, incomplete publication and missing selected artifacts all reject.
- Legacy/no-extension fixtures retain historical evidence with an explicit unbound status; absence must not imply a certified join.
- Reader and chart API never call the constructor or resolver and never infer position closure from RESOLUTION.
- Existing 28-bar full runner coverage exercises the real writer, sealing, reader and chart consumer, alongside the repaired source tests.
- Run required checks under RUN_IDENTITY_CHANGE, applicable trace/schema classes and documentation obligations; keep all four production eligibility gaps open until each independently closes.

## Remaining boundaries

Consumer-wide identity propagation, complete execution certification, production selection/migration, D-4 contextual position projection and shared-tree ownership are still open. A green test harness does not close them.
