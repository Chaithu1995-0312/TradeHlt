"""
llm_engine.py
Parallel engine wrapper — calls llm_score_safe() from llm_scorer.py.
"""
import json
import logging
import time

from config_layer.llm_scorer import llm_score_safe
from config_layer.conventions import neutral_score

_log = logging.getLogger("llm_engine")
_log.setLevel(logging.INFO)
_log.propagate = False
# FileHandler attached by init_coin_logging(symbol) in BacktestRunner.__init__


def compute(trade_id: str, features: dict, context: dict) -> dict:
    try:
        score = float(llm_score_safe(features))
        out = {"score": round(score, 6)}
    except Exception as e:
        out = {"score": neutral_score(), "reason": str(e)}

    # EPIC-84 KEPT: diagnostic log only (llm_score_safe(features) above
    # received the full features dict — any required-field validation is its
    # concern, out of this wrapper's scope); must not itself raise on
    # malformed input the try/except already handled.
    _log.info(json.dumps({
        "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "id": trade_id,
        "engine": "llm",
        "in": {
            "body_ratio": features.get("body_ratio"),
            "retest_depth": features.get("retest_depth"),
            "displacement": features.get("displacement"),
        },
        "out": out,
    }))
    return out