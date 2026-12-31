#!/usr/bin/env python3
"""风向扇区合成与偏航损失。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "风向扇区合成与偏航损失"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或收益承诺。"
ZERO = D("0")
REQUIRED = {"id", "hours", "baseline_kwh_per_hour", "cosine", "tariff"}
TOTALS = ("baseline_kwh", "adjusted_kwh", "lost_kwh", "recoverable_value")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if isinstance(value, D) and value.is_finite() and -18 <= value.as_tuple().exponent <= 0:
        token = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,20}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{key} 格式或位数无效")
    n = D(token)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def parse_token(token):
    if "e" in token.lower():
        raise ValueError("不接受科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=parse_token,
                      parse_int=parse_token, parse_constant=parse_token,
                      object_pairs_hook=unique_object)


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def rounded(n, unit="0.01"):
    return format(n.quantize(D(unit), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    # 64 次幂最多 1152 位小数，再乘三个输入并汇总至多 10000 行。
    with localcontext(Context(prec=1300, rounding=ROUND_HALF_UP)):
        return _calculate(data)


def _calculate(data):
    keys = {"exponent", "sectors"}
    if not isinstance(data, dict) or not keys <= data.keys() <= keys | {"warning_pct", "critical_pct"}:
        raise ValueError("顶层字段缺失或多余")
    exponent = number(data["exponent"], "exponent")
    if not 1 <= exponent <= 64 or exponent != exponent.to_integral_value():
        raise ValueError("exponent 必须为 1 至 64 的整数")
    warning = number(data.get("warning_pct", "5"), "warning_pct")
    critical = number(data.get("critical_pct", "10"), "critical_pct")
    if not ZERO < warning < critical <= 100:
        raise ValueError("须满足 0 < warning_pct < critical_pct ≤ 100")
    sectors = data["sectors"]
    if not isinstance(sectors, list) or not 1 <= len(sectors) <= 10000:
        raise ValueError("sectors 须包含 1 至 10000 个扇区")

    seen = set()
    rows = []
    for index, sector in enumerate(sectors, 1):
        if not isinstance(sector, dict) or sector.keys() != REQUIRED:
            raise ValueError(f"第 {index} 个扇区字段缺失或多余")
        sid = sector["id"]
        if not isinstance(sid, str) or not re.fullmatch(r"[\w-]{1,64}", sid):
            raise ValueError(f"第 {index} 个扇区标识无效")
        if sid in seen:
            raise ValueError("扇区标识重复")
        seen.add(sid)
        hours = number(sector["hours"], "hours")
        hourly = number(sector["baseline_kwh_per_hour"], "baseline_kwh_per_hour")
        cosine = number(sector["cosine"], "cosine")
        tariff = number(sector["tariff"], "tariff")
        if not hours or cosine > 1:
            raise ValueError("hours 须为正且 cosine 须在 [0,1]")
        factor = cosine ** exponent
        baseline = hourly * hours
        adjusted = hourly * factor
        lost = baseline - adjusted * hours
        pct = (1 - factor) * 100 if baseline else ZERO
        level = "CRITICAL" if pct >= critical else "WARNING" if pct >= warning else "OK"
        rows.append(dict(id=sid, hours=hours, baseline_kwh_per_hour=hourly, cosine=cosine,
                         tariff=tariff, adjusted_kwh_per_hour=adjusted, baseline_kwh=baseline,
                         adjusted_kwh=adjusted * hours, lost_kwh=lost, loss_pct=pct,
                         recoverable_value=lost * tariff, level=level))

    hours_sum = sum((row["hours"] for row in rows), ZERO)
    totals = {k: rounded(sum((row[k] for row in rows), ZERO)) for k in TOTALS}
    rows.sort(key=lambda row: (-row["recoverable_value"], row["id"]))
    for rank, row in enumerate(rows, 1):
        row["rank"] = rank
        row["weight"] = rounded(row["hours"] / hours_sum, "0.00000001")
        for key in ("hours", "baseline_kwh_per_hour", "cosine", "tariff"):
            row[key] = plain(row[key])
        for key in (*TOTALS, "adjusted_kwh_per_hour", "loss_pct"):
            row[key] = rounded(row[key])
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, exponent=int(exponent),
                warning_pct=plain(warning), critical_pct=plain(critical),
                total_hours=plain(hours_sum), totals=totals, sectors=rows)


def build_demo_data():
    return dict(exponent=3, sectors=[
        dict(id="北", hours=120, baseline_kwh_per_hour=800, cosine="1", tariff="0.4"),
        dict(id="东", hours=80, baseline_kwh_per_hour=600, cosine="0.98", tariff="0.5"),
        dict(id="西", hours=40, baseline_kwh_per_hour=700, cosine="0.95", tariff="0.6"),
    ])


def render_markdown(r):
    t = r["totals"]
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"总时数 {r['total_hours']} h，偏航指数 {r['exponent']}。",
             f"扇区损失率阈值（{r['policy']}）为预警 ≥ {r['warning_pct']}%，"
             f"严重 ≥ {r['critical_pct']}%，按舍入前数值判定。", "",
             "## 合成结果", "",
             f"基准电量 {t['baseline_kwh']} kWh，偏航后 {t['adjusted_kwh']} kWh，"
             f"损失 {t['lost_kwh']} kWh，理论可回收价值 {t['recoverable_value']} 元。", "",
             "## 按理论可回收价值排序", "",
             "|排名|扇区|时数|权重|偏航后每小时电量 (kWh)|损失 (kWh)|损失率|价值 (元)|等级|",
             "|---:|---|---:|---:|---:|---:|---:|---:|---|"]
    for s in r["sectors"]:
        lines.append(f"|{s['rank']}|`{s['id']}`|{s['hours']}|{s['weight']}|"
                     f"{s['adjusted_kwh_per_hour']}|{s['lost_kwh']}|{s['loss_pct']}%|"
                     f"{s['recoverable_value']}|{s['level']}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="存在严重偏航损失时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(s["level"] == "CRITICAL" for s in report["sectors"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
