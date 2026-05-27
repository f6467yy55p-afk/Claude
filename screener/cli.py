"""Command-line interface for the strength-based screener.

Examples:
  # Screen the bundled sample universe with live data from yfinance
  python -m screener.cli --universe sample

  # Screen the full S&P 500, only show strong-sector leaders, save a CSV
  python -m screener.cli --universe sp500 --strong-sectors-only --output leaders.csv

  # Screen from local CSVs (offline), no market gate
  python -m screener.cli --csv-dir ./data --universe ./mylist.txt
"""

from __future__ import annotations

import argparse
import sys

import pandas as pd

from .config import DEFAULT, ScreenConfig
from .data import fetch_prices, load_prices_from_csv
from .market import market_regime
from .screen import candidates, run_screen
from .universe import load_universe

_DISPLAY_COLS = [
    "ticker",
    "sector",
    "sector_rank",
    "rs_rating",
    "price",
    "pct_from_high",
    "pct_above_low",
    "trend_count",
]


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="screener",
        description="Find the strongest stocks in the strongest sectors.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--universe", default="sample",
                   help="'sample', 'sp500', or a path to a ticker file (default: sample)")
    p.add_argument("--period", default="2y",
                   help="History window passed to yfinance (default: 2y)")
    p.add_argument("--benchmark", default="SPY",
                   help="Benchmark ticker for the market-regime gate (default: SPY)")
    p.add_argument("--csv-dir", default=None,
                   help="Load prices from <TICKER>.csv files here instead of yfinance")
    p.add_argument("--min-rs", type=int, default=DEFAULT.min_rs_rating,
                   help=f"Minimum RS rating, 1-99 (default: {DEFAULT.min_rs_rating})")
    p.add_argument("--top", type=int, default=25,
                   help="Number of candidates to print (default: 25)")
    p.add_argument("--strong-sectors-only", action="store_true",
                   help="Restrict candidates to the leading sectors")
    p.add_argument("--show-all", action="store_true",
                   help="Print the full scored universe, not just passing candidates")
    p.add_argument("--ignore-market", action="store_true",
                   help="Screen even when the general market is not in an uptrend")
    p.add_argument("--output", default=None, help="Write the candidate table to this CSV path")
    return p


def _load_prices(args, tickers):
    if args.csv_dir:
        prices = load_prices_from_csv(args.csv_dir)
        return {t: prices[t] for t in tickers if t in prices}
    return fetch_prices(tickers, period=args.period)


def _check_market(args) -> bool:
    """Return True if screening should proceed. Prints the regime verdict."""
    if args.csv_dir:
        print("Market regime: skipped (CSV mode).")
        return True
    bench = fetch_prices([args.benchmark], period=args.period).get(args.benchmark)
    if bench is None or bench.empty:
        print(f"Market regime: could not load benchmark {args.benchmark}; proceeding.")
        return True
    regime = market_regime(bench)
    if regime["bull"]:
        print(f"Market regime: BULL — {args.benchmark} above a rising 200-DMA. Buying strength.")
        return True
    print(
        f"Market regime: NOT a confirmed uptrend ({args.benchmark} {regime['reason']}). "
        "Stand aside; capital preservation first."
    )
    return args.ignore_market


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    cfg = ScreenConfig(min_rs_rating=args.min_rs)

    proceed = _check_market(args)

    universe = load_universe(args.universe)
    tickers = sorted(universe)
    print(f"Loading {len(tickers)} tickers from universe '{args.universe}'...")

    prices = _load_prices(args, tickers)
    if not prices:
        print("No price data loaded. Check connectivity, the universe, or --csv-dir.", file=sys.stderr)
        return 1

    table = run_screen(prices, sectors=universe, cfg=cfg)
    if table.empty:
        print("Not enough history on any ticker to evaluate the trend template.", file=sys.stderr)
        return 1

    if not proceed and not args.show_all:
        print("\nSkipping candidate list (use --ignore-market to override).")
        return 0

    result = table if args.show_all else candidates(
        table, cfg=cfg, strong_sectors_only=args.strong_sectors_only
    )

    pd.set_option("display.float_format", lambda v: f"{v:,.2f}")
    pd.set_option("display.max_rows", None)
    label = "scored universe" if args.show_all else "buy candidates"
    print(f"\n{len(result)} {label} (showing up to {args.top}):\n")
    if result.empty:
        print("None — no names currently meet the strength criteria.")
    else:
        print(result[_DISPLAY_COLS].head(args.top).to_string(index=False))

    if args.output:
        result.to_csv(args.output, index=False)
        print(f"\nWrote {len(result)} rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
