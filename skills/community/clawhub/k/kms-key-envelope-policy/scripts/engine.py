#!/usr/bin/env python3
"""脱敏 KMS 清单离线规则检查。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from fnmatch import fnmatchcase
from pathlib import Path

TITLE = "云端 KMS 密钥轮换周期、信封加密（Envelope Encryption）与双人审批销毁合规审计器"
NOTICE = "本工具仅辅助静态核查，不构成最终审计结论。授权范围和审批人身份须人工核实。"
TAG = "拟议 / PENDING_POLICY_PARAM"
DEFAULTS = dict(rotation_days=D("365"), rewrap_days=D("90"), ttl_seconds=D("300"))
ADMIN = {"kms:schedulekeydeletion", "kms:putkeypolicy"}
USER = {"kms:encrypt", "kms:decrypt"}
ACCEPTED = {"SYMMETRIC_DEFAULT", "AES_256", "RSA_2048", "RSA_3072", "RSA_4096"}
DEPRECATED = {"RSA_512", "RSA_768", "RSA_1024", "DES", "3DES", "TDEA"}


def fields(obj, required, optional=()):
    need = set(required.split())
    if not isinstance(obj, dict) or not need <= obj.keys() <= need.union(optional):
        raise ValueError(f"字段缺失或多余，必填字段为 {required or '无'}")


def items(value, allow_empty=False):
    if not isinstance(value, list) or (not value and not allow_empty):
        raise ValueError("清单应为数组，请检查是否为空")
    return value


def token(value, pattern=r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}"):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError("字符串格式不符或含非法字符")
    return value


def identifiers(values):
    result = set()
    for value in items(values, True):
        if token(value) in result:
            raise ValueError("列表标识重复")
        result.add(value)
    return result


def day(value):
    return date.fromisoformat(token(value, r"[0-9]{4}-[0-9]{2}-[0-9]{2}"))


def numeric_literal(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁止科学计数法")
    return D(token(raw, r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?"))


def number(value, whole=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需提供十进制数")
    n = numeric_literal(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < 0 or n.adjusted() >= 30 or n.as_tuple().exponent < -12:
        raise ValueError("数值超界")
    if whole and (not n or n != n.to_integral_value()):
        raise ValueError("周期上限须为正整数天")
    return n or D("0")


def fmt(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def check_grants(grants, add):
    rights = {}
    for row in items(grants):
        fields(row, "principal actions")
        principal = token(row["principal"])
        granted = rights.setdefault(principal, set())
        for action in items(row["actions"]):
            pattern = token(action, r"(?:\*|[Kk][Mm][Ss]:[a-zA-Z0-9*?]{1,80})").lower()
            if pattern == "*" or not pattern.removeprefix("kms:").strip("*"):
                granted.add("*")
            granted.update(a for a in ADMIN | USER if fnmatchcase(a, pattern))

    for principal, granted in sorted(rights.items()):
        if "*" in granted:
            add("CRITICAL", "WILDCARD", f"主体 {principal} 获全部 KMS 操作权限")
        elif granted & ADMIN and granted & USER:
            add("CRITICAL", "ROLE_OVERLAP", f"主体 {principal} 同时具备管理和使用权限")


def audit_key(key, today, limits):
    fields(key, "id spec annual_rotation created last_rotation grants last_rewrap "
           "ttl_seconds dr_tier region replicas", ["deletion"])
    kid = token(key["id"])
    spec = token(key["spec"], r"[A-Za-z0-9_]{1,64}").upper()
    if type(key["annual_rotation"]) is not bool:
        raise ValueError("annual_rotation 必须为布尔值")
    created = day(key["created"])
    rotated = created if key["last_rotation"] is None else day(key["last_rotation"])
    wrapped = day(key["last_rewrap"])
    if not (created <= rotated <= today and created <= wrapped <= today):
        raise ValueError("轮换或封装日期超出密钥生命周期")
    age, elapsed = D((today - rotated).days), D((today - wrapped).days)
    ttl = number(key["ttl_seconds"])
    tier = key["dr_tier"]
    if tier not in ("local", "cross_region"):
        raise ValueError("dr_tier 无效")
    replicas = identifiers(key["replicas"])
    if token(key["region"]) in replicas:
        raise ValueError("主区域不能列为副本")
    alerts = []

    def add(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if not key["annual_rotation"]:
        add("WARN", "AUTO_OFF", "未启用年度自动轮换")
    if age > limits["rotation_days"]:
        level = "CRITICAL" if age > D("2") * limits["rotation_days"] else "WARN"
        add(level, "ROTATION_OVERDUE", "轮换间隔超过上限")
    if spec in DEPRECATED:
        add("CRITICAL", "WEAK_SPEC", f"规格 {spec} 在拟议禁用清单中")
    elif spec not in ACCEPTED:
        add("WARN", "UNKNOWN_SPEC", f"规格 {spec} 待人工复核")

    wait = None
    if "deletion" in key:
        deletion = key["deletion"]
        fields(deletion, "requested_on delete_on requester approvers")
        start, end = day(deletion["requested_on"]), day(deletion["delete_on"])
        if not max(rotated, wrapped) <= start <= today <= end:
            raise ValueError("待销毁日期顺序无效")
        wait = D((end - start).days)
        if wait < D("7"):
            add("CRITICAL", "SHORT_WAIT", "销毁等待期不足 7 天，存在不可逆数据丢失风险")
        requester = token(deletion["requester"])
        approvals = identifiers(deletion["approvers"])
        if requester in approvals or D(len(approvals)) < D("2"):
            add("CRITICAL", "DUAL_CONTROL", "销毁审批不足两人或存在自批")

    check_grants(key["grants"], add)
    if elapsed > limits["rewrap_days"]:
        add("WARN", "REWRAP_OVERDUE", "DEK 重新封装超期")
    if ttl > limits["ttl_seconds"]:
        add("CRITICAL", "TTL_EXCEEDED", "明文 DEK 缓存时间超限")
    if tier == "cross_region" and not replicas:
        add("CRITICAL", "DR_MISSING", "跨区容灾缺少密钥副本")
    if tier == "local" and replicas:
        add("WARN", "DR_EXTRA", "仅本区策略下存在跨区副本")
    return dict(id=kid, rotation_age_days=fmt(age), rewrap_age_days=fmt(elapsed),
                ttl_seconds=fmt(ttl), waiting_days=None if wait is None else fmt(wait),
                alerts=alerts)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of keys", ["limits"])
        today = day(data["as_of"])
        overrides = data.get("limits", {})
        fields(overrides, "", DEFAULTS)
        limits = {k: number(overrides.get(k, v), k != "ttl_seconds")
                  for k, v in DEFAULTS.items()}
        rows = []
        seen = set()
        levels = set()
        for key in items(data["keys"]):
            row = audit_key(key, today, limits)
            if row["id"] in seen:
                raise ValueError("密钥标识重复")
            seen.add(row["id"])
            levels.update(a["level"] for a in row["alerts"])
            rows.append(row)
        status = "CRITICAL" if "CRITICAL" in levels else "WARN" if levels else "OK"
        return dict(as_of=today.isoformat(), policy=TAG, disclaimer=NOTICE,
                    limits={k: fmt(v) for k, v in limits.items()}, status=status, keys=rows)


def build_demo_data():
    base = dict(id="key-A", spec="AES_256", annual_rotation=True, created="2023-01-01",
                last_rotation="2025-06-01", last_rewrap="2025-12-01", ttl_seconds=60,
                dr_tier="cross_region", region="zone-A", replicas=["zone-B"],
                grants=[dict(principal="ops", actions=["kms:PutKeyPolicy"]),
                        dict(principal="app", actions=["kms:Decrypt"])])
    risk = dict(base, id="key-B", spec="RSA_1024", annual_rotation=False,
                last_rotation=None, last_rewrap="2025-06-01", ttl_seconds=600, replicas=[],
                deletion=dict(requested_on="2025-12-31", delete_on="2026-01-04",
                              requester="ops", approvers=["review-A"]),
                grants=[dict(principal="ops", actions=["kms:ScheduleKeyDeletion"]),
                        dict(principal="ops", actions=["kms:Decrypt"]),
                        dict(principal="legacy", actions=["kms:*"])])
    return dict(as_of="2026-01-01", keys=[base, risk])


def render_markdown(report):
    limits = report["limits"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"截至 {report['as_of']}，最高风险 **{report['status']}**。", "",
             f"## 规则参数（{report['policy']}）", "",
             f"轮换上限 {limits['rotation_days']} 天，超过两倍为严重风险。"
             f"重新封装上限 {limits['rewrap_days']} 天，明文缓存上限 {limits['ttl_seconds']} 秒。"
             "销毁至少等待 7 天，至少两人审批，申请人回避。", "",
             "## 密钥明细", "", "|标识|轮换间隔（天）|封装间隔（天）|缓存（秒）|销毁总等待（天）|",
             "|---|---:|---:|---:|---:|"]
    findings = []
    for row in report["keys"]:
        # 标识和规格的输入字符集均排除反引号及表格分隔符。
        key_id = f"`{row['id']}`"
        lines.append(f"|{key_id}|{row['rotation_age_days']}|{row['rewrap_age_days']}|"
                     f"{row['ttl_seconds']}|{row['waiting_days'] or '—'}|")
        for a in row["alerts"]:
            message = re.sub(r"^(主体|规格) (\S+) ", r"\1 `\2` ", a["message"])
            findings.append(f"- **{a['level']}** {key_id} / `{a['code']}`　{message}")
    return "\n".join(lines + ["", "## 风险提示", ""] + (findings or ["无预警。"]))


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
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=numeric_literal,
            parse_float=numeric_literal, parse_constant=numeric_literal,
            object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
