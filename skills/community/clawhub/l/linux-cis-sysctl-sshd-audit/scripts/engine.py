#!/usr/bin/env python3
"""离线审计单台主机的脱敏配置快照。"""
import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "Linux 系统内核参数（sysctl）、SSHD 与账户密码基线（CIS）静态加固审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供静态辅助预审，不代表运行状态、最终审计结论或官方 CIS 认证。"
ZERO = D("0")
KERNEL = {
    "net.ipv4.ip_forward": "0",
    "net.ipv4.conf.all.rp_filter": "1",
    "net.ipv4.tcp_syncookies": "1",
    "net.ipv4.conf.all.accept_redirects": "0",
    "net.ipv4.conf.all.accept_source_route": "0",
    "kernel.randomize_va_space": "2",
    "fs.suid_dumpable": "0",
}
KERNEL_KEYS = {alias: key for key in KERNEL for alias in (key, key.replace(".", "/"))}
ACCOUNT = {"min_length": D("14"), "max_age_days": D("90"), "deny": D("5")}
ALIASES = {"pass_min_len": "min_length", "minlen": "min_length",
           "pass_max_days": "max_age_days", "deny": "deny"}
PAM_OPTIONS = {
    ("auth", "pam_faillock.so"): "deny",
    ("account", "pam_faillock.so"): "deny",
    ("password", "pam_pwquality.so"): "minlen",
}
SWITCHES = {
    "permitrootlogin": ("yes", "no", "prohibit-password", "without-password", "forced-commands-only"),
    "passwordauthentication": ("yes", "no"),
    "permitemptypasswords": ("yes", "no"),
    "allowtcpforwarding": ("yes", "all", "no", "local", "remote"),
}
SSH = set(SWITCHES) | {"protocol", "ciphers", "macs", "maxauthtries",
                       "clientaliveinterval", "authenticationmethods"}
SSH_SUFFIX = "@openssh.com"
STRONG = {
    "ciphers": {"aes128-ctr", "aes192-ctr", "aes256-ctr"} |
               {name + SSH_SUFFIX for name in ("aes128-gcm", "aes256-gcm", "chacha20-poly1305")},
    "macs": {"hmac-sha2-256", "hmac-sha2-512"} |
            {name + SSH_SUFFIX for name in ("hmac-sha2-256-etm", "hmac-sha2-512-etm")},
}


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("对象类型错误、缺少字段或存在未知字段")


def number(value, key, high="2147483647"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是整数")
    raw = str(value)
    if len(raw) > 32 or not re.fullmatch(r"-?[0-9]+(?:\.0+)?", raw):
        raise ValueError(f"{key} 格式无效")
    n = D(raw)
    if not ZERO <= n <= D(high):
        raise ValueError(f"{key} 越界")
    return abs(n.quantize(ZERO, rounding=ROUND_HALF_UP))


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 键重复")
        result[key] = value
    return result


def load_json(raw):
    # The document signature and the BOM inside each decoded snapshot are independent.
    if isinstance(raw, str):
        raw = raw.removeprefix("\ufeff")
    return json.loads(raw, object_pairs_hook=unique,
                      parse_int=lambda v: number(v, "JSON"),
                      parse_float=lambda v: number(v, "JSON"),
                      parse_constant=lambda v: number(v, "JSON"))


# Hangul fillers (Lo) and BRAILLE PATTERN BLANK (So) are neither Cf nor Mn.
NAME_BLANKS = "\u115f\u1160\u3164\uffa0\u2800"


def is_name_marker(char):
    # Default_Ignorable_Code_Point includes reserved slots (Cn). U+180F
    # also needs explicit coverage on Python 3.10's Unicode 13 tables.
    return (char in NAME_BLANKS or unicodedata.category(char) in ("Cf", "Mn")
            or char in ("\u180f", "\u2065") or "\ufff0" <= char <= "\ufff8"
            or "\U000e0000" <= char <= "\U000e0fff")


def check_name(text):
    if text.isascii():
        return
    for char in text:
        if is_name_marker(char):
            raise ValueError(f"配置名称或分隔处含禁用字符 U+{ord(char):04X}"
                             "（格式字符、非间距标记、韩文填充字符、盲文空白或默认可忽略码位）")


def lines(text, comments="#"):
    if not isinstance(text, str):
        raise ValueError("配置必须为非空文本")
    text = text.removeprefix("\ufeff")
    if "\ufeff" in text:
        raise ValueError("配置仅允许在开头使用一个 BOM")
    # Validate the entire snapshot before Match can end global SSH parsing.
    text = text.replace("\r\n", "\n")
    if re.search(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]", text):
        raise ValueError("配置含非法控制字符")
    text = re.sub(r"[^\S \t\n]", " ", text)
    if not text.strip(" \t\n"):
        raise ValueError("配置必须为非空文本")
    # Inspect the name and the first character after its separators. Stop at
    # comment markers and opening value quotes, before their literal content.
    header = rf"^[ \t]*[^ \t\n={re.escape(comments)}]*[ \t=]*.?"
    for match in re.finditer(header, text, re.MULTILINE):
        check_name(match[0])
    for line in text.split("\n"):
        yield line.strip(" \t")


def assignment(line, keys, comments="#", *, allow_minus=False):
    # Take the whole key before normalization. Keep original offsets for values and comments.
    match = re.match(rf"([^ \t={re.escape(comments)}]+)[ \t]*(=?)", line)
    if not match:
        return None
    key = unicodedata.normalize("NFC", match[1]).lower()
    if allow_minus and match[2]:  # A bare sysctl -key exclusion supplies no value.
        key = key.removeprefix("-")
    if key not in keys:
        return None
    return key, list(split_words(line[match.end():], comments))


def split_words(line, comments="#", *, pam=False):
    """Only unescape syntax characters. Preserve other backslashes for value validation."""
    unquoted_escapes = {"\\", "'", '"', " ", "\t", *comments}
    i = 0
    while i < len(line):
        if line[i] in " \t":
            i += 1
            continue
        if line[i] in comments:
            return
        if pam and line[i] == "[":
            end = line.find("]", i + 1)
            while end != -1 and line[end - 1] == "\\":
                end = line.find("]", end + 1)
            if end == -1 or (end + 1 < len(line) and line[end + 1] not in " \t#"):
                raise ValueError("PAM 方括号参数无效")
            yield line[i + 1:end].replace(r"\]", "]")
            i = end + 1
            continue

        word = []
        quote = None
        while i < len(line):
            char = line[i]
            if quote is None and char in " \t" + comments:
                break
            i += 1
            if char == quote:
                quote = None
                continue
            if quote is None and char in "'\"":
                quote = char
                continue
            if char == "\\" and quote != "'":
                if i == len(line):
                    raise ValueError("行尾转义不完整")
                escapable = ("\\", '"') if quote else unquoted_escapes
                if line[i] in escapable:
                    char = line[i]
                    i += 1
            word.append(char)
        if quote is not None:
            raise ValueError("引号未闭合")
        yield "".join(word)


def single(key, tokens):
    if len(tokens) != 1 or not tokens[0]:
        raise ValueError(f"{key} 需要一个值")
    return tokens[0]


def ssh_value(key, tokens):
    if key == "authenticationmethods":
        if not tokens or any(not re.fullmatch(r"[a-zA-Z0-9:-]+(?:,[a-zA-Z0-9:-]+)*", t)
                             for t in tokens):
            raise ValueError("AuthenticationMethods 无效")
        return " ".join(tokens).lower()
    value = single(key, tokens).lower()
    if key in SWITCHES:
        if value not in SWITCHES[key]:
            raise ValueError(f"{key} 枚举值无效")
        return value
    if key in ("maxauthtries", "clientaliveinterval"):
        return number(value, key)
    if key == "protocol":
        if not re.fullmatch(r"[12](?:,[12])*", value):
            raise ValueError("Protocol 无效")
    elif not re.fullmatch(r"[-+^]?[a-z0-9*@?][a-z0-9@.*?_-]*(?:,[a-z0-9*@?][a-z0-9@.*?_-]*)*", value):
        raise ValueError(f"{key} 列表无效")
    return value


def pam_evidence(line):
    pam_type = re.match(r"-?(auth|account|password|session)[ \t]", line, re.I | re.ASCII)
    if not pam_type:
        return
    # Finish syntax validation even for session, short lines and unrelated modules.
    parts = list(split_words(line, pam=True))
    if len(parts) < 3:
        return
    check_name(parts[2])
    option = PAM_OPTIONS.get((pam_type[1].lower(), parts[2].split("/")[-1]))
    if option is None:
        return
    for i, token in enumerate(parts[3:], start=3):
        name, sep, raw = token.partition("=")
        if sep or (i + 1 < len(parts) and parts[i + 1].startswith("=")):
            check_name(name)
        elif not name.isascii():
            # Detect a disguised bare option without treating a repaired name as evidence.
            bare = "".join(c for c in name if not is_name_marker(c))
            if bare.rstrip(" \t") == option:
                raise ValueError(f"PAM 参数必须为 {option}=数值")
        if name.rstrip(" \t") != option:
            continue
        if not sep or name != option or not raw:
            raise ValueError(f"PAM 参数必须为 {option}=数值")
        yield ALIASES[name], number(raw, name)


def parse(data):
    values = {}

    def put(key, value):
        values.setdefault(key, set()).add(value)

    for line in lines(data["sshd_config"]):
        if re.match(r"(?i)match(?:[ \t=]|$)", line):
            break
        pair = assignment(line, SSH)
        if pair:
            put(pair[0], ssh_value(*pair))
    for line in lines(data["sysctl_conf"], "#;"):
        pair = assignment(line, KERNEL_KEYS, "#;", allow_minus=True)
        if pair:
            key, tokens = pair
            key = KERNEL_KEYS[key]
            limit = "2" if key.endswith(("rp_filter", "randomize_va_space", "suid_dumpable",
                                         "tcp_syncookies")) else "1"
            put(key, number(single(key, tokens), key, limit))
    policy = data["password_policy"]
    if isinstance(policy, dict):
        fields(policy, (), ACCOUNT)
        for key, value in policy.items():
            put(key, number(value, key))
    else:
        for line in lines(policy):
            pair = assignment(line, ALIASES)
            if pair:
                key, tokens = pair
                put(ALIASES[key], number(single(key, tokens), key))
                continue
            for key, value in pam_evidence(line):
                put(key, value)
    return values


def audit(data):
    fields(data, ("sshd_config", "sysctl_conf", "password_policy", "files"), ("is_router",))
    router = data.get("is_router", False)
    if type(router) is not bool or not isinstance(data["files"], list):
        raise ValueError("is_router 或 files 类型无效")
    values = parse(data)
    rows = []

    def check(key, target, predicate, severity="WARN", weight="1", conflict=None):
        observed = values.get(key, set())
        if conflict or len(observed) > 1:
            status, actual = "CRITICAL", conflict or "冲突"
        elif not observed:
            status, actual = "WARN", "缺失"
        else:
            value = next(iter(observed))
            status = "PASS" if predicate(value) else severity
            actual = str(value)
        rows.append(dict(id=key, actual=actual, expected=target, status=status, weight=weight))

    methods = values.get("authenticationmethods", set())
    key_only = methods == {"publickey"}
    check("permitrootlogin", "禁止 yes", lambda x: x != "yes", "CRITICAL", "2")
    check("passwordauthentication", "no 或仅 publickey", lambda x: x == "no" or key_only,
          "CRITICAL", "2", "AuthenticationMethods 冲突" if len(methods) > 1 else None)
    if key_only and rows[-1]["actual"] == "yes":
        rows[-1]["actual"] = "yes（仅 publickey）"
    check("permitemptypasswords", "no", lambda x: x == "no", "CRITICAL", "2")
    check("protocol", "2", lambda x: x == "2", "CRITICAL", "2")
    for key, allowed in STRONG.items():
        check(key, "显式强算法白名单", lambda x: set(x.split(",")) <= allowed, weight="2")
        if rows[-1]["status"] == "WARN" and len(values.get(key, ())) == 1:
            value = rows[-1]["actual"]
            rows[-1]["actual"] = ("相对列表，需核对默认值" if value.startswith(("-", "+", "^"))
                                  else "含弱算法或未列入白名单的项")
    check("maxauthtries", "1–4", lambda x: ZERO < x <= D("4"))
    check("clientaliveinterval", "大于 0 秒", lambda x: x > ZERO)
    check("allowtcpforwarding", "no/local/remote", lambda x: x not in ("yes", "all"))
    for key, expected in KERNEL.items():
        if not router or key != "net.ipv4.ip_forward":
            check(key, expected, lambda x: x == D(expected))
    for key, limit in ACCOUNT.items():
        if key == "min_length":
            check(key, f"至少 {limit}", lambda x: x >= limit)
        else:
            check(key, f"1–{limit}", lambda x: ZERO < x <= limit)

    seen = set()
    for row in data["files"]:
        fields(row, ("id", "world_writable", "suid"))
        ident = row["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", ident) or ident in seen:
            raise ValueError("文件标识无效或重复")
        seen.add(ident)
        for flag in ("world_writable", "suid"):
            if type(row[flag]) is not bool:
                raise ValueError("文件风险标记必须为布尔值")
    for flag in ("world_writable", "suid"):
        if seen:
            values[flag] = {"存在" if any(r[flag] for r in data["files"]) else "无"}
        check(flag, "无", lambda x: x == "无")

    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        total = sum((D(r["weight"]) for r in rows), ZERO)
        earned = sum((D(r["weight"]) for r in rows if r["status"] == "PASS"), ZERO)
        score = (earned * D("100") / total).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return dict(policy=POLICY, disclaimer=NOTICE, is_router=router, score=format(score, "f"),
                earned=str(earned), total=str(total), checks=rows)


def markdown(report):
    out = [f"# {TITLE}", "", report["disclaimer"], "", f"基线与权重均为{POLICY}。",
           f"路由器：{'是' if report['is_router'] else '否'}",
           f"准备度 **{report['score']} / 100**（通过权重 {report['earned']} / {report['total']}）",
           "", "## 逐项核验", "", "|检查项|观测值|期望|状态|权重|", "|---|---|---|---|---:|"]
    for row in report["checks"]:
        out.append("|" + "|".join(row.values()) + "|")
    return "\n".join(out)


def demo():
    return dict(sshd_config="PermitRootLogin yes\nPasswordAuthentication yes\n"
                "PermitEmptyPasswords yes\nProtocol 2\nMaxAuthTries 4\nAllowTcpForwarding all\n"
                "Ciphers aes128-cbc\nMACs hmac-sha2-256",
                sysctl_conf="\n".join(f"{k}={v}" for k, v in KERNEL.items()),
                password_policy={"min_length": 12, "max_age_days": 90, "deny": 5},
                files=[dict(id="F1", world_writable=False, suid=True)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("命令参数无效，请参阅 --help")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8"))
        report = audit(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print("[ERROR] 输入无效", str(exc) if type(exc) is ValueError else "请检查文件和 JSON 格式",
              file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(r["status"] == "CRITICAL" for r in report["checks"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
