#!/usr/bin/env python3
"""跨境服务费代扣与税款倒算。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨境服务费代扣与税款倒算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助离线测算，不构成最终审计或税务意见，须由专业人员复核。"
CENT = D("0.01")
ZERO = D("0")
ONE = D("1")
HUNDRED = D("100")
STATES = ("eligible", "ineligible")


def token(raw):
    if len(raw) > 64 or "e" in raw or "E" in raw or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", raw):
        raise ValueError("仅接受普通十进制数")
    value = D(raw)
    return value.copy_abs() if value.is_zero() else value


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    n = token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{key} 须为非负有限数")
    if key == "rate_pct":
        if n >= HUNDRED or n.as_tuple().exponent < -6:
            raise ValueError("rate_pct 须小于 100，最多六位小数")
        return n.copy_abs()
    if n > D("999999999999999999.99") or n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 最多十八位整数、两位小数")
    return n.copy_abs().quantize(CENT, rounding=ROUND_HALF_UP)


def identifier(value):
    # 白名单同时排除控制字符、分隔符、代理码位及表格标记。
    if not isinstance(value, str) or not re.fullmatch(
            r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_-]{0,63}", value):
        raise ValueError("标识或类别格式无效")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    date.fromisoformat(value)
    return value


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(items, required, optional=""):
    if not isinstance(items, list) or not 1 <= len(items) <= 1000:
        raise ValueError("税表和付款列表均须有 1 至 1000 条")
    seen = set()
    for item in items:
        fields(item, "id category " + required, optional)
        key = identifier(item["id"])
        if key in seen:
            raise ValueError("列表内 ID 重复")
        seen.add(key)
        identifier(item["category"])
        yield item


def gross_up(net, pct):
    # 在整分上搜索。每增加一分，代扣最多增加一分，故净额不下降且不会跳过目标。
    rate = pct / HUNDRED
    target = net / CENT

    def tax(cents):
        return (cents * rate).quantize(ONE, rounding=ROUND_HALF_UP)

    low = target
    high = ((target + ONE) / (ONE - rate)).quantize(ONE, rounding=ROUND_HALF_UP)
    while low < high:
        mid = (low + high) // D("2")
        if mid - tax(mid) < target:
            low = mid + ONE
        else:
            high = mid
    return low * CENT, tax(low) * CENT


def reconcile(p, schedules):
    paid = day(p["date"])
    net, outlay, withheld = (number(p[k], k) for k in
                             ("promised_net", "reported_outlay", "reported_withheld"))
    if not net or withheld > outlay:
        raise ValueError("承诺净额须为正，申报代扣不得超过支出")
    state = p.get("eligibility", "unknown")
    if state not in STATES + ("unknown",):
        raise ValueError("付款资格状态无效")
    evidence = identifier(p["evidence_id"]) if "evidence_id" in p else None
    result = dict(id=p["id"], category=p["category"], date=paid, eligibility=state,
                  evidence_id=evidence, promised_net=net, reported_outlay=outlay,
                  reported_withheld=withheld, reported_net=outlay - withheld,
                  status="PENDING", calculation=None, alerts=[])

    def alert(level, code, message):
        result["alerts"].append(dict(level=level, code=code, message=message))

    if state == "unknown" or evidence is None:
        alert("WARNING", "MISSING_EVIDENCE", "资格未明确或缺少凭证编号，暂不判定。")
        return result
    matches = [s for s in schedules.get((p["category"], state), [])
               if s["start"] <= paid <= s["end"]]
    if not matches:
        alert("WARNING", "NO_SCHEDULE", "无适用税表，暂不判定。")
        return result
    if len(matches) > 1:
        result["status"] = "CONFLICT"
        alert("CRITICAL", "SCHEDULE_CONFLICT", "多条税表同时适用，暂停倒算。")
        return result
    rule = matches[0]
    rate = rule["rate_pct"]
    gross, tax = gross_up(net, rate)
    calc = dict(schedule_id=rule["id"], start=rule["start"], end=rule["end"],
                rate_pct=format(rate.normalize(), "f"), gross=gross, withheld=tax,
                delivered_net=gross - tax, payer_outlay=net + tax,
                outlay_delta=outlay - gross, withheld_delta=withheld - tax,
                net_delta=result["reported_net"] - net)
    result["calculation"] = calc
    for key, label in (("outlay", "付款支出"), ("withheld", "代扣额"), ("net", "实付净额")):
        delta = calc[key + "_delta"]
        if delta:
            alert("CRITICAL", key.upper() + "_MISMATCH", f"{label}差额 {delta}。")
    result["status"] = "CONFLICT" if result["alerts"] else "MATCH"
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        fields(data, "currency schedules payments")
        currency = data["currency"]
        if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
            raise ValueError("currency 须为三个大写英文字母")
        index = {}
        for s in rows(data["schedules"], "start end eligibility rate_pct"):
            if day(s["start"]) > day(s["end"]) or s["eligibility"] not in STATES:
                raise ValueError("税表日期倒置或资格无效")
            rule = dict(s, rate_pct=number(s["rate_pct"], "rate_pct"))
            index.setdefault((s["category"], s["eligibility"]), []).append(rule)
        payments = [reconcile(p, index) for p in rows(
            data["payments"], "date promised_net reported_outlay reported_withheld",
            "eligibility evidence_id")]
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    currency=currency, payments=payments)


def build_demo_data():
    base = dict(category="咨询", eligibility="eligible")
    rule = dict(base, id="S1", start="2026-01-01", end="2026-12-31", rate_pct="10")
    payment = dict(base, date="2026-06-01", promised_net="900", reported_outlay="1000",
                   reported_withheld="100")
    return dict(currency="USD", schedules=[rule], payments=[
        dict(payment, id="A", evidence_id="E1"),
        dict(payment, id="B"),
        dict(payment, id="C", evidence_id="E2", reported_withheld="99.99")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"税表、资格规则及差额阈值均为{POLICY}。币种 {report['currency']}，差额为申报减应计。"]
    for p in report["payments"]:
        lines.extend(["", f"## {p['id']} · {p['category']} · {p['status']}", "",
                      f"{p['date']}　资格 {p['eligibility']}　凭证 {p['evidence_id'] or '缺失'}",
                      "", f"承诺净额 {p['promised_net']}，申报支出 {p['reported_outlay']}，"
                      f"申报代扣 {p['reported_withheld']}，实付净额 {p['reported_net']}。"])
        c = p["calculation"]
        if c:
            lines.extend(["", f"税表 {c['schedule_id']}（{c['start']} 至 {c['end']}），"
                          f"代扣率 {c['rate_pct']}%，最小含税总额 {c['gross']}。", "",
                          "|项目|应计|差额|", "|---|---:|---:|",
                          f"|付款支出|{c['payer_outlay']}|{c['outlay_delta']}|",
                          f"|代扣税款|{c['withheld']}|{c['withheld_delta']}|",
                          f"|交付净额|{c['delivered_net']}|{c['net_delta']}|"])
        lines.extend(f"\n- **{a['level']}** {a['code']}　{a['message']}" for a in p["alerts"])
    return "\n".join(lines)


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
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, RecursionError, DecimalException, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, default=str))
    critical = any(p["status"] == "CONFLICT" for p in report["payments"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
