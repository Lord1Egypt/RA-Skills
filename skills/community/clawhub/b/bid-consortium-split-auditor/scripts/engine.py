#!/usr/bin/env python3
"""联合体协议结构化预审。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "招投标联合体协议分工占比、就低资质认定、连带责任边界与分包红线合规审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供投标前辅助预审，不构成法律意见或最终审计结论，请复核招标文件与协议原件。"
ZERO = D("0")
FULL = D("100")


def fields(row, keys):
    if not isinstance(row, dict) or row.keys() != set(keys.split()):
        raise ValueError(f"对象字段须恰为 {keys}")


def identifier(value):
    if (not isinstance(value, str) or not re.fullmatch("[A-Z][A-Z0-9_]{0,31}", value)
            or value in ("NAN", "INF", "INFINITY")):
        raise ValueError("须使用大写字母开头的脱敏代号")
    return value


def ids(values, key):
    if not isinstance(values, list):
        raise ValueError(f"{key} 须为数组")
    result = [identifier(v) for v in values]
    if len(set(result)) != len(result):
        raise ValueError(f"{key} 存在重复代号")
    return result


def flag(row, key):
    if type(row[key]) is not bool:
        raise ValueError(f"{key} 须为布尔值")
    return row[key]


def numeric_token(token):
    if not re.fullmatch(r"-?[0-9]{1,3}(?:\.[0-9]{1,2})?", token):
        raise ValueError("数值须为普通十进制，整数部分最多三位，小数最多两位")
    return D(token)


def number(value, key, grade=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 数值类型错误")
    n = numeric_token(str(value))
    if grade:
        if not D("1") <= n <= D("999") or n != n.to_integral_value():
            raise ValueError(f"{key} 需要 1 至 999 的整数等级")
        return n.quantize(D("1"), rounding=ROUND_HALF_UP)
    if not ZERO <= n <= FULL:
        raise ValueError(f"{key} 百分比须在 0 至 100 之间")
    return n.copy_abs().quantize(D("0.01"), rounding=ROUND_HALF_UP)


def grades(mapping):
    if not isinstance(mapping, dict):
        raise ValueError("专业等级须为对象")
    return {identifier(k): number(v, k, grade=True) for k, v in mapping.items()}


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "lot lead lead_min_pct noncore_cap_pct joint_liability minimum_grades scopes members")
    lot = identifier(data["lot"])
    lead = identifier(data["lead"])
    minimum = number(data["lead_min_pct"], "lead_min_pct")
    cap = number(data["noncore_cap_pct"], "noncore_cap_pct")
    joint = flag(data, "joint_liability")
    required = grades(data["minimum_grades"])
    if not isinstance(data["scopes"], list) or not data["scopes"]:
        raise ValueError("scopes 需要非空数组")
    if not isinstance(data["members"], list) or len(data["members"]) < 2:
        raise ValueError("members 至少需要两名成员")

    alerts = []

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    scopes = {}
    owners = {}
    noncore = ZERO
    outsourced = ZERO
    for row in data["scopes"]:
        fields(row, "id specialty core subcontract_pct authorized resubcontract")
        key = identifier(row["id"])
        specialty = identifier(row["specialty"])
        if key in scopes or specialty not in required:
            raise ValueError(f"工作项 {key} 重复或缺少专业门槛")
        core = flag(row, "core")
        authorized = flag(row, "authorized")
        again = flag(row, "resubcontract")
        pct = number(row["subcontract_pct"], "subcontract_pct")
        if again and not pct:
            raise ValueError(f"{key} 再分包需要正分包占比")
        outsourced += pct
        if not core:
            noncore += pct
        elif pct:
            if authorized:
                alert("CORE_REVIEW", f"{key} 核心工作已报授权，须复核允许范围。", "WARNING")
            else:
                alert("CORE_UNAUTHORIZED", f"{key} 核心工作未经授权分包。")
        if again:
            alert("RESUBCONTRACT", f"{key} 存在再分包。")
        scopes[key] = dict(row, subcontract_pct=str(pct), owners=[])
        owners.setdefault(specialty, {})
    if required.keys() != owners.keys() or outsourced > FULL:
        raise ValueError("专业清单不一致或分包总量超过合同的 100%")

    shares = {}
    total = ZERO
    for member in data["members"]:
        fields(member, "id share_pct scope_ids grades solo_lots other_consortium_lots")
        mid = identifier(member["id"])
        pct = number(member["share_pct"], "share_pct")
        if mid in shares or not pct:
            raise ValueError(f"成员 {mid} 重复或分工占比为零")
        shares[mid] = str(pct)
        total += pct
        assigned = ids(member["scope_ids"], "scope_ids")
        if not assigned:
            alert("NO_SCOPE", f"{mid} 有占比但未分配工作。")
        rated = grades(member["grades"])
        if rated.keys() - required.keys():
            raise ValueError(f"{mid} 含清单以外的专业")
        for key in assigned:
            if key not in scopes:
                raise ValueError(f"未知工作项 {key}")
            scopes[key]["owners"].append(mid)
            spec = scopes[key]["specialty"]
            owners[spec][mid] = rated.get(spec)
        for field, label in (("solo_lots", "独立投标"), ("other_consortium_lots", "参加其他联合体")):
            if lot in ids(member[field], field):
                alert("DUPLICATE_BID", f"{mid} 在同一标段 {lot} 另行{label}，预审直接否决。")

    if lead not in shares:
        raise ValueError("牵头人须在成员清单中")
    if total != FULL:
        alert("SHARE_TOTAL", f"分工合计 {total}% 与 100.00% 不符。")
    if D(shares[lead]) < minimum:
        alert("LEAD_LOW", f"牵头人 {lead} 占比 {shares[lead]}% 低于 {minimum}%。")
    if not joint:
        alert("JOINT_MISSING", "缺少全体成员对外承担连带责任的条款。")
    if noncore > cap:
        alert("NONCORE_CAP", f"非核心分包 {noncore}% 超过 {cap}%。")
    for key, row in scopes.items():
        if not row["owners"]:
            alert("UNASSIGNED", f"{key} 无人承担。")
        elif len(row["owners"]) > 1:
            alert("OVERLAP", f"{key} 重复分配给 {'、'.join(row['owners'])}。")

    results = {}
    for spec, participants in owners.items():
        missing = [mid for mid, value in participants.items() if value is None]
        if missing:
            alert("GRADE_MISSING", f"{spec} 缺少 {'、'.join(missing)} 的等级，无法认定。")
        effective = None if missing else min(participants.values(), default=None)
        if effective is not None and effective < required[spec]:
            alert("GRADE_LOW", f"{spec} 就低为 {effective}，低于要求 {required[spec]}。")
        results[spec] = dict(minimum=str(required[spec]),
                             member_grades={k: str(v) if v is not None else None
                                            for k, v in participants.items()},
                             effective=str(effective) if effective is not None else None)

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, lot=lot, lead=lead,
                lead_min_pct=str(minimum), shares=shares, total_pct=str(total),
                joint_liability=joint, noncore_pct=str(number(noncore, "noncore_pct")),
                noncore_cap_pct=str(cap), scopes=list(scopes.values()),
                specialties=results, alerts=alerts)


def build_demo_data():
    return dict(lot="LOT_A", lead="M_A", lead_min_pct="51", noncore_cap_pct="20",
                joint_liability=True, minimum_grades={"BUILD": "3", "TEST": "2"},
                scopes=[
                    dict(id="BASE", specialty="BUILD", core=True, subcontract_pct="0",
                         authorized=False, resubcontract=False),
                    dict(id="INSTALL", specialty="BUILD", core=False, subcontract_pct="21",
                         authorized=True, resubcontract=False),
                    dict(id="CHECK", specialty="TEST", core=False, subcontract_pct="0",
                         authorized=False, resubcontract=False)],
                members=[
                    dict(id="M_A", share_pct="55", scope_ids=["BASE"], grades={"BUILD": "4"},
                         solo_lots=[], other_consortium_lots=[]),
                    dict(id="M_B", share_pct="45", scope_ids=["INSTALL", "CHECK"],
                         grades={"BUILD": "2", "TEST": "2"}, solo_lots=["LOT_B"],
                         other_consortium_lots=[])])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"标段 {r['lot']}，所有项目门槛均为{POLICY}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未触发预警。")
    lines += ["", "## 分工与责任", "",
              f"牵头人 {r['lead']} 最低要求 {r['lead_min_pct']}%，分工合计 {r['total_pct']}%。",
              "", "、".join(f"{k} {v}%" for k, v in r["shares"].items()), "",
              f"连带责任条款{'已申报具备' if r['joint_liability'] else '缺失'}，"
              f"非核心分包占合同 {r['noncore_pct']}%，上限 {r['noncore_cap_pct']}%。",
              "", "|工作项|专业|承担方|核心|分包占合同|授权|再分包|", "|---|---|---|---|---:|---|---|"]
    for s in r["scopes"]:
        core, auth, again = ("是" if s[k] else "否" for k in ("core", "authorized", "resubcontract"))
        lines.append(f"|{s['id']}|{s['specialty']}|{'、'.join(s['owners']) or '无'}|{core}|"
                     f"{s['subcontract_pct']}%|{auth}|{again}|")
    lines += ["", "## 同专业就低", "", "|专业|成员等级|认定等级|最低要求|", "|---|---|---:|---:|"]
    for spec, result in r["specialties"].items():
        values = "、".join(f"{k} {v or '缺失'}" for k, v in result["member_grades"].items())
        lines.append(f"|{spec}|{values or '无'}|{result['effective'] or '待核'}|{result['minimum']}|")
    return "\n".join(lines)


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
    parser.add_argument("--strict-exit", action="store_true", help="存在严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=numeric_token,
            parse_int=numeric_token, parse_constant=numeric_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
