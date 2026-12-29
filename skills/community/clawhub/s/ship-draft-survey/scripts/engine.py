#!/usr/bin/env python3
"""船舶水尺计重货量复核。"""

import argparse
import json
import re
import sys
from bisect import bisect_left
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "船舶水尺计重货量复核"
POLICY = "未确认阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，须人工复核，不构成最终审计结论。"
ZERO = D("0")


def number(value, key, *, positive=True):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 须为普通十进制，整数最多24位，小数最多12位")
    n = D(token)
    if n < ZERO or (positive and not n):
        raise ValueError(f"{key} 必须为正数" if positive else f"{key} 不能为负数")
    return n or ZERO


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON 数值", positive=False)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(text):
    return json.loads(text, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"对象须且仅须包含 {required}")


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def tonnes(numerator, denominator):
    return plain((numerator / denominator).quantize(D("0.001"), rounding=ROUND_HALF_UP))


def read_table(rows):
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("排水量表至少需要两行")
    drafts, masses = [], []
    for row in rows:
        fields(row, "draft_m displacement_t")
        x = number(row["draft_m"], "draft_m")
        y = number(row["displacement_t"], "displacement_t")
        if drafts and (x <= drafts[-1] or y <= masses[-1]):
            raise ValueError("水尺与排水量均须严格递增")
        drafts.append(x)
        masses.append(y)
    return drafts, masses


def survey(row, drafts, masses, reference, alerts):
    fields(row, "id corrected_draft_m observed_density deductions_t")
    ident = row["id"]
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ident):
        raise ValueError("测次 ID 须为 1 至 64 位英文字母、数字、下划线或短横线")
    x = number(row["corrected_draft_m"], "corrected_draft_m")
    density = number(row["observed_density"], "observed_density")
    deduction = number(row["deductions_t"], "deductions_t", positive=False)
    result = dict(id=ident, corrected_draft_m=plain(x), observed_density=plain(density),
                  deductions_t=plain(deduction), interpolated_t=None, adjusted_t=None, net_t=None)

    def block(code, message):
        alerts.append(dict(level="CRITICAL", id=ident, code=code, message=message))
        return result, None

    if not drafts[0] <= x <= drafts[-1]:
        return block("DRAFT_OUT_OF_RANGE", "修正水尺超出排水量表范围，禁止外推。")

    i = max(1, bisect_left(drafts, x))
    span = drafts[i] - drafts[i - 1]
    # 保留分子和分母，避免循环小数影响扣减比较和两次净重之差。
    base = masses[i - 1] * span + (masses[i] - masses[i - 1]) * (x - drafts[i - 1])
    adjusted = base * density
    divisor = span * reference
    net = adjusted - deduction * divisor
    result.update(interpolated_t=tonnes(base, span), adjusted_t=tonnes(adjusted, divisor))
    if net < ZERO:
        return block("DEDUCTION_CONFLICT", "扣除量超过密度修正后的排水量。")
    result["net_t"] = tonnes(net, divisor)
    return result, (net, divisor)


def calculate(data):
    with localcontext() as ctx:
        # 单项最多 36 位，交叉相乘最多五个因子，额外保留除法保护位。
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        fields(data, "reference_density table initial final")
        ref = number(data["reference_density"], "reference_density")
        drafts, masses = read_table(data["table"])
        alerts = []
        first, a = survey(data["initial"], drafts, masses, ref, alerts)
        last, b = survey(data["final"], drafts, masses, ref, alerts)
        if first["id"] == last["id"]:
            raise ValueError("测次 ID 重复")
        change = cargo = None
        if a is not None and b is not None:
            delta = b[0] * a[1] - a[0] * b[1]
            divisor = a[1] * b[1]
            change = tonnes(delta, divisor)
            cargo = tonnes(abs(delta), divisor)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, reference_density=plain(ref),
                    draft_min_m=plain(drafts[0]), draft_max_m=plain(drafts[-1]),
                    initial=first, final=last, net_change_t=change, cargo_mass_t=cargo,
                    alerts=alerts)


def build_demo_data():
    return dict(reference_density="1.025",
                table=[dict(draft_m=5, displacement_t=8200),
                       dict(draft_m=6, displacement_t=10200),
                       dict(draft_m=7, displacement_t=12300)],
                initial=dict(id="A", corrected_draft_m="5.5", observed_density="1.02", deductions_t=450),
                final=dict(id="B", corrected_draft_m="7.1", observed_density="1.01", deductions_t=390))


def render_markdown(r):
    def show(v):
        return "暂停计算" if v is None else v

    lines = [f"# {TITLE}", "", r["disclaimer"], "", r["policy"], "",
             f"参考密度 {r['reference_density']} t/m³，表内水尺 {r['draft_min_m']} 至 {r['draft_max_m']} m。",
             "", "## 测次明细", "",
             "|阶段|ID|修正水尺 (m)|实测密度 (t/m³)|插值排水量 (t)|密度修正后 (t)|扣除量 (t)|净重 (t)|",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for key, label in (("initial", "初测"), ("final", "末测")):
        s = r[key]
        lines.append(f"|{label}|`{s['id']}`|{s['corrected_draft_m']}|{s['observed_density']}|"
                     f"{show(s['interpolated_t'])}|{show(s['adjusted_t'])}|{s['deductions_t']}|{show(s['net_t'])}|")
    lines.extend(["", "## 货量复核", "",
                  f"净重变化 (t)　{show(r['net_change_t'])}（正为装货，负为卸货）",
                  "", f"**货量 (t)　{show(r['cargo_mass_t'])}**", "", "## 风险提示", ""])
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` {a['code']}　{a['message']}")
    if not r["alerts"]:
        lines.append("未发现冲突。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
