# Frozen SHORT break/retest: implementation and exposed development

The frozen v1 hypothesis now has an explicit research runner. On the declared **September 28–October 12, 2026** development period, both SBR and its prespecified no-touch control produce **two candidates, zero orders and zero fills** in every account/cost cell. Both setups close back above their frozen break levels before an eligible follow-up signal. This is **insufficient trade evidence**, with no profitability conclusion.

This new SHORT hypothesis is distinct from the prior SEM-039 CRT lifecycle replay that produced one LONG fill. Its zero-fill result does not erase that earlier result.

## Scope and causal implementation

The original [specification](../research/short-break-retest-v1/specification.json), [validation plan](../research/short-break-retest-v1/validation-plan.json) and freeze are unchanged. SEM-040 and DEX-10 define this separate research policy. The [development binding](../../configs/research/short_break_retest_v1.executable-binding.json) pins its immutable preregistration and normalized source hashes. This binding is **not** a sealed executable economic MeasurementContract.

The entry point is research.short_break_retest_development. It takes an output directory, with no alternative date/corpus option. It refuses source/hash/identity drift, requires the approved clock and bound L1/L2/L3 corpus, and cannot execute the reserved forward period. The runner calls canonical ParentCandleBuilder, candle body, simple ATR14, component costs, lot sizing, INR cash conversion and the existing broker-midnight carry proxy. CRT formation/target, resolver, fusion, Ultron and the live rail are outside this custom research path. Production configuration remains unchanged.

Opening quotes and closed candles are separate events. Entry admission receives only timestamp/Bid. Parent rollover and gap expiry precede admission; a completed candle supplies HLC only at its close. Closed reclaims precede retest decisions. After entry, Ask-side resting exits run first, and an intact position with a closed reclaim queues a market exit for the next quote. Stops and targets stay frozen. An opening gap can exceed the ordinary risk budget and remains visible.

For a short, in USD/oz:

```text
E = next Bid - entry slip
SL Ask = retest Bid high + signal spread + 0.2 × closed ATR14
ordinary loss = SL - E + stop slip + two-sided commission + carry reserve
TP Ask = E - [1.5 × ordinary loss + market exit slip + two-sided commission + carry reserve]
lots = canonical size_trade_lots(INR risk budget, ordinary loss, contract, FX, lot grid)
net INR = (E - exit fill - two-sided commission + signed carry) × lots × 100 × 84
```

Spread and entry slippage are already embedded in executable prices. Exit slippage enters the exit fill. Fees and signed carry are charged once. The ordinary no-carry stop is −1 net R, and the prescribed no-carry target is +1.5 net R. Carry reserve zero is conditional and does not guarantee overnight risk or historical funding.

## Admitted period and every declared cell

The uniquely bound development corpus is data/mt5/XAUUSD_W2026-09-21-to-2026-10-12.csv, SHA256 ce0f63f02064a8b4e07cd38a40400d718c697d5fb37392b68cdfecae34cc137e. It has 1,469 rows, ending October 12 at 23:00 broker time. Scoring uses 1,009 rows in the declared interval and exactly the preceding 200 bars for warmup. No orders or candidates are carried from warmup. The user-reviewed clock is MT5_SERVER_NY_DST. Corpus admission warns about 15 intra-session gaps but reports no missing candles under its configured gate; the strategy separately retains the frozen >120-minute cancellation rule.

All 18 cells were rerun causally, plus both required repeats:

| Entry policy | Cost scenario | Accounts run | Candidates per account | Orders / fills |
|---|---|---|---:|---:|
| SBR | BASE | baseline, A, B | 2 | 0 / 0 |
| SBR | SPREAD_011 | baseline, A, B | 2 | 0 / 0 |
| SBR | JOINT_TAIL_PROXY | baseline, A, B | 2 | 0 / 0 |
| NO_TOUCH_CONTROL | BASE | baseline, A, B | 2 | 0 / 0 |
| NO_TOUCH_CONTROL | SPREAD_011 | baseline, A, B | 2 | 0 / 0 |
| NO_TOUCH_CONTROL | JOINT_TAIL_PROXY | baseline, A, B | 2 | 0 / 0 |

BASE full friction is 0.35 USD/oz, SPREAD_011 is 0.37 and JOINT_TAIL_PROXY is 1.12. The last is a joint stress assumption, not an observed joint quantile. Sessions do not reject trades; all hours are admitted and tested. No session, spread or risk-budget gate caused these zero fills.

Account baseline starts at INR100,000 and risks 1% of current capital. A starts at INR1,000,000 with fixed INR30,000 risk, an assumed 30% of the INR100,000 allocation. B starts at INR100,000 with fixed INR3,000 risk, the specified 30% of INR10,000 allocation. Cash balances stay unchanged here because there are no fills. Mean trade R, hit rate and profit factor are undefined, not evidence of breakeven profitability.

## Candle trace

Every time below is broker time; labels identify candle OPEN, with decisions available 15 minutes later.

| Setup / frozen level | Closed-candle sequence | Result |
|---|---|---|
| September 29, L=4144.49 | 20:30 closes4145.12; 20:45 closes4144.11 below L; 21:00 closes4166.35 above L | Break available21:00, cancelled21:15 by closed reclaim |
| October 2, L=4177.53 | 12:45 closes4184.18; 13:00 closes4171.81 below L; 13:15 opens4171.79 and closes4174.12, a bullish candle; 13:30 closes4181.71 above L | Break available13:15; first follow-up is not bearish; cancelled13:45 by closed reclaim |

The independent batch check builds calendar H4 parents through the canonical builder, requires exactly16 M15 labels, restricts both parent availability times to each decision, and enumerates every scored closed crossing. It identifies three qualifying H4 contexts and the same two breaks as every streaming cell. The full parent OHLC, predecessor highs, closed retest checks, cancellations and sequential M15 candle excerpts are in [structured evidence](evidence/short-break-retest-development-2026-10-13/summary.json).

Both BASE/baseline repeats are identical to their originals, including full audit and equity—not merely trade counts. An earlier development run before stronger metadata binding has identical decision/audit result fingerprints. No rule, date, direction, stop, target, cost or session threshold was changed in response to outcomes.

## Validation and remaining gates

Pre-change required checks passed147/147. The final strategy/semantic test result and mechanically executed construction gate are recorded in the [completion manifest](../governance/build_manifests/CH-short-break-retest-implementation-2026-10-13.completion.json). Tests cover causal admission, complete parents, expiry, gaps, reclaim, ambiguity, cost accounting, risk, immutable binding, admin cutoff and unresolved positions. Integrated synthetic fixtures supply nonzero fills through the full 200-bar warmup replay API in all18 cells. These establish execution reachability and arithmetic, not historical profitability.

The feature-ownership test explicitly checks the existing RangeDetector.compute_atr(period14) authority call; the generic lint classifier cannot resolve that class-method authority. No alternative ATR formula or candle-body calculation was introduced.

**E-MT-00 and the complete27-class E-MT-01 mutation evidence remain UNRUN.** The reserved forward periods were not fetched or inspected. Their execution remains blocked until a separately sealed executable MeasurementContract links the immutable preregistration, exact code commit and admitted future corpus/clock. This is a development implementation milestone, with forward validation UNTESTED.

To reproduce from this worktree, use the repository interpreter with this worktree's src on the Python path:

```text
python -m research.short_break_retest_development --output <fresh-empty-directory>
```

All raw attempts are retained locally under results/research/short_break_retest_v1; the committed evidence includes every final cell and repeat, failures, hashes, metrics, complete candidate/retest audit and the independent candle review. [Impact manifest](../governance/build_manifests/CH-short-break-retest-implementation-2026-10-13.impact.json).

Final focused strategy/semantic suite:90 passed, including66 strategy fixtures and24 semantic registry tests. Broad curated floor:840 passed,4 skipped,11 failed (35 warnings); its exact failure set matches the prior admission-stop comparison baseline. Known failures cover archive hashes, schema census, session-log cap, model-path ratchet, script inventory, measurement-result hashes and corpus-read lint. The whole floor remains RED; existing user authorization permits a no-verify commit.

Required completion validation executed148 checks successfully,8 warnings, with no undeclared governed surfaces. SEM-040, DEX-10 and the producer representation are GROUNDED. Frozen declarations and final source bindings remain intact.
