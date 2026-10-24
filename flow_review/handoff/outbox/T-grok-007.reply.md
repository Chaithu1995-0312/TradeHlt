I'll read the handoff and follow it with file reads and search only — no edits and no commands.The packet file continues past the first six reviews. I'll read the rest before judging any of them.The batch has six packets and no KNOWN list. I'll read the cited functions and the helpers those findings depend on.## PACKET C-0008

Runtime was not executed. Findings are from source reads of `src/agent/agent_core.py`, `src/agent/grok_agentic.py`, `src/agent/executor.py`, and `src/agent/cli.py`. No KNOWN list was present in the packet.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/agent_core.py:156-158` | When `REGISTRY.get(step.tool)` is missing, the step is printed and `continue` runs the rest of the plan. `Executor.dispatch` would have returned `REFUSED:` and `turn` would have stopped (`agent_core.py:185-187`, `executor.py:69-70`). A later registered step still runs. `_derive_outcome` (`agent_core.py:195`, `305-311`) then takes `tool_calls[-len(plan.steps):]`. Skipped steps add no `ToolCall`, so a plan whose other calls succeeded is audited as `success`. | An unregistered plan step should stop the turn and record a refused/failed outcome for that step. Later steps should stay unrun. | Plan steps `missing.tool` then `advise.resize`. `missing.tool` is absent from `REGISTRY`. `advise.resize` is still dispatched. Audit outcome is `success` when the calls that did run succeeded. | High | 88 | On a missing spec, call the same refuse path as `dispatch` and `break`. Derive outcome from this turn's `ToolCall`s. |
| 2 | `src/agent/agent_core.py:100-115` with `src/agent/grok_agentic.py:160-166` | `detect_specialist` returns the first alias hit. `\bdiagnose\b`, `\bincident\b`, `\bfunnel\b`, `\bthroughput\b`, and `\bcampaign\b` force `ops_diagnose` or `campaign_run` and replace the classifier result. The legacy `PlanCompiler` path is skipped whenever those words appear. | A specialist goal should be forced when the specialist is named. A legacy intent the router already classified should keep the linear plan when the text only contains a generic noun. | `backtest BNBUSDT and diagnose the funnel` matches `\bdiagnose\b` then `\bfunnel\b`, forces `ops_diagnose`, and enters `_turn_goal`. The legacy backtest plan is not built. | Med | 78 | Match the display name / key (`ops doctor`, `campaign runner`, `truth janitor`) before generic nouns, and keep a classified legacy intent when no specialist name is present. |
| 3 | `src/agent/grok_agentic.py:192-195` | Aliases are applied longest-first. `ask grok agentic` (16 chars) is a prefix of `ask grok agentic ai …`. The loop returns the remainder, so the mid-string pattern at `197-202` never sees a leading spaced brand. | The whole brand prefix, including `ask grok agentic ai`, should be removed so classification sees the goal text. | `Ask grok agentic ai to backtest XAUUSD` becomes body `ai to backtest XAUUSD`. `Ask GrokAgenticAI to backtest XAUUSD` strips cleanly via `ask grokagenticai`. | Med | 92 | Add `ask grok agentic ai` to `PRODUCT_ALIASES`, or require a token boundary after each alias. |
| 4 | `src/agent/agent_core.py:195` and `305-311` | Outcome is the trailing `len(plan.steps)` entries of the session-wide `state.tool_calls` list (`state.py:39`). The window includes earlier turns when this turn appended fewer calls than the plan length (unknown tool, `max_iterations`, deny, refuse). `denied` anywhere in that window forces outcome `denied`. | The session summary should describe the calls appended during this turn. | Turn 1 records a `denied` call. Turn 2's plan has 2 steps and both succeed. `tool_calls[-2:]` can still contain the old `denied`, and the new summary outcome is `denied`. | Med | 86 | Pass the `ToolCall`s appended after the start of this `turn`, or pass `results`. |

Need to see:

- Packet "Called from" lists `control_plane.monitors:_walk_jsonpath` and the call chain lists `ChartSeries.end`. Reads show `help_banner` / `turn` callers are `agent.cli:main` (`cli.py:105`, `130`) and `AgentCore` itself. `_walk_jsonpath` (`monitors.py:152`) and `ChartSeries` do not call these functions.
- `INTENT_TO_SPECIALIST` (`grok_agentic.py:152-157`) contains `ops_diagnose`, `campaign_run`, and `truth_janitor`. The force block does not fall through for those three keys.
- `_reply` (`agent_core.py:281-285`) saves the session on every return that goes through it. Help, `ask_user`, clarify, and the empty-plan return do that. `write_session_summary` runs on the legacy path after the loop and inside `_turn_goal` (`264-276`).
- Active file `configs/production/ACTIVE_VERSION` is `v2_htfcrt_2026_08`. That config's `agent` object (`v2_htfcrt_2026_08.json:572-588`) has `groq` and `findings` only. `cli._load_config` returns that section, and `cli.py:57` requires `enabled` before `AgentCore`. Whether `main` can reach `turn` on this config was not executed. UNVERIFIED.
- `GroqClient.chat` redaction is outside this packet.

```python
def test_turn_unknown_tool_does_not_dispatch_later_steps(monkeypatch):
    """Fails on current code: a missing plan tool is skipped and the next tool still runs."""
    from agent.agent_core import AgentCore
    from agent.plan_compiler import Plan, PlanCompiler, ToolStep
    from agent.state import AgentState
    from agent.tool_registry import ToolSpec
    import agent.tool_registry as tool_registry

    core = AgentCore.__new__(AgentCore)
    core.state = AgentState()
    core.state.save = lambda *a, **k: None
    core._max_iters = 8
    core._session_dir = "logs/agent_sessions"

    class Router:
        def classify(self, text, messages):
            return {"intent_key": "backtest", "mode": "pipeline"}

    class Audit:
        def write_session_summary(self, **kwargs):
            self.kwargs = kwargs

    class Filler:
        def fill(self, **kwargs):
            return {"args": {}, "clarify": None}

    dispatched = []

    class Exec:
        def dispatch(self, tool, args, confirmed=False):
            dispatched.append(tool)
            return {"ok": True}

        def dispatch_denied(self, tool, args):
            dispatched.append(("denied", tool))

    core.intent_router = Router()
    core.audit = Audit()
    core.arg_filler = Filler()
    core.executor = Exec()
    monkeypatch.setattr(
        tool_registry,
        "REGISTRY",
        {"later.tool": ToolSpec("later.tool", "", {}, lambda **k: None, write=False)},
    )
    monkeypatch.setattr(
        PlanCompiler,
        "build",
        staticmethod(lambda intent_key: Plan(intent_key, [ToolStep("missing.tool"), ToolStep("later.tool")])),
    )

    core.turn("backtest XAUUSD please")
    assert dispatched == []
```

UNVERIFIED: this test was not run.

## PACKET C-0010

Runtime was not executed. Source `src/agent/groq_client.py:42-67` matches the packet. No KNOWN list was present.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/groq_client.py:53` | `removeprefix("export")` deletes that character sequence from the start of every line. A key that begins with those letters is renamed. The function runs at import (`groq_client.py:67`), so the renamed key is injected into `os.environ` when it is not already set. | Strip a leading shell `export` token only when it is a separate word. Keep the key text that follows. | Line `exported_at=1` is stored as key `ed_at`. Line `exportPATH=/custom` is stored as `PATH` when `PATH` is unset. | Med | 93 | Use a regex equivalent to `^export\s+` before splitting on `=`. |
| 2 | `src/agent/groq_client.py:58` | The value is cut at the first `#`, then quotes are stripped. A `#` inside a quoted value is treated as a comment. | Keep the full quoted value, and strip an unquoted trailing comment. | `GROQ_API_KEY="ab#cd"` is stored as `ab`. | Med | 93 | Strip an unquoted `#…` comment, or remove matching quotes before looking for `#`. |
| 3 | `src/agent/groq_client.py:62-64` | Any exception while reading the first `.env` found is logged at debug, then the walk returns. A parent `.env` is left unread. | A read failure of the nearest file should stay visible to the operator. A parent file should still be considered when the nearest file could not be parsed. | The nearest `.env` is unreadable and the parent `.env` holds `GROQ_API_KEY`. The process keeps the key unset. | Low | 70 | Log at warning. Continue the parent walk when the nearest file raises. |

Need to see:

- Packet says the function is called from nowhere. Source calls `_load_dotenv()` at import, `groq_client.py:67`.
- Docstring behaviour "do not overwrite an existing process variable" matches line 59.
- Whether a real repo `.env` contains a key starting with `export` or a `#` inside quotes was not read. `.env` is secrets and was not opened. UNVERIFIED against live secrets.

No High issue.

## PACKET C-0014

Runtime was not executed. No KNOWN list was present. The packet shows a hardcoded ladder and `suggested_factor: 0.5` on error. Current `copilot_mode.py:197-213` reads `agent_tooling` tunables. Active config `v2_htfcrt_2026_08` (read, not loaded via `get_prod_config`) sets `resize_bands` to `(0.75, 1.0)`, `(0.6, 0.75)`, `(0.5, 0.5)`, `resize_below_band_factor` `0.0`, `resize_neutral_fusion` `0.5`, `resize_error_factor` `0.5` (`v2_htfcrt_2026_08.json:182-198`). The live numbers match the packet ladder. `advise.resize` is registered `write=False` (`copilot_mode.py:189-196`). `register_tool` (`tool_registry.py:34-54`) matches the packet and has no separate defect.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/modes/copilot_mode.py:213` | Any exception (`json.loads` failure, non-object JSON, non-numeric `fusion`) returns `suggested_factor` from `resize_error_factor`, which is `0.5` on the active config. That is the same factor the success path returns for a real fusion of `0.5`. The success `note` is absent. The `error` key is set. | A parse or type failure should return a factor that means "no size suggestion", with the error visible, so it is distinct from a real mid-band score. | `scores_json="{not json"` and `scores_json="[1,2]"` both return `suggested_factor` `0.5`. | Med | 90 | Return `suggested_factor` `0.0` on the exception path, and keep `error`. |
| 2 | `src/agent/modes/copilot_mode.py:200-210` | A JSON object with neither `fusion` nor `final_score` uses `resize_neutral_fusion` `0.5`, then the `0.5` band, and returns factor `0.5` with the normal success note. | A missing score should be reported as missing. The success note should be reserved for a score that was present in the payload. | `scores_json="{}"` returns `suggested_factor` `0.5`, `fusion_score` `0.5`, and the operator note. | Med | 86 | Omit the default, or return an explicit `score_missing` field and factor `0.0` when both keys are absent. |

Need to see:

- Fusion callers were not traced. Whether production fusion values are fractions in `[0, 1]` is UNVERIFIED in this pass. The tool schema says "JSON dict with fusion and component scores" and does not state a unit.
- `register_tool` stores `write` for the executor. It does not itself place trades.

No High issue.

## PACKET C-0015

Runtime was not executed. No KNOWN list was present. Packet line numbers for this module are 5 lines behind the source (`synthesize_finding` is source line 178; the packet labels it 173). `max_tokens=1024` in the packet is `_AT["synth_max_tokens"]` in source; the active config value is `1024`. Behaviour of the reviewed branches matches the packet aside from that indirection.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/findings_synthesizer.py:99-102` | The search glob is `**/*{run_id[:8]}*.json`. The first file whose payload has `_run_record` and whose `run_id` starts with those 8 characters is returned. Full-id equality is not required. Glob order is filesystem order. The finding is then labeled with the caller's `run_id` (`274`) while `command_id`, logs, and status come from the matched payload. Control-plane files are named `{instrument}_{run_id[:8]}.json` (`jobs.py:170-175`). | The payload `run_id` should equal the requested id. A prefix cousin should be left for a later exact file. | Request `abcd1234bbbb` while `results/XAUUSD/XAUUSD_abcd1234.json` holds `run_id` `abcd1234aaaa`. The function can return the `aaaa` record, and the appended finding is stored under `abcd1234bbbb`. Whether such a cousin exists on disk was not scanned. UNVERIFIED on disk. | High | 90 | Compare `payload.get("run_id") == run_id`. Prefer an exact match over the first prefix hit. |
| 2 | `src/agent/findings_synthesizer.py:182` and `205-230` | The function docstring says it never raises and always returns a dict. `get_prod_section("agent")` failures are re-raised as `ConfigKeyMissingError` (`205-211`). `require` / `require_section` and `int(...)` on `log_tail_lines` can raise later. Those paths append no finding. The module docstring (`15-16`) says any failure appends `status="synthesis_unavailable"`. | A config or coercion failure should append a finding dict and return it, matching the function contract. | Active `agent` section removed, or `log_tail_lines` set to `"200.5"`. `int("200.5")` raises `ValueError`. No line is appended. | Med | 88 | Catch `ConfigKeyMissingError` and `ValueError`, append `synthesis_unavailable`, and return that dict. |
| 3 | `src/agent/findings_synthesizer.py:59` | `buf[-lines:]` is used as the tail. For `lines == 0`, Python treats `-0` as `0`, so the slice is the whole file. For a negative `lines`, the slice drops a prefix of the file. Active `agent.findings.log_tail_lines` is `200` (`v2_htfcrt_2026_08.json:584`), so the live key does not hit this. | `lines <= 0` should return an empty tail. A positive `lines` should return that many trailing lines. | `log_tail_lines` `0` sends the entire stdout file into `_build_prompt`. | Med | 95 | `if lines <= 0: return ""` before the slice. Language rule; the slice was not executed. |
| 4 | `src/agent/findings_synthesizer.py:279-280` | `anomalies` and `recommended_next` are iterated directly. A JSON string is truthy, so the finding stores individual characters (then `[:10]`). A JSON number raises `TypeError`, which escapes the "never raises" contract. | Accept a list of items. A string should be one anomaly. Any other type should become an empty list or a single string, and the function should still return a dict. | Model text parses as `{"summary":"x","anomalies":"disk full","recommended_next":[]}`. The stored anomalies are `["d","i","s","k"," ","f","u","l","l"]`. | Med | 92 | If the field is a string, wrap it in a one-element list. If it is not a list, use `[]`. |
| 5 | `src/agent/findings_synthesizer.py:95` | The first results root is the absolute path `D:/Tradelatest/results`. The relative `results/` directory is second. | The run record should be loaded from the checkout that is executing. | Process cwd is another clone, and `D:/Tradelatest/results` exists. The finding is built from the `D:` tree. | Low | 82 | Root the search at the repo that contains this module. |
| 6 | `src/agent/findings_synthesizer.py:299` | `command_line[1]` is returned when the substring `scripts` occurs anywhere in that argument. | The second argv slot should be used when it is the script path. | `command_line` `["python", "C:/notes/my_scripts_backup.txt"]` is passed to `_source_slice` as the script. | Low | 80 | Require a `.py` suffix or a path segment equal to `scripts` or `src`. |

Need to see:

- Redaction is done inside `GroqClient.chat` before the HTTP body is built (`groq_client.py:210-217`). `_build_prompt` itself copies stdout, stderr, args, and source into the prompt. The send path redacts patterns from `agent.findings.redact_patterns`.
- `RunRecord.log_paths` is a `dict[str, str]` (`cp_types.py:56`). A non-dict value in a hand-edited JSON file would raise at `synthesize_finding` line 237. That is outside the producer contract.
- Recorded `model` is `agent.groq.model`. `GroqClient()` loads that same key via `_load_cfg` (`groq_client.py:91-107`).
- Collision of real 8-hex run prefixes under `results/` was not scanned. UNVERIFIED.

```python
def test_load_run_record_rejects_prefix_cousin(tmp_path, monkeypatch):
    """Fails on current code: an 8-char prefix cousin is returned as the requested run."""
    import json
    from pathlib import Path
    import agent.findings_synthesizer as fs

    def _path(*args):
        if args and args[0] in {"D:/Tradelatest", "results"}:
            return Path(tmp_path)
        return Path(*args)

    monkeypatch.setattr(fs, "Path", _path)
    dest = tmp_path / "results" / "XAUUSD"
    dest.mkdir(parents=True)
    (dest / "XAUUSD_abcd1234.json").write_text(
        json.dumps({"_run_record": True, "run_id": "abcd1234aaaa", "command_id": "other"}),
        encoding="utf-8",
    )
    got = fs._load_run_record("abcd1234bbbb")
    assert got is None
```

UNVERIFIED: this test was not run.

## PACKET C-0017

Runtime was not executed. No KNOWN list was present. The packet hardcodes `list_recent(limit=500)`. Source uses `_AT["explain_scan_limit"]` (`findings_synthesizer.py:338`). Active config value is `500` (`v2_htfcrt_2026_08.json:172`). The tool schema calls the argument a prefix of at least 8 characters (`findings_mode.py:66`).

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/findings_synthesizer.py:338-340` | The comparison is `run_id` of the file `startswith(query[:8])`. Characters after the 8th are ignored. The newest line in the scanned window that shares those 8 characters is returned. The docstring says the most recent finding for the given `run_id`. | The stored `run_id` should start with the full string the caller passed. A longer id should disambiguate cousins that share an 8-character head. | Log order: older `abcd1234bbbb`, newer `abcd1234aaaa`. `explain("abcd1234bbbb")` returns the `aaaa` finding. | High | 93 | Use `str(f.get("run_id", "")).startswith(run_id)` after requiring a non-empty `run_id`. |
| 2 | `src/agent/findings_synthesizer.py:339` | `run_id[:8]` on `""` is `""`. Every string `startswith("")` is true, so the newest finding for any run is returned. A query shorter than 8 characters matches every id with that short head. | An empty or short query should return `None` until it meets the 8-character prefix the tool schema describes. | `explain("")` returns the latest line in the file. | Med | 95 | If `len(run_id) < 8`, return `None`. |
| 3 | `src/agent/findings_synthesizer.py:338` | The search stops after `explain_scan_limit` parsed lines (500 on the active config). An older finding for that id becomes `None`, the same return as "no finding exists". | `None` should mean the id is absent from the log. A capped scan should say the window was exhausted. | 501 newer findings for other ids sit below the target line. `explain(full_id)` returns `None`. | Med | 84 | Scan until the id matches, or return a distinct truncated status. The cap value was read from config and not executed. |
| 4 | `src/agent/findings_synthesizer.py:327-330` and `339` | `list_recent` appends any JSON value. `explain` calls `.get` and `.startswith` on it. A JSON array or a `run_id` of `null` raises `AttributeError`. A read error in `list_recent` (`315-316`) returns `[]`, so `explain` returns `None`. | A bad line should be skipped. `explain` should keep scanning. An unreadable log should surface a read error. | A line `[1, 2]` is among the newest 500. `explain("abcd1234bbbb")` raises `AttributeError`. | Med | 90 | Append only `dict` lines. Coerce `run_id` with `str` only when it is a string. |
| 5 | `src/agent/findings_synthesizer.py:331-332` | The `len(out) >= limit` check happens after the append. `limit <= 0` still appends one record, then breaks. `findings.list_recent` clamps `n` to at least 1 before calling (`findings_mode.py:55`). `explain` passes the config limit, which is 500. | `limit <= 0` should return an empty list. | `list_recent(limit=0)` on a non-empty log returns one dict. | Low | 95 | Break before append when `limit <= 0`. Not executed. |

Need to see:

- Whether `logs/agent_findings.jsonl` currently contains two run ids with the same 8-character head was not scanned. UNVERIFIED.

```python
def test_explain_returns_the_requested_run_id(tmp_path, monkeypatch):
    """Fails on current code: a newer cousin with the same 8-char head is returned."""
    import json
    import agent.findings_synthesizer as fs

    log = tmp_path / "agent_findings.jsonl"
    rows = [
        {"run_id": "abcd1234bbbb", "summary": "target"},
        {"run_id": "abcd1234aaaa", "summary": "cousin"},
    ]
    log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(fs, "_FINDINGS_LOG", str(log))
    got = fs.explain("abcd1234bbbb")
    assert got is not None
    assert got["run_id"] == "abcd1234bbbb"
```

UNVERIFIED: this test was not run.

## PACKET C-0019

Runtime was not executed. No KNOWN list was present. `get_run` (`log_query.py:151-166`) matches the packet: exact `run_id` equality, last line in the file wins. The handler (`log_query_mode.py:39-45`) matches the packet. The index writer stores `run_id`, `instrument`, `start_ts`, `log_dir`, and `offset` with no `status` field (`log_index_writer.py:71-77`), so a hit is distinct from the handler's `{"status": "not_found"}` / `{"status": "error"}` dicts.

| # | File:line | What the code does | What it should do | Example input that breaks it | Severity (High/Med/Low) | Confidence (%) | Suggested fix |
|---|---|---|---|---|---|---|---|
| 1 | `src/agent/log_query.py:69-73` and `163-165` | `_iter_jsonl` yields every JSON value and only catches `json.JSONDecodeError` inside the line loop and `OSError` outside it. The docstring says it never raises. A JSON array, number, string, or `null` is yielded. `get_run` then calls `rec.get`. `AttributeError` escapes. A non-UTF-8 byte raises `UnicodeDecodeError` (`ValueError`, not `OSError`) and aborts the scan. The handler does not catch that, so the tool raises. A bad line earlier in the file hides a later exact `run_id` match. The module contract says public functions return `None` on a miss and never raise (`log_query.py:24`). | A non-object line and a decode error should be skipped. `get_run` should return the latest matching dict, or `None` when the id is absent. | `run_index.jsonl` contains a line `[]` before `{"run_id":"abc","instrument":"XAUUSD",...}`. `get_run("abc")` raises `AttributeError`. A line with byte `0xFF` raises `UnicodeDecodeError`. Neither case was executed. | Med | 93 | Yield only when `isinstance(obj, dict)`. Open with `errors="replace"`, or catch `UnicodeError` and continue. |

Need to see:

- A live `logs/index/run_index.jsonl` was not opened, so a non-object line on disk is UNVERIFIED.
- `get_run("")` returns `None` at `log_query.py:160`, and the handler maps that to `not_found`. That matches the function docstring.

No High issue.

STATUS: DONE

checked: 2026-10-24 Tier C lane (Claude): claims cross-checked against D tree source; rows in flow_review/bugs_C.jsonl
