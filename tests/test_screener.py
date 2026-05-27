"""Offline tests using synthetic price series (no network required).

Run directly:  python -m tests.test_screener
Or via pytest:  pytest tests/test_screener.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from screener.config import DEFAULT
from screener.indicators import compute_metrics, momentum_score
from screener.market import market_regime
from screener.screen import candidates, run_screen

DAYS = 400


def _series(daily_drift: float, start: float = 100.0, noise: float = 0.0, seed: int = 0):
    """Geometric price path with a fixed daily drift and optional noise."""
    rng = np.random.default_rng(seed)
    shocks = rng.normal(0.0, noise, DAYS) if noise else np.zeros(DAYS)
    rets = daily_drift + shocks
    close = start * np.cumprod(1.0 + rets)
    idx = pd.bdate_range(end="2026-05-27", periods=DAYS)
    return pd.DataFrame({"Close": close, "Volume": 1_000_000}, index=idx)


def test_strong_stock_passes_trend_template():
    strong = _series(0.0018, noise=0.004, seed=1)  # steady uptrend
    m = compute_metrics(strong)
    assert m is not None
    assert all(m["criteria"].values()), m["criteria"]
    assert m["pct_from_high"] >= -DEFAULT.max_pct_below_high
    assert m["pct_above_low"] >= DEFAULT.min_pct_above_low


def test_downtrend_stock_fails_trend_template():
    weak = _series(-0.0015, start=300.0, noise=0.004, seed=2)
    m = compute_metrics(weak)
    assert m is not None
    assert not all(m["criteria"].values())


def test_rs_rating_orders_by_momentum():
    # Faster uptrend should score higher momentum than a slower one.
    fast = _series(0.0020, seed=3)
    slow = _series(0.0005, seed=4)
    assert momentum_score(fast["Close"]) > momentum_score(slow["Close"])


def test_run_screen_ranks_and_filters():
    prices = {
        "STRONG1": _series(0.0020, noise=0.004, seed=11),
        "STRONG2": _series(0.0016, noise=0.004, seed=12),
        "MID": _series(0.0006, noise=0.004, seed=13),
        "WEAK1": _series(-0.0012, start=300.0, noise=0.004, seed=14),
        "WEAK2": _series(-0.0020, start=400.0, noise=0.004, seed=15),
    }
    sectors = {
        "STRONG1": "Information Technology",
        "STRONG2": "Information Technology",
        "MID": "Industrials",
        "WEAK1": "Utilities",
        "WEAK2": "Utilities",
    }
    table = run_screen(prices, sectors=sectors)
    assert len(table) == 5
    assert table["rs_rating"].between(1, 99).all()

    cands = candidates(table)
    passing = set(cands["ticker"])
    assert {"STRONG1", "STRONG2"}.issubset(passing)
    assert "WEAK1" not in passing and "WEAK2" not in passing

    # Strongest tech sector should rank ahead of the weak utilities group.
    tech_rank = table.loc[table["ticker"] == "STRONG1", "sector_rank"].iloc[0]
    util_rank = table.loc[table["ticker"] == "WEAK1", "sector_rank"].iloc[0]
    assert tech_rank < util_rank


def test_market_regime_bull_and_bear():
    bull = market_regime(_series(0.0015, seed=21))
    bear = market_regime(_series(-0.0015, start=400.0, seed=22))
    assert bull["bull"] is True
    assert bear["bull"] is False


def _run_all():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print(f"PASS  {fn.__name__}")
    print(f"\nAll {len(fns)} tests passed.")


if __name__ == "__main__":
    _run_all()
