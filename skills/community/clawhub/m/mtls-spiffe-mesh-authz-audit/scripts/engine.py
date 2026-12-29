#!/usr/bin/env python3
"""服务网格策略快照与已登记 HTTP 接口的离线审计。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "零信任服务网格 mTLS / SPIFFE 身份策略、明文降级与 L7 东西向鉴权静态审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为静态辅助工具，图仅覆盖登记的身份和接口，不代表实际流量或最终审计结论。"
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
DOMAIN = rf"{LABEL}(?:\.{LABEL})*"
IDENTITY = rf"spiffe://({DOMAIN})/ns/{LABEL}/sa/({DOMAIN})"
METHOD = r"[A-Z][A-Z0-9-]*"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required="", optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"对象字段错误，必填 {required or '无'}，可选 {optional or '无'}")


def array(value, nonempty=False):
    require(isinstance(value, list) and (value or not nonempty), "数组类型或长度错误")
    return value


def string(value):
    require(isinstance(value, str) and value and value == value.strip() and
            not any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or
                    c in "\u2028\u2029" or 0xd800 <= ord(c) <= 0xdfff for c in value),
            "字符串为空或含非法字符")
    return value


def token(value, pattern=LABEL):
    require(re.fullmatch(pattern, string(value)), "名称、方法或路径格式错误")
    return value


def unique(values):
    items = list(values)
    require(len(set(items)) == len(items), "重复标识或条目")
    return items


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 含重复键")
    return obj


def decimal_token(raw):
    require("e" not in raw and "E" not in raw and
            re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw), "只允许普通十进制")
    return D(raw)


def loads(raw):
    return json.loads(raw, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def limit_value(value):
    require(not isinstance(value, bool) and isinstance(value, (int, str, D)), "上限类型错误")
    n = decimal_token(value) if isinstance(value, str) else D(value)
    require(n.is_finite() and n >= 0 and n == n.to_integral_value() and n < D(10) ** 50,
            "上限须为至多 50 位的非负整数")
    return abs(n).quantize(D(1), rounding=ROUND_HALF_UP)


def valid_identity(value):
    match = re.fullmatch(IDENTITY, string(value))
    return bool(match and all(len(part) <= 253 for part in match.groups()))


def path(value, pattern=False):
    if pattern and value == "*":
        return value
    base = value[:-1] if pattern and string(value).endswith("*") else value
    token(base, r"/[A-Za-z0-9._~/-]*")
    require("//" not in base and not {".", ".."}.intersection(base.split("/")), "路径未规范化")
    return value


def labels(obj):
    require(isinstance(obj, dict), "标签须为对象")
    for key, value in obj.items():
        token(key, r"[a-zA-Z0-9._/-]+")
        token(value, r"[a-zA-Z0-9._-]+")
    return obj


def parse_rule(rule, pid, alert):
    fields(rule, optional="from to")
    sources = []
    for entry in array(rule.get("from", [])):
        fields(entry, "source")
        source = entry["source"]
        fields(source, optional="principals")
        principals = array(source.get("principals", []))
        if not principals:
            sources.extend([None, "*"])
        for principal in principals:
            if principal != "*" and not valid_identity(principal):
                alert("CRITICAL", "INVALID_SPIFFE", pid, "策略身份不符合 SPIFFE URI 格式")
            sources.append(principal)
    operations = []
    for entry in array(rule.get("to", [])):
        fields(entry, "operation")
        op = entry["operation"]
        fields(op, optional="methods paths")
        methods = array(op.get("methods", [])) or ["*"]
        paths = array(op.get("paths", [])) or ["*"]
        for method in methods:
            if method != "*":
                token(method, METHOD)
        operations.append((methods, [path(p, True) for p in paths]))
    return sources or [None, "*"], operations or [(["*"], ["*"])]


def covers(pattern, value):
    return value.startswith(pattern[:-1]) if pattern.endswith("*") else pattern == value


def intersects(left, right):
    return any(covers(a, b) or covers(b, a) for a in left for b in right)


def overlap(a, b):
    sources = "*" in a[0] or "*" in b[0] or set(a[0]).intersection(b[0])
    return sources and any(intersects(m, n) and intersects(p, q)
                           for m, p in a[1] for n, q in b[1])


def matches(rule, identity, method, route):
    sources, operations = rule
    return ("*" in sources or identity in sources) and any(
        ("*" in methods or method in methods) and any(covers(p, route) for p in paths)
        for methods, paths in operations)


def parse_policies(data, alert, risk):
    peers, auth = [], []
    seen = set()
    for key in ("peerAuthentications", "authorizationPolicies"):
        for row in array(data[key]):
            fields(row, "id namespace spec")
            pid, ns, spec = token(row["id"]), token(row["namespace"]), row["spec"]
            require(pid not in seen, "策略 ID 重复")
            seen.add(pid)
            peer = key == "peerAuthentications"
            fields(spec, optional="selector mtls portLevelMtls" if peer else "selector action rules")
            selector = spec.get("selector", {})
            fields(selector, optional="matchLabels")
            match = labels(selector.get("matchLabels", {}))
            scope = (ns, match, pid)
            if peer:
                require(not (match and ns == data["rootNamespace"]), "不支持根命名空间的工作负载级认证")
                ports = spec.get("portLevelMtls", {})
                require(isinstance(ports, dict) and (not ports or match), "端口覆盖需要工作负载选择器")
                for port in ports:
                    token(port, r"[1-9][0-9]{0,4}")
                    require(D(port) <= D(65535), "端口越界")
                for port, setting in [("", spec.get("mtls", {})), *ports.items()]:
                    fields(setting, optional="mode")
                    mode = setting.get("mode", "UNSET")
                    require(mode in ("STRICT", "PERMISSIVE", "DISABLE", "UNSET"), "未知 mTLS 模式")
                    if not port:
                        peers.append((scope, mode))
                    if mode in ("PERMISSIVE", "DISABLE"):
                        alert(risk, "PLAINTEXT_DOWNGRADE", pid, f"{ns} {port or '默认'} {mode} 允许明文")
            else:
                action = spec.get("action", "ALLOW")
                require(action in ("ALLOW", "DENY"), "未知授权动作")
                rules = [parse_rule(r, pid, alert) for r in array(spec.get("rules", []))]
                auth.append((scope, action, rules))
    return peers, auth


def authorization(auth, applies, sid, category, alert):
    allow, deny = [], []
    baseline = has_allow = False
    for scope, action, rules in auth:
        if not applies(scope):
            continue
        pid = scope[2]
        if action == "ALLOW":
            has_allow = True
            baseline |= not rules
            if category != "other":
                for sources, ops in rules:
                    wide = []
                    if "*" in sources:
                        wide.append("principals")
                    if any("*" in m for m, _ in ops):
                        wide.append("methods")
                    if any("*" in p or "/*" in p for _, p in ops):
                        wide.append("paths")
                    if wide:
                        alert("CRITICAL", "SENSITIVE_WILDCARD", sid, f"{pid} 放宽 {','.join(wide)}")
        target = allow if action == "ALLOW" else deny
        target.extend((pid, rule) for rule in rules)
    # Only an unrestricted source also denies requests without an identity.
    baseline |= any(None in sources and any("*" in m and ("*" in p or "/*" in p)
                                           for m, p in ops) for _, (sources, ops) in deny)
    if not baseline:
        alert("WARNING" if has_allow else "CRITICAL", "MISSING_DEFAULT_DENY", sid,
              "缺少独立空规则 ALLOW 基线" if has_allow else "无 ALLOW 策略，未被 DENY 命中时默认放行")
    conflicts = {(a, b) for a, ar in allow for b, br in deny if overlap(ar, br)}
    for a, b in sorted(conflicts):
        alert("CRITICAL", "DENY_SHADOW", sid, f"DENY {b} 遮蔽 ALLOW {a} 的交集")

    def permitted(identity, method, route):
        if any(matches(r, identity, method, route) for _, r in deny):
            return False
        return not has_allow or any(matches(r, identity, method, route) for _, r in allow)

    return baseline, permitted


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return calculate(data)


def calculate(data):
    fields(data, "environment rootNamespace identities services peerAuthentications authorizationPolicies",
           "maxUnauthorized")
    root = token(data["rootNamespace"])
    env = data["environment"]
    require(env in ("production", "nonproduction"), "环境无效")
    risk = "CRITICAL" if env == "production" else "WARNING"
    limit = limit_value(data.get("maxUnauthorized", 0))
    identities = unique(string(i) for i in array(data["identities"], True))
    require(all(valid_identity(i) for i in identities), "清单 SPIFFE 身份格式错误")
    alerts, graph, results = [], [], []

    def alert(level, code, target, message):
        alerts.append(dict(level=level, code=code, target=target, message=message))

    peers, auth = parse_policies(data, alert, risk)
    seen = set()
    exposed = D(0)
    for service in array(data["services"], True):
        fields(service, "id namespace labels category surfaces")
        sid, ns = token(service["id"]), token(service["namespace"])
        require(sid not in seen, "服务 ID 重复")
        seen.add(sid)
        tags = labels(service["labels"])
        category = service["category"]
        require(category in ("payment", "admin", "other"), "服务分类无效")

        def applies(scope):
            return scope[0] in (root, ns) and scope[1].items() <= tags.items()

        modes = {}
        for scope, mode in peers:
            if applies(scope):
                rank = "workload" if scope[1] else "mesh" if scope[0] == root else "namespace"
                require(rank not in modes, "服务匹配多个同级认证策略，优先级不确定")
                modes[rank] = mode
        effective = next((modes[k] for k in ("workload", "namespace", "mesh")
                          if modes.get(k, "UNSET") != "UNSET"), "UNSET")
        if effective == "UNSET":
            alert(risk, "STRICT_UNVERIFIED", sid, "无法确认默认 mTLS 为 STRICT")
        baseline, permitted = authorization(auth, applies, sid, category, alert)
        routes = set()
        for surface in array(service["surfaces"], True):
            fields(surface, "method path approved")
            method, route = token(surface["method"], METHOD), path(surface["path"])
            require((method, route) not in routes, "重复接口")
            routes.add((method, route))
            approved = unique(string(i) for i in array(surface["approved"]))
            require(set(approved) <= set(identities), "批准身份未登记")
            for identity in identities:
                if permitted(identity, method, route):
                    ok = identity in approved
                    graph.append(dict(identity=identity, service=sid, method=method, path=route, approved=ok))
                    if not ok:
                        exposed += D(1)
        results.append(dict(id=sid, defaultMtls=effective, defaultDeny=baseline))
    if exposed > limit:
        alert("CRITICAL", "EXPOSURE_LIMIT", "mesh", f"未批准放行 {exposed} 条，超过上限 {limit}")
    return dict(title=TITLE, environment=env, policy=TAG, disclaimer=NOTICE,
                maxUnauthorized=str(limit), unauthorized=str(exposed), allowed=str(D(len(graph))),
                services=results, graph=graph, alerts=alerts)


def demo():
    caller = "spiffe://mesh.test/ns/shop/sa/cart"
    guest = "spiffe://mesh.test/ns/shop/sa/guest"
    return dict(environment="production", rootNamespace="mesh", identities=[caller, guest],
                services=[dict(id="pay", namespace="shop", labels={"app": "pay"}, category="payment",
                               surfaces=[dict(method="POST", path="/pay", approved=[caller]),
                                         dict(method="GET", path="/status", approved=[caller])])],
                peerAuthentications=[dict(id="global", namespace="mesh", spec={"mtls": {"mode": "STRICT"}}),
                                     dict(id="legacy", namespace="shop", spec={"mtls": {"mode": "PERMISSIVE"}})],
                authorizationPolicies=[
                    dict(id="open", namespace="shop", spec={"rules": [
                        {"from": [{"source": {"principals": ["*"]}}],
                         "to": [{"operation": {"methods": ["*"], "paths": ["/*"]}}]}]}),
                    dict(id="block", namespace="shop", spec={"action": "DENY", "rules": [
                        {"from": [{"source": {"principals": [guest]}}],
                         "to": [{"operation": {"methods": ["POST"]}}]}]})])


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"环境 {r['environment']}。策略参数 {TAG}。",
             f"放行 {r['allowed']} 条，未批准 {r['unauthorized']} 条，上限 {r['maxUnauthorized']} 条。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['target']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 服务基线", "", "|服务|默认 mTLS|默认拒绝基线|", "|---|---|---|"]
    for s in r["services"]:
        lines.append(f"|{s['id']}|{s['defaultMtls']}|{'有' if s['defaultDeny'] else '无'}|")
    lines += ["", "## L7 放行图", "", "|身份|服务|方法|路径|批准|", "|---|---|---|---|---|"]
    for e in r["graph"]:
        lines.append(f"|{e['identity']}|{e['service']}|{e['method']}|`{e['path']}`|{'是' if e['approved'] else '否'}|")
    return "\n".join(lines)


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
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = audit(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
