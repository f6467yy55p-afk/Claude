"""Tunable thresholds for the strength-based screener.

Defaults follow Mark Minervini's trend template and an IBD-style relative
strength weighting. Loosen or tighten via ScreenConfig when instantiating.
"""

from dataclasses import dataclass

TRADING_DAYS_YEAR = 252
TRADING_DAYS_MONTH = 21
TRADING_DAYS_QUARTER = TRADING_DAYS_YEAR // 4  # 63


@dataclass(frozen=True)
class ScreenConfig:
    # --- Minervini trend-template thresholds ---
    min_pct_above_low: float = 0.30   # price at least 30% above its 52-week low
    max_pct_below_high: float = 0.25  # price within 25% of its 52-week high
    sma_uptrend_lookback: int = TRADING_DAYS_MONTH  # 200-DMA must be rising over ~1 month
    min_rs_rating: int = 70           # relative-strength percentile floor (1-99)

    # --- relative-strength momentum weighting (IBD-style, recent quarter heaviest) ---
    # Applied to trailing quarterly returns Q1 (most recent) .. Q4.
    momentum_weights: tuple = (0.40, 0.20, 0.20, 0.20)

    # --- sector strength ---
    top_sectors: int = 5  # how many leading sectors to treat as "strong"

    def __post_init__(self):
        if abs(sum(self.momentum_weights) - 1.0) > 1e-9:
            raise ValueError("momentum_weights must sum to 1.0")
        if len(self.momentum_weights) != 4:
            raise ValueError("momentum_weights must have 4 entries (one per quarter)")


DEFAULT = ScreenConfig()
