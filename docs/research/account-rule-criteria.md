# Account D as criteria for the English rules

    PYTHONPATH=src python -m research.account_rule_check [RULE ...]

Every rule in [`rules_in_english.txt`](../../configs/research/rules_in_english.txt) goes through three tests, in order.
The first one it fails decides.

| Test | Question | If not |
|---|---|---|
| 1. Limits | Can its trades be sized at a risk of at most $60, and does one full loss stay inside the $300 daily and $600 total limits? | REJECTED |
| 2. Average | Is its recorded average result after costs above zero? | REJECTED |
| 3. Proof | Is the cautious low end of that average above zero, counting every rule tried on the same candles? | NOT_PROVEN |

A rule whose recorded run did not trade its text is NOT_TESTED. A rule that passes all three is ACCEPTED. Then, for planning only, the check reports risk, trading days and pass chance.

**Risk is up to $60, not fixed.** Each trade risks what whole 0.01-lot steps allow with costs included, rounded down. A
stop too wide for one step is no trade. At the cap, three full losses in a day stay inside the daily limit and a
fourth, with the account's slippage allowance, reaches it.

**Trading days are x, not fixed.** x is the average number of trading days a rule needs to reach a phase's target:
trades needed (the pass equation) divided by the rule's trades per trading day, never below the account's minimum of 5.
It is given for two assumed true averages, 0 R and +0.12 R. x and the pass chance never decide, because with no edge
at all an account still passes both phases about one time in three.

## Result, 25 December 2026 (S16 and S17 updated 26 December)

| | Rules |
|---|---|
| ACCEPTED | none |
| NOT_PROVEN | G1, N1, N1b, S3b |
| NOT_TESTED | none |
| REJECTED | the other 32, all on the average |

G1 is judged by its own frozen forward test, not here. N1 and N1b are G1 with one more condition.

## Where the numbers come from

- Limits, targets and least trading days: the account record. Cap, lot steps: the paper runner's config. Costs: the
  frozen rule's specification. Rules tried: `rules_tried.json`. File names are in `account_rule_criteria.json`.
- Results: `rule_results.json`. The trade lists already counted there were rebuilt with the same signals and settings,
  and the trade count and average of 35 rules equal the earlier record; G1 comes from its reference trades. No new rule
  was tried for those. S16 and S17 are the exception: on 2026-12-26 they were run as written, with their price targets
  (two new tries, through the honesty gate, FAIL), and their rows come from that run. Stops are the 1st to 99th percentile of trades from 2025-11-21 on, because stops have grown with the price.
- A row is tied to the wording of its rule by a hash. A reworded or new rule is refused until it has its own counted run.

## Limits of this check

- The results come from the candles the rules were found on. A positive average there is a lead, not proof.
- The pass equation assumes independent trades and a trader who never holds back for the day.
- Not checked: the firm's rule on trades closed within 30 seconds. 30-minute candles cannot show it.
