"""K 棒型態判定純函式（移植自 twstock-pattern-screener）。"""
from __future__ import annotations

from enum import Enum
from typing import Mapping, Optional


class Pattern(str, Enum):
    SUNRISE = "日出"
    NO_SUNRISE = "日不出"
    SUNSET = "日落"
    NO_SUNSET = "日不落"


def detect_pattern(
    today: Mapping[str, float],
    yesterday: Mapping[str, float],
) -> Optional[Pattern]:
    """比較今日 K 與昨日 K，回傳符合的型態（互斥）或 None。

    參數使用 mapping 介面（StockBar 或 dict 都可），需含 high / low / close。
    - 日出：今高 > 昨高 且 今低 > 昨低 且 收盤 > 昨高
    - 日不出：今高 > 昨高 且 今低 > 昨低 但 收盤 <= 昨高
    - 日落：今高 < 昨高 且 今低 < 昨低 且 收盤 < 昨低
    - 日不落：今高 < 昨高 且 今低 < 昨低 但 收盤 >= 昨低
    """
    th, tl, tc = today["high"], today["low"], today["close"]
    yh, yl = yesterday["high"], yesterday["low"]

    if th > yh and tl > yl:
        return Pattern.SUNRISE if tc > yh else Pattern.NO_SUNRISE
    if th < yh and tl < yl:
        return Pattern.SUNSET if tc < yl else Pattern.NO_SUNSET
    return None
