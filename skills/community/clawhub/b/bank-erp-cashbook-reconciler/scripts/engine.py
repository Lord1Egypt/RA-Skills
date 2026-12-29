#!/usr/bin/env python3
"""多币种银行流水与 ERP 日记账辅助核对。"""
import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多币种银行对账单与 ERP 资金日记账自动勾稽核销、未达账项与汇兑损益审计器"
NOTICE = "仅供辅助对账，非经审计财务报表或最终审计结论，疑点和汇差须人工复核。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = D("0")
AGE = D("30")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(v, places=2):
    if isinstance(v, D):
        require(v.is_finite() and -places <= v.as_tuple().exponent <= 0
                and v.adjusted() < 16, "十进制精度越界")
        v = format(v, "f")
    pattern = r"-?(?:0|[1-9][0-9]{0,15})" + (rf"(?:\.[0-9]{{1,{places}}})?" if places else "")
    require(not isinstance(v, bool) and isinstance(v, (int, str))
            and re.fullmatch(pattern, str(v)),
            f"请输入无多余前导零的普通十进制数，整数最多16位，小数最多{places}位")
    n = D(v)
    # JSON 解析后还要按字段检查小数位，零值仅去掉负号，保留原精度。
    return n.copy_abs() if n.is_zero() else n


def cents(n):
    value = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return value if value else D("0.00")


def token(v, pattern=r"[A-Za-z0-9一-鿿_-]{1,64}"):
    require(isinstance(v, str) and re.fullmatch(pattern, v), "标识或币种格式无效")
    return v


def day(v):
    return date.fromisoformat(token(v, r"[0-9]{4}-[0-9]{2}-[0-9]{2}"))


def validate(data):
    fields(data, "start as_of base statements bank erp", "window_days fx_tolerance")
    start, end = day(data["start"]), day(data["as_of"])
    require(start <= end, "起止日期倒置")
    base = token(data["base"], "[A-Z]{3}")
    window = number(data.get("window_days", 2), 0)
    tolerance = number(data.get("fx_tolerance", "0.05"))
    require(0 <= window <= 30 and tolerance >= 0, "日期窗口或汇差上限越界")
    balances = {}
    require(isinstance(data["statements"], list) and data["statements"], "缺少对账单")
    for s in data["statements"]:
        fields(s, "currency opening closing erp_opening")
        c = token(s["currency"], "[A-Z]{3}")
        require(c not in balances, "币种重复")
        balances[c] = {k: number(s[k]) for k in ("opening", "closing", "erp_opening")}

    seen = set()
    rows = []
    for side in ("bank", "erp"):
        items = data[side]
        require(isinstance(items, list) and len(items) <= 2000, "每侧须为至多2000行的数组")
        previous = start
        for item in items:
            fields(item, "id date currency amount party" + (" ref" if side == "bank" else ""),
                   "rate kind batch" + (" ref" if side == "erp" else ""))
            row = dict(item, side=side)
            for key in ("id", "party", "ref", "batch"):
                if key in row:
                    token(row[key])
            require(row["id"] not in seen, "流水 id 全局重复")
            seen.add(row["id"])
            when = day(row["date"])
            require(previous <= when <= end, "日期越界或未按日升序")
            previous = when
            c = token(row["currency"], "[A-Z]{3}")
            require(c in balances, "缺少对应币种对账单")
            amount = number(row["amount"])
            require(amount != 0, "流水金额不可为零")
            require(c == base or "rate" in row, "外币缺少汇率")
            rate = number(row.get("rate", 1), 8)
            value = cents(amount * rate)
            require(rate > 0 and (c != base or rate == 1) and value != 0, "汇率或折算金额无效")
            kind = row.get("kind", "normal")
            require(kind == "normal" or (side == "bank" and kind == "fee" and amount < 0)
                    or (side == "erp" and kind == "check" and amount < 0)
                    or (side == "erp" and kind == "deposit" and amount > 0), "流水类型或方向无效")
            row.update(amount=amount, value=value, when=when, kind=kind)
            rows.append(row)
    return end, base, window, tolerance, balances, rows


def distance(a, b):
    return abs(D((a["when"] - b["when"]).days))


def total(group, key="amount"):
    return sum((r[key] for r in group), ZERO)


def screen(rows, window, alert):
    refs = defaultdict(list)
    pending = defaultdict(list)
    for r in rows:
        if r["side"] == "bank":
            refs[r["ref"]].append(r["id"])
        key = (r["side"], r["party"], r["currency"], r["kind"])
        opposite = pending[key, -r["amount"]]
        if opposite and distance(opposite[-1], r) <= window:
            p = opposite.pop()
            mirror = p["date"] == r["date"] or (r.get("ref") and r["ref"] == p.get("ref"))
            alert("WARNING", "REVERSAL" if mirror else "ROUND_TRIP", [p["id"], r["id"]])
        else:
            pending[key, r["amount"]].append(r)
    for ref, ids in refs.items():
        if len(ids) > 1:
            alert("CRITICAL", "DUPLICATE_REF", ids)


def match(rows, window, tolerance, alert):
    free = {r["id"]: r for r in rows}
    matches = []
    transfers = defaultdict(D)

    def settle(method, bank, erp):
        b, e = total(bank, "value"), total(erp, "value")
        matches.append(dict(method=method, bank=[r["id"] for r in bank],
                            erp=[r["id"] for r in erp], bank_base=b, erp_base=e,
                            fx_variance=b - e))
        for r in bank + erp:
            del free[r["id"]]
            if method == "FX":
                transfers[r["currency"]] += r["amount"] if r["side"] == "bank" else -r["amount"]

    batches = defaultdict(list)
    for r in rows:
        if "batch" in r:
            batches[r["batch"]].append(r)
    # Explicit batches are indivisible, even when a component has an exact peer.
    for method in ("EXACT", "BATCH", "FX"):
        if method == "BATCH":
            for group in batches.values():
                bank = [r for r in group if r["side"] == "bank"]
                erp = [r for r in group if r["side"] == "erp"]
                keys = {(r["party"], r["currency"], r["amount"] > 0) for r in group}
                if (min(len(bank), len(erp)) == 1 and len(group) >= 3 and len(keys) == 1
                        and distance(min(group, key=lambda r: r["when"]),
                                     max(group, key=lambda r: r["when"])) <= window
                        and total(bank) == total(erp)):
                    settle(method, bank, erp)
                else:
                    alert("CRITICAL", "BATCH_CONFLICT", [r["id"] for r in group])
            continue
        erps = [r for r in free.values() if r["side"] == "erp" and "batch" not in r]
        for b in list(free.values()):
            if b["side"] != "bank" or "batch" in b:
                continue
            candidates = []
            for e in erps:
                if (e["id"] not in free or b["party"] != e["party"]
                        or (b["amount"] > 0) != (e["amount"] > 0)):
                    continue
                same = b["currency"] == e["currency"]
                linked = e.get("ref") == b["ref"]
                gap = abs(b["value"] - e["value"])
                if method == "EXACT":
                    if not same or b["amount"] != e["amount"]:
                        continue
                elif same or gap > tolerance or (gap and not linked):
                    continue
                days = distance(b, e)
                if days <= window:
                    candidates.append((not linked, gap, days, e["id"]))
            if candidates:
                settle(method, [b], [free[min(candidates)[-1]]])
    return matches, list(free.values()), transfers


LABELS = {"fee": "UNRECORDED_BANK_CHARGE", "check": "UNPRESENTED_CHECK",
          "deposit": "DEPOSIT_IN_TRANSIT"}
MESSAGES = {"DUPLICATE_REF": "银行参考号重复", "REVERSAL": "疑似镜像冲销",
            "ROUND_TRIP": "疑似资金回转", "BATCH_CONFLICT": "批次不平或条件不符",
            "ROLL_FORWARD": "银行余额滚动不平", "AGED": "未达超过30天",
            "UNMATCHED": "未达待核", "UNEXPLAINED": "存在未解释净差额"}


def formatted(value):
    if isinstance(value, D):
        return format(cents(value), "f")
    if isinstance(value, list):
        return [formatted(v) for v in value]
    if isinstance(value, dict):
        return {k: formatted(v) for k, v in value.items()}
    return value


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        end, base, window, tolerance, balances, rows = validate(data)
        alerts = []

        def alert(level, code, ids):
            alerts.append(dict(level=level, code=code, targets=ids, message=MESSAGES[code]))

        screen(rows, window, alert)
        matches, remaining, transfers = match(rows, window, tolerance, alert)
        unmatched = []
        adjustments = defaultdict(D)
        for r in remaining:
            age = D((end - r["when"]).days)
            category = LABELS.get(r["kind"], "OTHER_" + r["side"].upper())
            unmatched.append(dict(id=r["id"], side=r["side"], currency=r["currency"],
                                  amount=r["amount"], category=category, age_days=int(age)))
            if r["kind"] in LABELS:
                adjustments[r["currency"]] += r["amount"] if r["side"] == "bank" else -r["amount"]
            if age > AGE:
                alert("CRITICAL", "AGED", [r["id"]])
            else:
                alert("WARNING", "UNMATCHED", [r["id"]])

        statements = []
        for c, s in sorted(balances.items()):
            bank = [r for r in rows if r["currency"] == c and r["side"] == "bank"]
            credits = total(r for r in bank if r["amount"] > 0)
            debits = -total(r for r in bank if r["amount"] < 0)
            expected = s["opening"] + credits - debits
            erp_close = s["erp_opening"] + total(
                r for r in rows if r["currency"] == c and r["side"] == "erp")
            residual = s["closing"] - erp_close - adjustments[c] - transfers[c]
            statements.append(dict(currency=c, **s, credits=credits, debits=debits,
                                   expected_closing=expected, roll_gap=s["closing"] - expected,
                                   erp_closing=erp_close, timing_and_fees=adjustments[c],
                                   fx_transfer=transfers[c], unexplained=residual))
            if expected != s["closing"]:
                alert("CRITICAL", "ROLL_FORWARD", [c])
            if residual:
                alert("CRITICAL", "UNEXPLAINED", [c])
        return formatted(dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, base=base,
                              start=data["start"], as_of=data["as_of"], window_days=int(window),
                              age_limit_days=int(AGE), fx_tolerance=tolerance, statements=statements,
                              matches=matches, fx_variance=total(matches, "fx_variance"),
                              unmatched=unmatched, alerts=alerts))


def build_demo_data():
    def row(uid, amount, when, **extra):
        return dict(id=uid, amount=amount, date="2026-" + when, party="P",
                    currency=extra.pop("currency", "CNY"), **extra)

    return dict(start="2026-01-01", as_of="2026-02-28", base="CNY",
                statements=[dict(currency="CNY", opening=500, closing=568, erp_opening=500),
                            dict(currency="USD", opening=0, closing=10, erp_opening=0)],
                bank=[row("B1", -2, "01-02", ref="F", kind="fee"),
                      row("B2", 100, "02-10", ref="R"),
                      row("B3", -30, "02-12", ref="S", batch="G"),
                      row("B4", 10, "02-14", ref="X", currency="USD", rate="7.002")],
                erp=[row("E1", 100, "02-11"), row("E2", -10, "02-12", batch="G"),
                     row("E3", -20, "02-12", batch="G"), row("E4", 70, "02-14", ref="X"),
                     row("E5", -5, "02-27", kind="check")])


def markdown_ids(ids, separator=","):
    # token() excludes backticks and whitespace, so each span renders literally.
    return separator.join(f"`{uid}`" for uid in ids)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"{r['start']} 至 {r['as_of']}，本位币 {r['base']}。",
             f"{POLICY}，窗口 {r['window_days']} 天，汇差上限 {r['fx_tolerance']}，"
             f"未达超过 {r['age_limit_days']} 天升级。", "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['message']} {markdown_ids(a['targets'], '、')}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 银行余额调节表（原币）", "",
              "|币种|期初|贷入|借出|应结|实结|滚动差|ERP 期初|ERP 期末|未达及费用调整|跨币调整|未解释净差|",
              "|---|" + "---:|" * 11]
    for s in r["statements"]:
        lines.append("|{currency}|{opening}|{credits}|{debits}|{expected_closing}|{closing}|"
                     "{roll_gap}|{erp_opening}|{erp_closing}|{timing_and_fees}|{fx_transfer}|"
                     "{unexplained}|".format(**s))
    lines += ["", "## 勾稽明细", "", f"本位币汇差合计 {r['fx_variance']}（银行减 ERP）。", "",
              "|方式|银行|ERP|银行折算|ERP 折算|汇差|", "|---|---|---|---:|---:|---:|"]
    for m in r["matches"]:
        lines.append(f"|{m['method']}|{markdown_ids(m['bank'])}|{markdown_ids(m['erp'])}|"
                     f"{m['bank_base']}|{m['erp_base']}|{m['fx_variance']}|")
    lines += ["", "## 未达账项", "", "|来源|流水|币种|金额|分类|天数|", "|---|---|---|---:|---|---:|"]
    lines.extend("|{side}|`{id}`|{currency}|{amount}|{category}|{age_days}|".format(**u)
                 for u in r["unmatched"])
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def decimal_literal(raw):
    require("e" not in raw.lower(), "不支持指数形式")
    return number(raw, 8)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_literal,
            parse_constant=decimal_literal, object_pairs_hook=unique)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
