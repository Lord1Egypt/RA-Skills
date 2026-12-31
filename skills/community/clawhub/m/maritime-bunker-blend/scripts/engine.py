#!/usr/bin/env python3
"""恒质量、充分混合回路的船燃换油估算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "船燃换油冲洗量与达标时点"
ZERO = D("0")
LIMIT = D("1000000000000000000")
MESSAGES = {
    "UNREACHABLE": "来油硫分不低于目标，有限冲洗量无法达标。",
    "INSUFFICIENT": "计划累计冲洗量不足，结束时仍超标。",
    "LOST_COMPLIANCE": "起始达标，但继续换油导致计划结束时超标。",
    "RISING_RISK": "来油硫分高于目标，继续冲洗存在超标风险。",
}


def number(value, key, upper=LIMIT):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,19}(?:\.[0-9]{1,18})?", value):
        raise ValueError(f"{key} 数字格式或位数无效")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= upper or n.as_tuple().exponent < -18:
        raise ValueError(f"{key} 超出数值或精度范围")
    return n if n else ZERO


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON")


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def loads(text):
    return json.loads(text, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"字段须恰为 {keys}")


def validated_stages(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("stages 须为 1 至 1000 段")
    seen = set()
    start = ZERO
    for row in rows:
        fields(row, "id end_h rate_t_h")
        label = row["id"]
        if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", label):
            raise ValueError("阶段 id 格式无效")
        if label in seen:
            raise ValueError("阶段 id 重复")
        seen.add(label)
        end = number(row["end_h"], "end_h")
        if end <= start:
            raise ValueError("end_h 必须为正且严格递增")
        yield label, start, end, number(row["rate_t_h"], "rate_t_h")
        start = end


def display(value):
    if value is None:
        return None
    rounded = value.quantize(D("0.000000000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "mass_t initial incoming target stages")
    mass = number(data["mass_t"], "mass_t")
    if not mass:
        raise ValueError("mass_t 必须为正")
    initial, incoming, target = (number(data[k], k, D("1"))
                                 for k in ("initial", "incoming", "target"))
    required = crossing = loss_limit = None
    crossing_id = None
    if initial <= target:
        required = crossing = ZERO
        if incoming > target:
            loss_limit = mass * ((incoming - initial) / (incoming - target)).ln()
    elif incoming < target:
        required = mass * ((initial - incoming) / (target - incoming)).ln()

    rows = []
    total = ZERO
    for label, start, end, rate in validated_stages(data["stages"]):
        amount = (end - start) * rate
        if crossing is None and required is not None and rate and total + amount >= required:
            crossing = start + (required - total) / rate
            crossing_id = label
        total += amount
        residual = incoming + (initial - incoming) * (-total / mass).exp()
        # 用冲洗量判定，避免渐近逼近或展示舍入产生假达标。
        compliant = crossing is not None and (loss_limit is None or total <= loss_limit)
        rows.append(dict(id=label, end_h=display(end), rate_t_h=display(rate),
                         throughput_t=display(amount), cumulative_t=display(total),
                         residual=display(residual), compliant=compliant))

    alerts = []
    if not rows[-1]["compliant"]:
        if required is None:
            code = "UNREACHABLE"
        elif crossing is None:
            code = "INSUFFICIENT"
        else:
            code = "LOST_COMPLIANCE"
        alerts.append(dict(level="CRITICAL", code=code, message=MESSAGES[code]))
    elif loss_limit is not None:
        alerts.append(dict(level="WARNING", code="RISING_RISK", message=MESSAGES["RISING_RISK"]))
    return dict(policy="拟议 / PENDING_POLICY_PARAM",
                disclaimer="仅为辅助估算工具，不替代实测、操作审批或最终合规审计。",
                mass_t=display(mass), initial=display(initial), incoming=display(incoming),
                target=display(target), required_t=display(required), first_h=display(crossing),
                first_stage_id=crossing_id, total_t=display(total), final_residual=rows[-1]["residual"],
                final_compliant=rows[-1]["compliant"], stages=rows, alerts=alerts)


def build_demo_data():
    return dict(mass_t="10", initial="0.025", incoming="0.001", target="0.005",
                stages=[dict(id="低流量", end_h=2, rate_t_h=3),
                        dict(id="停泵", end_h="2.5", rate_t_h=0),
                        dict(id="恢复", end_h=5, rate_t_h=4)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"目标硫质量分数 {r['target']}（{r['policy']}）。",
             f"回路质量 {r['mass_t']} t，初始硫分 {r['initial']}，来油硫分 {r['incoming']}。",
             "", "## 计划结果", "",
             f"- 所需冲洗量（t）为 {r['required_t'] or '有限量不可达'}",
             f"- 首次达标时点（h）为 {r['first_h'] or '计划内未达标'}"
             f"（阶段 {r['first_stage_id'] or '无'}）",
             f"- 累计冲洗 {r['total_t']} t，末端硫分 {r['final_residual']}，"
             f"{'达标' if r['final_compliant'] else '未达标'}",
             "", "## 阶段明细", "", "|阶段|终点 h|流量 t/h|本段 t|累计 t|末端硫分|达标|",
             "|---|---:|---:|---:|---:|---:|---|"]
    for s in r["stages"]:
        lines.append(f"|{s['id']}|{s['end_h']}|{s['rate_t_h']}|{s['throughput_t']}|"
                     f"{s['cumulative_t']}|{s['residual']}|{'是' if s['compliant'] else '否'}|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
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
    parser.add_argument("--strict-exit", action="store_true", help="出现 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
