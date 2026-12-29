#!/usr/bin/env python3
"""多云 IAM 归一化策略静态审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from fnmatch import fnmatchcase
from ipaddress import collapse_addresses, ip_network
from pathlib import Path


TITLE = "多云 IAM 最小权限策略、提权路径（Privilege Escalation）与跨账号信任静态审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助静态审查，不模拟实际授权，不构成最终审计结论。"
DIRECT = ("iam:CreatePolicyVersion", "iam:AttachUserPolicy", "iam:PutRolePolicy")
LAUNCH = ("ec2:RunInstances", "lambda:CreateFunction", "lambda:UpdateFunctionConfiguration",
          "compute:CreateInstance", "ecs:RunTask")
CREATORS = ("iam:CreateUser", "iam:CreateRole")
PASS = "iam:PassRole"
ASSUME = "sts:AssumeRole"
HIGH = DIRECT + LAUNCH + CREATORS + (PASS, ASSUME)
ADMIN = {"AdministratorAccess", "arn:aws:iam::aws:policy/AdministratorAccess",
         "Owner", "roles/owner", "AdminAccess"}
ACTION = r"[A-Za-z0-9*?-]+:[A-Za-z0-9_.*?/-]+|[*]"
TOKEN = r"[A-Za-z0-9_./:@+=,*?-]+"
IDENT = r"[A-Za-z0-9_-]{1,64}"
SCOPE_KEYS = {"aws:sourceaccount", "aws:sourcearn", "aws:principalarn",
              "aws:principalorgid", "aws:sourcevpc", "aws:sourcevpce",
              "aws:requestedregion", "iam:permissionsboundary"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def array(value, empty=False):
    require(isinstance(value, list) and (empty or value), "需要有效数组")
    return value


def token(value, pattern=TOKEN):
    require(isinstance(value, str) and re.fullmatch(pattern, value), "标识或模式无效")
    return value


def strings(value, pattern=TOKEN):
    items = [value] if isinstance(value, str) else array(value)
    return [token(x, pattern) for x in items]


def concrete(value, pattern=TOKEN):
    require(not set("*?").intersection(token(value, pattern)), "此处不可使用通配符")
    return value


def threshold(value):
    require(not isinstance(value, bool) and isinstance(value, (int, D, str))
            and re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", str(value)), "阈值格式错误")
    n = D(value)
    require(D(0) <= n <= D(100) and n.as_tuple().exponent >= -2, "阈值应为 0 至 100，最多两位小数")
    return abs(n).quantize(D("0.01"), rounding=ROUND_HALF_UP)


def ip_scoped(values):
    # Parse every value, even when an earlier range already covers a family.
    families = {4: [], 6: []}
    for value in values:
        network = ip_network(value, strict=False)
        families[network.version].append(network)
    return not any(network.prefixlen == 0 for family in families.values()
                   for network in collapse_addresses(family))


def conditions(obj):
    fields(obj, "", "Bool StringEquals ArnEquals IpAddress")
    require(obj, "Condition 不能为空")
    scope = mfa = external = False
    for op, mapping in obj.items():
        require(isinstance(mapping, dict) and mapping, "条件须为非空对象")
        grouped = {}
        for key, value in mapping.items():
            group = grouped.setdefault(token(key).lower(), [])
            if op == "Bool":
                require(isinstance(value, bool) or value in ("true", "false"), "Bool 条件错误")
                group.append(value in (True, "true"))
            else:
                group.extend(strings(value))
        for k, values in grouped.items():
            if op == "Bool" and k == "aws:multifactorauthpresent":
                mfa = all(values)
            elif op == "IpAddress" and k == "aws:sourceip":
                scope |= ip_scoped(values)
            elif op in ("StringEquals", "ArnEquals"):
                fixed = all("*" not in v and "?" not in v for v in values)
                if op == "StringEquals" and k == "sts:externalid":
                    external = fixed
                if k in SCOPE_KEYS:
                    scope |= fixed
    return scope, mfa, external


def normalize_resource(pattern):
    """Each wildcard run requires one character per '?' and at most one star."""
    def normalize_run(match):
        run = match.group()
        return "?" * run.count("?") + ("*" if "*" in run else "")

    return re.sub(r"[*?]+", normalize_run, pattern)


def statements(doc, trust=False):
    fields(doc, "Statement", "Version Id")
    for key in ("Id", "Version"):
        if key in doc:
            token(doc[key], IDENT)
    rows = doc["Statement"]
    seen = set()
    for index, row in enumerate([rows] if isinstance(rows, dict) else array(rows), 1):
        fields(row, "Effect Action " + ("Principal" if trust else "Resource"), "Condition Sid")
        sid = token(row.get("Sid", str(index)), IDENT)
        require(sid not in seen, "重复 Sid")
        seen.add(sid)
        require(row["Effect"] in ("Allow", "Deny"), "Effect 无效")
        actions = strings(row["Action"], ACTION)
        flags = conditions(row["Condition"]) if "Condition" in row else (False,) * 3
        if trust:
            principal = row["Principal"]
            if isinstance(principal, dict):
                fields(principal, "", "AWS Service Federated")
                require(principal, "Principal 不能为空")
                targets = [v for vals in principal.values() for v in strings(vals)]
            else:
                targets = strings(principal)
        else:
            targets = [normalize_resource(r) for r in strings(row["Resource"])]
        yield sid, row["Effect"], actions, targets, flags, "Condition" in row


def matches(patterns, action):
    return any(fnmatchcase(action.lower(), p.lower()) for p in patterns)


def universal(pattern):
    # A concrete resource, service or operation always has at least one character.
    return "*" in pattern and pattern.replace("*", "") in ("", "?")


def all_actions(actions):
    return any(all(universal(part) for part in a.split(":")) for a in actions)


def resources_overlap(left, right):
    """Decide whether two case-sensitive * / ? globs have a common match."""
    if "*" not in left and "?" not in left:
        return fnmatchcase(left, right)
    if "*" not in right and "?" not in right:
        return fnmatchcase(right, left)
    if left == right or universal(left) or universal(right):
        return True

    def compatible(a, b):
        return a == b or a == "?" or b == "?"

    if "*" in left and "*" in right:
        # Only anchored ends must agree. Between them, concatenate both sets
        # of interior fragments: each pattern's stars absorb the other's.
        for pairs in (zip(left, right), zip(reversed(left), reversed(right))):
            for a, b in pairs:
                if a == "*" or b == "*":
                    break
                if not compatible(a, b):
                    return False
        return True

    # At least one side has a fixed length, possibly with '?' positions.
    # Match each fragment as early as possible, extending the last star on mismatch.
    fixed, pattern = (right, left) if "*" in left else (left, right)
    i = j = 0
    star = None
    while i < len(fixed):
        if j < len(pattern) and pattern[j] == "*":
            star, start = j, i
            j += 1
        elif j < len(pattern) and compatible(fixed[i], pattern[j]):
            i += 1
            j += 1
        elif star is not None:
            start += 1
            i, j = start, star + 1
        else:
            return False
    return all(c == "*" for c in pattern[j:])


def audit_subject(obj, alerts):
    fields(obj, "id cloud policies",
           "managed_policies permission_boundary trust_policy third_party delegated_creator "
           "admin_roles observed_actions")
    identity = token(obj["id"], IDENT)
    cloud = token(obj["cloud"], IDENT)
    for key in ("third_party", "delegated_creator"):
        require(isinstance(obj.get(key, False), bool), "标志必须为布尔值")
    require(not obj.get("third_party") or "trust_policy" in obj, "第三方角色缺少信任策略")
    admins = [concrete(x) for x in array(obj.get("admin_roles", []), True)]
    managed = [concrete(x) for x in array(obj.get("managed_policies", []), True)]
    docs = array(obj["policies"], True)
    require(docs or managed or "trust_policy" in obj, "主体没有可审计策略")

    def alert(code, source, message, level="CRITICAL"):
        alerts.append(dict(id=identity, level=level, code=code, source=source, message=message))

    if "trust_policy" in obj:
        for sid, effect, actions, principals, flags, _ in statements(obj["trust_policy"], True):
            if effect != "Allow":
                continue
            source = "trust/" + sid
            if any("*" in p or "?" in p for p in principals):
                alert("PUBLIC_TRUST", source, "信任主体含通配符")
            if matches(actions, ASSUME):
                if obj.get("third_party") and not flags[2]:
                    alert("MISSING_EXTERNAL_ID", source, "第三方信任缺少固定 ExternalId")
                if not flags[1]:
                    alert("MISSING_MFA", source, "角色信任未要求 MFA", "WARNING")

    grants, denies, bounds = [], [], []
    bounded = "permission_boundary" in obj
    seen = set()
    if bounded:
        boundary = obj["permission_boundary"]
        for sid, effect, actions, resources, flags, conditional in statements(boundary):
            if effect == "Allow":
                bounds.append((actions, resources))
                if all_actions(actions) and any(map(universal, resources)) and not flags[0]:
                    alert("OPEN_BOUNDARY", "boundary/" + sid, "权限边界未限制动作和资源", "WARNING")
            elif not conditional:
                denies.append((actions, resources))
        if "Id" in boundary:
            seen.add(boundary["Id"])

    for index, doc in enumerate(docs, 1):
        label = doc.get("Id", str(index)) if isinstance(doc, dict) else str(index)
        token(label, IDENT)
        require(label not in {"trust", "boundary", "managed"}, "策略 Id 与保留来源冲突")
        require(label not in seen, "重复策略 Id")
        seen.add(label)
        for sid, effect, actions, resources, flags, conditional in statements(doc):
            source = label + "/" + sid
            if effect == "Deny":
                if not conditional:
                    denies.append((actions, resources))
                continue
            if not flags[0]:
                if all_actions(actions):
                    alert("WILDCARD_ACTION", source, "未限定范围的全动作授权")
                if any(map(universal, resources)):
                    alert("WILDCARD_RESOURCE", source, "未限定范围的全资源授权", "WARNING")
            grants.append((source, actions, resources, flags[1]))
    for policy in sorted(set(managed)):
        if policy in ADMIN:
            alert("ADMIN_MANAGED", "managed", "管理员等价策略 " + policy)
            grants.append(("managed/" + policy, ["*"], ["*"], False))
        else:
            alert("UNKNOWN_MANAGED", "managed", "未展开托管策略 " + policy, "WARNING")

    def permitted(action, target):
        def denied(resource):
            # Both sides use normalized resource globs. Overlap alone is insufficient.
            return any(matches(a, action) and any(
                universal(r) or r == resource or (not set("*?").intersection(resource)
                                                  and fnmatchcase(resource, r)) for r in rs)
                       for a, rs in denies)

        if denied(target):
            return False
        if not bounded:
            return True
        for actions, resources in bounds:
            if not matches(actions, action):
                continue
            for r in resources:
                if not denied(r) and resources_overlap(target, r):
                    return True
        return False

    paths = {}
    for source, actions, resources, mfa in grants:
        sensitive = []
        for action in HIGH:
            if not matches(actions, action) or not any(permitted(action, r) for r in resources):
                continue
            paths.setdefault(action, source)
            sensitive.append(action)
            if action in DIRECT:
                alert("ESCALATION_PRIMITIVE", source, "复核高危授权 " + action)
            if action == ASSUME:
                for role in sorted(set(admins)):
                    if any(fnmatchcase(role, r) for r in resources) and permitted(action, role):
                        alert("ASSUME_ADMIN", source, "可指向管理员角色 " + role)
        if sensitive and not mfa:
            alert("MISSING_MFA", source, "未要求 MFA " + ", ".join(sensitive), "WARNING")
    for action in LAUNCH:
        if PASS in paths and action in paths:
            alert("PASS_AND_LAUNCH", paths[PASS] + "+" + paths[action], PASS + " + " + action)
    if not bounded and (obj.get("delegated_creator") or any(a in paths for a in CREATORS)):
        alert("MISSING_BOUNDARY", "subject", "委派创建者缺少权限边界")

    unused = ratio = None
    if "observed_actions" in obj:
        observed = {concrete(a, ACTION).lower() for a in array(obj["observed_actions"], True)}
        unused = sorted(a for a in paths if a.lower() not in observed)
        if paths:
            rate = D(len(unused)) * D(100) / D(len(paths))
            ratio = format(rate.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")
        if unused:
            alert("UNUSED_HIGH", "history", "未观察到 " + ", ".join(unused), "WARNING")
    return dict(id=identity, cloud=cloud, high_actions=sorted(paths), unused_actions=unused,
                excess_pct=ratio)


def audit(data):
    fields(data, "subjects", "high_threshold")
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        limit = threshold(data.get("high_threshold", 70))
        alerts = []
        results = [audit_subject(s, alerts) for s in array(data["subjects"])]
        require(len({s["id"] for s in results}) == len(results), "重复主体 id")
        score = min(D(100), sum((D(30) if a["level"] == "CRITICAL" else D(5)
                                for a in alerts), D(0)))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, high_threshold=format(limit, "f"),
                    risk_score=format(score, "f"), high_risk=score >= limit,
                    subjects=results, alerts=alerts)


def markdown(report):
    lines = ["# " + TITLE, "", NOTICE, "", f"评分规则及阈值均为{POLICY}。",
             f"风险分 {report['risk_score']}/100，高风险阈值 {report['high_threshold']}，"
             + ("已达到" if report["high_risk"] else "未达到"), "", "## 最小权限复核", "",
             "|主体|云|高权限动作|未观察动作|冗余率|", "|---|---|---|---|---|"]
    for s in report["subjects"]:
        unused = s["unused_actions"]
        pct = "—" if s["excess_pct"] is None else s["excess_pct"] + "%"
        lines.append("|" + "|".join([s["id"], s["cloud"], ", ".join(s["high_actions"]) or "无",
                                    "无历史" if unused is None else ", ".join(unused) or "无", pct]) + "|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** `{a['code']}` {a['id']} `{a['source']}` {a['message']}"
                 for a in report["alerts"])
    return "\n".join(lines if report["alerts"] else lines + ["无预警。"])


def demo():
    return {"subjects": [
        {"id": "reader", "cloud": "A", "policies": [{"Statement": {
            "Effect": "Allow", "Action": "storage:GetObject", "Resource": "archive/item"}}]},
        {"id": "builder", "cloud": "B", "delegated_creator": True,
         "policies": [{"Statement": {"Effect": "Allow", "Resource": "*",
                        "Action": [PASS, LAUNCH[0], DIRECT[0]]}}],
         "observed_actions": [PASS], "third_party": True,
         "trust_policy": {"Statement": {"Effect": "Allow", "Action": ASSUME, "Principal": "*"}}}]}


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 重复字段")
    return obj


def number(raw):
    require("e" not in raw.lower() and raw not in ("NaN", "Infinity", "-Infinity"), "非法数字")
    return D(raw)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=["json", "md"], default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=number, parse_float=number, parse_constant=number)
        report = audit(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
