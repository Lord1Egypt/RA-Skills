#!/usr/bin/env python3
"""脱敏资格预审辅助核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "招投标资格预审（有限数量制）量化打分、入围截断线与同分并列合规审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供资格预审辅助核查，所有门槛和规则均为拟议参数，不构成最终审计或法律结论。"
FACTORS = ("finance", "experience", "team", "credit")
ZERO, FULL, MIN_PASS = D("0"), D("100"), D("3")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def number(value, key, low=ZERO, high=FULL, places=2):
    if isinstance(value, bool) or not isinstance(value, (int, D, str)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,2})?", value):
        raise ValueError(f"{key} 数字格式错误")
    n = D(value)
    if not n.is_finite() or not low <= n <= high or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 须在 {low} 至 {high} 之间，最多 {places} 位小数")
    return (n if n else ZERO).quantize(D("0.01") if places else D("1"), rounding=ROUND_HALF_UP)


def factors(obj):
    fields(obj, FACTORS)
    return {k: number(obj[k], k) for k in FACTORS}


def parse_applicant(row, years, grade, limited):
    fields(row, ("id", "license_valid", "audit_years", "grade", "credit_records",
                 "litigation_records", "masked"), ("scores", "reported_total") if limited else ())
    ident = row["id"]
    if not isinstance(ident, str) or not re.fullmatch(r"A[0-9]{1,6}", ident):
        raise ValueError("id 须为 A 加一至六位数字")
    for key in ("license_valid", "masked"):
        if type(row[key]) is not bool:
            raise ValueError(f"{key} 须为布尔值")
    failures = []
    if not row["license_valid"]:
        failures.append("证照无效")
    if number(row["audit_years"], "audit_years", places=0) < years:
        failures.append("审计年限不足")
    if number(row["grade"], "grade", high=D("10"), places=0) < grade:
        failures.append("资质等级不足")
    for key, reason in (("credit_records", "失信记录"), ("litigation_records", "诉讼记录")):
        if number(row[key], key, high=D("999999"), places=0):
            failures.append(reason)
    scores = factors(row["scores"]) if "scores" in row else None
    reported = number(row["reported_total"], "reported_total") if "reported_total" in row else None
    if limited and scores is None and (not failures or reported is not None):
        raise ValueError(f"{ident} 缺少分项 scores")
    return dict(id=ident, failures=failures, masked=row["masked"], scores=scores,
                reported_total=reported, total=None, rank=None)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    if not isinstance(data, dict) or data.get("mode") not in ("pass", "limited"):
        raise ValueError("mode 限 pass 或 limited")
    limited = data["mode"] == "limited"
    required = ("mode", "min_years", "min_grade", "applicants")
    fields(data, required + (("limit", "weights", "tie_break") if limited else ()))
    years = number(data["min_years"], "min_years", places=0)
    grade = number(data["min_grade"], "min_grade", D("1"), D("10"), 0)
    limit = weights = tie = None
    if limited:
        limit = number(data["limit"], "limit", MIN_PASS, D("10000"), 0)
        weights = factors(data["weights"])
        tie = data["tie_break"]
        if tie not in (*FACTORS, "include_all"):
            raise ValueError("tie_break 须为分项名或 include_all")
    rows = data["applicants"]
    if not isinstance(rows, list) or D(len(rows)) > D("10000"):
        raise ValueError("applicants 须为最多一万项的数组")
    people = [parse_applicant(row, years, grade, limited) for row in rows]
    if len({p["id"] for p in people}) != len(people):
        raise ValueError("申请人 id 重复")
    people.sort(key=lambda p: p["id"])
    passed = [p for p in people if not p["failures"]]
    count = D(len(passed))
    alerts = []
    result = dict(policy=POLICY, disclaimer=NOTICE, mode=data["mode"], min_years=years,
                  min_grade=grade, min_pass=MIN_PASS, limit=limit, weights=weights,
                  tie_break=tie, passing=count, retender=count < MIN_PASS, applicants=people,
                  cutoff=None, boundary_ids=[], shortlist=[], alerts=alerts)

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    if result["retender"]:
        alert("RETENDER", "通过不足三家，按拟议规则须重新招标，暂停入围。")
    for p in people:
        if not p["masked"]:
            alert("UNMASKED", f"{p['id']} 未脱敏，需复核偏向风险。")
    if not limited:
        if not result["retender"]:
            result["shortlist"] = [p["id"] for p in passed]
        return result
    weight_sum = sum(weights.values(), ZERO)
    if weight_sum != FULL:
        alert("WEIGHT_SUM", f"权重合计 {weight_sum:f}% 与 100.00% 冲突，停止计分。")
        return result

    for p in passed:
        weighted = sum((weights[k] * p["scores"][k] for k in FACTORS), ZERO)
        p["total"] = (weighted / FULL).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        if p["reported_total"] is not None and p["reported_total"] != p["total"]:
            alert("TOTAL_CONFLICT", f"{p['id']} 填报 {p['reported_total']} 与复算 {p['total']} 冲突。")

    def priority(p):
        return p["total"], ZERO if tie == "include_all" else p["scores"][tie]

    passed.sort(key=priority, reverse=True)
    previous = rank = None
    for i, p in enumerate(passed, 1):
        if priority(p) != previous:
            rank, previous = D(i), priority(p)
        p["rank"] = rank
    if result["retender"]:
        return result
    selected = passed
    if count >= limit:
        n = int(limit)
        edge = passed[n - 1]
        result["cutoff"] = edge["total"]
        result["boundary_ids"] = [p["id"] for p in passed if p["total"] == edge["total"]]
        selected = passed[:n]
        if count > limit and passed[n]["total"] == edge["total"]:
            if tie == "include_all":
                selected = [p for p in passed if p["total"] >= edge["total"]]
                alert("TIE_ALL", "截断线同分全部入围，超过拟议名额。", "WARNING")
            elif priority(passed[n]) == priority(edge):
                alert("TIE_PENDING", "优先分项仍并列，暂停整份名单，须人工复核。")
                return result
            else:
                alert("TIE_RESOLVED", f"按 {tie} 原始分降序解开截断线并列。", "WARNING")
    result["shortlist"] = [p["id"] for p in selected]
    return result


def build_demo_data():
    rows = []
    for ident, exp in (("A01", 90), ("A02", 80), ("A03", 80), ("A04", 80), ("A05", 95)):
        rows.append(dict(id=ident, license_valid=True, audit_years=3, grade=2,
                         credit_records=0, litigation_records=int(ident == "A05"),
                         masked=ident != "A03", scores=dict(finance=85, experience=exp,
                                                          team=88, credit=90)))
    rows[0]["reported_total"] = "88.00"
    return dict(mode="limited", min_years=3, min_grade=2, limit=3, tie_break="include_all",
                weights=dict(finance=25, experience=35, team=25, credit=15), applicants=rows)


def markdown(r):
    def show(v):
        return "—" if v is None else str(v)

    lines = [f"# {TITLE}", "", f"{POLICY}。{NOTICE}", "",
             f"## {'有限数量制' if r['weights'] else '合格制'}",
             f"审计至少 {r['min_years']} 年，等级至少 {r['min_grade']}，有效证照，两类否决记录均须为零。",
             f"通过 {r['passing']} 家，竞争下限 {r['min_pass']} 家。"]
    if r["weights"]:
        lines += ["财务、业绩、团队、信用权重依次为 " + "、".join(f"{w}%" for w in r["weights"].values()),
                  f"名额 {r['limit']}，同分规则 {r['tie_break']}，截断线 {show(r['cutoff'])}，"
                  f"线上同分组 {'、'.join(r['boundary_ids']) or '—'}。"]
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 初审与复算", "", "|编号|初审|脱敏|财务/业绩/团队/信用|填报|复算|名次|",
              "|---|---|---|---|---:|---:|---:|"]
    for p in r["applicants"]:
        scores = "/".join(map(str, p["scores"].values())) if p["scores"] else "—"
        lines.append(f"|{p['id']}|{'、'.join(p['failures']) or '通过'}|{'是' if p['masked'] else '否'}|"
                     f"{scores}|{show(p['reported_total'])}|{show(p['total'])}|{show(p['rank'])}|")
    return "\n".join(lines + ["", "模拟入围名单（有严重风险须复核）：" + ("、".join(r["shortlist"]) or "—")])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_token(token):
    if "e" in token.lower() or len(token) > 14:
        raise ValueError("请使用普通十进制数")
    return D(token)


def invalid_constant(token):
    raise ValueError("禁止非有限数")


def loads(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_int=numeric_token,
                      parse_float=numeric_token, parse_constant=invalid_constant)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件不可读、编码错误、嵌套过深或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=lambda v: format(v, "f"))
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
