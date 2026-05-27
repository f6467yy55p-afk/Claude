"""Price data loading. Default source is yfinance; CSV is offline fallback."""

from __future__ import annotations

import glob
import os

import pandas as pd

_OHLCV = ["Open", "High", "Low", "Close", "Volume"]


def fetch_prices(tickers: list[str], period: str = "2y") -> dict[str, pd.DataFrame]:
    """Download daily OHLCV for `tickers` via yfinance.

    Returns ticker -> ascending date-indexed frame. Tickers that fail to
    download (or come back empty) are silently skipped.
    """
    import yfinance as yf

    raw = yf.download(
        tickers,
        period=period,
        interval="1d",
        auto_adjust=True,
        group_by="ticker",
        progress=False,
        threads=True,
    )

    out: dict[str, pd.DataFrame] = {}
    if raw is None or raw.empty:
        return out

    # Single ticker -> flat columns; multiple -> MultiIndex (ticker, field).
    if isinstance(raw.columns, pd.MultiIndex):
        for ticker in tickers:
            if ticker not in raw.columns.get_level_values(0):
                continue
            frame = raw[ticker].dropna(how="all")
            if not frame.empty:
                out[ticker] = frame.sort_index()
    else:
        frame = raw.dropna(how="all")
        if not frame.empty:
            out[tickers[0]] = frame.sort_index()
    return out


def load_prices_from_csv(directory: str) -> dict[str, pd.DataFrame]:
    """Load <TICKER>.csv files from a directory.

    Each CSV needs a date column ('Date' or first column) and at least a
    'Close' column; standard OHLCV headers are used when present.
    """
    out: dict[str, pd.DataFrame] = {}
    for path in sorted(glob.glob(os.path.join(directory, "*.csv"))):
        ticker = os.path.splitext(os.path.basename(path))[0].upper()
        df = pd.read_csv(path)
        date_col = "Date" if "Date" in df.columns else df.columns[0]
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.set_index(date_col).sort_index()
        if "Close" in df.columns:
            out[ticker] = df
    return out
