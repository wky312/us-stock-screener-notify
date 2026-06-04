"""日出 / 日不落 / 邊界判定測試。"""
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from us_screener.patterns import Pattern, detect_pattern  # noqa: E402


def test_sunrise():
    # 今高>昨高、今低>昨低、收>昨高 → 日出
    today = {"high": 110, "low": 105, "close": 108}
    yest = {"high": 107, "low": 100, "close": 103}
    assert detect_pattern(today, yest) == Pattern.SUNRISE


def test_no_sunrise():
    # 今高>昨高、今低>昨低，但收<=昨高 → 日不出
    today = {"high": 110, "low": 105, "close": 106}
    yest = {"high": 107, "low": 100, "close": 103}
    assert detect_pattern(today, yest) == Pattern.NO_SUNRISE


def test_sunset():
    # 今高<昨高、今低<昨低、收<昨低 → 日落
    today = {"high": 95, "low": 88, "close": 89}
    yest = {"high": 100, "low": 90, "close": 96}
    assert detect_pattern(today, yest) == Pattern.SUNSET


def test_no_sunset():
    # 今高<昨高、今低<昨低，但收>=昨低 → 日不落
    today = {"high": 95, "low": 88, "close": 92}
    yest = {"high": 100, "low": 90, "close": 96}
    assert detect_pattern(today, yest) == Pattern.NO_SUNSET


def test_no_sunset_close_equals_yesterday_low():
    # 收盤 == 昨低 也算日不落（>=）
    today = {"high": 95, "low": 88, "close": 90}
    yest = {"high": 100, "low": 90, "close": 96}
    assert detect_pattern(today, yest) == Pattern.NO_SUNSET


def test_inside_bar_returns_none():
    # 今高<昨高 但今低>昨低（內包）→ 無型態
    today = {"high": 99, "low": 91, "close": 95}
    yest = {"high": 100, "low": 90, "close": 96}
    assert detect_pattern(today, yest) is None


def test_outside_bar_returns_none():
    # 今高>昨高 且今低<昨低（外包）→ 無型態
    today = {"high": 101, "low": 89, "close": 95}
    yest = {"high": 100, "low": 90, "close": 96}
    assert detect_pattern(today, yest) is None
