"""Stock universes and ticker -> sector mappings.

Three sources:
  * "sample" : a bundled list of liquid large caps with GICS sectors (offline).
  * "sp500"  : current S&P 500 constituents scraped from Wikipedia (needs net).
  * a file path : one ticker per line, optionally "TICKER,Sector".
"""

from __future__ import annotations

import os

# Curated, offline default so the tool is usable without a constituents feed.
SAMPLE_UNIVERSE: dict[str, str] = {
    "AAPL": "Information Technology",
    "MSFT": "Information Technology",
    "NVDA": "Information Technology",
    "AVGO": "Information Technology",
    "ORCL": "Information Technology",
    "CRM": "Information Technology",
    "GOOGL": "Communication Services",
    "META": "Communication Services",
    "NFLX": "Communication Services",
    "DIS": "Communication Services",
    "AMZN": "Consumer Discretionary",
    "TSLA": "Consumer Discretionary",
    "HD": "Consumer Discretionary",
    "MCD": "Consumer Discretionary",
    "NKE": "Consumer Discretionary",
    "JPM": "Financials",
    "BAC": "Financials",
    "GS": "Financials",
    "V": "Financials",
    "MA": "Financials",
    "UNH": "Health Care",
    "LLY": "Health Care",
    "JNJ": "Health Care",
    "ABBV": "Health Care",
    "MRK": "Health Care",
    "XOM": "Energy",
    "CVX": "Energy",
    "COP": "Energy",
    "CAT": "Industrials",
    "GE": "Industrials",
    "BA": "Industrials",
    "HON": "Industrials",
    "PG": "Consumer Staples",
    "KO": "Consumer Staples",
    "PEP": "Consumer Staples",
    "WMT": "Consumer Staples",
    "LIN": "Materials",
    "NEE": "Utilities",
    "AMT": "Real Estate",
    "PLD": "Real Estate",
}


def load_sp500() -> dict[str, str]:
    """Scrape current S&P 500 tickers and GICS sectors from Wikipedia."""
    import pandas as pd

    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    table = pd.read_html(url)[0]
    symbols = table["Symbol"].astype(str).str.replace(".", "-", regex=False)
    return dict(zip(symbols, table["GICS Sector"].astype(str)))


def load_from_file(path: str) -> dict[str, str]:
    """Load a universe file: one ticker per line, optional ',Sector' suffix."""
    mapping: dict[str, str] = {}
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split(",", 1)]
            ticker = parts[0].upper()
            mapping[ticker] = parts[1] if len(parts) > 1 and parts[1] else "Unknown"
    return mapping


def load_universe(name_or_path: str) -> dict[str, str]:
    """Resolve a universe spec to a ticker -> sector mapping."""
    key = name_or_path.lower()
    if key == "sample":
        return dict(SAMPLE_UNIVERSE)
    if key == "sp500":
        return load_sp500()
    if os.path.exists(name_or_path):
        return load_from_file(name_or_path)
    raise ValueError(
        f"Unknown universe '{name_or_path}': use 'sample', 'sp500', or a file path."
    )
