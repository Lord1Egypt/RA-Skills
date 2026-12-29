#!/usr/bin/env python3
"""离线证书库存与服务绑定审计。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP
from ipaddress import ip_address
from pathlib import Path

TITLE = "X.509 / TLS 证书链有效性、弱签名算法、SAN 覆盖与轮换日历到期风险审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTE = "本工具仅辅助复核库存元数据，不验证真实签名、信任或吊销状态，不构成最终审计结论。"
EMERGENCY, URGENT, WINDOW, CAP = map(D, ("14", "30", "7", "398"))
MIN_BITS = {"RSA": D("2048"), "ECDSA": D("256")}
RULES = (f"剩余 0–{EMERGENCY} 天应急，至 {URGENT} 天紧急；连续 {WINDOW} 个自然日内至少两个关键服务到期；"
         f"叶证书期限上限 {CAP} 天；RSA 至少 {MIN_BITS['RSA']} 位，ECDSA 至少 {MIN_BITS['ECDSA']} 位；禁用 MD5、SHA-1。")
CERT = "id role subject issuer issuer_id not_before not_after signature key_type key_bits"
SERVICE = "id cert_id critical tier hosts"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"对象字段错误，必填 {required}，可选 {optional or '无'}")


def array(value, field, empty=False):
    require(isinstance(value, list) and (empty or value), f"{field} 数组无效")
    return value


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", value),
            "标识符无效")
    return value


def index(rows, required, optional=""):
    result = {}
    for row in array(rows, required):
        fields(row, required, optional)
        key = identifier(row["id"])
        require(key not in result, f"重复 ID {key}")
        result[key] = row
    return result


def day(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
            "日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def bits(value):
    require(not isinstance(value, bool) and isinstance(value, (int, D)), "key_bits 须为数值")
    n = D(value)
    require(n.is_finite() and D("0") < n <= D("1048576") and n == n.to_integral_value(),
            "key_bits 须为正整数且不超过 1048576")
    return n.quantize(D("1"), rounding=ROUND_HALF_UP)


def digest(value):
    require(isinstance(value, str) and value.isascii(), "signature 无效")
    match = re.fullmatch(
        r"(?:(?:rsa|ecdsa|rsassa-pss)[-_ ](?:with[-_ ])?)?"
        r"(md-?5|sha-?(?:1|224|256|384|512))(?:withrsa(?:encryption)?|withecdsa)?",
        value.lower())
    require(match, "不支持的 signature")
    return match[1].replace("-", "")


def host(value, wildcard=False):
    require(isinstance(value, str) and value.isascii() and "%" not in value, "主机名或 IP 无效")
    try:
        return str(ip_address(value)), True
    except ValueError:
        pass
    name = value.lower().removesuffix(".")
    labels = name.split(".")
    if wildcard and labels[0] == "*":
        require(len(labels) >= 3, "通配符后至少两个标签")
        labels = labels[1:]
    require(len(name) <= 253 and not labels[-1].isdigit() and all(
        re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels),
        "DNS 名称无效")
    return name, False


def names(row, key, ip):
    result = set()
    for raw in array(row.get(key, []), key, True):
        name, is_ip = host(raw, wildcard=not ip)
        require(ip == is_ip and name not in result, f"{key} 类型不符或重复")
        result.add(name)
    return result


def chain_error(cid, certs):
    seen = set()
    while cid not in seen:
        seen.add(cid)
        cert = certs[cid]
        parent = cert["issuer_id"]
        if cert["role"] == "root":
            if parent is not None or cert["issuer"] != cert["subject"]:
                return f"{cid} 根节点未闭合"
            return None
        if parent not in certs:
            return f"{cid} 缺少上级证书"
        ca = certs[parent]
        if ca["role"] == "leaf" or cert["issuer"] != ca["subject"]:
            return f"{cid} 与 {parent} 的角色或颁发名称不匹配"
        cid = parent
    return f"{cid} 存在循环引用"


def clusters(events, alert):
    # Emit maximal overlapping windows, without counting each host separately.
    events.sort()
    right = 0
    previous = 0
    for left, (start, _) in enumerate(events):
        while right < len(events) and D((events[right][0] - start).days) < WINDOW:
            right += 1
        if right > previous and D(right - left) >= D("2"):
            ids = ", ".join(sid for _, sid in events[left:right])
            alert("WARN", "MASS_EXPIRY", ids, f"关键服务集中到期 {start} 至 {events[right-1][0]}")
        previous = right


def calculate(data):
    fields(data, "audit_date certificates services")
    today = day(data["audit_date"])
    certs = index(data["certificates"], CERT, "san_dns san_ips ocsp crl")
    services = index(data["services"], SERVICE)
    alerts, calendar, bindings, events = [], [], [], []
    sans, tiers, expiry = {}, {}, {}

    def alert(level, code, target, message):
        alerts.append(dict(level=level, code=code, target=target, message=message))

    for cid, c in certs.items():
        role = c["role"]
        require(role in ("leaf", "intermediate", "root"), "role 无效")
        for key in ("subject", "issuer"):
            v = c[key]
            require(isinstance(v, str) and v.isprintable() and v.strip() == v and v, f"{key} 无效")
        if c["issuer_id"] is not None:
            identifier(c["issuer_id"])
        start, end = day(c["not_before"]), day(c["not_after"])
        require(start < end, f"{cid} 有效期顺序无效")
        expiry[cid] = end
        days, span = D((end - today).days), D((end - start).days)
        calendar.append(dict(id=cid, role=role, not_after=str(end), days_left=str(days),
                             validity_days=str(span)))
        if start > today:
            alert("CRITICAL", "NOT_YET_VALID", cid, f"{start} 才生效")
        if days < 0:
            alert("CRITICAL", "EXPIRED", cid, f"已过期 {-days} 天")
        elif days <= EMERGENCY:
            alert("CRITICAL", "EMERGENCY", cid, f"应急轮换，剩余 {days} 天")
        elif days <= URGENT:
            alert("WARN", "URGENT", cid, f"尽快轮换，剩余 {days} 天")
        if role == "leaf" and span > CAP:
            alert("WARN", "LONG_VALIDITY", cid, f"{POLICY} 叶证书期限 {span} 天超过 {CAP} 天")
        if digest(c["signature"]) in ("md5", "sha1"):
            alert("CRITICAL", "WEAK_SIGNATURE", cid, f"弱签名 {c['signature']}")
        kind = c["key_type"]
        require(kind in ("RSA", "ECDSA"), "key_type 无效")
        size = bits(c["key_bits"])
        if size < MIN_BITS[kind]:
            alert("CRITICAL", "SMALL_KEY", cid, f"{kind} 密钥仅 {size} 位")
        require(all(type(c.get(k, False)) is bool for k in ("ocsp", "crl")), "吊销标记须为布尔值")
        if role != "root" and not (c.get("ocsp") or c.get("crl")):
            alert("WARN", "NO_REVOCATION", cid, "缺少 OCSP 和 CRL 元数据")
        sans[cid] = names(c, "san_dns", False), names(c, "san_ips", True)

    for cid in certs:
        error = chain_error(cid, certs)
        if error:
            alert("CRITICAL", "BROKEN_CHAIN", cid, error)

    for sid, s in services.items():
        cid = identifier(s["cert_id"])
        require(cid in certs and certs[cid]["role"] == "leaf", "服务须引用已登记叶证书")
        require(type(s["critical"]) is bool, "critical 须为布尔值")
        tiers.setdefault(cid, set()).add(identifier(s["tier"]))
        if s["critical"] and expiry[cid] >= today:
            events.append((expiry[cid], sid))
        dns, ips = sans[cid]
        seen = set()
        for raw in array(s["hosts"], "hosts"):
            name, ip = host(raw)
            require(name not in seen, "服务内主机重复")
            seen.add(name)
            matched = name in ips if ip else name in dns or "*." + name.partition(".")[2] in dns
            bindings.append(dict(service_id=sid, cert_id=cid, host=name, matched=matched))
            if not matched:
                alert("CRITICAL", "SAN_MISMATCH", sid, f"{cid} 的 SAN 未覆盖 {name}")
    for cid, groups in tiers.items():
        if D(len(groups)) > D("1") and any(n.startswith("*.") for n in sans[cid][0]):
            alert("WARN", "WILDCARD_TIERS", cid, "通配符证书跨安全层共享 " + ", ".join(sorted(groups)))
    clusters(events, alert)
    calendar.sort(key=lambda r: (r["not_after"], r["id"]))
    return dict(title=TITLE, audit_date=str(today), policy=POLICY, rules=RULES, disclaimer=NOTE,
                calendar=calendar, bindings=bindings, alerts=alerts)


def build_demo_data():
    base = dict(subject="CA", issuer="CA", issuer_id=None, not_before="2025-12-01",
                not_after="2030-01-01", signature="SHA256", key_type="RSA", key_bits=2048)
    leaf = dict(base, id="L", role="leaf", subject="gateway", issuer="Sub", issuer_id="I",
                not_after="2026-01-13", signature="SHA-1", san_dns=["*.example.com"])
    return dict(audit_date="2026-01-01", certificates=[
        dict(base, id="R", role="root"),
        dict(base, id="I", role="intermediate", subject="Sub", issuer_id="R",
             not_after="2026-01-28", crl=True), leaf],
        services=[dict(id="api", cert_id="L", critical=True, tier="edge", hosts=["api.example.com"]),
                  dict(id="ops", cert_id="L", critical=True, tier="core", hosts=["ops.a.example.com"])])


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"审计日 {r['audit_date']} ｜ {NOTE}", "", f"全部规则均为{POLICY}。{RULES}",
             "", "## 轮换日历", "", "|证书|角色|到期日|剩余天数|有效天数|", "|---|---|---|---:|---:|"]
    for row in r["calendar"]:
        lines.append("|" + "|".join(row.values()) + "|")
    lines += ["", "## SAN 覆盖", ""]
    for b in r["bindings"]:
        state = "覆盖" if b["matched"] else "未覆盖"
        lines.append(f"- {b['service_id']} / {b['cert_id']} / {b['host']}　{state}")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['target']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 含重复字段")
    return obj


def number(token):
    require("e" not in token.lower() and token not in ("NaN", "Infinity", "-Infinity"),
            "只接受普通十进制数")
    return D(token) or D("0")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=number, parse_float=number, parse_constant=number)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
