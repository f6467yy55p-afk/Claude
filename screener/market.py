"""General-market regime gate.

We only want to buy strength in confirmed bull conditions. The benchmark
(SPY / ^GSPC) must be above its 200-DMA, with the 50-DMA above the 200-DMA
and the 200-DMA rising.
"""

from __future__ import annotations

import pandas as pd

from .config import DEFAULT, ScreenConfig
from .indicators import sma


def market_regime(benchmark_df: pd.DataFrame, cfg: ScreenConfig = DEFAULT) -> dict:
    """Classify the benchmark as a bull (uptrend) regime or not.

    Returns a dict with `bull` (True/False/None) and the supporting values.
    `bull` is None when there is not enough history to judge.
    """
    close = benchmark_df["Close"].dropna()
    if len(close) < 200 + cfg.sma_uptrend_lookback:
        return {"bull": None, "reason": "insufficient benchmark history"}

    price = float(close.iloc[-1])
    s50 = float(sma(close, 50).iloc[-1])
    s200_series = sma(close, 200)
    s200 = float(s200_series.iloc[-1])
    s200_prior = float(s200_series.iloc[-1 - cfg.sma_uptrend_lookback])

    above_200 = price > s200
    golden = s50 > s200
    rising_200 = s200 > s200_prior
    bull = bool(above_200 and golden and rising_200)

    return {
        "bull": bull,
        "price": price,
        "sma50": s50,
        "sma200": s200,
        "price_above_200dma": above_200,
        "sma50_above_200dma": golden,
        "sma200_rising": rising_200,
        "reason": "uptrend" if bull else "not a confirmed uptrend",
    }
