I'll read the handoff and follow it exactly: file reads and search only, no edits and no commands.The packet is eight reviews. I'll check the suspicious spots in source before deciding what is a real behaviour gap.## PACKET C-0102

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/retrieval_api.py:38 | `return {"ok": True, **st}` lets `IndexStore.status()` replace `ok`. That method sets `"ok": bool(man)` (`src/retrieval/index_store.py:180`). A missing or unreadable manifest makes `_load_manifest` return `{}` (`index_store.py:321-328`), so `bool(man)` is false. The HTTP body is `ok: false` with no `error`, which is the same flag the `except` branch uses for a failed call. | `ok` means the status call succeeded. Index presence stays in `manifest` / the exists flags. | No `index_manifest` file. `status_payload()` returns `ok` false and no `error`. Not executed this session; the merge follows from the two returns. | Med | 95 | Set `ok` after the spread, or rename the store flag (for example `index_present`) so it cannot collide. |
| 2 | src/retrieval/config.py:252-256 | A set but non-numeric `RAG_CANDIDATE_N` is swallowed (`except ValueError: pass`) and the literal 600 is kept. `RAG_TOP_K` on the lines above has no such swallow, so a bad `RAG_TOP_K` fails pipeline init and `status_payload` reports `ok: false`. | A present env value either replaces that field or fails visibly. A typo should not look like the default. | `RAG_CANDIDATE_N=600x`. `candidate_n` stays 600 and status can still be `ok: true`. | Low | 90 | Use the same strict `int` conversion as `RAG_TOP_K`, or surface the `ValueError` instead of `pass`. |

Need to see: none. `IndexStore.status` / `_load_manifest` were read to resolve the `ok` key.

No High issue.

## PACKET C-0103

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/run_trace_api.py:121 | `jsonl = d / m.get("jsonl", "")` trusts the manifest string. `run_id` is confined (`_RUN_ID_RE`, lines 35-39). The jsonl path is not checked to stay under `d`. The snapshot writer stores a basename (`bar_structure_snapshot.py:369`); a manifest that does not is still honoured. | Read `<root>/<run_id>/<INSTR>_bar_structure.jsonl` inside that run directory. | Manifest `{"jsonl": "../other.jsonl", "status": "running"}` with `cursor=byte`. `read_jsonl_from` opens the path outside the run dir. | Med | 90 | Resolve `jsonl`, require it to be a relative path, and reject it unless `path.resolve()` stays under `d.resolve()`. |
| 2 | src/control_plane/run_trace_api.py:132 vs :96-137 | Row mode clamps with `start = max(0, int(offset))`. Byte mode passes `int(offset)` to `fh.seek(offset)`. The bars route forwards a negative query int (`server.py:1778-1783`). | Both cursors should treat a negative offset as an empty or restarted read, not raise on one cursor and clamp the other. | `offset=-1`, `cursor=byte`. Seek from the start with a negative offset raises. `cursor=row` starts at row 0. Seek failure was not executed here. | Low | 90 | Clamp the byte offset with `max(0, offset)` before `seek`, as the row path already does. |
| 3 | src/control_plane/dot_graph_context.py:49-60 | `_file_to_module` never uses `repo_root`. Any path whose segments contain `src` becomes a module name. `resolve_flow_for_command` then matches that name against flow `modules`. | Map only files under this repo's `src/`. Anything else returns `None`. | Script `D:/other/src/core/engine.py` with `repo_root=D:/Tradelatest` returns `core.engine` and can select the flow that lists `core.engine`. | Med | 92 | Anchor on `repo_root / "src"` and return `None` when the file is not under that directory. |
| 4 | src/control_plane/server.py:75-79 | `_tail_jsonl_lines` turns every `open`/`read` failure into `[]`. The docstring only says malformed lines are skipped. A missing file is already `[]` at line 73, so this `except` hides decode and permission errors as an empty tail. | IO failures should be distinct from an empty log. Malformed lines can still be skipped. | A findings file that cannot be read as utf-8. The agent endpoint returns `{"findings": []}` with no error. | Low | 88 | Catch `UnicodeDecodeError` / `OSError` only if the caller wants fail-open, and return an `error` field rather than a silent empty list. |

Need to see: none.

No High issue.

## PACKET C-0104

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/code_context_extractor.py:157-169 | Phase 3 inserts every remaining top-level symbol from a traceback file with `source: "traceback_file"`. The module docstring (line 7) says traceback files contribute only the hit functions. The function docstring (line 114) lists `source` as `"traceback"` or `"main_script"` only. Those extra symbols compete for the `_MAX_SYMBOLS` cap (8). | Traceback input contributes the symbols that contain the hit lines. | Stderr `File "D:/Tradelatest/src/core/engine_runner.py", line 10` on a module with many top-level defs and a short main script. Slots fill with functions the traceback did not hit. | Med | 86 | Delete phase 3, or keep those symbols out of the capped list. If they stay, document `traceback_file` on the returned `source`. |
| 2 | src/control_plane/code_context_extractor.py:139-140 | `_symbols_hitting_line` matches a top-level class whose range covers the hit line (`_ast_symbols` only records top-level def/class, lines 74-82). The stored `code` is the class from its first line, cut at `_MAX_CODE_CHARS` (3000). A method near the bottom of a long class is outside that prefix. | The block should contain the function the traceback names. | A 400-line class, traceback line 350. The hit symbol is the class, and the snippet ends before the method. | Med | 88 | Record methods (or the innermost def) and slice `code` around the hit line. |
| 3 | src/control_plane/dot_graph_context.py:320-323 | `module_neighbors` is documented fail-open, but only `OSError` is caught. `read_text(encoding="utf-8")` raises `UnicodeDecodeError` (a `ValueError`) on a non-utf-8 `graph.dot`. | A bad graph file returns empty neighbour lists, the same as a missing file. | `graph.dot` containing a single `0xFF` byte. The call raises instead of `{depends_on: [], imported_by: []}`. Not executed. | Low | 90 | Catch `(OSError, UnicodeDecodeError)` and return the empty neighbour dict. |
| 4 | src/control_plane/server.py:38-43 | Any exception from `get_prod_section("context_report")` is re-raised as `ConfigKeyMissingError(["context_report"])`. A JSON parse failure or a missing file is reported as a missing section. `from exc` keeps the cause on the traceback, not in `str(exc)`. | A missing section is a missing-key error. A corrupt config file stays a parse/IO error. | Active config file with invalid JSON. The caller sees `context_report.context_report` missing. | Low | 82 | Map only the section-absent `RuntimeError`. Let parse and IO errors propagate. |

Need to see: none. `_ast_symbols` and `_MAX_CODE_CHARS` were read to confirm the class truncation.

No High issue.

## PACKET C-0106

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/report_api.py:131-139 | Each stdout and stderr line is written straight into a cell. There is no length cap and no strip of characters that are illegal in xlsx XML. One bad line raises out of `excel_bytes` (the only handled failure is a missing `openpyxl`). The workbook is not returned. | One log line per row, and the function returns xlsx bytes for a normal captured log. | A stdout line longer than 32767 characters, or a line containing a NUL. The exact exception class was not executed (openpyxl not invoked). | Med | 72 | Truncate each line to the xlsx cell limit and strip illegal XML controls before `cell(...)`. |

Need to see: `?.save` / `?.snapshot` from the call graph are `Workbook.save` and `JobManager.snapshot`. Neither changes this cell write.

No High issue.

## PACKET C-0107

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/context_report.py:330-334 | For `provider="api"`, `_env_required` raises `ConfigKeyMissingError` (a `KeyError`) when `ANTHROPIC_API_KEY` is absent (`context_report.py:24-27`). That call sits outside the `try`. The following `if not api_key` return never runs. `do_POST` catches `KeyError` before `Exception` and answers 404 (`server.py:2233-2234`). | The branch should return `{"ok": false, "error": "ANTHROPIC_API_KEY not set..."}`. | `provider="api"` and the variable unset, with `_load_dotenv` not filling it. The call raises. The route responds 404, not `ok: false`. | High | 95 | Catch `ConfigKeyMissingError` around `_env_required` and return the `ok: false` body. Do not subclass that signal as a bare `KeyError` on this path. |
| 2 | src/control_plane/context_report.py:239-253 | `json.loads` of a valid non-object (`[]`, `null`, `"text"`, `1`) skips the `JSONDecodeError` fallback. `sections.get` then raises `AttributeError`. `context_analysis` does not catch that. | A non-object analyst body should take the same `parse_warning` path as invalid JSON. | Model text `[]`. `AttributeError: 'list' object has no attribute 'get'`. Not executed. | Med | 95 | If the parsed value is not a `dict`, use the existing warning return. |
| 3 | src/control_plane/jobs.py:493 | `lines[-limit:]` with `limit=0` is `lines[0:]` because `-0 == 0`, so the whole history file is returned. A negative limit slices from the front (`lines[1:]` for `-1`). The route passes any parsed int through (`server.py:1958-1962`). The docstring says the last `limit` entries. | `limit <= 0` returns no rows. A positive limit returns that many trailing JSON objects. | History of 10 lines, `limit=0`. All 10 are returned. Not executed. | Med | 95 | If `limit <= 0`, return `[]`. Slice with `lines[-limit:]` only for a positive limit. |
| 4 | src/control_plane/jobs.py:488 | `command_id` is interpolated into a filename with no check. The route takes the raw path suffix (`server.py:1957`). | Read only `<history_dir>/<command_id>.jsonl` where `command_id` is a single path segment. | `command_id` `../../logs/agent_audit`. The opened path leaves the history directory. | Med | 88 | Reject `command_id` unless it matches the registry id pattern (no slashes, no `..`) and the resolved path stays under `_history_dir`. |
| 5 | src/control_plane/jobs.py:467-472 | `dashboard_snapshot` turns any `extract_fields` exception into `fields: []`. `live_monitors` does not. The dashboard UI renders an empty field list as "No data yet". | A failed extract should be visible (the per-field `error` entries `extract_fields` already builds, or an error on the card). | `extract_fields` raises. The card shows the same empty fields as a command that has not produced monitor values. | Low | 84 | Let per-field errors through. On an unexpected exception, set an `error` on the card instead of `[]`. |

Need to see: none. `_env_required`, the `do_POST` `KeyError` handler, and the history route were read.

High test (would fail on current code; not run):

```python
def test_context_analysis_missing_api_key_is_ok_false(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(
        "control_plane.context_report._load_dotenv", lambda: None
    )
    from control_plane.context_report import ContextReportAPI

    out = ContextReportAPI().context_analysis(
        {}, {}, [], [], provider="api"
    )
    assert out["ok"] is False
    assert "ANTHROPIC_API_KEY" in out["error"]
```

## PACKET C-0108#1/3

Verified while reading the handler, not by running it: `ui_html` has no production caller. `GET /` redirects to `/ui_kits/control_plane/` (`server.py:1907-1909`). Tests call `ui_html()`. The rows below are about this string when it is rendered.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/server.py:469 | `populateFilePicker` writes each server path into `innerHTML` with no escaping. `files_payload` returns repo-relative paths (`server.py:172-176`). | A file name is text in an option, including names that contain quotes or `<`. | A match `data/a"><img src=x>.csv` breaks out of the option markup. | Low | 90 | Set option `textContent` / `value` from the DOM API, or escape `&`, `<`, `>`, and quotes. |
| 2 | src/control_plane/server.py:425-438 | `validateArg` uses `parseFloat` for every numeric field, including `kind==="int"`. `1.9` is inside a typical min/max and returns true. The number input in this window sets `step="1"` for ints (line 501) but the checker does not enforce it. | An int field rejects a fractional value. | Int arg min 0 max 10, value `1.9`. `validateArg` returns true. | Low | 92 | For int fields, require `Number.isInteger` after parse, or parse with the same rule as `collectArgs` (next window). |
| 3 | src/control_plane/server.py:489-491 and :466-468 | The file-multi markup does not set `data-required`. `populateFilePicker` then uses the false branch: placeholder "— none (use data_dir) —". `analysis.compress_logs` has a required file-multi `logs` and no `data_dir` (`registry.py:624`). | A required multi-file field should say that a file must be selected. | Open Compress Logs. The logs picker offers "none (use data_dir)". | Low | 90 | Set `data-required` from `arg.required`, and use a placeholder that matches a required multi-file field. |

Need to see: `collectArgs` (below line 524) for how a fractional int is actually posted. Not guessed here.

No High issue.

## PACKET C-0108#2/3

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/server.py:821-825 | Stop calls `/runs/${latestRunId}/stop`. `latestRunId` is set only when this page's `runCommand` gets a run id. It is not the selected history row and it is not restored on reload. | Stop the run the operator is looking at, or the newest running server run. | Start a run, reload, click Stop Latest Run. `latestRunId` is null and the handler returns immediately. The server run keeps going. | Med | 93 | Track the selected run id (or the newest run with status `running`/`queued` from `/runs`) and stop that id. |
| 2 | src/control_plane/server.py:823-825 | `runCommand` always reads `payload.run.run_id`. It does not check `resp.ok`. A 400 body `{"error": "..."}` throws before any message is shown. `do_POST` returns those bodies for `ValueError` (`server.py:2235-2236`). | A rejected create shows `error` and does not mark the playbook step. | POST returns `{"error": "Missing required argument: csv"}`. The click fails on `payload.run` with no UI error. | Med | 94 | If `!resp.ok` or `!payload.run`, write `payload.error` into the inspector and return. |
| 3 | src/control_plane/server.py:635-644 | The preview concatenates values with spaces and no quotes. The real launcher builds a list argv (`registry.py:1219-1257`) and quotes only in `shell_preview`. | The preview is the command that will run, including paths that contain spaces. | File arg `data/my file.csv`. Preview is `python script.py --csv data/my file.csv`, which is two argv tokens. The POST body sends one string. | Low | 90 | Build the preview with the same quoting as `shell_preview`, or show the argv list. |
| 4 | src/control_plane/server.py:700 | For `format==="timestamp"`, the first `.` through the next non-`Z` run is deleted, then the literal ` UTC` is appended. A fractional offset timestamp loses the offset and is labelled UTC. Numeric monitor values are UTC (`monitors.py:271-274`); a string timestamp is returned unchanged and then mislabelled here. | Show the instant in the offset it actually has. | Value `2026-10-24T15:30:00.000+05:30` renders as `2026-10-24 15:30:00 UTC`. | Med | 90 | Parse with `Date` and format in UTC, or show the original offset. Do not strip from `.` to end when the zone is `+hh:mm`. |
| 5 | src/control_plane/server.py:588-592 | The compress-logs output path is rewritten only when a file is selected. Clearing the selection leaves the previous `logs/compressed_<base>.json` in the field, and `updatePreview` still runs. | An empty selection clears the derived output, or restores the schema default. | Select `logs/opportunities_xau.jsonl`, then clear the selection. Output stays `logs/compressed_xau.json`. | Low | 90 | In the `else` of `if (first)`, set `outEl.value` back to `outArgDef.default` or `""`. |

Need to see: none for these rows.

No High issue.

## PACKET C-0108#3/3

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | src/control_plane/server.py:977-983 | On `data.ok`, `data.analysis` is split into lines and assigned to `innerHTML`. The Python string emits a real newline split to the browser (`split("\n")`), so line breaks work. The line text is not escaped. `llm_analysis` returns model text (`report_api.py:262`). | Bullet text is shown as text. | Analysis line `• <img src=x onerror=alert(1)>`. The image handler runs in the page. | Med | 93 | Escape each line, then insert it with `textContent`, and style the bullet in the element. |
| 2 | src/control_plane/server.py:919-976 | `downloadExcel` and `runLlmAnalysis` close over the modal DOM and do not record the run id for that request. `closeReport` nulls `_reportRunId` but does not ignore an in-flight response. A later `showReport` reuses the same nodes. | A response applies only to the run id that was current when the request started. | Start LLM analysis for run A, close, open run B. A's JSON arrives and writes A's analysis into B's modal. | Med | 90 | Capture `const requested = _reportRunId` before `await`, and return if `requested !== _reportRunId` after the response. |

Need to see: none. The `\\n` in the file is a Python escape inside the triple-quoted page; it is not a split on the two characters `\` and `n`.

No High issue.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
