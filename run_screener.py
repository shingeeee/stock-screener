#!/usr/bin/env python3
"""CLI entrypoint to crawl stocks, print top recommendations, and export reports."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from config import RESULTS_JSON_PATH
from crawler import add_to_watchlist, remove_from_watchlist, run_crawl


def print_summary(payload: dict, top_n: int = 15) -> None:
    stocks = payload.get("stocks", [])
    print("\n" + "=" * 102)
    print(
        f"  STOCK SCREENER TOP {min(top_n, len(stocks))} / {len(stocks)}  "
        f"(Updated: {payload.get('generated_at', '')[:19]} UTC)"
    )
    print("=" * 102)
    header = (
        f"{'#':>2}  {'Ticker':<8} {'Mkt':<3} {'Name':<18} "
        f"{'Total':>5} {'Tech':>5} {'Fund':>5} {'PER':>6} {'Div%':>5} {'Risk':<4} Signals"
    )
    print(header)
    print("-" * 102)
    for s in stocks[:top_n]:
        per = f"{s['per']:.1f}" if s.get("per") is not None else "-"
        div = f"{s['dividend_yield']:.2f}" if s.get("dividend_yield") is not None else "-"
        risk = s.get("risk_level", "-")
        sigs = ", ".join(s.get("signals", [])[:3])
        name = s["name"][:14]
        print(
            f"{s['rank']:>2}  {s['ticker']:<8} {s['market']:<3} {name:<18} "
            f"{s['total_score']:>5.1f} {s['technical_score']:>5.1f} {s['fundamental_score']:>5.1f} "
            f"{per:>6} {div:>5} {risk:<4} {sigs}"
        )
    print("=" * 102)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crawl JP, US, and ETF charts and score recommendations."
    )
    parser.add_argument(
        "--market",
        choices=["ALL", "JP", "US", "ETF"],
        default="ALL",
        help="Target market to crawl (default: ALL)",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Ignore 12-hour fundamental cache and re-fetch all info",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=20,
        help="Number of top stocks to display in terminal",
    )
    parser.add_argument(
        "--use-cached-results",
        action="store_true",
        help="Print existing latest_results.json without crawling",
    )
    parser.add_argument(
        "--add-ticker",
        nargs=3,
        metavar=("TICKER", "NAME", "MARKET"),
        help="Add a ticker to custom watchlist.json (e.g. --add-ticker 9104.T 商船三井 JP)",
    )
    parser.add_argument(
        "--remove-ticker",
        metavar="TICKER",
        help="Remove a ticker from custom watchlist.json",
    )
    args = parser.parse_args()

    if args.add_ticker:
        t, n, m = args.add_ticker
        items = add_to_watchlist(t, n, m)
        print(f"Added {t} ({n}, {m}). Watchlist now has {len(items)} tickers.")
        return

    if args.remove_ticker:
        items = remove_from_watchlist(args.remove_ticker)
        print(f"Removed {args.remove_ticker}. Watchlist now has {len(items)} tickers.")
        return

    if args.use_cached_results and RESULTS_JSON_PATH.exists():
        payload = json.loads(RESULTS_JSON_PATH.read_text(encoding="utf-8"))
    else:
        payload = run_crawl(market=args.market, force_refresh=args.refresh)

    print_summary(payload, top_n=args.top)


if __name__ == "__main__":
    main()
