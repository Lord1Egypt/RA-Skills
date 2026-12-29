#!/usr/bin/env python3
"""铁路货车双支点静载工作表。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "铁路货车轴重与装载偏心核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作静载核算辅助工具，须经专业复核，不构成最终审计结论或放行依据。"
ZERO = D("0")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", raw):
        raise ValueError("须为普通十进制数，整数部分最多18位，小数最多6位")
    return D(raw)


def number(obj, key, *, positive=False):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    n = token(str(value))
    if positive and n <= ZERO:
        raise ValueError(f"{key} 须大于零")
    return n or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def rows(value, key, minimum, maximum):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{key} 须为长度 {minimum} 至 {maximum} 的数组")
    return value


def identifier(obj, seen):
    name = obj["id"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", name):
        raise ValueError("id 须为1至64位汉字、英文字母、数字、下划线或短横线")
    if name in seen:
        raise ValueError(f"id 重复 {name}")
    seen.add(name)
    return name


def show(n):
    rounded = n.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def bogie(obj):
    fields(obj, "x_m shares")
    shares = [number({"share": s}, "share", positive=True)
              for s in rows(obj["shares"], "shares", 1, 32)]
    if sum(shares, ZERO) != D("1"):
        raise ValueError("每个转向架的轴分配比例之和须恰为1")
    return number(obj, "x_m"), shares


def wagon(obj, seen):
    fields(obj, "id tare cargo a b axle_limit_t offset_limit_mm")
    name = identifier(obj, seen)
    xa, sa = bogie(obj["a"])
    xb, sb = bogie(obj["b"])
    span = xb - xa
    if span <= ZERO:
        raise ValueError("支点坐标须满足 a.x_m < b.x_m")
    limit = number(obj, "axle_limit_t", positive=True)
    offset = number(obj, "offset_limit_mm")
    if offset < ZERO:
        raise ValueError("偏心限值不能为负")

    mass = ma = mb = transverse = ZERO
    cargo_ids = set()
    cargo = rows(obj["cargo"], "cargo", 0, 10000)
    for i, part in enumerate([obj["tare"], *cargo]):
        fields(part, "id mass_t x_m y_mm" if i else "mass_t x_m y_mm")
        if i:
            identifier(part, cargo_ids)
        weight = number(part, "mass_t", positive=True)
        x = number(part, "x_m")
        mass += weight
        ma += weight * (x - xa)
        mb += weight * (xb - x)
        transverse += weight * number(part, "y_mm")

    alerts = []

    def flag(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    if abs(transverse) > mass * offset:
        flag("OFFSET", "合成重心横向偏移绝对值超过限值")
    supports = {}
    # 反力乘跨距等于另一支点的力矩。先比较分子，再作展示用除法。
    for label, x, moment, shares in (("a", xa, mb, sa), ("b", xb, ma, sb)):
        if moment < ZERO:
            flag("UPLIFT", f"支点 {label} 理论反力为负，双支承假设失效")
        elif not moment:
            flag("ZERO_REACTION", f"支点 {label} 反力为零，须复核支承状态", "WARNING")
        loads = []
        for index, share in enumerate(shares, 1):
            numerator = moment * share
            if numerator > span * limit:
                flag("AXLE_OVERLOAD", f"转向架 {label} 第{index}轴超过轴重限值")
            loads.append(show(numerator / span))
        supports[label] = dict(x_m=show(x), shares=list(map(show, shares)),
                               reaction_t=show(moment / span), axle_loads_t=loads)
    return dict(id=name, total_t=show(mass), moment_a_tm=show(ma), moment_b_tm=show(mb),
                lateral_moment_tmm=show(transverse), offset_mm=show(transverse / mass),
                axle_limit_t=show(limit), offset_limit_mm=show(offset), **supports, alerts=alerts)


def calculate(data):
    fields(data, "wagons")
    seen = set()
    with localcontext() as ctx:
        # 18位整数、6位小数，最多10001个质量项，保留乘积与累加的全部位数。
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        result = [wagon(w, seen) for w in rows(data["wagons"], "wagons", 1, 1000)]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, wagons=result)


def demo():
    def sample(name, x, y):
        return dict(id=name, tare=dict(mass_t=20, x_m=5, y_mm=0),
                    cargo=[dict(id="货件甲", mass_t=60, x_m=x, y_mm=y)],
                    a=dict(x_m=0, shares=["0.5", "0.5"]),
                    b=dict(x_m=10, shares=["0.5", "0.5"]),
                    axle_limit_t=22, offset_limit_mm=50)
    return dict(wagons=[sample("车甲", 5, 0), sample("车乙", 7, -100)])


def markdown(report):
    lines = [f"# {TITLE}", "", f"规则与限值均为{POLICY}。{NOTICE}",
             "", "数值最多显示六位小数，告警按舍入前数值判定。"]
    for w in report["wagons"]:
        lines += ["", f"## 车辆 `{w['id']}`", "",
                  f"总质量 {w['total_t']} t，轴重限值 {w['axle_limit_t']} t。",
                  f"关于 a、b 的内向质量矩分别为 {w['moment_a_tm']}、{w['moment_b_tm']} t·m。",
                  f"横向质量矩 {w['lateral_moment_tmm']} t·mm，偏心 {w['offset_mm']} mm，"
                  f"绝对值限值 {w['offset_limit_mm']} mm。", "",
                  "|支点|坐标 (m)|理论反力 (t)|分配比例|理论轴重 (t)|", "|---|---:|---:|---|---|"]
        for key in ("a", "b"):
            b = w[key]
            lines.append(f"|{key}|{b['x_m']}|{b['reaction_t']}|{'、'.join(b['shares'])}|"
                         f"{'、'.join(b['axle_loads_t'])}|")
        lines.append("")
        lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in w["alerts"])
        if not w["alerts"]:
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
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警时返回2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    critical = any(a["level"] == "CRITICAL" for w in report["wagons"] for a in w["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
