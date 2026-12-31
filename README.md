# Stock Screener（日米株・ETF チャート＆ファンダメンタル自動分析システム）

日本株（東証プライム主要・高配当70銘柄）、米国株（S&P500・NASDAQ・AIグロース70銘柄）、および日米主要ETF（10銘柄）の**計150銘柄**を `yfinance` で自動取得し、**トレンド系テクニカル**と**ファンダメンタルズ**の掛け合わせで銘柄をスコア化・ピックアップする仕組みです。

## 主な機能

- **データ自動クローリング (`crawler.py`)**
  - `yfinance` により1年分の日足OHLCVをバッチ取得（欠損時は個別リトライ）し、財務・配当指標を12時間ローカルキャッシュ付きで収集します。
- **テクニカル＋ファンダメンタルズ＋リスク分析 (`analyzer.py`)**
  - **テクニカル（100点満点）**: 移動平均線配列（SMA5/25/75・パーフェクトオーダー・ゴールデンクロス）、MACDモメンタム、52週高値圏、出来高＆RSI(14)バランス
  - **ファンダメンタルズ（100点満点）**: 割安PER（異常値クレンジング込み）、市場別PBR、配当利回り、売上・利益成長率、ROE
  - **リスク・エントリー目安**: 年率20日ボラティリティ（リスク水準：低/中/高）、25日移動平均線乖離率、直近20日サポートライン
- **Webダッシュボード (`server.py` + `web/` / `export_dashboard.py`)**
  - 市場タブ（すべて / 日本株 / 米国株 / ETF）、シグナル絞り込み、検索、ソート
  - テクニカル：ファンダメンタル比率スライダーでリアルタイムに順位を再計算
  - ローソク足＋SMA5/25/75＋MACDのインタラクティブチャート、CSV出力、再クローリング対応
- **Gmailレポート生成 (`send_report.py`)**
  - 最新のピックアップ上位銘柄を整形済みHTMLメールとして出力（`--dry-run` プレビュー / `--draft` 下書き作成 / `--send` 送信）

## クイックスタート

```bash
# 1. 仮想環境と依存ライブラリを準備
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2. 全120銘柄をクローリングして上位銘柄を表示
.venv/bin/python run_screener.py --market ALL --top 25

# 3. 銘柄を追加・削除して監視リストをカスタマイズ（watchlist.json に保存）
.venv/bin/python run_screener.py --add-ticker 9104.T 商船三井 JP
.venv/bin/python run_screener.py --remove-ticker 9104.T

# 4. GmailレポートHTMLを生成（下書き作成は --draft、送信は --send）
.venv/bin/python send_report.py --dry-run

# 5. Webダッシュボードを起動
.venv/bin/python server.py --port 8080
```

## テスト実行

```bash
.venv/bin/python tests/test_analyzer.py
```

> **免責事項**: 本ツールは公開市場データの分析・スクリーニング支援を目的としており、特定の投資判断や利益を保証するものではありません。
