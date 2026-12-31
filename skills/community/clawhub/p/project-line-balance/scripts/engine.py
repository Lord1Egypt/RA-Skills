#!/usr/bin/env python3
"""重复施工流水节拍错位核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "重复施工流水节拍错位核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供施工排程辅助核算，不构成最终审计结论。"
ZERO = D("0")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值须为普通十进制数或数字字符串")
    token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多30位，小数部分最多12位")
    n = D(token)
    if n < ZERO:
        raise ValueError("数值不能为负")
    return n if n else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    # 保留原始词法形式，避免小数被转换为指数形式。
    def token(raw_number):
        number(raw_number)
        return raw_number

    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填项为 " + ", ".join(sorted(required)))


def fmt(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    with localcontext() as ctx:
        # 30 位整数 + 12 位小数，另留累加位，整个排程不提前舍入。
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return schedule(data)


def schedule(data):
    fields(data, {"unit_count", "crews"}, {"deadline"})
    count = number(data["unit_count"])
    if not count or count != count.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError("unit_count 须为正整数")
    crews = data["crews"]
    if not isinstance(crews, list) or not crews:
        raise ValueError("crews 须为非空数组")
    deadline = number(data["deadline"]) if "deadline" in data else None
    seen = set()
    rows = []
    previous = []
    for crew in crews:
        fields(crew, {"id", "durations", "buffer"})
        name = crew["id"]
        if not isinstance(name, str) or not re.fullmatch(
                r"[A-Za-z_\u4e00-\u9fff][A-Za-z0-9_\u4e00-\u9fff-]{0,63}", name):
            raise ValueError("班组 ID 格式无效")
        if name in seen:
            raise ValueError("班组 ID 重复")
        seen.add(name)
        durations = crew["durations"]
        if not isinstance(durations, list) or D(len(durations)) != count:
            raise ValueError("每个班组的 durations 必须逐项覆盖全部单元")
        buffer = number(crew["buffer"])
        if not previous and buffer:
            raise ValueError("首班组无前序，buffer 必须为零")

        local = [ZERO]
        for duration in durations:
            local.append(local[-1] + number(duration))
        # 前序完工已是项目绝对偏移，不能再叠加前序开工。
        bounds = [finish + buffer - start for finish, start in zip(previous, local)]
        offset = max(bounds, default=ZERO)
        controls = [i for i, bound in enumerate(bounds, 1) if bound == offset]
        previous = [offset + end for end in local[1:]]
        units = [dict(unit=i, start=fmt(offset + start), finish=fmt(end))
                 for i, (start, end) in enumerate(zip(local, previous), 1)]
        rows.append(dict(id=name, buffer=fmt(buffer), start=fmt(offset),
                         finish=fmt(previous[-1]), controlling_units=controls, units=units))

    completion = previous[-1]
    alerts = []
    if deadline is not None and completion >= deadline:
        if completion > deadline:
            alerts.append(dict(level="CRITICAL", code="DEADLINE_EXCEEDED",
                               message=f"超出拟议工期 {fmt(completion - deadline)} 天。"))
        else:
            alerts.append(dict(level="WARNING", code="DEADLINE_REACHED",
                               message="恰好达到拟议工期，无剩余时间。"))
    return dict(policy=POLICY, disclaimer=NOTICE, unit_count=int(count), crews=rows,
                completion=fmt(completion), deadline=None if deadline is None else fmt(deadline),
                alerts=alerts)


def build_demo_data():
    return dict(unit_count=3, deadline=14, crews=[
        dict(id="甲组", durations=[2, 5, 1], buffer=0),
        dict(id="乙组", durations=[3, 1, 2], buffer=1),
        dict(id="丙组", durations=[2, 2, 2], buffer="0.5"),
    ])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", r["policy"], "",
             f"共 {r['unit_count']} 个单元。自第 0 天起算，完工偏移 {r['completion']} 天。",
             "拟议工期未设置。" if r["deadline"] is None else f"拟议工期 {r['deadline']} 天。",
             "", "## 工期提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 班组连续作业计划（天）", "",
              "|班组|交接缓冲|开工|完工|控制单元|", "|---|---:|---:|---:|---|"]
    for c in r["crews"]:
        controls = "、".join(map(str, c["controlling_units"])) or "无前序"
        lines.append(f"|`{c['id']}`|{c['buffer']}|{c['start']}|{c['finish']}|{controls}|")
    lines += ["", "## 单元偏移（天）", "", "|班组|单元|开工|完工|", "|---|---:|---:|---:|"]
    for c in r["crews"]:
        lines.extend(f"|`{c['id']}`|{u['unit']}|{u['start']}|{u['finish']}|"
                     for u in c["units"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="工期超限时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
