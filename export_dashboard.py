#!/usr/bin/env python3
"""Inject the latest crawled JSON dataset into a self-contained HTML dashboard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from config import RESULTS_JSON_PATH


def build_compact_payload(results_path: Path, chart_days: int = 65) -> dict:
    data = json.loads(results_path.read_text(encoding="utf-8"))
    compact_stocks = []
    for s in data.get("stocks", []):
        ch = [
            [
                b["d"][2:],
                b["o"],
                b["h"],
                b["l"],
                b["c"],
                b["s5"],
                b["s25"],
                b["s75"],
                b["m"],
                b["ms"],
                b["mh"],
            ]
            for b in s.get("chart", [])[-chart_days:]
        ]
        compact_stocks.append(
            {
                "r": s["rank"],
                "t": s["ticker"],
                "n": s["name"],
                "m": s["market"],
                "sec": s["sector"],
                "p": s["price"],
                "cur": s["currency"],
                "d1": s["ret_1d"],
                "m1": s["ret_1m"],
                "m3": s["ret_3m"],
                "ts": s["technical_score"],
                "fs": s["fundamental_score"],
                "tot": s["total_score"],
                "tb": s["technical_breakdown"],
                "fb": s["fundamental_breakdown"],
                "tsig": s["technical_signals"],
                "fsig": s["fundamental_signals"],
                "per": s["per"],
                "pbr": s["pbr"],
                "div": s["dividend_yield"],
                "rg": s["revenue_growth"],
                "eg": s["earnings_growth"],
                "roe": s["roe"],
                "rsi": s["rsi14"],
                "hi": s["pct_from_high"],
                "vr": s["vol_ratio"],
                "vol": s.get("volatility_20d"),
                "risk": s.get("risk_level", "中"),
                "dev25": s.get("sma25_dev_pct"),
                "sup20": s.get("support_20d"),
                "mc": s["market_cap"],
                "rsn": s["reason"],
                "ch": ch,
            }
        )
    return {"at": data.get("generated_at", ""), "stocks": compact_stocks}


def inject_data(template_html: Path, output_html: Path, results_path: Path) -> None:
    html = template_html.read_text(encoding="utf-8")
    payload = build_compact_payload(results_path)
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    # Escape closing script tags defensively
    serialized = serialized.replace("</", "<\\/")

    prefix = "window.__SCREENER_DATA__ = "
    start = html.find(prefix)
    if start == -1:
        raise ValueError(f"Marker {prefix!r} not found in {template_html}")
    line_end = html.find("\n", start)
    if line_end == -1:
        line_end = len(html)

    updated = html[:start] + prefix + serialized + ";" + html[line_end:]
    count = len(payload["stocks"])
    updated = updated.replace("120銘柄", f"{count}銘柄")
    output_html.write_text(updated, encoding="utf-8")
    print(f"Exported standalone HTML ({len(updated) // 1024} KB, {count} tickers) -> {output_html}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build self-contained HTML dashboard snapshot.")
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--results", type=Path, default=RESULTS_JSON_PATH)
    args = parser.parse_args()
    inject_data(args.template, args.output, args.results)


if __name__ == "__main__":
    main()
