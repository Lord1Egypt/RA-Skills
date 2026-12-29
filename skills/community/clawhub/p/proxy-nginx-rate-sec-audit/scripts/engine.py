"""离线反向代理配置审计。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "Nginx / Envoy / Ingress 反向代理安全加固、限流防刷与超时级联冲突审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTE = "仅供静态辅助排查，不构成最终审计结论。"
TIMES = "client_s gateway_s upstream_s gateway_idle_s upstream_idle_s"
BUFFERS = "header_bytes buffer_count buffer_bytes busy_bytes"
SEC = "server_tokens tls ciphers body_bytes"
FLAGS = "public write protected"
ROUTE = "alias proxy_pass rate bucket connections"
ZERO = D(0)
ONE = D(1)
INVALID_CHAR = re.compile(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff]")


def require(ok, message="字段缺失、多余或类型错误"):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()))


def number(v, zero=False, integer=False):
    require(not isinstance(v, bool) and isinstance(v, (D, int, str))
            and re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?", str(v)), "数值格式错误")
    n = D(v)
    require((n > ZERO or zero and n == ZERO) and (not integer or n == n.to_integral_value()),
            "数值范围或整数约束错误")
    return n or ZERO


def fmt(n):
    if n is None:
        return None
    rounded = n.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def token(s):
    require(isinstance(s, str) and re.fullmatch(r"[!-~]+", s), "需要非空 ASCII 标记")
    return s


def quantity(s, time=False):
    m = re.fullmatch(r"([0-9]+)(ms|s|m|h)?" if time else r"([0-9]+)([kKmMgG])?", s)
    require(m, "单位或数量错误")
    scales = {"ms": "0.001", "s": "1", "m": "60", "h": "3600"} if time else {
        "k": "1024", "m": "1048576", "g": "1073741824"}
    normalized = number(m[1], True) * D(scales.get((m[2] or "").lower(), "1"))
    require(normalized < D("1e15"), "换算为字节或秒后整数部分超过 15 位")
    return normalized


def parse_conf(source):
    """每个节点保存指令参数及子块。引号、转义和变量先于结构符处理。"""
    require(isinstance(source, str) and source.strip())
    require(not INVALID_CHAR.search(source), "配置含非法字符")
    stack = [[]]
    args, word, quote = [], [], ""
    after_quote = False
    i = 0
    while i < len(source):
        c = source[i]
        i += 1
        if after_quote:
            require(c in " ;{", "引号后缺少分隔符")
            after_quote = False
        if c == "\\":
            require(i < len(source), "转义不完整")
            escaped = source[i]
            # Nginx decodes these three escapes to control characters.
            require(escaped not in "trn", "转义产生非法控制字符")
            word.append(escaped if escaped in "\\'\"" else "\\" + escaped)
            i += 1
        elif quote:
            if c == quote:
                quote = ""
                after_quote = True
            else:
                word.append(c)
        elif not word and c in "'\"":
            quote = c
            word.append("")
        elif c == "#" and not word:
            break
        elif c == "{" and word and word[-1] == "$":
            end = source.find("}", i)
            require(end > i and re.fullmatch("[a-zA-Z0-9_]+", source[i:end]))
            word.append(source[i - 1:end + 1])
            i = end + 1
        elif c in " ;{" or (c == "}" and not word):
            if word:
                args.append("".join(word))
                word = []
            if c == "}":
                require(len(stack) > 1 and not args, "块或分号错误")
                stack.pop()
            elif c in ";{":
                require(args and args[0] and len(stack) < 64, "空指令或嵌套过深")
                require(args[0] != "include", "请先展开 include")
                children = [] if c == "{" else None
                stack[-1].append((args, children))
                args = []
                if children is not None:
                    stack.append(children)
        else:
            word.append(c)
    require(len(stack) == 1 and not (args or word or quote), "配置未闭合")
    return stack[0]


SINGLE = {
    "server_tokens", "ssl_protocols", "ssl_ciphers", "client_max_body_size",
    "proxy_read_timeout", "proxy_buffer_size", "proxy_buffers", "proxy_busy_buffers_size",
    "alias", "proxy_pass", "auth_basic", "auth_basic_user_file", "auth_request", "satisfy", "limit_req",
    "limit_conn", "limit_conn_dry_run", "limit_req_dry_run", "internal", "return"
}
# A rewrite-phase return precedes preaccess, access and content handling.
RETURN_DIRECTIVES = {
    "server_tokens", "ssl_protocols", "ssl_ciphers", "client_max_body_size",
    "internal", "return",
}


def validate_structure(nodes, scope="root"):
    """先核对整棵树，再选择单服务的继承链。"""
    names = [args[0] for args, _ in nodes]
    allowed = set()
    if scope == "root":
        allowed.update(("events", "http"))
        if "http" not in names:
            scope = "http"
    if scope == "http":
        allowed.update(("upstream", "server"))
        if "server" not in names:
            allowed.add("location")
    elif scope == "server":
        allowed.add("location")
    for key in allowed - {"location"}:
        require(names.count(key) <= 1, "同层服务或配置块重复")
    for args, block in nodes:
        key = args[0]
        if block is not None:
            require(key in allowed, "配置块层级或结构错误")
            if key == "upstream":
                require(len(args) == 2 and args[1], "upstream 需要名称")
            elif key != "location":
                require(len(args) == 1, "配置块参数错误")
            validate_structure(block, key)
        elif key == "server" and scope == "upstream":
            require(len(args) >= 2 and args[1], "缺少上游地址")
        elif key in ("events", "http", "server", "location", "upstream"):
            raise ValueError("缺少配置块")
        elif key in ("limit_req_zone", "limit_conn_zone"):
            require(scope == "http", "限流区仅支持在 http 层声明")
        elif key in SINGLE or key in ("allow", "deny"):
            require(scope in ("http", "server", "location"), "审计指令层级错误")


def return_status(values):
    """Validate the complete directive before using its status as evidence."""
    require(len(values) in (1, 2), "return 需要状态码和可选正文，或单个跳转目标")
    first = values[0]
    if re.fullmatch(r"[0-9]+", first):
        status = first.lstrip("0") or "0"
        require(len(status) <= 3, "return 状态码超出 0 至 999")
        return status
    require(len(values) == 1 and first.startswith(("http" + "://", "https" + "://", "$scheme")),
            "return 状态码或跳转目标无效")
    return "302"


def directives(nodes):
    result = {}
    for args, _ in nodes:
        key, values = args[0], args[1:]
        if key in SINGLE:
            require(key not in result, "指令重复")
            if key == "return":
                result[key] = [return_status(values)]
                continue
            if key in ("ssl_protocols", "limit_req"):
                require(values)
            else:
                count = 2 if key in ("limit_conn", "proxy_buffers") else int(key != "internal")
                require(len(values) == count)
            require(all(values))
            result[key] = values
        elif key in ("allow", "deny"):
            require(len(values) == 1 and values[0])
            result.setdefault("acl", []).append((key, values[0]))
    for key in ("server_tokens", "limit_req_dry_run", "limit_conn_dry_run"):
        if key in result:
            require(result[key][0] in ("on", "off"))
    if "satisfy" in result:
        require(result["satisfy"][0] in ("all", "any"), "satisfy 仅接受 all 或 any")
    return result


def zones(nodes):
    rates, conns = {}, set()
    for args, block in nodes:
        if args[0] not in ("limit_req_zone", "limit_conn_zone"):
            continue
        rate = args[0] == "limit_req_zone"
        require(block is None and len(args) == (4 if rate else 3) and args[1])
        parts = sorted(args[2:])
        zone = re.fullmatch(r"zone=([A-Za-z0-9_-]+):([0-9]+[kKmMgG]?)", parts[-1])
        require(zone and quantity(zone[2]) and zone[1] not in rates and zone[1] not in conns,
                "限流区无效或重复")
        if rate:
            match = re.fullmatch(r"rate=([0-9]+)r/([sm])", parts[0])
            require(match, "速率无效")
            rates[zone[1]] = number(match[1]) / (D(60) if match[2] == "m" else ONE)
        else:
            conns.add(zone[1])
    return rates, conns


def positive_count(value):
    require(re.fullmatch(r"[0-9]+", value), "数量须为正整数")
    return number(value, integer=True)


def nginx_route(cfg, rates, conns):
    out = {}
    def first(key, default=""):
        return cfg.get(key, [default])[0]

    if "server_tokens" in cfg:
        out["server_tokens"] = first("server_tokens") == "on"
    if "ssl_protocols" in cfg:
        out["tls"] = cfg["ssl_protocols"]
    if "ssl_ciphers" in cfg:
        out["ciphers"] = first("ssl_ciphers").split(":")
    for key in ("alias", "proxy_pass"):
        if key in cfg:
            out[key] = first(key)
    for name, key in (("body_bytes", "client_max_body_size"), ("header_bytes", "proxy_buffer_size"),
                      ("busy_bytes", "proxy_busy_buffers_size"), ("gateway_s", "proxy_read_timeout")):
        if key in cfg:
            out[name] = quantity(first(key), name == "gateway_s")
    if "proxy_buffers" in cfg:
        out.update(buffer_count=positive_count(first("proxy_buffers")),
                   buffer_bytes=quantity(cfg["proxy_buffers"][1]))
    basic = first("auth_basic") not in ("", "off") and "auth_basic_user_file" in cfg
    auth = basic or first("auth_request") not in ("", "off")
    acl = cfg.get("acl", [])
    # Specific exceptions may precede the first catch-all. Nothing after it can match.
    restricted = next((action for action, target in acl if target == "all"), None) == "deny"
    # Under satisfy any, a deny-only ACL cannot grant access in place of authentication.
    bypass = first("satisfy") == "any" and any(action == "allow" for action, _ in acl)
    blocked = "internal" in cfg or first("return") in ("403", "404", "444")
    if blocked:
        out["public"] = False
    out["protected"] = blocked or restricted or (auth and not bypass)
    if "limit_req" in cfg:
        opts = {}
        for item in cfg["limit_req"]:
            k, sep, v = item.partition("=")
            require(k not in opts and (item == "nodelay" or k in ("zone", "burst") and sep and v))
            opts[k] = v
        require(opts.get("zone") in rates, "未知限流区")
        burst = positive_count(opts["burst"]) if "burst" in opts else ZERO
        if first("limit_req_dry_run") != "on":
            out["rate"] = dict(rps=rates[opts["zone"]], burst=burst, nodelay="nodelay" in opts)
    if "limit_conn" in cfg:
        zone, count = cfg["limit_conn"]
        require(zone in conns, "未知连接区")
        count = positive_count(count)
        if first("limit_conn_dry_run") != "on":
            out["connections"] = count
    return out


def nginx(data):
    root = parse_conf(data["config"])
    validate_structure(root)
    def blocks(nodes, name):
        return [(a, b) for a, b in nodes if a[0] == name]

    http_blocks = blocks(root, "http")
    base = http_blocks[0][1] if http_blocks else root
    servers = blocks(base, "server")
    server = servers[0][1] if servers else base
    rates, conns = zones(base)

    def validate_layer(declared):
        # Validate even shadowed values. Only effective routes produce alerts.
        inspect(dict(id="Defaults", path="/", **nginx_route(declared, rates, conns)), True, [])

    common = {}
    for layer in ([base, server] if servers else [base]):
        declared = directives(layer)
        validate_layer(declared)
        common.update(declared)
    defaults = data.get("defaults", {})
    shared = dict(defaults)
    upstreams = blocks(base, "upstream")
    if upstreams:
        idle = [a for a, b in upstreams[0][1] if a[0] == "keepalive_timeout"]
        require(len(idle) <= 1)
        if idle:
            require(len(idle[0]) == 2)
            shared["gateway_idle_s"] = number(quantity(idle[0][1], True))
    meta = data.get("locations", {})
    require(isinstance(meta, dict))
    seen = set()
    for index, (args, body) in enumerate(blocks(server, "location"), 1):
        require(len(args) == 2 or len(args) == 3 and args[1] in ("=", "^~"), "仅支持字面路径")
        path = args[-1]
        modifier = args[1] if len(args) == 3 else ""
        if len(args) == 2 and path.startswith(("=", "^~")):
            modifier = "=" if path.startswith("=") else "^~"
            path = path[len(modifier):]
        require(path not in seen, "路径重复")
        seen.add(path)
        extra = meta.get(path, {})
        fields(extra, "", "public write")
        declared = directives(body)
        # A server return runs before location selection, including its internal check.
        cfg = common if "return" in common else common | declared
        local = "return" in cfg
        if local:
            validate_layer(declared)
            cfg = {k: v for k, v in cfg.items() if k in RETURN_DIRECTIVES}
            timing = {"client_s": defaults["client_s"]} if "client_s" in defaults else {}
        else:
            timing = shared
        merged = timing | nginx_route(cfg, rates, conns) | extra
        yield dict(id=f"L{index}", path=path, _exact=modifier == "=", _local=local, **merged)
    require(seen and meta.keys() <= seen, "缺少 location 或元数据路径错误")


def limits(row, native):
    require(not ("rate" in row and "bucket" in row), "限流模型冲突")
    if "rate" in row:
        rate = row["rate"]
        fields(rate, "rps burst nodelay")
        require(type(rate["nodelay"]) is bool)
        rps = rate["rps"] if native else number(rate["rps"])
        burst = number(rate["burst"], True, True)
        return rps, rps + (burst if rate["nodelay"] else ZERO)
    if "bucket" in row:
        bucket = row["bucket"]
        fields(bucket, "max_tokens tokens_per_fill fill_interval_s")
        cap = number(bucket["max_tokens"], integer=True)
        fill = number(bucket["tokens_per_fill"], integer=True)
        interval = number(bucket["fill_interval_s"])
        require(fill <= cap, "补充量大于桶容量")
        rps = fill / interval
        return rps, cap + rps
    return None, None


def dynamic_authority(value):
    target = re.sub(r"^[A-Za-z][A-Za-z0-9+.-]*://", "", token(value))
    authority = re.split(r"[/?#]", target, 1)[0]
    require(authority, "代理目标为空")
    return bool(re.search(r"\$(?:\{[A-Za-z0-9_]+\}|[A-Za-z0-9_]+)", authority))


def inspect(row, native, alerts):
    rid, path = row["id"], token(row["path"])
    require(path.startswith("/"))
    def warn(code, msg, critical=False):
        alerts.append(dict(id=rid, level="CRITICAL" if critical else "WARNING", code=code, message=msg))

    for key in (FLAGS + " server_tokens").split():
        if key in row:
            require(type(row[key]) is bool)
    if row.get("server_tokens", True):
        warn("TOKENS", "未确认关闭版本披露")
    for k in ("tls", "ciphers"):
        if k in row:
            require(isinstance(row[k], list) and all(token(x) for x in row[k]))
    tls = row.get("tls", [])
    if not tls or not set(tls) <= {"TLSv1.2", "TLSv1.3"}:
        warn("TLS", "未限定为 TLS 1.2 或 1.3")
    ciphers = row.get("ciphers", [])
    if not ciphers:
        warn("CIPHERS", "未声明密码套件")
    elif any(not c.startswith(("!", "-", "+")) and re.search(
            r"(?:^|[-_+])(?:RC4|3DES|DES|MD5|aNULL|eNULL|NULL|EXPORT|LOW)(?:$|[-_+])", c, re.I)
            for item in ciphers for c in re.split("[:,]", item)):
        warn("WEAK_CIPHER", "发现弱套件标记")
    if not number(row.get("body_bytes", ZERO), True, True):
        warn("BODY", "缺少显式正数请求体上限")
    if "alias" in row and token(row["alias"]).endswith("/") and not path.endswith("/") and not row.get("_exact"):
        warn("ALIAS", "前缀路径与 alias 尾斜杠不一致，存在目录穿越风险", True)
    if "proxy_pass" in row and dynamic_authority(row["proxy_pass"]):
        warn("DYNAMIC_HOST", "代理目标含变量，请核验目标白名单与 SSRF 风险")
    public = row.get("public", True)
    exposed = public and not row.get("protected", False)
    if exposed and re.match(r"^/(?:metrics|admin|\.git)(?:/|$)", path):
        warn("EXPOSED", "敏感路径未见访问控制", True)
    conn = number(row["connections"], integer=True) if "connections" in row else None
    rps, peak = limits(row, native)
    if public and (row.get("write") or re.match(r"^/(?:auth|login|api)(?:/|$)", path)):
        if rps is None:
            warn("NO_RATE", "公开写入口缺少请求限速" if row.get("write") else "认证或 API 未限速",
                 exposed and row.get("write", False))
        if conn is None:
            warn("NO_CONN", "未声明并发上限")
    times = {k: number(row[k]) for k in TIMES.split() if k in row}
    if not row.get("_local") and len(times) < len(TIMES.split()):
        warn("TIME_GAP", "超时链参数不完整")
    for a, b, code, msg in (
        ("client_s", "gateway_s", "CLIENT", "客户端可能提前放弃"),
        ("gateway_s", "upstream_s", "EARLY_504", "网关等待短于上游 SLA，可能提前返回 504"),
        ("upstream_idle_s", "gateway_idle_s", "IDLE_502", "上游先关闭空闲连接，存在间歇性 502 风险"),
    ):
        if a in times and b in times and times[a] < times[b]:
            warn(code, msg, code == "IDLE_502")
    buf = {k: number(row[k], integer=True) for k in BUFFERS.split() if k in row}
    if "buffer_count" in buf:
        require(buf["buffer_count"] >= D(2), "缓冲区至少两个")
    if len(buf) == 4:
        header, count, size, busy = buf.values()
        if not max(header, size) <= busy <= (count - ONE) * size:
            warn("BUFFER", "繁忙缓冲区容量超出可用范围", True)
    elif buf:
        warn("BUFFER_GAP", "缓冲参数不完整")
    return dict(id=rid, path=path, rps=fmt(rps), peak_rps=fmt(peak), connections=fmt(conn),
                times={k: fmt(v) for k, v in times.items()}, buffers={k: fmt(v) for k, v in buf.items()})


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        fields(data, "kind", "config defaults locations routes")
        kind = data["kind"]
        require(kind in ("nginx", "envoy", "ingress"))
        native = kind == "nginx"
        if native:
            fields(data, "kind config", "defaults locations")
            fields(data.get("defaults", {}), "", TIMES)
            rows = nginx(data)
        else:
            fields(data, "kind routes", "defaults")
            defaults = data.get("defaults", {})
            fields(defaults, "", " ".join((SEC, TIMES, BUFFERS)))
            rows = data["routes"]
            require(isinstance(rows, list) and rows)
        # Even fully overridden defaults must be valid.
        inspect(dict(id="Defaults", path="/", **data.get("defaults", {})), native, [])
        seen, routes, alerts = set(), [], []
        for row in rows:
            if not native:
                fields(row, "id path", " ".join((SEC, TIMES, BUFFERS, FLAGS, ROUTE)))
                row = {**defaults, **row}
            rid = token(row["id"])
            require(re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,63}", rid) and rid not in seen, "ID 无效或重复")
            seen.add(rid)
            routes.append(inspect(row, native, alerts))
        return dict(kind=kind, policy=POLICY, disclaimer=NOTE, routes=routes, alerts=alerts)


DEMO = {"kind": "nginx", "defaults": {"client_s": 40, "upstream_s": 20,
        "gateway_idle_s": 30, "upstream_idle_s": 30},
        "locations": {"/api": {"write": True}},
        "config": " ".join("""
http {
  limit_req_zone $binary_remote_addr zone=req:10m rate=5r/s;
  limit_conn_zone $binary_remote_addr zone=conn:10m;
  server {
    server_tokens off;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!MD5;
    client_max_body_size 2m;
    proxy_read_timeout 30s;
    location /auth { limit_req zone=req burst=8 nodelay; limit_conn conn 4; }
    location /api { proxy_read_timeout 10s; proxy_pass $arg_target; }
    location /assets { alias /srv/static/; }
  }
}""".splitlines())}


def markdown(report):
    lines = [f"# {TITLE}", "", f"{report['kind']} · {POLICY}。{NOTE}", "",
             "## 路由测算", "", "|编号|路径|稳态 RPS|一秒峰值估算|并发|",
             "|---|---|---:|---:|---:|"]
    for r in report["routes"]:
        path = r["path"].replace("|", "%7C").replace("`", "%60")
        values = "|".join(r[k] or "—" for k in ("rps", "peak_rps", "connections"))
        lines.append(f"|{r['id']}|`{path}`|{values}|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['id']} {a['code']}　{a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("未触发规则。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "重复 JSON 字段")
    for key, value in pairs:
        require(not INVALID_CHAR.search(key) and
                (not isinstance(value, str) or not INVALID_CHAR.search(value)), "JSON 字符串含非法字符")
    return obj


def numeric(s):
    require("e" not in s.lower() and s not in ("NaN", "Infinity", "-Infinity"), "非法数字")
    return number(s, True)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = DEMO
        if not args.demo:
            raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8-sig")
            data = json.loads(raw, parse_float=numeric, parse_int=numeric, parse_constant=numeric,
                              object_pairs_hook=unique)
        report = audit(data)
        print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
        return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("无法读取输入或超出处理范围", file=sys.stderr)
    except ValueError as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr, sys.stdin):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
