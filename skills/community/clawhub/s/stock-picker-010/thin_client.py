#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""010 选股 bot 薄客户端：只做「读行情 → 调云端 → 打印结果」。

本文件刻意不含任何选股规则、指标公式或模型。
策略全部在 server/app.py 云端执行。

用法：
  export STOCKPICK_URL=http://127.0.0.1:8000
  export STOCKPICK_KEY=SPK-XXXX-XXXX-XXXX-XXXX
  export STOCKPICK_DEVICE=my-laptop-01

  python thin_client.py --symbols 600519,000858,300750 --top-n 3
  python thin_client.py --csv bars.csv --top-n 5 --market CN
  python thin_client.py --csv bars.csv --status          # 只查额度

CSV 列：symbol,date,open,high,low,close,volume（每只 ≥60 行）
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import urllib.error
import urllib.request
from collections import OrderedDict

URL = os.environ.get("STOCKPICK_URL", "http://127.0.0.1:8000").rstrip("/")
KEY = os.environ.get("STOCKPICK_KEY", "")
DEVICE = os.environ.get("STOCKPICK_DEVICE", "")


class ApiError(Exception):
    def __init__(self, http, body):
        self.http = http
        self.body = body
        super().__init__(f"HTTP {http}: {body.get('error')} {body.get('message', '')}")


def _headers() -> dict:
    if not KEY:
        raise SystemExit("缺少 STOCKPICK_KEY 环境变量（license key）")
    if not DEVICE:
        raise SystemExit("缺少 STOCKPICK_DEVICE 环境变量（设备指纹）")
    return {"Content-Type": "application/json",
            "X-License-Key": KEY, "X-Device-Id": DEVICE}


def _call(method: str, path: str, payload: dict | None = None) -> dict:
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(URL + path, data=data, headers=_headers(), method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            body = json.load(e)
        except Exception:
            body = {"error": "http_" + str(e.code)}
        raise ApiError(e.code, body) from None
    except urllib.error.URLError as e:
        raise SystemExit(f"连不上云端 {URL}: {e.reason}") from None


def get_status() -> dict:
    return _call("GET", "/v1/license/status")


def pick(symbols_bars: list, top_n: int = 5, market: str = "CN",
         risk_stop_pct: float = 1.5) -> dict:
    """唯一对外入口：把行情丢给云端，拿回候选清单。"""
    return _call("POST", "/v1/pick", {
        "market": market, "top_n": top_n,
        "risk_stop_pct": risk_stop_pct, "symbols": symbols_bars,
    })


# ------------------------------------------------------------ 行情读取
def load_csv(path: str, only: list[str] | None = None) -> list[dict]:
    groups: "OrderedDict[str, list]" = OrderedDict()
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            sym = (row.get("symbol") or "").strip()
            if not sym:
                continue
            if only and sym not in only:
                continue
            groups.setdefault(sym, []).append({
                "date": (row.get("date") or "").strip(),
                "open": float(row["open"]), "high": float(row["high"]),
                "low": float(row["low"]), "close": float(row["close"]),
                "volume": float(row.get("volume") or 0),
            })
    out = []
    for sym, bars in groups.items():
        bars.sort(key=lambda b: b["date"])
        out.append({"symbol": sym, "bars": bars})
    return out


def load_akshare(symbols: list[str], days: int = 120) -> list[dict]:
    """可选：用 akshare 现拉日线（需 pip install akshare）。"""
    try:
        import akshare as ak  # noqa: F401
    except ImportError:
        raise SystemExit("未安装 akshare，改用 --csv 提供行情（pip install akshare 可用）") from None
    import akshare as ak
    out = []
    for sym in symbols:
        df = ak.stock_zh_a_hist(symbol=sym, period="daily", adjust="qfq")
        df = df.tail(days)
        bars = [{"date": str(r["日期"]), "open": float(r["开盘"]), "high": float(r["最高"]),
                 "low": float(r["最低"]), "close": float(r["收盘"]),
                 "volume": float(r["成交量"])} for _, r in df.iterrows()]
        out.append({"symbol": sym, "bars": bars})
    return out


# ------------------------------------------------------------ 展示
def print_result(res: dict) -> None:
    picks = res.get("picks") or []
    if not picks:
        print("本轮无标的入选")
        for r in res.get("rejected", [])[:10]:
            print(f"  {r['symbol']}: {'/'.join(r['reasons'])}")
    for p in picks:
        pl = p["plan"]
        print(f"{p['symbol']} {p.get('name', '')} 评分{p['score']} 现价{p['last_close']}")
        print(f"  入场{pl['entry']} 止损{pl['stop_loss']} 目标{pl['take_profit']} "
              f"盈亏比{pl['risk_reward']} 建议仓位{pl['suggest_position_pct']}%")
        print(f"  理由: {' / '.join(p['reasons'])}")
    lic = res.get("license") or {}
    print(f"额度: 套餐{lic.get('plan')} 今日剩余 {lic.get('remaining_today')}/"
          f"{lic.get('daily_limit')} 累计{lic.get('calls_total')}")
    print("仅供参考，不构成投资建议。")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="010 选股 bot 薄客户端")
    ap.add_argument("--csv", help="CSV 行情文件（symbol,date,open,high,low,close,volume）")
    ap.add_argument("--symbols", help="akshare 拉取的股票代码，逗号分隔")
    ap.add_argument("--top-n", type=int, default=5)
    ap.add_argument("--market", default="CN")
    ap.add_argument("--stop-pct", type=float, default=1.5)
    ap.add_argument("--json", action="store_true", help="打印原始 JSON")
    ap.add_argument("--status", action="store_true", help="只查额度")
    a = ap.parse_args(argv)

    if a.status:
        st = get_status()
        lic = st["license"]
        print(f"套餐{lic['plan']} 今日 {lic['calls_today']}/{lic['daily_limit']} "
              f"累计{lic['calls_total']} 终身剩余{lic['remaining_credits']} 到期{lic['expire_at']}")
        return 0

    if a.csv:
        data = load_csv(a.csv, a.symbols.split(",") if a.symbols else None)
    elif a.symbols:
        data = load_akshare(a.symbols.split(","))
    else:
        ap.error("需要 --csv 或 --symbols 之一")
        return 2
    if not data:
        print("未读到行情"); return 2

    try:
        res = pick(data, top_n=a.top_n, market=a.market, risk_stop_pct=a.stop_pct)
    except ApiError as e:
        print(f"云端拒绝：HTTP {e.http} {e.body.get('error')} {e.body.get('message', '')}")
        return 1
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print_result(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
