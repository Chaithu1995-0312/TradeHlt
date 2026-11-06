# EPIC-87 pre-registration — Amendment 1: overnight carry measured from FundedNext

| Field | Value |
|---|---|
| Amends | [`preregistration-epic87-timeframe-account-c.md`](preregistration-epic87-timeframe-account-c.md), sealed 2026-11-06 as `MC-TFRAME-ACCTC-XAUUSD-V1` (pre-registration sha256 `32a499f5…`, contract unchanged) |
| Date | 2026-11-06 |
| Ordered by | User, 2026-11-06: "Measure as per funded next" (about the `INCOMPLETE_CARRY_COSTS` status of the first runs) |
| Authority | Research only. No holdout is touched or spent by this amendment. `economic_claims_allowed` stays false. |

The sealed document and the contract are **not edited**: the contract carries the sealed document's hash, so an amendment lives
here, dated, and applies only to results produced after it (§11 of the sealed document says this).

## 1. What was unmeasured

The sealed document (§4) and the contract's open risks say overnight carry is unmeasured: a trade held across a market close
was flagged `carry_status = UNMEASURED` and every such report had status `INCOMPLETE_CARRY_COSTS`, so any PASS would have been
provisional on that account.

## 2. What is measured now

FundedNext's own numbers, read through its MCP on 2026-11-06 (MT5 platform, XAUUSD):

| Quantity | Value | Source |
|---|---|---|
| Swap points, buy / sell | −107.151 / −46.917 | `get_swap_points` |
| Swap for 1 lot, Mon→Tue, Tue→Wed, Thu→Fri | −107.151 / −46.917 USD per night | `swap_calculator` |
| Swap for 1 lot, Wed→Thu | −321.453 / −140.751 USD (3 nights) | `swap_calculator` |
| Swap for 1 lot, Fri→Mon | −107.151 USD (1 night: the weekend is not counted again) | `swap_calculator` |
| Triple-swap day | Wednesday, forex and metals | FundedNext help: "What is Swap in Trading?" |
| Contract size | 100 oz per lot | `instrument_specs.XAUUSD.contract_size` |

Declared per ounce in `instrument_specs.XAUUSD.round_trip_cost` of the active config (and mirrored in the two shadow configs
that clone it): `swap_long_per_night` **−1.07151**, `swap_short_per_night` **−0.46917**, `swap_triple_weekday` **2**
(the rollover that closes Wednesday), `swap_triple_multiplier` **3.0**.

## 3. What changed in the measurement

- `ComponentCostModel.from_spec_block` reads the swap keys, all-or-nothing (a half-declared swap is an error). A cost block
  that declares none stays `UNMEASURED`.
- `TradeJournal` charges the swap per **weighted** night (each rollover counts one night; the rollover that closes the triple
  day counts the multiplier). `nights_held` stays the honest count of rollovers. A swap credit is still not netted off.
- A trade that crosses a rollover now books `carry_status = CHARGED`; the carry reaches the exit fill, so it is inside net R.

## 4. What does not change

Cells, windows, the advance rule, the holdout rule, the controls rule, the Account C limits and the look-ahead, the seeds and
the final-confirmation window are exactly as sealed.

## 5. Effect on results already produced

Runs made before this amendment were measured with carry **unmeasured** (carry excluded from net R):
S1 LONG H1 one-month slice, S1 LONG H1 full train window, and the H1 batch cells S1 SHORT, S2 LONG, S2 SHORT, S3 LONG
(batch stopped on this order). They are exploration only, are **superseded**, and are re-run under this amendment; their
numbers stay in the session log labelled "pre-amendment". No claim is drawn from them.

## 6. Limits that remain (declared, not hidden)

- The swap is the rate read on 2026-11-06 and is applied to the whole 2024-05 to 2026-07 history. The broker's swap changes over
  time and its history was not read. Gold held long pays about 2.7 bp of price per night at today's level, so this matters for
  holds of several nights.
- The rollover time is the market calendar's (17:00 New York), not read from FundedNext.
- The controls (random-entry, every-bar) are close-to-close drift with no carry. The cell's figure is now net of carry, so the
  comparison is, if anything, more conservative against the cell.
- The TP1-partial leg weighting in the journal is not exercised by this route (full position, TP2 only).
- Code frozen in the contract (`d264ea54`) differs from the code that runs after this amendment by the files listed in the
  session log of 2026-11-06 17:50 IST; each run records the hash of the tree it ran on.
