"""Per-stock technical metrics: moving averages, momentum, trend template."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import (
    DEFAULT,
    TRADING_DAYS_QUARTER,
    TRADING_DAYS_YEAR,
    ScreenConfig,
)


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window).mean()


def trailing_return(close: pd.Series, lookback: int) -> float:
    """Simple return over `lookback` trading days, NaN if not enough history."""
    if len(close) <= lookback:
        return np.nan
    past = close.iloc[-1 - lookback]
    if pd.isna(past) or past <= 0:
        return np.nan
    return float(close.iloc[-1] / past - 1.0)


def momentum_score(close: pd.Series, weights: tuple = DEFAULT.momentum_weights) -> float:
    """IBD-style weighted momentum across the trailing four quarters.

    Returns a blended return that overweights the most recent quarter. Used as
    the raw input to the cross-sectional relative-strength ranking, so only the
    relative ordering matters, not the absolute scale.
    """
    quarter_returns = [trailing_return(close, TRADING_DAYS_QUARTER * i) for i in range(1, 5)]
    if any(pd.isna(r) for r in quarter_returns):
        return np.nan
    return float(sum(w * r for w, r in zip(weights, quarter_returns)))


def compute_metrics(df: pd.DataFrame, cfg: ScreenConfig = DEFAULT) -> dict | None:
    """Compute strength metrics for one stock.

    `df` must be ascending date-indexed with a 'Close' column. Returns None if
    there is insufficient history to evaluate the full trend template.
    """
    if "Close" not in df.columns:
        return None
    close = df["Close"].dropna()
    if len(close) < TRADING_DAYS_YEAR + 1:
        return None

    price = float(close.iloc[-1])
    s50 = sma(close, 50)
    s150 = sma(close, 150)
    s200 = sma(close, 200)
    sma50, sma150, sma200 = float(s50.iloc[-1]), float(s150.iloc[-1]), float(s200.iloc[-1])

    if any(pd.isna(v) for v in (sma50, sma150, sma200)):
        return None
    sma200_prior = s200.iloc[-1 - cfg.sma_uptrend_lookback]
    if pd.isna(sma200_prior):
        return None
    sma200_prior = float(sma200_prior)

    window = close.iloc[-TRADING_DAYS_YEAR:]
    high_52w = float(window.max())
    low_52w = float(window.min())
    pct_from_high = price / high_52w - 1.0  # <= 0 at/below the high
    pct_above_low = price / low_52w - 1.0

    criteria = {
        "price_above_150_200": price > sma150 and price > sma200,
        "sma150_above_200": sma150 > sma200,
        "sma200_rising": sma200 > sma200_prior,
        "sma_stacked": sma50 > sma150 > sma200,
        "price_above_50": price > sma50,
        "above_low_30pct": pct_above_low >= cfg.min_pct_above_low,
        "within_25pct_high": pct_from_high >= -cfg.max_pct_below_high,
    }

    return {
        "price": price,
        "sma50": sma50,
        "sma150": sma150,
        "sma200": sma200,
        "high_52w": high_52w,
        "low_52w": low_52w,
        "pct_from_high": pct_from_high,
        "pct_above_low": pct_above_low,
        "momentum": momentum_score(close, cfg.momentum_weights),
        "criteria": criteria,
    }
