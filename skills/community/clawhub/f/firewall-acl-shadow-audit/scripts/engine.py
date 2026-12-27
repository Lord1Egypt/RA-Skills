#!/usr/bin/env python3
"""有序 IPv4 ACL 离线审计。"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP
from ipaddress import IPv4Network
from pathlib import Path

TITLE = "政企防火墙 ACL 策略冲突检测、高危宽放（any-any/高危端口）与冗余影子规则审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供静态辅助排查，不构成最终审计结论。请结合实际路由、命中记录和审批复核。"
SENSITIVE = tuple(map(D, ("22", "23", "445", "3306", "3389", "5236", "6379")))
ANY = IPv4Network("0.0.0.0/0")
FULL = D("1"), D("65535")
# 固定口径以避免不同 Python 版本的 is_global 分类差异。
EXCLUDED = tuple(map(IPv4Network, (
    "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8",
    "169.254.0.0/16", "172.16.0.0/12", "192.0.0.0/24", "192.0.2.0/24",
    "192.88.99.0/24", "192.168.0.0/16", "198.18.0.0/15",
    "198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/3")))


def public_source(net):
    if net.overlaps(IPv4Network("192.0.0.9/32")) or net.overlaps(IPv4Network("192.0.0.10/32")):
        return True
    return not any(net.subnet_of(block) for block in EXCLUDED)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def day(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise ValueError("日期须为有效的 YYYY-MM-DD")


def network(value):
    if value == "any":
        return ANY
    if isinstance(value, str) and re.fullmatch(r"[0-9.]{7,15}/(?:0|[1-9][0-9]?)", value):
        try:
            return IPv4Network(value, strict=True)
        except ValueError:
            pass
    raise ValueError("src/dst 须为规范 IPv4 CIDR 或 any")


def integer(value, low, high):
    if not isinstance(value, bool) and isinstance(value, (int, D)):
        n = D(value)
        if n.is_finite() and low <= n <= high:
            rounded = n.to_integral_value(rounding=ROUND_HALF_UP)
            if n == rounded:
                return D(0) if not n else rounded
    raise ValueError(f"需要 {low} 至 {high} 的整数")


def ports(value, proto):
    if value == "any":
        return FULL
    if proto in ("icmp", "any"):
        raise ValueError("icmp/any 协议的 port 必须为 any")
    pair = value if isinstance(value, list) else [value, value]
    if len(pair) != 2:
        raise ValueError("port 区间需要两个端点")
    lo, hi = (integer(v, *FULL) for v in pair)
    if lo > hi:
        raise ValueError("port 区间逆序")
    return lo, hi


@dataclass(frozen=True)
class Rule:
    id: str
    action: str
    src: IPv4Network
    dst: IPv4Network
    proto: str
    lo: D
    hi: D
    expiry: date | None
    hits: D | None
    missing: tuple


def parse_rule(row):
    fields(row, "id action src dst proto port", "owner ticket expire_date hit_count")
    rid, action, proto = row["id"], row["action"], row["proto"]
    if not isinstance(rid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", rid):
        raise ValueError("id 限 1 至 64 位英文、数字、下划线或连字符")
    if action not in ("allow", "deny") or proto not in ("tcp", "udp", "icmp", "any"):
        raise ValueError("action 或 proto 无效")
    missing = []
    for key in ("owner", "ticket"):
        value = row.get(key, "")
        if not isinstance(value, str) or any("\ud800" <= c <= "\udfff" for c in value):
            raise ValueError(f"{key} 须为有效文本")
        if not value.strip():
            missing.append(key)
    expiry = day(row["expire_date"]) if "expire_date" in row else None
    hits = integer(row["hit_count"], D(0), D(0xFFFF_FFFF_FFFF_FFFF)) if "hit_count" in row else None
    return Rule(rid, action, network(row["src"]), network(row["dst"]), proto,
                *ports(row["port"], proto), expiry, hits, tuple(missing))


def relation(a, b):
    """返回前条对后条的覆盖类型，空交集返回 None。"""
    if a.proto != b.proto and "any" not in (a.proto, b.proto):
        return None
    if a.hi < b.lo or b.hi < a.lo or not a.src.overlaps(b.src) or not a.dst.overlaps(b.dst):
        return None
    if (a.proto in ("any", b.proto) and a.lo <= b.lo and a.hi >= b.hi
            and b.src.subnet_of(a.src) and b.dst.subnet_of(a.dst)):
        return "full"
    return "partial"


def audit(data):
    fields(data, "audit_date rules")
    today = day(data["audit_date"])
    rows = data["rules"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("rules 须为非空数组")
    rules = []
    seen = set()
    for index, row in enumerate(rows, 1):
        try:
            rule = parse_rule(row)
            if rule.id in seen:
                raise ValueError("id 重复")
        except ValueError as exc:
            raise ValueError(f"第 {index} 条规则，{exc}") from exc
        seen.add(rule.id)
        rules.append(rule)

    alerts = []
    for index, rule in enumerate(rules):
        def add(level, code, message, earlier=None):
            alerts.append(dict(level=level, code=code, rule_id=rule.id,
                               earlier_id=earlier, message=message))

        if rule.action == "allow" and public_source(rule.src):
            if rule.src == rule.dst == ANY:
                add("CRITICAL", "ANY_ANY", "源和目的地址均无限制，复核放行范围")
            exposed = [str(p) for p in SENSITIVE if rule.lo <= p <= rule.hi]
            if rule.proto != "icmp" and exposed:
                add("CRITICAL", "PUBLIC_PORT", "含公网来源，放行敏感目的端口 " + "、".join(exposed))
        if rule.expiry and rule.expiry < today:
            add("WARNING", "EXPIRED", f"临时规则已于 {rule.expiry} 到期")
        for key in rule.missing:
            add("WARNING", "MISSING_" + key.upper(), f"缺少 {key}")
        if rule.hits == D(0):
            add("WARNING", "ZERO_HITS", "命中数为 0，核实统计周期后再判断是否清理")
        for i in range(index):
            earlier = rules[i]
            overlap = relation(earlier, rule)
            if overlap == "full":
                add("WARNING", "SHADOWED", "前条完全覆盖，本条不可达", earlier.id)
            if overlap and earlier.action != rule.action:
                extent = "完全覆盖" if overlap == "full" else "部分重叠"
                add("CRITICAL", "CONFLICT", f"前条 {earlier.action} 与本条 {rule.action} {extent}", earlier.id)
    return dict(title=TITLE, audit_date=today.isoformat(), policy=POLICY, disclaimer=NOTICE,
                rule_count=len(rules), alerts=alerts)


def demo():
    base = dict(action="allow", src="10.1.0.0/16", dst="10.2.0.0/16",
                proto="tcp", port=443, owner="维护组", ticket="T-A", hit_count=8)
    return dict(audit_date="2026-06-01", rules=[
        dict(base, id="A"),
        dict(base, id="B", src="any", dst="any", port=[22, 23]),
        dict(base, id="C", action="deny", port=22, expire_date="2026-05-31",
             owner="", ticket="", hit_count=0)])


def markdown(report):
    lines = [f"# {TITLE}", "", f"审计日 {report['audit_date']}，共 {report['rule_count']} 条规则。",
             "", f"判定口径为{POLICY}。{NOTICE}", "", "## 风险明细", ""]
    if report["alerts"]:
        lines += ["|级别|代码|本条|前条|说明|", "|---|---|---|---|---|"]
        for a in report["alerts"]:
            prior = a["earlier_id"] or "—"
            lines.append(f"|{a['level']}|{a['code']}|`{a['rule_id']}`|`{prior}`|{a['message']}|")
    else:
        lines.append("未发现预警。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def number(token):
    if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("禁止非有限数和指数记法")
    return D(token)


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
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=number, parse_float=number, parse_constant=number)
        report = audit(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
