#!/usr/bin/env python3
"""Terraform JSON 离线预审。"""
import argparse
import ipaddress
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from fnmatch import fnmatchcase
from pathlib import Path

TITLE = "Terraform / IaC 基础设施代码静态安全误配、公网暴露与成本漂移预审器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供 apply 前辅助预审，未访问云端，不构成最终安全审计或账单。"
PORTS = tuple(map(D, ("22", "3389", "3306", "5432", "6379")))
OBJECT_ACTIONS = ("s3:getobject", "s3:putobject", "s3:deleteobject")
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff]")
# Invisible marks and fillers outside Cf. Keep ordinary combining accents.
INVISIBLES = re.compile(
    r"[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180d\u180f\u2800\u3164\uffa0"
    r"\ufe00-\ufe0f\U000e0100-\U000e01ef]"
)
BUCKET = {"aws_s3_bucket", "bucket", "storage_bucket", "google_storage_bucket"}
DB = {"aws_db_instance", "aws_rds_cluster", "db", "database"}
VOLUME = {"aws_ebs_volume", "volume"}
BACKUP = {"aws_db_snapshot", "aws_ebs_snapshot", "backup", "aws_backup_vault"}
STATEFUL = BUCKET | DB | VOLUME | BACKUP | {"aws_kms_key", "kms_key", "aws_vpc", "vpc"}
IAM = {"aws_iam_policy", "aws_iam_role_policy", "aws_iam_user_policy",
       "aws_iam_group_policy", "iam_policy", "aws_s3_bucket_policy"} | BUCKET
GROUPS = {"aws_security_group", "security_group"}
STANDALONE_RULES = {"aws_security_group_rule", "aws_vpc_security_group_ingress_rule"}
ACTIONS = {("create",): "create", ("delete",): "delete", ("update",): "update",
           ("no-op",): "no-op", ("replace",): "replace",
           ("delete", "create"): "replace", ("create", "delete"): "replace"}


class ValueConflict(ValueError):
    """Individually valid values contradict each other."""


def require(ok, message="字段缺失或类型无效"):
    if not ok:
        raise ValueError(message)


def obj(value):
    require(isinstance(value, dict), "应为对象")
    return value


def array(value):
    require(isinstance(value, list), "应为数组")
    return value


def label(value):
    require(isinstance(value, str) and value.strip() == value and value
            and value.isprintable() and not INVISIBLES.search(value), "标识无效")
    value.encode("utf-8")
    return value


def visible_text(value):
    return "".join(c for c in INVISIBLES.sub("", value) if unicodedata.category(c) != "Cf")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "JSON 键重复")
    return result


def literal(value):
    require(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value), "仅支持有限定点数")
    return D(value)


def loads(text):
    return json.loads(text, parse_int=literal, parse_float=literal,
                      parse_constant=literal, object_pairs_hook=unique)


def json_leaves(value, *, include_keys=False):
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            if include_keys:
                yield from item.keys()
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
        else:
            yield item


def validate_text(value):
    for item in json_leaves(value, include_keys=True):
        if isinstance(item, str):
            require(not CONTROL.search(item), "字符串含控制字符或无效码位")


def same_snapshot(left, right):
    pending = [(left, right)]
    while pending:
        a, b = pending.pop()
        if isinstance(a, dict):
            if not isinstance(b, dict) or a.keys() != b.keys():
                return False
            pending.extend((a[key], b[key]) for key in a)
        elif isinstance(a, list):
            if not isinstance(b, list) or len(a) != len(b):
                return False
            pending.extend(zip(a, b))
        # JSON booleans are distinct from numbers, including 0 and 1.
        elif isinstance(a, bool) != isinstance(b, bool) or a != b:
            return False
    return True


def number(value, places=6, limit=D("1000000000000")):
    require(not isinstance(value, bool) and isinstance(value, (D, int, str)), "数值类型无效")
    n = literal(value) if isinstance(value, str) else D(value)
    require(n.is_finite() and 0 <= n <= limit and n.as_tuple().exponent >= -places,
            "数值超界或精度无效")
    return n or D(0)


def money(value):
    rounded = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded or D("0.00"), "f")


def modules(node):
    yield from array(obj(node).get("resources", []))
    for child in array(node.get("child_modules", [])):
        yield from modules(child)


def managed(row):
    mode = obj(row).get("mode", "managed")
    require(mode in ("managed", "data"), "资源模式无效")
    return mode == "managed"


def records(data):
    sources = data.keys() & {"resource_changes", "values", "resources"}
    require(len(sources) == 1, "须提供唯一计划或状态来源")
    if "resource_changes" in data:
        for row in array(data["resource_changes"]):
            change = obj(obj(row).get("change"))
            actions = array(change.get("actions"))
            require(all(isinstance(a, str) for a in actions))
            if not managed(row):
                continue
            action = ACTIONS.get(tuple(actions))
            require(action, "不支持的动作")
            before, after = change.get("before"), change.get("after")
            require((before is None) == (action == "create") and
                    (after is None) == (action == "delete"), "动作与快照冲突")
            mask = change.get("after_unknown")
            yield row, action, before, after, {} if mask is None else mask
    elif "values" in data:
        for row in modules(obj(data["values"]).get("root_module")):
            if managed(row):
                yield row, "state", None, obj(row.get("values")), {}
    else:
        for row in array(data["resources"]):
            if not managed(row):
                continue
            kind = label(row.get("type"))
            base = label(row.get("name"))
            if row.get("module") is not None:
                base = label(row["module"]) + "." + kind + "." + base
            else:
                base = kind + "." + base
            for inst in array(row.get("instances")):
                address = base
                if "index_key" in obj(inst):
                    index = inst["index_key"]
                    suffix = (json.dumps(label(index), ensure_ascii=False)
                              if isinstance(index, str) else format(number(index, 0), "f"))
                    address += "[" + suffix + "]"
                yield dict(row, address=address), "state", None, obj(inst.get("attributes")), {}


def strings(value):
    items = value if isinstance(value, list) else [value]
    require(items, "空策略字段")
    return [label(item) for item in items]


def has_condition(condition):
    effective = bool(obj(condition))
    for operator, terms in condition.items():
        label(operator)
        if not obj(terms):
            effective = False
        for key, value in terms.items():
            label(key)
            items = value if isinstance(value, list) else [value]
            require(items, "策略条件值为空")
            for item in items:
                require(isinstance(item, (bool, int, D)) or
                        (isinstance(item, str) and item.strip()), "策略条件值无效")
    return effective


def inspect_policy(policy, emit, bucket):
    document = policy
    if isinstance(policy, str):
        document = loads(policy)
        validate_text(document)
    statements = obj(document).get("Statement")
    require(statements, "策略缺少有效语句")
    for item in statements if isinstance(statements, list) else [statements]:
        effect = obj(item).get("Effect")
        require(effect in ("Allow", "Deny"), "策略 Effect 无效")
        require(("Action" in item) != ("NotAction" in item), "策略操作冲突或缺失")
        require(("Resource" in item) != ("NotResource" in item), "策略资源冲突或缺失")
        actions = strings(item["Action"] if "Action" in item else item["NotAction"])
        resources = strings(item["Resource"] if "Resource" in item else item["NotResource"])
        conditional = has_condition(item.get("Condition", {}))
        principal = item.get("Principal", {})
        if isinstance(principal, dict):
            principal = principal.get("AWS", "restricted")
        anonymous = bucket and "*" in strings(principal)
        if effect == "Deny" or ("NotResource" in item and "*" in resources):
            continue
        # Only * and ? are wildcards. Escape fnmatch's character-class opener.
        public = anonymous and "Action" in item and any(
            fnmatchcase(target, action.lower().replace("[", "[[]"))
            for action in actions for target in OBJECT_ACTIONS)
        wildcard = ("Action" in item and "Resource" in item and
                    ("*" in actions or "*:*" in actions) and "*" in resources)
        if conditional and (public or wildcard):
            emit("CONDITIONAL_POLICY", "条件策略需复核", "WARN")
        else:
            if wildcard:
                emit("IAM_WILDCARD", "同一 Allow 语句允许任意操作和资源")
            if public:
                emit("PUBLIC_BUCKET", "桶策略允许匿名对象访问")


def protocol(value):
    if isinstance(value, str):
        token = label(value).lower()
        if re.fullmatch(r"[a-z][a-z0-9_-]*", token):
            return token
        value = literal(token)
    require(type(value) in (int, D), "协议类型无效")
    n = D(value)
    integral = n.to_integral_value(rounding=ROUND_HALF_UP)
    require(n.is_finite() and n == integral, "协议编号须为整数")
    return format(integral, "f")


def parse_network(source):
    network = ipaddress.ip_network(label(source))
    if network.version == 6 and network.network_address.scope_id is not None:
        # Scope IDs affect equality, but add no addresses to a CIDR union.
        return ipaddress.IPv6Network((int(network.network_address), network.prefixlen))
    return network


def covers_internet(networks):
    for version in (4, 6):
        family = (n for n in networks if n.version == version)
        if any(n.prefixlen == 0 for n in ipaddress.collapse_addresses(family)):
            return True
    return False


def report_ports(hits, emit, conditional=False):
    prefix = "协议未知，若为 TCP，" if conditional else ""
    if hits:
        emit("PUBLIC_PORT", prefix + "公网入站覆盖端口 " + "、".join(map(str, hits)),
             "WARN" if conditional else "CRITICAL")
    else:
        emit("PUBLIC_INGRESS", prefix + "其他端口公网入站", "WARN")


def mask_at(mask, key):
    """A boolean mask applies to the whole subtree. Missing entries are known."""
    if isinstance(mask, bool):
        return mask
    if isinstance(key, int):
        entries = array(mask)
        return entries[key] if key < len(entries) else False
    return obj(mask).get(key, False)


def validate_rule_mask(mask):
    require(isinstance(mask, (dict, bool)), "入站规则掩码无效")
    for key in ("ip_protocol", "protocol", "from_port", "to_port"):
        require(type(mask_at(mask, key)) is bool, "协议和端口掩码须为布尔值")


def port_bound(rule, mask, key, optional=False):
    value = rule.get(key)
    if value is None and (optional or mask_at(mask, key)):
        return None
    return number(value, 0, D(65535))


def ingress(rule, emit, mask=False):
    sources = []
    for key in ("cidr_blocks", "ipv6_cidr_blocks"):
        if rule.get(key) is not None:
            sources.extend(array(rule[key]))
    for key in ("cidr_ipv4", "cidr_ipv6", "cidr_ip"):
        if rule.get(key) is not None:
            sources.append(rule[key])
    try:
        networks = [parse_network(s) for s in sources]
    except ValueError as exc:
        raise ValueError("CIDR 无效") from exc
    keys = ("ip_protocol", "protocol")
    proto = next((protocol(rule[key]) for key in keys if rule.get(key) is not None), None)
    conditional = proto is None and any(mask_at(mask, key) for key in keys)
    if proto is None:
        proto = "tcp"
    if proto in ("icmp", "icmpv6", "1", "58"):
        return
    all_ports = proto in ("-1", "all")
    if not all_ports and proto not in ("tcp", "udp", "6", "17"):
        emit("PROTOCOL", "协议未覆盖", "WARN")
        return
    low, high = (port_bound(rule, mask, key, optional=all_ports) for key in ("from_port", "to_port"))
    if low is not None and high is not None:
        require(low <= high, "端口区间倒置")
    if all_ports:
        low, high = D(0), D(65535)
        protocols = ("tcp", "udp")
    elif low is None or high is None:
        return
    else:
        protocols = ("tcp" if proto in ("tcp", "6") else "udp",)
    if covers_internet(networks):
        report_ports([p for p in PORTS if low <= p <= high], emit, conditional)
    elif networks:
        return (protocols, low, high, networks), conditional


def combined_exposure(partial):
    """Return sensitive hits and whether any ordinary port is public."""
    if len(partial) < 2 or not covers_internet([n for _, _, _, nets in partial for n in nets]):
        return [], False

    # Only combine CIDRs simultaneously allowed on the same protocol and port.
    def exposed(port):
        for proto in ("tcp", "udp"):
            networks = [n for protocols, low, high, nets in partial
                        if proto in protocols and low <= port <= high for n in nets]
            if covers_internet(networks):
                return True
        return False

    hits = [p for p in PORTS if exposed(p)]
    # Coverage can grow only at interval starts. If a start is sensitive,
    # the first ordinary port after it can still share the same coverage.
    candidates = set()
    for _, low, high, _ in partial:
        while low in PORTS:
            low += 1
        if low <= high:
            candidates.add(low)
    return hits, any(exposed(p) for p in sorted(candidates))


def inspect_ingress(rules, emit, masks=False):
    known, assumed = [], []
    for index, rule in enumerate(rules):
        mask = mask_at(masks, index)
        if rule is None and mask is True:
            continue
        entry = ingress(obj(rule), emit, mask)
        if entry:
            coverage, conditional = entry
            (assumed if conditional else known).append(coverage)

    confirmed, ordinary = combined_exposure(known)
    if confirmed or ordinary:
        report_ports(confirmed, emit)
    if assumed:
        possible, possible_ordinary = combined_exposure(known + assumed)
        extra = [p for p in possible if p not in confirmed]
        if extra or (possible_ordinary and not ordinary):
            report_ports(extra, emit, conditional=True)


def security(kind, values, emit, mask=False):
    v = values
    tags = {}
    for key in ("tags_all", "tags"):
        if v.get(key) is not None:
            source = obj(v[key])
            require(all(x is None or isinstance(x, str) for x in source.values()),
                    "标签值应为字符串")
            tags.update(source)
    for key in ("env", "cost_center", "owner"):
        raw = tags.get(key) or ""
        visible = visible_text(raw)
        tags[key] = visible.strip()
        if not tags[key]:
            emit("MISSING_TAG", "缺少标签 " + key, "WARN")
        elif visible != raw:
            emit("TAG_FORMAT", "标签值含 Unicode 格式字符或不可见字符 " + key, "WARN")
    if kind in BUCKET | {"aws_s3_bucket_acl"}:
        for key in ("public_read", "public_write"):
            if v.get(key) is not None:
                require(type(v[key]) is bool)
        acl = v.get("acl")
        if acl is not None:
            require(isinstance(acl, str) and acl.strip() == acl and visible_text(acl) == acl,
                    "ACL 无效")
            acl = acl.lower()
        if (acl in ("public-read", "public-read-write", "public-write")
                or v.get("public_read") or v.get("public_write")):
            emit("PUBLIC_BUCKET", "桶允许公开读或写")
    if kind in IAM and v.get("policy") is not None:
        inspect_policy(v["policy"], emit, kind in BUCKET | {"aws_s3_bucket_policy"})
    if kind in GROUPS:
        rules = [] if v.get("ingress") is None else array(v["ingress"])
        inspect_ingress(rules, emit, mask_at(mask, "ingress"))
    elif kind in STANDALONE_RULES:
        direction = v.get("type") if kind == "aws_security_group_rule" else "ingress"
        require(direction in ("ingress", "egress"))
        if direction == "ingress":
            ingress(v, emit, mask)
    if kind in DB | VOLUME | BACKUP:
        flags = [v[k] for k in ("encrypted", "storage_encrypted") if v.get(k) is not None]
        require(all(type(x) is bool for x in flags), "加密标记须为布尔值")
        if len(set(flags)) > 1:
            raise ValueConflict("加密标记冲突")
        kms = v.get("kms_key_arn") if kind == "aws_backup_vault" else None
        require(kms is None or isinstance(kms, str), "密钥标识须为字符串")
        if kms and kms.strip():
            label(kms)
        elif not flags:
            emit("UNKNOWN_ENCRYPTION", "加密状态待核实", "WARN")
        if flags and not flags[0]:
            emit("UNENCRYPTED", "明确未启用加密")
    if kind in STATEFUL and tags["env"].lower() in ("prod", "production"):
        if v.get("deletion_protection") is not None:
            require(type(v["deletion_protection"]) is bool)
        if not v.get("deletion_protection"):
            emit("PROTECTION", "生产资源未见删除保护", "WARN")
        logging = v.get("logging")
        if logging is None:
            logging = v.get("enabled_cloudwatch_logs_exports")
        require(logging is None or isinstance(logging, (bool, list, dict)))
        if isinstance(logging, dict) and "enabled" in logging:
            logging = logging["enabled"]
            require(type(logging) is bool)
        if not logging:
            emit("LOGGING", "生产资源未见日志配置", "WARN")


def unknown(value):
    found = False
    for flag in json_leaves(value):
        require(type(flag) is bool, "未知值掩码无效")
        found |= flag
    return found


def snapshot_cost(snapshot, kind, rates, mask):
    if snapshot is None:
        return D(0)
    obj(snapshot)
    unknown_qty = mask_at(mask, "quantity")
    unknown_sku = mask_at(mask, "sku")
    require(type(unknown_qty) is bool and type(unknown_sku) is bool, "计价掩码须为布尔值")
    qty = snapshot.get("quantity", 1)
    sku = snapshot.get("sku", kind)
    if qty is not None or not unknown_qty:
        qty = number(qty)
    if sku is not None or not unknown_sku:
        sku = label(sku)
    if unknown_qty or unknown_sku or sku not in rates:
        return None
    return qty * rates[sku]


def calculate(data):
    validate_text(data)
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return audit(obj(data))


def audit(data):
    rates = {label(k): number(v) for k, v in obj(data.get("unit_rates", {})).items()}
    cap = number(data["monthly_budget_cap"], 2) if "monthly_budget_cap" in data else None
    approved = [label(a) for a in array(data.get("approved_destroy", []))]
    require(len(set(approved)) == len(approved), "批准地址重复")
    pending = set(approved)
    seen = set()
    alerts, rows = [], []
    total = D(0)
    complete = True
    for row, action, before, after, mask in records(data):
        address = label(row.get("address"))
        resource_type = label(row.get("type"))
        # Only rule selection ignores case. Preserve identity and default SKU.
        kind = resource_type.lower()
        require(address not in seen, "资源地址重复")
        seen.add(address)

        def emit(code, message, level="CRITICAL"):
            alerts.append(dict(address=address, level=level, code=code, message=message))

        if action in ("delete", "replace") and kind in STATEFUL:
            if address in pending:
                pending.remove(address)
                emit("APPROVED_DESTROY", "已列入批准清单的破坏性变更", "WARN")
            else:
                emit("DESTROY", "有状态资源未经批准删除或替换")
        require(isinstance(mask, (dict, bool)))
        if unknown(mask):
            emit("UNKNOWN_VALUES", "计划含尚未确定的属性", "WARN")
        if kind in GROUPS:
            # Validate the complete mask even when after has fewer (or no) rules.
            masks = mask_at(mask, "ingress")
            if not isinstance(masks, bool):
                for entry in array(masks):
                    validate_rule_mask(entry)
        elif kind in STANDALONE_RULES:
            validate_rule_mask(mask)
        if after is not None:
            security(kind, obj(after), emit, mask)
        old_cost = snapshot_cost(before, resource_type, rates, False)
        new_cost = snapshot_cost(after, resource_type, rates, mask)
        if action in ("state", "no-op"):
            if action == "no-op" and not same_snapshot(before, after):
                raise ValueConflict("无变更动作与快照冲突")
            delta = D(0)
        elif old_cost is None or new_cost is None:
            complete = False
            delta = None
            emit("UNPRICED", "费率缺失或计费参数未知，无法判定总增量", "WARN")
        else:
            delta = new_cost - old_cost
            total += delta
        rows.append(dict(address=address, type=resource_type, action=action,
                         monthly_delta=None if delta is None else money(delta)))
    require(rows, "未找到受管资源")
    require(not pending, "批准地址未匹配有状态删除或替换")
    monthly = money(total) if complete else None
    if cap is not None and complete and D(monthly) > cap:
        alerts.append(dict(address=None, level="CRITICAL", code="OVER_BUDGET",
                           message="月度净增量超过拟议上限"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, resources=rows,
                alerts=alerts, cost_complete=complete, monthly_delta=monthly,
                annual_delta=money(total * D(12)) if complete else None,
                monthly_budget_cap=money(cap) if cap is not None else None)


def demo():
    tags = dict(env="prod", owner="team-a", cost_center="group-a")
    return dict(unit_rates={"aws_db_instance": "80", "aws_security_group": "0"},
                monthly_budget_cap="70", resource_changes=[
                    dict(address="aws_db_instance.main", type="aws_db_instance",
                         change=dict(actions=["delete", "create"],
                                     before=dict(quantity=1), after=dict(quantity=2,
                                     storage_encrypted=True, tags=tags))),
                    dict(address="aws_security_group.edge", type="aws_security_group",
                         change=dict(actions=["create"], after=dict(tags=tags, ingress=[
                             dict(protocol="tcp", from_port=22, to_port=22,
                                  cidr_blocks=["0.0.0.0/0"]),
                             dict(protocol="tcp", from_port=443, to_port=443,
                                  cidr_blocks=["10.0.0.0/8"])])))])


def markdown(report):
    def escape(s):
        # Keep literal character references such as &#97; distinct from their decoded text.
        s = s.replace("&", "&amp;")
        return re.sub(r"([\\|<>*_\x60\[\]])", r"\\\1", s)

    lines = [f"# {TITLE}", "", NOTICE, "", f"规则、费率与预算均为{POLICY}。",
             "", "## 风险提示", ""]
    for item in report["alerts"]:
        lines.append(f"- **{item['level']}** {item['code']} "
                     f"{escape(item['address'] or '合计')}　{item['message']}")
    if not report["alerts"]:
        lines.append("未发现已覆盖规则的风险。")
    lines += ["", "## 成本漂移", "",
              f"月度净增量 {report['monthly_delta'] or '未知'}，"
              f"年化净增量 {report['annual_delta'] or '未知'}，"
              f"月增量上限 {report['monthly_budget_cap'] or '未设置'}。",
              "", "|资源|类型|动作|月增量|", "|---|---|---|---:|"]
    for row in report["resources"]:
        lines.append(f"|{escape(row['address'])}|{escape(row['type'])}|"
                     f"{row['action']}|{row['monthly_delta'] or '未知'}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except ValueConflict as exc:
        print("[ERROR] 值冲突，" + str(exc), file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        detail = str(exc) if type(exc) is ValueError else "请检查文件、编码与数据结构"
        print("[ERROR] 输入无效，" + detail, file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
