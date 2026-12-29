#!/usr/bin/env python3
"""换模顺序最短停机测算。"""
import argparse
import html
import json
import re
import sys
from decimal import MAX_EMAX, MIN_EMIN, Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "换模顺序最短停机测算"
LIMIT = Decimal("15")
NOTICE = "仅供排产辅助测算，不作为最终审核或现场操作指令。"


class TransitionConflict(ValueError):
    """Keep the calculation API fail-closed while exposing a CLI risk report."""

    def __init__(self, report):
        super().__init__(report["alerts"][0]["message"])
        self.report = report


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def minutes(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("minutes 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("仅接受普通十进制数，禁用指数及非有限值")
    number = Decimal(value)
    if not number.is_finite() or number < 0:
        raise ValueError("minutes 必须非负且有限")
    return number or Decimal(0)


def read_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=minutes,
                      parse_int=minutes, parse_constant=minutes,
                      object_pairs_hook=unique_object)


def identifier(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError("模具 ID 须为非空文本，不含首尾空白、控制符或非法字符")
    return value


def validate(data):
    if not isinstance(data, dict) or set(data) != {"initial_mold", "required_molds", "changes"}:
        raise ValueError("仅需 initial_mold、required_molds 和 changes 三个字段")
    start = identifier(data["initial_mold"])
    required = data["required_molds"]
    if not isinstance(required, list) or not required:
        raise ValueError("required_molds 须为非空数组")
    molds = sorted(identifier(item) for item in required)
    targets = set(molds)
    if start in targets or len(targets) != len(molds):
        raise ValueError("起始与待换模具 ID 不得重复")
    if not isinstance(data["changes"], list):
        raise ValueError("changes 须为数组")
    costs, first_index, conflicts = {}, {}, {}
    duplicate = None
    for index, row in enumerate(data["changes"]):
        if not isinstance(row, dict) or set(row) != {"from", "to", "minutes"}:
            raise ValueError(f"changes[{index}] 仅需 from、to 和 minutes")
        a, b = identifier(row["from"]), identifier(row["to"])
        if (a != start and a not in targets) or b not in targets or a == b:
            raise ValueError(f"changes[{index}] 端点无效")
        edge = (a, b)
        duration = minutes(row["minutes"])
        if edge not in costs:
            costs[edge] = duration
            first_index[edge] = index
        elif costs[edge] != duration:
            conflicts.setdefault(edge, (first_index[edge], index))
        elif duplicate is None:
            duplicate = index
    # Finish validating every row before classifying repeated edges.
    if duplicate is not None and not conflicts:
        raise ValueError(f"changes[{duplicate}] 有向换模记录同值重复")
    return start, molds, costs, conflicts


def shortest(start, molds, costs):
    # Sorted indices preserve ID order. Each layer adds exactly one mold.
    states = {(1 << i, i): (costs[start, m], (i,))
              for i, m in enumerate(molds) if (start, m) in costs}
    outgoing = [[(1 << j, j, costs[a, b]) for j, b in enumerate(molds)
                 if (a, b) in costs] for a in molds]
    for _ in range(1, len(molds)):
        following = {}
        for (mask, last), (total, path) in states.items():
            for bit, j, duration in outgoing[last]:
                if mask & bit:
                    continue
                key = (mask | bit, j)
                candidate = (total + duration, path + (j,))
                if key not in following or candidate < following[key]:
                    following[key] = candidate
        states = following
        if not states:
            break
    return min(states.values(), default=None)


def calculate(data):
    start, molds, costs, conflicts = validate(data)
    alerts = []
    report = dict(title=TITLE, policy="拟议 / PENDING_POLICY_PARAM", max_molds=int(LIMIT),
                  disclaimer=NOTICE, initial_mold=start, required_count=len(molds),
                  missing=[], path=[], steps=[], total_minutes=None, alerts=alerts)

    def critical(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))

    if conflicts:
        for first, other in conflicts.values():
            critical("CONFLICTING_TRANSITION",
                     f"changes[{first}] 与 changes[{other}] 同一有向换模时间冲突，未求解。")
        raise TransitionConflict(report)
    if Decimal(len(molds)) > LIMIT:
        critical("TOO_MANY_MOLDS", f"待换模具超过 {LIMIT} 套，未检查缺边或求解。")
        return report
    report["missing"] = [{"from": a, "to": b} for a in [start, *molds] for b in molds
                         if a != b and (a, b) not in costs]
    if report["missing"]:
        critical("MISSING_TRANSITION", "缺少有向时间，仅在已知换模记录内求最短路径。")

    # Allow for mixed scales, carry from up to 15 terms and two output places.
    with localcontext() as ctx:
        ctx.Emax = MAX_EMAX
        ctx.Emin = MIN_EMIN
        whole = max((v.adjusted() + 1 for v in costs.values()), default=1)
        fraction = max((-v.as_tuple().exponent for v in costs.values()), default=0)
        ctx.prec = max(34, max(whole, 1) + max(fraction, 2) + 2)
        ctx.rounding = ROUND_HALF_UP
        best = shortest(start, molds, costs)
        if best is None:
            critical("NO_PATH", "已知记录无法串联全部待换模具。")
            return report

        def display(value):
            return format(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")

        total, indices = best
        path = [start] + [molds[i] for i in indices]
        report["path"] = path
        report["total_minutes"] = display(total)
        report["steps"] = [dict({"from": a, "to": b}, minutes=display(costs[a, b]))
                           for a, b in zip(path, path[1:])]
    return report


def render_markdown(report):
    def label(value):
        return re.sub(r"([\\|*_~\[\]\x60])", r"\\\1", html.escape(value))

    lines = [f"# {TITLE}", "", report["disclaimer"],
             f"\n待换 {report['required_count']} 套，上限 {report['max_molds']} 套（{report['policy']}）。",
             "", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    for edge in report["missing"]:
        lines.append(f"- 缺失 {label(edge['from'])} → {label(edge['to'])}")
    lines.extend(["", "## 开放路径", ""])
    if report["path"]:
        lines += [" → ".join(map(label, report["path"])),
                  f"\n最短停机 **{report['total_minutes']} 分钟**（按未舍入时间合计）。",
                  "", "|从|到|分钟|", "|---|---|---:|"]
        for row in report["steps"]:
            lines.append(f"|{label(row['from'])}|{label(row['to'])}|{row['minutes']}|")
    else:
        lines.append(f"起始模具 {label(report['initial_mold'])}，无测算结果。")
    return "\n".join(lines)


def demo():
    return {"initial_mold": "原模", "required_molds": ["模甲", "模乙", "模丙"],
            "changes": [{"from": a, "to": b, "minutes": t} for a, b, t in [
                ("原模", "模甲", "6"), ("原模", "模乙", "8"), ("原模", "模丙", "10"),
                ("模甲", "模乙", "4.125"), ("模甲", "模丙", "9"), ("模乙", "模甲", "7"),
                ("模乙", "模丙", "5.25"), ("模丙", "模乙", "6")]]}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else read_data(args.input))
    except TransitionConflict as exc:
        report = exc.report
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
