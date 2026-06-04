#!/usr/bin/env python3
"""美股篩選 → 日出 / 日不落 → LINE Bot push。

流程：TradingView scanner（MimivsJames 條件）→ yfinance 抓最近兩日 K
→ detect_pattern → 只取日出 + 日不落 → 依近三月績效排序 → LINE push。

ENV：
- LINE_CHANNEL_ACCESS_TOKEN：LINE Bot 的 channel access token
- LINE_USER_ID：要推播給的 user / group / room ID
- DRY_RUN：1 = 只印訊息不推播（本地驗證用）
- TOP_N：每型態取前 N 名（預設 25）
"""
from __future__ import annotations

import json
import logging
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

# 讓 script 能 import src/
SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from us_screener.patterns import Pattern  # noqa: E402
from us_screener.screener import screen_patterns  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("notify-line")

LINE_PUSH_URL = "https://api.line.me/v2/bot/message/push"
TOP_N = int(os.environ.get("TOP_N", "25"))  # 每型態 top N（依近三月績效）


def push_line(text: str) -> None:
    token = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN")
    user_id = os.environ.get("LINE_USER_ID")
    if not token:
        raise RuntimeError("LINE_CHANNEL_ACCESS_TOKEN missing")
    if not user_id:
        raise RuntimeError("LINE_USER_ID missing")

    payload = {
        "to": user_id,
        "messages": [{"type": "text", "text": text}],
    }
    req = urllib.request.Request(
        LINE_PUSH_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        if resp.status >= 300:
            raise RuntimeError(f"LINE push failed {resp.status}: {body}")
        log.info("LINE push ok: %s", body)


def format_message(results_by_pattern: dict[str, list]) -> str:
    """格式化訊息。每型態 top N，列出代號 + 近三月績效。"""
    now = datetime.now()
    lines = [f"📈 美股型態通知 ({now.strftime('%Y-%m-%d %H:%M')})"]
    lines.append("篩選：MimivsJames｜資料：TradingView + Yahoo")
    lines.append("")

    for pat, emoji in ((Pattern.SUNRISE.value, "☀️"), (Pattern.NO_SUNSET.value, "🌙")):
        rs = results_by_pattern.get(pat, [])
        lines.append(f"{emoji} {pat} (前 {min(TOP_N, len(rs))} / 共 {len(rs)} 檔)")
        if not rs:
            lines.append("  (無)")
        else:
            for i, r in enumerate(rs[:TOP_N], 1):
                perf = f"  +{r.perf_3m:.0f}%(3M)" if r.perf_3m is not None else ""
                lines.append(f"  {i:>2}. {r.symbol}{perf}")
        lines.append("")

    return "\n".join(lines).rstrip()


def main() -> int:
    dry_run = os.environ.get("DRY_RUN", "0") == "1"

    log.info("執行 TradingView 篩選 + yfinance 兩日 K + 型態判定…")
    try:
        results = screen_patterns(
            patterns=(Pattern.SUNRISE, Pattern.NO_SUNSET),
        )
    except Exception as e:
        log.exception("篩選失敗：%s", e)
        msg = (f"⚠️ 美股型態通知失敗：{e}\n"
               f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        if dry_run:
            print(msg)
        else:
            push_line(msg)
        return 1

    n_sun = len(results.get(Pattern.SUNRISE.value, []))
    n_nosunset = len(results.get(Pattern.NO_SUNSET.value, []))
    log.info("日出 %d 檔 / 日不落 %d 檔", n_sun, n_nosunset)

    msg = format_message(results)
    log.info("訊息內容：\n%s", msg)

    if dry_run:
        print("\n--- DRY RUN（未推播）---\n")
        print(msg)
    else:
        push_line(msg)
    log.info("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
