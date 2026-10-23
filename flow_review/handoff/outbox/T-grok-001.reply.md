I'll read the handoff and follow it exactly, without editing any file.The packet file is longer than one read. I'll finish it and check the source only where a finding would otherwise be a guess.## PACKET D-0273#1/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `scripts/governance/_build_doc_tracking_index.py:204-213` | Within `(topic, family_key(doc_name))`, the newest mtime is `PRIMARY` / `LATEST` and every older sibling is `SECONDARY` or `ARCHIVE_CANDIDATE`. `authority` is stored on the row and never read by this ranker. | Rank with the rule this same `main` writes at lines 497-498: highest `Authority_Tier` first, and mtime only inside one tier. | Same topic, `family_key` collapses `crt_closure_v1.md` (2026-07-01, `TIER1_CLOSURE`) and `crt_closure_v2.md` (2026-08-01, `UNCLASSIFIED`). The August file becomes `PRIMARY`; the closure file becomes `ARCHIVE_CANDIDATE`. | Med | 90 | Sort by an authority rank, then mtime. Keep a lower tier from replacing `TIER0_*` / `TIER1_*`. |
| 2 | `scripts/governance/_build_doc_tracking_index.py:197` | Family identity is `family_key(doc_name)` only. Distinct paths in one topic that share a basename (or a name that the helper strips to the same key) become one family. | Include the relative directory in the family identity so only real version/date siblings share a family. | `docs/governance/README.md` (newer) and `docs/governance/archive/README.md` (older). Both are topic Governance and family `readme`. The archive README is marked `ARCHIVE_CANDIDATE` with notes telling the reader to use the other README. | Med | 86 | Key the family by parent path plus the stripped stem. |
| 3 | `scripts/governance/_build_doc_tracking_index.py:168-169` | `OSError` from `stat` `continue`s. That path is absent from `rows` and from every sheet. | Keep a row whose freshness/size is an explicit error, so a skipped file stays distinct from a file the collector never saw. | A listed markdown path that raises `OSError` on `stat` (locked file, or a path that disappears after `collect_files`). The workbook still saves, `TOTAL_ROWS` omits it, and there is no error line. | Med | 92 | Append a row with `freshness=STAT_FAILED` and count those rows in the summary. |
| 4 | `scripts/governance/_build_doc_tracking_index.py:103-105` (consumed at `main:414`) | `days = (SESSION_DATE - mtime).days` with `SESSION_DATE` fixed at 2026-08-06. `days <= 1` includes every negative day count, so every mtime on or after the anchor returns `TODAY/YESTERDAY`. Line 414 then puts all of those rows on `Hot_Recent_30d`. | Treat day 0 and day 1 as `TODAY/YESTERDAY`. Give mtimes after 2026-08-06 their own bucket, and keep `Hot_Recent_30d` to a 30-day window. | mtime 2026-10-24. `days` is negative, the label is `TODAY/YESTERDAY`, and the row is listed as hot-30d even though it is 79 days after the anchor the legend names. | Med | 88 | Branch on `days < 0` before the `<= 1` test. Build the hot sheet from that bucket plus a real 30-day span. |

Need to see:
- Resolved by read: `collect_files`, `infer_topic`, `authority_hint`, `freshness_bucket`, `family_key`. `authority_hint` returns the tier strings; the ranker in this window does not use them.
- `relative_to` `ValueError` at lines 172-173 replaces the path with the bare filename. Current `collect_files` only yields paths under `ROOT`, so that branch is unreachable from this collector. Not filed.
- Unresolved graph names `?.save` / `?.search`: `save` is `Workbook.save` in the next window. This window does not call `search`.

High issues: none.

## PACKET D-0273#2/2

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `scripts/governance/_build_doc_tracking_index.py:568-579` | After both workbooks are saved, totals, topic names, and `doc_name` go out through bare `print`. | Send any non-ASCII console text through `src/utils/console_safe.py`, per the script rule for cp1252 consoles. | A collected file named `café.md`. On a cp1252 console the `TOP20_HOT` / topic-count print raises `UnicodeEncodeError` after `DOC_TRACKING_INDEX.xlsx` has already been written. | Low | 82 | Print through `console_safe`. |

Need to see:
- Resolved by read of the first half of `main`: `rows`, `by_topic`, `hot`, `amb_count`, `thin`, and `header_font` are all defined before line 460.
- The two `wb.save` calls write the same workbook to `docs/governance/DOC_TRACKING_INDEX.xlsx` and `DOC_TRACKING_INDEX.xlsx`. Those paths match `Workbook_Path` at lines 510-511.
- Re-running `main` replaces both files, including `Discussion_Tracker`. That matches the module docstring (a generated inventory). The `Update_Rule` string is human procedure stored in the sheet. Not filed.

High issues: none.

## PACKET D-0275

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `scripts/governance/behavioral_constant_authority_trace.py:165-177` | `git rev-parse HEAD` ignores `returncode`. Empty stdout becomes `"unknown"`. Any exception also returns `"unknown"`. The caller keeps going and can still mark the pass complete. | On a non-zero exit or a failed spawn, record a distinct failure (or raise) so a missing pin is distinct from a resolved pin. | Run outside a git repo, or with `git` absent. `repository_pin` is `"unknown"` and the closure document is still written. | Med | 93 | Use `check=True` or branch on `returncode`. Use a token such as `GIT_FAILED` on the exception path. |
| 2 | `scripts/governance/behavioral_constant_authority_trace.py:1554-1556` | The closing section is a fixed sentence: stop, do not implement PLAN-001..003, and start with RECERTIFIED PLAN-001. It does not read `doc["implementation_plans"]`. | State the `recertification_status` values just printed in the plan table. | Current `_recertify_plans` sets PLAN-001 and PLAN-002 to `IMPLEMENTED` and PLAN-003 to `REVISED`. The table shows those statuses; the next paragraph still says the work is unstarted and PLAN-001 is `RECERTIFIED`. | Med | 90 | Build the next-step lines from `implementation_plans`. |
| 3 | `scripts/governance/behavioral_constant_authority_trace.py:1038-1046` | DS-004 is a fixed record: path "missing keys for min_depth + risk/scoring weight vectors", status `PROVEN_NOT_IMPLEMENTED`. | When PLAN-001 and PLAN-002 are `IMPLEMENTED` for those same keys, this record's status should be the implemented state (or `SUPERSEDED` if the row is kept as history). | The same module's `_recertify_plans` marks PLAN-001 and PLAN-002 `IMPLEMENTED` for `retest_min_depth_atr_fraction` and the two weight vectors. `scan` emits both that plan list and DS-004. | Med | 90 | Drive `surplus_status` from the plan records, or mark DS-004 `SUPERSEDED`. |
| 4 | `scripts/governance/behavioral_constant_authority_trace.py:1527` | Every plan note is sliced to 100 characters and then the literal `...` is appended. | Append `...` only when the note is longer than 100 characters. | `revision_notes="ok"` renders as `ok...`, which states that text was removed. | Low | 92 | Add the suffix only if `len(revision_notes) > 100`. |

Need to see:
- Resolved by read: `visit_Constant` (lines 282-284) only records int/float constants through `_add`. It does not call `_surplus_records`, `_repo_pin`, or `render_md`. The inferred chain is not this function's call path.
- Resolved by read: `_recertify_plans` statuses used in rows 2 and 3. PLAN-001 `IMPLEMENTED`, PLAN-002 `IMPLEMENTED`, PLAN-003 `REVISED`.

High issues: none.

## PACKET D-0277

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `scripts/governance/behavioral_constant_authority_trace.py:293-294` | `SyntaxError` from `ast.parse` is caught and `continue` runs. The file stays in `_spine_paths` / `SPINE_MODULE_COUNT`. No candidate, no `UNPROVEN` row, and no error field is written. `CLOSURE_SCOPE_RESOLVED` stays true because it is only `spine_unproven == 0`, so `main` returns 0. | A declared spine file that fails to parse should fail the pass, or appear as an explicit parse-failure record that blocks closure. | `src/core/decision_engine.py` contains `def f(:`. The file is still a spine module. Its constants are missing. `status` can be `COMPLETE` and `main` returns 0. | High | 94 | Record a parse-failure row or re-raise. Set the scope gate false when any declared file fails to parse. |
| 2 | `scripts/governance/behavioral_constant_authority_trace.py:180-186` | A declared `_SPINE_REL_PATHS` entry that is not an existing file is omitted. `SPINE_MODULE_COUNT` is the count of files found. Nothing compares that count to the declared list. | A missing declared spine path should fail the pass or be reported as missing. The closure count should be against the declared list. | Delete or rename `src/core/decision_engine.py`. `_spine_paths` drops it, the scan's spine count shrinks, and `main` still returns 0. | High | 91 | When `not p.is_file()`, raise or append a missing-module record and fail `CLOSURE_SCOPE_RESOLVED`. |
| 3 | `scripts/governance/behavioral_constant_authority_trace.py:1412` and `:1456-1459` | Every scan stamps provenance conclusion `"PLAN-001 RECERTIFIED"` and top finding FND-CL-002 with the fixed sentence PLAN-001 `RECERTIFIED`, PLAN-002 `REVISED`, PLAN-003 `REVISED`. | Those sentences should copy `recertification_status` from the `plans` object this function already attaches. | `_recertify_plans` returns PLAN-001 `IMPLEMENTED`, PLAN-002 `IMPLEMENTED`, PLAN-003 `REVISED`. The same document's plan table and its top finding disagree on PLAN-001 and PLAN-002. | Med | 96 | Format FND-CL-002 and the provenance conclusion from `plans`. |
| 4 | `scripts/governance/behavioral_constant_authority_trace.py:371-378` | An int in `0..31` whose source line matches `for `, `range(`, `enumerate`, an index, or `split(` is `OUT_OF_SCOPE` immediately. Later rules, including the behavioral-function and SUR-008 arms, do not see it. | Apply the loop/index exclusion only to a real index or counter. Leave TTL / band / threshold integers for the behavioral rules. The module's own include list names TTL-like integers as in scope. | Source line `if hold_bars >= 12 and i in range(n):` with value `12` inside a behavioral function. The candidate is `OUT_OF_SCOPE` as a loop index, so it is never adjudicated. | Med | 78 | Narrow the regex to the token that is the index, or run this rule only when the constant's own name/context is the index. |
| 5 | `scripts/governance/behavioral_constant_authority_trace.py:1230-1253` | `SUR008_ANCHORS_FOUND` is true when any candidate has substring `min_depth` and value `0.1`, any `RiskScore` scope with value `0.35`, or any `0.35` in a file named `scoring_engine.py`. | Require the anchor id (`SUR008_MIN_DEPTH`, `SUR008_RISKSCORE_WEIGHT`, `SUR008_SCORING_ENGINE_WEIGHT`) or the specific weight binding. | Remove the `score_weights` default and leave an unrelated `0.35` in `scoring_engine.py`. The third check stays true, and `SUR008_ANCHORS_FOUND` stays true. | Med | 80 | Match `anchor_id` or the `score_weights` / `RiskScore.final` binding, and require all three weight components. |

Need to see:
- Resolved by read: `_attach_traces` does not change `scope_status`. `_classify_scope` never returns `UNPROVEN`. `_adjudicate_one` always starts from a non-empty verdict. `_recertify_plans` only emits `IMPLEMENTED` / `REVISED`. So `main`'s `return 0 if CLOSURE_SCOPE_RESOLVED else 1` agrees with `status == COMPLETE` on the current callees. It still stays 0 across findings 1 and 2, because those paths never increment `UNPROVEN`. Not filed as its own row.
- Resolved: `?.search` is `re.search` inside `_classify_scope`.
- Same staleness class, outside this window, so not a separate row: `_adjudicate_one` rationales at lines 778 and 789 still say there is no HOW key for min_depth and RiskScore.

```python
def test_enumerate_raw_syntax_error_fails_the_pass(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path

    src = Path("scripts/governance/behavioral_constant_authority_trace.py")
    spec = importlib.util.spec_from_file_location("bcat_syn", src)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    bad = tmp_path / "decision_engine.py"
    bad.write_text("def f(:\n", encoding="utf-8")
    monkeypatch.setattr(mod, "_spine_paths", lambda: [bad])
    with pytest.raises(SyntaxError):
        mod._enumerate_raw()
```

This fails on current code: `SyntaxError` is swallowed and `_enumerate_raw` returns `[]`.

```python
def test_missing_declared_spine_path_is_reported(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path

    src = Path("scripts/governance/behavioral_constant_authority_trace.py")
    spec = importlib.util.spec_from_file_location("bcat_miss", src)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "_REPO", tmp_path)
    monkeypatch.setattr(mod, "_SPINE_REL_PATHS", ["src/core/decision_engine.py"])
    assert len(mod._spine_paths()) == len(mod._SPINE_REL_PATHS)
```

This fails on current code: the missing path is dropped and `_spine_paths()` returns `[]`.

STATUS: DONE

checked: 2026-10-24
