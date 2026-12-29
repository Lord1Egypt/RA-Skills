"""商旅间接排放与披露核对。"""
import argparse
import json
import re
import sys
from bisect import bisect_right
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "商旅间接排放与披露核对"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，规则、因子与阈值需专业复核，不构成最终审计意见。"
ZERO = D("0")
CLASSES = {
    "air": {"economy": "经济舱", "business": "商务舱", "first": "头等舱"},
    "rail": {"first": "一等座", "second": "二等座"},
    "road": {"standard": "标准"},
    "hotel": {"standard": "标准"},
}


def number(value, key="数字", *, positive=False, count=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 限整数部分18位、小数12位，禁用科学计数法")
    n = D(token)
    if n < ZERO or (positive and not n) or (count and n != n.to_integral_value()):
        raise ValueError(f"{key} 数值范围或整数要求不符")
    return n or ZERO


def show(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def loads(text):
    def token(raw):
        if "e" in raw.lower():
            raise ValueError("禁用科学计数法")
        return number(raw)
    return json.loads(text, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(row, names):
    if not isinstance(row, dict) or row.keys() != set(names.split()):
        raise ValueError(f"字段必须恰为 {names}")


def clean(value):
    if not isinstance(value, str) or not value.strip() or any(
        ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029" for c in value
    ):
        raise ValueError("文本为空、类型错误或含控制符")
    return value


def day(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", clean(value)):
        raise ValueError("日期须为 YYYY-MM-DD")
    date.fromisoformat(value)
    return value


def mode(row):
    key = clean(row.get("category"))
    if key not in CLASSES:
        raise ValueError("category 无效")
    return key


def identity(row, seen):
    key = clean(row.get("id"))
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key) or key in seen:
        raise ValueError("id 无效或重复")
    seen.add(key)
    category = mode(row)
    label = clean(row.get("class")).strip().lower()
    for code, alias in CLASSES[category].items():
        if label in (code, alias):
            return category, code
    raise ValueError("class 与类别不符")


def unit(category):
    return "room_night" if category == "hotel" else "pkm"


def factor_index(rows, seen):
    groups = {}
    for row in rows:
        fields(row, "id category class start end unit rate")
        key = identity(row, seen)
        if row["unit"] != "kgCO2e/" + unit(key[0]):
            raise ValueError("因子单位不匹配")
        start, end = day(row["start"]), day(row["end"])
        if start > end:
            raise ValueError("因子日期倒置")
        groups.setdefault(key, []).append((start, end, row["id"], number(row["rate"], "rate")))
    index = {}
    for key, items in groups.items():
        items.sort()
        for previous, current in zip(items, items[1:]):
            if previous[1] >= current[0]:
                raise ValueError("同类别同等级因子有效期重叠")
        index[key] = ([item[0] for item in items], items)
    return index


def activity(row, seen):
    if not isinstance(row, dict):
        raise ValueError("活动须为对象")
    category, code = identity(row, seen)
    common = "id date category class "
    if category == "hotel":
        fields(row, common + "rooms nights")
        qty = (number(row["rooms"], "rooms", positive=True, count=True)
               * number(row["nights"], "nights", positive=True, count=True))
        uplift = ZERO
    else:
        fields(row, common + "distance unit passengers uplift_pct")
        if row["unit"] not in ("km", "mi"):
            raise ValueError("距离单位须为 km 或 mi")
        qty = (number(row["distance"], "distance", positive=True)
               * number(row["passengers"], "passengers", positive=True, count=True))
        if row["unit"] == "mi":
            qty *= D("1.609344")
        uplift = number(row["uplift_pct"], "uplift_pct")
        if uplift > D("100") or (category != "air" and uplift):
            raise ValueError("仅航空可上浮，最大 100%")
    return category, code, qty, uplift


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, "activities factors reported tolerance_kg")
    tolerance = number(data["tolerance_kg"], "tolerance_kg")
    for name in ("activities", "factors", "reported"):
        if not isinstance(data[name], list) or len(data[name]) > 10000:
            raise ValueError(f"{name} 须为最多一万条的数组")
    if not data["activities"]:
        raise ValueError("活动不能为空")
    seen = set()
    index = factor_index(data["factors"], seen)
    reported = {}
    for row in data["reported"]:
        fields(row, "category kg")
        category = mode(row)
        if category in reported:
            raise ValueError("重复披露类别")
        reported[category] = number(row["kg"], "kg")
    details, categories, alerts = [], [], []
    known, total, missing = (dict.fromkeys(CLASSES, ZERO) for _ in range(3))
    for row in data["activities"]:
        category, code, qty, uplift = activity(row, seen)
        when = day(row["date"])
        starts, items = index.get((category, code), ([], []))
        pos = bisect_right(starts, when) - 1
        total[category] += qty
        detail = dict(id=row["id"], date=when, category=category, travel_class=code,
                      quantity=show(qty), unit=unit(category), uplift_pct=show(uplift),
                      factor_id=None, rate=None, factor_unit="kgCO2e/" + unit(category),
                      start=None, end=None, kg=None)
        if pos < 0 or items[pos][1] < when:
            missing[category] += qty
            alerts.append(dict(level="WARNING", code="MISSING_FACTOR", category=category,
                               message=f"活动 {row['id']} 缺有效因子，未计排放"))
        else:
            start, end, fid, rate = items[pos]
            kg = qty * (D("1") + uplift / D("100")) * rate
            known[category] += kg
            detail.update(factor_id=fid, rate=show(rate), start=start, end=end, kg=show(kg))
        details.append(detail)

    for key in CLASSES:
        if not total[key] and key not in reported:
            continue
        target = reported.get(key)
        delta = known[key] - target if target is not None else None
        if delta is None:
            status = "UNREPORTED"
            alerts.append(dict(level="CRITICAL", code=status, category=key, message="缺少该类披露"))
        elif delta > tolerance or (not missing[key] and delta < -tolerance):
            status = "MISMATCH"
            alerts.append(dict(level="CRITICAL", code=status, category=key, message="差额超出容差"))
        elif missing[key]:
            status = "INCOMPLETE"
        else:
            status = "OK"
        pct = None
        if total[key]:
            pct = show((missing[key] * D("100") / total[key]).quantize(
                D("0.01"), rounding=ROUND_HALF_UP))
        categories.append(dict(category=key, unit=unit(key), quantity=show(total[key]),
                               missing_quantity=show(missing[key]), missing_pct=pct,
                               known_kg=show(known[key]), reported_kg=show(target) if target is not None else None,
                               delta_kg=show(delta) if delta is not None else None, status=status))
    known_sum, reported_sum = sum(known.values(), ZERO), sum(reported.values(), ZERO)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, tolerance_kg=show(tolerance),
                details=details, categories=categories, known_kg=show(known_sum),
                reported_kg=show(reported_sum),
                delta_kg=None if any(c["reported_kg"] is None for c in categories)
                else show(known_sum - reported_sum), alerts=alerts)


def markdown_cell(key, value):
    if value is None:
        return "—"
    if key in ("id", "factor_id"):
        return f"`{value}`"
    return value


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"规则与阈值均为{POLICY}。分类容差 {r['tolerance_kg']} kgCO2e。",
             f"已核算 {r['known_kg']}，已披露 {r['reported_kg']}，差额 {r['delta_kg'] or '未知'} kgCO2e。",
             "差额为已核算减披露。缺因子时已核算值仅为下限，— 表示未知或不适用。",
             "", "## 风险提示", ""]
    for alert in r["alerts"]:
        message = alert["message"]
        if alert["code"] == "MISSING_FACTOR":
            message = re.sub(r"^活动 (\S+) ", r"活动 `\1` ", message)
        lines.append(f"- **{alert['level']}** {alert['category']} {alert['code']} {message}")
    if not r["alerts"]:
        lines.append("无预警。")
    for title, header, rows in (
        ("分类核对", "类别|单位|活动量|缺因子量|缺失%|已核算kg|披露kg|差额kg|状态", r["categories"]),
        ("活动明细", "编号|日期|类别|等级|活动量|单位|上浮%|因子|系数|因子单位|起日|止日|排放kg", r["details"]),
    ):
        lines.extend(["", "## " + title, "", "|" + header + "|", "|"+ "---|" * len(header.split("|"))])
        for row in rows:
            lines.append("|" + "|".join(markdown_cell(k, v) for k, v in row.items()) + "|")
    return "\n".join(lines)


def demo():
    return dict(tolerance_kg="0.5", activities=[
        dict(id="A", date="2025-03-01", category="air", **{"class": "经济舱"},
             distance=500, unit="km", passengers=2, uplift_pct=8),
        dict(id="B", date="2025-03-02", category="rail", **{"class": "second"},
             distance=120, unit="mi", passengers=1, uplift_pct=0),
        dict(id="C", date="2025-03-01", category="hotel", **{"class": "standard"}, rooms=2, nights=3)],
        factors=[dict(id="F", category="air", **{"class": "economy"}, start="2025-01-01",
                      end="2025-12-31", unit="kgCO2e/pkm", rate="0.1"),
                 dict(id="G", category="hotel", **{"class": "标准"}, start="2025-01-01",
                      end="2025-12-31", unit="kgCO2e/room_night", rate=5)],
        reported=[dict(category="air", kg=100), dict(category="rail", kg=6), dict(category="hotel", kg=30)])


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
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
