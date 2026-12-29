#!/usr/bin/env python3
"""离线审计 DNS 区文件快照。"""
import argparse
import ipaddress
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal as D, DecimalException, Inexact, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "DNS 解析记录（SPF / DKIM / DMARC / CAA / TTL）邮件送达率与子域名劫持风险审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
POLICY = f"{TAG}：RSA 至少 2048 位，TTL 30–86400 秒，旧版 pct 建议值 100（不代表实际覆盖率），NS 至少 2 个，建议配置 CAA 与 rua。"
NOTICE = "仅供离线辅助审计，不构成最终审计结论。未验证实际邮件对齐、送达率或云资源归属。"
ZERO = D("0")
ONE = D("1")
SPF_LIMIT = 10


def require(ok, message="输入字段或记录格式错误"):
    if not ok:
        raise ValueError(message)


def integer(value, low, high):
    require(not isinstance(value, bool) and isinstance(value, (str, int, D))
            and re.fullmatch(r"[0-9]+", str(value)), "需要十进制整数")
    n = D(value)
    require(n.is_finite() and D(low) <= n <= D(high), "数值越界")
    return n.quantize(ONE, rounding=ROUND_HALF_UP)


def legacy_pct(value):
    require(re.fullmatch(r"-?[0-9]+(?:\.0+)?", value), "旧版 pct 须为整数值")
    n = D(value)
    require(ZERO <= n <= D("100"), "旧版 pct 越界")
    return n.quantize(ONE, rounding=ROUND_HALF_UP).copy_abs()


def domain(value):
    require(isinstance(value, str) and value.isascii(), "域名无效")
    name = value.removesuffix(".").lower()
    require(len(name) <= 253 and all(re.fullmatch(
        r"[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?", label)
        for label in name.split(".")), "域名无效")
    return name


def absolute(value, origin):
    if value == "@":
        return origin
    return domain(value if value.endswith(".") else value + "." + origin)


def records(source):
    """保留引号边界，仅在引号外处理注释和续行。"""
    require(isinstance(source, str) and source.strip())
    # JSON 转义可绕过文件的 UTF-8 解码检查。合法代理对已由 JSON 解码器合并。
    require(not re.search(r"[\ud800-\udfff]", source), "区文件含未配对的 Unicode 代理码位")
    row = []
    grouped = False
    for line in re.split(r"\r\n?|\n", source):
        field_end = None
        for m in re.finditer(r'[ \t]+|;.*|"[^"\\]*"|[()]|[^ \t();"\\]+|.', line):
            word = m.group()
            require(word not in ('"', '\\'), "不支持转义或引号未闭合")
            if word.startswith(";"):
                break
            if word in ("(", ")"):
                require(grouped == (word == ")") and row, "括号不匹配")
                grouped = not grouped
            elif word[0] not in " \t":
                require(m.start() != field_end, "相邻字段缺少分隔符")
                require(not re.search(r"[\x00-\x1f\x7f-\x9f]", word), "记录含控制字符")
                row.append(word)
                field_end = m.end()
        if row and not grouped:
            yield row
            row = []
    require(not grouped, "续行未结束")


def seconds(token):
    require(re.fullmatch(r"[0-9]+", token), "TTL 须为整数秒")
    return integer(token, "0", "2147483647")


def dns_keyword(token):
    require(token.isascii(), "区文件指令、类别和类型须为 ASCII")
    return token.upper()


def zone(source, root, alert):
    index = defaultdict(dict)
    origin, default = root, None
    for row in records(source):
        if row[0].startswith("$"):
            directive = dns_keyword(row[0])
            require(directive in ("$ORIGIN", "$TTL"), "不支持的区文件指令")
            require(len(row) == 2)
            if directive == "$TTL":
                default = seconds(row[1])
            else:
                require(row[1].endswith("."))
                origin = domain(row[1])
            continue
        owner = absolute(row.pop(0), origin)
        ttl = default
        if row and row[0].isdigit():
            ttl = seconds(row.pop(0))
        if row and dns_keyword(row[0]) == "IN":
            row.pop(0)
        require(ttl is not None and len(row) >= 2, "缺少 TTL、类型或记录值")
        kind = dns_keyword(row.pop(0))
        if kind == "TXT":
            require(all(w.startswith('"') for w in row) or
                    (len(row) == 1 and '"' not in row[0]), "TXT 多段须分别加引号")
            # 每段都是独立的 DNS character-string，空段和分段位置也属于 RDATA。
            value = tuple(w.strip('"') for w in row)
        elif kind in ("NS", "CNAME"):
            require(len(row) == 1)
            value = absolute(row[0], origin)
        elif kind == "CAA":
            require(len(row) == 3 and row[0].isdigit() and re.fullmatch("[A-Za-z0-9]+", row[1]))
            integer(row[0], "0", "255")
            value = (row[1].lower(), row[2].strip('"'))
        elif kind == "SOA":
            require(len(row) == 7)
            for name in row[:2]:
                absolute(name, origin)
            for n in row[2:]:
                require(n.isdigit())
                integer(n, "0", "4294967295")
            value = tuple(row)
        elif kind == "MX":
            require(len(row) == 2 and row[0].isdigit())
            integer(row[0], "0", "65535")
            value = absolute(row[1], origin) if row[1] != "." else "."
        elif kind in ("A", "AAAA"):
            require(len(row) == 1 and "%" not in row[0])
            value = (ipaddress.IPv4Address if kind == "A" else ipaddress.IPv6Address)(row[0])
        else:
            raise ValueError("不支持的记录类型")
        # 保留首次出现的次序。TTL 逐行检查，不把重复导出的值当作多份策略。
        index[owner, kind][value] = None
        if ttl < D("30") or ttl > D("86400"):
            alert("TTL_LOW" if ttl < D("30") else "TTL_HIGH", owner,
                  f"{kind} TTL {ttl} 秒，注意查询压力或切换延迟")
    require(index, "区文件为空")
    return index


def txt_records(index, owner):
    """分段序列去重后才拼接，保留拼接结果相同的不同记录。"""
    for parts in index.get((owner, "TXT"), ()):
        yield "".join(parts)


def prefix_length(mask, maximum):
    require(re.fullmatch(r"0|[1-9][0-9]{0,2}", mask) and int(mask) <= maximum,
            "SPF 前缀长度无效")


def spf_domain(value, *, macros=False):
    """校验 SPF domain-end，宏只作语法检查，不解析实际地址。"""
    def placeholder(match):
        digits = match[1]
        require(not digits or digits.strip("0"), "SPF 宏截取数须为正数")
        return "x"

    if not (macros and value.endswith("}")):
        _, dot, last = value.removesuffix(".").rpartition(".")
        require(dot and re.fullmatch(r"[a-z0-9-]+", last) and not last.isdigit(),
                "SPF 域名末尾无效")
    if macros:
        value = re.sub(r"%\{[slodipvh]([0-9]*)r?[.\-+,/_=]*\}", placeholder, value)
    return domain(value)


def parse_spf(record):
    """先检查整条已选记录，包括不会执行的尾部。此阶段不展开引用。"""
    require(re.fullmatch(r"[ -~]+", record), "SPF 须为可打印 ASCII")
    terms, modifiers = [], {}
    for term in record.lower().split()[1:]:
        if re.fullmatch(r"[a-z][a-z0-9_.-]*=.+", term):
            name, _, value = term.partition("=")
            if name in ("redirect", "exp"):
                require(name not in modifiers, f"SPF {name} 重复")
                modifiers[name] = spf_domain(value, macros=name == "exp")
            continue
        qualifier = term[0] if term[0] in "+-~?" else "+"
        body = term[1:] if term[0] in "+-~?" else term
        kind, sep, target = body.partition(":")
        if kind == "all":
            require(not sep, "all 不接受参数")
        elif kind in ("ip4", "ip6"):
            require("%" not in target)
            if "/" in target:
                prefix_length(target.partition("/")[2], 32 if kind == "ip4" else 128)
            net = ipaddress.IPv4Network if kind == "ip4" else ipaddress.IPv6Network
            target = net(target, strict=False)
        elif kind in ("include", "exists"):
            # 宏占位符只用于语法校验，不能把不同的查询都当成 x。
            spf_domain(target, macros=kind == "exists")
            target = target.removesuffix(".")
        elif kind == "ptr":
            target = spf_domain(target) if sep else None
        else:
            m = re.fullmatch(r"(a|mx)(?::([^/]+))?(?:/([0-9]+))?(?://([0-9]+))?", body)
            require(m, "不支持的 SPF 机制")
            kind = m[1]
            host = spf_domain(m[2]) if m[2] else None
            for mask, limit in ((m[3], 32), (m[4], 128)):
                if mask:
                    prefix_length(mask, limit)
            target = host, int(m[3] or "32"), int(m[4] or "128")
        terms.append((qualifier, kind, target))
    return terms, modifiers.get("redirect")


# 路径为 (地址族, 起点, 终点开区间, (最少查找数, 最多查找数))。11 表示已超预算。
ALL_SOURCES = ((4, 0, 2**32, (0, 0)), (6, 0, 2**128, (0, 0)))


def charge(paths):
    cap = SPF_LIMIT + 1
    return tuple((v, lo, hi, (min(best + 1, cap), min(worst + 1, cap)))
                 for v, lo, hi, (best, worst) in paths)


def reachable(paths):
    return any(best <= SPF_LIMIT for _, _, _, (best, _) in paths)


def over_budget(paths):
    return any(worst > SPF_LIMIT for _, _, _, (_, worst) in paths)


def merge_paths(paths):
    """按来源和结果保留两端成本，最小值决定可达性，最大值决定后续是否可能超限。"""
    if len(paths) <= 1:
        return tuple(paths)
    events = []
    for v, lo, hi, cost in paths:
        events.append((v, lo, cost, 1))
        events.append((v, hi, cost, -1))
    active = defaultdict(int)
    merged = []
    previous = 0
    for v, point, cost, change in sorted(events):
        if active and previous < point:
            bounds = min(best for best, _ in active), max(worst for _, worst in active)
            if merged and merged[-1][0] == v and merged[-1][2:] == (previous, bounds):
                previous = merged.pop()[1]
            merged.append((v, previous, point, bounds))
        active[cost] += change
        if not active[cost]:
            del active[cost]
        previous = point
    return tuple(merged)


def full_coverage(paths):
    # 仅用于已合并、不重叠的区间。
    return sum(hi - lo for _, lo, hi, _ in paths) == 2**32 + 2**128


def consume_network(remaining, network):
    """按实际交集切分来源，匹配和剩余区间均继承各自的查找成本。"""
    start, end = int(network.network_address), int(network.broadcast_address) + 1
    matched, rest = [], []
    for v, lo, hi, cost in remaining:
        if v != network.version or hi <= start or lo >= end:
            rest.append((v, lo, hi, cost))
        else:
            matched.append((v, max(lo, start), min(hi, end), cost))
            if lo < start:
                rest.append((v, lo, start, cost))
            if hi > end:
                rest.append((v, end, hi, cost))
    return matched, tuple(rest)


def address_lookup(index, owner, kind, target, remaining, prefixes):
    """有地址证据的 a 扣除实际交集。未知 a 和 mx 只记录仍可能首次匹配的来源。"""
    host, v4, v6 = target
    host = host or owner
    known = kind == "a" and ((host, "A") in index or (host, "AAAA") in index)
    matched = []
    for version, rr, length, network in ((4, "A", v4, ipaddress.IPv4Network),
                                         (6, "AAAA", v6, ipaddress.IPv6Network)):
        key = kind, host, version
        if key in prefixes and prefixes[key] <= length:
            continue
        prefixes[key] = length
        if not known:
            matched.extend(path for path in remaining if path[0] == version)
            continue
        for address in index.get((host, rr), ()):
            hit, remaining = consume_network(remaining, network((address, length), strict=False))
            matched.extend(hit)
    return matched, remaining


def spf_terms(index, owner, root, sending, alert, sources):
    """返回静态项数、带查找成本的通过及未通过区间、证据完整性。"""
    matches = [s for s in txt_records(index, owner)
               if re.match(r"(?ai:v=spf1)(?: |\Z)", s)]
    if len(matches) != 1:
        if matches:
            alert("SPF_CONFLICT", owner, "多条 SPF 记录", True)
        elif owner != root:
            alert("SPF_UNKNOWN", owner, "缺少引用域快照，查找数不完整")
        elif sending:
            alert("SPF_MISSING", owner, "发信域缺少 SPF", True)
        return 0, sources, sources, False
    terms, redirect = parse_spf(matches[0])
    if redirect:
        terms.append(("+", "redirect", redirect))
    remaining = sources
    prefixes = {}
    missed = set()
    nonpassing_includes = set()
    count = 0
    outcomes = {True: [], False: []}
    complete = True

    def finish(check_coverage=False):
        passed = merge_paths(outcomes[True])
        failed = merge_paths(outcomes[False])
        # 查找成本随路径单调累加。先排除重试时不可能的结果，再检查剩余路径的最大成本。
        if check_coverage and not failed and not over_budget(passed) and full_coverage(passed):
            alert("SPF_OPEN", owner, "放行全部 IPv4 和 IPv6 来源", True)
        return count, passed, failed, complete

    for position, (qualifier, kind, target) in enumerate(terms):
        passes = qualifier == "+"
        if kind == "all":
            if reachable(remaining) and passes:
                alert("SPF_OPEN", owner, "可达的 all 放行剩余来源", True)
            if reachable(remaining) and qualifier not in ("-", "~"):
                alert("SPF_END", owner, "缺少 -all 或 ~all")
            outcomes[passes].extend(remaining)
            return finish()
        # 即使已知本次不会匹配，仍须计费。超预算后保留静态路径以检查引用。
        if kind not in ("ip4", "ip6"):
            count += 1
            remaining = charge(remaining)
        if kind in ("ip4", "ip6"):
            matched, remaining = consume_network(remaining, target)
        elif kind in ("a", "mx"):
            matched, remaining = address_lookup(index, owner, kind, target, remaining, prefixes)
        elif kind in ("include", "redirect"):
            subcount, passed, failed, known = yield target, remaining
            count += subcount
            complete = complete and known
            # 同一来源重试同一目标只能再次未通过，redirect 也不能恢复 pass。
            if target not in nonpassing_includes:
                outcomes[passes].extend(passed)
            if kind == "redirect" or not failed:
                outcomes[False].extend(failed)
                # 纯转交全部来源时，全覆盖风险由子策略报告，避免父策略重复告警。
                return finish(check_coverage=not full_coverage(remaining))
            nonpassing_includes.add(target)
            remaining = failed
            continue
        else:
            if kind == "ptr" and reachable(remaining):
                alert("SPF_PTR", owner, "建议移除 ptr", position=position)
            key = kind, target or owner
            if key in missed:
                continue
            missed.add(key)
            matched = remaining
        outcomes[passes].extend(matched)
        if not remaining:
            return finish(check_coverage=True)
    if reachable(remaining):
        alert("SPF_END", owner, "缺少 -all 或 ~all")
    outcomes[False].extend(remaining)
    return finish()


def audit_spf(index, root, sending, alert):
    # 缓存键包含来源区间及其预算。每处风险只报一次，每次引用仍重复计费。
    reported = set()

    def once(code, owner, message, critical=False, *, position=None):
        key = code, owner, position
        if key not in reported:
            reported.add(key)
            alert(code, owner, message, critical)

    stack = [((root, ALL_SOURCES), spf_terms(index, root, root, sending, once, ALL_SOURCES))]
    active, cache, result = {root}, {}, None
    while stack:
        key, terms = stack[-1]
        try:
            request = terms.send(result)
        except StopIteration as done:
            cache[key] = result = done.value
            active.remove(key[0])
            stack.pop()
            continue
        child, sources = request
        if child in active:
            alert("SPF_CYCLE", child, "递归引用成环，无法给出有限计数", True)
            return None, False
        if request in cache:
            result = cache[request]
        else:
            active.add(child)
            stack.append((request, spf_terms(index, child, root, sending, once, sources)))
            result = None
    count, _, _, complete = result
    if count > SPF_LIMIT:
        alert("SPF_LIMIT", root, "已知项的静态上界超过 10，可能合计了互斥路径的查找项。"
              "按 RFC 7208，实际执行到第 11 项才会因超限产生 permerror", True)
    # 任意精度整数累计。Decimal 从整数精确构造，输出也不受整数转字符串位数上限影响。
    return format(D(count), "f"), complete


def rua_mailbox(uri):
    """快照只认常用的 ASCII 点分本地部分和主机名。"""
    if not uri.isascii() or not uri.lower().startswith("mailto:"):
        return False
    local, sep, host = uri[7:].partition("@")
    return bool(sep and len(local) <= 64 and len(host) <= 253
                and all(re.fullmatch(r"[a-zA-Z0-9_+~-]+", part) for part in local.split("."))
                and all(re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
                        for label in host.split(".")))


def parse_dmarc(record):
    """逐项校验，包括重复项；仅允许一个可选的末尾分号。"""
    tags = {}
    duplicate = False
    for item in record.rstrip(" ").removesuffix(";").split(";"):
        key, sep, value = item.partition("=")
        key = key.strip(" ")
        require(sep and re.fullmatch("[A-Za-z][A-Za-z0-9_-]*", key), "DMARC 标签格式错误")
        key = key.lower()
        value = value.strip(" ")
        if value.isascii():
            value = value.lower()
        if key == "pct":
            value = legacy_pct(value)
        elif key in ("adkim", "aspf"):
            require(value in ("r", "s"), "对齐模式无效")
        if key in tags:
            duplicate = True
        tags[key] = value
    return None if duplicate else tags


def audit_dmarc(index, root, sending, alert):
    owner = "_dmarc." + root
    if len(owner) > 253:
        if sending:
            alert("DMARC_MISSING", root, "派生的 _dmarc 名称过长，无法配置本域策略", True)
        return None
    matches = [parse_dmarc(s) for s in txt_records(index, owner)
               if re.match(r"[vV] *= *DMARC1 *(?:;|\Z)", s)]
    if len(matches) > 1:
        alert("DMARC_CONFLICT", owner, "多条 DMARC 记录", True)
    elif not matches:
        if sending:
            alert("DMARC_MISSING", owner, "发信域缺少 DMARC", True)
    elif matches[0] is None:
        alert("DMARC_CONFLICT", owner, "DMARC 标签重复", True)
    else:
        tags = matches[0]
        p = tags.get("p")
        if p not in ("none", "reject", "quarantine"):
            alert("DMARC_INVALID", owner, "缺少有效 p 策略", True)
        elif p == "none":
            alert("DMARC_NONE", owner, "仅监测，未执行隔离或拒收")
        if tags.get("t") == "y":
            alert("DMARC_TESTING", owner, "检测到 t=y 测试标记，p 仅为声明值，不能据此推断实际处置")
        pct = tags.get("pct", D("100"))
        if pct < D("100"):
            alert("DMARC_PCT", owner, f"旧版 pct 配置值 {pct} 低于拟议值 100，不代表实际覆盖率")
        if not any(rua_mailbox(uri.strip(" "))
                   for uri in tags.get("rua", "").split(",")):
            alert("DMARC_RUA", owner, "未识别到有效的 rua 邮件报告地址")
        return dict(p=p if p in ("none", "reject", "quarantine") else None,
                    pct=str(pct), adkim=tags.get("adkim", "r"), aspf=tags.get("aspf", "r"))
    return None


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        ctx.traps[Inexact] = True
        return snapshot(data)


def snapshot(data):
    keys = {"domain", "sending", "zonefile"}
    require(isinstance(data, dict) and keys <= data.keys() <= keys | {"dkim", "unclaimed"})
    root, sending = domain(data["domain"]), data["sending"]
    require(type(sending) is bool, "sending 须为布尔值")
    alerts = []

    def alert(code, owner, message, critical=False):
        alerts.append(dict(level="CRITICAL" if critical else "WARN", code=code,
                           owner=owner, message=message))

    index = zone(data["zonefile"], root, alert)
    lookups, complete = audit_spf(index, root, sending, alert)
    dmarc = audit_dmarc(index, root, sending, alert)
    keys = data.get("dkim", [])
    targets = data.get("unclaimed", [])
    require(isinstance(keys, list) and isinstance(targets, list))
    seen = set()
    for key in keys:
        require(isinstance(key, dict) and key.keys() == {"id", "rsa_bits"})
        selector = domain(key["id"])
        require(selector not in seen, "DKIM id 重复")
        seen.add(selector)
        owner = domain(selector + "._domainkey." + root)
        bits = integer(key["rsa_bits"], "1", "65536")
        if bits < D("2048"):
            alert("DKIM_WEAK", owner, f"{TAG}：RSA {bits} 位，低于 2048 位")
    if sending and not keys:
        alert("DKIM_UNKNOWN", root, "未提供 DKIM RSA 位数证据")
    unclaimed = set(map(domain, targets))
    require(len(unclaimed) == len(targets), "未认领端点重复")
    other_owners = {owner for owner, kind in index if kind != "CNAME"}
    for (owner, kind), values in index.items():
        if kind == "CNAME":
            if len(values) > 1 or owner in other_owners:
                alert("CNAME_CONFLICT", owner, "同名 CNAME 有多个目标或与其他类型记录共存", True)
            for value in values:
                if value in unclaimed:
                    alert("DANGLING_CNAME", owner, f"指向清单中的未认领端点 {value}，存在接管风险", True)
    ns = D(len(index.get((root, "NS"), ())))
    if ns < D("2"):
        alert("NS_SINGLE" if ns else "NS_MISSING", root, f"独立 NS 名称仅 {ns} 个")
    if not any(k == "issue" and v.strip() for k, v in index.get((root, "CAA"), ())):
        alert("CAA_MISSING", root, "未见本域 CAA issue 限制")
    return dict(title=TITLE, domain=root, sending=sending, policy=POLICY, disclaimer=NOTICE,
                spf_lookups=lookups, spf_complete=complete, dmarc=dmarc, ns_count=str(ns),
                alerts=alerts)


def demo():
    return dict(domain="example.com", sending=True,
                zonefile="""$TTL 300
@ NS ns1
@ CAA 0 issue ";"
@ TXT "v=spf1 include:mail.example.com +all"
mail TXT "v=spf1 mx a -all"
_dmarc TXT "v=DMARC1; p=none; pct=50"
old 20 CNAME unused.example.com.
""", dkim=[dict(id="key", rsa_bits=1024)], unclaimed=["unused.example.com"])


def markdown(r):
    count = r["spf_lookups"] if r["spf_complete"] else "不完整（已知项 " + (r["spf_lookups"] or "未知") + "）"
    d = r["dmarc"]
    lines = [f"# {TITLE}", "", NOTICE, "", POLICY, "", "## 快照",
             f"- 域名 {r['domain']}，发信域{'是' if r['sending'] else '否'}",
             f"- SPF 查找项静态上界 {count}，NS 名称数 {r['ns_count']}",
             (f"- DMARC p={d['p'] or '无效'}，旧版 pct={d['pct']}，adkim={d['adkim']}，aspf={d['aspf']}"
              if d else "- 无唯一可解析的 DMARC 策略"), "", "## 风险提示"]
    lines.extend(f"- **{a['level']}** {a['code']} · {a['owner']} · {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未发现预警。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=D, parse_float=lambda _: require(False, "不接受小数或科学计数法"),
            parse_constant=lambda _: require(False, "非法数值"))
        report = audit(data)
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print("[ERROR] 输入无效", str(exc) if type(exc) is ValueError else "请核对文件和数值", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
