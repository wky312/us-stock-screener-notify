"""核心 dataclasses（移植自 twstock-pattern-screener，market 改放美股交易所）。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class StockBar:
    """單檔個股單日 OHLCV + 成交金額。"""

    symbol: str          # 例：NVDA
    name: str            # 公司名（scanner description）
    exchange: str        # NASDAQ / NYSE / AMEX
    open: float
    high: float
    low: float
    close: float
    volume_shares: int   # 成交股數
    turnover: float      # 成交金額（close × volume 估算）


@dataclass(frozen=True)
class ScreenResult:
    """一檔通過篩選的個股。"""

    symbol: str
    name: str
    exchange: str
    pattern: str
    today: StockBar
    yesterday: StockBar
    perf_3m: Optional[float] = None  # scanner 提供的近三月績效（排序用）

    @property
    def close(self) -> float:
        return self.today.close

    @property
    def change_pct(self) -> Optional[float]:
        if self.yesterday.close <= 0:
            return None
        return (self.today.close - self.yesterday.close) / self.yesterday.close * 100

    @property
    def turnover(self) -> float:
        return self.today.turnover
