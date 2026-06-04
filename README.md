# US Stock Screener Notify（美股 日出 / 日不落 通知）

每日美股收盤後：用 **TradingView screener**（MimivsJames 條件）篩出符合的美股，
再看每檔**最近兩日日 K**，判斷哪些是「日出」、哪些是「日不落」，推播到 **LINE**。

## 流程

```
TradingView scanner API ──(MimivsJames 條件)──▶ universe（~100+ 檔）
        │
        ▼
yfinance 抓每檔最近兩日 OHLC
        │
        ▼
detect_pattern(today, yesterday) ──▶ 只取「日出」+「日不落」
        │
        ▼
依近三月績效排序 ──▶ LINE push
```

## 型態定義

| 型態 | 條件 |
|---|---|
| ☀️ 日出 | 今高 > 昨高 **且** 今低 > 昨低 **且** 收盤 > 昨高 |
| 🌙 日不落 | 今高 < 昨高 **且** 今低 < 昨低 **但** 收盤 ≥ 昨低 |

（程式另支援「日不出 / 日落」，本通知只回報日出 + 日不落。）

## 篩選條件（MimivsJames）

定義於 `config/screen_mimivsjames.json`，對應 TradingView scanner filter：

- Price ≥ 15
- 市值 ≥ 20 億美元
- 近三月績效 > 20%
- 30 日均量 > 100 萬股
- 股價站上 MA20 / MA50 / MA150 / MA200（四線之上）
- 產業：Electronic Technology / Health Technology / Technology Services
- 僅主要上市（primary listing）

> 要改條件：直接編輯 `config/screen_mimivsjames.json` 的 `filter` 陣列即可
> （欄位名稱用 TradingView scanner 的 ID，如 `Perf.3M`、`SMA50`、`market_cap_basic`）。

## 本地執行

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# dry-run：只印訊息、不推 LINE
DRY_RUN=1 python scripts/notify_line.py

# 實際推播（需設好 LINE 環境變數）
export LINE_CHANNEL_ACCESS_TOKEN=xxx
export LINE_USER_ID=xxx
python scripts/notify_line.py

# 測試
pytest tests/
```

## 排程（GitHub Actions）

`.github/workflows/notify.yml`：
- `schedule`：平日 UTC 21:30 跑（美股收盤後）— 救命索備援
- `repository_dispatch` type `notify-us`：由 **cron-job.org** 觸發（避開 GitHub cron 3-4h 延遲）
- `workflow_dispatch`：手動觸發

需在 repo Secrets 設定：
- `LINE_CHANNEL_ACCESS_TOKEN`
- `LINE_USER_ID`

### cron-job.org 觸發設定

POST `https://api.github.com/repos/<owner>/<repo>/dispatches`
header `Authorization: Bearer <PAT>`、`Accept: application/vnd.github+json`
body `{"event_type":"notify-us"}`

## 環境變數

| 變數 | 說明 |
|---|---|
| `LINE_CHANNEL_ACCESS_TOKEN` | LINE Bot channel access token |
| `LINE_USER_ID` | 推播對象 user / group / room ID |
| `DRY_RUN` | `1` = 只印不推（本地驗證） |
| `TOP_N` | 每型態取前 N 名（預設 25） |

## 資料來源

- **篩選**：`scanner.tradingview.com/america/scan`（公開端點，免登入）
- **兩日 K**：Yahoo Finance（yfinance）
