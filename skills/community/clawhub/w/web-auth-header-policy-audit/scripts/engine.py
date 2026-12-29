#!/usr/bin/env python3
"""离线认证策略与响应头预检。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP
from pathlib import Path

TITLE = "JWT / OAuth2 令牌安全策略与 CORS / CSP / HSTS 响应头合规审计器"
NOTICE = "仅供离线静态辅助预检，不执行渗透测试，不构成最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
KEY, AGE = D("32"), D("31536000")
DEFAULTS = dict(warn_seconds=D("3600"), critical_seconds=D("86400"))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    check(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
          f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value):
    check(not isinstance(value, bool) and isinstance(value, (int, D)), "须为数字")
    n = D(value)
    check(n.is_finite() and D("0") <= n <= D("999999999999")
          and n == n.to_integral_value(rounding=ROUND_HALF_UP), "须为范围内非负整数")
    return n.copy_abs().quantize(D("1"), rounding=ROUND_HALF_UP)


def flag(obj, key):
    check(type(obj[key]) is bool, key + " 须为布尔值")
    return obj[key]


def match(value, pattern, label):
    check(isinstance(value, str) and re.fullmatch(pattern, value), label + " 格式错误")
    return value


def authentication(row, limits, alert):
    jwt = row["jwt"]
    fields(jwt, "alg validate_exp validate_iss validate_aud", "secret_bytes")
    alg = match(jwt["alg"], r"[A-Za-z0-9]+", "alg").upper()
    if alg.startswith("HS"):
        check(alg in ("HS256", "HS384", "HS512") and "secret_bytes" in jwt, "HMAC 配置无效")
        size = number(jwt["secret_bytes"])
        if size < KEY:
            alert("JWT_SHORT_KEY", f"HMAC 密钥仅 {size} 字节", True)
    else:
        check("secret_bytes" not in jwt, "非 HMAC 算法不接受 secret_bytes")
        check(alg in ("NONE", "EDDSA") or re.fullmatch(r"(RS|PS|ES)(256|384|512)", alg),
              "不支持的 alg")
        if alg == "NONE":
            alert("JWT_NONE", "禁止接受无签名令牌", True)
    for claim in ("exp", "iss", "aud"):
        if not flag(jwt, "validate_" + claim):
            alert("JWT_" + claim.upper(), "未验证 " + claim)
    ttl = number(row["access_token_ttl_seconds"])
    if ttl > limits["warn_seconds"]:
        alert("TOKEN_TTL", f"访问令牌有效期过长（{ttl} 秒）", ttl > limits["critical_seconds"])

    oauth = row["oauth2"]
    fields(oauth, "response_type public_client pkce redirect_uri")
    parts = match(oauth["response_type"], r"[A-Za-z0-9_]+(?: +[A-Za-z0-9_]+)*",
                  "response_type").split()
    check(len(parts) == len(set(parts)) and set(parts) <= {"code", "token", "id_token"},
          "response_type 无效或重复")
    if "token" in parts:
        alert("OAUTH_IMPLICIT", "响应类型直接返回访问令牌")
    public, pkce = flag(oauth, "public_client"), flag(oauth, "pkce")
    if public and not pkce:
        alert("OAUTH_PKCE", "公共客户端未启用 PKCE")
    uri = match(oauth["redirect_uri"],
                r"[A-Za-z][A-Za-z0-9+.-]*://[A-Za-z0-9*.-]+(?::[0-9]+)?(?:[/?][A-Za-z0-9._~*/?&=%+-]*)?",
                "redirect_uri")
    if "*" in uri:
        alert("OAUTH_REDIRECT", "回调地址含通配符", True)


def hsts_segments(value):
    """Split only outside double quotes, respecting escaped quoted characters."""
    start = 0
    quoted = escaped = False
    for index, char in enumerate(value):
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif char == ";" and not quoted:
            yield value[start:index]
            start = index + 1
    check(not quoted, "HSTS 双引号未闭合")
    yield value[start:]


def directives(value, hsts=False):
    result = {}
    segments = hsts_segments(value) if hsts else value.split(";")
    for segment in segments:
        segment = segment.strip()
        if not segment:
            continue
        if hsts:
            name, sep, arg = segment.partition("=")
            name = name.rstrip().lower()
            args = arg.strip() if sep else None
        else:
            name, *args = segment.split()
            name = name.lower()
        match(name, r"[a-z0-9-]+", "指令名")
        check(name not in result, "指令重复")
        result[name] = args
    return result


def security_headers(raw, reflected, alert):
    check(isinstance(raw, dict), "headers 须为对象")
    headers = {}
    for key, value in raw.items():
        name = match(key, r"[A-Za-z0-9-]+", "响应头名").lower()
        check(name not in headers, "响应头重复")
        headers[name] = match(value, r"[ -~]+", "响应头值").strip()
        check(headers[name], "响应头值为空")
    origin = headers.get("access-control-allow-origin", "")
    creds = headers.get("access-control-allow-credentials", "").lower()
    if origin == "*" and creds == "true":
        alert("CORS_CREDENTIALS", "通配来源与凭据许可同时配置", True)
    if reflected or origin.lower() in ("$http_origin", "$origin", "{origin}"):
        alert("CORS_REFLECTION", "复核不可信来源回显或来源占位符")

    value = headers.get("content-security-policy", "")
    check("," not in value, "仅支持单条 CSP")
    csp = directives(value)
    scripts = csp.get("script-src", csp.get("default-src"))
    if scripts is None:
        alert("CSP_MISSING", "缺少脚本基础限制")
    sources = set()
    for items in (scripts, csp.get("script-src-elem"), csp.get("script-src-attr")):
        if items:
            sources.update(item.lower() for item in items)
    for key in ("inline", "eval"):
        if f"'unsafe-{key}'" in sources:
            alert("CSP_" + key.upper(), f"脚本源包含 unsafe-{key}")
    if any(re.fullmatch(r"(?:[a-z][a-z0-9+.-]*://)?(?:\*|\*\.[a-z0-9.-]+|[a-z0-9.-]+:\*)"
                        r"(?::(?:[0-9]+|\*))?(?:/[^ ]*)?", s) for s in sources):
        alert("CSP_WILDCARD", "脚本来源含通配主机或端口")

    ancestors = [item.lower() for item in csp.get("frame-ancestors", [])]
    protected = ancestors == ["'none'"] or (ancestors and all(
        s == "'self'" or re.fullmatch(r"(?:https?://)?[a-z0-9.-]+(?::[0-9]+)?/?", s)
        for s in ancestors))
    if "frame-ancestors" not in csp:
        protected = headers.get("x-frame-options", "").upper() in ("DENY", "SAMEORIGIN")
    if not protected:
        alert("FRAME", "未识别有效的嵌入限制")

    sts = directives(headers.get("strict-transport-security", ""), hsts=True)
    age = sts.get("max-age") or ""
    if not re.fullmatch(r'[0-9]+|"[0-9]+"', age) or D(age.strip('"')) < AGE:
        alert("HSTS_AGE", "HSTS max-age 缺失、无效或不足")
    if "includesubdomains" not in sts or sts["includesubdomains"] is not None:
        alert("HSTS_SUBDOMAINS", "HSTS 未有效覆盖子域")
    if headers.get("x-content-type-options", "").lower() != "nosniff":
        alert("NOSNIFF", "未有效设置 nosniff")


def service(row, limits):
    alerts = []

    def alert(code, message, critical=False):
        alerts.append(dict(level="CRITICAL" if critical else "WARN", code=code, message=message))

    authentication(row, limits, alert)
    security_headers(row["headers"], flag(row, "reflects_untrusted_origin"), alert)
    cookies = row["session_cookies"]
    check(isinstance(cookies, list), "session_cookies 须为数组")
    names = set()
    for cookie in cookies:
        fields(cookie, "name http_only secure same_site")
        name = match(cookie["name"], r"[A-Za-z0-9_-]+", "Cookie 名")
        check(name not in names, "Cookie 名重复")
        names.add(name)
        for key, label in (("http_only", "HttpOnly"), ("secure", "Secure")):
            if not flag(cookie, key):
                alert("COOKIE_" + key.upper(), f"{name} 缺少 {label}")
        site = cookie["same_site"]
        check(site in (None, "Lax", "Strict", "None"), "same_site 无效")
        if site is None:
            alert("COOKIE_SAME_SITE", f"{name} 缺少 SameSite")
    return dict(id=row["id"], alerts=alerts)


def audit(data):
    fields(data, "services", "thresholds")
    limits = DEFAULTS.copy()
    if "thresholds" in data:
        fields(data["thresholds"], "warn_seconds critical_seconds")
        limits = {k: number(data["thresholds"][k]) for k in DEFAULTS}
    check(limits["warn_seconds"] < limits["critical_seconds"], "TTL 阈值顺序错误")
    rows = data["services"]
    check(isinstance(rows, list) and rows, "services 须为非空数组")
    results = []
    seen = set()
    for row in rows:
        fields(row, "id jwt oauth2 access_token_ttl_seconds reflects_untrusted_origin headers session_cookies")
        ident = match(row["id"], r"[A-Za-z][A-Za-z0-9_-]{0,63}", "id")
        check(ident not in seen, "服务 ID 重复")
        seen.add(ident)
        results.append(service(row, limits))
    limits.update(min_secret_bytes=KEY, min_hsts_seconds=AGE)
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                thresholds={k: format(v, "f") for k, v in limits.items()}, results=results)


def build_demo_data():
    clean = dict(id="portal", jwt=dict(alg="HS256", secret_bytes=32, validate_exp=True,
                 validate_iss=True, validate_aud=True), access_token_ttl_seconds=3600,
                 oauth2=dict(public_client=True, pkce=True, response_type="code",
                             redirect_uri="https://example.com/callback"),
                 reflects_untrusted_origin=False, session_cookies=[
                     dict(name="sid", http_only=True, secure=True, same_site="Lax")],
                 headers={"Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
                          "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
                          "X-Content-Type-Options": "nosniff"})
    risky = dict(clean, id="legacy", access_token_ttl_seconds=7200,
                 jwt=dict(clean["jwt"], secret_bytes=16), headers={
                     "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Credentials": "true",
                     "Content-Security-Policy": "script-src * 'unsafe-inline'"})
    return {"services": [clean, risky]}


def markdown(report):
    t = report["thresholds"]
    lines = ["# " + TITLE, "", NOTICE, "", "## 策略阈值（" + POLICY + "）", "",
             f"访问令牌超过 {t['warn_seconds']} 秒预警，超过 {t['critical_seconds']} 秒严重。",
             f"HMAC 至少 {KEY} 字节，HSTS 至少 {AGE} 秒。"]
    for row in report["results"]:
        lines.extend(["", "## 服务 " + row["id"], ""])
        lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in row["alerts"])
        if not row["alerts"]:
            lines.append("未发现本规则集内的风险。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限数")


def parse_decimal(token):
    check("e" not in token.lower(), "JSON 数值禁止科学计数法")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=D, parse_float=parse_decimal,
            parse_constant=reject_constant, object_pairs_hook=unique)
        report = audit(data)
    except (OSError, UnicodeError, DecimalException, RecursionError):
        print("[ERROR] 文件读取、编码、数值或嵌套深度无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else markdown(report))
    critical = any(a["level"] == "CRITICAL" for r in report["results"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
