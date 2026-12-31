"""Configuration and expanded curated universe for JP stocks, US stocks, and ETFs."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CACHE_INFO_PATH = DATA_DIR / "cache_info.json"
RESULTS_JSON_PATH = DATA_DIR / "latest_results.json"
RESULTS_CSV_PATH = DATA_DIR / "latest_results.csv"
CUSTOM_WATCHLIST_PATH = BASE_DIR / "watchlist.json"

# Cache TTL for fundamental `.info` data (seconds)
INFO_CACHE_TTL_SECONDS = 60 * 60 * 12  # 12 hours

# Default scoring weights
DEFAULT_TECH_WEIGHT = 0.5
DEFAULT_FUND_WEIGHT = 0.5

# Number of trading days to include in chart payloads (~6 months)
CHART_DAYS = 120

# Expanded high-liquidity universe (~120 tickers):
#   - 55 JP stocks (TSE Prime / Nikkei 225 core across all major sectors)
#   - 55 US stocks (S&P 500 / NASDAQ-100 core across all major sectors)
#   - 10 Major JP & US ETFs (Index, High-Dividend, Semiconductor, Gold, Bond)
STOCK_UNIVERSE = [
    # ==================== 日本株（東証プライム主要55銘柄） ====================
    # 自動車・輸送用機器
    {"ticker": "7203.T", "name": "トヨタ自動車", "market": "JP", "sector": "輸送用機器"},
    {"ticker": "7267.T", "name": "本田技研工業(ホンダ)", "market": "JP", "sector": "輸送用機器"},
    {"ticker": "6902.T", "name": "デンソー", "market": "JP", "sector": "輸送用機器"},
    {"ticker": "5108.T", "name": "ブリヂストン", "market": "JP", "sector": "ゴム・自動車"},
    # 半導体・電機・精密
    {"ticker": "6758.T", "name": "ソニーグループ", "market": "JP", "sector": "電気機器"},
    {"ticker": "8035.T", "name": "東京エレクトロン", "market": "JP", "sector": "半導体・電機"},
    {"ticker": "6857.T", "name": "アドバンテスト", "market": "JP", "sector": "半導体・電機"},
    {"ticker": "6146.T", "name": "ディスコ", "market": "JP", "sector": "半導体・電機"},
    {"ticker": "6920.T", "name": "レーザーテック", "market": "JP", "sector": "半導体・電機"},
    {"ticker": "6861.T", "name": "キーエンス", "market": "JP", "sector": "電気機器"},
    {"ticker": "6501.T", "name": "日立製作所", "market": "JP", "sector": "電気機器"},
    {"ticker": "6701.T", "name": "NEC", "market": "JP", "sector": "電気機器"},
    {"ticker": "6702.T", "name": "富士通", "market": "JP", "sector": "電気機器"},
    {"ticker": "6981.T", "name": "村田製作所", "market": "JP", "sector": "電子部品"},
    {"ticker": "6762.T", "name": "TDK", "market": "JP", "sector": "電子部品"},
    {"ticker": "6954.T", "name": "ファナック", "market": "JP", "sector": "ロボット・電機"},
    {"ticker": "6594.T", "name": "ニデック", "market": "JP", "sector": "電気機器"},
    {"ticker": "7741.T", "name": "HOYA", "market": "JP", "sector": "精密機器"},
    {"ticker": "4543.T", "name": "テルモ", "market": "JP", "sector": "精密・医療"},
    # 銀行・金融・保険
    {"ticker": "8306.T", "name": "三菱UFJ FG", "market": "JP", "sector": "銀行"},
    {"ticker": "8316.T", "name": "三井住友 FG", "market": "JP", "sector": "銀行"},
    {"ticker": "8411.T", "name": "みずほ FG", "market": "JP", "sector": "銀行"},
    {"ticker": "8766.T", "name": "東京海上HD", "market": "JP", "sector": "保険"},
    {"ticker": "8725.T", "name": "MS&AD", "market": "JP", "sector": "保険"},
    {"ticker": "8591.T", "name": "オリックス", "market": "JP", "sector": "その他金融"},
    # 総合商社
    {"ticker": "8058.T", "name": "三菱商事", "market": "JP", "sector": "商社"},
    {"ticker": "8001.T", "name": "伊藤忠商事", "market": "JP", "sector": "商社"},
    {"ticker": "8031.T", "name": "三井物産", "market": "JP", "sector": "商社"},
    {"ticker": "8002.T", "name": "丸紅", "market": "JP", "sector": "商社"},
    {"ticker": "8053.T", "name": "住友商事", "market": "JP", "sector": "商社"},
    # 情報・通信・ITサービス
    {"ticker": "9984.T", "name": "ソフトバンクグループ", "market": "JP", "sector": "情報・通信"},
    {"ticker": "9432.T", "name": "NTT", "market": "JP", "sector": "情報・通信"},
    {"ticker": "9433.T", "name": "KDDI", "market": "JP", "sector": "情報・通信"},
    {"ticker": "9434.T", "name": "ソフトバンク", "market": "JP", "sector": "情報・通信"},
    {"ticker": "6098.T", "name": "リクルートHD", "market": "JP", "sector": "サービス"},
    {"ticker": "4307.T", "name": "野村総合研究所(NRI)", "market": "JP", "sector": "ITサービス"},
    {"ticker": "4689.T", "name": "LINEヤフー", "market": "JP", "sector": "インターネット"},
    # 機械・防衛・素材・エネルギー
    {"ticker": "7011.T", "name": "三菱重工業", "market": "JP", "sector": "機械・防衛"},
    {"ticker": "7012.T", "name": "川崎重工業", "market": "JP", "sector": "機械・防衛"},
    {"ticker": "6367.T", "name": "ダイキン工業", "market": "JP", "sector": "機械"},
    {"ticker": "6301.T", "name": "小松製作所(コマツ)", "market": "JP", "sector": "機械"},
    {"ticker": "4063.T", "name": "信越化学工業", "market": "JP", "sector": "化学"},
    {"ticker": "5401.T", "name": "日本製鉄", "market": "JP", "sector": "鉄鋼"},
    {"ticker": "1605.T", "name": "INPEX", "market": "JP", "sector": "エネルギー"},
    {"ticker": "1925.T", "name": "大和ハウス工業", "market": "JP", "sector": "建設・住宅"},
    {"ticker": "8801.T", "name": "三井不動産", "market": "JP", "sector": "不動産"},
    # 医薬品・ヘルスケア
    {"ticker": "4519.T", "name": "中外製薬", "market": "JP", "sector": "医薬品"},
    {"ticker": "4568.T", "name": "第一三共", "market": "JP", "sector": "医薬品"},
    {"ticker": "4502.T", "name": "武田薬品工業", "market": "JP", "sector": "医薬品"},
    # 小売・消費・エンタメ・運輸
    {"ticker": "9983.T", "name": "ファーストリテイリング", "market": "JP", "sector": "小売"},
    {"ticker": "3382.T", "name": "セブン＆アイHD", "market": "JP", "sector": "小売"},
    {"ticker": "7974.T", "name": "任天堂", "market": "JP", "sector": "エンタメ・ゲーム"},
    {"ticker": "4661.T", "name": "オリエンタルランド", "market": "JP", "sector": "サービス"},
    {"ticker": "2914.T", "name": "JT", "market": "JP", "sector": "食料品"},
    {"ticker": "9101.T", "name": "日本郵船", "market": "JP", "sector": "海運"},
    # 日本の高配当・バリュー株（追加15銘柄）
    {"ticker": "9104.T", "name": "商船三井", "market": "JP", "sector": "海運・高配当"},
    {"ticker": "9107.T", "name": "川崎汽船", "market": "JP", "sector": "海運・高配当"},
    {"ticker": "1928.T", "name": "積水ハウス", "market": "JP", "sector": "建設・高配当"},
    {"ticker": "5020.T", "name": "ENEOS HD", "market": "JP", "sector": "エネルギー・高配当"},
    {"ticker": "8593.T", "name": "三菱HCキャピタル", "market": "JP", "sector": "リース・連続増配"},
    {"ticker": "6178.T", "name": "日本郵政", "market": "JP", "sector": "金融・高配当"},
    {"ticker": "7182.T", "name": "ゆうちょ銀行", "market": "JP", "sector": "銀行・高配当"},
    {"ticker": "8308.T", "name": "りそなHD", "market": "JP", "sector": "銀行・バリュー"},
    {"ticker": "4503.T", "name": "アステラス製薬", "market": "JP", "sector": "医薬品・高配当"},
    {"ticker": "5411.T", "name": "JFE HD", "market": "JP", "sector": "鉄鋼・高配当"},
    {"ticker": "7751.T", "name": "キヤノン", "market": "JP", "sector": "電機・高配当"},
    {"ticker": "8604.T", "name": "野村HD", "market": "JP", "sector": "証券・バリュー"},
    {"ticker": "8630.T", "name": "SOMPO HD", "market": "JP", "sector": "保険・バリュー"},
    {"ticker": "4188.T", "name": "三菱ケミカルG", "market": "JP", "sector": "化学・高配当"},
    {"ticker": "3003.T", "name": "ヒューリック", "market": "JP", "sector": "不動産・連続増配"},

    # ==================== 米国株（S&P500・NASDAQ主要70銘柄） ====================
    # 半導体・ハードウェア
    {"ticker": "NVDA", "name": "NVIDIA", "market": "US", "sector": "半導体"},
    {"ticker": "AVGO", "name": "Broadcom", "market": "US", "sector": "半導体"},
    {"ticker": "AMD", "name": "AMD", "market": "US", "sector": "半導体"},
    {"ticker": "TSM", "name": "TSMC", "market": "US", "sector": "半導体"},
    {"ticker": "ASML", "name": "ASML", "market": "US", "sector": "半導体製造装置"},
    {"ticker": "QCOM", "name": "Qualcomm", "market": "US", "sector": "半導体"},
    {"ticker": "TXN", "name": "Texas Instruments", "market": "US", "sector": "半導体"},
    {"ticker": "MU", "name": "Micron Technology", "market": "US", "sector": "半導体"},
    {"ticker": "AMAT", "name": "Applied Materials", "market": "US", "sector": "半導体製造装置"},
    # 巨大テック・AI・クラウド・ソフトウェア
    {"ticker": "AAPL", "name": "Apple", "market": "US", "sector": "テクノロジー"},
    {"ticker": "MSFT", "name": "Microsoft", "market": "US", "sector": "ソフトウェア"},
    {"ticker": "AMZN", "name": "Amazon", "market": "US", "sector": "EC・クラウド"},
    {"ticker": "GOOGL", "name": "Alphabet", "market": "US", "sector": "インターネット"},
    {"ticker": "META", "name": "Meta Platforms", "market": "US", "sector": "インターネット"},
    {"ticker": "PLTR", "name": "Palantir", "market": "US", "sector": "AI・ソフトウェア"},
    {"ticker": "CRM", "name": "Salesforce", "market": "US", "sector": "ソフトウェア"},
    {"ticker": "ORCL", "name": "Oracle", "market": "US", "sector": "クラウド・DB"},
    {"ticker": "NOW", "name": "ServiceNow", "market": "US", "sector": "ソフトウェア"},
    {"ticker": "ADBE", "name": "Adobe", "market": "US", "sector": "ソフトウェア"},
    {"ticker": "INTU", "name": "Intuit", "market": "US", "sector": "ソフトウェア"},
    {"ticker": "PANW", "name": "Palo Alto Networks", "market": "US", "sector": "サイバーセキュリティ"},
    {"ticker": "CRWD", "name": "CrowdStrike", "market": "US", "sector": "サイバーセキュリティ"},
    {"ticker": "IBM", "name": "IBM", "market": "US", "sector": "IT・クラウド"},
    {"ticker": "CSCO", "name": "Cisco Systems", "market": "US", "sector": "ネットワーク"},
    # EV・メディア・消費
    {"ticker": "TSLA", "name": "Tesla", "market": "US", "sector": "EV・自動車"},
    {"ticker": "NFLX", "name": "Netflix", "market": "US", "sector": "メディア"},
    {"ticker": "DIS", "name": "Walt Disney", "market": "US", "sector": "エンタメ"},
    {"ticker": "UBER", "name": "Uber Technologies", "market": "US", "sector": "モビリティ・IT"},
    # 金融・決済
    {"ticker": "JPM", "name": "JPMorgan Chase", "market": "US", "sector": "金融"},
    {"ticker": "V", "name": "Visa", "market": "US", "sector": "決済・金融"},
    {"ticker": "MA", "name": "Mastercard", "market": "US", "sector": "決済・金融"},
    {"ticker": "BRK-B", "name": "Berkshire Hathaway", "market": "US", "sector": "金融・持株"},
    {"ticker": "GS", "name": "Goldman Sachs", "market": "US", "sector": "投資銀行"},
    {"ticker": "BAC", "name": "Bank of America", "market": "US", "sector": "金融"},
    {"ticker": "BLK", "name": "BlackRock", "market": "US", "sector": "資産運用"},
    # ヘルスケア・医薬品
    {"ticker": "LLY", "name": "Eli Lilly", "market": "US", "sector": "医薬品"},
    {"ticker": "UNH", "name": "UnitedHealth", "market": "US", "sector": "ヘルスケア"},
    {"ticker": "JNJ", "name": "Johnson & Johnson", "market": "US", "sector": "ヘルスケア"},
    {"ticker": "ABBV", "name": "AbbVie", "market": "US", "sector": "医薬品"},
    {"ticker": "MRK", "name": "Merck", "market": "US", "sector": "医薬品"},
    {"ticker": "TMO", "name": "Thermo Fisher", "market": "US", "sector": "ライフサイエンス"},
    # 小売・生活必需品
    {"ticker": "COST", "name": "Costco", "market": "US", "sector": "小売"},
    {"ticker": "WMT", "name": "Walmart", "market": "US", "sector": "小売"},
    {"ticker": "HD", "name": "Home Depot", "market": "US", "sector": "小売"},
    {"ticker": "MCD", "name": "McDonald's", "market": "US", "sector": "外食"},
    {"ticker": "PG", "name": "Procter & Gamble", "market": "US", "sector": "生活必需品"},
    {"ticker": "KO", "name": "Coca-Cola", "market": "US", "sector": "生活必需品"},
    {"ticker": "PEP", "name": "PepsiCo", "market": "US", "sector": "生活必需品"},
    # エネルギー・資本財・防衛・公益
    {"ticker": "XOM", "name": "Exxon Mobil", "market": "US", "sector": "エネルギー"},
    {"ticker": "CVX", "name": "Chevron", "market": "US", "sector": "エネルギー"},
    {"ticker": "CAT", "name": "Caterpillar", "market": "US", "sector": "資本財・機械"},
    {"ticker": "GE", "name": "GE Aerospace", "market": "US", "sector": "航空宇宙・防衛"},
    {"ticker": "LMT", "name": "Lockheed Martin", "market": "US", "sector": "航空宇宙・防衛"},
    {"ticker": "LIN", "name": "Linde", "market": "US", "sector": "素材・産業ガス"},
    {"ticker": "NEE", "name": "NextEra Energy", "market": "US", "sector": "公益・再エネ"},
    # 米国のAI・高成長グロース株（追加15銘柄）
    {"ticker": "ARM", "name": "Arm Holdings", "market": "US", "sector": "AI半導体・グロース"},
    {"ticker": "APP", "name": "AppLovin", "market": "US", "sector": "AI広告・グロース"},
    {"ticker": "SNOW", "name": "Snowflake", "market": "US", "sector": "AIクラウド・グロース"},
    {"ticker": "DDOG", "name": "Datadog", "market": "US", "sector": "クラウド監視・グロース"},
    {"ticker": "NET", "name": "Cloudflare", "market": "US", "sector": "クラウド・セキュリティ"},
    {"ticker": "SOFI", "name": "SoFi Technologies", "market": "US", "sector": "フィンテック・グロース"},
    {"ticker": "RKLB", "name": "Rocket Lab", "market": "US", "sector": "宇宙・防衛グロース"},
    {"ticker": "SMCI", "name": "Super Micro Computer", "market": "US", "sector": "AIサーバー・グロース"},
    {"ticker": "MRVL", "name": "Marvell Technology", "market": "US", "sector": "AI半導体・グロース"},
    {"ticker": "VRT", "name": "Vertiv Holdings", "market": "US", "sector": "AIデータセンター"},
    {"ticker": "COIN", "name": "Coinbase Global", "market": "US", "sector": "フィンテック・暗号資産"},
    {"ticker": "HOOD", "name": "Robinhood Markets", "market": "US", "sector": "フィンテック・グロース"},
    {"ticker": "SHOP", "name": "Shopify", "market": "US", "sector": "EC・グロース"},
    {"ticker": "ANET", "name": "Arista Networks", "market": "US", "sector": "AIネットワーク・グロース"},
    {"ticker": "MDB", "name": "MongoDB", "market": "US", "sector": "クラウドDB・グロース"},

    # ==================== 主要ETF（日米10銘柄） ====================
    {"ticker": "1306.T", "name": "NEXT FUNDS TOPIX連動ETF", "market": "ETF", "sector": "日本株指数ETF"},
    {"ticker": "1321.T", "name": "NEXT FUNDS 日経225連動ETF", "market": "ETF", "sector": "日本株指数ETF"},
    {"ticker": "1489.T", "name": "日経平均高配当株50 ETF", "market": "ETF", "sector": "日本高配当ETF"},
    {"ticker": "SPY", "name": "SPDR S&P500 ETF", "market": "ETF", "sector": "米国株指数ETF"},
    {"ticker": "QQQ", "name": "Invesco QQQ (NASDAQ100)", "market": "ETF", "sector": "米国テックETF"},
    {"ticker": "VYM", "name": "Vanguard 米国高配当ETF", "market": "ETF", "sector": "米国高配当ETF"},
    {"ticker": "SOXX", "name": "iShares 半導体ETF", "market": "ETF", "sector": "セクターETF"},
    {"ticker": "VT", "name": "Vanguard 全世界株式ETF", "market": "ETF", "sector": "全世界株ETF"},
    {"ticker": "GLD", "name": "SPDR ゴールド・シェア(金)", "market": "ETF", "sector": "コモディティETF"},
    {"ticker": "TLT", "name": "iShares 米国20年超国債ETF", "market": "ETF", "sector": "債券ETF"},
]
