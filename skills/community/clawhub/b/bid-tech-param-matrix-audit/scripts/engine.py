#!/usr/bin/env python3
"""招投标星标参数偏离扣分、人员资质社保防重计分与业绩四件套查重核验器。"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP
from pathlib import Path

SKILL_ID = "13_bid_tech_param_matrix_audit"
SKILL_VERSION = "1.0.0"
PROOFS = ("contract", "acceptance", "invoice", "satisfaction")
ZERO = Decimal("0")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, path, required, optional=""):
    check(isinstance(obj, dict), f"{path} 必须为对象")
    missing = set(required.split()) - obj.keys()
    extra = obj.keys() - set((required + " " + optional).split())
    check(not missing, f"{path} 缺少字段 {sorted(missing)}")
    check(not extra, f"{path} 有未知字段 {sorted(extra)}")


def token(value, path):
    check(isinstance(value, str) and re.fullmatch(r"[\w.+#-]{1,64}", value),
          f"{path} 须为 1 至 64 位脱敏代号")
    return value


def tokens(values, path):
    check(isinstance(values, list), f"{path} 须为数组")
    result = {token(v, path) for v in values}
    check(len(result) == len(values), f"{path} 数组内重复")
    return result


def number(value, path):
    check(isinstance(value, (str, int, Decimal)) and not isinstance(value, bool)
          and re.fullmatch(r"[0-9]{1,16}(?:\.[0-9]{1,6})?", str(value)),
          f"{path} 须为非负数，整数最多16位，小数最多6位")
    return Decimal(value)


def fmt(value):
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def day(value, path):
    check(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
          f"{path} 需要 YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{path} 日期无效") from exc


def previous_months(deadline, count):
    base = deadline.year * 12 + deadline.month - 1
    result = []
    for offset in range(count, 0, -1):
        year, month = divmod(base - offset, 12)
        check(year >= 1, "社保窗口超出日期范围")
        result.append(f"{year:04d}-{month + 1:02d}")
    return result


def run_audit(data: dict) -> dict:
    fields(data, "input", "policy parameters team cases ip")
    p = data["policy"]
    fields(p, "policy", "deadline months start end min_amount cap important general",
           "social_mode")
    deadline = day(p["deadline"], "deadline")
    start, end = day(p["start"], "start"), day(p["end"], "end")
    check(start <= end <= deadline, "须满足 start ≤ end ≤ deadline")
    check(type(p["months"]) is int and p["months"] in (3, 6), "months 仅限整数 3 或 6")
    mode = p.get("social_mode", "continuous")
    check(mode in ("continuous", "any"), "social_mode 仅限 continuous 或 any")
    window = previous_months(deadline, p["months"])
    amounts = {k: number(p[k], k) for k in ("cap", "important", "general", "min_amount")}
    cap = amounts["cap"]
    check(cap > ZERO, "cap 须大于零")
    sections = ("parameters", "team", "cases", "ip")
    for section in sections:
        check(isinstance(data[section], list), f"{section} 须为数组")
    check(data["parameters"], "parameters 不能为空")
    report = {
        "skill_id": SKILL_ID, "version": SKILL_VERSION,
        "policy_status": "PENDING_POLICY_PARAM",
        "policy": {**p, **{k: str(v) for k, v in amounts.items()}, "social_mode": mode},
        "social_window": window, "issues": [], **{key: [] for key in sections},
    }

    def record(section, index, label, problems, **details):
        status = "OK"
        for level, code, message in problems:
            report["issues"].append(dict(section=section, row=index, id=label,
                                         severity=level, code=code, message=message))
            if status != "CRITICAL":
                status = level
        report[section].append(dict(row=index, id=label, severity=status, **details))

    seen = set()
    total = ZERO
    for i, row in enumerate(data["parameters"], 1):
        path = f"parameters[{i}]"
        fields(row, path, "id kind response", "proof_required page")
        key = token(row["id"], path + ".id")
        kind, response = row["kind"], row["response"]
        check(kind in ("★", "▲", "general"), f"{path}.kind 无效")
        check(response in ("met", "positive", "negative", "missing"), f"{path}.response 无效")
        required = row.get("proof_required", False)
        check(type(required) is bool, f"{path}.proof_required 须为布尔值")
        required = required or kind == "▲"
        page = row.get("page")
        check(page is None or (type(page) is int and page > 0), f"{path}.page 须为正整数或 null")
        problems = []
        level = "CRITICAL" if kind == "★" else "WARNING"
        if response in ("negative", "missing"):
            problems.append((level, "DEVIATION", "负偏离或未响应"))
        if required and page is None:
            problems.append((level, "NO_PAGE", "缺必备证明或截图页码，按负偏离处理"))
        loss = ZERO
        if key in seen:
            problems.append(("CRITICAL", "PARAM_CONFLICT", "条款编号重复，仅首行参与计分"))
        elif problems and kind != "★":
            loss = amounts["important" if kind == "▲" else "general"]
        seen.add(key)
        total += loss
        record("parameters", i, key, problems, kind=kind, response=response,
               proof_required=required, page=page, deduction=fmt(loss))

    assignments = {}
    for i, row in enumerate(data["team"], 1):
        path = f"team[{i}]"
        fields(row, path, "person role item required certificates social", "group")
        person, role, item = (token(row[k], path + "." + k) for k in ("person", "role", "item"))
        group = token(row.get("group", "default"), path + ".group")
        required = tokens(row["required"], path + ".required")
        check(required, f"{path}.required 不能为空")
        missing = sorted(required - tokens(row["certificates"], path + ".certificates"))
        social = tokens(row["social"], path + ".social")
        for month in sorted(social):
            day(month + "-01", path + ".social")
        gaps = [m for m in window if m not in social]
        problems = []
        if missing:
            problems.append(("WARNING", "CERT_MISSING", "缺证 " + "、".join(missing)))
        if gaps and (mode == "continuous" or len(gaps) == len(window)):
            problems.append(("WARNING", "SOCIAL_GAP", "社保不足，窗口缺月 " + "、".join(gaps)))
        first = assignments.setdefault((person, group), i)
        if first != i:
            problems.append(("CRITICAL", "PERSON_REUSE", f"同一互斥组与第 {first} 行重人"))
        record("team", i, person, problems, role=role, item=item, group=group,
               missing_certificates=missing, uncovered_months=gaps, eligible=not problems)

    for section in ("cases", "ip"):
        claims = {}
        for i, row in enumerate(data[section], 1):
            path = f"{section}[{i}]"
            is_case = section == "cases"
            fields(row, path, "id item date amount proofs" if is_case else "id item proof")
            key, item = token(row["id"], path + ".id"), token(row["item"], path + ".item")
            problems = []
            if is_case:
                signed = day(row["date"], path + ".date")
                amount = number(row["amount"], path + ".amount")
                proofs = tokens(row["proofs"], path + ".proofs")
                check(proofs.issubset(PROOFS), f"{path}.proofs 有未知类型")
                missing = [k for k in PROOFS if k not in proofs]
                if not start <= signed <= end:
                    problems.append(("WARNING", "DATE_RANGE", "签约日超出业绩窗口"))
                if amount < amounts["min_amount"]:
                    problems.append(("WARNING", "LOW_AMOUNT", "合同金额不足"))
                if missing:
                    problems.append(("WARNING", "PROOF_MISSING", "缺材料 " + "、".join(missing)))
                details = dict(date=row["date"], amount=str(amount), missing_proofs=missing)
            else:
                check(type(row["proof"]) is bool, f"{path}.proof 须为布尔值")
                if not row["proof"]:
                    problems.append(("WARNING", "IP_PROOF", "缺知识产权证明"))
                details = dict(proof=row["proof"])
            prior = claims.setdefault(key, {})
            if item in prior:
                problems.append(("CRITICAL", "DUPLICATE", f"与第 {prior[item]} 行重复申报"))
            if prior and item not in prior:
                problems.append(("CRITICAL", "CROSS_ITEM", f"与第 {next(iter(prior.values()))} 行跨项复用"))
            prior.setdefault(item, i)
            record(section, i, key, problems, item=item, eligible=not problems, **details)

    critical = sum(x["severity"] == "CRITICAL" for x in report["issues"])
    report["summary"] = {
        "severity": "CRITICAL" if critical else "WARNING" if report["issues"] else "OK",
        "critical": critical, "warnings": len(report["issues"]) - critical,
        "disqualified": any(r["kind"] == "★" and (r["response"] in ("missing", "negative")
                            or (r["proof_required"] and r["page"] is None))
                            for r in report["parameters"]),
        "raw_deduction": fmt(total), "deduction": fmt(min(cap, total)),
        "technical_score": fmt(max(ZERO, cap - total)),
        "eligible_counts": {s: sum(r["eligible"] for r in report[s]) for s in sections[1:]},
    }
    return report


def build_demo_data():
    months = ["2026-01", "2026-02", "2026-03"]
    case = dict(id="C-A", item="业绩", date="2025-06-01", amount="500000", proofs=list(PROOFS))
    return {
        "policy": dict(deadline="2026-04-15", months=3, start="2024-01-01", end="2026-04-14",
                       min_amount="500000", cap="30", important="2", general="1"),
        "parameters": [
            dict(id="T1", kind="★", response="negative"),
            dict(id="T2", kind="▲", response="met", page=18),
            dict(id="T3", kind="▲", response="met"),
            dict(id="T4", kind="general", response="negative"),
        ],
        "team": [
            dict(person="P-A", role="经理", item="管理", required=["软考高级", "PMP"],
                 certificates=["软考高级", "PMP"], social=months),
            dict(person="P-A", role="成员", item="安全", required=["CISSP"],
                 certificates=[], social=months[1:]),
        ],
        "cases": [case, dict(case, item="满意度", proofs=["contract", "satisfaction"])],
        "ip": [dict(id="IP-A", item="软著", proof=True)],
    }


def render_markdown(report):
    s, p = report["summary"], report["policy"]
    decision = "触发废标风险" if s["disqualified"] else "未触发星标废标条件"
    lines = ["# 投标技术参数、人员与业绩核验", "",
             f"**{s['severity']}** · {decision} · 严重 {s['critical']} 条 · 警告 {s['warnings']} 条",
             "", "## 拟议口径（PENDING_POLICY_PARAM）", "",
             f"- 技术满分 {p['cap']}，▲ 每项扣 {p['important']}，一般每项扣 {p['general']}。",
             f"- 截标日 {p['deadline']}，社保窗口 {'、'.join(report['social_window'])}"
             f"（{'连续全覆盖' if p['social_mode'] == 'continuous' else '任一月'}）。",
             f"- 签约日 {p['start']} 至 {p['end']}，合同金额至少 {p['min_amount']} 元。",
             "", "## 技术偏离与证明索引", "",
             f"累计扣分 {s['raw_deduction']}，封顶后扣 {s['deduction']}，参考得分 {s['technical_score']}。"
             "存在严重问题时须先复核。", "",
             "|条款|类别|响应|必备页码|单项扣分|状态|", "|---|---|---|---|---|---|"]
    labels = dict(met="满足", positive="正偏离", negative="负偏离", missing="未响应")
    for r in report["parameters"]:
        page = r["page"] or ("缺失" if r["proof_required"] else "—")
        kind = "一般" if r["kind"] == "general" else r["kind"]
        lines.append(f"|{r['id']}|{kind}|{labels[r['response']]}|{page}|{r['deduction']}|{r['severity']}|")
    names = dict(parameters="技术", team="人员", cases="业绩", ip="知识产权")
    for section, count in s["eligible_counts"].items():
        lines.extend(["", f"## {names[section]}（可计 {count} 行）", ""])
        for r in report[section]:
            extra = ""
            if section == "team":
                extra = f" · {r['role']} · 互斥组 {r['group']}"
            elif section == "cases":
                extra = f" · {r['date']} · {r['amount']} 元"
            lines.append(f"- 第 {r['row']} 行 {r['id']} · {r['item']}{extra} · {r['severity']}")
    lines.extend(["", "## 复核清单", ""])
    for x in report["issues"]:
        lines.append(f"- **{x['severity']}** {names[x['section']]}第 {x['row']} 行 "
                     f"{x['id']} · {x['code']} · {x['message']}")
    if not report["issues"]:
        lines.append("未发现异常。")
    return "\n".join(lines)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, "JSON 对象键重复")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("JSON 不允许非有限数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演练")
    source.add_argument("--input", type=Path, help="输入 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重问题或冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=Decimal,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = run_audit(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效 {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["summary"]["critical"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
