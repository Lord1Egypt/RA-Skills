#!/usr/bin/env python3
"""铁路曲线附加阻力核算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "铁路曲线附加阻力核算"
ZERO = D("0")
SCALE = D("0.000001")
MAX_ARCS = 128


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,12})?", str(value)):
        raise ValueError(f"{key} 格式无效，整数最多24位，小数最多12位，禁止指数")
    n = D(value)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


class NumericToken(str):
    """Preserve the original spelling without accepting a number as an ID."""


def raw_number(token):
    if "e" in token.lower():
        raise ValueError("禁止科学计数法")
    number(token)
    return NumericToken(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(path):
    source = (sys.stdin.buffer.read().decode("utf-8-sig") if str(path) == "-"
              else path.read_text(encoding="utf-8-sig"))
    return json.loads(source, parse_int=raw_number,
                      parse_float=raw_number, parse_constant=raw_number,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required.split()) <= obj.keys() <= set(required.split()).union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def plain(value):
    s = format(value or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(top, bottom):
    # Keep the exact remainder through the half-unit decision, including repeating ratios.
    units, remainder = divmod(top, bottom * SCALE)
    if remainder * D(2) >= bottom * SCALE:
        units += D(1)
    return format((units * SCALE).quantize(SCALE, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    fields(data, "train_length_m mass_t curves resistance_constant front_positions_m",
           ("force_limit_n",))
    length = number(data["train_length_m"], "train_length_m")
    mass = number(data["mass_t"], "mass_t")
    constant = number(data["resistance_constant"], "resistance_constant")
    limit = number(data["force_limit_n"], "force_limit_n") if "force_limit_n" in data else None
    if not mass or not constant:
        raise ValueError("质量和阻力常数必须为正")
    for key, cap in (("curves", MAX_ARCS), ("front_positions_m", 1000)):
        if not isinstance(data[key], list) or not 1 <= len(data[key]) <= cap:
            raise ValueError(f"{key} 需要 1 至 {cap} 项")
    fronts = [number(x, "front_positions_m") for x in data["front_positions_m"]]
    if any(a >= b for a, b in zip(fronts, fronts[1:])):
        raise ValueError("车头里程必须严格递增")

    report = dict(policy="拟议 / PENDING_POLICY_PARAM",
                  disclaimer="仅供辅助核算，不作为最终审计或行车依据。",
                  force_limit_n=None if limit is None else plain(limit),
                  alerts=[], positions=[], maximum=None)

    def critical(code, message):
        report["alerts"].append(dict(level="CRITICAL", code=code, message=message))

    if not length:
        critical("ZERO_TRAIN_LENGTH", "列车长度为零")
    ids = set()
    arcs = []
    for row in data["curves"]:
        fields(row, "id start_m end_m radius_m")
        name = row["id"]
        if type(name) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name) or name in ids:
            raise ValueError("曲线 ID 格式错误或重复")
        ids.add(name)
        start, end, radius = (number(row[k], k) for k in ("start_m", "end_m", "radius_m"))
        if start > end or not radius:
            raise ValueError("起点不得大于终点，半径须为正")
        if start == end:
            critical("ZERO_ARC_LENGTH", f"曲线 {name} 长度为零")
        else:
            arcs.append((start, end, name, radius))
    arcs.sort()
    for i, (_, end, name, _) in enumerate(arcs):
        for start, _, other, _ in arcs[i+1:]:
            if start >= end:
                break
            critical("OVERLAP", f"曲线 {name} 与 {other} 重叠")
    if report["alerts"]:
        return report

    with localcontext() as ctx:
        # Each input has at most 36 digits. Reserve extra factors for mass, length,
        # constant, scale and summation. All samples share one exact denominator.
        ctx.prec = 36 * (len(arcs) + 6)
        ctx.rounding = ROUND_HALF_UP
        product = D(1)
        for _, _, _, radius in arcs:
            product *= radius
        weights = [constant * (product / radius) for _, _, _, radius in arcs]
        denominator = product * length
        peak = None
        for front in fronts:
            rear = front - length
            occupied = []
            total = ZERO
            for (start, end, name, _), weight in zip(arcs, weights):
                span = min(end, front) - max(start, rear)
                if span > ZERO:
                    total += span * weight
                    occupied.append(dict(id=name, length_m=plain(span),
                                         fraction=rounded(span, length)))
            force = total * mass
            sample = dict(front_m=plain(front), occupied=occupied,
                          resistance_n_per_t=rounded(total, denominator),
                          force_n=rounded(force, denominator))
            report["positions"].append(sample)
            if peak is None or force > peak:
                peak = force
                report["maximum"] = dict(front_m=sample["front_m"], force_n=sample["force_n"])
        if limit is not None and peak > limit * denominator:
            critical("FORCE_LIMIT", "未舍入峰值超过拟议力限值")
    return report


def demo():
    return dict(train_length_m=200, mass_t=800, resistance_constant=6000, force_limit_n=7000,
                curves=[dict(id="A", start_m=100, end_m=200, radius_m=600),
                        dict(id="B", start_m=200, end_m=400, radius_m=500)],
                front_positions_m=[0, 200, 300, 400, 600])


def markdown(r):
    limit = r["force_limit_n"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"参数状态：{r['policy']}",
             "力限值：" + ("未设置" if limit is None else f"{limit} N"), "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    peak = r["maximum"]
    if peak is None:
        return "\n".join(lines + ["", "几何数据冲突，暂停核算。"])
    lines += ["", f"采样峰值 **{peak['force_n']} N**，首次出现于车头里程 {peak['front_m']} m。",
              "", "|车头里程 (m)|曲线、占长 (m) 与占比|单位阻力 (N/t)|附加力 (N)|",
              "|---:|---|---:|---:|"]
    for p in r["positions"]:
        detail = "、".join(f"`{a['id']}` {a['length_m']} ({a['fraction']})" for a in p["occupied"])
        lines.append(f"|{p['front_m']}|{detail or '无'}|{p['resistance_n_per_t']}|{p['force_n']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=Path)
    src.add_argument("--demo", action="store_true")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        r = calculate(demo() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(r, ensure_ascii=False, indent=2) if args.format == "json" else markdown(r))
    return 2 if args.strict_exit and r["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
