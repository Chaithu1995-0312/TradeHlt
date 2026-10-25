reviewer: codex (read-only fallback while Grok balance was exhausted)

Read-only review completed. No files were created, edited, or deleted; no tests or scripts were run. Runtime reproduction and test outcomes are **UNVERIFIED**. Confidence percentages below concern source-level behavior.

## PACKET A-0232

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | No verified semantic mismatch in the reviewed functions. | — | — | — | — | — |

Need to see: None required. The module describes itself as acquisition-only; the live-bar FeatureStore requirement does not establish a defect in these functions.

High-issue pytest tests: None.

## PACKET A-0233

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| — | — | Required-key access and factory delegation match their documented behavior. | — | — | — | — | — |

Need to see: A value-validation contract would be needed to classify acceptance of malformed configuration values as a violation. Required-key strictness alone does not establish that contract.

High-issue pytest tests: None.

## PACKET A-0234

Classification: **CONFIRMED DEFECT** against `fetch_all`’s documented promise to fetch the requested signals for every configured instrument.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/inout/perp_funding_fetcher.py:242–243`; consumption at `:211` | Passes the same iterable to every `fetch`; the first call exhausts a generator through `set(signals)`. Later instruments silently receive no signals. | Apply the same requested signals to every configured instrument, including when given a one-shot iterable allowed by the signature. | Instruments `("BNBUSDT", "BTCUSDT")`, with `signals=iter(["funding"])`: the second instrument returns an empty result. | Med | 100 | Materialize `signals` once before the instrument loop and reuse that collection. |

Need to see: None for this finding. Actual execution is **UNVERIFIED**.

High-issue pytest tests: None.

## PACKET A-0235

Classification: **DOCUMENTATION GAP**. The packet declares `SPEC: UNKNOWN`; the following behaviors require an authoritative contract before being classified as defects.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/live/mt5_bridge.py:275–278` | Closes the fetched position’s entire `p.volume`, ignoring the supplied `lot_size` and using `p.symbol` instead of the supplied symbol. | DOCUMENTATION GAP: establish whether this is exclusively a full-position close or supports the requested quantity and symbol validation. | Position volume `1.0`; caller supplies `lot_size=0.25`. The request still uses `1.0`. Whether this violates intent is **UNVERIFIED**. | Med | 100 | Document full-close semantics, or implement and validate requested-volume semantics after establishing the contract. |
| 2 | `src/live/mt5_bridge.py:145–154` | After a successful connection, a subsequent failed `connect()` returns `False` without clearing `_connected`; `is_connected()` can still return `True`. | DOCUMENTATION GAP: define whether the flag represents the latest connection attempt or a previously established session. | First initialization succeeds; second initialization fails or raises. Return value and stored flag disagree. Whether the session remains usable is **UNVERIFIED**. | Med | 100 | Establish connection-state semantics and update or probe the flag accordingly. |

Need to see:

- An authoritative full-close versus partial-close contract.
- The intended relationship between initialization failure, terminal session validity, and `is_connected()`.

High-issue pytest tests: None.

## PACKET A-0236

Classification: **DOCUMENTATION GAP**, as required by `SPEC: UNKNOWN`.

The current source contains execution-ID validation and duplicate-fill guards absent from the packet excerpt. Those are not reported as missing. References below show packet lines followed by current-source lines.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/live/order_manager.py:91–92,117` in packet; current `:96–97,122` | Directly indexes several trade-plan fields without checking their presence. In particular, `entry_price` is read after `send()` returns a ticket, so a missing entry price raises after the executor has accepted the submission, before recording the fill. | DOCUMENTATION GAP: reconcile the local comment promising named rejection of missing per-trade values with any upstream completeness guarantee. | Approved positive size and a plan containing all other fields but no `entry_price`: executor returns `-1`, then `KeyError` prevents fill registration. | Med | 100 | Establish required payload fields and validate them before calling the executor. |
| 2 | `src/live/order_manager.py:101–110` in packet; current `:106–115` | Checks elapsed time after `send()` returns. A non-`None` ticket received after the threshold becomes a rejected report and is not registered as working. | DOCUMENTATION GAP: define how an accepted submission that returns late must be tracked and reconciled. Returning rejection does not undo acceptance. | Timeout `5s`; executor returns ticket `123` after `6s`. Submission returns `venue_timeout` and discards the ticket from working state. External exposure is **UNVERIFIED**. | Med | 100 | Define late-acceptance handling; retain the ticket for reconciliation or confirm cancellation before treating the submission as rejected. |

Need to see:

- A payload contract establishing which fields callers guarantee before `submit`.
- A concrete executor contract for acceptance, timeout, cancellation, and reconciliation. Real-venue behavior is **UNVERIFIED**.

High-issue pytest tests: None.

## PACKET A-0237

Classification: **DOCUMENTATION GAP**.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/live/telegram_bridge.py:234–241` | With credentials present, returns `True` when `requests` is unavailable, even with `dry_run=False`; no message is sent. The method docstring describes `True` as success. | DOCUMENTATION GAP: define whether success means delivered, simulated, or merely handled without raising, and distinguish missing transport from explicit dry-run. | Construct with nonempty credentials and `dry_run=False` while `_REQUESTS_AVAILABLE=False`; `send_research_alert("test")` returns `True` without transport. | Low | 100 | Document separate delivery/simulation outcomes, or return `False` for unavailable transport while preserving explicit dry-run semantics. |

Need to see: An authoritative return-value contract for notification callers. Delivery expectations and downstream consequences are **UNVERIFIED**.

High-issue pytest tests: None.

STATUS: DONE
checked: 2026-10-26
