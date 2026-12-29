#!/usr/bin/env python3
"""冷凝水闪蒸回收与补汽节约。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "冷凝水闪蒸回收与补汽节约"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论。"
FIELDS = ("condensate_kg", "h", "l", "v", "demand_kg", "cost_per_kg")
REQUIRED = set(FIELDS) | {"id"}
OPTIONAL = {"mass_unit", "claimed_displaced_kg"}


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{key} 仅允许普通十进制，整数最多36位，小数最多18位")
    n = D(token)
    if n < 0:
        raise ValueError(f"{key} 不得为负")
    return n or D(0)


def numeric_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    number(token, "JSON 数值")
    # 保留原始数值类型，避免数字 ID 被误认成字符串。
    return int(token) if "." not in token else D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def display(n, quantum=None):
    if quantum:
        n = n.quantize(D(quantum), rounding=ROUND_HALF_UP)
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def estimate(row, seen, alerts):
    if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED | OPTIONAL:
        raise ValueError("工况字段缺失或多余")
    label = row["id"]
    if not isinstance(label, str) or not re.fullmatch(r"[\u4e00-\u9fffA-Za-z0-9_-]{1,64}", label):
        raise ValueError("工况 ID 格式无效")
    if label in seen:
        raise ValueError("工况 ID 重复")
    seen.add(label)
    if row.get("mass_unit", "kg") != "kg":
        raise ValueError("所有质量必须统一为 kg")
    feed, h, liquid, vapor, demand, price = (number(row[k], k) for k in FIELDS)
    if vapor <= liquid or not liquid <= h <= vapor:
        raise ValueError(f"{label} 要求 v > l 且 l ≤ h ≤ v")

    # 用同一分母比较质量，避免循环小数舍入改变需求边界及申报判定。
    span = vapor - liquid
    flashed = feed * (h - liquid)
    displaced = min(flashed, demand * span)
    claim = None
    if "claimed_displaced_kg" in row:
        claim = number(row["claimed_displaced_kg"], "claimed_displaced_kg")
        if claim * span > displaced:
            alerts.append(dict(id=label, level="CRITICAL", code="OVERCLAIM",
                               message="申报替代量超过闪蒸汽量与需求量中的较小值。"))
    return dict(id=label, condensate_kg=display(feed), demand_kg=display(demand),
                cost_per_kg=display(price),
                claimed_displaced_kg=None if claim is None else display(claim),
                flash_fraction=display((h - liquid) / span, "0.000000000001"),
                flash_vapor_kg=display(flashed / span, "0.000001"),
                residual_liquid_kg=display(feed * (vapor - h) / span, "0.000001"),
                displaced_kg=display(displaced / span, "0.000001"),
                surplus_vapor_kg=display((flashed - displaced) / span, "0.000001"),
                savings=display(displaced * price / span, "0.01"))


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"cases"} or not isinstance(
            data["cases"], list) or not data["cases"]:
        raise ValueError("需提供非空 cases 数组")
    seen, alerts = set(), []
    with localcontext() as ctx:
        # 三个最多54位的因子相乘后仍保留充分的除法保护位。
        ctx.prec = 240
        ctx.rounding = ROUND_HALF_UP
        results = [estimate(row, seen, alerts) for row in data["cases"]]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results, alerts=alerts)


def demo():
    base = dict(condensate_kg=1000, h=640, l=420, v=2620, cost_per_kg="0.28")
    return {"cases": [dict(base, id="工况甲", demand_kg=120),
                      dict(base, id="工况乙", demand_kg=80, claimed_displaced_kg=100)]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"项目参数状态为{POLICY}。质量单位为 kg。",
             "", "## 回收与节约", "",
             "|工况|冷凝水|闪蒸比例|闪蒸汽|余液|需求|替代量|余汽|单价（元/kg）|节约（元）|申报量|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["results"]:
        lines.append(f"|`{r['id']}`|{r['condensate_kg']}|{r['flash_fraction']}|"
                     f"{r['flash_vapor_kg']}|{r['residual_liquid_kg']}|{r['demand_kg']}|"
                     f"{r['displaced_kg']}|{r['surplus_vapor_kg']}|{r['cost_per_kg']}|"
                     f"{r['savings']}|{r['claimed_displaced_kg'] or '—'}|")
    lines += ["", "## 申报核对", "", "按未舍入值核对，余汽不计节约额。", ""]
    lines.extend(f"- **{a['level']}** `{a['id']}` {a['code']} {a['message']}"
                 for a in report["alerts"])
    if not report["alerts"]:
        lines.append("未发现超额申报。")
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
    parser.add_argument("--strict-exit", action="store_true", help="超额申报返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
