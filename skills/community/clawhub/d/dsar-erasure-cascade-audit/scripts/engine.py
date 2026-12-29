"""删除权级联与留存审计。只读脱敏快照。"""
import argparse
import json
import re
import sys
from bisect import bisect_right
from collections import deque
from datetime import date
from decimal import Decimal as D, DecimalException, localcontext, ROUND_HALF_UP
from pathlib import Path

TITLE = "GDPR / 个保法数据留存期限、删除权（Right to Erasure）级联墓碑与遗留副本审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作隐私运营辅助工具，不构成法律意见或最终审计结论。"
KINDS = ("primary", "replica", "warehouse", "search", "cache", "export", "processor")
MESSAGES = {
    "ORPHAN": "个人信息副本无法从主库到达",
    "NO_HOOK": "缺少删除或匿名化钩子",
    "TOMBSTONE_GAP": "存在墓碑未贯通的复制路径",
    "RESTORE_RISK": "恢复时可能重新引入已删除个人信息",
    "EXPIRED": "超过留存上限仍未清除",
    "HELD": "留存覆盖生效，暂停清除",
    "HOLD_BREACH": "在保全或财税留存期间清除",
    "LATE": "工单超过响应窗口",
    "OPEN": "窗口内尚未完成",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(row, keys):
    require(isinstance(row, dict) and row.keys() == set(keys.split()), "字段必须恰为 " + keys)


def rows(data, key):
    items = data[key]
    require(isinstance(items, list), key + " 必须为数组")
    return items


def ident(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", value)
            and value.lower() not in ("nan", "inf", "infinity"), "无效标识符")
    return value


def unique(items, keys):
    seen = set()
    for row in items:
        fields(row, keys)
        key = ident(row["id"])
        require(key not in seen, "重复 ID " + key)
        seen.add(key)
        yield key, row


def day(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
            "日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def days(value, minimum):
    require(not isinstance(value, bool) and isinstance(value, (D, int, str))
            and (not isinstance(value, str) or re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value)),
            "天数须为普通十进制数")
    n = D(value)
    require(n.is_finite() and minimum <= n <= D("3652059") and n == n.to_integral_value(),
            "天数超界或非整数")
    return format(abs(n).quantize(D(1), rounding=ROUND_HALF_UP), "f")


def flag(report, code, subject, level="CRITICAL"):
    report["findings"].append(dict(level=level, code=code, subject=subject, message=MESSAGES[code]))


def flood(graph, seeds):
    visited = set(seeds)
    queue = deque(sorted(visited))
    while queue:
        for child in graph[queue.popleft()]:
            if child not in visited:
                visited.add(child)
                queue.append(child)
    return visited


def cascade(data, report):
    stores = dict(unique(rows(data, "stores"), "id kind pii hook restore_safe"))
    roots = []
    for key, store in stores.items():
        require(store["kind"] in KINDS and store["hook"] in ("delete", "anonymize", "none"),
                "非法存储类型或钩子")
        require(all(type(store[k]) is bool for k in ("pii", "restore_safe")), "存储开关须为布尔值")
        if store["kind"] == "primary":
            roots.append(key)
            require(store["pii"], "主库须含个人信息")
    require(len(roots) == 1, "须有唯一主库")
    graph = {key: {} for key in stores}
    broken = set()
    for edge in rows(data, "edges"):
        fields(edge, "source target tombstone")
        a, b = ident(edge["source"]), ident(edge["target"])
        require(a in graph and b in graph and a != b and b not in graph[a], "未知、重复或自环边")
        require(type(edge["tombstone"]) is bool, "墓碑开关须为布尔值")
        graph[a][b] = edge["tombstone"]
        if not edge["tombstone"]:
            broken.add(b)
    reachable = flood(graph, roots)
    # 任一复制路径断链即可污染后续副本，正常旁路不能抵消。
    gaps = flood(graph, broken)
    for key, store in stores.items():
        if store["pii"]:
            if key not in reachable:
                flag(report, "ORPHAN", key)
            if store["hook"] == "none":
                flag(report, "NO_HOOK", key)
            if key in gaps:
                flag(report, "TOMBSTONE_GAP", key)
            if not store["restore_safe"]:
                flag(report, "RESTORE_RISK", key)
        report["stores"].append(dict(store, reachable=key in reachable, gap=key in gaps))
    return stores


def retention(data, report, stores, today):
    keys = "id store created purged cap_days holds"
    for key, row in unique(rows(data, "records"), keys):
        store = ident(row["store"])
        require(store in stores and stores[store]["pii"], "记录须关联个人信息存储")
        start = day(row["created"])
        purge = day(row["purged"]) if row["purged"] is not None else None
        end = purge or today
        require(start <= end <= today, "创建、清除与快照日期冲突")
        age = D((end - start).days)
        cap = days(row["cap_days"], D(0))
        covering = []
        for hold in rows(row, "holds"):
            fields(hold, "kind start end")
            require(hold["kind"] in ("legal", "tax"), "未知留存覆盖类型")
            first = day(hold["start"])
            last = day(hold["end"]) if hold["end"] is not None else date.max
            require(first <= last, "留存覆盖日期倒置")
            if first <= end <= last:
                covering.append(hold["kind"])
        if covering:
            if purge:
                flag(report, "HOLD_BREACH", key)
            else:
                flag(report, "HELD", key, "WARN")
        elif not purge and age > D(cap):
            flag(report, "EXPIRED", key)
        report["records"].append(dict(row, cap_days=cap, age_days=str(age), covering=covering))


def weekdays_through(value):
    # 公历首日是周一。
    weeks, tail = divmod(D(value.toordinal()), D(7))
    return weeks * D(5) + min(tail, D(5))


def sla(data, report, today):
    holidays = [day(h) for h in rows(data, "holidays")]
    require(len(set(holidays)) == len(holidays), "假日重复")
    off = sorted(h for h in holidays if h.weekday() < 5)
    passed = evaluated = D(0)
    for key, row in unique(rows(data, "tickets"), "id opened completed basis window_days"):
        start = day(row["opened"])
        closed = day(row["completed"]) if row["completed"] is not None else None
        end = closed or today
        require(start <= end <= today, "申请、完成与快照日期冲突")
        window = days(row["window_days"], D(1))
        require(row["basis"] in ("calendar", "working"), "未知计日口径")
        if row["basis"] == "working":
            elapsed = (weekdays_through(end) - weekdays_through(start)
                       - D(bisect_right(off, end)) + D(bisect_right(off, start)))
        else:
            elapsed = D((end - start).days)
        if elapsed > D(window):
            status = "LATE"
            flag(report, status, key)
        elif closed:
            status = "PASS"
            passed += D(1)
        else:
            status = "OPEN"
            flag(report, status, key, "WARN")
        if status != "OPEN":
            evaluated += D(1)
        report["tickets"].append(dict(row, window_days=window, elapsed_days=str(elapsed), status=status))
    rate = (passed * D(100) / evaluated).quantize(D("0.01"), rounding=ROUND_HALF_UP) if evaluated else None
    report["sla"] = dict(passed=str(passed), evaluated=str(evaluated),
                         compliance_pct=None if rate is None else format(rate, "f"))


def audit(data):
    fields(data, "as_of stores edges records tickets holidays")
    today = day(data["as_of"])
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=data["as_of"],
                  stores=[], records=[], tickets=[], findings=[])
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        stores = cascade(data, report)
        retention(data, report, stores, today)
        sla(data, report, today)
    return report


def markdown(report):
    s = report["sla"]
    rate = "无可评估工单" if s["compliance_pct"] is None else s["compliance_pct"] + "%"
    lines = ["# " + TITLE, "", NOTICE, "", f"快照 {report['as_of']} · 留存上限与响应窗口均为{POLICY}",
             "", "## 风险提示", ""]
    for f in report["findings"]:
        lines.append(f"- {f['level']} {f['code']} · `{f['subject']}` · {f['message']}")
    if not report["findings"]:
        lines.append("未发现规则命中。")
    lines.extend(["", "## 级联路径", "", "|存储|类别|主库可达|墓碑断链|", "|---|---|---|---|"])
    for r in report["stores"]:
        lines.append(f"|`{r['id']}`|{r['kind']}|{'是' if r['reachable'] else '否'}|{'是' if r['gap'] else '否'}|")
    lines.extend(["", "## 留存", "", "|记录|存储|龄期/上限（天）|清除日|覆盖|", "|---|---|---|---|---|"])
    for r in report["records"]:
        lines.append(f"|`{r['id']}`|`{r['store']}`|{r['age_days']}/{r['cap_days']}|"
                     f"{r['purged'] or '未清除'}|{','.join(r['covering']) or '无'}|")
    lines.extend(["", "## 删除请求 SLA", "", f"达标 {s['passed']}，可评估 {s['evaluated']}，达标率 {rate}",
                  "", "|工单|口径|耗时/窗口（天）|状态|", "|---|---|---|---|"])
    for r in report["tickets"]:
        lines.append(f"|`{r['id']}`|{r['basis']}|{r['elapsed_days']}/{r['window_days']}|{r['status']}|")
    return "\n".join(lines)


def demo():
    return dict(
        as_of="2026-04-01", holidays=[],
        stores=[dict(id=k, kind=k, pii=True, hook="none" if k == "export" else "delete",
                     restore_safe=k != "replica") for k in KINDS],
        edges=[dict(source="warehouse" if k == "export" else "primary", target=k,
                    tombstone=k != "warehouse") for k in KINDS[1:-1]],
        records=[dict(id="R1", store="cache", created="2026-03-01", cap_days=30, purged=None, holds=[]),
                 dict(id="R2", store="primary", created="2026-01-01", cap_days=60, purged=None,
                      holds=[dict(kind="tax", start="2026-02-01", end=None)])],
        tickets=[dict(id="T1", opened="2026-03-01", completed=None, basis="calendar", window_days=30),
                 dict(id="T2", opened="2026-03-20", completed="2026-03-25", basis="working", window_days=15)])


def pairs(items):
    obj = dict(items)
    require(len(obj) == len(items), "JSON 键重复")
    return obj


def decimal_token(token):
    require(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token), "不接受指数或非有限数")
    return D(token)


def read_input(path):
    raw = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=pairs, parse_int=decimal_token,
                      parse_float=decimal_token, parse_constant=decimal_token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", metavar="PATH")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        result = audit(demo() if args.demo else read_input(args.input))
        print(markdown(result) if args.format == "md" else
              json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 2 if args.strict_exit and any(f["level"] == "CRITICAL" for f in result["findings"]) else 0
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"输入错误 {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
