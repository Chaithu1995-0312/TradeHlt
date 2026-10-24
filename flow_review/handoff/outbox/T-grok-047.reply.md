I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet is long. I'll check whether it continues past the last section, and I'll read the episode source those packets cite so the review stays on the code.## PACKET B-0186

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see: none. `EpisodeProvenance` (`schema.py:155-168`) has no `exit_policy_hash`. `Derived` (`schema.py:62-78`) has no `stop` or `tp`. `freeze_block` (`protocol.py:116-162`) records that freeze; `compute_protocol_hash` (`protocol.py:165-171`) hashes it with `sort_keys=True`. `build_episode` (`builder.py:130-148`) stores `builder_hash()`, `entry_geometry_hash(entry)`, and `episode_id(...)`. That id matches `clean_labels.builder._unit_id` (`builder.py:148-150`) plus `population`, and it omits `tp` on purpose. `?.sha256` is `hashlib.sha256`. F-076 was not re-reported.

Runtime: UNVERIFIED (no interpreter run).

## PACKET B-0187

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/episodes/query.py:110` and `:127` | With `risk_distance == 0`, `reached_r_within` tests `mfe_raw >= 0`. `recompute_derived` keeps `mfe_raw >= 0`, so the first forward step returns True for every `r`. `max_adverse_r_at_least` tests `mae_raw < 0`, so `floor_r` drops out of the comparison. | R is undefined at zero risk. `recompute_derived` (`schema.py:276-277`) and `build_episode` (`builder.py:91-95`) already reject `risk_distance <= 0`. These predicates should raise or return the non-hit result. `build_episode` never emits this input; a hand-built `EntrySnapshot` still reaches the predicates. | `entry_price=100`, `sl_price=100`, one forward step with `mfe_raw=0`, `mae_raw=0`. `reached_r_within(100, 40)` returns True. `max_adverse_r_at_least(-0.4)` returns True. | Low | 78 | If `risk_distance <= 0`, raise `ValueError`, matching `recompute_derived`. |

Need to see: none. `mfe_raw` / `mae_raw` are price-unit running values (`schema.py:289-307`): favorable is `>= 0`, adverse is `<= 0`, both directions. `t == bars` is included (`t > bars` skips). `t=0` is `Derived=None` from `recompute_derived`, so the entry bar is skipped. `min_forward_bars` counts `forward_steps` (`t >= 1`, `schema.py:193-195`). `QueryResult.n` is `len(episodes)` (`query.py:77-79`). `where_derived` passes `resolved_derived`, which is one slot per step (`schema.py:249-258`).

Runtime: UNVERIFIED (no interpreter run). The zero-risk comparison follows the source formula and was not executed.

## PACKET B-0188

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see: none. `filter_time_range` (`query.py:187-194`) is half-open `[start, end)` and compares canonical timestamp strings as the docstring says. `_next` (`query.py:156-165`) copies the episode list, the op list, and the join fields onto a new `EpisodeQuery`. `join_labels` (`query.py:211-216`) writes `_label_policy` and `_evaluator` on that new object. `where_derived` (`query.py:203-208`) calls `resolved_derived`, which returns a list and does not assign back onto the episode.

Runtime: UNVERIFIED (no interpreter run).

## PACKET B-0189

no findings

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|

Need to see: none. `where_label` / `where_events` (`query.py:224-236`) raise when the matching join attribute is missing. `join_events` (`query.py:218-221`) sets `_event_rulepack` before a later `where_events` can run. `limit` (`query.py:238-239`) stores `("limit", n)`. The stacked-join evaluation bug is in `EpisodeQuery.run` and is filed under B-0190.

Runtime: UNVERIFIED (no interpreter run).

## PACKET B-0190

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/episodes/query.py:261-271` | Every `join_labels` marker calls `evaluator.evaluate(ep, self._label_policy)`. Every `join_events` marker calls `engine.detect(ep, self._event_rulepack)`. Both read the attributes on the final query. `query_hash` still records each step's own policy id and rulepack id (`query.py:248`). | Each join step should use the policy, evaluator, and rulepack captured when that step was appended. A later `join_labels("trailing")` should relabel survivors after earlier `where_label` steps have already run against `intrabar_fixed`. | One episode. Chain `join_labels("intrabar_fixed", evaluator=rec).where_label(lambda ls: ls.exit_policy_id == "intrabar_fixed", name="is_fixed").join_labels("trailing")`. `run` evaluates both markers with `trailing`, the predicate rejects the row, and `n == 0`. The ordered steps describe an intrabar filter that this row would pass. | High | 92 | Store `(policy_id, evaluator)` and `rulepack_id` inside the join op when the step is built. `run` should use those captured values. |
| 2 | `src/research/episodes/query.py:267-268` and `:285-287` | The label map is keyed only by `episode_id`. A later episode overwrites an earlier one. The survivor list still contains both objects. `joined_labels` is then 1 while `n` is 2, and both rows read the last label. | The view should keep one label for each returned episode. `episode_id` (`schema.py:234`) omits `tp`, and `project_stream` appends every accepted record (`detection.py:163`), so two targets at the same bar, entry, and stop share an id and both reach `run`. | Two episodes, `episode_id="same"`, tags `"first"` and `"second"`. `join_labels("intrabar_fixed")`. Result list length 2. `labels["same"]` is the second episode's label. | Med | 86 | When building `labels` / `events`, keep one survivor per `episode_id` (the same object whose label is stored). |
| 3 | `src/research/episodes/query.py:242-249` | `query_hash` hashes the description strings only. `join_labels(intrabar_fixed)` does not include `PolicyEvaluator.max_forward`, `cost_bps`, or `trail_mult`. Those three change `rr_net` and `outcome` (`policy.py:116-121`, `:194-221`). | The module contract (`query.py:14-16`) says the hash names the selection that produced a reported number. Two chains with the same descriptions and different evaluator settings should hash differently when `where_label` can see those labels. | Same episode. Evaluator A `cost_bps=0` yields `rr_net=1`. Evaluator B `cost_bps=12` yields `rr_net=-1`. Both chains are `join_labels("intrabar_fixed").where_label(rr_net > 0, name="pos")`. Hashes match. Survivor counts are 1 and 0. | Med | 76 | Hash the evaluator settings next to the `join_labels` description. |
| 4 | `src/research/episodes/query.py:274-275` | `limit` does `survivors[:n]`. A negative `n` keeps `len + n` episodes. | `limit(n)` should keep at most `n` episodes for `n >= 0`, and reject `n < 0`. | Three episodes, `limit(-1)`. The slice returns two episodes. | Low | 90 | Reject `n < 0` in `limit`. |

Need to see: none. `PolicyEvaluator.evaluate` (`policy.py:149-223`) and `EventEngine.detect` (`events.py:276-308`) were read. `?.sha256` is `hashlib.sha256`. A single `join_labels` on a chain uses the one policy stored on that query. `?.detect` and `?.evaluate` are those two methods.

Runtime: UNVERIFIED (no interpreter run). The join-policy and hash examples follow the source control flow and were not executed.

```python
def test_earlier_join_keeps_its_policy_when_a_later_join_is_stacked():
    from types import SimpleNamespace
    from research.episodes.query import EpisodeQuery

    class Rec:
        def __init__(self):
            self.seen = []

        def evaluate(self, ep, policy_id, **kwargs):
            self.seen.append(policy_id)
            return SimpleNamespace(exit_policy_id=policy_id)

    ep = SimpleNamespace(episode_id="abc")
    rec = Rec()
    result = (
        EpisodeQuery([ep])
        .join_labels("intrabar_fixed", evaluator=rec)
        .where_label(lambda ls: ls.exit_policy_id == "intrabar_fixed", name="is_fixed")
        .join_labels("trailing")
        .run()
    )
    assert rec.seen[0] == "intrabar_fixed"
    assert result.n == 1
```

## PACKET B-0191

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/research/episodes/schema.py:208-219` | `content_hash` json-encodes the entry, except `candidate_features`, with `default=str`. A `set`, `tuple`, or other non-JSON value becomes `str(value)` and still hashes. Set text order follows `PYTHONHASHSEED`, so the same members can hash differently across processes. | The hash should be a pure function of the canonical entry and the observation timeline, or it should raise on a value the store cannot round-trip. `project_record` sets `generator_config=None` and does not put a set on the entry (`detection.py:95-106`), so this is the hand-built `generator_config` / `engine_scores` path. | `generator_config={"flags": {1, 2}}`. `content_hash()` returns a digest. A second process can stringify that set as `"{2, 1}"` and produce a different digest. | Low | 74 | Drop `default=str`. Let `json.dumps` raise on a non-JSON entry value. |

Need to see: none. `tp_reward_mult` (`schema.py:141-148`) is `abs(tp - entry) / risk`, and `None` when `tp_price` is missing or `risk <= 0`. That matches the policy reconstruction formula (`policy.py:11-13`). `__post_init__` rejects an unknown `population` (`schema.py:185-190`). `content_hash` leaves out `derived`, `annotations`, `candidate_features`, and provenance timestamps, and it includes the two schema versions. `?.sha256` is `hashlib.sha256`.

Runtime: UNVERIFIED (no interpreter run). The set-repr ordering is CPython `PYTHONHASHSEED` behavior and was not executed.

STATUS: DONE
checked: 2026-10-24
