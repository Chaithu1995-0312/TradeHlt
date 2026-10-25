reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed, and no tests or scripts were run. Execution outcomes remain **UNVERIFIED**.

| # | Claim checked | Verification |
|---|---|---|
| 1 | Setup loads required values strictly. | CONFIRMED for declared keys; empty-version handling has the finding below. `setup.py:106–183`, `strict_config.py:90–104`. |
| 2 | `non_default_keys()` compares declared values against the baseline. | CONFIRMED. `setup.py:197–208`. |
| 3 | Epoch allocation and ledger append are serialized. | REFUTED within the reviewed implementation. `stack_version.py:350–366` contains no synchronization. |
| 4 | Unknown state identities are rejected during bundle loading. | CONFIRMED by source inspection. `state_contract_loader.py:127–136,256`. |
| 5 | CRT weight vectors require normalization to sum to one. | REFUTED: the declared domain explicitly has no sum constraint. `state_identity.py:174`. |
| 6 | Graph comparison ignores target ordering. | CONFIRMED. `state_topology.py:117–123`. |

## PACKET A-0063

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/setup.py:106,147,164,183` (packet: `92,131,148,167`); supporting accessor: `production_config.py:515` | Passes an empty version through to accessors, which substitute `PROD_VERSION`, then stores the original empty string in `Setup.version`. The returned object can therefore misidentify the configuration it loaded. | Enforce the stated “Build a Setup for version” contract: reject an empty explicit version, or resolve it once and store the actual resolved version. | `Setup.from_prod_config("")`, with a valid active configuration, loads that configuration but returns `version == ""`. Execution reproduction: **UNVERIFIED**. | Med | 99 | Validate a non-empty version before reading sections; alternatively normalize once and use that resolved identity for all reads and the returned object. |

The packet excerpt is **STALE**: current source additionally requires and validates `construction_route` (`setup.py:145–146`) and includes it in the returned object. Its omission from the packet is not a current implementation defect.

**Need to see:** None for the static finding. Whether an existing caller supplies an empty version is **UNVERIFIED**.

**High-issue pytest tests:** None; no High findings.

**Disposition:** CONFIRMED DEFECT — configuration identity mismatch.

## PACKET A-0064

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | `src/config_layer/setup.py:197–208` (packet: `180–191`) | **no findings**. Returns each baseline-listed key whose resolved value differs from its baseline. | Matches the declared baseline-comparison behavior. | — | — | — | — |

`V5_BASELINE` is comparison metadata, explicitly distinguished from configuration fallbacks at `setup.py:49–51`. Current source also includes `construction_route` in that baseline.

**Need to see:** None for this function. Whether run outputs actually stamp its result is outside this function and **UNVERIFIED**.

**High-issue pytest tests:** None.

**Disposition:** INTENTIONAL SEMANTIC SEPARATION — baseline comparison does not supply runtime defaults.

## PACKET A-0066

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/config_layer/stack_version.py:350–366` | Resolves the next epoch from the ledger, then appends separately without synchronization. Concurrent callers can allocate the same epoch to different unseen behavior hashes. | Preserve the documented monotonic allocation and stable behavioral identity across ledger writers. | An empty ledger; callers A and B have distinct hashes. Both finish `resolve_epoch()` before either appends: both receive `(1, True)` and append different `STACK_EPOCH` records numbered 1. Concurrent execution reproduction: **UNVERIFIED**. | Med | 98 | Hold an interprocess lock across ledger read, allocation, and append; reread the ledger after acquiring the lock. Alternatively enforce and document a single writer. |

`_ontology_full_slice()` itself has **no findings**. Its source contains only the structural filtering expression. The packet’s inferred edge from that function to `append_epoch_record()` is **REFUTED** by the implementation; the ledger finding concerns the separately included functions.

**Need to see:** An enforced single-writer guarantee, if one exists outside this module. Concurrent production use and any historical ledger collision are **UNVERIFIED**.

**High-issue pytest tests:** None; no High findings.

**Disposition:** CONFIRMED DEFECT — epoch allocation is not atomic under concurrent calls.

## PACKET A-0067

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | `src/config_layer/state_contract.py:36–42,60–67` | **no findings**. Performs local state-ID validation and raises a descriptive `KeyError` for an absent bundle entry. | Matches the local responsibilities; exact state membership is validated during bundle loading. | — | — | — | — |

The loader calls `_validate_state_set(set(contracts))` at `state_contract_loader.py:256`; that validator rejects missing or extra identities at lines `127–136`. Permissive local spelling validation alone does not establish that an unknown state reaches execution.

**Need to see:** None for the reviewed methods. Runtime execution was **UNVERIFIED**.

**High-issue pytest tests:** None.

**Disposition:** INTENTIONAL SEMANTIC SEPARATION — local validation and bundle membership validation have separate responsibilities.

## PACKET A-0071

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | `src/config_layer/state_identity.py:307–358` | **no findings**. Validates kill precedence and its boolean switch, a finite nonnegative retest floor, and two four-component finite nonnegative weight vectors; converts lists to tuples. | Matches the declared domains for these fields. | — | — | — | — |

The weight contract explicitly states “no sum constraint” at `state_identity.py:174`. Zero vectors or sums other than one therefore do not establish a defect in this validator. The constructor also declares no field defaults; omitted arguments fail at construction.

**Need to see:** None for the reviewed validation domains. Downstream scoring behavior for unusual but permitted vectors is **UNVERIFIED**.

**High-issue pytest tests:** None.

**Disposition:** INTENTIONAL SEMANTIC SEPARATION — structural weight validation does not impose normalization.

## PACKET A-0073

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | `src/config_layer/state_topology.py:113–123` | **no findings**. Requires equal source-key sets and equal destination sets for every source. Target ordering and duplicate multiplicity do not affect equality. | Matches its documented set-based graph comparison. | — | — | — | — |

Graph construction separately rejects duplicate targets and requires the complete state source set (`state_topology.py:48–91`). The equality helper does not need to repeat those validations.

**Need to see:** None for the documented comparison contract. Execution results were **UNVERIFIED**.

**High-issue pytest tests:** None.

**Disposition:** INTENTIONAL SEMANTIC SEPARATION — graph validation and graph comparison are separate operations.

---
SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of batch43  
Decision/Output: Reviewed all six packets; reported two Medium findings.  
Belief Update / ROI / Goal: Source inspection distinguishes current implementation from stale packet excerpts; execution remains unverified.  
Open Questions: Empty-version caller reachability; external single-writer enforcement for the epoch ledger.  
Next Step: Reproduce the reported cases in a separately authorized execution session.
---

STATUS: DONE
checked: 2026-10-26
