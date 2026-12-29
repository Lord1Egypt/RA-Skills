"""非货币交换入账基础核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "非货币交换入账基础核算"
ZERO = D("0")
CENT = D("0.01")
AMOUNTS = ("book_value", "fair_value", "cash_paid", "direct_costs")
FIELDS = {"id", "basis_mode", *AMOUNTS}
LABELS = {
    "acquired": "换入资产", "surrendered": "换出资产", "cash": "补价",
    "costs": "直接成本付款", "gain": "处置收益", "loss": "处置损失",
}


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,59})(?:\.[0-9]{1,30})?", token):
        raise ValueError("金额须为普通十进制，整数最多 60 位，小数最多 30 位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def amount(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为金额")
    if isinstance(value, D):
        if (not value.is_finite() or value.adjusted() >= 60
                or not -30 <= value.as_tuple().exponent <= 0):
            raise ValueError(f"{key} 金额无效")
        n = value
    else:
        n = decimal_token(str(value))
    if key != "cash_paid" and n < ZERO:
        raise ValueError(f"{key} 不可为负")
    return n or ZERO


def identifier(value, key):
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(ord(c) < 32 or 127 <= ord(c) <= 159
                   or c in "\u2028\u2029" or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError(f"{key} 须为非空文本，不含控制字符或首尾空白")
    return value


def rounded(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP) or ZERO


def money(value):
    return format(rounded(value), ".2f")


def process(row, seen, alerts):
    if not isinstance(row, dict) or set(row) != FIELDS:
        raise ValueError("交换记录字段缺失或多余")
    uid = identifier(row["id"], "id")
    if uid in seen:
        raise ValueError("交换 ID 重复")
    seen.add(uid)
    mode = identifier(row["basis_mode"], "basis_mode")
    book, fair, cash, costs = (amount(row[k], k) for k in AMOUNTS)
    result = dict(id=uid, basis_mode=mode, book_value=money(book), fair_value=money(fair),
                  cash_paid=money(cash), direct_costs=money(costs), selected_amount=None,
                  acquired_basis=None, disposal_gain=None, entries=[], debit_total=None,
                  credit_total=None, difference=None)

    def alert(level, code, message):
        alerts.append(dict(id=uid, level=level, code=code, message=message))

    if mode not in ("carrying", "fair"):
        alert("CRITICAL", "UNKNOWN_MODE", "计量模式未知，暂停核算。")
        return result
    selected = book if mode == "carrying" else fair
    basis = selected + cash + costs
    gain = selected - book
    result.update(selected_amount=money(selected), acquired_basis=money(basis),
                  disposal_gain=money(gain))
    if basis < ZERO:
        alert("CRITICAL", "NEGATIVE_BASIS", "舍入前换入基础为负，暂停分录。")
        return result

    # 正数记借方，负数记贷方。逐项舍入后复核，不自动补差。
    debit = credit = ZERO
    for account, signed in (("acquired", basis), ("surrendered", -book),
                            ("cash", -cash), ("costs", -costs),
                            ("gain" if gain >= ZERO else "loss", -gain)):
        posted = rounded(signed)
        if posted:
            dr, cr = max(posted, ZERO), max(-posted, ZERO)
            debit += dr
            credit += cr
            result["entries"].append(dict(account=account, debit=money(dr), credit=money(cr)))
    result.update(debit_total=money(debit), credit_total=money(credit),
                  difference=money(debit - credit))
    if debit != credit:
        alert("WARNING", "ROUNDING_DIFFERENCE", "分录逐项舍入产生尾差，请复核。")
    return result


def calculate(data):
    if (not isinstance(data, dict) or set(data) != {"exchanges"}
            or not isinstance(data["exchanges"], list) or not data["exchanges"]):
        raise ValueError("根对象须仅含非空 exchanges 数组")
    seen = set()
    alerts = []
    with localcontext() as ctx:
        ctx.prec = 96  # 60 位整数、30 位小数及加法进位
        ctx.rounding = ROUND_HALF_UP
        rows = [process(row, seen, alerts) for row in data["exchanges"]]
    return dict(title=TITLE, policy="拟议 / PENDING_POLICY_PARAM",
                disclaimer="仅为辅助核算工具，不构成最终审计意见。",
                results=rows, alerts=alerts)


def escape(value):
    return re.sub(r"([\\|`*_{}\[\]<>!&~])", r"\\\1", value)


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], f"参数状态为{report['policy']}。金额单位为元。",
             "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- {escape(a['id'])} **{a['level']}** {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    for r in report["results"]:
        lines += ["", f"## {escape(r['id'])}（{escape(r['basis_mode'])}）", "",
                  f"账面 {r['book_value']}，公允 {r['fair_value']}，支付补价（负为收取）"
                  f"{r['cash_paid']}，直接成本 {r['direct_costs']}。"]
        if r["selected_amount"] is not None:
            lines += [f"选用金额 {r['selected_amount']}，换入基础 **{r['acquired_basis']}**，"
                      f"处置损益 {r['disposal_gain']}。"]
        if r["difference"] is None:
            lines.append("未生成分录。")
            continue
        lines += ["", "|项目|借方|贷方|", "|---|---:|---:|"]
        lines.extend(f"|{LABELS[e['account']]}|{e['debit']}|{e['credit']}|" for e in r["entries"])
        lines += [f"|合计|{r['debit_total']}|{r['credit_total']}|", "",
                  f"借贷差额 {r['difference']}。"]
    return "\n".join(lines)


def build_demo_data():
    return {"exchanges": [
        dict(id="A", basis_mode="fair", book_value=8000, fair_value=9200,
             cash_paid=500, direct_costs=80),
        dict(id="B", basis_mode="carrying", book_value=600, fair_value=800,
             cash_paid=-700, direct_costs=20),
    ]}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏示例")
    group.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md"
          else json.dumps(report, ensure_ascii=False, indent=2))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
