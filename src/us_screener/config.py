"""載入篩選器設定（scanner filter JSON）。"""
from __future__ import annotations

import json
from pathlib import Path

# 專案根目錄：src/us_screener/config.py → parents[2]
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCREEN = ROOT / "config" / "screen_mimivsjames.json"


def load_screen(path: Path | str | None = None) -> dict:
    """讀取 scanner filter 設定。回傳含 market/filter/columns/sort/range 的 dict。"""
    p = Path(path) if path else DEFAULT_SCREEN
    with open(p, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    # 移除註解欄位
    cfg.pop("_comment", None)
    cfg.setdefault("market", "america")
    return cfg
