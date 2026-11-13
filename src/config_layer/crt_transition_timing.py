"""Elapsed CRT setup timing for the opt-in backtest admission policy."""
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class CRTTransitionTiming:
    min_sweep_to_displacement_seconds: int
    min_expansion_to_retest_seconds: int

    @classmethod
    def from_config(cls, value: object) -> "CRTTransitionTiming | None":
        if value is None:
            return None
        keys = {"min_sweep_to_displacement_seconds", "min_expansion_to_retest_seconds"}
        if (not isinstance(value, dict) or value.keys() != keys
                or any(type(seconds) is not int or seconds <= 0 for seconds in value.values())):
            raise ValueError("backtest.crt_transition_timing requires two positive integer second limits")
        return cls(**value)

    def rejection_reason(
        self,
        sweep: datetime | None,
        displacement: datetime | None,
        expansion: datetime | None,
        retest: datetime | None,
    ) -> str | None:
        stamps = (sweep, displacement, expansion, retest)
        if not all(isinstance(stamp, datetime) for stamp in stamps):
            return "crt_transition_timing:unavailable"
        aware = [stamp.utcoffset() is not None for stamp in stamps]
        if any(aware) and not all(aware):
            return "crt_transition_timing:unavailable"
        if all(aware):
            sweep, displacement, expansion, retest = (stamp.astimezone(timezone.utc) for stamp in stamps)
        if not sweep < displacement < expansion < retest:
            return "crt_transition_timing:invalid_order"
        if (displacement - sweep).total_seconds() < self.min_sweep_to_displacement_seconds:
            return "crt_transition_timing:sweep_to_displacement_below_min"
        if (retest - expansion).total_seconds() < self.min_expansion_to_retest_seconds:
            return "crt_transition_timing:expansion_to_retest_below_min"
        return None
