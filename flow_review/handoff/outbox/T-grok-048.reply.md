I'll read the handoff and follow it exactly: file reading and search only, no edits and no commands.The packet file has six reviews. I’ll read the functions they depend on so findings stay tied to the code, and I won’t run anything.## PACKET B-0192

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `src/research/episodes/store.py:187-192` (compare `store.py:128`) | `sizing_probe` gzip-compresses `"\n".join(...)`, so the payload has newlines only between episodes. `write_episodes` writes `json + "\n"` on every record, including the last. Both docstrings call their byte count the P5 sizing instrument. `scripts/research/build_episodes.py:157-164` extrapolates the probe figure and returns before `write_episodes`. | The number used as the P5 size instrument should be the byte string `write_episodes` actually stores (`bytes_on_disk`). | One episode whose JSON is `{"episode_id":"e"}`. Probe compresses that string. `write_episodes` compresses that string plus a trailing `\n`. | Low | 80 (newline difference is in the source). Gzip header differences (filename, mtime) were not executed and are unverified. | Build the probe blob with the same trailing newline and the same gzip writer `write_episodes` uses, or document the probe as an estimate and stop calling `bytes_on_disk` the P5 gate. |

Round-trip `content_hash` was checked against `OpportunityEpisode.content_hash` (`schema.py:197-220`): the hash covers identity, entry geometry except `candidate_features`, and the observation timeline, and it excludes `derived` and annotations. `cache_derived=False` plus `read_episodes(..., rebuild_derived=True)` calls `recompute_derived`. That matches the module contract. Corpus round-trip was not executed.

Need to see:
- none remaining for the hash contract
- gzip container bytes versus `gzip.compress` (unverified; not run)

No High issue.

## PACKET B-0193

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `src/research/episodes/tensors.py:43-47` and `:60-61` (`_price_r("high")`, `_price_r("low")`) | Each price channel is `sign * (field - entry) / risk`, with `sign = +1` only when `direction == "long"`, otherwise `-1`. Under a mirrored long/short path, `close_r` matches and `high_r`/`low_r` swap. Default channels (`close_r`, `range_r`, and the Derived R fields) still match. `volume` and `bars_held` stay raw; the module text says R-normalization is the default, and those two are outside the default set. | A long and a short with the same geometry should produce the same price-channel row, including high and low. | Long entry 100, SL 99, bar H/L/C = 102/99.5/101 → `high_r=2`, `low_r=-0.5`, `close_r=1`. Mirrored short entry 100, SL 101, bar H/L/C = 100.5/98/99 → `high_r=-0.5`, `low_r=2`, `close_r=1`. | Med | 82. Arithmetic was not executed. | Emit direction-space extremes (long high with short low, and the reverse) or keep high/low out of the signed price contract and say so in the module docstring. |

`TensorSpec.__post_init__`, `TensorBatch.summary`, and `TensorSpec.spec_hash` match their visible contracts. `summary` assumes `lengths` is a list, which `TensorBatch` declares.

Need to see:
- none. `_price_r` and `_sign` were read (`tensors.py:39-47`).

No High issue.

## PACKET B-0194

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `src/research/episodes/tensors.py:163` via `CHANNELS["high_r"]` / `["low_r"]` (`tensors.py:60-61`) | `build_tensor` writes each selected channel in order. With `high_r` and `low_r` selected, a mirrored long and short do not get the same row. `close_r` does match. Steps with `t < 1` are skipped, which the function docstring states. `resolved_derived` rebuilds the whole derived list when any forward step is missing, so a `None` derived does not open a hole that shifts later columns. | The materialized price row for identical long/short geometry should match on every price channel. | Same bars as B-0193, `TensorSpec(channels=("high_r","low_r","close_r"), max_steps=4)`. Row 0 of the long is `[2, -0.5, 1]`; row 0 of the short is `[-0.5, 2, 1]`. | Med | 82. Arithmetic was not executed. | Same fix as B-0193, at `_price_r` / the high and low channel definitions. |

`path_relative` implements `(x_t - x_0) / max(|x_0|, eps)` with `x_0` equal to column 0, then multiplies by the mask. That is the formula in its docstring and in `path_relative_row` (`src/research/ic002_entry_evolution/schema.py:62-70`). Column 0 is the first `t >= 1` step because `build_tensor` omits the entry bar on purpose.

`save_tensor` / `load_tensor` rewrite the spec fields they persist. A load was not executed.

Need to see:
- none for the channel row
- `np.load(..., allow_pickle=False)` on the string arrays was not executed (unverified)

No High issue.

## PACKET B-0181

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| — | — | no findings | — | — | — | — | — |

Column order is the tuple `IDENTITY_COLUMNS` + `OBS_COLUMNS` + `fields(Derived)`, then opt-in `label_*` and `event_kinds`. `flat_rows` is a pure function of the episode plus the optional label and event sets. `t=0` derived cells are `None`, and `DictWriter` writes those as blanks. Event kinds are sorted and joined on `obs.t`. `read_flat` returns strings and says it is not an episode round-trip. Label and event columns appear only when the caller passes a non-`None` dict.

The gzip container’s mtime was not checked. The contract that was checked is row content.

Need to see:
- none

No High issue.

## PACKET B-0174

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `src/research/episode_agreement.py:173-175` and `:184` (list built at `:158-160`) | Exit-claim `CONFLICT` returns `BREAK` and keeps every `CONFLICT` row. If the only `CONFLICT` rows are outside `_EXIT_KINDS` (`DIRECTION_ALIGNMENT`, `CHAPTER_VS_STRUCTURE_SCORE`) and O11 is `SAME_EVENT` and O12 is `ORTHOGONAL` or `SAME_EVENT`, the function returns `COHERENT` and an empty conflict list. The `PARTIAL` return does the same with the list. `build_quality_vs_direction` and `build_magnitude_substrate` only emit `ORTHOGONAL`, `SILENT`, or `INSUFFICIENT`, so `build_propositions` does not hit this path. | A fold that still contains a `CONFLICT` proposition should stay a conflict verdict, and that proposition should remain in the unresolved list. Prime law in the module docstring: preserve conflict. `COHERENT` requires zero `CONFLICT`. | `props = [{"claim_kind":"DIRECTION_ALIGNMENT","relation":"SAME_EVENT","proposition_id":"P-O11"}, {"claim_kind":"CHAPTER_VS_STRUCTURE_SCORE","relation":"ORTHOGONAL","proposition_id":"P-O12"}, {"claim_kind":"QUALITY_VS_DIRECTION","relation":"CONFLICT","proposition_id":"P-Q"}]`. `_verdict_agr_v0` returns `("COHERENT", [], True, ...)`. | Med | 72. Spec’s `BREAK` bullet names exit-claim conflicts only, so the required label is partly ambiguous; `COHERENT` is not. Not executed. | If any row has `relation == "CONFLICT"`, return `BREAK` and pass `unresolved_all` through on every return. |

`_bucket_by_relation` keeps an unknown relation string on the row and also files the row under `INSUFFICIENT`; the comment states that. `verdict_to_layer_status` maps `COHERENT`/`PARTIAL`/`BREAK` and sends any other token to `BREAK`.

Need to see:
- none. `_EXIT_KINDS` is `EXIT_CLAIM_KINDS` (`episode_propositions.py:48-51`).

No High issue.

## PACKET B-0175

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `src/research/episode_propositions.py:140-143`, consumed at `:226-236` | `dir_sign_shape` lowercases the shape name and returns `-1` when the substring `bear` or `sell` is present, else `+1` when `bull` or `buy` is present. `BuySideLiquidityGrab` contains `buy` and returns `+1`. `SellSideLiquidityGrab` contains `sell` and returns `-1`. `build_direction_alignment` treats that sign as a hard vote: a non-zero sign that matches CRT becomes `SAME_EVENT` when trend also matches. | The shape vote should follow the catalog lean. `market_shapes.yaml:47-57`: Buy-side grab is bearish-leaning (stops above the prior high taken and rejected); sell-side grab is bullish-leaning (stops below the prior low). A long CRT plus a bearish-leaning shape should be `CONFLICT`. | `build_direction_alignment({"episode_id":"E","crt":{"state":"SWEEP","event":{"direction":"LONG"}},"feature_states":{"trend_bias":"Bullish"},"market_shape":{"name":"BuySideLiquidityGrab","matched":True}})`. Trend sign is `+1` (`Bullish`). Shape sign is `+1`. Relation is `SAME_EVENT`. With `CHAPTER_VS_STRUCTURE_SCORE = ORTHOGONAL`, AGR-v0 then returns `COHERENT`. The mirror case is CRT `SHORT`, trend `Bearish`, shape `SellSideLiquidityGrab`: also `SAME_EVENT`. | High | 90. Substring match and catalog sentences were read. The call was not executed. | Give these two shapes an explicit sign (BuySide → `-1`, SellSide → `+1`), or stop inferring direction from `buy`/`sell` substrings. `Bullish*` / `Bearish*` names already resolve through `bull`/`bear`. |

`dir_sign_trend("Bullish")` / `("Bearish")` matches the ontology state names that `FeatureStateEncoder.classify` writes into `feature_states`. The reconstruction path (`xauusd_episode_semantic_reconstruction.py:419-420`) stores those names. `attach_agreement` copies `tension` through, and `build_agreement` puts `CONFLICT` notes there.

`build_propositions` raises `RuntimeError` if an exit kind is missing. The four builders always emit both exit kinds, so that branch is the construction guard.

Need to see:
- none. `dir_sign_shape` was read; it is the packet stub.

```python
def test_buyside_grab_long_is_conflict():
    from research.episode_propositions import build_direction_alignment, dir_sign_shape

    assert dir_sign_shape("BuySideLiquidityGrab") == -1
    assert dir_sign_shape("SellSideLiquidityGrab") == 1
    p = build_direction_alignment({
        "episode_id": "E",
        "crt": {"state": "SWEEP", "event": {"direction": "LONG"}},
        "feature_states": {"trend_bias": "Bullish"},
        "market_shape": {"name": "BuySideLiquidityGrab", "matched": True},
    })
    assert p.relation == "CONFLICT"
```

That test fails on the current source: `dir_sign_shape("BuySideLiquidityGrab")` is `+1` and the proposition relation is `SAME_EVENT`.

STATUS: DONE
checked: 2026-10-24
