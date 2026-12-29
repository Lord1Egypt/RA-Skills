#!/usr/bin/env python3
"""财务不相容职责冲突核验。"""
import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from graphlib import TopologicalSorter, CycleError
from pathlib import Path

TITLE = "财务不相容职责冲突核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线核验辅助工具，须由专业人员复核，不构成最终审计结论。"
SCOPE = ("user", "ledger", "org")
ZERO = D(0)
ONE = D(1)


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,8})?", raw):
        raise ValueError("数值须为普通十进制，整数至多30位，小数至多8位")
    return D(raw)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型无效")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or not ZERO <= n < D("1E30") or n.as_tuple().exponent < -8:
        raise ValueError("数值越界或为负")
    return n or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_.-]{0,63}", value):
        raise ValueError("标识符无效")
    return value


def rows(data, key, required, optional="", allow_empty=True):
    items = data[key]
    if not isinstance(items, list) or (not allow_empty and not items):
        raise ValueError(f"{key} 数组无效")
    seen = set()
    for item in items:
        fields(item, required, optional)
        for k in required.split():
            if k not in ("start", "end", "date", "amount", "verified"):
                identifier(item[k])
        if item["id"] in seen:
            raise ValueError(f"{key} 中 id 重复")
        seen.add(item["id"])
        yield item


def day(s):
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        raise ValueError("日期须为 YYYY-MM-DD")
    return D(date.fromisoformat(s).toordinal())


def span(row):
    start, end = day(row["start"]), day(row["end"])
    if end < start:
        raise ValueError("日期区间倒置")
    # 内部半开区间，结束哨兵可超过最大公历日期一天。
    return start, end + ONE


def merge(intervals):
    result = []
    for a, b in sorted(intervals):
        if result and a <= result[-1][1]:
            result[-1] = (result[-1][0], max(result[-1][1], b))
        else:
            result.append((a, b))
    return result


def intersect(left, right):
    result = []
    j = 0
    for a, b in left:
        while j < len(right) and right[j][1] <= a:
            j += 1
        while j < len(right) and right[j][0] < b:
            c, d = right[j]
            result.append((max(a, c), min(b, d)))
            if d > b:
                break
            j += 1
    return result


def subtract(periods, covered):
    result = []
    j = 0
    for a, b in periods:
        while j < len(covered) and covered[j][0] < b:
            c, d = covered[j]
            if c > a:
                result.append((a, c))
            a = max(a, d)
            if d > b:
                break
            j += 1
        if a < b:
            result.append((a, b))
    return result


def ranges(periods):
    return [[date.fromordinal(int(a)).isoformat(), date.fromordinal(int(b - ONE)).isoformat()]
            for a, b in periods]


def scope(row):
    return tuple(row[k] for k in SCOPE)


def expand(data, window):
    roles = data["roles"]
    if not isinstance(roles, list) or not roles:
        raise ValueError("roles 须为非空数组")
    graph = {identifier(role): set() for role in roles}
    if len(graph) != len(roles):
        raise ValueError("角色重复")
    edges = defaultdict(list)
    for r in rows(data, "inheritance", "id role inherits start end"):
        if r["role"] not in graph or r["inherits"] not in graph:
            raise ValueError("继承引用未知角色")
        graph[r["role"]].add(r["inherits"])
        edges[r["role"]].append((r["inherits"], span(r)))
    functions = {role: defaultdict(list) for role in graph}
    for r in rows(data, "bindings", "id role function start end", allow_empty=False):
        if r["role"] not in graph:
            raise ValueError("绑定引用未知角色")
        functions[r["role"]][r["function"]].extend(intersect(window, [span(r)]))
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError("角色继承成环") from exc
    for role in order:
        current = functions[role]
        for parent, period in edges[role]:
            for fn, periods in functions[parent].items():
                current[fn].extend(intersect(periods, [period]))
        for fn in current:
            current[fn] = merge(current[fn])

    access = defaultdict(lambda: defaultdict(list))
    for r in rows(data, "grants", "id user ledger org role start end", allow_empty=False):
        if r["role"] not in graph:
            raise ValueError("授权引用未知角色")
        period = span(r)
        for fn, periods in functions[r["role"]].items():
            valid = intersect(periods, [period])
            if valid:
                access[scope(r)][fn].extend(valid)
    for duties in access.values():
        for fn in duties:
            duties[fn] = merge(duties[fn])
    return access


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "start end roles inheritance bindings grants rules controls transactions")
    window = [span(data)]
    access = expand(data, window)
    rules = {}
    pairs = set()
    for r in rows(data, "rules", "id left right start end", "critical_days", False):
        pair = frozenset((r["left"], r["right"]))
        if len(pair) != 2 or pair in pairs:
            raise ValueError("职责相同或规则对重复")
        pairs.add(pair)
        limit = number(r.get("critical_days", 1))
        if limit != limit.to_integral_value() or not ONE <= limit <= D(date.max.toordinal()):
            raise ValueError("critical_days 须为公历跨度内的正整数")
        rules[r["id"]] = (r["left"], r["right"], span(r), limit)

    controls = defaultdict(list)
    for r in rows(data, "controls", "id user ledger org rule start end verified"):
        if r["rule"] not in rules or type(r["verified"]) is not bool:
            raise ValueError("控制规则或核验标志无效")
        period = span(r)
        if r["verified"]:
            controls[scope(r), r["rule"]].append((period, r["id"]))

    transactions = defaultdict(list)
    for r in rows(data, "transactions", "id user ledger org function date amount"):
        amount = number(r["amount"]).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        transactions[scope(r)].append((day(r["date"]), r["id"], r["function"], format(amount, "f")))

    effective = []
    findings = []
    for key, duties in sorted(access.items()):
        identity = dict(zip(SCOPE, key))
        for fn, periods in sorted(duties.items()):
            effective.append(dict(**identity, function=fn, periods=ranges(periods)))
        events = sorted(transactions[key])
        for rid, (left, right, validity, limit) in sorted(rules.items()):
            overlap = intersect(intersect(duties.get(left, []), duties.get(right, [])), [validity])
            if not overlap:
                continue
            applied = [(period, cid) for period, cid in controls[key, rid]
                       if intersect(overlap, [period])]
            exposed = subtract(overlap, merge(p for p, _ in applied))
            days = sum((b - a for a, b in exposed), ZERO)
            level = "CRITICAL" if days >= limit else "WARNING" if days else "CONTROLLED"
            hits = []
            j = 0
            for when, tid, fn, amount in events:
                while j < len(exposed) and exposed[j][1] <= when:
                    j += 1
                if j == len(exposed):
                    break
                if when >= exposed[j][0] and fn in (left, right):
                    hits.append(dict(id=tid, date=date.fromordinal(int(when)).isoformat(),
                                     function=fn, amount=amount))
            findings.append(dict(**identity, rule=rid, left=left, right=right,
                                 critical_days=int(limit), level=level, overlap=ranges(overlap),
                                 control_ids=sorted(cid for _, cid in applied),
                                 exposed=ranges(exposed), exposed_days=int(days), transactions=hits))
    status = next((level for level in ("CRITICAL", "WARNING")
                   if any(f["level"] == level for f in findings)), "CLEAN")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, start=data["start"], end=data["end"],
                status=status, effective=effective, findings=findings)


def build_demo_data():
    dates = dict(start="2026-01-01", end="2026-01-10")
    shared = dict(user="U1", ledger="L1", org="O1")
    return dict(**dates, roles=["AP", "ENTRY", "REVIEW"],
                inheritance=[dict(id="I1", role="AP", inherits="ENTRY", **dates)],
                bindings=[dict(id="B1", role="ENTRY", function="录入", **dates),
                          dict(id="B2", role="REVIEW", function="复核", **dates)],
                grants=[dict(id="G1", role="AP", **shared, **dates),
                        dict(id="G2", role="REVIEW", **shared, **dates),
                        dict(id="G3", role="AP", user="U2", ledger="L1", org="O1", **dates)],
                rules=[dict(id="R1", left="录入", right="复核", critical_days=3, **dates)],
                controls=[dict(id="C1", rule="R1", verified=True, **shared,
                               start="2026-01-03", end="2026-01-08")],
                transactions=[dict(id="T1", function="录入", date="2026-01-02", amount="32.005", **shared),
                              dict(id="T2", function="复核", date="2026-01-08", amount=50, **shared)])


def periods_text(periods):
    return "、".join(f"{a} 至 {b}" for a, b in periods) or "无"


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"规则与阈值均为{POLICY}。",
             "", f"{r['start']} 至 {r['end']}　**{r['status']}**", "", "## 职责交集及剩余暴露"]
    if not r["findings"]:
        lines.append("无职责交集。")
    for f in r["findings"]:
        control_ids = "、".join(f"`{cid}`" for cid in f["control_ids"]) or "无"
        lines += ["", f"### {f['level']} · `{f['rule']}` · `{f['left']}` / `{f['right']}`", "",
                  f"用户 `{f['user']}`，账簿 `{f['ledger']}`，组织 `{f['org']}`。", "",
                  f"交集日段　{periods_text(f['overlap'])}", "",
                  f"已核验控制　{control_ids}", "",
                  f"剩余暴露 {f['exposed_days']} 天，严重阈值 {f['critical_days']} 天。"
                  f"日段　{periods_text(f['exposed'])}", ""]
        if f["transactions"]:
            lines += ["|暴露交易|日期|职能|金额|", "|---|---|---|---:|"]
            lines.extend(f"|`{t['id']}`|{t['date']}|`{t['function']}`|{t['amount']}|"
                         for t in f["transactions"])
        else:
            lines.append("无匹配暴露交易。")
    lines += ["", "## 有效职能", "", "|用户|账簿|组织|职能|有效日段|", "|---|---|---|---|---|"]
    lines.extend(f"|`{e['user']}`|`{e['ledger']}`|`{e['org']}`|`{e['function']}`|{periods_text(e['periods'])}|"
                 for e in r["effective"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，仅字面量 - 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            # 必须先检查原始参数，Path 会把 ./- 规范化为 -。
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
              else render_markdown(report))
        return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
