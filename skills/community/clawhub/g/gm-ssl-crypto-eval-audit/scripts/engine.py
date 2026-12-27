#!/usr/bin/env python3
"""离线核查脱敏资产清单及四层自评分。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政务信创国密 SM2/SM3/SM4 SSL 证书与密评四层量化核查评估器"
NOTICE = "仅供 GM/T 0054 与 GM/T 0024 辅助预检，不构成正式密评结论或密评机构认证。"
POLICY = "全部阈值、权重及否决规则均为拟议 / PENDING_POLICY_PARAM"
LAYERS = {"physical": "物理和环境", "network": "网络和通信",
          "device": "设备和计算", "application": "应用和数据"}
RISKS = {
    "plaintext_password": (True, "PLAINTEXT_PASSWORD", "网络和通信", "明文传输口令", "停用明文口令传输并复核传输保护"),
    "key_storage_authenticated": (False, "UNAUTHENTICATED_STORAGE", "设备和计算", "密钥存储已认证", "为密钥存储启用访问认证并复核权限"),
    "hsm_present": (False, "MISSING_HSM", "设备和计算", "已部署密码机", "核实密码机适用性并补齐密码设备部署证据"),
}
SM = ("SM2", "SM3", "SM4")
WEAK = ("MD5", "SHA1", "DES", "3DES", "RC4")
ALGORITHMS = SM + WEAK + ("RSA", "ECDSA", "AES", "SHA256", "SHA384", "SHA512")
PROTOCOLS = ("TLS1.0", "TLS1.1", "TLS1.2", "TLS1.3", "TLCP")
RSA_MIN, WARNING_DAYS = D("2048"), D("30")
WEIGHT = D("25")


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required.split()):
        raise ValueError(f"对象字段须恰为 {required}")


def array(value, key):
    if not isinstance(value, list) or not 1 <= len(value) <= 1000:
        raise ValueError(f"{key} 需要 1 至 1000 条记录")
    return value


def identifier(value, seen):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,39}", value):
        raise ValueError("id 格式无效")
    if value.casefold() in seen:
        raise ValueError("id 重复")
    seen.add(value.casefold())
    return value


def decimal_token(token):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,5})(?:\.[0-9]{1,4})?", token):
        raise ValueError("数字须为普通十进制，整数最多六位，小数最多四位")
    return D(token)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 数值类型无效")
    n = decimal_token(str(value))
    if key == "rsa_bits":
        if n <= 0 or n != n.to_integral_value():
            raise ValueError("rsa_bits 须为正整数")
        return n.to_integral_value()
    if not 0 <= n <= 100:
        raise ValueError(f"{key} 须在 0 至 100 之间")
    return abs(n)


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("日历日期无效") from None


def inventory(values, key, choices):
    result = []
    for raw in array(values, key):
        if not isinstance(raw, str) or not raw.isascii():
            raise ValueError(f"{key} 标记无效")
        token = raw.upper()
        if key == "protocols":
            token = re.sub(r"^TLS[ V](?=1\.)", "TLS", token)
        else:
            token = re.sub(r"^SHA-(?=[0-9])", "SHA", token)
        if token not in choices or token in result:
            raise ValueError(f"{key} 标记未知或重复")
        result.append(token)
    return result


def audit_asset(row, today, seen, alerts):
    required = "id algorithms protocols certificates dual_cert_compatible"
    if isinstance(row, dict) and "rsa_bits" in row:
        required += " rsa_bits"
    fields(row, required)
    asset = identifier(row["id"], seen)
    algorithms = inventory(row["algorithms"], "algorithms", ALGORITHMS)
    protocols = inventory(row["protocols"], "protocols", PROTOCOLS)
    if ("RSA" in algorithms) != ("rsa_bits" in row):
        raise ValueError("仅当声明 RSA 时必填 rsa_bits")
    bits = number(row["rsa_bits"], "rsa_bits") if "RSA" in algorithms else None
    compatible = row["dual_cert_compatible"]
    if type(compatible) is not bool:
        raise ValueError("dual_cert_compatible 须为布尔值")

    def flag(code, detail, action, level="CRITICAL"):
        alerts.append(dict(level=level, scope=asset, code=code, detail=detail, action=action))

    for token in algorithms:
        if token in WEAK:
            flag("WEAK_ALGORITHM", token, "停用该算法并复核替代配置")
        elif token == "RSA" and bits < RSA_MIN:
            flag("SHORT_RSA", f"RSA {bits:f} bit", "替换短密钥并复核证书链")
        elif token not in SM:
            flag("NON_SM", token, "核对非国密算法适用范围及迁移计划", "WARN")
    for token in SM:
        if token not in algorithms:
            flag("MISSING_SM", token, "补齐算法支持并留存验证记录", "WARN")
    for protocol in protocols:
        if protocol in ("TLS1.0", "TLS1.1"):
            flag("OLD_TLS", protocol, "停用旧协议并复测客户端兼容性")

    certs, sm_roles, roles = [], set(), set()
    for cert in array(row["certificates"], "certificates"):
        fields(cert, "id role algorithm not_before not_after")
        cid = identifier(cert["id"], seen)
        role, alg = cert["role"], cert["algorithm"]
        if role not in ("sign", "encrypt", "single") or role in roles:
            raise ValueError("证书用途无效或重复")
        roles.add(role)
        if alg not in ("SM2", "RSA", "ECDSA") or alg not in algorithms:
            raise ValueError("证书公钥算法无效或与资产清单冲突")
        start, end = day(cert["not_before"]), day(cert["not_after"])
        if end < start:
            raise ValueError("证书有效期倒置")
        remaining = D((end - today).days)
        if today < start:
            flag("NOT_YET_VALID", cid, "核对生效日并切换至有效证书")
        elif remaining < 0:
            flag("EXPIRED", cid, "立即换证并复测")
        elif remaining <= WARNING_DAYS:
            flag("EXPIRING", cid, "安排续签并验证切换", "WARN")
        if alg == "SM2":
            sm_roles.add(role)
        certs.append(dict(cert, days_left=format(remaining, "f")))
    pair = {"sign", "encrypt"} <= sm_roles
    if not pair or not compatible:
        flag("DUAL_CONFLICT" if compatible else "DUAL_INCOMPATIBLE",
             "声明兼容但缺少 SM2 双证" if compatible else "双证兼容未通过",
             "核对签名与加密证书用途并完成双证联调")
    return dict(id=asset, algorithms=algorithms, protocols=protocols,
                rsa_bits=None if bits is None else format(bits, "f"),
                certificates=certs, dual_cert_compatible=compatible, sm2_pair=pair)


def calculate(data):
    fields(data, "as_of assets layers controls")
    today = day(data["as_of"])
    alerts, seen = [], set()
    assets = [audit_asset(row, today, seen, alerts) for row in array(data["assets"], "assets")]
    controls = data["controls"]
    fields(controls, " ".join(RISKS))
    for key, (unsafe, code, scope, _, action) in RISKS.items():
        if type(controls[key]) is not bool:
            raise ValueError(f"{key} 须为布尔值")
        if controls[key] == unsafe:
            alerts.append(dict(level="CRITICAL", scope=scope, code=code,
                               detail=f"{key}={json.dumps(unsafe)}", action=action))
    fields(data["layers"], " ".join(LAYERS))
    with localcontext() as ctx:
        ctx.prec = 32
        ctx.rounding = ROUND_HALF_UP
        layers, total = [], D("0")
        for key, name in LAYERS.items():
            score = number(data["layers"][key], key)
            contribution = score * WEIGHT / D("100")
            total += contribution
            layers.append(dict(key=key, name=name, score=format(score.normalize(), "f"),
                               weight_pct=format(WEIGHT, "f"), contribution=format(contribution.normalize(), "f")))
        weighted = format(total.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")
    veto = any(a["level"] == "CRITICAL" for a in alerts)
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, as_of=today.isoformat(),
                rsa_min_bits=str(RSA_MIN), expiry_warn_days=str(WARNING_DAYS),
                assets=assets, controls=controls, layers=layers, weighted_score=weighted,
                veto=veto, status="CRITICAL" if veto else "WARN" if alerts else "CLEAN", alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", POLICY,
             f"（RSA 下限 {r['rsa_min_bits']} 位，临期含 {r['expiry_warn_days']} 天）。", "",
             f"核查日 {r['as_of']}　**{r['status']}**　加权自评 {r['weighted_score']} / 100　"
             f"风险否决：{'是' if r['veto'] else '否'}", "",
             "## 四层自评", "", "|层面|得分|权重|贡献|", "|---|---:|---:|---:|"]
    for layer in r["layers"]:
        lines.append("|{name}|{score}|{weight_pct}%|{contribution}|".format(**layer))
    lines += ["", "## 控制项", ""]
    for key, (_, _, _, label, _) in RISKS.items():
        lines.append(f"- {label}：{'是' if r['controls'][key] else '否'}")
    lines += ["", "## 资产与证书", ""]
    for a in r["assets"]:
        bits = f"（RSA {a['rsa_bits']} 位）" if a["rsa_bits"] else ""
        lines += [f"### {a['id']}", "", "、".join(a["algorithms"]) + bits + " / " + "、".join(a["protocols"]),
                  "", f"SM2 双证齐备：{'是' if a['sm2_pair'] else '否'}　"
                  f"申报兼容：{'是' if a['dual_cert_compatible'] else '否'}", "",
                  "|证书|用途|算法|生效日|截止日|剩余天数|", "|---|---|---|---|---|---:|"]
        lines.extend("|{id}|{role}|{algorithm}|{not_before}|{not_after}|{days_left}|".format(**c)
                     for c in a["certificates"])
        lines.append("")
    lines += ["## 风险与整改清单", ""]
    lines.extend("- [ ] **{level}** {scope} · {code} · {detail}，{action}。".format(**a)
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未触发预检规则。")
    return "\n".join(lines)


def demo():
    def gateway(prefix, end):
        return dict(id=prefix, algorithms=list(SM), protocols=["TLCP"], dual_cert_compatible=True,
                    certificates=[dict(id=prefix+"-"+role, role=role, algorithm="SM2",
                                       not_before="2026-01-01", not_after=end)
                                  for role in ("sign", "encrypt")])
    old = gateway("Legacy", "2026-07-31")
    old["algorithms"].append("MD5")
    old["protocols"].append("TLS1.0")
    return dict(as_of="2026-07-01", assets=[gateway("Portal", "2027-01-01"), old],
                layers=dict(physical=90, network="75.5", device=80, application=88),
                controls=dict(plaintext_password=True, key_storage_authenticated=True, hsm_present=True))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="触发否决时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == Path("-") else args.input.read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                              parse_float=decimal_token, parse_int=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["veto"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
