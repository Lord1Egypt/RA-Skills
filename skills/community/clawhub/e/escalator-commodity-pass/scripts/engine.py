#!/usr/bin/env python3
"""大宗原料联动调价复核。"""
import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "大宗原料联动调价复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，非最终审计结论，须由专业人员复核合同、定盘与发票。"
ZERO = D("0")
CENT = D("0.01")


def fields(row, names):
    if not isinstance(row, dict) or set(row) != set(names.split()):
        raise ValueError(f"对象字段须恰为 {names}")


def records(data, name, minimum, maximum):
    rows = data[name]
    if not isinstance(rows, list) or not minimum <= len(rows) <= maximum:
        raise ValueError(f"{name} 需要 {minimum} 至 {maximum} 条")
    return rows


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,48}", value):
        raise ValueError("标识符无效")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def number(value, key, *, positive=False, maximum=None, places=8):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -8 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 数字格式无效")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,8})?", raw):
        raise ValueError(f"{key} 数字格式无效")
    n = D(raw)
    if n < ZERO or (positive and not n) or (maximum is not None and n > maximum):
        raise ValueError(f"{key} 超出范围")
    if len(raw.partition(".")[2].rstrip("0")) > places:
        raise ValueError(f"{key} 小数位过多")
    return n if n else ZERO


def numeric_token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("不支持指数或非有限数")
    # 保留原始小数位，避免极小数转成指数形式。非数字字段不能接受数字令牌。
    number(raw, "JSON")
    return D(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def show(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def materials(data):
    items = {}
    weight = ZERO
    for row in records(data, "materials", 1, 10):
        fields(row, "id base_index coefficient")
        key = identifier(row["id"])
        if key in items:
            raise ValueError("原料 ID 重复")
        base = number(row["base_index"], "base_index", positive=True)
        coefficient = number(row["coefficient"], "coefficient", positive=True)
        items[key] = (base, coefficient)
        weight += coefficient
    if weight > 1:
        raise ValueError("原料系数合计超过 1")
    return items


def observations(data, items):
    result = {}
    for row in records(data, "fixings", 0, 10000):
        fields(row, "material period published index")
        key = identifier(row["material"])
        period = row["period"]
        if not isinstance(period, str):
            raise ValueError("参考月无效")
        first = day(period + "-01")
        published = day(row["published"])
        if published.replace(day=1) <= first:
            raise ValueError("月度定盘须在期末之后发布")
        if key not in items or (key, period) in result:
            raise ValueError("原料未知或同月定盘重复")
        result[key, period] = published, number(row["index"], "index", positive=True)
    return result


def basket(items, fixes, period, cutoff, shipped):
    missing = []
    numerator, denominator = ZERO, D(1)
    for key, (base, coefficient) in items.items():
        fixing = fixes.get((key, period))
        if fixing is None:
            missing.append(dict(material=key, reason="NO_FIXING"))
        elif max(cutoff, fixing[0]) > shipped:
            missing.append(dict(material=key, reason="NOT_AVAILABLE",
                                available=max(cutoff, fixing[0]).isoformat()))
        else:
            # 通分后判界，避免循环小数在免调线或半分处提前舍入。
            numerator = numerator * base + (fixing[1] - base) * coefficient * denominator
            denominator *= base
    return missing, numerator, denominator


def calculate(data):
    with localcontext() as ctx:
        # 最多十项，每个输入至多 26 位有效数字，为通分、乘量及分位舍入留余量。
        ctx.prec = 400
        ctx.rounding = ROUND_HALF_UP
        return review(data)


def review(data):
    fields(data, "base_price lag_days deadband cap_up cap_down tolerance materials fixings shipments")
    price = number(data["base_price"], "base_price", positive=True)
    lag = number(data["lag_days"], "lag_days", maximum=D(365), places=0)
    band, up, down = (number(data[k], k, maximum=D(1))
                      for k in ("deadband", "cap_up", "cap_down"))
    tolerance = number(data["tolerance"], "tolerance", places=2)
    items = materials(data)
    fixes = observations(data, items)
    rows, seen = [], set()
    previous = date.min
    total = ZERO
    for row in records(data, "shipments", 1, 10000):
        fields(row, "id date quantity invoiced")
        key = identifier(row["id"])
        shipped = day(row["date"])
        if key in seen or shipped < previous:
            raise ValueError("发运 ID 重复或日期倒序")
        seen.add(key)
        previous = shipped
        qty = number(row["quantity"], "quantity", positive=True)
        billed = number(row["invoiced"], "invoiced", places=2)
        end = shipped.replace(day=1) - timedelta(days=1)
        period = end.isoformat()[:7]
        cutoff = end + timedelta(days=int(lag))
        missing, num, den = basket(items, fixes, period, cutoff, shipped)
        line = dict(id=key, date=shipped.isoformat(), period=period, quantity=show(qty),
                    invoiced=show(billed), missing=missing)
        rows.append(line)
        if missing:
            line.update(level="WARNING", code="MISSING_FIXING")
            continue
        excess = max(ZERO, abs(num) - band * den).copy_sign(num)
        adjusted = min(up * den, max(-down * den, excess))
        expected = money(price * qty * (den + adjusted) / den)
        variance = billed - expected
        total += variance
        conflict = abs(variance) > tolerance
        line.update(level="CRITICAL" if conflict else "OK",
                    code="INVOICE_CONFLICT" if conflict else "MATCH",
                    weighted=show((num / den).quantize(D("0.000000000001"))),
                    adjustment=show((adjusted / den).quantize(D("0.000000000001"))),
                    expected=show(expected), variance=show(variance))
    missing_count = sum(bool(r["missing"]) for r in rows)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, shipments=rows,
                missing_count=missing_count, checked_count=len(rows) - missing_count,
                net_variance=show(total) if missing_count < len(rows) else None)


def markdown_id(value):
    # identifier 已排除反引号和表格分隔符，行内代码可原样保留下划线。
    return f"`{value}`"


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"全部规则及阈值均为{POLICY}。{NOTICE}", "",
             "## 发运复核（系数加权 → 扣除免调幅度 → 双向限幅）", "",
             "|批次|发运日|参考月|数量|加权变动率|调价率|开票额|应付额|差异|状态|缺价原料及原因|",
             "|---|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for row in report["shipments"]:
        reasons = "、".join(markdown_id(m["material"]) + (" 缺定盘" if m["reason"] == "NO_FIXING"
                            else " 可用日 " + m["available"]) for m in row["missing"])
        cells = [markdown_id(row["id"])] + [row.get(k, "—") for k in
                 "date period quantity weighted adjustment invoiced expected variance level".split()]
        lines.append("|" + "|".join(cells + [reasons or "—"]) + "|")
    lines.extend(["", f"已核 {report['checked_count']} 批，缺价 {report['missing_count']} 批。"
                  f"已核净差异（开票减应付，元）为 {report['net_variance'] or '不适用'}。"])
    return "\n".join(lines)


def demo():
    return dict(base_price=100, lag_days=3, deadband="0.02", cap_up="0.08",
                cap_down="0.05", tolerance="0.01",
                materials=[dict(id="M", base_index=100, coefficient="0.6")],
                fixings=[dict(material="M", period="2026-01", published="2026-02-02", index=120)],
                shipments=[dict(id="A", date="2026-02-02", quantity=10, invoiced=1000),
                           dict(id="B", date="2026-02-03", quantity=10, invoiced=1080),
                           dict(id="C", date="2026-02-04", quantity=10, invoiced=1100)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(r["level"] == "CRITICAL" for r in report["shipments"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
