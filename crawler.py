"""Stock price and fundamental data crawler powered by yfinance."""

from __future__ import annotations

import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import yfinance as yf

from analyzer import analyze_stock
from config import (
    CACHE_INFO_PATH,
    CUSTOM_WATCHLIST_PATH,
    DATA_DIR,
    INFO_CACHE_TTL_SECONDS,
    RESULTS_CSV_PATH,
    RESULTS_JSON_PATH,
    STOCK_UNIVERSE,
)


def load_universe(market: str = "ALL") -> list[dict[str, str]]:
    """Load stock universe (custom watchlist.json overrides default if present)."""
    if CUSTOM_WATCHLIST_PATH.exists():
        items = json.loads(CUSTOM_WATCHLIST_PATH.read_text(encoding="utf-8"))
    else:
        items = STOCK_UNIVERSE

    market_upper = market.upper()
    if market_upper in ("JP", "US", "ETF"):
        return [item for item in items if item.get("market") == market_upper]
    return list(items)


def add_to_watchlist(
    ticker: str, name: str, market: str, sector: str = "カスタム"
) -> list[dict[str, str]]:
    """Add or update a ticker in watchlist.json (initialized from defaults)."""
    items = load_universe("ALL")
    ticker_norm = ticker.strip().upper()
    items = [it for it in items if it["ticker"].upper() != ticker_norm]
    items.append(
        {
            "ticker": ticker_norm,
            "name": name.strip() or ticker_norm,
            "market": market.upper(),
            "sector": sector.strip() or "カスタム",
        }
    )
    CUSTOM_WATCHLIST_PATH.write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return items


def remove_from_watchlist(ticker: str) -> list[dict[str, str]]:
    """Remove a ticker from watchlist.json."""
    items = load_universe("ALL")
    ticker_norm = ticker.strip().upper()
    items = [it for it in items if it["ticker"].upper() != ticker_norm]
    CUSTOM_WATCHLIST_PATH.write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return items


def _load_info_cache() -> dict[str, dict[str, Any]]:
    if not CACHE_INFO_PATH.exists():
        return {}
    try:
        return json.loads(CACHE_INFO_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_info_cache(cache: dict[str, dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_INFO_PATH.write_text(
        json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _extract_fundamental_fields(raw: dict[str, Any]) -> dict[str, Any]:
    """Keep only JSON-safe fundamental fields needed for scoring and display."""
    keys = [
        "shortName",
        "longName",
        "currency",
        "sector",
        "industry",
        "marketCap",
        "totalAssets",
        "trailingPE",
        "forwardPE",
        "priceToBook",
        "dividendYield",
        "trailingAnnualDividendYield",
        "yield",
        "revenueGrowth",
        "earningsGrowth",
        "returnOnEquity",
        "profitMargins",
        "beta",
    ]
    return {k: raw.get(k) for k in keys if raw.get(k) is not None}


def fetch_ohlcv_batches(
    tickers: list[str], period: str = "1y", batch_size: int = 25
) -> dict[str, pd.DataFrame]:
    """Download OHLCV history in batches with threads=False to avoid sqlite lock."""
    results: dict[str, pd.DataFrame] = {}

    for i in range(0, len(tickers), batch_size):
        batch = tickers[i : i + batch_size]
        df_batch = None
        for attempt in range(3):
            try:
                df_batch = yf.download(
                    batch,
                    period=period,
                    interval="1d",
                    group_by="ticker",
                    auto_adjust=True,
                    threads=False,
                    progress=False,
                )
                if df_batch is not None and not df_batch.empty:
                    break
            except Exception as exc:
                print(f"[WARN] OHLCV batch {i // batch_size + 1} attempt {attempt + 1} failed: {exc}")
                time.sleep(2 * (attempt + 1))

        if df_batch is None or df_batch.empty:
            continue

        if len(batch) == 1:
            sym = batch[0]
            sub = df_batch.copy()
            if isinstance(sub.columns, pd.MultiIndex):
                sub.columns = [c[0] for c in sub.columns]
            sub = sub.dropna(subset=["Close"])
            if len(sub) >= 30:
                results[sym] = sub
        else:
            top_levels = set(df_batch.columns.get_level_values(0))
            for sym in batch:
                if sym not in top_levels:
                    continue
                sub = df_batch[sym].dropna(subset=["Close"])
                if len(sub) >= 30:
                    results[sym] = sub
        time.sleep(0.5)

    # Individual retry via Ticker.history for any symbols dropped by batch download
    missing = [sym for sym in tickers if sym not in results]
    for sym in missing:
        for attempt in range(2):
            try:
                sub = yf.Ticker(sym).history(
                    period=period,
                    interval="1d",
                    auto_adjust=True,
                )
                if sub is not None and not sub.empty:
                    sub = sub.dropna(subset=["Close"])
                    if len(sub) >= 30:
                        results[sym] = sub
                        break
            except Exception as exc:
                print(f"[WARN] Retry {attempt + 1} failed for {sym}: {exc}")
                time.sleep(1.5)

    return results


def fetch_fundamentals(
    tickers: list[str], force_refresh: bool = False
) -> dict[str, dict[str, Any]]:
    """Fetch fundamental info with local 12h cache and polite retries."""
    cache = _load_info_cache()
    now = time.time()
    out: dict[str, dict[str, Any]] = {}
    dirty = False

    for idx, sym in enumerate(tickers, 1):
        cached = cache.get(sym)
        if (
            not force_refresh
            and cached
            and (now - cached.get("_fetched_at", 0)) < INFO_CACHE_TTL_SECONDS
        ):
            out[sym] = cached["data"]
            continue

        fetched: dict[str, Any] = {}
        for attempt in range(3):
            try:
                info = yf.Ticker(sym).info
                if isinstance(info, dict) and info:
                    fetched = _extract_fundamental_fields(info)
                    break
            except Exception as exc:
                if attempt == 2:
                    print(f"[WARN] Fundamentals failed for {sym}: {exc}")
                time.sleep(1.2 * (attempt + 1))

        if fetched:
            cache[sym] = {"_fetched_at": now, "data": fetched}
            out[sym] = fetched
            dirty = True
        elif cached:
            out[sym] = cached["data"]
        else:
            out[sym] = {}

        if idx % 10 == 0:
            print(f"  Fundamentals fetched: {idx}/{len(tickers)}")
            if dirty:
                _save_info_cache(cache)
                dirty = False
        time.sleep(0.15)

    if dirty:
        _save_info_cache(cache)

    return out


def run_crawl(
    market: str = "ALL", force_refresh: bool = False
) -> dict[str, Any]:
    """Execute full crawl + scoring pipeline and persist JSON & CSV."""
    universe = load_universe(market)
    tickers = [u["ticker"] for u in universe]
    print(f"Crawling {len(tickers)} stocks (market={market})...")

    print("1/3 Downloading 1-year daily OHLCV charts...")
    ohlcv_map = fetch_ohlcv_batches(tickers, period="1y")
    print(f"  OHLCV downloaded for {len(ohlcv_map)}/{len(tickers)} tickers.")

    print("2/3 Fetching fundamental metrics (PER/PBR/Dividend/Growth/ROE)...")
    info_map = fetch_fundamentals(tickers, force_refresh=force_refresh)

    print("3/3 Computing technical & fundamental scores...")
    scored: list[dict[str, Any]] = []
    failed: list[str] = []

    for meta in universe:
        sym = meta["ticker"]
        df = ohlcv_map.get(sym)
        if df is None or df.empty:
            failed.append(sym)
            continue
        try:
            item = analyze_stock(meta, df, info_map.get(sym, {}))
            scored.append(item)
        except Exception as exc:
            print(f"[WARN] Analysis failed for {sym}: {exc}")
            failed.append(sym)

    scored.sort(key=lambda x: x["total_score"], reverse=True)
    for rank, item in enumerate(scored, 1):
        item["rank"] = rank

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "market_filter": market.upper(),
        "total_count": len(scored),
        "failed_tickers": failed,
        "stocks": scored,
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_JSON_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    _write_csv(scored, RESULTS_CSV_PATH)
    print(f"Done! Saved {len(scored)} stocks to {RESULTS_JSON_PATH}")
    return payload


def _write_csv(stocks: list[dict[str, Any]], path: Path) -> None:
    fields = [
        "rank",
        "ticker",
        "name",
        "market",
        "sector",
        "price",
        "currency",
        "ret_1d",
        "ret_1m",
        "total_score",
        "technical_score",
        "fundamental_score",
        "per",
        "pbr",
        "dividend_yield",
        "revenue_growth",
        "earnings_growth",
        "roe",
        "rsi14",
        "pct_from_high",
        "signals",
        "reason",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for s in stocks:
            row = {k: s.get(k) for k in fields}
            row["signals"] = " / ".join(s.get("signals", []))
            writer.writerow(row)
