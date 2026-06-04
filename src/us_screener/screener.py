"""把 TradingView 篩選 + yfinance 兩日 K 拼起來，套上型態判定。"""
from __future__ import annotations

import logging
from typing import Optional

from .fetchers.tradingview import scan
from .fetchers.yfinance_daily import fetch_yf_two_days
from .models import ScreenResult
from .patterns import Pattern, detect_pattern

log = logging.getLogger(__name__)


def screen_patterns(
    screen_cfg: Optional[dict] = None,
    patterns: tuple[Pattern, ...] = (Pattern.SUNRISE, Pattern.NO_SUNSET),
) -> dict[str, list[ScreenResult]]:
    """完整流程：TradingView 篩選 universe → yfinance 抓兩日 K → 偵測型態。

    Returns:
        {pattern_value: [ScreenResult, ...]}，已依 perf_3m 由大到小排序。
        只回傳 `patterns` 指定的型態（預設：日出 + 日不落）。
    """
    universe = scan(screen_cfg)
    if not universe:
        log.warning("scanner 回傳空清單")
        return {p.value: [] for p in patterns}

    perf_by_symbol = {u["symbol"]: u.get("perf_3m") for u in universe}

    today_bars, yest_bars, today_d, yest_d = fetch_yf_two_days(universe)
    log.info("yfinance：today=%s (%d 檔) / yesterday=%s (%d 檔)",
             today_d, len(today_bars), yest_d, len(yest_bars))

    wanted = set(patterns)
    results: dict[str, list[ScreenResult]] = {p.value: [] for p in patterns}

    for symbol, t_bar in today_bars.items():
        y_bar = yest_bars.get(symbol)
        if y_bar is None:
            continue
        p = detect_pattern(
            {"high": t_bar.high, "low": t_bar.low, "close": t_bar.close},
            {"high": y_bar.high, "low": y_bar.low, "close": y_bar.close},
        )
        if p is None or p not in wanted:
            continue
        results[p.value].append(
            ScreenResult(
                symbol=symbol, name=t_bar.name, exchange=t_bar.exchange,
                pattern=p.value, today=t_bar, yesterday=y_bar,
                perf_3m=perf_by_symbol.get(symbol),
            )
        )

    # 依近三月績效由大到小排序（None 排最後）
    for k in results:
        results[k].sort(key=lambda r: (r.perf_3m is not None, r.perf_3m or 0.0), reverse=True)
    return results
