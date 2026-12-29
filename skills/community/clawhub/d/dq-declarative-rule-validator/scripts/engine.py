#!/usr/bin/env python3
"""声明式数据质量规则批量体检器。"""

import argparse
from collections import Counter
from datetime import date, datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
import operator
from pathlib import Path
import re
import sys

TITLE = "声明式数据质量规则引擎（完整性/唯一性/值域/正则/引用一致性/新鲜度）批量体检器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供数据质量辅助检查，摘要凭证不构成最终审计结论。"
HUNDRED = D(100)
SPECS = {
    "not_null": ("完整性", "column"),
    "unique": ("唯一性", "columns"),
    "range": ("有效性", "column min max"),
    "enum": ("有效性", "column allowed"),
    "regex": ("有效性", "column pattern"),
    "compare": ("一致性", "left op right mode"),
    "foreign_key": ("引用一致性", "column lookup"),
    "freshness": ("新鲜度", "column sla_seconds"),
}
OPS = {"==": operator.eq, "!=": operator.ne, ">=": operator.ge,
       "<=": operator.le, ">": operator.gt, "<": operator.lt}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}
RESERVED = re.compile(
    r"[+-]?(?:s?nan\d*|inf(?:inity)?|(?:\d+(?:\.\d*)?|\.\d+)e[+-]?\d+)", re.I
)
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def reject_reserved(v):
    # Decimal 接受 Unicode 十进制数字并忽略下划线。仅检测时归一化。
    require(not RESERVED.fullmatch(v.strip().replace("_", "")), "不支持非有限值或指数形式")


def name(v):
    require(isinstance(v, str) and re.fullmatch(r"[\w.-]{1,64}", v), "名称无效")
    reject_reserved(v)
    return v


def array(v):
    require(isinstance(v, list) and v, "需要非空数组")
    return v


def number(v):
    require(not isinstance(v, bool) and isinstance(v, (D, int, str)), "需要十进制数")
    if isinstance(v, str):
        require(re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", v), "数字格式错误")
    n = D(v)
    require(n.is_finite() and n.copy_abs() < D("1e24") and n.as_tuple().exponent >= -12,
            "数值越界或小数超过 12 位")
    return n if n else D(0)


def pct(v):
    n = number(v)
    require(0 <= n <= HUNDRED, "百分比越界")
    return n


def plain(n):
    s = format(n if n else D(0), "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def display(numerator, denominator):
    return format((numerator / denominator).quantize(D("0.000001"), rounding=ROUND_HALF_UP), "f")


def scalar(v):
    if v is None:
        return None
    if isinstance(v, str):
        v.encode("utf-8")
        reject_reserved(v)
        return v
    return number(v)


def present(v):
    return v is not None and (not isinstance(v, str) or bool(v.strip()))


def members(items):
    values = [scalar(v) for v in array(items)]
    require(all(map(present, values)) and len(set(values)) == len(values), "集合含空值或重复值")
    return set(values)


def timestamp(v):
    require(isinstance(v, str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", v),
        "时间须为 UTC 整秒")
    return datetime.fromisoformat(v[:-1])


def day(v):
    require(isinstance(v, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", v),
            "日期须为 YYYY-MM-DD")
    return date.fromisoformat(v)


def predicate(rule, columns, lookups):
    kind = rule["type"]
    if kind == "unique":
        keys = [name(k) for k in array(rule["columns"])]
        require(len(set(keys)) == len(keys), "键列重复")
    elif kind == "compare":
        keys = [name(rule["left"]), name(rule["right"])]
        require(rule["mode"] in ("date", "number") and name_op(rule["op"], OPS), "比较配置错误")
        if "arithmetic" in rule:
            extra = rule["arithmetic"]
            fields(extra, "op column")
            require(rule["mode"] == "number" and name_op(extra["op"], ARITH), "算术配置错误")
            keys.append(name(extra["column"]))
    else:
        keys = [name(rule["column"])]
    require(set(keys) <= columns, "规则引用未知列")

    if kind == "range":
        low, high = number(rule["min"]), number(rule["max"])
        require(low <= high, "范围上下界倒置")
        return keys, lambda v: low <= v[0] <= high
    if kind in ("enum", "foreign_key"):
        if kind == "enum":
            pool = members(rule["allowed"])
        else:
            ref = name(rule["lookup"])
            require(ref in lookups, "引用集合不存在")
            pool = lookups[ref]
        return keys, lambda v: v[0] in pool
    if kind == "regex":
        pattern = rule["pattern"]
        require(isinstance(pattern, str) and 0 < len(pattern) <= 256, "正则长度无效")
        pattern.encode("utf-8")
        compiled = re.compile(pattern)
        return keys, lambda v: isinstance(v[0], str) and compiled.fullmatch(v[0]) is not None
    if kind == "compare":
        def compare(values):
            left, right = values[:2]
            if len(values) == 3:
                right = ARITH[extra["op"]](right, values[2])
            return OPS[rule["op"]](left, right)
        return keys, compare
    return keys, None


def name_op(value, choices):
    return isinstance(value, str) and value in choices


def failures(rule, values, check, as_of):
    kind = rule["type"]
    if kind == "freshness":
        sla = number(rule["sla_seconds"])
        require(sla >= 0 and as_of is not None, "新鲜度需要非负 SLA 和 as_of")
        times = [timestamp(v[0]) for v in values]
        latest = max(times)
        require(latest <= as_of, "数据时间晚于 as_of")
        delta = as_of - latest
        lag = D(delta.days) * D(86400) + D(delta.seconds)
        bad = [i for i, t in enumerate(times) if t == latest] if lag > sla else []
        return bad, int(not bad), 1, dict(max_timestamp=latest.isoformat() + "Z",
                                         lag_seconds=plain(lag), sla_seconds=plain(sla))
    counts = Counter(values) if kind == "unique" else None
    bad = []
    for i, v in enumerate(values):
        ok = all(map(present, v))
        if ok and counts is not None:
            ok = counts[v] == 1
        if ok and check:
            ok = check(v)
        if not ok:
            bad.append(i)
    return bad, len(values) - len(bad), len(values), {}


def sample(v):
    if isinstance(v, D):
        return {"number": plain(v)}
    return v


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        return score(data)


def score(data):
    fields(data, "rows rules", "lookups as_of release_threshold")
    threshold = pct(data.get("release_threshold", 95))
    as_of = timestamp(data["as_of"]) if "as_of" in data else None
    pools = data.get("lookups", {})
    require(isinstance(pools, dict), "lookups 必须为对象")
    lookups = {name(k): members(v) for k, v in pools.items()}
    rows, columns = [], set()
    for row in array(data["rows"]):
        require(isinstance(row, dict) and row, "行须为非空对象")
        rows.append({name(k): scalar(v) for k, v in row.items()})
        columns.update(row)

    results, alerts, ids = [], [], set()
    weighted = total = D(0)
    size = D(len(rows))
    for rule in array(data["rules"]):
        require(isinstance(rule, dict) and name_op(rule.get("type"), SPECS), "未知规则类型")
        kind = rule["type"]
        dimension, required = SPECS[kind]
        optional = "blocking weight min_pass_pct" + (" arithmetic" if kind == "compare" else "")
        fields(rule, "id type " + required, optional)
        rid = name(rule["id"])
        require(rid not in ids, "规则 ID 重复")
        ids.add(rid)
        weight = number(rule.get("weight", 1))
        target = pct(rule.get("min_pass_pct", 100))
        blocking = rule.get("blocking", False)
        require(weight > 0 and type(blocking) is bool, "权重须为正，blocking 须为布尔值")
        keys, check = predicate(rule, columns, lookups)
        values = [tuple(row.get(k) for k in keys) for row in rows]
        if kind == "range" or (kind == "compare" and rule["mode"] == "number"):
            values = [tuple(number(v) if present(v) else v for v in row) for row in values]
        elif kind == "compare":
            for row in values:
                for v in row:
                    if present(v):
                        day(v)
            # 已验证的固定宽度日期字符串按字典序即为日期顺序。
        bad, passed, checked, details = failures(rule, values, check, as_of)
        # 所有行规则共用行数分母，整表规则的通过数扩展至同一分母。
        weighted += weight * (size if kind == "freshness" and passed else D(passed))
        total += weight
        numerator = D(passed) * HUNDRED
        level = "PASS"
        if numerator < target * D(checked):
            level = "CRITICAL" if blocking else "WARNING"
            alerts.append(dict(level=level, code="RULE_BREACH", rule_id=rid))
        freq = Counter(values[i] for i in bad)
        results.append(dict(id=rid, type=kind, dimension=dimension, columns=keys,
                            weight=plain(weight), blocking=blocking, min_pass_pct=plain(target),
                            passed=passed, checked=checked, pass_pct=display(numerator, D(checked)),
                            level=level, failed_indices=bad, unexpected=[
                                dict(values=list(map(sample, v)), count=c) for v, c in freq.items()
                            ], **details))
    denominator = size * total
    if weighted * HUNDRED < threshold * denominator:
        alerts.append(dict(level="CRITICAL", code="LOW_SCORE", rule_id=None))
    blocked = any(a["level"] == "CRITICAL" for a in alerts)
    certificate = dict(row_count=len(rows), rule_count=len(results),
                       breached_rules=sum(r["level"] != "PASS" for r in results),
                       score=display(weighted * HUNDRED, denominator),
                       release_threshold=plain(threshold), release=not blocked)
    return dict(policy=POLICY, disclaimer=NOTICE, certificate=certificate, results=results, alerts=alerts)


def markdown_name(value):
    # name() 的白名单不含反引号，单个行内代码标记即可保留原文。
    return f"`{value}`"


def markdown(report):
    c = report["certificate"]
    lines = [f"# {TITLE}", "", f"全部策略参数均为{POLICY}。{NOTICE}", "", "## 摘要凭证", "",
             f"{c['row_count']} 行，{c['rule_count']} 条规则，未达标 {c['breached_rules']} 条。",
             f"质量分 {c['score']}，放行门槛 {c['release_threshold']}，"
             f"**{'放行' if c['release'] else '阻断'}**。", "", "## 告警", ""]
    for a in report["alerts"]:
        message = f"规则 {markdown_name(a['rule_id'])} 未达标" if a["rule_id"] else "质量分低于放行门槛"
        lines.append(f"- {a['level']}　{message}")
    if not report["alerts"]:
        lines.append("无告警。")
    lines += ["", "## 规则明细与失败定位（行号从 0 起）"]
    for r in report["results"]:
        columns = ", ".join(map(markdown_name, r["columns"]))
        lines += ["", f"### {markdown_name(r['id'])} · {r['dimension']} ({r['type']}) · {r['level']}", "",
                  f"列 {columns}，权重 {r['weight']}，"
                  f"阻断规则 {'是' if r['blocking'] else '否'}。",
                  f"通过 {r['passed']}/{r['checked']}，通过率 {r['pass_pct']}%，"
                  f"要求 ≥ {r['min_pass_pct']}%。"]
        if "lag_seconds" in r:
            lines.append(f"最新时间 {r['max_timestamp']}，滞后 {r['lag_seconds']} 秒，"
                         f"SLA {r['sla_seconds']} 秒。")
        if r["failed_indices"]:
            lines += [f"失败行 {r['failed_indices']}，异常值频次如下。", "", "~~~json",
                      json.dumps(r["unexpected"], ensure_ascii=False), "~~~"]
    return "\n".join(lines)


def demo():
    return dict(as_of="2026-01-03T00:00:00Z", lookups={"groups": ["A", "B"]},
                rows=[dict(code="R1", group="A", qty=2, price=3, total=6, status="正常",
                           updated="2026-01-02T23:59:00Z"),
                      dict(code="R2", group="B", qty=4, price=1, total=4, status="正常",
                           updated="2026-01-02T23:00:00Z"),
                      dict(code="R2", group="C", qty=-1, price=2, total=0, status=None,
                           updated="2026-01-02T23:30:00Z")],
                rules=[dict(id="完整", type="not_null", column="status"),
                       dict(id="主键", type="unique", columns=["code"], blocking=True, weight=2),
                       dict(id="数量", type="range", column="qty", min=0, max=100),
                       dict(id="状态", type="enum", column="status", allowed=["正常", "暂停"]),
                       dict(id="编码", type="regex", column="code", pattern="R[0-9]+"),
                       dict(id="金额", type="compare", mode="number", left="total", op="==",
                            right="qty", arithmetic=dict(op="*", column="price")),
                       dict(id="分组", type="foreign_key", column="group", lookup="groups"),
                       dict(id="更新", type="freshness", column="updated", sla_seconds=60)])


def unique_object(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "JSON 键重复")
    return result


def check_controls(value):
    # 在 JSON 解码后检查，既覆盖转义字符，也保留文档本身的缩进和换行。
    if isinstance(value, str):
        require(not CONTROL.search(value), "JSON 字符串含控制字符、行分隔符或段落分隔符")
    elif isinstance(value, dict):
        for key, item in value.items():
            check_controls(key)
            check_controls(item)
    elif isinstance(value, list):
        for item in value:
            check_controls(item)


def parse_pack(text):
    data = json.loads(text, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)
    check_controls(data)
    return data


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_pack(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError, re.error) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and not report["certificate"]["release"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
