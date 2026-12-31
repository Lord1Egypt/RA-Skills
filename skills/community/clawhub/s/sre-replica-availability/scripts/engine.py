#!/usr/bin/env python3
"""多副本可用性共因失效测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多副本可用性共因失效测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或可用性承诺。"
ZERO, ONE = D("0"), D("1")
UNIT = D("0.000000000001")
DEMO = {
    "replicas": [{"id": "A", "up": "0.99"}, {"id": "B", "up": "0.98"},
                 {"id": "C", "up": "1"}],
    "common_outage": "0.002", "k": 2, "target": "0.999",
}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要普通十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -32 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制数无效")
        raw = format(value, "f")
    else:
        raw = str(value)
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,64}(?:\.[0-9]{1,32})?", raw):
        raise ValueError("数值格式或位数错误，禁止科学记数法")
    n = D(raw)
    return n if n else ZERO


def probability(value):
    n = number(value)
    if not ZERO <= n <= ONE:
        raise ValueError("概率必须在 [0,1] 内")
    return n


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=number,
                      parse_int=number, parse_constant=number, object_pairs_hook=unique_object)


def validate(data):
    required = {"replicas", "common_outage", "k"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"target"}:
        raise ValueError("需要 replicas、common_outage、k，仅可选 target")
    rows = data["replicas"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 200:
        raise ValueError("需要 1 至 200 个副本")
    k = number(data["k"])
    if not ONE <= k <= len(rows) or k != k.to_integral_value():
        raise ValueError("k 必须是 1 至副本数之间的整数")
    replicas = {}
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {"id", "up"}:
            raise ValueError("副本必须且只能包含 id、up")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]{1,64}", key):
            raise ValueError("副本 id 格式无效")
        if key in replicas:
            raise ValueError("副本 id 重复")
        replicas[key] = probability(row["up"])
    target = probability(data["target"]) if "target" in data else None
    return replicas, int(k), probability(data["common_outage"]), target


def convolve(mass, up):
    result = [ZERO] * (len(mass) + 1)
    down = ONE - up
    for live, weight in enumerate(mass):
        result[live] += weight * down
        result[live + 1] += weight * up
    return result


def fixed(n):
    return format(n.quantize(UNIT, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    replicas, k, outage, target = validate(data)
    with localcontext() as ctx:
        # 每次乘法最多增加相应因子的小数位数，各概率和不超过 1。
        ctx.prec = 34 + sum(-p.as_tuple().exponent for p in (*replicas.values(), outage))
        ctx.rounding = ROUND_HALF_UP
        survival = ONE - outage
        prefixes = [[ONE]]
        for up in replicas.values():
            prefixes.append(convolve(prefixes[-1], up))
        mass = prefixes[-1]
        tail = sum(mass[k:], ZERO)
        available = survival * tail

        # 仅当其他副本恰有 k-1 个在线时，该副本从离线变为在线才改变结果。
        suffix = [ONE]
        replacements = []
        for key, up in reversed(replicas.items()):
            prefixes.pop()
            left = prefixes[-1]
            pivotal = sum((left[j] * suffix[k - 1 - j]
                           for j in range(max(0, k - len(suffix)), min(k, len(left)))), ZERO)
            gain = survival * (ONE - up) * pivotal
            replacements.append(dict(id=key, up=format(up, "f"), gain=fixed(gain),
                                     availability_if_perfect=fixed(available + gain)))
            suffix = convolve(suffix, up)

        alerts = []
        if target is not None and available < target:
            alerts.append(dict(level="CRITICAL", code="BELOW_TARGET", message="可用性低于拟议目标"))
        if not available:
            alerts.append(dict(level="CRITICAL", code="UNREACHABLE", message="无法满足在线数要求"))
        elif target is not None and available == target:
            alerts.append(dict(level="WARNING", code="AT_TARGET", message="恰好达到拟议目标，无余量"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, k=k,
                    common_outage=format(outage, "f"),
                    target=None if target is None else format(target, "f"),
                    independent_mass=[fixed(p) for p in mass],
                    independent_availability=fixed(tail), availability=fixed(available),
                    replacements=replacements[::-1], alerts=alerts)


def markdown(r):
    target = r["target"] if r["target"] is not None else "未设置"
    lines = [f"# {TITLE}", "", NOTICE, "", f"在线数要求与目标均为{POLICY}。",
             f"至少 {r['k']} 个在线，共因中断概率 {r['common_outage']}，目标 {target}。",
             "", f"无共因中断时达标概率 {r['independent_availability']}，"
             f"综合可用性 **{r['availability']}**。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 单副本独立在线概率提升至 1（保留共因中断）", "",
              "|副本|原概率|替换后可用性|绝对增益|", "|---|---:|---:|---:|"]
    lines.extend(f"|《{x['id']}》|{x['up']}|{x['availability_if_perfect']}|{x['gain']}|"
                 for x in r["replacements"])
    lines += ["", "## 无共因中断时的在线数分布", "", "|在线数|概率|", "|---:|---:|"]
    lines.extend(f"|{i}|{p}|" for i, p in enumerate(r["independent_mass"]))
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = calculate(DEMO if args.demo else load_data(args.input))
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件读取、编码、嵌套深度或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
