"""yfinance daily OHLC — 美股最近兩個交易日 K 棒（移植自 twstock-pattern-screener）。

設計：
- universe（symbol + name + exchange）由 TradingView scanner 提供；yfinance 只負責抓 OHLC
- 美股 ticker 原生支援，不需後綴；類股代號 BRK.B → yfinance 用 BRK-B
- 批次抓 last 5 days、取每檔最後兩筆 → today + yesterday
- 收盤後跑 → Yahoo 最後一根日 K 已是當日結算值
- Yahoo 沒給成交金額，用 close × volume 估算
"""
from __future__ import annotations

import logging
import time
from datetime import date
from typing import Optional

import pandas as pd

from ..models import StockBar

log = logging.getLogger(__name__)

BATCH_SIZE = 100  # yfinance 批次大小（太大會被 Yahoo rate limit）


def to_yf_ticker(symbol: str) -> str:
    """scanner symbol → yfinance ticker。BRK.B → BRK-B；其餘原樣。"""
    return symbol.replace(".", "-").strip().upper()


def _row_to_bar(
    symbol: str,
    name: str,
    exchange: str,
    row: pd.Series,
) -> Optional[StockBar]:
    """單列 yfinance 結果 → StockBar。NaN / 異常價格 → None。"""
    try:
        o = float(row["Open"])
        h = float(row["High"])
        lo = float(row["Low"])
        c = float(row["Close"])
        v = float(row["Volume"])
    except (KeyError, ValueError, TypeError):
        return None
    if pd.isna(o) or pd.isna(h) or pd.isna(lo) or pd.isna(c):
        return None
    if c <= 0 or o <= 0:
        return None
    if pd.isna(v):
        v = 0.0
    return StockBar(
        symbol=symbol,
        name=name,
        exchange=exchange,
        open=o,
        high=h,
        low=lo,
        close=c,
        volume_shares=int(v),
        turnover=v * c,  # Yahoo 沒給成交金額，用 close × volume 估算
    )


def fetch_yf_two_days(
    universe: list[dict],
) -> tuple[dict[str, StockBar], dict[str, StockBar], Optional[date], Optional[date]]:
    """批次用 yfinance 抓 universe 最近兩個交易日的 OHLC。

    Args:
        universe: scanner 回傳清單，每筆需含 symbol / name / exchange

    Returns:
        (today_bars, yesterday_bars, today_date, yesterday_date)
        bars 以 scanner symbol 為 key（非 yfinance ticker）
        today/yesterday_date 取所有股票最後兩交易日的眾數
    """
    import yfinance as yf  # 延遲 import，讓 unit test 不依賴 yfinance

    # yfinance ticker ↔ scanner symbol 對應
    ticker_to_meta: dict[str, dict] = {}
    for item in universe:
        sym = item["symbol"]
        ticker_to_meta[to_yf_ticker(sym)] = item

    all_tickers = list(ticker_to_meta.keys())
    today_bars: dict[str, StockBar] = {}
    yesterday_bars: dict[str, StockBar] = {}
    today_dates: list[pd.Timestamp] = []
    yest_dates: list[pd.Timestamp] = []

    for i in range(0, len(all_tickers), BATCH_SIZE):
        batch = all_tickers[i : i + BATCH_SIZE]
        try:
            df = yf.download(
                tickers=batch,
                period="5d",
                interval="1d",
                group_by="ticker",
                progress=False,
                auto_adjust=False,
                threads=True,
            )
        except Exception as e:
            log.warning("yf.download batch %s failed: %s", i, e)
            time.sleep(1.0)
            continue

        if df.empty:
            continue

        for ticker in batch:
            meta = ticker_to_meta[ticker]
            symbol = meta["symbol"]
            name = meta.get("name", "")
            exchange = meta.get("exchange", "")
            try:
                # group_by='ticker' → 多 index (ticker, OHLCV)；單檔時 df 是平的
                if len(batch) == 1:
                    sub = df
                else:
                    if ticker not in df.columns.get_level_values(0):
                        continue
                    sub = df[ticker]
            except Exception:
                continue

            # yfinance 偶爾對部分失敗 / 下市 ticker 回不完整欄位（缺 Close），
            # 或 sub 退化成 Series；沒有 Close 欄就跳過該檔，不要讓整場 crash。
            if not isinstance(sub, pd.DataFrame) or "Close" not in sub.columns:
                continue
            sub = sub.dropna(subset=["Close"])
            if len(sub) < 2:
                continue

            today_row = sub.iloc[-1]
            yest_row = sub.iloc[-2]
            today_dates.append(sub.index[-1])
            yest_dates.append(sub.index[-2])

            t_bar = _row_to_bar(symbol, name, exchange, today_row)
            y_bar = _row_to_bar(symbol, name, exchange, yest_row)
            if t_bar is not None:
                today_bars[symbol] = t_bar
            if y_bar is not None:
                yesterday_bars[symbol] = y_bar

    def _mode_date(dates: list[pd.Timestamp]) -> Optional[date]:
        if not dates:
            return None
        ts = pd.Series(dates).mode().iloc[0]
        return ts.date()

    return today_bars, yesterday_bars, _mode_date(today_dates), _mode_date(yest_dates)
