#!/usr/bin/env python3
"""离线估算测试分片、重跑与整组隔离的影响。"""
import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "测试分片与不稳定用例隔离收益"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须由专业人员复核，不构成最终审计结论。"
CONFLICT_MESSAGE = "组 {} 无共同兼容执行器"
ZERO = D("0")
MINUTE = D("0.000001")
CENT = D("0.01")


def raw_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", token):
        raise ValueError("须使用普通十进制数，整数最多16位，小数最多6位")
    return D(token)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def decode(source):
    return json.loads(source, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def number(value, key, *, count=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    n = raw_number(str(value))
    if n < ZERO or (positive and not n) or (count and n != n.to_integral_value()):
        raise ValueError(f"{key} 范围或整数约束不符")
    return n if n else ZERO


def show(n):
    return format(n.normalize(), "f") if n else "0"


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"需要且仅允许字段 {keys}")


def array(value, key, empty=False):
    if not isinstance(value, list) or (not empty and not value):
        raise ValueError(f"{key} 数组缺失、为空或类型错误")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value):
        raise ValueError("标识符无效")
    return value


def ids(values, key, empty=False):
    result = {identifier(v) for v in array(values, key, empty)}
    if len(result) != len(values):
        raise ValueError(f"{key} 标识符重复")
    return result


def prepare(data):
    fields(data, "runners tests quarantine max_excluded")
    limit = number(data["max_excluded"], "max_excluded", count=True)
    requested = ids(data["quarantine"], "quarantine", empty=True)
    rates = {}
    for runner in array(data["runners"], "runners"):
        fields(runner, "id fee_per_minute")
        rid = identifier(runner["id"])
        if rid in rates:
            raise ValueError("执行器重复")
        rates[rid] = number(runner["fee_per_minute"], "fee_per_minute")

    groups = {}
    seen = set()
    for test in array(data["tests"], "tests"):
        fields(test, "id group compatible minutes runs retries")
        tid = identifier(test["id"])
        if tid in seen:
            raise ValueError("用例重复")
        seen.add(tid)
        gid = identifier(test["group"])
        allowed = ids(test["compatible"], "compatible")
        if not allowed <= rates.keys():
            raise ValueError("引用未知执行器")
        base = number(test["minutes"], "minutes", positive=True)
        runs = number(test["runs"], "runs", count=True, positive=True)
        retries = number(test["retries"], "retries", count=True)
        if retries > runs:
            raise ValueError("单次重跑模型要求 retries 不超过 runs")
        extra = (base * retries / runs).quantize(MINUTE, rounding=ROUND_HALF_UP)
        if gid not in groups:
            groups[gid] = dict(members=[], allowed=allowed, repeat=ZERO, duration=ZERO)
        group = groups[gid]
        group["members"].append(tid)
        group["allowed"] &= allowed
        group["repeat"] += extra
        group["duration"] += base + extra
    if not requested <= seen:
        raise ValueError("隔离清单引用未知用例")
    return groups, rates, requested, limit


def schedule(groups, rates, order):
    if any(not groups[g]["allowed"] for g in order):
        return None
    ready = dict.fromkeys(rates, ZERO)
    rows = []
    fee = ZERO
    for gid in order:
        group = groups[gid]
        rid = min(group["allowed"], key=lambda r: (ready[r], r))
        start = ready[rid]
        ready[rid] += group["duration"]
        fee += rates[rid] * group["duration"]
        rows.append(dict(group=gid, runner=rid, start=show(start), end=show(ready[rid])))
    return dict(completion_minutes=show(max(ready.values())),
                fee=show(fee.quantize(CENT, rounding=ROUND_HALF_UP)), assignments=rows)


def calculate(data):
    with localcontext(Context(prec=80, rounding=ROUND_HALF_UP)):
        return compare(*prepare(data))


def compare(groups, rates, requested, limit):
    order = sorted(groups, key=lambda g: (-groups[g]["duration"], g))
    details, retained, excluded, alerts = [], [], [], []
    for gid in order:
        group = groups[gid]
        members = sorted(group["members"])
        eligible = sorted(group["allowed"])
        details.append(dict(group=gid, tests=members, compatible=eligible,
                            repeat_minutes=show(group["repeat"]), minutes=show(group["duration"])))
        if not eligible:
            alerts.append(dict(level="CRITICAL", code="NO_COMMON_RUNNER",
                               message=CONFLICT_MESSAGE.format(gid)))
        if requested.intersection(members):
            for tid in members:
                excluded.append(dict(test=tid, group=gid, reason="requested" if tid in requested else "linked"))
        else:
            retained.append(gid)
    if excluded:
        over = D(len(excluded)) > limit
        alerts.append(dict(level="CRITICAL" if over else "WARNING",
                           code="LIMIT_EXCEEDED" if over else "COVERAGE_LOSS",
                           message="排除用例数超过拟议上限" if over else "存在覆盖损失，未超过拟议上限"))
    before = schedule(groups, rates, order)
    after = schedule(groups, rates, retained)
    savings = None
    if before and after:
        savings = {key: show(D(before[key]) - D(after[key])) for key in ("completion_minutes", "fee")}
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, max_excluded=show(limit),
                groups=details, before=before, after=after, savings=savings,
                excluded=excluded, alerts=alerts)


def demo():
    return dict(runners=[dict(id="A", fee_per_minute="0.25"), dict(id="B", fee_per_minute="0.15")],
                tests=[dict(id="重连", group="会话", compatible=["A", "B"], minutes=6, runs=20, retries=5),
                       dict(id="登出", group="会话", compatible=["B"], minutes=1, runs=20, retries=0),
                       dict(id="检索", group="索引", compatible=["A", "B"], minutes=4, runs=20, retries=1),
                       dict(id="导入", group="文件", compatible=["A"], minutes=3, runs=20, retries=0)],
                quarantine=["重连"], max_excluded=1)


def md_id(value):
    # identifier() excludes backticks, table separators and whitespace.
    return f"`{value}`"


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"排程、计费与隔离规则均为{POLICY}。"
             f"排除上限 {report['max_excluded']} 条，实际排除 {len(report['excluded'])} 条。",
             "", "## 风险提示", ""]
    conflicts = {CONFLICT_MESSAGE.format(g["group"]): CONFLICT_MESSAGE.format(md_id(g["group"]))
                 for g in report["groups"] if not g["compatible"]}
    for a in report["alerts"]:
        message = conflicts.get(a["message"], a["message"])
        lines.append(f"- **{a['level']}** {a['code']} {message}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 方案对比", "", "|方案|完工分钟|费用（元）|", "|---|---:|---:|"]
    for key, name in (("before", "隔离前"), ("after", "隔离后"), ("savings", "节省（前减后）")):
        s = report[key]
        lines.append(f"|{name}|{s['completion_minutes']}|{s['fee']}|" if s else f"|{name}|不可计算|不可计算|")
    lines += ["", "## 排除覆盖", ""]
    for e in report["excluded"]:
        reason = "提议隔离" if e["reason"] == "requested" else "同组连带"
        lines.append(f"- {md_id(e['test'])}（组 {md_id(e['group'])}，{reason}）")
    if not report["excluded"]:
        lines.append("无。")
    lines += ["", "## 分组估算（分钟）", "", "|组|用例|兼容执行器|重跑|含重跑总计|", "|---|---|---|---:|---:|"]
    for g in report["groups"]:
        tests = "、".join(map(md_id, g["tests"]))
        runners = "、".join(map(md_id, g["compatible"])) or "无"
        lines.append(f"|{md_id(g['group'])}|{tests}|{runners}|"
                     f"{g['repeat_minutes']}|{g['minutes']}|")
    for key, name in (("before", "隔离前"), ("after", "隔离后")):
        s = report[key]
        lines += ["", f"## {name}排程（分钟）", ""]
        if not s or not s["assignments"]:
            lines.append("不可排程。" if not s else "无剩余用例。")
            continue
        lines += ["|组|执行器|开始|结束|", "|---|---|---:|---:|"]
        lines.extend(f"|{md_id(a['group'])}|{md_id(a['runner'])}|{a['start']}|{a['end']}|"
                     for a in s["assignments"])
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
