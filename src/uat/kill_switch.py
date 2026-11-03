"""
kill_switch.py
================================================================================
KillSwitch — stateful daily/weekly loss gate for live trading protection.

Maintains a JSON state file that persists across process restarts. On every
trade completion, the realised P&L is registered. If cumulative loss exceeds
daily or weekly threshold, the switch trips and blocks all new signals until
manually reset.

State file: logs/kill_switch_state.json  (path from config)

Usage
-----
    ks = KillSwitch.from_prod_config()
    ks.register_trade(pnl_inr=-800.0)
    if ks.is_tripped():
        logger.warning("Kill switch active — trading halted")
    ks.reset()  # manual operator reset

Config section: uat.kill_switch in production JSON.
================================================================================
"""

from __future__ import annotations

import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
from config_layer.strict_config import ConfigKeyMissingError, require, require_all, require_section
if str(_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_ROOT / "src"))

from config_layer.production_config import get_prod_section   # type: ignore
from utils.logging_config import get_flow_logger               # type: ignore

logger = get_flow_logger("LIVE_HOOK")

_ISO_DAY = "%Y-%m-%d"
_ISO_WEEK = "%Y-W%W"


def _today() -> str:
    return date.today().strftime(_ISO_DAY)


def _this_week() -> str:
    return date.today().strftime(_ISO_WEEK)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class KillSwitch:
    """
    Stateful daily/weekly loss gate.

    State persisted to JSON so the gate survives process restarts.
    Thread-safety: single-process assumed (file lock not implemented).

    Attributes (from state file)
    ----------------------------
    tripped          bool — True when any threshold is breached
    trip_reason      str  — "daily" | "weekly" | ""
    trip_ts          str  — ISO timestamp of the trip event
    daily_loss_inr   float — cumulative loss for current calendar day
    weekly_loss_inr  float — cumulative loss for current ISO week
    current_day      str  — "YYYY-MM-DD" of the last registered trade
    current_week     str  — "YYYY-WNN"  of the last registered trade
    """

    def __init__(
        self,
        daily_limit_inr: float,
        weekly_limit_inr: float,
        state_file: Path,
    ) -> None:
        self.daily_limit  = daily_limit_inr
        self.weekly_limit = weekly_limit_inr
        self._state_path  = Path(state_file)
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        self._state       = self._load_state()

    @classmethod
    def from_prod_config(cls) -> "KillSwitch":
        uat_cfg = get_prod_section("uat")
        cfg = require_section(uat_cfg, "kill_switch", consumer="KillSwitch")
        return cls(
            daily_limit_inr  = float(require(cfg, "daily_loss_limit_inr", section_name="uat.kill_switch", consumer="kill_switch")),
            weekly_limit_inr = float(require(cfg, "weekly_loss_limit_inr", section_name="uat.kill_switch", consumer="kill_switch")),
            state_file       = Path(require(cfg, "state_file", section_name="uat.kill_switch", consumer="kill_switch")),
        )

    # ── Public API ─────────────────────────────────────────────────────────────

    def register_trade(self, pnl_inr: float, *, outcome_id: str | None = None, event_time: datetime | None = None) -> bool:
        """Book losses atomically, including protective closes during an operator halt."""
        import math
        from uat.safety_state import update
        if not math.isfinite(pnl_inr):
            raise ValueError('Non-finite trade outcome')
        if outcome_id is not None and (not isinstance(outcome_id, str) or len(outcome_id)>200):
            raise ValueError('Invalid outcome identity')
        changed = []
        def record(state):
            if outcome_id is not None and outcome_id in state.get('booked_outcomes', []):
                changed.append(False)
                return False
            was_tripped = 'loss' in state['automatic_latches']
            today, week = (_today(), _this_week()) if event_time is None else (event_time.strftime(_ISO_DAY), event_time.strftime(_ISO_WEEK))
            if state.get('current_day') != today:
                state['daily_loss_inr'] = 0.0
                state['current_day'] = today
            if state.get('current_week') != week:
                state['weekly_loss_inr'] = 0.0
                state['current_week'] = week
            if pnl_inr < 0:
                state['daily_loss_inr'] = state.get('daily_loss_inr', 0.0) + abs(pnl_inr)
                state['weekly_loss_inr'] = state.get('weekly_loss_inr', 0.0) + abs(pnl_inr)
            reason = ('daily' if state.get('daily_loss_inr', 0.0) >= self.daily_limit else
                      'weekly' if state.get('weekly_loss_inr', 0.0) >= self.weekly_limit else None)
            if reason:
                state['automatic_latches']['loss'] = reason
                state['trip_ts'] = _now_iso()
            if outcome_id is not None:
                state['booked_outcomes'] = (state.get('booked_outcomes', []) + [outcome_id])[-1000:]
            changed.append(bool(reason) and not was_tripped)
        self._state = update(record, self._state_path)
        return changed[0]

    def is_tripped(self) -> bool:
        """True when trading should be halted."""
        try:
            self._state = self._load_state()
            return bool(self._state.get("tripped", False))
        except Exception:
            return True

    def trip_reason(self) -> str:
        """'daily' | 'weekly' | '' — reason the switch tripped."""
        return str(self._state.get("trip_reason", ""))

    def daily_loss_inr(self) -> float:
        return float(self._state.get("daily_loss_inr", 0.0))

    def weekly_loss_inr(self) -> float:
        return float(self._state.get("weekly_loss_inr", 0.0))

    def reset(self) -> None:
        """
        Operator reset — clears trip state but preserves loss accumulators.
        Must be called explicitly; never auto-resets.
        """
        from uat.safety_state import automatic
        self._state = automatic('loss', False, path=self._state_path)
        logger.info("KillSwitch manually reset by operator.")

    def status_dict(self) -> dict:
        return {
            "tripped":          self._state["tripped"],
            "trip_reason":      self._state["trip_reason"],
            "trip_ts":          self._state["trip_ts"],
            "daily_loss_inr":   round(self._state["daily_loss_inr"], 2),
            "weekly_loss_inr":  round(self._state["weekly_loss_inr"], 2),
            "daily_limit_inr":  self.daily_limit,
            "weekly_limit_inr": self.weekly_limit,
            "current_day":      self._state["current_day"],
            "current_week":     self._state["current_week"],
        }

    # ── Private ────────────────────────────────────────────────────────────────

    def _trip(self, reason: str) -> None:
        self._state["tripped"]     = True
        self._state["trip_reason"] = reason
        self._state["trip_ts"]     = _now_iso()
        logger.warning(
            "KillSwitch TRIPPED: %s limit breached. "
            "daily=INR%.0f weekly=INR%.0f. All trading halted.",
            reason,
            self._state["daily_loss_inr"],
            self._state["weekly_loss_inr"],
        )

    def _load_state(self) -> dict:
        from uat.safety_state import read
        return {**self._default_state(), **read(self._state_path)}

    def _save_state(self) -> None:
        from uat.safety_state import automatic
        fields = {key:self._state[key] for key in ('daily_loss_inr','weekly_loss_inr','current_day','current_week')}
        self._state = automatic('loss',self._state['tripped'],self._state.get('trip_reason','loss'),fields=fields,path=self._state_path)

    @staticmethod
    def _default_state() -> dict:
        return {
            "tripped":          False,
            "trip_reason":      "",
            "trip_ts":          "",
            "daily_loss_inr":   0.0,
            "weekly_loss_inr":  0.0,
            "current_day":      _today(),
            "current_week":     _this_week(),
        }
