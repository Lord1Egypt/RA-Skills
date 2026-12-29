#!/usr/bin/env python3
"""商业合同自动续约通知、调价与承诺支出审计。"""
import argparse
import json
import re
import sys
import unicodedata
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "商业合同自动续约通知红线（Opt-Out）、CPI 通胀调价上限与解约日历雷达审计器"
DISCLAIMER = "本辅助工具仅按输入模拟续约风险，不构成最终审计结论或法律意见。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = D("0")
EMERGENCY, URGENT = D("15"), D("45")
WINDOWS = tuple(map(D, ("30", "90", "180", "365")))

# Default_Ignorable_Code_Point 包含部分保留码位，不能仅按字符类别判断。
DEFAULT_IGNORABLE = re.compile(
    "[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f"
    "\u202a-\u202e\u2060-\u206f\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufff8"
    "\U0001bca0-\U0001bca3\U0001d173-\U0001d17a\U000e0000-\U000e0fff]"
)
# Bidi_Control 及已弃用的 U+206A 至 U+206F。
DIRECTION_CONTROLS = re.compile("[\u061c\u200e\u200f\u202a-\u202e\u2066-\u206f]")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def invisible(c):
    return (unicodedata.category(c) == "Cf" or c == "\u2800"
            or DEFAULT_IGNORABLE.fullmatch(c) is not None)


def label(value, key):
    if (not isinstance(value, str) or not 1 <= len(value) <= 80 or value != value.strip()
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError(f"{key} 须为无首尾空白及控制字符的有效文本（1 至 80 字符）")
    if all(c.isspace() or invisible(c) or unicodedata.category(c) in ("Mn", "Me")
           for c in value):
        if key == "owner":
            return None
        raise ValueError(f"{key} 须包含可见字符")
    return value


def review_key(cid):
    # 仅用于提示，合同唯一性仍按原文判定。
    visible = "".join(c for c in cid if not invisible(c))
    return unicodedata.normalize("NFKC", visible).strip().casefold()


def number(value, key, low=ZERO, high=D("999999999999999999"), places=2):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 数值格式无效")
    n = D(raw)
    if not low <= n <= high or (n and n.normalize().as_tuple().exponent < -places):
        raise ValueError(f"{key} 超出范围或精度限制")
    return n if n else ZERO


def token(raw):
    if "e" in raw.lower() or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数和非有限数")
    # 保留原始位数，避免十进制转换隐藏超长小数。
    return number(raw, "JSON", D("-999999999999999999"), places=6)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def escalation(rule):
    fields(rule, "type", "cpi_pct spread_pct cap_pct fixed_pct floor_pct")
    def pct(key):
        return number(rule[key], key, D("-100"), D("1000"), 6)

    if rule["type"] == "cpi":
        fields(rule, "type cpi_pct spread_pct cap_pct")
        rate = min(pct("cpi_pct") + pct("spread_pct"), pct("cap_pct"))
    elif rule["type"] == "fixed":
        fields(rule, "type fixed_pct floor_pct")
        rate = max(pct("fixed_pct"), pct("floor_pct"))
    else:
        raise ValueError("调价类型限 cpi 或 fixed")
    if rate < D("-100"):
        raise ValueError("调价后单价不能为负")
    return rate or ZERO


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return portfolio(data)


def portfolio(data):
    fields(data, "as_of contracts", "high_value")
    today = day(data["as_of"])
    high = number(data.get("high_value", "100000"), "high_value", D("0.01"))
    if not isinstance(data["contracts"], list) or not 1 <= len(data["contracts"]) <= 10000:
        raise ValueError("contracts 须含 1 至 10000 条合同")
    seen = set()
    first_by_key = {}
    rows, alerts = [], []
    totals = {w: {} for w in WINDOWS}

    def alert(level, code, message):
        alerts.append(dict(id=cid, level=level, code=code, message=message))

    for position, item in enumerate(data["contracts"], 1):
        fields(item, "id department renewal_date notice_days unit_price quantity rule",
               "owner invoice_annual")
        cid = label(item["id"], "id")
        if cid in seen:
            raise ValueError("合同 id 重复")
        seen.add(cid)
        first = first_by_key.setdefault(review_key(cid), position)
        if first != position:
            alert("WARN", "SIMILAR_ID", f"第 {position} 条合同标识与第 {first} 条相似，请核对")
        dept = label(item["department"], "department")
        owner = None if item.get("owner") is None else label(item["owner"], "owner")
        renewal = day(item["renewal_date"])
        ahead = D((renewal - today).days)
        if ahead < ZERO:
            raise ValueError("renewal_date 早于 as_of")
        notice = number(item["notice_days"], "notice_days", ZERO, D("3652058"), 0)
        if notice >= D(renewal.toordinal()):
            raise ValueError("通知截止日超出日期范围")
        deadline = renewal - timedelta(days=int(notice))
        remaining = ahead - notice
        if remaining < ZERO:
            alert("CRITICAL", "LOCK_IN", "通知期已过，存在被动续约风险")
        elif remaining <= EMERGENCY:
            alert("CRITICAL", "EMERGENCY", "立即核对退出通知及送达要求")
        elif remaining <= URGENT:
            alert("WARN", "URGENT", "尽快确认续约意向")

        base = number(item["unit_price"], "unit_price", D("0.01"))
        qty = number(item["quantity"], "quantity", D("1"), D("999999999"), 0)
        rate = escalation(item["rule"])
        unit = D(money(base * (D("100") + rate) / D("100")))
        annual = unit * qty
        invoice = excess = None
        if "invoice_annual" in item:
            billed = number(item["invoice_annual"], "invoice_annual")
            invoice = money(billed)
            excess = money(max(ZERO, billed - annual))
            if billed > annual:
                alert("CRITICAL", "OVERCHARGE", f"续约发票超过合同应付年价 {excess} 元")
        if annual >= high and owner is None:
            alert("WARN", "NO_OWNER", "高额续约缺少负责人")
        rows.append(dict(id=cid, department=dept, owner=owner, renewal_date=renewal.isoformat(),
                         notice_deadline=deadline.isoformat(), days_left=int(remaining),
                         rule_type=item["rule"]["type"], rate_pct=format(rate.normalize(), "f"),
                         renewal_unit=money(unit), renewal_annual=money(annual),
                         invoice_annual=invoice, overcharge=excess))
        for window, amounts in totals.items():
            if ahead <= window:
                amounts[dept] = amounts.get(dept, ZERO) + annual

    calendar = [dict(days=int(w), total=money(sum(values.values(), ZERO)),
                     departments={k: money(v) for k, v in sorted(values.items())})
                for w, values in totals.items()]
    return dict(as_of=today.isoformat(), disclaimer=DISCLAIMER,
                policy=dict(status=POLICY, emergency_days=int(EMERGENCY),
                            urgent_days=int(URGENT), high_value=money(high)),
                contracts=rows, alerts=alerts, calendar=calendar)


def demo():
    fixed = dict(type="fixed", fixed_pct=2, floor_pct=3)
    cpi = dict(type="cpi", cpi_pct=4, spread_pct=2, cap_pct=5)
    return dict(as_of="2026-01-01", contracts=[
        dict(id="A", department="平台", renewal_date="2026-01-21", notice_days=30,
             unit_price=1000, quantity=100, rule=cpi, invoice_annual=106000),
        dict(id="B", department="运营", renewal_date="2026-02-10", notice_days=30,
             unit_price=500, quantity=20, rule=fixed, owner="岗乙"),
        dict(id="C", department="平台", renewal_date="2026-03-02", notice_days=30,
             unit_price=200, quantity=10, rule=fixed, owner="岗甲"),
        dict(id="D", department="运营", renewal_date="2026-09-01", notice_days=60,
             unit_price=100, quantity=10, rule=cpi, owner="岗乙", invoice_annual=1050)])


def escape(s):
    escaped = re.sub(r"([!-\/:-@\[-`{-~])", r"\\\1", s)
    return DIRECTION_CONTROLS.sub(lambda m: f"【U+{ord(m[0]):04X}】", escaped)


def markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", DISCLAIMER, "", f"审计日 {report['as_of']}，金额单位为元。",
             f"{POLICY}，紧急 ≤ {p['emergency_days']} 天，预警 ≤ {p['urgent_days']} 天，"
             f"高额年价 ≥ {p['high_value']} 元。", "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {escape(a['id'])} · {a['code']} · {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 通知与调价复核", "",
              "|合同|部门|负责人|续约日|通知截止日|剩余天|公式|调幅|续约单价|应付年价|发票年额|超收|",
              "|---|---|---|---|---|---:|---|---:|---:|---:|---:|---:|"]
    for r in report["contracts"]:
        owner = "未分配" if r["owner"] is None else f"「{escape(r['owner'])}」"
        lines.append(f"|{escape(r['id'])}|{escape(r['department'])}|{owner}|"
                     f"{r['renewal_date']}|{r['notice_deadline']}|{r['days_left']}|{r['rule_type']}|"
                     f"{r['rate_pct']}%|{r['renewal_unit']}|{r['renewal_annual']}|"
                     f"{r['invoice_annual'] or '未提供'}|{r['overcharge'] or '未核验'}|")
    lines += ["", "## 累计续约承诺（含审计日及窗口末日，各窗口不可相加）", ""]
    for c in report["calendar"]:
        lines.append(f"- {c['days']} 天内合计 **{c['total']}**")
        lines.extend(f"  - {escape(k)}　{v}" for k, v in c["departments"].items())
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
