#!/usr/bin/env python3
"""土石方调配与超运距费用核算。"""

import argparse
from collections import deque
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "土石方调配与超运距费用核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计或结算依据。"
ZERO = D("0")


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def number(value, key, digits=24, places=12):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(rf"-?[0-9]{{1,{digits}}}(?:\.[0-9]{{1,{places}}})?", raw):
        raise ValueError(f"{key} 只接受普通十进制，整数最多 {digits} 位，小数最多 {places} 位")
    n = D(raw)
    if n < ZERO:
        raise ValueError(f"{key} 不能为负")
    return n if n else ZERO


def token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法及非有限数")
    if len(raw) > 120:
        raise ValueError("数值过长")
    return D(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=token,
                      parse_int=token, parse_constant=token, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def calculate(data):
    with localcontext() as ctx:
        # 四个因子各至多 36 位有效数字，另为累计保留余量。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "stations yield free_haul_m unit_rate", "declared_fee")
    factor = number(data["yield"], "yield")
    if not factor:
        raise ValueError("yield 必须大于零")
    free = number(data["free_haul_m"], "free_haul_m")
    rate = number(data["unit_rate"], "unit_rate")
    declared = (number(data["declared_fee"], "declared_fee", 104, 2)
                if "declared_fee" in data else None)
    rows = data["stations"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100000:
        raise ValueError("stations 需要 1 至 100000 条记录")

    stock = deque()
    seen = set()
    previous = None
    stations, matches, alerts = [], [], []
    available = demand = matched = borrowed = work = ZERO
    for i, row in enumerate(rows, 1):
        fields(row, "id distance_m cut_m3 fill_m3")
        sid = row["id"]
        if not isinstance(sid, str) or not re.fullmatch(r"[\w+-]{1,64}", sid):
            raise ValueError(f"第 {i} 站 id 无效")
        if sid in seen:
            raise ValueError(f"第 {i} 站 id 重复")
        seen.add(sid)
        pos = number(row["distance_m"], f"{sid}.distance_m")
        if previous is not None and pos <= previous:
            raise ValueError(f"{sid} 桩距必须严格递增")
        previous = pos
        cut = number(row["cut_m3"], f"{sid}.cut_m3")
        fill = number(row["fill_m3"], f"{sid}.fill_m3")
        usable = cut * factor
        available += usable
        demand += fill
        if usable:
            stock.append((sid, pos, usable))
        need = fill
        while need and stock:
            origin, start, left = stock.popleft()
            volume = min(left, need)
            haul = pos - start
            excess = max(haul - free, ZERO)
            transport = volume * excess
            work += transport
            matched += volume
            matches.append(dict(source=origin, destination=sid, volume_m3=plain(volume),
                                haul_m=plain(haul), excess_m=plain(excess),
                                fee_exact=plain(transport * rate)))
            need -= volume
            if left > volume:
                stock.appendleft((origin, start, left - volume))
        borrowed += need
        stations.append(dict(id=sid, distance_m=plain(pos), cut_m3=plain(cut),
                             fill_m3=plain(fill), usable_m3=plain(usable),
                             balance_m3=plain(available - demand), borrow_m3=plain(need),
                             stock_m3=plain(available - matched)))

    waste = [dict(source=sid, volume_m3=plain(left)) for sid, _, left in stock]
    fee = (work * rate).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    if borrowed:
        alerts.append(dict(level="WARNING", code="BORROW", message="存在借方，需复核外部料源。"))
    if waste:
        alerts.append(dict(level="WARNING", code="WASTE", message="存在弃方，需复核处置安排。"))
    if declared is not None and fee != declared:
        alerts.append(dict(level="CRITICAL", code="FEE_CONFLICT",
                           message=f"申报 {declared:.2f} 元与核算 {fee:.2f} 元不符。"))
    totals = dict(usable_m3=plain(available), fill_m3=plain(demand), matched_m3=plain(matched),
                  borrow_m3=plain(borrowed), waste_m3=plain(available - matched),
                  balance_m3=plain(available - demand), excess_m3_m=plain(work),
                  fee=format(fee, ".2f"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                parameters={"yield": plain(factor), "free_haul_m": plain(free),
                            "unit_rate": plain(rate),
                            "declared_fee": None if declared is None else format(declared, ".2f")},
                stations=stations, matches=matches, waste=waste, totals=totals, alerts=alerts)


def build_demo_data():
    return {"yield": "0.9", "free_haul_m": 100, "unit_rate": "0.02", "declared_fee": 90,
            "stations": [
                dict(id="A", distance_m=0, cut_m3=100, fill_m3=10),
                dict(id="B", distance_m=100, cut_m3=20, fill_m3=50),
                dict(id="C", distance_m=300, cut_m3=0, fill_m3=60),
                dict(id="D", distance_m=400, cut_m3=10, fill_m3=0)]}


def render_markdown(report):
    p, t = report["parameters"], report["totals"]
    declared = "未提供" if p["declared_fee"] is None else p["declared_fee"] + " 元"
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"参数及预警规则均为{report['policy']}。折算系数 {p['yield']}，"
             f"免费运距 {p['free_haul_m']} m，单价 {p['unit_rate']} 元/(m³·m)。", "",
             f"超运量 {t['excess_m3_m']} m³·m，**核算费用 {t['fee']} 元**，申报额 {declared}。",
             f"折算挖方 {t['usable_m3']}，填方 {t['fill_m3']}，匹配 {t['matched_m3']}，"
             f"借方 {t['borrow_m3']}，弃方 {t['waste_m3']}，净额 {t['balance_m3']}（m³）。",
             "", "## 复核提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 逐站调配（距离 m，方量 m³）", "",
              "|站点|桩距|原挖方|压实填方|折算挖方|累计挖填差|本站借方|库存|",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for s in report["stations"]:
        lines.append("|`{id}`|{distance_m}|{cut_m3}|{fill_m3}|{usable_m3}|{balance_m3}|"
                     "{borrow_m3}|{stock_m3}|".format(**s))
    lines += ["", "## 先进先出匹配", "", "|来源|去向|方量 m³|运距 m|超距 m|未舍入费用 元|",
              "|---|---|---:|---:|---:|---:|"]
    for m in report["matches"]:
        lines.append("|`{source}`|`{destination}`|{volume_m3}|{haul_m}|{excess_m}|"
                     "{fee_exact}|".format(**m))
    if report["waste"]:
        lines += ["", "## 末站结余处置", ""]
        lines.extend("- 来源 `{source}` 弃方 {volume_m3} m³".format(**w) for w in report["waste"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="金额冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
