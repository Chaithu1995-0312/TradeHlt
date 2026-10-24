I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file is loaded. I'll read the registry functions the packets cite so the review stays on the code, not the call-graph guesses.## PACKET A-0098

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:62-71` versus the cleanup at `:72-83` | `os.open` with `O_CREAT\|O_EXCL` creates the lock, then `os.write` records the pid. The `try`/`finally` that closes the fd and unlinks the lock starts only after that write. An `OSError` from `os.write` leaves the function before `yield`, so the lock file stays and the fd is not closed. Later `promote` calls sit in `FileExistsError` until `TimeoutError` at 5s. Runtime not executed. | A failed lock setup removes the file it just created. | Fill the disk after `os.open` succeeds so `os.write` of the pid raises. `rr_registry.lock` remains. The next `RRModelRegistry.promote` raises `TimeoutError`. | Med | 90 | Put `close` and `unlink` in a `finally` that runs for every successful `os.open`, including a failed pid write. |
| 2 | `src/core/model_registry.py:63` and `:65-70` | The pid is written and never read. A holder that dies after `os.open` never reaches `unlink`. Every later acquire waits 5s and raises `TimeoutError`. | A lock whose holder is not alive is removed and the acquire retries. | Kill the process after the lock file exists and before `unlink`. The next promote raises `TimeoutError` on every call until the file is deleted by hand. | Low | 84 | If the pid in the lock is not a live process, unlink and retry inside the deadline. |
| 3 | `src/core/model_registry.py:1047-1049` | Every value is set `active=False`, then the named version is set `active=True`, with no `model_file` check. `register_dataset` (`:998`) stores `model_file=None`. `get_active_entry` (`:1068`) skips that row. A successful promote can clear a row that has a model and leave the only active row unloadable. | Refuse a version whose `model_file` is missing, and leave the previous active row unchanged. | Entry `m` with `model_file` set and `active=True`, entry `ds` with `model_file=None`. `promote("ds")` returns `(True, "RR promoted: ds")`. `get_active()` is `"ds"`. `get_active_entry()` is `None`. | Med | 86 | If `reg[version].get("model_file")` is missing, return `(False, reason)` before changing flags. |
| 4 | `src/inout/live_rail/resilience.py:27-28` | `max_delay_s` caps the backoff, then the cap is multiplied by `0.5 + random.random()`, which is in `[0.5, 1.5)`. The sleep can be almost 1.5 times `max_delay_s`. | The configured maximum is the longest sleep. | `base_delay_s=1`, `max_delay_s=30`, `attempt=10`. The pre-jitter delay is 30. A jitter draw of 1.4 sleeps 42s. | Low | 92 | Apply the jitter first, then `min(max_delay_s, ...)`. |

Need to see: none. `_file_lock` calls `time.sleep` (`model_registry.py:71`). `ReconnectPolicy.sleep` is reached from `binance_ws_adapter.py:86` (`attempt` starts at 0 and increments after the sleep). The `[inout]` FeatureStore card does not describe `RRModelRegistry.promote`. No live-bar defect filed. F-060 not re-reported. Lock and jitter behavior was not executed.

No High issue.

## PACKET A-0099

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:1134-1136` and `TradeNetRegistry.register` at `:1150-1166` | Any `_load` failure logs and returns `{}`. `register` then `_save`s a registry that contains only the new version. The unreadable file is replaced. `RRModelRegistry._load` (`:973-977`) has the same swallow; `get_active` then returns `None`. | A file that cannot be parsed is left untouched and the call fails. | `tradenet_registry.json` contains `{not json`. `register("v1", "m.pth", {"auc_p_tp1": 0.6})` writes a one-entry JSON file. The previous bytes are gone. | High | 93 | On `JSONDecodeError` / `OSError`, re-raise. Return `{}` only when the file is missing. |
| 2 | `src/core/model_registry.py:1057-1059` versus `:1068` | `get_active` returns the first `active=True` version, including `model_file=None`. `get_active_entry` requires `model_file`. `build_rr_dataset.py:165` treats `get_active_rr() is None` as "nothing active" and then auto-promotes. An active dataset-only row blocks that branch while the loader still gets `None`. | Both readers use one predicate: a version is active only when it has a model file. | Registry `{"ds": {"active": true, "model_file": null}}`. `get_active()` is `"ds"`. `get_active_entry()` is `None`. | Med | 88 | Use the `:1068` predicate inside `get_active`. |
| 3 | `src/core/model_registry.py:1150-1166` | `register` loads, inserts, and saves with no `_PROMOTE_LOCK` and no file lock. `promote` (`:1188`) holds both, then a stale `register` snapshot can be saved over that write. | Every writer of `tradenet_registry.json` uses the same lock as `promote`. | Promote and register each load the same dict. Promote saves version B active. Register then saves its older dict. B is inactive. | Med | 86 | Take `_PROMOTE_LOCK` and `_file_lock` around register's load and save. |
| 4 | `src/core/model_registry.py:1057-1059` | Two `active=True` entries return the first key. `_save` calls `_assert_single_active(..., active_key="active")` (`:980`) before a write. The read does not. | A dual-active file raises, matching the write guard. | `{"a": {"active": true}, "b": {"active": true, "model_file": "m.json"}}`. `get_active()` returns `"a"`. | Low | 90 | Call `_assert_single_active` from `get_active` and `get_active_entry`, or return `None` and log the violation. |

Need to see: none. The packet chain `get_active` → `get_active_entry` → `list_versions` → `TradeNetRegistry.register` is not a call chain in the source. Each function was read on its own. `TradeNetRegistry._load`'s body was read; the packet shows only its signature. Runtime not executed. F-060 not re-reported.

```python
def test_register_tradenet_does_not_replace_unreadable_registry(tmp_path):
    from core.model_registry import TradeNetRegistry
    path = tmp_path / "tradenet_registry.json"
    path.write_text("{not json", encoding="utf-8")
    registry = TradeNetRegistry(models_dir=tmp_path)
    registry.register("v1", "m.pth", {"auc_p_tp1": 0.6})
    assert path.read_text(encoding="utf-8").startswith("{not json")
```

Not executed. Current `register` replaces the file with JSON, so the assertion fails.

## PACKET A-0100

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:1134-1136` | Any read error becomes `{}` after a warning. `get_active`, `get_active_version`, and `list_versions` then look like an empty registry. | A corrupt file fails visibly. An empty result is reserved for a missing file. | `tradenet_registry.json` is `{`. `get_active()` returns `None`. | Med | 92 | Re-raise parse and OS errors from `_load`. |
| 2 | `src/core/model_registry.py:1272-1273` and `:1284-1286` | A non-empty `__active__` value is returned as the version. Neither reader checks that the version is a key in `reg`. `get_active_entry` then does `reg.get(v)` on a separate load (`:1298-1299`) and can return `None` for that same name. | Return a map value only when that key exists and its value is an entry dict. | `{"__active__": {"XAUUSD": "ghost"}, "v1": {"active": true, "instrument": "XAUUSD", "model_file": "m.pth"}}`. `get_active_version("XAUUSD")` returns `"ghost"`. | Med | 90 | If `v not in reg` or the value is not a dict, ignore the map slot and use the flag scan. |
| 3 | `src/core/model_registry.py:1090-1093` and `get_active_entry` at `:1301-1305` | Migration keeps the last active version per instrument and does not warn. Both entries stay `active=True`. `get_active` returns the map's winner (`:1272-1273`). `get_active_entry()` with no instrument returns the first flagged entry, which can be the other version. The map is not written back, so the next load migrates again. | Two active versions for one instrument fail closed, matching `_assert_single_active_per_instrument`. | `{"v1": {"active": true, "instrument": "XAUUSD"}, "v2": {"active": true, "instrument": "XAUUSD"}}` and no `__active__` key. After `_load`, the map's `XAUUSD` slot is `"v2"` (last key). `get_active_entry()` returns the `v1` dict. | Med | 86 | On a second active version for the same instrument, raise, or record one winner and clear the other flag before anyone reads. |
| 4 | `src/core/model_registry.py:1296-1299` | `get_active_entry` loads `reg`, then `get_active_version` loads the file again, then the first dict is indexed with the second load's version. A writer between the two loads can make `reg.get(v)` miss a version that the second load just published. | One load supplies both the map and the entry. | Process A is inside `get_active_entry("XAUUSD")` after the first `_load` (no `v_new`). Process B registers and promotes `v_new`. A's second load returns `"v_new"`. `reg.get("v_new")` on the first snapshot is `None`. | Med | 78 | Call `get_active_version` against the dict already loaded, under the same file lock writers use. |

Need to see: none. `list_versions` does not call `register`. The unresolved `?.register[4]` edge is a name collision, not a call. Runtime not executed. F-060 not re-reported. The legacy "first instrument in `__active__`" behavior is what `get_active`'s docstring describes.

No High issue.

## PACKET A-0101

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:424-427` and `register_gaussian` at `:443-471` | Gaussian `_load` turns any failure into `{}`. `register_gaussian` then replaces `gaussian_registry.json` with the new entry only. | A file that cannot be parsed is left untouched and the call fails. | `gaussian_registry.json` contains `{not json`. `register_gaussian("v1", "m.json", ["x"], {"corr_expected_rr": 0.2})` writes a one-entry file. | High | 93 | Re-raise from `_load` on parse and OS errors. Save only a dict that was actually read, or an empty dict when the file is absent. |
| 2 | `src/core/model_registry.py:443-471` versus `promote_gaussian` at `:506` | `register_gaussian` is a read-modify-write with no `_PROMOTE_LOCK` and no file lock. `promote_gaussian` holds both. | Register and promote share one lock. | Promote and register each load the same dict. Promote saves version B active for `XAUUSD`. Register then saves its older dict. B is inactive. | Med | 86 | Take the same lock pair as `promote_gaussian` around register's load and save. |
| 3 | `src/core/model_registry.py:448-456` | The caller `feature_schema` list is stored as given. `schema_version` is `schema_for_model("gaussian").version` with no check against `n_features` or `features`. The current `SchemaObject` has `version="3.0"` and `n_features=len(CANONICAL_FEATURES)` (`feature_schema.py:346-350`). | Reject a list whose length or names differ from the schema object being stamped. | `feature_schema=["only_one"]` and metrics `{"corr_expected_rr": 0.4}`. The saved entry has `schema_version` `"3.0"` and a one-name list. `register_gaussian` returns that entry. | Med | 90 | Compare `feature_schema` to `schema_for_model("gaussian").features` and raise on a mismatch. |
| 4 | `src/core/model_registry.py:252` | After the registry and `active.txt` are written, `print` emits `✅` and only then `return True, reason`. The same order sits on the reject path at `:261`. A `UnicodeEncodeError` on a cp1252 stdout skips the return after a successful promote. This process's console encoding was not read. | Promotion status is returned even when the console cannot encode the status glyph. | A cp1252 stdout and a promote that passes the margin. The new model is already `promoted=True` on disk. The caller sees `UnicodeEncodeError` instead of `(True, reason)`. | Med | 70 | Return before printing, and send the line through `src/utils/console_safe.py`. |
| 5 | `src/core/model_registry.py:223-224` and `get_active` at `:300-305` | `try_promote` treats `promoted_names[0]` as the only incumbent. A second `promoted=True` row is left set, so `_save` raises `RuntimeError` instead of returning `(False, reason)`. `get_active` logs that GOV-3 violation and still returns `promoted[0]`. | A dual-promoted registry is refused on read and on promote. | `{"a": {"promoted": true, "composite_score": 0.9, "name": "a", "accuracy": 0.5}, "b": {"promoted": true, "composite_score": 0.1, "name": "b", "accuracy": 0.5}}`. `get_active()` returns `"a"`. | Med | 91 | If more than one row is promoted, return `(False, reason)` from `try_promote` and return `None` from `get_active`. |
| 6 | `src/core/model_registry.py:225-227` | With no promoted row, `current_score` is `0.0`. The first model must satisfy `score > promotion_margin` (default `0.02`). The module text says a model must beat the current best by the margin. | A first model with a finite score can become active, or the reason states that the bar is an absolute floor because there is no incumbent. | One registered model, `composite_score=0.01`, margin `0.02`. `try_promote` returns `(False, ...)` and the registry stays with zero promoted models. | Low | 68 | When `current_name` is `None`, promote if the score is finite, or compare against a configured absolute floor and say so in `reason`. |

Need to see: none. `ModelRegistry._load` (`:158-165`) has the same empty-on-error contract already visible on the Gaussian path above. Runtime not executed. F-060 not re-reported.

```python
def test_register_gaussian_does_not_replace_unreadable_registry(tmp_path):
    from core.model_registry import GaussianModelRegistry
    path = tmp_path / "gaussian_registry.json"
    path.write_text("{not json", encoding="utf-8")
    registry = GaussianModelRegistry(models_dir=tmp_path)
    registry.register_gaussian("v1", "m.json", ["x"], {"corr_expected_rr": 0.2})
    assert path.read_text(encoding="utf-8").startswith("{not json")
```

Not executed. Current `register_gaussian` replaces the file with JSON, so the assertion fails.

## PACKET A-0102

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:512-514` and `src/features/feature_schema.py:335`, `:349` | The guard loads `schema_for_model("gaussian").version`, which is the literal `"3.0"`. `SCHEMA_VERSION` in the same module is `"9.0"`. `SchemaObject.checksum` is never read. A missing or empty `schema_version` is skipped because the test is `if entry_schema_version and ...`. An entry stamped `"3.0"` matches today's object and is promoted. Git history of that literal was not run. | Promotion compares the canonical schema identity (version plus feature-list checksum). A missing stamp fails closed. | Entry `schema_version="3.0"`, `corr_expected_rr=0.4`, no current active model. `promote_gaussian` returns `(True, "First Gaussian deployment...")`. The same call with `schema_version` omitted also returns True. | Med | 76 | Compare against `SCHEMA_VERSION` and `schema.checksum`. Treat a missing `schema_version` as a mismatch. |
| 2 | `src/core/model_registry.py:544-556`, `:584-586`, `:622-626` | The active slot is `reg["__active__"][instrument]`. The entry's own `instrument` field is not set when the argument is omitted (`_default`) or when it disagrees with the entry. Demotion sets `reg[current_active]["active"] = False` and updates only the current instrument's map slot. Another instrument's slot can still name that version. `get_active_version` (`:642-645`) returns the map value with no flag check. | The map key, the entry's `instrument`, and `active` stay on one instrument. Clearing `active` removes every map slot that names that version. | Register `v1` with `instrument="EURUSD"` and `corr_expected_rr=0.2`. `promote_gaussian("v1", instrument="XAUUSD")` leaves `entry["instrument"]=="EURUSD"` and `__active__["XAUUSD"]=="v1"`. Later `promote_gaussian("v2", instrument="EURUSD")` for a second EURUSD entry sets `v1["active"]=False` while `__active__["XAUUSD"]` remains `"v1"`. `get_active_version("XAUUSD")` returns `"v1"`. | Med | 88 | Write `entry["instrument"]=instrument` before save. When clearing `active`, delete every `__active__` value equal to that version. |

Need to see: none. These functions do not compute ATR, swings, or a second candle-math producer. F-060, F-076, F-112, and F-116 not re-reported. Whether an on-disk gaussian entry is stamped `"3.0"` was not read. Runtime not executed.

No High issue.

## PACKET A-0103

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/core/model_registry.py:655-665` | Candidates are every other version for the instrument, sorted by `trained_at` descending. `candidates[0]` is the newest other version. `promote_gaussian(..., force=True)` then activates it. A version trained after the active one is selected. | Rollback activates the newest version whose `trained_at` is strictly before the active version. | `XAUUSD` entries `v1` at `2026-01-01`, `v2` at `2026-02-01` (active), `v3` at `2026-03-01` (not active), all with positive `corr_expected_rr`. `rollback_gaussian("XAUUSD")` promotes `v3`. | High | 92 | Keep candidates with `trained_at` less than the current entry's `trained_at`, then take the newest of that set. |
| 2 | `src/core/model_registry.py:655-658`, with the `_default` slot written at `:555-556` and `:584-586` | `promote_gaussian` records the instrument on `__active__` only. It does not set `entry["instrument"]` when it falls through to `"_default"`. Rollback keeps rows whose `instrument` field equals the argument. Those rows fail the filter. | A `_default` promotion is visible to rollback, or rollback reads the `__active__` history rather than the entry field. | Two entries with no `instrument` field. Promote `v1`, then promote `v2`. Both land on `__active__["_default"]`. `rollback_gaussian("_default")` returns `(False, "no_history")` and `v2` stays active. | Med | 92 | Set `entry["instrument"]=instrument` inside `promote_gaussian` before save, including the `_default` path. |
| 3 | `src/core/model_registry.py:677` and `:684` | `print_gaussian_leaderboard` marks `← ACTIVE` by comparing each row to `get_active_gaussian()`. That method (`:637-640`) returns `get_active_version("EURUSD")` only. | Each row is marked from the active version for that row's instrument. | Only `XAUUSD` / `v1` is active. The leaderboard prints `v1` with an empty Active column. | Med | 95 | Resolve `get_active_version(e.get("instrument"))` per row. |
| 4 | `src/core/model_registry.py:650-665` | The predecessor is chosen from an unlocked `_load`. `promote_gaussian` locks and loads again, then force-promotes the already chosen name and demotes whoever is active at that later load. | Choose the predecessor and promote it under one lock. | Rollback loads `current=v2` and chooses `v1`. Another process promotes `v3`. Rollback's `promote_gaussian("v1", force=True)` demotes `v3`. | Low | 72 | Hold `_file_lock` across the candidate pick and the promote, or re-read `current` inside `promote_gaussian` and refuse when it changed. |

Need to see: none. `get_active_version` (`:642-645`) returns `__active__.get(instrument)` and was read; the packet marks it trivial. `register_zone_gate` only forwards to `ZoneGateRegistry.register`. The unresolved `?.promote` / `?.register` names are not a single callee. Runtime not executed. F-060 not re-reported.

```python
def test_rollback_gaussian_returns_to_predecessor_not_newer_experiment(tmp_path):
    from core.model_registry import GaussianModelRegistry
    registry = GaussianModelRegistry(models_dir=tmp_path)
    registry.register_gaussian(
        "v1", "m1.json", ["a"],
        {"corr_expected_rr": 0.2, "trained_at": "2026-01-01T00:00:00Z"},
        instrument="XAUUSD",
    )
    registry.register_gaussian(
        "v2", "m2.json", ["a"],
        {"corr_expected_rr": 0.3, "trained_at": "2026-02-01T00:00:00Z"},
        instrument="XAUUSD",
    )
    registry.register_gaussian(
        "v3", "m3.json", ["a"],
        {"corr_expected_rr": 0.05, "trained_at": "2026-03-01T00:00:00Z"},
        instrument="XAUUSD",
    )
    ok, _reason = registry.promote_gaussian("v2", instrument="XAUUSD")
    assert ok
    ok, _reason = registry.rollback_gaussian("XAUUSD")
    assert ok
    assert registry.get_active_version("XAUUSD") == "v1"
```

Not executed. Current `rollback_gaussian` selects `v3`, so the last assertion fails.

STATUS: DONE
checked: 2026-10-24
