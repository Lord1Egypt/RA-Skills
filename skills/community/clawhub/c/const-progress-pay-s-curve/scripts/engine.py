#!/usr/bin/env python3
"""逐月核对累计计量、净签证、质保金及计划偏差。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "工程项目进度款（IPC）S 曲线、预付款扣回、质保金留存与现金流支付核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅供复核，不构成最终审计结论或付款指令。到期可释放额不代表实际到账。"
CENT = D("0.01")
ZERO = D("0.00")
FULL = D("100")
AMOUNTS = "work variations materials planned prior certified claim"
RATES = "start_pct finish_pct retention_pct cap_pct gap_pct"


def money(value):
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return rounded or ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段须恰为 {names}")


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅接受普通十进制数，整数最多16位，小数最多6位")
    return D(token)


def number(obj, key):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    n = literal(value) if isinstance(value, str) else D(value)
    rate = key.endswith("_pct")
    limit = FULL if rate else D("1000000000000000")
    if (not n.is_finite() or not ZERO <= n <= limit
            or n.as_tuple().exponent < (-6 if rate else -2)):
        raise ValueError(f"{key} 越界或精度超限")
    return (n or ZERO) if rate else money(n)


def day(obj, key):
    s = obj[key]
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        raise ValueError(f"{key} 应为 YYYY-MM-DD")
    return date.fromisoformat(s)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, f"adjusted_price advance {RATES} first_release second_release ipcs")
    price = number(data, "adjusted_price")
    advance = number(data, "advance")
    rates = {key: number(data, key) for key in RATES.split()}
    start = price * rates["start_pct"] / FULL
    finish = price * rates["finish_pct"] / FULL
    first = day(data, "first_release")
    second = day(data, "second_release")
    if not price or advance > price or start >= finish or first >= second:
        raise ValueError("请核对正合同价、预付上限、扣回窗口和两次释放日顺序")
    ipcs = data["ipcs"]
    if not isinstance(ipcs, list) or not ipcs:
        raise ValueError("ipcs 须为非空数组")
    cap = money(price * rates["cap_pct"] / FULL)
    rows, alerts, seen = [], [], set()
    previous = None
    running = None

    for item in ipcs:
        fields(item, f"id date {AMOUNTS}")
        uid = item["id"]
        if (not isinstance(uid, str) or not re.fullmatch(r"IPC-[0-9]{1,8}", uid)
                or uid in seen):
            raise ValueError("IPC 编号格式错误或重复")
        seen.add(uid)
        when = day(item, "date")
        row = {key: number(item, key) for key in AMOUNTS.split()}
        earned = row["work"] + row["variations"]
        gross = earned + row["materials"]
        if row["planned"] > price:
            raise ValueError(f"{uid} 累计计划超过调整合同价")
        if previous:
            if item["date"][:7] <= previous["date"][:7]:
                raise ValueError("IPC 月份须严格递增")
            if (gross < previous["gross"] or any(row[k] < previous[k]
                    for k in ("work", "variations", "planned", "prior"))):
                raise ValueError(f"{uid} 累计数据倒退")
        # 用未舍入的金额边界插值，避免完成率显示精度改变扣回额。
        span = finish - start
        progress = min(span, max(ZERO, earned - start))
        recovered = money(advance * progress / span)
        withheld = min(cap, money(gross * rates["retention_pct"] / FULL))
        half = money(withheld / D("2"))
        released = withheld if when >= second else half if when >= first else ZERO
        held = withheld - released
        due = gross - recovered - held - row["prior"]
        delta = row["claim"] - due
        gap = gross - row["planned"]
        if running is None:
            running = row["prior"]
        expected_prior = running
        running += row["certified"]
        recorded = row["prior"] + row["certified"]

        def flag(code, message, level="CRITICAL"):
            alerts.append(dict(id=uid, level=level, code=code, message=message))

        if row["prior"] != expected_prior:
            flag("PRIOR_CONFLICT", "前期累计净签证与连续台账不符")
        if max(gross, running, recorded) > price:
            flag("CONTRACT_LIMIT", "累计计量或累计净签证超过调整合同价")
        if due < ZERO:
            flag("NEGATIVE_DUE", "本期应付为负，需复核抵扣或追偿")
        if abs(delta) > CENT:
            flag("CLAIM_CONFLICT", "申报与应付差额绝对值超过一分")
        if abs(row["certified"] - due) > CENT:
            flag("CERTIFIED_CONFLICT", "净签证与应付差额绝对值超过一分")
        if abs(gap) * FULL > price * rates["gap_pct"]:
            if gap > ZERO:
                flag("FRONT_LOADING", "累计计量超前，复核前置计费", "WARNING")
            else:
                flag("SLIPPAGE", "累计计量滞后，关注现金流缺口", "WARNING")
        row.update(id=uid, date=item["date"], gross=gross,
                   completion_pct=money(earned * FULL / price), recovered=recovered,
                   withheld=withheld, first_half=half, second_half=withheld-half,
                   releasable=released, held=held, due=due, claim_delta=delta,
                   expected_prior=expected_prior, ledger_total=running,
                   recorded_total=recorded, gap=gap, gap_pct=money(gap * FULL / price))
        rows.append(row)
        previous = row
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, adjusted_price=price,
                advance=advance, **rates, tolerance=CENT, cap=cap,
                first_release=first.isoformat(), second_release=second.isoformat(),
                rows=rows, alerts=alerts)


def build_demo_data():
    return dict(adjusted_price=1000000, advance=100000, start_pct=30, finish_pct=80,
                retention_pct=5, cap_pct=3, gap_pct=5, first_release="2027-01-01",
                second_release="2028-01-01", ipcs=[
                    dict(id="IPC-01", date="2026-09-30", work=200000, variations=0,
                         materials=10000, planned=210000, prior=0, certified=199500, claim=199500),
                    dict(id="IPC-02", date="2026-10-31", work=480000, variations=20000,
                         materials=20000, planned=600000, prior=199500, certified=254500, claim=254500),
                    dict(id="IPC-03", date="2026-11-30", work=980000, variations=30000,
                         materials=0, planned=900000, prior=454000, certified=426000, claim=426100)])


def fixed(value):
    return format(value, "f")


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 核验参数（{POLICY}）", "",
             f"调整合同价 {r['adjusted_price']} 元，预付款 {r['advance']} 元，"
             f"扣回窗口 {r['start_pct']}% 至 {r['finish_pct']}%，差额容差 {CENT} 元。",
             "", f"留存率 {r['retention_pct']}%，上限 {r['cap_pct']}%（{r['cap']} 元），"
             f"S 曲线偏差阈值 {r['gap_pct']}%。",
             "", f"DLP 首半释放日 {r['first_release']}，余款释放日 {r['second_release']}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['id']} {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")

    def table(title, labels, keys):
        columns = keys.split()
        lines.extend(["", f"## {title}（金额单位为元）", "",
                      "|编号|日期|" + labels + "|", "|---|---|" + "---:|" * len(columns)])
        for row in r["rows"]:
            cells = "|".join(fixed(row[k]) for k in columns)
            lines.append(f"|{row['id']}|{row['date']}|{cells}|")

    table("累计计量与 S 曲线", "工程|变更|现场材料|完成率%|计划|实际毛额|偏差|占合同价%",
          "work variations materials completion_pct planned gross gap gap_pct")
    table("累计扣回与质保金", "扣回|计提|首半|余款|到期可释放|仍留存",
          "recovered withheld first_half second_half releasable held")
    table("净支付核对", "前期报数|前期台账|本期应付|申报|申报差|净签证|报表累计|台账累计",
          "prior expected_prior due claim claim_delta certified recorded_total ledger_total")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=literal, parse_float=literal,
                      parse_constant=literal, object_pairs_hook=unique)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, RecursionError, DecimalException, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=fixed, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(
        a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
