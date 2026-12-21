"""Floors for checked LLM output in the offline llm_research pipeline (CH-llm-research-checked-output-20261221).

  * safe_expr: the policy grammar parses; calls/attributes/strings/unknown names are refused;
    PolicyEngine never eval()s LLM text.
  * _parse_policy: one JSON object, every field validated, all errors collected, no silent
    truncation; the LLM path no longer always crashes into the fallback (missing
    trade_count_analyzed).
  * _llm_extract: one retry carrying the validation errors; empty reply is not retried.
  * verify_policy: filters/boosters the trades contradict or never match are removed.
  * PolicyEngine carries `_source` (forward_tester reads it).
"""
from __future__ import annotations

import json

import pytest

from src.llm_research import pattern_extractor as pe
from src.llm_research import safe_expr
from src.llm_research.policy_builder import PolicyEngine, _eval_condition
from src.llm_research.policy_builder import _LR as _PB_LR

COLS = ["fusion_score", "rr", "rr_ratio", "body_ratio", "pnl_rr_net"]


def _trades():
    rows = []
    # high fusion_score wins, low fusion_score loses; body_ratio says nothing
    for i in range(10):
        rows.append({"fusion_score": "0.8", "rr": "2.5", "rr_ratio": "9", "body_ratio": "0.6",
                     "pnl_rr_net": "1.0" if i < 8 else "-1.0"})
        rows.append({"fusion_score": "0.4", "rr": "1.5", "rr_ratio": "9", "body_ratio": "0.6",
                     "pnl_rr_net": "-1.0" if i < 8 else "1.0"})
    return rows


def _policy(**over):
    d = {
        "rules": ["prefer high fusion"],
        "filters": [{"condition": "fusion_score < 0.5", "action": "BLOCK", "reason": "weak"}],
        "boosters": [{"condition": "fusion_score > 0.7 AND rr >= 2", "action": "INCREASE_SIZE",
                      "factor": 1.2, "reason": "strong"}],
        "weights": {"fusion_score": 0.6, "rr": 0.4},
        "confidence_formula": "0.6 * fusion_score + 0.4 * rr / 3",
        "tier_rules": {"TIER_1": "fusion_score > 0.7", "TIER_2": "fusion_score > 0.5",
                       "TIER_3": "everything else"},
    }
    d.update(over)
    return d


# ── safe_expr ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text", [
    "__import__('os').system('echo hi') > 0",
    "fusion_score.real > 0",
    "fusion_score > 'a'",
    "(lambda: 1)() > 0",
    "fusion_score[0] > 1",
    "fusion_score > 0.5 if rr else 0",
])
def test_condition_outside_grammar_is_refused(text):
    with pytest.raises(safe_expr.ExprError):
        safe_expr.parse(text, COLS + ["__import__", "os"], kind="condition")


def test_unknown_feature_is_refused():
    with pytest.raises(safe_expr.ExprError, match="unknown feature 'made_up'"):
        safe_expr.parse("made_up > 1", COLS, kind="condition")


def test_names_are_whole_tokens_not_substrings():
    # the old str.replace approach turned 'rr_ratio' into '<rr value>_ratio'
    tree = safe_expr.parse("rr_ratio > 5 AND rr < 2", COLS, kind="condition")
    assert safe_expr.evaluate(tree, {"rr": "1.5", "rr_ratio": "9"}) is True


def test_policy_engine_never_evals_llm_text(tmp_path):
    marker = tmp_path / "pwned"
    evil = f"__import__('pathlib').Path({str(marker)!r}).touch() or fusion_score > 0"
    engine = PolicyEngine(filters=[{"condition": evil}], boosters=[], tier_rules={},
                          confidence_formula=evil, source="llm")
    out = engine.evaluate({"fusion_score": 0.9})
    assert not marker.exists()
    assert out["blocked_by"] != evil
    assert _eval_condition(evil, {"fusion_score": 0.9}) is False


def test_policy_engine_formula_and_source():
    engine = PolicyEngine(filters=[], boosters=[], tier_rules={},
                          confidence_formula="0.5 * fusion_score + 0.5 * rr / 3", source="llm")
    assert engine._source == "llm"
    assert engine._compute_confidence({"fusion_score": 0.8, "rr": 3}) == pytest.approx(0.9)
    # missing feature -> neutral, not an exception
    assert engine._compute_confidence({"fusion_score": 0.8}) == _PB_LR["neutral_confidence"]


# ── _parse_policy ─────────────────────────────────────────────────────────────

def test_valid_policy_parses_including_fenced_reply():
    resp = "```json\n" + json.dumps(_policy()) + "\n```"
    p = pe._parse_policy(resp, COLS)
    assert p.source == "llm" and len(p.filters) == 1 and len(p.boosters) == 1


def test_every_problem_is_reported_not_truncated():
    bad = _policy(
        filters=[{"condition": "x > 1", "action": "BLOCK", "reason": "r"}] * 6,
        boosters=[{"condition": "rr > 2", "action": "INCREASE_SIZE", "factor": 9, "reason": "r"}],
        weights={"made_up": 2},
        extra_key=1,
    )
    with pytest.raises(pe.PolicyValidationError) as exc:
        pe._parse_policy(json.dumps(bad), COLS)
    text = " | ".join(exc.value.errors)
    assert "filters has 6 items, max 5" in text
    assert "unknown feature 'x'" in text
    assert "factor must be a number in (1.0," in text
    assert "weights uses unknown feature 'made_up'" in text
    assert "unexpected keys: ['extra_key']" in text


@pytest.mark.parametrize("resp", ["no json here", "[1, 2]", "{not json}"])
def test_non_policy_reply_is_rejected(resp):
    with pytest.raises(pe.PolicyValidationError):
        pe._parse_policy(resp, COLS)


# ── _llm_extract: retry + recheck ─────────────────────────────────────────────

def _chat(replies, seen):
    def llm_chat(messages, **kw):
        seen.append(messages)
        return replies.pop(0)
    return llm_chat


def test_valid_first_reply_is_used_not_discarded():
    seen = []
    p = pe._llm_extract(_trades(), _chat([json.dumps(_policy())], seen))
    assert p.source == "llm" and p.trade_count_analyzed == 20
    assert p.verification["attempts"] == [{"attempt": 1, "errors": []}]
    assert len(seen) == 1


def test_invalid_reply_retried_once_with_errors():
    seen = []
    first = json.dumps(_policy(filters=[{"condition": "made_up > 1", "action": "BLOCK", "reason": "r"}]))
    p = pe._llm_extract(_trades(), _chat([first, json.dumps(_policy())], seen))
    assert p.source == "llm"
    assert len(seen) == 2
    assert "unknown feature 'made_up'" in seen[1][-1]["content"]
    assert seen[1][-2] == {"role": "assistant", "content": first}
    assert p.verification["attempts"][0]["errors"]


def test_two_invalid_replies_raise_so_caller_falls_back(monkeypatch):
    seen = []
    with pytest.raises(RuntimeError, match="no valid LLM policy after 2"):
        pe._llm_extract(_trades(), _chat(["nope", "still nope"], seen))


def test_empty_reply_is_not_retried():
    seen = []
    with pytest.raises(RuntimeError):
        pe._llm_extract(_trades(), _chat(["", json.dumps(_policy())], seen))
    assert len(seen) == 1


def test_recheck_removes_contradicted_and_unmatched_items():
    reply = _policy(
        filters=[
            {"condition": "fusion_score < 0.5", "action": "BLOCK", "reason": "supported"},
            {"condition": "fusion_score > 0.7", "action": "BLOCK", "reason": "contradicted"},
            {"condition": "body_ratio > 0.9", "action": "BLOCK", "reason": "matches nothing"},
        ],
        boosters=[{"condition": "fusion_score < 0.5", "action": "INCREASE_SIZE",
                   "factor": 1.2, "reason": "contradicted"}],
    )
    p = pe._llm_extract(_trades(), _chat([json.dumps(reply)], []))
    assert [f["reason"] for f in p.filters] == ["supported"]
    assert p.boosters == []
    statuses = {(c["kind"], c["condition"]): c["status"] for c in p.verification["checks"]}
    assert statuses[("filter", "fusion_score < 0.5")] == "SUPPORTED"
    assert statuses[("filter", "fusion_score > 0.7")] == "CONTRADICTED"
    assert statuses[("filter", "body_ratio > 0.9")] == "NO_MATCH"
    assert statuses[("booster", "fusion_score < 0.5")] == "CONTRADICTED"
    assert p.verification["overall_win_rate"] == pytest.approx(0.5)
    assert len(p.verification["removed"]) == 3


def test_fallback_records_why(monkeypatch, tmp_path):
    import src.config_layer.llm_inference_client as client
    monkeypatch.setattr(client, "llm_chat", lambda *a, **k: "")
    monkeypatch.setattr(pe, "_load_trades", lambda path, max_rows=500: _trades())
    p = pe.extract_patterns(str(tmp_path / "unused.csv"))
    assert p.source == "fallback"
    assert "empty LLM response" in p.verification["llm_error"]


def test_saved_policy_round_trips_and_old_files_load(tmp_path):
    p = pe._llm_extract(_trades(), _chat([json.dumps(_policy())], []))
    path = tmp_path / "policy.json"
    pe.save_policy(p, str(path))
    assert pe.load_policy(str(path)).verification == p.verification
    old = {k: v for k, v in json.loads(path.read_text()).items() if k != "verification"}
    path.write_text(json.dumps(old))
    assert pe.load_policy(str(path)).verification == {}


def test_fallback_policy_conditions_are_in_the_grammar():
    fb = pe._fallback_policy(_trades())
    for item in fb.filters + fb.boosters:
        assert safe_expr.try_parse(item["condition"], kind="condition") is not None
    assert safe_expr.try_parse(fb.confidence_formula, kind="formula") is not None
