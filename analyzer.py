"""Technical (trend-following) and fundamental scoring engine."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from config import CHART_DAYS, DEFAULT_FUND_WEIGHT, DEFAULT_TECH_WEIGHT


def _safe_float(val: Any) -> float | None:
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None


def _round_or_none(val: float | None, digits: int = 2) -> float | None:
    if val is None:
        return None
    return round(val, digits)


def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Compute moving averages, MACD, RSI(14), and volume moving average."""
    out = df.copy()
    close = out["Close"].astype(float)
    volume = out["Volume"].astype(float)

    out["SMA5"] = close.rolling(window=5, min_periods=5).mean()
    out["SMA25"] = close.rolling(window=25, min_periods=25).mean()
    out["SMA75"] = close.rolling(window=75, min_periods=75).mean()
    out["SMA200"] = close.rolling(window=200, min_periods=120).mean()

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    out["MACD"] = ema12 - ema26
    out["MACD_Signal"] = out["MACD"].ewm(span=9, adjust=False).mean()
    out["MACD_Hist"] = out["MACD"] - out["MACD_Signal"]

    # Wilder-style RSI(14)
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    out["RSI14"] = 100.0 - (100.0 / (1.0 + rs))
    out.loc[avg_loss == 0, "RSI14"] = 100.0

    out["VOL_MA20"] = volume.rolling(window=20, min_periods=10).mean()
    return out


def _detect_crossover(
    fast: pd.Series, slow: pd.Series, lookback: int = 7
) -> bool:
    """Return True if fast crossed above slow within the last `lookback` bars."""
    diff = (fast - slow).dropna()
    if len(diff) < 2:
        return False
    tail = diff.iloc[-(lookback + 1) :]
    if len(tail) < 2 or tail.iloc[-1] <= 0:
        return False
    for i in range(1, len(tail)):
        if tail.iloc[i - 1] <= 0 < tail.iloc[i]:
            return True
    return False


def score_technical(df: pd.DataFrame) -> dict[str, Any]:
    """Evaluate trend-following technical signals on a 0-100 scale."""
    ind = compute_indicators(df)
    last = ind.iloc[-1]
    prev = ind.iloc[-2] if len(ind) >= 2 else last

    close = _safe_float(last["Close"])
    prev_close = _safe_float(prev["Close"])
    sma5 = _safe_float(last["SMA5"])
    sma25 = _safe_float(last["SMA25"])
    sma75 = _safe_float(last["SMA75"])
    sma200 = _safe_float(last["SMA200"])
    macd = _safe_float(last["MACD"])
    macd_sig = _safe_float(last["MACD_Signal"])
    macd_hist = _safe_float(last["MACD_Hist"])
    prev_hist = _safe_float(prev["MACD_Hist"])
    rsi14 = _safe_float(last["RSI14"])
    vol = _safe_float(last["Volume"])
    vol_ma20 = _safe_float(last["VOL_MA20"])

    if close is None or close <= 0:
        raise ValueError("Invalid latest close price")

    high_52w = _safe_float(ind["High"].max()) or close
    low_52w = _safe_float(ind["Low"].min()) or close
    pct_from_high = ((close - high_52w) / high_52w) * 100.0  # <= 0

    def _period_return(bars_back: int) -> float | None:
        if len(ind) <= bars_back:
            return None
        base = _safe_float(ind["Close"].iloc[-(bars_back + 1)])
        if base is None or base <= 0:
            return None
        return ((close - base) / base) * 100.0

    ret_1d = ((close - prev_close) / prev_close * 100.0) if (prev_close and prev_close > 0) else 0.0
    ret_5d = _period_return(5)
    ret_1m = _period_return(21)
    ret_3m = _period_return(63)

    signals: list[str] = []
    breakdown: dict[str, float] = {}

    # 1. Moving Average Trend & Golden Cross (max 30 pts)
    ma_pts = 0.0
    if sma25 and close > sma25:
        ma_pts += 7.0
    if sma75 and close > sma75:
        ma_pts += 6.0
    if sma5 and sma25 and sma5 > sma25:
        ma_pts += 5.0
    if sma25 and sma75 and sma25 > sma75:
        ma_pts += 5.0

    sma75_10ago = _safe_float(ind["SMA75"].iloc[-11]) if len(ind) >= 11 else None
    if sma75 and sma75_10ago and sma75 > sma75_10ago:
        ma_pts += 4.0

    perfect_order = bool(
        sma5 and sma25 and sma75 and (close > sma5 > sma25 > sma75)
    )
    if perfect_order:
        ma_pts += 3.0
        signals.append("パーフェクトオーダー")

    gc_short = _detect_crossover(ind["SMA5"], ind["SMA25"], lookback=7)
    gc_mid = _detect_crossover(ind["SMA25"], ind["SMA75"], lookback=10)
    if gc_mid:
        ma_pts = min(30.0, ma_pts + 8.0)
        signals.append("ゴールデンクロス(25/75)")
    elif gc_short:
        ma_pts = min(30.0, ma_pts + 5.0)
        signals.append("短期GC(5/25)")

    ma_pts = min(30.0, ma_pts)
    breakdown["ma_trend"] = round(ma_pts, 1)

    # 2. MACD Momentum (max 25 pts)
    macd_pts = 0.0
    if macd is not None and macd_sig is not None:
        if macd > macd_sig:
            macd_pts += 10.0
        if macd > 0:
            macd_pts += 6.0
        if macd_hist is not None and prev_hist is not None:
            if macd_hist > 0 and macd_hist >= prev_hist:
                macd_pts += 5.0
            elif macd_hist > prev_hist:
                macd_pts += 3.0
        macd_cross = _detect_crossover(ind["MACD"], ind["MACD_Signal"], lookback=5)
        if macd_cross:
            macd_pts += 4.0
            signals.append("MACDゴールデンクロス")
        elif macd > macd_sig and macd > 0:
            signals.append("MACD強気")
    macd_pts = min(25.0, macd_pts)
    breakdown["macd"] = round(macd_pts, 1)

    # 3. 52-Week High Proximity / Breakout (max 25 pts)
    dist = abs(pct_from_high)
    if dist <= 1.5:
        high_pts = 25.0
        signals.append("52週高値更新圏")
    elif dist <= 4.0:
        high_pts = 21.0
        signals.append("高値圏推移")
    elif dist <= 8.0:
        high_pts = 16.0
    elif dist <= 14.0:
        high_pts = 10.0
    elif dist <= 22.0:
        high_pts = 5.0
    else:
        high_pts = 1.0
    breakdown["high_breakout"] = round(high_pts, 1)

    # 4. Volume & RSI Trend Health (max 20 pts)
    vol_ratio = (vol / vol_ma20) if (vol is not None and vol_ma20 and vol_ma20 > 0) else 1.0
    vol_pts = 0.0
    if vol_ratio >= 1.5 and ret_1d > 0:
        vol_pts = 10.0
        signals.append("出来高急増")
    elif vol_ratio >= 1.25 and ret_1d >= 0:
        vol_pts = 7.0
    elif vol_ratio >= 0.9:
        vol_pts = 4.0
    else:
        vol_pts = 2.0

    rsi_pts = 5.0
    if rsi14 is not None:
        if 52.0 <= rsi14 <= 68.0:
            rsi_pts = 10.0
        elif 45.0 <= rsi14 < 52.0 or 68.0 < rsi14 <= 74.0:
            rsi_pts = 7.0
        elif 35.0 <= rsi14 < 45.0:
            rsi_pts = 5.0
        elif rsi14 > 78.0:
            rsi_pts = 2.0
            signals.append("過熱注意(RSI高)")
        else:
            rsi_pts = 3.0
    breakdown["volume_rsi"] = round(vol_pts + rsi_pts, 1)

    tech_score = round(min(100.0, ma_pts + macd_pts + high_pts + vol_pts + rsi_pts), 1)

    # Risk & support metrics
    daily_returns = ind["Close"].astype(float).pct_change().dropna()
    vol_20d_raw = _safe_float(daily_returns.tail(20).std())
    volatility_20d = (vol_20d_raw * math.sqrt(252) * 100.0) if vol_20d_raw is not None else None
    if volatility_20d is None:
        risk_level = "中"
    elif volatility_20d < 22.0:
        risk_level = "低"
    elif volatility_20d < 38.0:
        risk_level = "中"
    else:
        risk_level = "高"

    support_20d = _safe_float(ind["Low"].tail(20).min())
    sma25_dev_pct = (((close - sma25) / sma25) * 100.0) if (sma25 and sma25 > 0) else None

    # Build compact chart series (last CHART_DAYS bars)
    chart_df = ind.tail(CHART_DAYS)
    chart_data = []
    for idx, row in chart_df.iterrows():
        date_str = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)[:10]
        chart_data.append(
            {
                "d": date_str,
                "o": _round_or_none(_safe_float(row["Open"]), 2),
                "h": _round_or_none(_safe_float(row["High"]), 2),
                "l": _round_or_none(_safe_float(row["Low"]), 2),
                "c": _round_or_none(_safe_float(row["Close"]), 2),
                "v": int(_safe_float(row["Volume"]) or 0),
                "s5": _round_or_none(_safe_float(row["SMA5"]), 2),
                "s25": _round_or_none(_safe_float(row["SMA25"]), 2),
                "s75": _round_or_none(_safe_float(row["SMA75"]), 2),
                "m": _round_or_none(_safe_float(row["MACD"]), 3),
                "ms": _round_or_none(_safe_float(row["MACD_Signal"]), 3),
                "mh": _round_or_none(_safe_float(row["MACD_Hist"]), 3),
            }
        )

    return {
        "technical_score": tech_score,
        "technical_breakdown": breakdown,
        "technical_signals": signals,
        "price": _round_or_none(close, 2),
        "ret_1d": _round_or_none(ret_1d, 2),
        "ret_5d": _round_or_none(ret_5d, 2),
        "ret_1m": _round_or_none(ret_1m, 2),
        "ret_3m": _round_or_none(ret_3m, 2),
        "sma5": _round_or_none(sma5, 2),
        "sma25": _round_or_none(sma25, 2),
        "sma75": _round_or_none(sma75, 2),
        "sma200": _round_or_none(sma200, 2),
        "sma25_dev_pct": _round_or_none(sma25_dev_pct, 2),
        "support_20d": _round_or_none(support_20d, 2),
        "volatility_20d": _round_or_none(volatility_20d, 1),
        "risk_level": risk_level,
        "macd": _round_or_none(macd, 3),
        "macd_signal": _round_or_none(macd_sig, 3),
        "macd_hist": _round_or_none(macd_hist, 3),
        "rsi14": _round_or_none(rsi14, 1),
        "vol_ratio": _round_or_none(vol_ratio, 2),
        "high_52w": _round_or_none(high_52w, 2),
        "low_52w": _round_or_none(low_52w, 2),
        "pct_from_high": _round_or_none(pct_from_high, 2),
        "last_date": chart_data[-1]["d"] if chart_data else None,
        "chart": chart_data,
    }


def _normalize_dividend_yield_pct(info: dict[str, Any]) -> float | None:
    """Return dividend yield in percentage points (e.g. 2.75 for 2.75%)."""
    raw = _safe_float(info.get("dividendYield"))
    if raw is None:
        raw = _safe_float(info.get("trailingAnnualDividendYield"))
        if raw is not None and raw <= 0.25:
            return raw * 100.0
    if raw is None:
        return None
    # yfinance 1.x returns dividendYield in percentage points (e.g., 2.76 = 2.76%).
    # Guard against older decimal form (e.g., 0.0276) vs genuinely tiny yield like 0.03%.
    trailing = _safe_float(info.get("trailingAnnualDividendYield"))
    if trailing is not None and trailing > 0:
        trailing_pct = trailing * 100.0 if trailing < 0.25 else trailing
        if raw < 0.2 and abs(raw * 100.0 - trailing_pct) < abs(raw - trailing_pct):
            return raw * 100.0
    return raw


def _select_clean_pe(
    trailing_pe: float | None, forward_pe: float | None
) -> float | None:
    """Prefer sane trailingPE; fallback to forwardPE only when plausible.

    Yahoo Finance occasionally reports unadjusted split values in forwardPE
    for TSE tickers (e.g. 1.2x or 1260x), while trailingPE stays accurate.
    """
    if trailing_pe is not None and 2.5 <= trailing_pe <= 300.0:
        return trailing_pe
    if forward_pe is not None and 4.0 <= forward_pe <= 200.0:
        return forward_pe
    return None


def score_fundamental(
    info: dict[str, Any], market: str, ticker: str = ""
) -> dict[str, Any]:
    """Evaluate valuation, dividend yield, growth, and profitability (0-100)."""
    trailing_pe = _safe_float(info.get("trailingPE"))
    forward_pe = _safe_float(info.get("forwardPE"))
    pe = _select_clean_pe(trailing_pe, forward_pe)
    raw_pbr = _safe_float(info.get("priceToBook"))
    # Guard against class-share mismatches (e.g. BRK-B reporting ~0.001 PBR)
    pbr = raw_pbr if (raw_pbr is not None and raw_pbr >= 0.1) else None
    div_yield = _normalize_dividend_yield_pct(info)
    if div_yield is None and market == "ETF":
        etf_y = _safe_float(info.get("yield"))
        if etf_y is not None:
            div_yield = etf_y * 100.0 if etf_y < 0.25 else etf_y
    rev_growth = _safe_float(info.get("revenueGrowth"))
    earn_growth = _safe_float(info.get("earningsGrowth"))
    roe = _safe_float(info.get("returnOnEquity"))
    market_cap = _safe_float(info.get("marketCap")) or _safe_float(info.get("totalAssets"))
    default_cur = "JPY" if (market == "JP" or ticker.endswith(".T")) else "USD"
    currency = info.get("currency") or default_cur

    rev_growth_pct = rev_growth * 100.0 if rev_growth is not None else None
    earn_growth_pct = earn_growth * 100.0 if earn_growth is not None else None
    roe_pct = roe * 100.0 if roe is not None else None

    signals: list[str] = []
    breakdown: dict[str, float] = {}
    earned = 0.0
    available = 0.0

    # 1. PER Valuation (max 25 pts)
    if pe is not None and pe > 0:
        available += 25.0
        if pe <= 12.0:
            pts = 25.0
            signals.append("割安PER")
        elif pe <= 16.0:
            pts = 22.0
            signals.append("割安PER")
        elif pe <= 22.0:
            pts = 18.0
        elif pe <= 30.0:
            pts = 13.0
        elif pe <= 45.0:
            pts = 7.0
        else:
            pts = 2.0
        earned += pts
        breakdown["per"] = round(pts, 1)
    else:
        breakdown["per"] = 0.0

    # 2. PBR Valuation (max 20 pts, market-calibrated)
    if pbr is not None and pbr > 0:
        available += 20.0
        if market == "JP":
            if pbr <= 1.0:
                pts = 20.0
                signals.append("PBR1倍割れ")
            elif pbr <= 1.5:
                pts = 16.0
                signals.append("低PBR")
            elif pbr <= 2.5:
                pts = 11.0
            elif pbr <= 4.5:
                pts = 6.0
            else:
                pts = 2.0
        else:
            if pbr <= 2.0:
                pts = 20.0
                signals.append("低PBR")
            elif pbr <= 4.5:
                pts = 15.0
            elif pbr <= 9.0:
                pts = 10.0
            elif pbr <= 18.0:
                pts = 6.0
            else:
                pts = 2.0
        earned += pts
        breakdown["pbr"] = round(pts, 1)
    else:
        breakdown["pbr"] = 0.0

    # 3. Dividend Yield (max 20 pts)
    available += 20.0
    if div_yield is not None and div_yield > 0:
        if div_yield >= 4.0:
            pts = 20.0
            signals.append("高配当")
        elif div_yield >= 3.0:
            pts = 16.0
            signals.append("高配当")
        elif div_yield >= 2.0:
            pts = 11.0
        elif div_yield >= 1.0:
            pts = 6.0
        else:
            pts = 2.0
    else:
        pts = 0.0
    earned += pts
    breakdown["dividend"] = round(pts, 1)

    # 4. Growth: Revenue & Earnings (max 20 pts)
    growth_pts = 0.0
    growth_avail = 0.0
    if rev_growth_pct is not None:
        growth_avail += 10.0
        if rev_growth_pct >= 20.0:
            growth_pts += 10.0
            signals.append("高売上成長")
        elif rev_growth_pct >= 10.0:
            growth_pts += 8.0
        elif rev_growth_pct >= 5.0:
            growth_pts += 5.0
        elif rev_growth_pct > 0.0:
            growth_pts += 2.5
    if earn_growth_pct is not None:
        growth_avail += 10.0
        if earn_growth_pct >= 25.0:
            growth_pts += 10.0
            signals.append("大幅増益")
        elif earn_growth_pct >= 12.0:
            growth_pts += 8.0
        elif earn_growth_pct >= 5.0:
            growth_pts += 5.0
        elif earn_growth_pct > 0.0:
            growth_pts += 2.5
    available += growth_avail
    earned += growth_pts
    breakdown["growth"] = round(growth_pts, 1)

    # 5. Profitability: ROE (max 15 pts)
    if roe_pct is not None:
        available += 15.0
        if roe_pct >= 20.0:
            pts = 15.0
            signals.append("高ROE")
        elif roe_pct >= 14.0:
            pts = 12.0
        elif roe_pct >= 9.0:
            pts = 8.0
        elif roe_pct >= 5.0:
            pts = 4.0
        else:
            pts = 1.0
        earned += pts
        breakdown["roe"] = round(pts, 1)
    else:
        breakdown["roe"] = 0.0

    if available >= 40.0:
        fund_score = round(min(100.0, (earned / available) * 100.0), 1)
    else:
        fund_score = 50.0

    return {
        "fundamental_score": fund_score,
        "fundamental_breakdown": breakdown,
        "fundamental_signals": signals,
        "per": _round_or_none(pe, 1),
        "trailing_pe": _round_or_none(trailing_pe, 1),
        "forward_pe": _round_or_none(forward_pe, 1),
        "pbr": _round_or_none(pbr, 2),
        "dividend_yield": _round_or_none(div_yield, 2),
        "revenue_growth": _round_or_none(rev_growth_pct, 1),
        "earnings_growth": _round_or_none(earn_growth_pct, 1),
        "roe": _round_or_none(roe_pct, 1),
        "market_cap": market_cap,
        "currency": currency,
    }


def build_summary_reason(
    tech: dict[str, Any], fund: dict[str, Any]
) -> str:
    """Generate a concise Japanese explanation for why a stock was scored."""
    parts: list[str] = []
    t_sigs = tech.get("technical_signals", [])
    f_sigs = fund.get("fundamental_signals", [])

    if "パーフェクトオーダー" in t_sigs:
        parts.append("移動平均線が強気配列")
    elif any("ゴールデンクロス" in s or "GC" in s for s in t_sigs):
        parts.append("移動平均線でゴールデンクロス発生")

    if "52週高値更新圏" in t_sigs:
        parts.append("52週高値圏を推移")
    elif "MACDゴールデンクロス" in t_sigs:
        parts.append("MACDが上抜け転換")
    elif "MACD強気" in t_sigs:
        parts.append("MACDプラス圏で上昇基調")

    if "割安PER" in f_sigs and ("PBR1倍割れ" in f_sigs or "低PBR" in f_sigs):
        parts.append("PER・PBRともに割安水準")
    elif "割安PER" in f_sigs:
        parts.append(f"PER {fund['per']}倍と割安感あり")
    elif "PBR1倍割れ" in f_sigs:
        parts.append(f"PBR {fund['pbr']}倍（1倍割れ）")

    if "高配当" in f_sigs and fund.get("dividend_yield") is not None:
        parts.append(f"配当利回り{fund['dividend_yield']}%")

    if "高売上成長" in f_sigs or "大幅増益" in f_sigs:
        parts.append("業績成長が力強い")
    elif "高ROE" in f_sigs and fund.get("roe") is not None:
        parts.append(f"高収益（ROE {fund['roe']}%）")

    if not parts:
        if tech["technical_score"] >= 60:
            parts.append("中期的な上昇トレンドを維持")
        elif fund["fundamental_score"] >= 60:
            parts.append("ファンダメンタル指標が底堅い")
        else:
            parts.append("トレンド転換・割安化の監視対象")

    return "。".join(parts[:3]) + "。"


def analyze_stock(
    meta: dict[str, str],
    df: pd.DataFrame,
    info: dict[str, Any],
    tech_weight: float = DEFAULT_TECH_WEIGHT,
    fund_weight: float = DEFAULT_FUND_WEIGHT,
) -> dict[str, Any]:
    """Run full technical + fundamental analysis for one stock."""
    tech = score_technical(df)
    fund = score_fundamental(info, meta["market"], ticker=meta["ticker"])
    total_score = round(
        tech["technical_score"] * tech_weight + fund["fundamental_score"] * fund_weight,
        1,
    )
    all_signals = tech["technical_signals"] + fund["fundamental_signals"]

    return {
        "ticker": meta["ticker"],
        "name": meta["name"],
        "short_name": info.get("shortName") or meta["name"],
        "market": meta["market"],
        "sector": meta["sector"],
        "total_score": total_score,
        "signals": all_signals,
        "reason": build_summary_reason(tech, fund),
        **tech,
        **fund,
    }
