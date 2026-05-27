"""Strength-based stock screener.

Encodes a trend-following / CAN SLIM-style methodology: find the strongest
stocks (relative strength + Minervini trend template) in the strongest
sectors, and only act when the general market is in a confirmed uptrend.
"""

from .config import ScreenConfig, DEFAULT
from .screen import run_screen, candidates
from .market import market_regime

__all__ = [
    "ScreenConfig",
    "DEFAULT",
    "run_screen",
    "candidates",
    "market_regime",
]
