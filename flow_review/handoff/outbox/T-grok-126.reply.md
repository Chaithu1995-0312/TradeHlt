reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were changed, and no tests or scripts were run. Findings below are established by source inspection; runtime reproduction of every example is **UNVERIFIED**.

## PACKET A-0039

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/insight_reporter.py:359–362 | Prints the narrative before accumulating the entry, without handling console encoding failures. A printing exception escapes `backtest_summary`. | Preserve the module’s documented guarantee that reporting never blocks the pipeline, including on Windows consoles. | With `verbose=True` and strict cp1252 stdout, an LLM narrative containing `Δ` raises `UnicodeEncodeError`; the entry is not accumulated. | Med | 99 | Use the repository’s console-safe output helper and ensure optional console output cannot prevent recording or returning the narrative. |

**Need to see:** None for this finding. Whether the active console uses an incompatible encoding is **UNVERIFIED**.

**High-issue pytest tests:** None; no High-severity findings.

## PACKET A-0040

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/llm_inference_client.py:60 | Splits values at every `#` before processing quotes, truncating quoted values containing a literal hash. | Preserve hashes inside quoted values while recognizing comments outside quotes. | Synthetic dotenv line `EXAMPLE_VALUE="abc#def"` loads `abc`. | Med | 100 | Parse quote boundaries before recognizing inline comments. |
| 2 | src/config_layer/llm_inference_client.py:55 | Removes the characters `export` from the start of any assignment, even when they belong to the variable name. | Strip the shell keyword only when followed by separating whitespace. | Synthetic dotenv line `exported_flag=yes` becomes environment key `ed_flag`. | Low | 100 | Require an `export` keyword boundary before removing the prefix. |
| 3 | src/config_layer/llm_inference_client.py:244–250 | Catches transport errors, but JSON decoding and response-shape errors escape without trying Groq. | Treat an unusable local response as a local-backend failure and continue the fallback chain. | Local HTTP 200 body `not-json`, or `{"content": null}`, while Groq is available. | Med | 100 | Validate the decoded response and catch response decoding/shape failures within the local-backend boundary. |
| 4 | src/config_layer/llm_inference_client.py:246–249 | Returns an empty local response immediately and resets `FAIL_COUNT`, bypassing a potentially working fallback. | Require usable content before declaring local success; otherwise attempt Groq and apply normal failure accounting. | Local response `{"content": ""}` with Groq able to return an answer. | Med | 99 | Return and reset the counter only for nonempty content. |
| 5 | src/config_layer/llm_inference_client.py:225–229 | Unconditionally prints an emoji and the complete prompt before entering the request’s exception handler. | Keep diagnostic output from aborting chat on an unsupported console encoding. | Calling `llm_chat` with strict cp1252 stdout fails on the literal `📤`, before either backend is attempted. | Med | 100 | Use console-safe logging/output for diagnostics. |

**Need to see:** None for these findings. Actual dotenv contents, console encoding, and backend responses are **UNVERIFIED**; no secret files were read.

**High-issue pytest tests:** None; no High-severity findings.

## PACKET A-0041

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/llm_scorer.py:103–109, 148–166 | Uses a substring regex that rejects valid endpoint values such as bare `0`, while accepting a positive decimal extracted from a negative response. | Parse the complete numeric answer and validate that it lies in `[0, 1]`. | Local output `0`, with Groq unavailable, returns fail-open `1.0`; output `-0.25` is accepted as `0.25`. | Med | 100 | Share a complete-value numeric parser between local and Groq scoring; reject invalid or out-of-range answers explicitly. |
| 2 | src/config_layer/llm_scorer.py:108–109, 179–198 | Returns nonempty raw text after a Groq parse failure; `llm_score` interprets its truthiness as success and writes `status="ok"` with score `1.0`. | Distinguish a parsed model score from a neutral fallback caused by invalid output. | Local backend fails; Groq returns `Unable to evaluate`. The audit records successful Groq scoring. | Med | 100 | Return an explicit parse-success indicator or failure result and record parse failure/fail-open status accurately. |
| 3 | src/config_layer/llm_scorer.py:71–72 | Labels the prompt’s ratio “Expansions to Retests” but supplies retests divided by expansions. | Make the label and numerator/denominator describe the same quantity. | `expansions=10`, `retests=2` produces “Expansions to Retests Ratio: 2 / 10”. | Med | 100 | If retest conversion is intended, rename the label to “Retests to Expansions”; otherwise correct the operands. |

**Need to see:**

- The intended ratio orientation needs an authoritative definition before choosing which side to change. The label/operand disagreement itself is verified.
- The packet’s unresolved `?.search[4]` is resolved by inspection: `llm_scorer.py` imports `re` and calls `re.search`.

**High-issue pytest tests:** None; no High-severity findings.

## PACKET A-0044

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

The function explicitly documents its retained historical status and incomplete-profile limitation. Those limitations are not reported as new bugs, and KNOWN F-057 is not re-reported.

**Need to see:** None required for this conclusion. Runtime behavior of a deliberately permitted historical invocation is **UNVERIFIED**.

**High-issue pytest tests:** None; no High-severity findings.

## PACKET A-0045

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | no findings | — | — | — | — | — |

**Need to see:**

- **DOCUMENTATION GAP:** `model_paths.py:47` advertises both models-relative and repo-relative input, but the implementation joins every relative input directly to `repo_root` or the working directory. An authoritative contract is needed to establish whether bare `rr_model.json` should gain a `models/` prefix.
- The comment at lines 52–53 describes prefix stripping that the implementation does not perform. The intended normalization policy is **UNVERIFIED**; this alone does not establish a functional bug.

**High-issue pytest tests:** None; no High-severity findings.

## PACKET A-0047

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/config_layer/model_resolver.py:121–126 | When an explicit instrument is absent from a nonempty `__active__` map, silently selects the first alphabetically mapped instrument’s version. `enumerate_versions` then labels that version selected. | Reserve the documented first-map-value behavior for calls without an instrument. An explicit unmapped instrument must not inherit another instrument’s selection. | Registry has `__active__={"EURUSD": "v_eur"}`; enumeration for `instrument="BTCUSD"` labels `v_eur` selected. | Med | 100 | Distinguish an omitted instrument from an unmapped explicit instrument; use matching entry-level selection if supported, otherwise fail explicitly or represent no selection. |
| 2 | src/config_layer/model_resolver.py:95–99 | Accepts syntactically valid JSON of the wrong top-level type and silently converts it to an empty registry. Enumeration then reports no versions. | Reject malformed registry structure explicitly rather than making it indistinguishable from a legitimate empty registry. | A family registry contains `[]` or `null`; enumeration returns an empty list without indicating invalid registry structure. | Med | 100 | Raise `ModelResolveError` when an existing registry does not decode to an object. |

**Need to see:**

- Whether an entirely absent family registry is permitted for discovery is not established by the packet. `_load_json` also returns `{}` for a missing path; that case remains **UNVERIFIED**, rather than being grouped with the confirmed wrong-shape issue.
- Missing checkpoint artifacts are deliberately represented by `artifact_exists=False`; they are not findings.

**High-issue pytest tests:** None; no High-severity findings.

---
📝 SESSION LOG ENTRY  
Date: 2026-10-26  
Topic: Read-only semantic review of A_batch40  
Decision/Output: Reviewed all six packets; returned findings and documentation gaps without modifying files.  
Belief Update / ROI / Goal: Goal: identify semantic defects. Belief: source inspection supports the reported parsing, fallback, console-output, and registry-validation issues. Action: runtime verification remains pending.  
Open Questions: Items explicitly listed under “Need to see”; runtime reproduction is UNVERIFIED.  
Next Step: Review findings and authorize any subsequent implementation separately.  
---

STATUS: DONE
checked: 2026-10-26
