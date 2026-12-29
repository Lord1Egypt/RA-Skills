#!/usr/bin/env python3
"""离线 Kubernetes NetworkPolicy 快照审计。"""
import argparse
import json
import re
import sys
from collections import deque
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path

TITLE = "Kubernetes NetworkPolicy 零信任东西向可达性、默认拒绝缺口与横向移动路径静态审计器"
NOTICE = "仅为静态辅助工具，非最终审计结论。路径假设逐跳失陷，需核验实际监听、地址转换与网络插件。"
TAG = "拟议 / PENDING_POLICY_PARAM"
DIRECTIONS = ("Ingress", "Egress")
PROTOCOLS = ("TCP", "UDP", "SCTP")
ALL = tuple((proto, D(1), D(65535)) for proto in PROTOCOLS)
META = IPv4Address("169.254.169.254")
NON_POD_NETWORKS = tuple(IPv4Network(cidr) for cidr in (
    "0.0.0.0/8", "127.0.0.0/8", "169.254.0.0/16", "224.0.0.0/4", "240.0.0.0/4"))
NAME = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
TOKEN = r"[A-Za-z0-9](?:[A-Za-z0-9_.-]{0,61}[A-Za-z0-9])?"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def fields(obj, required="", optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"对象字段错误，必填 {required or '无'}，可选 {optional or '无'}")


def rows(value, mandatory=False):
    require(isinstance(value, list) and (value or not mandatory), "数组无效或缺少必要条目")
    return value


def token(value, pattern=NAME):
    require(isinstance(value, str) and re.fullmatch(pattern, value), "名称或标签格式错误")
    return value


def key(value):
    require(isinstance(value, str), "标签键须为字符串")
    prefix, sep, name = value.rpartition("/")
    if sep:
        require(len(prefix) <= 253 and all(re.fullmatch(NAME, x) for x in prefix.split(".")),
                "标签前缀错误")
    return token(name, TOKEN)


def labels(obj):
    require(isinstance(obj, dict), "标签须为对象")
    for k, v in obj.items():
        key(k)
        if v != "":
            token(v, TOKEN)
    return obj


def selector(obj):
    fields(obj, "", "matchLabels matchExpressions")
    tests = [(k, "In", [v]) for k, v in labels(obj.get("matchLabels", {})).items()]
    for expr in rows(obj.get("matchExpressions", [])):
        fields(expr, "key operator", "values")
        k, op = expr["key"], expr["operator"]
        key(k)
        require(op in ("In", "NotIn", "Exists", "DoesNotExist"), "无效选择器操作符")
        values = rows(expr.get("values", []))
        require(bool(values) == (op in ("In", "NotIn")), "操作符与 values 冲突")
        for v in values:
            labels({k: v})
        tests.append((k, op, values))
    return tests


def matches(tests, tags):
    for k, op, values in tests:
        hit = tags.get(k) in values if values else k in tags
        if hit != (op in ("In", "Exists")):
            return False
    return True


def possible_labels(tests):
    """Check whether some Pod label map can satisfy the entire conjunction."""
    required, absent = set(), set()
    choices, excluded = {}, {}
    for k, op, values in tests:
        if op == "In":
            required.add(k)
            if k in choices:
                choices[k].intersection_update(values)
            else:
                choices[k] = set(values)
        elif op == "Exists":
            required.add(k)
        elif op == "NotIn":
            excluded.setdefault(k, set()).update(values)
        elif op == "DoesNotExist":
            absent.add(k)
    # NotIn alone permits a missing key. Exists without In leaves a free choice.
    return required.isdisjoint(absent) and all(
        values - excluded.get(k, set()) for k, values in choices.items())


class MissingResolver:
    """A possible additional DNS Pod in one of the declared namespaces."""

    def __init__(self, spaces, pods):
        self.spaces = spaces
        self.unavailable = NON_POD_NETWORKS + tuple(
            IPv4Network((pod["ip"], 32)) for pod in pods.values())

    def in_block(self, net, excluded):
        # Sweep the union, including nested or repeated exclusions, without enumerating IPs.
        cursor = int(net.network_address)
        last = int(net.broadcast_address)
        for block in sorted(self.unavailable + tuple(excluded)):
            if int(block.network_address) > cursor:
                break
            cursor = max(cursor, int(block.broadcast_address) + 1)
            if cursor > last:
                return False
        return True


def number(n, low, high, places=0):
    require(not isinstance(n, bool) and isinstance(n, (D, int)), "须提供 JSON 数字")
    x = D(n)
    require(x.is_finite() and low <= x <= high and x == x.quantize(D(1).scaleb(-places),
            rounding=ROUND_HALF_UP), f"数值须在 {low} 至 {high} 且最多 {places} 位小数")
    return x if x else D(0)


def ports(items):
    spans = []
    for item in rows(items):
        fields(item, "", "protocol port endPort")
        proto = item.get("protocol", "TCP")
        require(proto in PROTOCOLS, "协议错误")
        require("endPort" not in item or "port" in item, "endPort 缺少起点")
        start = number(item.get("port", 1), 1, 65535)
        end = number(item.get("endPort", item.get("port", 65535)), start, 65535)
        spans.append((proto, start, end))
    return spans or ALL


def network(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9.]+/(?:0|[1-9][0-9]?)", value),
            "须使用 IPv4 CIDR")
    return IPv4Network(value)


def peer_test(peer, namespace):
    fields(peer, "", "ipBlock namespaceSelector podSelector")
    require(peer, "空 peer 无效")
    if "ipBlock" in peer:
        fields(peer, "ipBlock")
        block = peer["ipBlock"]
        fields(block, "cidr", "except")
        net = network(block["cidr"])
        excluded = [network(x) for x in rows(block.get("except", []))]
        require(all(x != net and x.subnet_of(net) for x in excluded), "except 须为严格子网")

        def accepts_ip(pod):
            if isinstance(pod, MissingResolver):
                return pod.in_block(net, excluded)
            return pod["ip"] in net and not any(pod["ip"] in x for x in excluded)
        return accepts_ip, net.prefixlen == 0 and not excluded
    ns = selector(peer.get("namespaceSelector", {}))
    sel = selector(peer.get("podSelector", {}))

    def accepts(pod):
        if isinstance(pod, MissingResolver):
            return possible_labels(sel) and ("namespaceSelector" not in peer or any(
                matches(ns, space["labels"]) for space in pod.spaces.values()))
        return ("namespace" in pod and
                (matches(ns, pod["nsLabels"]) if "namespaceSelector" in peer
                 else pod["namespace"] == namespace) and matches(sel, pod["labels"]))
    return accepts, False


def inventory(data):
    spaces, pods, ips = {}, {}, set()
    for ns in rows(data["namespaces"], True):
        fields(ns, "name production labels")
        name = token(ns["name"])
        require(name not in spaces and type(ns["production"]) is bool, "命名空间重复或生产标记无效")
        tags = labels(ns["labels"]).copy()
        require(tags.setdefault("kubernetes.io/metadata.name", name) == name, "命名空间标签冲突")
        spaces[name] = dict(ns, labels=tags)
    for pod in rows(data["pods"], True):
        fields(pod, "id namespace ip labels role", "needsDNS")
        pid, ns = token(pod["id"]), token(pod["namespace"])
        require(pid not in pods and ns in spaces, "Pod ID 重复或命名空间未知")
        require(pod["role"] in ("public", "dmz", "database", "kms", "etcd", "dns", "internal"),
                "角色无效")
        require(type(pod.get("needsDNS", True)) is bool, "needsDNS 须为布尔值")
        require(isinstance(pod["ip"], str), "IP 须为字符串")
        ip = IPv4Address(pod["ip"])
        require(ip not in ips and not any(ip in net for net in NON_POD_NETWORKS),
                "Pod IP 重复或不可用")
        ips.add(ip)
        pods[pid] = dict(pod, ip=ip, labels=labels(pod["labels"]), nsLabels=spaces[ns]["labels"])
    return spaces, dict(sorted(pods.items()))


def policies(items, spaces):
    result = {ns: {d: [] for d in DIRECTIONS} for ns in spaces}
    seen = set()
    for p in rows(items):
        fields(p, "name namespace podSelector", "policyTypes ingress egress")
        ns = token(p["namespace"])
        identity = ns, token(p["name"])
        require(ns in spaces and identity not in seen, "策略重复或命名空间未知")
        seen.add(identity)
        sel = selector(p["podSelector"])
        types = rows(p.get("policyTypes", list(DIRECTIONS) if p.get("egress") else ["Ingress"]), True)
        require(all(d in DIRECTIONS for d in types) and len(set(types)) == len(types), "策略方向错误")
        for d, side in zip(DIRECTIONS, ("from", "to")):
            entries = rows(p.get(d.lower(), []))
            require(not entries or d in types, "规则与 policyTypes 冲突")
            if d not in types:
                continue
            rules = []
            for entry in entries:
                fields(entry, "", side + " ports")
                peers = [peer_test(x, ns) for x in rows(entry.get(side, []))]
                world = not peers or any(full for _, full in peers)
                rules.append((world, [test for test, _ in peers], ports(entry.get("ports", []))))
            result[ns][d].append((sel, rules))
    return result


def allowed(rules, target):
    if rules is None:
        return ALL
    return [span for world, tests, spans in rules
            if world or (target is not None and any(test(target) for test in tests))
            for span in spans]


def unrestricted(spans):
    for proto in PROTOCOLS:
        cursor = D(1)
        for p, lo, hi in sorted(spans):
            if p == proto and lo <= cursor:
                cursor = max(cursor, hi + D(1))
        if cursor <= 65535:
            return False
    return True


def witness(outbound, inbound):
    for proto, lo, hi in outbound:
        for other, start, end in inbound:
            if proto == other and max(lo, start) <= min(hi, end):
                return f"{proto}/{max(lo, start):.0f}"
    return None


def traverse(graph, source):
    parent = {source: None}
    queue = deque([source])
    while queue:
        current = queue.popleft()
        for dest in graph[current]:
            if dest not in parent:
                parent[dest] = current
                queue.append(dest)
    return parent


def fixed(x):
    return format(x.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        return calculate(data)


def calculate(data):
    fields(data, "namespaces pods policies", "blastWarnPct")
    limit = number(data.get("blastWarnPct", 50), 0, 100, 2)
    spaces, pods = inventory(data)
    index = policies(data["policies"], spaces)
    resolvers = [i for i, pod in pods.items() if pod["role"] == "dns"]
    unknown = None if resolvers else MissingResolver(spaces, pods)
    alerts, coverage, effective = [], [], {}
    graph = {i: {} for i in pods}

    def alert(level, code, subject, detail):
        alerts.append(dict(level=level, code=code, subject=subject, detail=detail))

    for ns in sorted(spaces):
        if spaces[ns]["production"]:
            for d in DIRECTIONS:
                deny = any(not sel and not rules for sel, rules in index[ns][d])
                coverage.append(dict(scope="namespace", id=ns, direction=d, defaultDeny=deny))
                if not deny:
                    alert("WARN", "NS_DENY_GAP", ns, d + " 缺少全域默认拒绝")
    for i, pod in pods.items():
        ns = pod["namespace"]
        for d in DIRECTIONS:
            selected = [rules for sel, rules in index[ns][d] if matches(sel, pod["labels"])]
            deny = [] in selected
            rules = [r for group in selected for r in group] if selected else None
            effective[i, d] = rules
            world = allowed(rules, None)
            open_all = unrestricted(world)
            coverage.append(dict(scope="pod", id=i, direction=d, defaultDeny=deny,
                                 isolated=bool(selected), allowAll=open_all))
            if open_all:
                alert("CRITICAL", "ALLOW_ALL", i, d + (" 全开放" if selected else " 未隔离"))
            if not deny and spaces[ns]["production"]:
                alert("WARN", "POD_DENY_GAP", i, d + " 缺少显式默认拒绝")
            if d == "Egress":
                if world:
                    alert("CRITICAL", "WORLD_EGRESS", i, "存在面向 0.0.0.0/0 的放行")
                if allowed(rules, {"ip": META}):
                    alert("CRITICAL", "METADATA", i, f"允许访问 {META}")

    for i, pod in pods.items():
        outgoing = effective[i, "Egress"]
        for j, target in pods.items():
            if i != j:
                link = witness(allowed(outgoing, target), allowed(effective[j, "Ingress"], pod))
                if link:
                    graph[i][j] = link
        # A DNS Pod can use itself on both protocols, independent of policy.
        if pod["role"] == "dns" or not pod.get("needsDNS", True):
            continue
        missing = []
        possible = allowed(outgoing, unknown) if unknown is not None else None
        for proto in ("UDP", "TCP"):
            port = [(proto, D(53), D(53))]
            if possible is not None:
                if not witness(possible, port):
                    missing.append(proto + "/53 出站受阻")
                continue
            outbound = [j for j in resolvers if witness(allowed(outgoing, pods[j]), port)]
            if not any(witness(allowed(effective[j, "Ingress"], pod), port) for j in outbound):
                missing.append(proto + "/53 " + ("入站受阻" if outbound else "出站受阻"))
        if missing:
            alert("CRITICAL" if len(missing) == 2 else "WARN", "DNS_BLOCKED", i, "，".join(missing))
        if not resolvers and len(missing) < 2:
            alert("WARN", "DNS_UNKNOWN", i, "未提供 DNS Pod，无法验证解析")

    radius, paths = [], []
    others = D(len(pods)) - 1
    for i, pod in pods.items():
        parent = traverse(graph, i)
        targets = sorted(set(parent) - {i})
        count = D(len(targets))
        pct = count * 100 / others if others else D(0)
        radius.append(dict(id=i, reachable=targets, count=int(count), pct=fixed(pct)))
        if count * 100 > limit * others:
            alert("WARN", "BLAST_RADIUS", i, f"可达比例超过 {fixed(limit)}%")
        if pod["role"] in ("public", "dmz"):
            for j in targets:
                if pods[j]["role"] in ("database", "kms", "etcd"):
                    path = [j]
                    while path[-1] != i:
                        path.append(parent[path[-1]])
                    path.reverse()
                    paths.append(path)
                    alert("CRITICAL", "SENSITIVE_PATH", i, " → ".join(path))
    failed = {a["subject"] for a in alerts if a["code"] != "NS_DENY_GAP"}
    total = D(len(pods))
    score = (total - D(len(failed))) * 100 / total
    return dict(title=TITLE, disclaimer=NOTICE, policy=TAG, blastWarnPct=fixed(limit),
                hygieneScore=fixed(score), coverage=coverage, graph=graph,
                blastRadius=radius, sensitivePaths=paths, alerts=alerts)


def demo():
    def target(name):
        return {"podSelector": {"matchLabels": {"app": name}}}

    def policy(name, **args):
        return dict(name=name, namespace="prod", podSelector={}, **args)

    return {
        "namespaces": [{"name": "prod", "production": True, "labels": {}}],
        "pods": [dict(id=name, namespace="prod", role=role, labels={"app": name}, ip=ip)
                 for name, role, ip in (("edge", "dmz", "10.0.0.1"), ("api", "internal", "10.0.0.2"),
                                        ("vault", "kms", "10.0.0.3"), ("resolver", "dns", "10.0.0.4"))],
        "policies": [
            policy("baseline", policyTypes=list(DIRECTIONS)),
            policy("receive", ingress=[{"from": [{"podSelector": {}}]}]),
            dict(name="edge", namespace="prod", **target("edge"),
                 policyTypes=["Egress"], egress=[{"to": [target("api")]}]),
            dict(name="api", namespace="prod", **target("api"),
                 policyTypes=["Egress"], egress=[{}]),
            policy("lookup", policyTypes=["Egress"],
                   egress=[{"to": [target("resolver")],
                            "ports": [{"protocol": "UDP", "port": 53}, {"port": 53}]}]),
        ]}


def markdown(r):
    lines = ["# " + TITLE, "", NOTICE, "", f"策略分级与阈值均为{TAG}。影响比例超过 {r['blastWarnPct']}% 预警。",
             f"策略卫生分 {r['hygieneScore']} / 100", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['subject']} {a['detail']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 默认拒绝覆盖", "", "|范围|标识|方向|显式拒绝|已隔离|全开放|", "|---|---|---|---|---|---|"]
    for row in r["coverage"]:
        flags = ["—" if k not in row else "是" if row[k] else "否"
                 for k in ("defaultDeny", "isolated", "allowAll")]
        lines.append(f"|{row['scope']}|{row['id']}|{row['direction']}|" + "|".join(flags) + "|")
    lines += ["", "## 直接可达与横向影响", "", "|源|直接目标及端口示例|可达集合|数量|占比|", "|---|---|---|---:|---:|"]
    for b in r["blastRadius"]:
        direct = "，".join(f"{k} {v}" for k, v in r["graph"][b["id"]].items())
        lines.append(f"|{b['id']}|{direct or '—'}|{'，'.join(b['reachable']) or '—'}|{b['count']}|{b['pct']}%|")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "重复 JSON 字段")
    return obj


def invalid_constant(_):
    raise ValueError("禁止非有限数")


def decimal_literal(raw):
    require("e" not in raw.lower(), "JSON 数字禁止使用科学计数法")
    return D(raw)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path)
    group.add_argument("--demo", action="store_true")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            sys.stdin.buffer.read().decode("utf-8-sig") if str(args.input) == "-" else
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_literal, parse_int=D,
            object_pairs_hook=unique, parse_constant=invalid_constant)
        report = audit(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
