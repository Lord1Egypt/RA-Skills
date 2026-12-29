#!/usr/bin/env python3
"""离线审计 API 网关 WAF 规则与拦截汇总。"""
import argparse
import ipaddress
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "API 网关 WAF 规则优先级冲突、高耗正则匹配开销与误杀拦截率（False Positive）审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，不构成最终审计结论。请复核实际网关语义、日志标注与容量参数。"
ZERO = D("0")
HUNDRED = D("100")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def clean(s):
    if (not isinstance(s, str) or not s or s != s.strip()
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in '\u2028\u2029'
                   or 0xd800 <= ord(c) <= 0xdfff for c in s)):
        raise ValueError("字符串为空、两端含空白或含非法字符")
    return s


def token(s, pattern, key):
    if not re.fullmatch(pattern, clean(s)):
        raise ValueError(f"{key} 格式或枚举无效")
    return s


def number(v, key, integral=False):
    if isinstance(v, bool) or not isinstance(v, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(v, str):
        token(v, r"-?[0-9]{1,30}(?:\.[0-9]{1,6})?", key)
    n = D(v)
    if (not n.is_finite() or n < ZERO or n >= D("1e30")
            or n.as_tuple().exponent < -6 or (integral and n != n.to_integral_value())):
        raise ValueError(f"{key} 数值范围或精度无效")
    return n or ZERO


def raw_number(s):
    return D(token(s, r"-?[0-9]{1,30}(?:\.[0-9]{1,6})?", "JSON 数值"))


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(s):
    return json.loads(s, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique)


def fmt(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def parse_rule(row):
    fields(row, "id priority action uri_prefix wcu regex_cost",
           "method headers ip category temporary")
    rid = token(row["id"], r"[A-Za-z0-9_-]{1,64}", "id")
    action = token(row["action"], "ALLOW|BLOCK|COUNT|CHALLENGE", "action")
    category = token(row.get("category", "ALL"), "ALL|SQLI|XSS|OWASP_OTHER", "category")
    temporary = row.get("temporary", False)
    if type(temporary) is not bool or ("temporary" in row and action != "COUNT"):
        raise ValueError("temporary 仅适用于 COUNT，须为布尔值")
    prefix = token(row["uri_prefix"], r"/[^?#\s]{0,1023}", "uri_prefix")
    method = token(row.get("method", "*"), r"\*|[A-Z][A-Z0-9-]{0,31}", "method")
    selectors = {}
    if method != "*":
        selectors["method"] = method
    if category != "ALL":
        selectors["category"] = category
    if "ip" in row:
        addr = clean(row["ip"])
        if "%" in addr:
            raise ValueError("ip 不支持区域标识")
        selectors["ip"] = str(ipaddress.ip_address(addr))
    headers = row.get("headers", {})
    if not isinstance(headers, dict):
        raise ValueError("headers 必须是对象")
    for name, value in headers.items():
        key = "header:" + token(name, "[A-Za-z0-9_-]+", "header").lower()
        if key in selectors:
            raise ValueError("请求头名称重复")
        selectors[key] = clean(value)
    return dict(id=rid, priority=number(row["priority"], "priority", True),
                action=action, category=category, temporary=temporary,
                prefix=prefix, selectors=selectors, wcu=number(row["wcu"], "wcu", True),
                regex_cost=number(row["regex_cost"], "regex_cost"))


class TerminalIndex:
    """按路径长度和前缀分组，再按有序的 (条件名, 值) 建树。None 标记规则终点。"""

    def __init__(self):
        self.by_length = {}

    def add(self, rule):
        prefix = rule["prefix"]
        paths = self.by_length.setdefault(len(prefix), {})
        node = paths.setdefault(prefix, {})
        for item in sorted(rule["selectors"].items()):
            node = node.setdefault(item, {})
        node[None] = rule

    def first_cover(self, target):
        """只沿目标路径的前缀和目标条件的子集查找，返回优先级最早的覆盖者。"""
        prefix = target["prefix"]
        pending = []
        for length, paths in self.by_length.items():
            if length <= len(prefix):
                node = paths.get(prefix[:length])
                if node is not None:
                    pending.append((node, 0))

        items = sorted(target["selectors"].items())
        first = None
        while pending:
            node, start = pending.pop()
            match = node.get(None)
            if match and (first is None or match["priority"] < first["priority"]):
                first = match
            for i in range(start, len(items)):
                child = node.get(items[i])
                if child is not None:
                    pending.append((child, i + 1))
        return first


def intersection(a, b):
    x, y = a["prefix"], b["prefix"]
    if not (x.startswith(y) or y.startswith(x)):
        return None
    left, right = a["selectors"], b["selectors"]
    if any(k in right and right[k] != v for k, v in left.items()):
        return None
    return dict(prefix=max((x, y), key=len), selectors=left | right)


def telemetry(logs, actions):
    if not isinstance(logs, list):
        raise ValueError("logs 必须是数组")
    totals = {}
    seen = set()
    for log in logs:
        fields(log, "id rule_id total_blocks false_blocks")
        lid = token(log["id"], r"[A-Za-z0-9_-]{1,64}", "日志 id")
        rid = clean(log["rule_id"])
        if lid in seen or actions.get(rid) != "BLOCK":
            raise ValueError("日志重复或未指向 BLOCK 规则")
        seen.add(lid)
        total = number(log["total_blocks"], "total_blocks", True)
        false = number(log["false_blocks"], "false_blocks", True)
        if false > total:
            raise ValueError("误杀量超过拦截量")
        t, f = totals.get(rid, (ZERO, ZERO))
        totals[rid] = t + total, f + false
    return totals


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "rules logs wcu_cap regex_cap", "fp_warn_pct fp_critical_pct")
    warn = number(data.get("fp_warn_pct", 1), "fp_warn_pct")
    critical = number(data.get("fp_critical_pct", 5), "fp_critical_pct")
    if not warn < critical <= HUNDRED:
        raise ValueError("须满足 0 ≤ 预警线 < 严重线 ≤ 100")
    if not isinstance(data["rules"], list) or not data["rules"]:
        raise ValueError("rules 必须是非空数组")
    rules = sorted(map(parse_rule, data["rules"]), key=lambda r: r["priority"])
    actions = {r["id"]: r["action"] for r in rules}
    if len(actions) != len(rules) or len({r["priority"] for r in rules}) != len(rules):
        raise ValueError("规则 id 或优先级重复")
    totals = telemetry(data["logs"], actions)
    alerts, rows, allows = [], [], []
    terminals = TerminalIndex()

    def alert(level, code, message, rid=None, earlier=None):
        alerts.append(dict(level=level, code=code, message=message,
                           rule_id=rid, earlier_id=earlier))

    capacity = {}
    for metric, key in (("wcu", "wcu_cap"), ("regex_cost", "regex_cap")):
        cap = number(data[key], key, metric == "wcu")
        used = sum((r[metric] for r in rules), ZERO)
        capacity[metric] = dict(used=fmt(used), cap=fmt(cap))
        if used > cap:
            alert("CRITICAL", key.upper(), f"{metric} 合计 {fmt(used)} 超过上限 {fmt(cap)}")

    for r in rules:
        rid, action = r["id"], r["action"]
        shadow = terminals.first_cover(r)
        if shadow:
            alert("WARNING", "SHADOWED", "前序终止规则完全覆盖本规则", rid, shadow["id"])
        if action == "BLOCK":
            for a in allows:
                if shadow and a["priority"] > shadow["priority"]:
                    break
                overlap = intersection(a, r)
                # 放行自身必覆盖交集。仅当它是最早的覆盖者时，交集才可达。
                if overlap and terminals.first_cover(overlap) is a:
                    code = "ALLOW_BYPASS" if a is shadow else "PARTIAL_BYPASS"
                    alert("CRITICAL", code, "前序放行覆盖全部或部分拦截范围", rid, a["id"])
        if action == "COUNT":
            if r["category"] != "ALL" and not r["temporary"]:
                alert("CRITICAL", "COUNT_ONLY", "关键防护规则长期仅计数", rid)
        elif not shadow:
            terminals.add(r)
            if action == "ALLOW":
                allows.append(r)

        total, false = totals.get(rid, (ZERO, ZERO))
        pct = None
        if total:
            scaled = false * HUNDRED
            pct = fmt((scaled / total).quantize(D("0.000001"), rounding=ROUND_HALF_UP))
            if scaled > warn * total:
                level = "CRITICAL" if scaled > critical * total else "WARNING"
                alert(level, "FP_HIGH", "误杀率超过对应阈值，可能影响正常客户", rid)
        elif action == "BLOCK":
            alert("WARNING", "NO_SAMPLE", "无有效拦截样本，无法判断误杀率", rid)
        rows.append(dict(id=rid, priority=fmt(r["priority"]), action=action,
                         category=r["category"], wcu=fmt(r["wcu"]), regex_cost=fmt(r["regex_cost"]),
                         total_blocks=fmt(total) if rid in totals else None,
                         false_blocks=fmt(false) if rid in totals else None, fp_pct=pct))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, fp_warn_pct=fmt(warn),
                fp_critical_pct=fmt(critical), capacity=capacity, rules=rows, alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"所有阈值均为{POLICY}。误杀预警线 {r['fp_warn_pct']}%，"
             f"严重线 {r['fp_critical_pct']}%。", "", "## 容量用量 / 上限", ""]
    for key, item in r["capacity"].items():
        lines.append(f"- {key}　{item['used']} / {item['cap']}")
    lines += ["", "## 按优先级审计", "", "|优先级|规则|动作|类别|WCU|正则成本|拦截|误杀|误杀率|",
              "|---:|---|---|---|---:|---:|---:|---:|---:|"]
    for row in r["rules"]:
        pct = row["fp_pct"]
        cells = [row["priority"], f"`{row['id']}`"]
        cells.extend(row[k] or "—" for k in
                     "action category wcu regex_cost total_blocks false_blocks".split())
        lines.append("|" + "|".join(cells + [pct + "%" if pct is not None else "—"]) + "|")
    lines += ["", "## 风险提示", ""]
    for a in r["alerts"]:
        ref = " → ".join(f"`{x}`" for x in (a["earlier_id"], a["rule_id"]) if x)
        lines.append(f"- **{a['level']}** {a['code']}　{ref}　{a['message']}")
    if not r["alerts"]:
        lines.append("未发现预警。")
    return "\n".join(lines)


def demo():
    return dict(wcu_cap=100, regex_cap=20, rules=[
        dict(id="public", priority=1, action="ALLOW", uri_prefix="/api/", wcu=1, regex_cost=0),
        dict(id="guard", priority=2, action="BLOCK", uri_prefix="/api/search", method="GET",
             category="SQLI", wcu=45, regex_cost=12),
        dict(id="observe", priority=3, action="COUNT", uri_prefix="/", category="XSS",
             wcu=30, regex_cost=10),
        dict(id="deny", priority=4, action="BLOCK", uri_prefix="/private", wcu=10, regex_cost=1),
        dict(id="filter", priority=5, action="BLOCK", uri_prefix="/order", wcu=10, regex_cost=2)],
        logs=[dict(id="a", rule_id="deny", total_blocks=200, false_blocks=12),
              dict(id="b", rule_id="filter", total_blocks=500, false_blocks=1)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true")
    src.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
