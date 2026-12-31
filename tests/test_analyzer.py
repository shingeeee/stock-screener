"""Unit tests for technical and fundamental scoring logic."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analyzer import analyze_stock, score_fundamental, score_technical


def _make_trend_df(direction: str = "up", days: int = 160) -> pd.DataFrame:
    dates = pd.bdate_range("2026-01-01", periods=days)
    if direction == "up":
        close = np.linspace(1000.0, 1450.0, days) + np.sin(np.linspace(0, 18, days)) * 22
    else:
        close = np.linspace(1450.0, 1000.0, days) + np.sin(np.linspace(0, 18, days)) * 22

    high = close * 1.012
    low = close * 0.988
    open_ = np.roll(close, 1)
    open_[0] = close[0]
    volume = np.full(days, 1_000_000.0)
    if direction == "up":
        volume[-1] = 2_000_000.0

    return pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
        index=dates,
    )


def test_uptrend_scores_higher_than_downtrend() -> None:
    up = score_technical(_make_trend_df("up"))
    down = score_technical(_make_trend_df("down"))
    assert up["technical_score"] >= 65.0, f"Unexpected up score: {up['technical_score']}"
    assert down["technical_score"] <= 35.0, f"Unexpected down score: {down['technical_score']}"
    assert up["technical_score"] > down["technical_score"] + 35.0
    assert "パーフェクトオーダー" in up["technical_signals"]
    assert len(up["chart"]) == 120


def test_fundamental_jp_value_high_div_scores_high() -> None:
    info = {
        "trailingPE": 10.5,
        "forwardPE": 10.2,
        "priceToBook": 0.92,
        "dividendYield": 4.25,
        "revenueGrowth": 0.12,
        "earningsGrowth": 0.18,
        "returnOnEquity": 0.15,
        "currency": "JPY",
    }
    res = score_fundamental(info, "JP")
    assert res["fundamental_score"] >= 85.0
    assert "割安PER" in res["fundamental_signals"]
    assert "PBR1倍割れ" in res["fundamental_signals"]
    assert "高配当" in res["fundamental_signals"]
    assert res["dividend_yield"] == 4.25


def test_analyze_stock_combines_scores() -> None:
    meta = {"ticker": "7203.T", "name": "トヨタ自動車", "market": "JP", "sector": "輸送用機器"}
    df = _make_trend_df("up")
    info = {
        "shortName": "TOYOTA MOTOR CORP",
        "forwardPE": 11.0,
        "priceToBook": 1.1,
        "dividendYield": 3.1,
        "revenueGrowth": 0.08,
        "earningsGrowth": 0.10,
        "returnOnEquity": 0.12,
    }
    out = analyze_stock(meta, df, info)
    expected = round(out["technical_score"] * 0.5 + out["fundamental_score"] * 0.5, 1)
    assert out["total_score"] == expected
    assert out["reason"].endswith("。")
    assert out["ticker"] == "7203.T"


def test_sanitizes_corrupted_pe_and_pbr() -> None:
    info = {
        "trailingPE": 15.6,
        "forwardPE": 1261.8,
        "priceToBook": 0.0011,
        "dividendYield": 2.5,
    }
    res = score_fundamental(info, "US")
    assert res["per"] == 15.6
    assert res["pbr"] is None


def test_risk_metrics_and_etf_support() -> None:
    tech = score_technical(_make_trend_df("up"))
    assert tech["volatility_20d"] is not None and tech["volatility_20d"] > 0
    assert tech["risk_level"] in ("低", "中", "高")
    assert tech["support_20d"] is not None
    assert tech["sma25_dev_pct"] is not None

    etf = score_fundamental({"yield": 0.032, "totalAssets": 5e11}, "ETF", ticker="1489.T")
    assert etf["currency"] == "JPY"
    assert etf["dividend_yield"] == 3.2


if __name__ == "__main__":
    test_uptrend_scores_higher_than_downtrend()
    test_fundamental_jp_value_high_div_scores_high()
    test_analyze_stock_combines_scores()
    test_sanitizes_corrupted_pe_and_pbr()
    test_risk_metrics_and_etf_support()
    print("All analyzer unit tests passed!")
