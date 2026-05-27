"""Cross-sectional screening: relative strength, trend template, sector rank."""

from __future__ import annotations

import pandas as pd

from .config import DEFAULT, ScreenConfig
from .indicators import compute_metrics

# Columns dropped from the public result frame (internal/bulky).
_INTERNAL_COLS = ["criteria"]


def run_screen(
    prices: dict[str, pd.DataFrame],
    sectors: dict[str, str] | None = None,
    cfg: ScreenConfig = DEFAULT,
) -> pd.DataFrame:
    """Score every stock in `prices` and rank them by strength.

    `prices`  : ticker -> ascending date-indexed OHLCV frame (needs 'Close').
    `sectors` : optional ticker -> GICS sector for sector-strength ranking.

    Returns a DataFrame, one row per stock with enough history, including the
    relative-strength rating (1-99), trend-template results, and sector rank.
    """
    sectors = sectors or {}
    rows = []
    for ticker, df in prices.items():
        metrics = compute_metrics(df, cfg)
        if metrics is None:
            continue
        rows.append({"ticker": ticker, "sector": sectors.get(ticker, "Unknown"), **metrics})

    if not rows:
        return pd.DataFrame()

    table = pd.DataFrame(rows)

    # Relative-strength rating: percentile rank of momentum across the universe,
    # mapped onto the familiar 1-99 IBD scale.
    table["rs_rating"] = (table["momentum"].rank(pct=True) * 98 + 1).round().astype("Int64")

    table["trend_count"] = table["criteria"].apply(lambda c: sum(c.values()))
    table["passes_trend"] = table["criteria"].apply(lambda c: all(c.values()))
    table["passes"] = table["passes_trend"] & (table["rs_rating"] >= cfg.min_rs_rating)

    # Sector strength: rank sectors by the median RS of their members. Leading
    # sectors get rank 1, 2, ... so a low sector_rank means a strong group.
    sector_strength = (
        table.groupby("sector")["rs_rating"].median().sort_values(ascending=False)
    )
    sector_rank = {s: i + 1 for i, s in enumerate(sector_strength.index)}
    table["sector_rank"] = table["sector"].map(sector_rank)
    table["sector_rs"] = table["sector"].map(sector_strength).astype("Int64")
    table["strong_sector"] = table["sector_rank"] <= cfg.top_sectors

    return table.drop(columns=_INTERNAL_COLS)


def candidates(
    table: pd.DataFrame,
    cfg: ScreenConfig = DEFAULT,
    strong_sectors_only: bool = False,
) -> pd.DataFrame:
    """Filter a `run_screen` table down to actionable buy candidates.

    Keeps names passing the full trend template and the RS floor, sorted to put
    the strongest stocks in the strongest sectors first.
    """
    if table.empty:
        return table
    result = table[table["passes"]]
    if strong_sectors_only:
        result = result[result["strong_sector"]]
    return result.sort_values(
        by=["sector_rank", "rs_rating"], ascending=[True, False]
    ).reset_index(drop=True)
