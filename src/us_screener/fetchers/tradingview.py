"""TradingView scanner — 用 MimivsJames 條件篩美股 universe。

公開端點 scanner.tradingview.com/{market}/scan，POST filter JSON 即回符合清單。
（screener-storage 端點需登入 token，不用它。）

回傳的 symbol 形如 "NASDAQ:NVDA"，d 陣列順序對應 columns。
"""
from __future__ import annotations

import logging
from typing import Optional

import requests

from ..config import load_screen

log = logging.getLogger(__name__)

SCAN_URL = "https://scanner.tradingview.com/{market}/scan"
# 實測必要：不帶 UA 會被擋
HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept": "application/json",
}


def scan(screen_cfg: Optional[dict] = None, timeout: int = 30) -> list[dict]:
    """執行篩選，回傳 universe。

    每筆：{symbol, exchange, name, sector, perf_3m, close, high, low, avg_vol}
    （依 config columns 解析；缺欄位則為 None）
    """
    cfg = screen_cfg or load_screen()
    market = cfg.get("market", "america")
    columns: list[str] = cfg["columns"]

    body = {
        "filter": cfg["filter"],
        "options": {"lang": "en"},
        "columns": columns,
        "sort": cfg.get("sort", {"sortBy": "market_cap_basic", "sortOrder": "desc"}),
        "range": cfg.get("range", [0, 500]),
    }

    resp = requests.post(
        SCAN_URL.format(market=market), json=body, headers=HEADERS, timeout=timeout
    )
    resp.raise_for_status()
    payload = resp.json()
    if payload.get("error"):
        raise RuntimeError(f"scanner error: {payload['error']}")

    rows = payload.get("data") or []
    log.info("scanner 回傳 %d 檔 (totalCount=%s)", len(rows), payload.get("totalCount"))

    col_idx = {c: i for i, c in enumerate(columns)}

    def _get(d: list, col: str):
        i = col_idx.get(col)
        return d[i] if i is not None and i < len(d) else None

    results: list[dict] = []
    for row in rows:
        full = row.get("s", "")            # "NASDAQ:NVDA"
        d = row.get("d", [])
        exchange, _, symbol = full.partition(":")
        if not symbol:
            symbol = _get(d, "name") or full
        results.append({
            "symbol": symbol,
            "exchange": exchange,
            "name": _get(d, "description") or _get(d, "name") or symbol,
            "sector": _get(d, "sector"),
            "perf_3m": _get(d, "Perf.3M"),
            "close": _get(d, "close"),
            "high": _get(d, "high"),
            "low": _get(d, "low"),
            "avg_vol": _get(d, "average_volume_30d_calc"),
        })
    return results
