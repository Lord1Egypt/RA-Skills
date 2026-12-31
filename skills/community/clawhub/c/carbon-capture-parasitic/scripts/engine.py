#!/usr/bin/env python3
"""碳捕集净减排能耗核算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "碳捕集净减排能耗核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，仅扣除辅助用电排放，不构成最终审计或减排认证结论。"
FIELDS = ("baseline_tonnes", "capture_fraction", "storage_leakage_fraction",
          "aux_mwh_per_captured_tonne", "power_emission_factor", "incremental_cost")
ZERO, ONE = D("0"), D("1")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,49})(?:\.[0-9]{1,30})?", token):
        raise ValueError("需要普通十进制数，整数最多 50 位，小数最多 30 位")
    return D(token)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -30 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 50:
            raise ValueError(f"{key} 数值无效")
        n = value
    else:
        n = parse_number(str(value))
    if n < ZERO or (key.endswith("_fraction") and n > ONE):
        raise ValueError(f"{key} 超出范围，数值须非负且比例不得超过 1")
    return n if n else ZERO


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def scenario(row, seen):
    if not isinstance(row, dict) or row.keys() != {"id", *FIELDS}:
        raise ValueError("场景字段缺失或多余")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", key):
        raise ValueError("场景 ID 格式无效")
    if key in seen:
        raise ValueError("场景 ID 重复")
    seen.add(key)
    inputs = {k: number(row[k], k) for k in FIELDS}
    gross = inputs["baseline_tonnes"] * inputs["capture_fraction"]
    retained = gross * (ONE - inputs["storage_leakage_fraction"])
    energy = gross * inputs["aux_mwh_per_captured_tonne"]
    emissions = energy * inputs["power_emission_factor"]
    avoided = retained - emissions
    unit_cost = None
    if avoided > ZERO:
        rate = inputs["incremental_cost"] / avoided
        unit_cost = plain(rate.quantize(D("0.01"), rounding=ROUND_HALF_UP))
    values = dict(**inputs, gross_captured_tonnes=gross, retained_tonnes=retained,
                  auxiliary_mwh=energy, auxiliary_emissions_tonnes=emissions,
                  avoided_tonnes=avoided)
    return dict(id=key, **{k: plain(v) for k, v in values.items()},
                cost_per_avoided_tonne=unit_cost)


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"scenarios"}:
        raise ValueError("根对象仅允许 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("scenarios 须为非空数组")
    seen = set()
    # Four factors give at most 150 integer and 120 fractional places.
    # Allow a further 270 digits to resolve division near half-cent ties.
    with localcontext(Context(prec=560, rounding=ROUND_HALF_UP)):
        results = [scenario(row, seen) for row in rows]
    alerts = [dict(id=r["id"], level="CRITICAL", code="NONPOSITIVE_AVOIDANCE",
                   message="净减排量非正，无法计算单位减排成本。")
              for r in results if r["cost_per_avoided_tonne"] is None]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"未确认政策限值为{POLICY}。",
             "", "## 净减排与成本", "",
             "|场景|基线 (t)|捕集 (t)|留存 (t)|辅助用电 (MWh)|用电排放 (t)|净减排 (t)|增量成本 (元)|单位成本 (元/t)|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["results"]:
        lines.append(f"|`{r['id']}`|{r['baseline_tonnes']}|{r['gross_captured_tonnes']}|"
                     f"{r['retained_tonnes']}|{r['auxiliary_mwh']}|{r['auxiliary_emissions_tonnes']}|"
                     f"{r['avoided_tonnes']}|{r['incremental_cost']}|{r['cost_per_avoided_tonne'] or '不适用'}|")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    base = dict(baseline_tonnes=10000, capture_fraction="0.9",
                storage_leakage_fraction="0.01", incremental_cost=900000)
    return {"scenarios": [
        dict(base, id="A", aux_mwh_per_captured_tonne="0.3", power_emission_factor="0.5"),
        dict(base, id="B", aux_mwh_per_captured_tonne="1.2", power_emission_factor="0.9")]}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
                      parse_float=parse_number, parse_int=parse_number, parse_constant=parse_number)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="净减排非正时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, indent=2, ensure_ascii=False))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
