#!/usr/bin/env python3
"""按 UTC 交付日审计数据契约。"""

import argparse
import json
import re
import sys
from datetime import date, datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数据契约（Data Contract）新鲜度、行量突变、Schema 破坏与下游业务影响分值审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助审计，结果不构成最终审计结论或实际赔付依据。"
ZERO, HUNDRED = D("0"), D("100")
WEIGHTS = {"T1": D("5"), "T2": D("3"), "T3": D("1")}
DROP, SPIKE, ESCALATE = D("30"), D("200"), D("10")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def array(value, key, size=None):
    if not isinstance(value, list) or (size is not None and len(value) != size):
        raise ValueError(f"{key} 须为数组" + (f"，长度 {size}" if size is not None else ""))
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value):
        raise ValueError("标识符无效")
    return value


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", raw):
        raise ValueError("仅支持普通十进制，整数部分最多 24 位，小数最多 6 位")
    return D(raw)


def number(value, key, places=0, limit=None):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    n = token(str(value))
    if n < ZERO or (limit is not None and n > limit) or n != n.quantize(D(1).scaleb(-places)):
        raise ValueError(f"{key} 超出范围或精度")
    return n.normalize() if n else ZERO


def plain(n):
    return format(n, "f")


def rounded(n):
    value = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return plain(value if value else abs(value))


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间必须为 UTC 秒格式")
    return datetime.fromisoformat(value[:-1])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def audit_contract(row, day, consumers):
    fields(row, "id owner sla_cutoff actual_arrival rows rows_14d breaking_schema null_rows "
           "subscribers passed_29d", "tolerance_pct null_budget_pct")
    key, owner = identifier(row["id"]), identifier(row["owner"])
    cutoff, arrival = timestamp(row["sla_cutoff"]), timestamp(row["actual_arrival"])
    if cutoff.date() != day:
        raise ValueError("sla_cutoff 与交付日不一致")
    if arrival.date() < day:
        raise ValueError("到达时间早于当日批次起点")
    history = array(row["passed_29d"], "passed_29d", 29)
    if any(type(v) is not bool for v in history) or type(row["breaking_schema"]) is not bool:
        raise ValueError("历史履约状态和 Schema 破坏标记须为布尔值")
    baseline = sorted(number(v, "rows_14d") for v in array(row["rows_14d"], "rows_14d", 14))
    median = (baseline[6] + baseline[7]) / D("2")
    rows = number(row["rows"], "rows")
    nulls = number(row["null_rows"], "null_rows", limit=rows)
    tolerance = number(row.get("tolerance_pct", 20), "tolerance_pct", 6, HUNDRED)
    budget = number(row.get("null_budget_pct", 1), "null_budget_pct", 6, HUNDRED)
    subscribers = [identifier(v) for v in array(row["subscribers"], "subscribers")]
    if len(set(subscribers)) != len(subscribers) or not set(subscribers) <= consumers.keys():
        raise ValueError("订阅重复或消费者未登记")

    findings = {}
    if arrival > cutoff:
        findings["LATE"] = "WARNING"
    delta = (rows - median) * HUNDRED
    if not median and rows:
        findings["ZERO_BASE"] = "WARNING"
    elif delta < -DROP * median:
        findings["DROP"] = "CRITICAL"
    elif delta > SPIKE * median:
        findings["SPIKE"] = "CRITICAL"
    elif abs(delta) > tolerance * median:
        findings["VOLUME"] = "WARNING"
    if row["breaking_schema"]:
        findings["BREAKING_SCHEMA"] = "CRITICAL"
    if nulls * HUNDRED > budget * rows:
        findings["NULL_BUDGET"] = "WARNING"

    affected = {cid: consumers[cid] for cid in subscribers} if findings else {}
    weight = sum((WEIGHTS[t] for t in affected.values()), ZERO)
    points = sum((D("3") if v == "CRITICAL" else D("1") for v in findings.values()), ZERO)
    score = points * weight
    severity = "OK"
    if findings:
        severity = "CRITICAL" if "CRITICAL" in findings.values() or score >= ESCALATE else "WARNING"
    passed = sum((D("1") for v in history if v), ZERO) + (ZERO if findings else D("1"))
    result = dict(id=key, owner=owner, sla_cutoff=row["sla_cutoff"], actual_arrival=row["actual_arrival"],
                  rows=plain(rows), median_14d=plain(median), tolerance_pct=plain(tolerance),
                  change_pct=rounded(delta / median) if median else None,
                  null_rows=plain(nulls), null_pct=rounded(nulls * HUNDRED / rows) if rows else None,
                  null_budget_pct=plain(budget), findings=findings, affected=affected,
                  impact_score=plain(score), severity=severity)
    return result, passed, score


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "delivery_date contracts consumers", "slo_floor_pct credit_per_point")
        day = delivery_date(data["delivery_date"])
        floor = number(data.get("slo_floor_pct", 95), "slo_floor_pct", 6, HUNDRED)
        rate = number(data.get("credit_per_point", 10), "credit_per_point", 2)
        consumers = {}
        for item in array(data["consumers"], "consumers"):
            fields(item, "id tier")
            cid, tier = identifier(item["id"]), identifier(item["tier"])
            if cid in consumers or tier not in WEIGHTS:
                raise ValueError("消费者重复或分层无效")
            consumers[cid] = tier
        results, teams, seen = [], {}, set()
        total = ZERO
        for row in array(data["contracts"], "contracts"):
            result, passed, score = audit_contract(row, day, consumers)
            if result["id"] in seen:
                raise ValueError("契约 ID 重复")
            seen.add(result["id"])
            credit = score * rate
            result["credit"] = rounded(credit)
            total += credit
            results.append(result)
            team = teams.setdefault(result["owner"], dict(passed=ZERO, checks=ZERO))
            team["passed"] += passed
            team["checks"] += D("30")
        if not results:
            raise ValueError("contracts 不能为空")
        cards = []
        for owner, team in teams.items():
            numerator = team["passed"] * HUNDRED
            checks = team["checks"]
            cards.append(dict(owner=owner, passed=plain(team["passed"]), checks=plain(checks),
                              attainment_pct=rounded(numerator / checks),
                              below_slo=numerator < floor * checks))
        status = max((r["severity"] for r in results), key=("OK", "WARNING", "CRITICAL").index)
        if status == "OK" and any(card["below_slo"] for card in cards):
            status = "WARNING"
        return dict(policy=POLICY, disclaimer=NOTICE, delivery_date=day.isoformat(),
                    slo_floor_pct=plain(floor), credit_per_point=rounded(rate),
                    contracts=results, teams=cards, total_credit=rounded(total), status=status)


def delivery_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("delivery_date 格式无效")
    return date.fromisoformat(value)


def build_demo_data():
    consumers = [dict(id=k, tier=t) for k, t in
                 (("Executive_BI", "T2"), ("Billing", "T1"), ("Fraud_ML", "T1"), ("External_API", "T3"))]
    base = dict(owner="core", sla_cutoff="2026-05-01T08:00:00Z", actual_arrival="2026-05-01T07:59:00Z",
                rows=100, rows_14d=[100] * 14, null_rows=1, breaking_schema=False,
                passed_29d=[True] * 29)
    return dict(delivery_date="2026-05-01", consumers=consumers, contracts=[
        dict(base, id="catalog", subscribers=["Executive_BI"]),
        dict(base, id="events", rows=75, subscribers=["External_API"]),
        dict(base, id="ledger", owner="finance", rows=60, actual_arrival="2026-05-01T08:10:00Z",
             breaking_schema=True, null_rows=3, subscribers=["Billing", "Fraud_ML"],
             passed_29d=[False] + [True] * 28)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["policy"], r["disclaimer"], "",
             f"交付日 {r['delivery_date']} · **{r['status']}** · 每分 {r['credit_per_point']} 元"
             f" · 总抵扣 {r['total_credit']} 元", "", "## 契约与下游影响", ""]
    labels = dict(LATE="迟到", DROP="行量骤降", SPIKE="行量激增", ZERO_BASE="零基线增长",
                  VOLUME="行量超带", BREAKING_SCHEMA="破坏性变更", NULL_BUDGET="空值超限")
    for c in r["contracts"]:
        issues = "、".join(f"{labels[k]}({v})" for k, v in c["findings"].items())
        affected = "、".join(f"{k}({v})" for k, v in c["affected"].items())
        lines += [f"### {c['id']} / {c['owner']} · {c['severity']}", "",
                  f"- 截止 {c['sla_cutoff']}，到达 {c['actual_arrival']}",
                  f"- 当前 {c['rows']} 行，14 日中位数 {c['median_14d']}，容差 ±{c['tolerance_pct']}%，"
                  f"变化率 (%) {c['change_pct'] or '不可算'}",
                  f"- 空值行 {c['null_rows']}，占比 (%) {c['null_pct'] or '不可算'}，预算 {c['null_budget_pct']}%",
                  f"- 异常 {issues or '无'}，受影响订阅 {affected or '无'}",
                  f"- 影响 {c['impact_score']} 分，抵扣 {c['credit']} 元", ""]
    lines += [f"## 团队近 30 日履约（下限 {r['slo_floor_pct']}%）", "",
              "|团队|达标次数|总次数|达标率|状态|", "|---|---:|---:|---:|---|"]
    for t in r["teams"]:
        lines.append(f"|{t['owner']}|{t['passed']}|{t['checks']}|{t['attainment_pct']}%|"
                     f"{'WARNING' if t['below_slo'] else 'OK'}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
