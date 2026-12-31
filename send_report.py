#!/usr/bin/env python3
"""Generate a formatted HTML weekly stock report and deliver via Gmail CLI or SMTP."""

from __future__ import annotations

import argparse
import html
import json
import os
import smtplib
import subprocess
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from config import DATA_DIR, RESULTS_JSON_PATH

DEFAULT_REPORT_PATH = DATA_DIR / "latest_report.html"
JST = timezone(timedelta(hours=9))


def _fmt_price(price: float | None, currency: str) -> str:
    if price is None:
        return "-"
    if currency == "JPY":
        return f"&yen;{round(price):,}"
    return f"${price:,.2f}"


def _fmt_opt(val: float | None, digits: int = 1, suffix: str = "") -> str:
    if val is None:
        return "-"
    return f"{val:.{digits}f}{suffix}"


def _build_section_table(title: str, stocks: list[dict], top_n: int) -> str:
    rows = []
    for idx, s in enumerate(stocks[:top_n], 1):
        d1 = s.get("ret_1m")
        d1_str = f"{d1:+.1f}%" if d1 is not None else "-"
        d1_color = "#0f7a5a" if (d1 or 0) >= 0 else "#c03939"
        risk = s.get("risk_level", "中")
        risk_color = "#0f7a5a" if risk == "低" else "#c03939" if risk == "高" else "#4b5563"
        sigs = " / ".join(s.get("signals", [])[:3]) or "-"
        rows.append(
            f"""
            <tr>
              <td style="padding:8px 10px;border-bottom:1px solid #e5e7eb;text-align:right;font-family:monospace;">{idx}</td>
              <td style="padding:8px 10px;border-bottom:1px solid #e5e7eb;">
                <strong>{html.escape(s['name'])}</strong><br/>
                <span style="font-size:11px;color:#6b7280;">{html.escape(s['ticker'])} · {html.escape(s['sector'])}</span>
              </td>
              <td style="padding:8px 10px;border-bottom:1px solid #e5e7eb;text-align:right;font-family:monospace;">
                {_fmt_price(s.get('price'), s.get('currency', 'USD'))}<br/>
                <span style="font-size:11px;color:{d1_color};">1ヶ月 {d1_str}</span>
              </td>
              <td style="padding:8px 10px;border-bottom:1px solid #e5e7eb;text-align:right;font-family:monospace;font-weight:700;color:#0f7a5a;">{s['total_score']:.1f}</td>
              <td style="padding:8px 10px;border-bottom:1px solid #e5e7eb;text-align:right;font-family:monospace;">{s['technical_score']:.0f} / {s['fundamental_score']:.0f}</td>
              <td style="padding:8px 10px;border-bottom:1px solid #e5e7eb;text-align:right;font-family:monospace;">{_fmt_opt(s.get('per'), 1)} / {_fmt_opt(s.get('dividend_yield'), 2, '%')}</td>
              <td style="padding:8px 10px;border-bottom:1px solid #e5e7eb;text-align:center;font-weight:600;color:{risk_color};">{html.escape(risk)}</td>
              <td style="padding:8px 10px;border-bottom:1px solid #e5e7eb;font-size:12px;color:#374151;">{html.escape(sigs)}</td>
            </tr>
            """
        )

    return f"""
    <h2 style="font-size:15px;margin:22px 0 8px;color:#111827;border-left:3px solid #1a4d8f;padding-left:8px;">{html.escape(title)}</h2>
    <table style="width:100%;border-collapse:collapse;font-size:13px;background:#ffffff;border:1px solid #e5e7eb;">
      <thead>
        <tr style="background:#f3f4f6;color:#4b5563;font-size:12px;">
          <th style="padding:8px 10px;border-bottom:1px solid #d1d5db;text-align:right;">#</th>
          <th style="padding:8px 10px;border-bottom:1px solid #d1d5db;text-align:left;">銘柄</th>
          <th style="padding:8px 10px;border-bottom:1px solid #d1d5db;text-align:right;">株価 / 1ヶ月</th>
          <th style="padding:8px 10px;border-bottom:1px solid #d1d5db;text-align:right;">総合</th>
          <th style="padding:8px 10px;border-bottom:1px solid #d1d5db;text-align:right;">Tech / Fund</th>
          <th style="padding:8px 10px;border-bottom:1px solid #d1d5db;text-align:right;">PER / 配当</th>
          <th style="padding:8px 10px;border-bottom:1px solid #d1d5db;text-align:center;">リスク</th>
          <th style="padding:8px 10px;border-bottom:1px solid #d1d5db;text-align:left;">主なシグナル</th>
        </tr>
      </thead>
      <tbody>{''.join(rows)}</tbody>
    </table>
    """


def build_html_report(
    payload: dict, top_n: int = 5, dashboard_url: str = ""
) -> str:
    stocks = payload.get("stocks", [])
    jp = [s for s in stocks if s["market"] == "JP"]
    us = [s for s in stocks if s["market"] == "US"]
    etf = [s for s in stocks if s["market"] == "ETF"]
    low_risk_top = [s for s in stocks if s.get("risk_level") == "低" and s["total_score"] >= 65.0]
    updated_jst = datetime.now(JST).strftime("%Y-%m-%d %H:%M JST")

    dash_btn = ""
    if dashboard_url:
        safe_url = html.escape(dashboard_url)
        dash_btn = (
            f'<p style="margin:12px 0 18px;">'
            f'<a href="{safe_url}" style="display:inline-block;padding:10px 18px;'
            f'background:#1a4d8f;color:#ffffff;text-decoration:none;border-radius:6px;'
            f'font-size:13px;font-weight:600;">インタラクティブWebダッシュボードを開く</a></p>'
        )

    sections = []
    if jp:
        sections.append(_build_section_table(f"日本株 総合高評価 Top {min(top_n, len(jp))}", jp, top_n))
    if us:
        sections.append(_build_section_table(f"米国株 総合高評価 Top {min(top_n, len(us))}", us, top_n))
    if low_risk_top:
        sections.append(
            _build_section_table(
                f"中長期・低リスク高評価ピックアップ Top {min(5, len(low_risk_top))}",
                low_risk_top,
                5,
            )
        )
    if etf:
        sections.append(_build_section_table(f"主要ETF トレンド Top {min(5, len(etf))}", etf, 5))

    return f"""<!DOCTYPE html>
<html lang="ja">
<body style="font-family:-apple-system,BlinkMacSystemFont,'Hiragino Sans','Noto Sans JP',sans-serif;color:#111827;background:#f9fafb;padding:20px;margin:0;">
  <div style="max-width:900px;margin:0 auto;background:#ffffff;border:1px solid #e5e7eb;border-radius:10px;padding:22px;">
    <h1 style="font-size:18px;margin:0 0 4px;color:#111827;">Stock Screener 週次ピックアップレポート</h1>
    <p style="font-size:12px;color:#6b7280;margin:0 0 10px;">分析対象: {len(stocks)}銘柄（日本株 {len(jp)} / 米国株 {len(us)} / ETF {len(etf)}）｜更新: {updated_jst}</p>
    {dash_btn}
    {''.join(sections)}
    <p style="font-size:11px;color:#6b7280;margin-top:20px;line-height:1.5;">
      ※ 本レポートは Yahoo Finance (yfinance) の公開市場データに基づく自動スクリーニング結果であり、特定銘柄の売買を推奨・保証するものではありません。投資判断はご自身の責任で行ってください。
    </p>
  </div>
</body>
</html>"""


def send_via_smtp(to_addr: str, subject: str, html_body: str) -> None:
    """Send HTML email via Gmail SMTP using environment variables (for GitHub Actions)."""
    gmail_user = os.environ.get("GMAIL_USER", "").strip()
    gmail_pass = os.environ.get("GMAIL_APP_PASSWORD", "").strip()
    if not gmail_user or not gmail_pass:
        raise RuntimeError(
            "GMAIL_USER and GMAIL_APP_PASSWORD environment variables are required for --smtp."
        )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = gmail_user
    msg["To"] = to_addr
    msg.attach(
        MIMEText(
            "Stock Screener 週次ピックアップレポートです。HTMLメール対応クライアントでご覧ください。",
            "plain",
            "utf-8",
        )
    )
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
        smtp.login(gmail_user, gmail_pass)
        smtp.sendmail(gmail_user, [to_addr], msg.as_string())


def main() -> None:
    parser = argparse.ArgumentParser(description="Build and optionally draft/send weekly stock report.")
    parser.add_argument("--to", default=os.environ.get("REPORT_TO", ""), help="Recipient email address")
    parser.add_argument("--top", type=int, default=5, help="Top N stocks per market")
    parser.add_argument("--dashboard-url", default=os.environ.get("DASHBOARD_URL", ""), help="Optional live dashboard URL")
    parser.add_argument("--output", type=Path, default=DEFAULT_REPORT_PATH, help="HTML report output path")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Only write HTML file (default)")
    mode.add_argument("--draft", action="store_true", help="Save as Gmail draft via gmail CLI")
    mode.add_argument("--send", action="store_true", help="Send email immediately via gmail CLI")
    mode.add_argument("--smtp", action="store_true", help="Send email via Gmail SMTP (GitHub Actions / cron)")
    args = parser.parse_args()

    payload = json.loads(RESULTS_JSON_PATH.read_text(encoding="utf-8"))
    report_html = build_html_report(payload, top_n=args.top, dashboard_url=args.dashboard_url)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report_html, encoding="utf-8")

    date_tag = datetime.now(JST).strftime("%Y-%m-%d")
    subject = f"[Stock Screener] 週次ピックアップレポート ({date_tag})"

    if args.draft or args.send or args.smtp:
        if not args.to:
            raise SystemExit("Recipient --to or REPORT_TO environment variable is required.")

    if args.draft:
        cmd = [
            "gmail", "mutate", "create-draft",
            "--to", args.to,
            "--subject", subject,
            "--body-file", str(args.output),
            "--html",
        ]
        subprocess.run(cmd, check=True)
        print(f"Created Gmail draft to {args.to}")
    elif args.send:
        cmd = [
            "gmail", "mutate", "send",
            "--to", args.to,
            "--subject", subject,
            "--body-file", str(args.output),
            "--html",
        ]
        subprocess.run(cmd, check=True)
        print(f"Sent Gmail report to {args.to}")
    elif args.smtp:
        send_via_smtp(args.to, subject, report_html)
        print(f"Sent SMTP report to {args.to}")
    else:
        print(f"Dry-run complete: saved HTML report to {args.output} ({len(report_html)} bytes)")


if __name__ == "__main__":
    main()
