#!/usr/bin/env python3
"""按资产编码核对盘点快照并独立复算折旧。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政企固定资产盘点账实核对（盘盈/盘亏/报废年限/直线折旧复算与卡片异常体检器）"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "本工具仅辅助核对，不构成最终审计结论或报废审批依据。"
COMMON = "asset_code location custodian"
BOOK = COMMON + " serial_number original_cost salvage_rate useful_months start_month book_accumulated active approval"
LABELS = {
    "MATCHED": "账实相符", "SURPLUS": "盘盈", "SHORTAGE": "盘亏",
    "LOCATION_DRIFT": "位置偏差", "CUSTODIAN_MISMATCH": "保管岗不符",
    "SERIAL_MISMATCH": "序列号不符", "DUPLICATE_SERIAL": "跨编码重复序列号",
    "DEPRECIATION_DRIFT": "累计折旧偏差", "OVER_LIFE": "超期在用且未获批准",
}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, places=2):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = value if isinstance(value, D) else decimal_token(str(value))
    if not n.is_finite() or n.adjusted() >= 16 or n < 0 or (n and n.as_tuple().exponent < -places):
        raise ValueError(f"{key} 不能为负，最多 {places} 位小数")
    return n if n else D(0)


def month(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", value) or value.startswith("0000"):
        raise ValueError("月份须为 YYYY-MM，年份从 0001 起")
    return D(value[:4]) * D(12) + D(value[5:])


def index(rows, ledger, serials):
    if not isinstance(rows, list):
        raise ValueError("台账和实盘须为数组")
    result = {}
    for row in rows:
        if ledger:
            fields(row, BOOK)
        else:
            fields(row, COMMON, "serial_number")
        for key in COMMON.split() + (["serial_number"] if "serial_number" in row else []):
            value = row[key]
            if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9一-龥_.-]{1,64}", value):
                raise ValueError(f"{key} 须为有效脱敏标识")
        code = row["asset_code"]
        if code in result:
            raise ValueError(f"同表 asset_code 重复 {code}")
        result[code] = row
        if "serial_number" in row:
            serials.setdefault(row["serial_number"], set()).add(code)
    return result


def money(n):
    rounded = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def depreciation(row, as_of, tolerance, flags):
    cost = number(row["original_cost"], "original_cost")
    rate = number(row["salvage_rate"], "salvage_rate", 8)
    life = number(row["useful_months"], "useful_months", 0)
    book = number(row["book_accumulated"], "book_accumulated")
    elapsed = as_of - month(row["start_month"])
    if not cost or not life or rate > 1 or book > cost or elapsed < 0:
        raise ValueError("原值或寿命非正、残值率超过 1、账提超过原值或起始月晚于盘点月")
    if type(row["active"]) is not bool or row["approval"] not in ("NONE", "SCRAP", "EXTENSION"):
        raise ValueError("在用状态或审批类型无效")
    if elapsed > life and row["active"] and row["approval"] == "NONE":
        flags.append("OVER_LIFE")
    base = cost * (D(1) - rate)
    residual = D(money(cost * rate))
    # Round once at the cumulative horizon, preserving the cent-rounded floor.
    accumulated = min(cost - residual, D(money(base * min(elapsed, life) / life)))
    delta = book - accumulated
    if abs(delta) > tolerance:
        flags.append("DEPRECIATION_DRIFT")
    return dict(elapsed_months=format(elapsed, "f"), useful_months=format(life, "f"),
                original_cost=money(cost), residual=money(residual), monthly=money(base / life),
                accumulated=money(accumulated), net_value=money(cost - accumulated),
                book_accumulated=money(book), delta=money(delta))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of ledger physical", "tolerance")
        as_of = month(data["as_of"])
        tolerance = number(data.get("tolerance", 0), "tolerance")
        serials = {}
        ledger = index(data["ledger"], True, serials)
        physical = index(data["physical"], False, serials)
        if not ledger and not physical:
            raise ValueError("台账和实盘不能同时为空")
        duplicates = {s: sorted(ids) for s, ids in sorted(serials.items()) if len(ids) > 1}
        affected = {code for ids in duplicates.values() for code in ids}
        rows = []
        for code in sorted(ledger.keys() | physical.keys()):
            card, scan = ledger.get(code), physical.get(code)
            flags = []
            if not card:
                status = "SURPLUS"
            elif not scan:
                status = "SHORTAGE"
            else:
                for key, flag in (("location", "LOCATION_DRIFT"), ("custodian", "CUSTODIAN_MISMATCH"),
                                  ("serial_number", "SERIAL_MISMATCH")):
                    if key in scan and scan[key] != card[key]:
                        flags.append(flag)
                status = "MISMATCH" if flags else "MATCHED"
            if status in ("SURPLUS", "SHORTAGE"):
                flags.append(status)
            if code in affected:
                flags.append("DUPLICATE_SERIAL")
            calc = depreciation(card, as_of, tolerance, flags) if card else None
            level = "CRITICAL" if status == "SHORTAGE" else "WARNING" if flags else "OK"
            rows.append(dict(asset_code=code, status=status, level=level, flags=flags,
                             ledger=identity(card), physical=identity(scan), depreciation=calc))
        return dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER, as_of=data["as_of"],
                    tolerance=money(tolerance), duplicate_serials=duplicates, assets=rows)


def identity(row):
    if row:
        return {k: row.get(k) for k in ("location", "custodian", "serial_number")}
    return None


def render_markdown(report):
    lines = [f"# {TITLE}", "", DISCLAIMER, "",
             f"盘点月 {report['as_of']}　折旧容差 {report['tolerance']} 元　规则与参数均为{POLICY}",
             "", "## 账实核对", "", "|编码|等级|台账位置/保管岗/序列号|实盘位置/保管岗/序列号|结果与预警|",
             "|---|---|---|---|---|"]
    for row in report["assets"]:
        sides = [" / ".join(v or "—" for v in side.values()) if side else "—"
                 for side in (row["ledger"], row["physical"])]
        labels = (["MATCHED"] if row["status"] == "MATCHED" else []) + row["flags"]
        lines.append("|" + "|".join([row["asset_code"], row["level"], *sides,
                                     "、".join(LABELS[k] for k in labels)]) + "|")
    lines += ["", "## 直线折旧复算（元）", "",
              "|编码|已过月数|寿命月数|原值|残值|标准月提|累计应提|净值|账提累计|账提减应提|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in report["assets"]:
        if row["depreciation"]:
            lines.append("|" + "|".join([row["asset_code"], *row["depreciation"].values()]) + "|")
    for serial, codes in report["duplicate_serials"].items():
        lines.append(f"\n- 重复序列号 {serial} 涉及 {'、'.join(codes)}")
    return "\n".join(lines)


def build_demo_data():
    card = dict(asset_code="A", location="库甲", custodian="岗甲", serial_number="S1",
                original_cost=1200, salvage_rate="0.05", useful_months=12,
                start_month="2025-06", book_accumulated=570, active=True, approval="NONE")
    return dict(as_of="2025-12", ledger=[card, dict(card, asset_code="B", start_month="2024-06",
                serial_number="S2"), dict(card, asset_code="C", serial_number="S2")],
                physical=[dict(identity(card), asset_code="A"),
                          dict(asset_code="B", location="库乙", custodian="岗乙"),
                          dict(asset_code="D", location="库甲", custodian="岗甲")])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,8})?", token):
        raise ValueError("仅支持有限定点数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="盘亏时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_int=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(r["level"] == "CRITICAL" for r in report["assets"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
