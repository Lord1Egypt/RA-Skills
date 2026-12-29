#!/usr/bin/env python3
"""电子期刊单次下载成本与续订取舍。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "电子期刊单次下载成本与续订取舍"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助分析，须经专业人员复核，不构成最终审计或续订决定。"
ZERO = D("0")
CENT = D("0.01")
METRICS = ("Total_Item_Requests", "Unique_Item_Requests")


def raw_number(token):
    if len(token) > 64 or "e" in token.lower() or not re.fullmatch(
            r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受最多 64 字符的普通十进制数")
    return D(token)


def number(value, money=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型错误")
    n = raw_number(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or not ZERO <= n < D("1000000000000000000"):
        raise ValueError("数值越界")
    rounded = n.quantize(CENT if money else D("1"), rounding=ROUND_HALF_UP)
    if rounded != n:
        raise ValueError("金额须精确到分，次数和包数须为整数")
    return rounded.copy_abs()


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=raw_number,
                      parse_float=raw_number, parse_constant=raw_number,
                      object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def rows(value, minimum, maximum):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"数组长度须在 {minimum} 至 {maximum} 之间")
    return value


def identifier(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 64 or not all(
            c.isalnum() or c in "._-" for c in value):
        raise ValueError("标识符须为 1 至 64 位字母、数字、点、横线或下划线")
    return value


def titles(values, minimum=0):
    ids = {identifier(v) for v in rows(values, minimum, 5000)}
    if len(ids) != len(values):
        raise ValueError("刊号重复")
    return sorted(ids)


def month(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"(?!0000)[0-9]{4}-(?:0[1-9]|1[0-2])", value):
        raise ValueError("月份须为有效 YYYY-MM")
    return value


def metric(value):
    if value not in METRICS:
        raise ValueError("请求类型无效")
    return value


def unit_cost(cost, count):
    return (cost / count).quantize(CENT, rounding=ROUND_HALF_UP) if count else None


def select(packages, masks, usage, mandatory, budget, limit):
    # For each mask, sum requests from titles whose providers are a subset
    # of that mask. The complement of a selection gives its uncovered usage.
    size = 1 << len(packages)
    missed = [ZERO] * size
    missing_required = [False] * size
    for title, count in usage.items():
        missed[masks.get(title, 0)] += count
    for title in mandatory:
        missing_required[masks.get(title, 0)] = True
    for i in range(len(packages)):
        bit = 1 << i
        for mask in range(size):
            if mask & bit:
                missed[mask] += missed[mask ^ bit]
                missing_required[mask] |= missing_required[mask ^ bit]

    best = None
    for mask in range(size):
        complement = (size - 1) ^ mask
        if missing_required[complement] or D(mask.bit_count()) > limit:
            continue
        chosen = [p for i, p in enumerate(packages) if mask & (1 << i)]
        cost = sum((p["cost"] for p in chosen), D("0.00"))
        if cost > budget:
            continue
        count = missed[-1] - missed[complement]
        key = (-count, cost, len(chosen), [p["id"] for p in chosen])
        if best is None or key < best:
            best = key
    if best is None:
        return None
    negative_count, cost, _, ids = best
    covered = sorted({t for p in packages if p["id"] in ids for t in p["titles"]})
    return dict(ids=ids, titles=covered, cost=cost, requests=-negative_count,
                cost_per_request=unit_cost(cost, -negative_count))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return analyze(data)


def analyze(data):
    fields(data, "start end metric budget max_packages mandatory reports packages")
    start, end = month(data["start"]), month(data["end"])
    if start > end:
        raise ValueError("起始月晚于结束月")
    target = metric(data["metric"])
    budget = number(data["budget"], money=True)
    limit = number(data["max_packages"])
    if limit > D("16"):
        raise ValueError("最多选择 16 个包")
    mandatory = titles(data["mandatory"])
    normalized = {}
    usage = {}
    for row in rows(data["reports"], 1, 100000):
        fields(row, "title month metric requests")
        title, period, kind = identifier(row["title"]), month(row["month"]), metric(row["metric"])
        key = title, period, kind
        if key in normalized:
            raise ValueError("刊号、月份、请求类型组合重复")
        count = number(row["requests"])
        normalized[key] = count
        if start <= period <= end and kind == target:
            usage[title] = usage.get(title, ZERO) + count
    if not usage:
        raise ValueError("分析期内无目标类型记录")

    packages = []
    seen = set()
    for item in rows(data["packages"], 1, 16):
        fields(item, "id cost titles")
        pid = identifier(item["id"])
        if pid in seen:
            raise ValueError("包标识符重复")
        seen.add(pid)
        members = titles(item["titles"], 1)
        cost = number(item["cost"], money=True)
        count = sum((usage.get(t, ZERO) for t in members), ZERO)
        packages.append(dict(id=pid, titles=members, cost=cost, requests=count,
                             cost_per_request=unit_cost(cost, count)))
    packages.sort(key=lambda p: p["id"])
    masks, providers = {}, {}
    alerts = []
    for i, package in enumerate(packages):
        for title in package["titles"]:
            masks[title] = masks.get(title, 0) | (1 << i)
            providers.setdefault(title, []).append(package["id"])
        if not package["requests"]:
            alerts.append(dict(level="WARNING", code="ZERO_USAGE", message=f"包 {package['id']} 无有效请求"))
    overlap = {t: providers[t] for t in sorted(providers) if len(providers[t]) > 1}
    if overlap:
        alerts.append(dict(level="WARNING", code="OVERLAP", message="候选包存在重复覆盖"))
    missing = sorted(providers.keys() - usage.keys())
    if missing:
        alerts.append(dict(level="WARNING", code="NO_DATA", message="部分刊无目标记录，暂按零计"))
    selection = select(packages, masks, usage, mandatory, budget, limit)
    if selection is None:
        alerts.append(dict(level="CRITICAL", code="INFEASIBLE",
                           message="无组合可同时满足预算、包数和必保刊约束"))
    reports = [dict(title=t, month=m, metric=k, requests=n,
                    eligible=start <= m <= end and k == target)
               for (t, m, k), n in sorted(normalized.items())]
    return dict(policy=POLICY, disclaimer=NOTICE, start=start, end=end, metric=target,
                budget=budget, max_packages=limit, mandatory=mandatory, reports=reports,
                packages=packages, overlap=overlap, missing=missing, selection=selection,
                alerts=alerts)


def demo():
    kind = METRICS[0]
    return dict(start="2025-01", end="2025-02", metric=kind, budget=900,
                max_packages=2, mandatory=["J1", "J3"],
                reports=[dict(title="J1", month="2025-01", metric=kind, requests=120),
                         dict(title="J2", month="2025-02", metric=kind, requests=80),
                         dict(title="J2", month="2025-02", metric=METRICS[1], requests=60),
                         dict(title="J3", month="2025-01", metric=kind, requests=35)],
                packages=[dict(id="A", cost=600, titles=["J1", "J2"]),
                          dict(id="B", cost=500, titles=["J2", "J3"])])


def markdown(r):
    def show(values):
        return "、".join(f"`{v}`" for v in values) or "无"

    def rate(item):
        return item["cost_per_request"] if item["cost_per_request"] is not None else "不可计算"

    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"全部规则和参数均为{POLICY}。",
             "", f"{r['start']} 至 {r['end']}，{r['metric']}，预算 {r['budget']} 元，"
             f"最多 {r['max_packages']} 包，必保刊 {show(r['mandatory'])}。", "", "## 续订组合", ""]
    s = r["selection"]
    if s is None:
        lines.append("无可行组合。")
    else:
        lines.append(f"入选包 {show(s['ids'])}，覆盖刊 {show(s['titles'])}，合计 {s['cost']} 元，"
                     f"去重请求 {s['requests']} 次，元/次 {rate(s)}。")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 候选包", "", "|包|刊号|成本（元）|请求|元/次|", "|---|---|---:|---:|---:|"]
    for p in r["packages"]:
        lines.append(f"|{show([p['id']])}|{show(p['titles'])}|{p['cost']}|{p['requests']}|{rate(p)}|")
    lines += ["", f"缺少目标记录的刊号 {show(r['missing'])}", "", "## 重复覆盖", ""]
    lines.extend(f"- {show([t])} 对应 {show(ids)}" for t, ids in r["overlap"].items())
    if not r["overlap"]:
        lines.append("无。")
    lines += ["", "## 规范化记录", "", "|刊号|月份|请求类型|次数|纳入|", "|---|---|---|---:|---|"]
    for row in r["reports"]:
        lines.append(f"|{show([row['title']])}|{row['month']}|{row['metric']}|"
                     f"{row['requests']}|{'是' if row['eligible'] else '否'}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请使用 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else load(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, default=str, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
