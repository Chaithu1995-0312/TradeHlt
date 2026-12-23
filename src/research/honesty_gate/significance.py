"""significance.py — is the average R after costs different from luck?

Weeks, not trades, are resampled: trades in one week share the same market move, so treating them as
independent makes the interval too narrow. The mean is a ratio (sum of R / number of trades), so each
resampled week carries both.
"""
from __future__ import annotations

import math
from datetime import timedelta
from typing import Sequence

import numpy as np
from scipy import optimize, stats

from .contracts import BacktestInput, Significance, Trade
from .engine import net_r

MIN_TRADES, MIN_WEEKS = 10, 5      # below this the statistics are not defined well enough to print


def week_bootstrap_ci(r: np.ndarray, weeks: np.ndarray, *, level: float, resamples: int, seed: int) -> tuple[float, float]:
    _, idx = np.unique(weeks, return_inverse=True)
    sums, counts = np.bincount(idx, weights=r), np.bincount(idx).astype(float)
    ci = stats.bootstrap((sums, counts), lambda s, n, axis=-1: s.sum(axis=axis) / n.sum(axis=axis), paired=True,
                         vectorized=True, confidence_level=level, n_resamples=resamples, method="BCa",
                         batch=1000, rng=np.random.default_rng(seed)).confidence_interval
    return float(ci.low), float(ci.high)


def deflated_sharpe(r: np.ndarray, rules: int) -> float:
    """Probability that the true Sharpe is above what the best of `rules` worthless rules would show.

    Bailey and Lopez de Prado (2014), with the no-skill spread of a Sharpe estimate (1/n) as the variance
    across rules. With one rule the bar is zero.
    """
    n, sr = len(r), r.mean() / r.std(ddof=1)
    bar = 0.0
    if rules > 1:
        g = float(np.euler_gamma)
        bar = ((1 - g) * stats.norm.ppf(1 - 1 / rules) + g * stats.norm.ppf(1 - 1 / (rules * math.e))) / math.sqrt(n)
    skew, kurt = stats.skew(r), stats.kurtosis(r, fisher=False)
    return float(stats.norm.cdf((sr - bar) * math.sqrt(n - 1) / math.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr ** 2)))


def assess(trades: Sequence[Trade], inp: BacktestInput, *, rules: int, level: float, resamples: int,
           seed: int) -> Significance:
    r = np.array([net_r(t, inp) for t in trades])
    weeks = np.array([(t.signal_at - timedelta(days=t.signal_at.weekday())).toordinal() for t in trades])
    n_weeks = len(np.unique(weeks))
    if len(r) < MIN_TRADES or n_weeks < MIN_WEEKS or r.std() < 1e-12:
        return Significance(ci_low=None, ci_high=None, ttest_p=None, deflated_sharpe=None, weeks=n_weeks,
                            rules_counted=rules)
    low, high = week_bootstrap_ci(r, weeks, level=level, resamples=resamples, seed=seed)
    return Significance(ci_low=low, ci_high=high, ttest_p=float(stats.ttest_1samp(r, 0.0).pvalue),
                        deflated_sharpe=deflated_sharpe(r, rules), weeks=n_weeks, rules_counted=rules)


def breakeven_slippage_bps(trades: Sequence[Trade], inp: BacktestInput) -> float | None:
    """Slippage at which the mean R crosses zero, or None if it is not positive even without slippage.

    A root search on the signed mean. Minimising abs(mean) would also return a number when nothing crosses.
    """
    def mean_at(bps: float) -> float:
        return float(np.mean([net_r(t, inp, slippage_bps=bps) for t in trades]))

    if mean_at(0.0) <= 0:
        return None
    high = 1.0
    while mean_at(high) > 0:      # entry slippage is charged on every trade, so this always ends
        high *= 2
    return float(optimize.brentq(mean_at, 0.0, high, xtol=1e-6))
