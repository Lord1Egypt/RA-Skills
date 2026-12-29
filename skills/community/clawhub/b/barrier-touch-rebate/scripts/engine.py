#!/usr/bin/env python3
"""障碍期权触碰返款核算。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "障碍期权触碰返款核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论或结算指令。"
ZERO = D("0")
BRANCHES = {"REBATE": "触碰返款", "CALL": "到期看涨收益", "BLOCKED": "暂停核算"}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def parse_token(token):
    if "e" in token or "E" in token or len(token) > 82:
        raise ValueError("禁止科学计数法或超长数值")
    return D(token)


def reject_constant(token):
    raise ValueError("禁止非有限数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(text):
    return json.loads(text, parse_int=parse_token, parse_float=parse_token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if not isinstance(value, D) and not re.fullmatch(r"-?[0-9]{1,40}(?:[.][0-9]{1,40})?", str(value)):
        raise ValueError(f"{key} 十进制格式无效")
    n = D(value)
    if not n.is_finite() or n.adjusted() >= 40 or not -40 <= n.as_tuple().exponent <= 0:
        raise ValueError(f"{key} 整数和小数部分各限 40 位")
    if n < ZERO or (positive and not n):
        raise ValueError(f"{key} 须为正数" if positive else f"{key} 不得为负")
    return n if n else ZERO


def plain(n):
    if n is None:
        return None
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", value):
        raise ValueError("时间须为 YYYY-MM-DDTHH:MM:SS")
    datetime.fromisoformat(value)
    return value  # 固定宽度、同一时区，字典序即时间顺序。


def calculate(data):
    fields(data, "start end upper_barrier strike units rebate observations", "scale")
    start, end = timestamp(data["start"]), timestamp(data["end"])
    if start > end:
        raise ValueError("监控起点晚于终点")
    barrier = number(data["upper_barrier"], "upper_barrier", True)
    strike = number(data["strike"], "strike")
    units = number(data["units"], "units", True)
    rebate = number(data["rebate"], "rebate")
    scale = number(data.get("scale", 2), "scale")
    if scale > D("40") or scale != scale.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError("scale 须为 0 至 40 的整数")
    rows = data["observations"]
    if not isinstance(rows, list):
        raise ValueError("observations 须为数组")

    alerts, ids = [], set()
    previous = last_price = touch = close = None
    conflict = False
    count = 0
    for row in rows:
        fields(row, "time price", "id")
        if "id" in row:
            ident = row["id"]
            if (not isinstance(ident, str) or not ident.strip() or
                    any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or
                        c in "\u2028\u2029" or 0xd800 <= ord(c) <= 0xdfff for c in ident)):
                raise ValueError("观测 ID 无效")
            if ident in ids:
                raise ValueError("观测 ID 重复")
            ids.add(ident)
        t = timestamp(row["time"])
        price = number(row["price"], "price")
        if previous is not None and t < previous:
            raise ValueError("观测时间倒序")
        duplicate = t == previous
        previous = t
        if not start <= t <= end:
            continue
        if duplicate:
            if price != last_price:
                conflict = True
                alerts.append(dict(level="CRITICAL", code="PRICE_CONFLICT",
                                   message=f"{t} 重复时间报价冲突，暂停核算。"))
            else:
                alerts.append(dict(level="WARNING", code="DUPLICATE_TIME",
                                   message=f"{t} 同价重复，已去重。"))
            continue
        count += 1
        last_price = price
        if touch is None and price >= barrier:
            touch = dict(time=t, price=plain(price))
        if t == end:
            close = price

    if close is None:
        alerts.append(dict(level="CRITICAL", code="MISSING_CLOSE",
                           message="缺少监控终点收盘价，不以其他时点代替。"))
    if conflict:
        touch = close = None
    branch, payout = "BLOCKED", None
    if touch is not None or close is not None:
        # 每个因子最多 80 位有效数字，保留完整乘积后仅舍入一次。
        with localcontext() as ctx:
            ctx.prec = 170
            ctx.rounding = ROUND_HALF_UP
            branch = "REBATE" if touch else "CALL"
            per_unit = rebate if touch else max(ZERO, close - strike)
            quantum = D(1).scaleb(-int(scale))
            payout = format((per_unit * units).quantize(quantum, rounding=ROUND_HALF_UP), "f")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, start=start, end=end,
                upper_barrier=plain(barrier), strike=plain(strike), units=plain(units),
                rebate=plain(rebate), scale=int(scale), observed_count=count,
                first_touch=touch, close=plain(close), branch=branch, payout=payout, alerts=alerts)


def build_demo_data():
    return dict(start="2026-04-08T09:30:00", end="2026-04-08T15:00:00",
                upper_barrier=110, strike=100, units=500, rebate="1.235",
                observations=[
                    dict(time="2026-04-08T09:30:00", price=101),
                    dict(time="2026-04-08T11:00:00", price=110),
                    dict(time="2026-04-08T11:00:00", price=110),
                    dict(time="2026-04-08T14:59:00", price=104)])


def render_markdown(r):
    touch = r["first_touch"]
    detail = f"{touch['time']}，价格 {touch['price']}" if touch else "无可报告记录"
    lines = [f"# {TITLE}", "", NOTICE, "", f"监控窗口及核算参数均为{POLICY}。",
             "", "## 监控与核算", "",
             f"监控区间 [{r['start']}, {r['end']}]，窗内独立时点 {r['observed_count']} 个。",
             f"上障碍 {r['upper_barrier']}，行权价 {r['strike']}，份数 {r['units']}，每份返款 {r['rebate']}。",
             "", f"- 首次触碰　{detail}", f"- 收盘价　{r['close'] or '不可用'}",
             f"- 核算方式　{BRANCHES[r['branch']]}",
             f"- 合计（保留 {r['scale']} 位小数）　**{r['payout'] or '待核实'}**",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重提示时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
