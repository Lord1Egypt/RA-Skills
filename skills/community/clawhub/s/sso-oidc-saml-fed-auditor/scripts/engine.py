#!/usr/bin/env python3
"""脱敏 SSO 联邦配置离线审计。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "OAuth2 / OIDC / SAML 2.0 单点登录联邦元数据、时钟偏移与断言/令牌生命周期安全审计器"
NOTICE = "本辅助工具仅核对输入声明，不构成最终审计结论。"
WARN_SECONDS, CRIT_SECONDS, CERT_DAYS, MIN_BITS = map(D, ("180", "300", "30", "2048"))
POLICY = (f"拟议 / PENDING_POLICY_PARAM：断言有效期与时钟容差超过 {WARN_SECONDS} 秒预警，"
          f"超过 {CRIT_SECONDS} 秒严重；证书剩余 ≤ {CERT_DAYS} 天、RSA 低于 {MIN_BITS} 位严重。")

SAML_FLAGS = {
    "response_signed": "Response 未签名",
    "assertion_signed": "Assertion 未签名",
    "WantAssertionsSigned": "SP 未强制要求断言签名",
    "InResponseTo": "未校验请求与响应关联，存在重放风险",
    "nameid_encrypted": "NameID 未加密",
    "pii_encrypted": "个人属性未加密",
}
OIDC_FLAGS = {
    "state": "未校验 state",
    "nonce": "未校验 nonce",
    "refresh_rotation": "未轮换刷新令牌",
    "reuse_detection": "未检测刷新令牌复用",
}
TOKEN = r"[A-Za-z0-9_][A-Za-z0-9_.:-]{0,63}"
EXCLUDED_ID = r"(?i)-?(?:s?nan[0-9]*|inf(?:inity)?|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)e-?[0-9]+)"
LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
SUFFIX = r"(?:/[A-Za-z0-9._~!$&'()+,;=:@/-]*)?(?:\?[A-Za-z0-9._~!$&'()+,;=:@/?-]*)?"


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def token(value, key):
    if not matches(value, TOKEN):
        raise ValueError(f"{key} 需为短标识符")
    return value


def items(value, key):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{key} 需为非空数组")
    return value


def strings(row, key, uri=False):
    values = items(row[key], key)
    for value in values:
        if uri:
            url_text(value)
        else:
            token(value, key)
    if len(set(values)) != len(values):
        raise ValueError(f"{key} 存在重复项")
    return values


def day(value):
    if not matches(value, r"[0-9]{4}-[0-9]{2}-[0-9]{2}"):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def numeric_literal(raw):
    if not matches(raw, r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?"):
        raise ValueError("仅允许普通十进制数，整数部分最多十二位，小数最多六位")
    return D(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (D, int, str)):
        raise ValueError(f"{key} 必须为数字")
    n = numeric_literal(str(value))
    if n < 0 or (key != "clock_skew_seconds" and not n):
        raise ValueError(f"{key} 超出范围")
    return n if n else D("0")


def url_text(value):
    if not matches(value, r"[!-~]{1,2048}"):
        raise ValueError("地址必须为非空可打印 ASCII，不能包含空白")
    return value


def host(value):
    """仅接受可明确判定的 DNS 地址子集。"""
    match = re.fullmatch(r"(?i:https)://([^/:?#]+)(?::([1-9][0-9]{0,4}))?" + SUFFIX,
                         url_text(value))
    if not match:
        return None
    name, port = match.groups()
    labels = name.split(".")
    if (len(name) > 253 or len(labels) < 2 or not labels[-1].isalpha()
            or not all(matches(part, LABEL) for part in labels)
            or (port and D(port) > D("65535"))):
        return None
    return name.lower()


def check_flags(row, flags, alert):
    for key, message in flags.items():
        if type(row[key]) is not bool:
            raise ValueError(f"{key} 必须为布尔值")
        if not row[key]:
            alert(key.upper(), message)


def saml(row, as_of, alert):
    fields(row, "id entity_id acs_url signature_algorithm rsa_bits assertion_seconds "
           "clock_skew_seconds cert_expires " + " ".join(SAML_FLAGS), "cert_starts")
    check_flags(row, SAML_FLAGS, alert)
    algorithm = token(row["signature_algorithm"], "signature_algorithm").lower()
    if algorithm in {"sha1", "sha-1", "rsa-sha1", "rsa-sha-1"}:
        alert("SHA1", "签名使用 SHA-1")
    elif algorithm not in {"rsa-sha256", "rsa-sha384", "rsa-sha512"}:
        raise ValueError("不支持该 RSA 签名算法标识")
    bits = number(row["rsa_bits"], "rsa_bits")
    if bits != bits.to_integral_value():
        raise ValueError("RSA 位数必须为整数")
    if bits < MIN_BITS:
        alert("RSA_BITS", f"RSA 仅 {bits:f} 位")
    for key, label in (("assertion_seconds", "断言有效期"), ("clock_skew_seconds", "时钟容差")):
        seconds = number(row[key], key)
        if seconds > WARN_SECONDS:
            alert(key.upper(), f"{label}为 {seconds:f} 秒",
                  "CRITICAL" if seconds > CRIT_SECONDS else "WARN")
    expiry = day(row["cert_expires"])
    if "cert_starts" in row:
        start = day(row["cert_starts"])
        if start >= expiry:
            raise ValueError("证书生效日必须早于到期日")
        if start > as_of:
            alert("CERT_FUTURE", "证书尚未生效")
    days = D((expiry - as_of).days)
    if days < 0:
        alert("CERT_EXPIRED", f"签名证书已过期 {-days:f} 天")
    elif days <= CERT_DAYS:
        alert("CERT_EXPIRY", f"签名证书剩余 {days:f} 天")
    entity, acs = host(row["entity_id"]), host(row["acs_url"])
    if not entity or not acs:
        alert("SAML_URL", "EntityID 或 ACS 不符合 HTTPS 地址策略")
    elif entity != acs:
        alert("ACS_DOMAIN", "SP EntityID 与 ACS 主机名不一致")


def oidc(row, alert):
    fields(row, "id grant_types pkce_method code_challenge_methods_supported redirect_uri "
           "redirect_uris scopes " + " ".join(OIDC_FLAGS))
    check_flags(row, OIDC_FLAGS, alert)
    grants = set(strings(row, "grant_types"))
    if "authorization_code" not in grants or grants - {"authorization_code", "refresh_token"}:
        alert("GRANT", "客户端未限定为授权码模式")
    if token(row["pkce_method"], "pkce_method") != "S256":
        alert("PKCE", "客户端未限定 S256")
    if strings(row, "code_challenge_methods_supported") != ["S256"]:
        alert("DISCOVERY_PKCE", "发现文档未限定 S256")
    actual = url_text(row["redirect_uri"])
    registered = strings(row, "redirect_uris", uri=True)
    if not all(host(url) for url in [actual, *registered]):
        alert("REDIRECT_URL", "请求或注册地址不符合无通配符 HTTPS 策略")
    if actual not in registered:
        alert("REDIRECT_MISMATCH", "请求回调与注册地址未逐字符匹配")
    scopes = strings(row, "scopes")
    if "openid" not in scopes:
        alert("OPENID", "缺少 openid 范围")
    if "offline_access" in scopes:
        alert("OFFLINE", "复核离线访问授权是否必要", "WARN")


def audit(data):
    fields(data, "as_of", "saml oidc")
    as_of = day(data["as_of"])
    alerts, seen = [], set()

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(id=identifier, protocol=protocol, level=level, code=code, message=message))

    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        ctx.prec = 40
        for protocol in ("saml", "oidc"):
            if protocol not in data:
                continue
            for row in items(data[protocol], protocol):
                if not isinstance(row, dict):
                    raise ValueError("配置项必须为对象")
                identifier = token(row.get("id"), "id")
                # Decimal 忽略下划线；仅在排除数值形式时忽略，查重和报告保留原文。
                if matches(identifier.replace("_", ""), EXCLUDED_ID):
                    raise ValueError("配置 id 不可使用特殊数值或科学计数形式")
                if identifier in seen:
                    raise ValueError("配置 id 重复")
                seen.add(identifier)
                if protocol == "saml":
                    saml(row, as_of, alert)
                else:
                    oidc(row, alert)
    if not seen:
        raise ValueError("至少提供一项配置")
    status = "CRITICAL" if any(a["level"] == "CRITICAL" for a in alerts) else "WARN" if alerts else "OK"
    return dict(as_of=data["as_of"], policy=POLICY, disclaimer=NOTICE, status=status, alerts=alerts)


def demo():
    return dict(as_of="2030-01-01", saml=[dict(
        id="sp-a", entity_id="https://example.com/sp", acs_url="https://example.com/acs",
        signature_algorithm="rsa-sha256", rsa_bits=2048, assertion_seconds=240,
        clock_skew_seconds=60, cert_expires="2030-01-31", response_signed=True,
        assertion_signed=True, WantAssertionsSigned=False, InResponseTo=True,
        nameid_encrypted=True, pii_encrypted=True)], oidc=[dict(
            id="client-a", grant_types=["authorization_code"], pkce_method="S256",
            code_challenge_methods_supported=["S256"], redirect_uri="https://example.com/cb",
            redirect_uris=["https://example.com/cb"], scopes=["openid"], state=True,
            nonce=True, refresh_rotation=True, reuse_detection=True)])


def markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", report["policy"], "",
             f"审计日 {report['as_of']}　风险等级 **{report['status']}**", "", "## 风险清单", ""]
    for a in report["alerts"]:
        lines.append("- **{level}** {protocol} `{id}` [{code}] {message}".format(**a))
    if not report["alerts"]:
        lines.append("未发现规则命中。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 键")
    return obj


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_int=numeric_literal,
                      parse_float=numeric_literal, parse_constant=numeric_literal)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="脱敏 JSON 文件")
    source.add_argument("--demo", action="store_true", help="内置演示")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = audit(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件读取、编码、嵌套或数值错误", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
