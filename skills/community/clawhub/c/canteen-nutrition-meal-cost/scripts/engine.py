#!/usr/bin/env python3
"""按人份核算一周带量食谱。"""
import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "学校/企事业食堂营养配餐宏微营养素达标率、带量食谱热能占比与人均餐标成本审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTE = "仅供配餐运营辅助核查，不构成最终审计结论或临床膳食建议。"
ZERO, H = D(0), D(100)
MACRO = ("protein_g", "fat_g", "carb_g")
MICRO = ("calcium_mg", "iron_mg", "zinc_mg", "vitamin_a_ug", "vitamin_c_mg")
LIMITS = ("sodium_mg", "added_sugar_g")
NUTRIENTS = ("kcal",) + MACRO + MICRO + LIMITS
DEFAULTS = dict(protein_pct=[12, 15], fat_pct=[25, 30], carb_pct=[55, 65],
                energy_min_pct=90, quality_min_pct=50, foods_min=25,
                cost_pct=[60, 85], waste_max_pct=10)
BANDS = ("protein_pct", "fat_pct", "carb_pct", "cost_pct")
# 补齐旧版 Unicode 数据库未收录的 Cf，再单列连接符、变体选择符及空白占位符。
INVISIBLE_LABEL_CHARS = re.compile(
    "[\u0890\u0891\U00013439-\U0001343f"
    "\u034f\u180b-\u180d\u180f\ufe00-\ufe0f\U000e0100-\U000e01ef"
    "\u115f\u1160\u2800\u3164\uffa0]"
)


def fields(row, keys, optional=()):
    if not isinstance(row, dict) or not set(keys) <= row.keys() <= set(keys).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(keys))


def number(value, key, maximum=D("1000000000000000"), positive=False, integer=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(key + " 数字类型错误")
    if isinstance(value, D):
        if not value.is_finite() or not -8 <= value.as_tuple().exponent <= 0:
            raise ValueError(key + " 数值无效")
        value = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,8})?", str(value)):
        raise ValueError(key + " 须为普通十进制数")
    n = D(value)
    if not ZERO <= n <= maximum or (positive and not n) or (integer and n != n.to_integral_value()):
        raise ValueError(key + " 数值越界或计数非整数")
    return n or ZERO


def label(s):
    if (type(s) is not str or not 1 <= len(s) <= 80 or s != s.strip()
            or INVISIBLE_LABEL_CHARS.search(s)
            or any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in s)):
        raise ValueError("名称或标识无效")
    return s


def rows(items):
    if not isinstance(items, list) or not items:
        raise ValueError("须提供非空数组")
    return items


def labels(items):
    if not isinstance(items, list):
        raise ValueError("过敏原须为数组")
    result = {label(s) for s in items}
    if len(result) != len(items):
        raise ValueError("过敏原重复")
    return result


def unique(seen, value):
    key = label(value)
    if key in seen:
        raise ValueError("标识重复")
    seen.add(key)
    return key


def policy(options):
    fields(options, (), DEFAULTS)
    p = {}
    for key, value in (DEFAULTS | options).items():
        if key in BANDS:
            if not isinstance(value, list) or len(value) != 2:
                raise ValueError(key + " 须为上下限")
            low, high = [number(x, key, H) for x in value]
            if low > high:
                raise ValueError(key + " 区间倒置")
            p[key] = [low, high]
        elif key == "foods_min":
            p[key] = number(value, key, positive=True, integer=True)
        else:
            p[key] = number(value, key, H, positive=key == "energy_min_pct")
    if not sum(p[k][0] for k in BANDS[:3]) <= H <= sum(p[k][1] for k in BANDS[:3]):
        raise ValueError("三项供能范围无法合计为百分之百")
    return p


def catalog(items):
    foods, seen = {}, set()
    for f in rows(items):
        fields(f, ("id", "source", "yield_pct", "price_kg", "per100", "allergens"))
        key = unique(seen, f["id"])
        if f["source"] not in ("animal", "soy", "other"):
            raise ValueError("来源无效")
        fields(f["per100"], NUTRIENTS)
        n = {k: number(f["per100"][k], k, H if k.endswith("_g") else D(100000))
             for k in NUTRIENTS}
        if (sum(n[k] for k in MACRO) > H or n["added_sugar_g"] > n["carb_g"]
                or n["kcal"] > 900 or bool(n["kcal"]) != any(n[k] for k in MACRO)):
            raise ValueError("每百克营养数据冲突")
        foods[key] = (number(f["yield_pct"], "yield_pct", H, True),
                      number(f["price_kg"], "price_kg"), f["source"] != "other",
                      n, labels(f["allergens"]))
    return foods


def blank():
    return dict.fromkeys(NUTRIENTS + ("quality_g",), ZERO)


def meal(row, foods, used, alert, p):
    fields(row, ("id", "fee", "waste_g", "labels", "items"))
    fee = number(row["fee"], "fee", positive=True)
    waste = number(row["waste_g"], "waste_g")
    declared = labels(row["labels"])
    seen, required = set(), set()
    cost = weight = ZERO
    totals = blank()
    for item in rows(row["items"]):
        fields(item, ("food", "gross_g"))
        key = unique(seen, item["food"])
        if key not in foods:
            raise ValueError("未知食材")
        used.add(key)
        y, price, quality, n, allergens = foods[key]
        required.update(allergens)
        gross = number(item["gross_g"], "gross_g", positive=True)
        edible = gross * y / H
        weight += edible
        cost += gross * price / D(1000)
        for k in NUTRIENTS:
            totals[k] += edible * n[k] / H
        if quality:
            totals["quality_g"] += edible * n["protein_g"] / H
    if waste > weight:
        raise ValueError("盘余超过可食量")
    missing = sorted(required - declared)
    scope = row["id"]
    low, high = p["cost_pct"]
    if cost * H < low * fee:
        alert(scope, "UNDERSPEND", "食材成本率偏低", True)
    if cost * H > high * fee:
        alert(scope, "OVER_BUDGET", "食材成本率超标", True)
    if missing:
        alert(scope, "ALLERGEN", "过敏原漏标", True)
    if waste * H > weight * p["waste_max_pct"]:
        alert(scope, "WASTE", "盘余率偏高")
    return totals, dict(id=scope, edible_g=weight, waste_g=waste, net_g=weight-waste,
                        waste_pct=waste*H/weight, waste_cost=cost*waste/weight,
                        fee=fee, cost=cost, cost_pct=cost*H/fee, missing=missing)


def nutrition(t, count, scope, targets, p, alert):
    # 用总量交叉相乘判界，周均和百分比只在展示时做除法。
    result = {k: v / count for k, v in t.items()}
    energy = t["kcal"]
    for k in ("kcal",) + MICRO:
        base = targets[k] * count
        result[k + "_attainment_pct"] = t[k] * H / base
        if k == "kcal":
            if energy * H < base * p["energy_min_pct"]:
                alert(scope, "LOW_ENERGY", "供能不足", True)
        elif t[k] < base:
            alert(scope, "LOW_" + k.upper(), k + " 未达目标")
    for k, band, factor in zip(MACRO, BANDS, (D(4), D(9), D(4))):
        part = t[k] * factor * H
        result[band] = part / energy if energy else None
        low, high = p[band]
        if energy and not low * energy <= part <= high * energy:
            critical = k == "fat_g" and part > high * energy
            alert(scope, "HIGH_FAT" if critical else band.upper(), k + " 供能比越界", critical)
    protein = t["protein_g"]
    result["quality_pct"] = t["quality_g"] * H / protein if protein else None
    if not protein or t["quality_g"] * H < protein * p["quality_min_pct"]:
        alert(scope, "QUALITY", "优质蛋白占比不足或无蛋白")
    for k in LIMITS:
        if t[k] > targets[k] * count:
            alert(scope, "HIGH_" + k.upper(), k + " 超限", True)
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, ("age_group", "targets", "foods", "days"), ("policy",))
    age = label(data["age_group"])
    p = policy(data.get("policy", {}))
    keys = ("kcal",) + MICRO + LIMITS
    fields(data["targets"], keys)
    targets = {k: number(data["targets"][k], k, positive=k not in LIMITS) for k in keys}
    foods = catalog(data["foods"])
    alerts, days = [], []
    used, ids = set(), set()
    week = blank()
    last = ZERO

    def alert(scope, code, message, critical=False):
        alerts.append(dict(scope=scope, code=code, message=message,
                           level="CRITICAL" if critical else "WARNING"))

    for day in rows(data["days"]):
        fields(day, ("day", "meals"))
        index = number(day["day"], "day", D(7), True, True)
        if index <= last:
            raise ValueError("供餐日须严格递增")
        last = index
        daily, meals = blank(), []
        for row in rows(day["meals"]):
            fields(row, ("id",), ("fee", "waste_g", "labels", "items"))
            unique(ids, row["id"])
            values, detail = meal(row, foods, used, alert, p)
            meals.append(detail)
            for k in daily:
                daily[k] += values[k]
                week[k] += values[k]
        stats = nutrition(daily, D(1), f"第{int(index)}日", targets, p, alert)
        days.append(dict(day=int(index), meals=meals, nutrition=stats))
    average = nutrition(week, D(len(days)), "周均", targets, p, alert)
    if D(len(used)) < p["foods_min"]:
        alert("全周", "DIVERSITY", "食材种类不足")
    return dict(title=TITLE, disclaimer=NOTE, policy_status=POLICY, age_group=age,
                targets=targets, policy=p, days=days, weekly_average=average,
                distinct_foods=len(used), alerts=alerts)


def build_demo_data():
    targets = dict(zip(("kcal",) + MICRO + LIMITS, (650, 300, 5, 4, 250, 30, 700, 10)))
    foods = []
    for name, source, y, price, allergens, nutrients in [
        ("米", "other", 100, 6, [], [350, 7, 1, 78, 10, 1, 1, 0, 0, 5, 0]),
        ("豆腐", "soy", 100, 10, ["大豆"], [85, 9, 4, 3, 160, 2, 1, 0, 0, 20, 0]),
        ("青菜", "other", 80, 8, [], [20, 2, 0, 3, 100, 1, 1, 150, 25, 50, 0]),
        ("油", "other", 100, 20, [], [900, 0, 100, 0, 0, 0, 0, 0, 0, 0, 0]),
        ("调味汁", "other", 100, 12, [], [200, 0, 0, 50, 0, 0, 0, 0, 0, 4000, 45])
    ]:
        foods.append(dict(id=name, source=source, yield_pct=y, price_kg=price,
                          allergens=allergens, per100=dict(zip(NUTRIENTS, nutrients))))
    days = []
    for i, weights in enumerate([(110, 100, 200, 13, 10), (50, 50, 100, 20, 25)], 1):
        items = [dict(food=f["id"], gross_g=w) for f, w in zip(foods, weights)]
        lunch = dict(id=f"午餐{i}", fee=5, labels=["大豆"] if i == 1 else [],
                     waste_g=10 if i == 1 else 40, items=items)
        days.append(dict(day=i, meals=[lunch]))
    return dict(age_group="学龄组午餐示例", targets=targets, foods=foods, days=days)


def display(n):
    if n is None:
        return "—"
    if not isinstance(n, D):
        return str(n)
    with localcontext() as ctx:
        ctx.prec = 128
        rounded = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
        return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def json_value(value, exact=False):
    if isinstance(value, dict):
        return {k: json_value(v, exact or k in ("policy", "targets", "cost", "fee",
                                               "edible_g", "net_g", "waste_g"))
                for k, v in value.items()}
    if isinstance(value, list):
        return [json_value(v, exact) for v in value]
    if isinstance(value, D):
        if exact:
            raw = format(value, "f")
            return raw.rstrip("0").rstrip(".") if "." in raw else raw
        return display(value)
    return value


def escape(s):
    return re.sub(r"([\\|*_\x60<>\[\]&~])", r"\\\1", s)


def markdown_scope(scope):
    # 保留带引号的显示形式给原本含不换行空格的标识，避免与普通空格混淆。
    if "\u00a0" in scope or scope.startswith('"'):
        scope = json.dumps(scope, ensure_ascii=False).replace("\u00a0", r"\u00a0")
    text = escape(scope)
    # GFM 拆列早于行内转义，即使成对的反斜杠也会吞掉紧随的分隔符。
    if text.endswith("\\\\"):
        text = text[:-2] + "&#92;"
    return re.sub(r" {2,}", lambda m: "&#160;" * len(m[0]), text)


def missing_cell(names):
    if len(names) == 1 and not any(c in names[0] for c in '、"\\'):
        return escape(names[0])
    return "、".join(escape(json.dumps(name, ensure_ascii=False)) for name in names)


def render_markdown(r):
    lines = ["# " + TITLE, "", NOTE, "", f"年龄组 {escape(r['age_group'])}。全部目标和阈值均为{POLICY}。",
             "", "## 每人每餐核对（克、元）", "",
             "|日|餐次|可食|盘余|净量|盘余%|估损|餐费|成本|成本%|漏标|",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for d in r["days"]:
        for m in d["meals"]:
            values = [d["day"], markdown_scope(m["id"])] + [m[k] for k in (
                "edible_g", "waste_g", "net_g", "waste_pct", "waste_cost", "fee", "cost", "cost_pct")]
            lines.append("|" + "|".join(map(display, values)) + "|" + missing_cell(m["missing"]) + "|")
    lines += ["", f"## 每人供应量与达标率（全周 {r['distinct_foods']} 种食材）", ""]
    columns = [d["nutrition"] for d in r["days"]] + [r["weekly_average"]]
    lines += ["|指标|目标或上限|" + "".join(f"第{d['day']}日|" for d in r["days"]) + "周均|",
              "|---|---|" + "---|" * len(columns)]
    names = dict(zip(NUTRIENTS, "能量 蛋白质 脂肪 碳水 钙 铁 锌 维A 维C 钠 添加糖".split()))
    names.update(quality_g="优质蛋白", quality_pct="优质蛋白占比", protein_pct="蛋白质供能",
                 fat_pct="脂肪供能", carb_pct="碳水供能")
    for k in columns[0]:
        base = k.removesuffix("_attainment_pct")
        unit = "%" if k.endswith("_pct") else " " + k.split("_")[-1]
        title = names[base] + ("达标率" if k != base else "") + unit
        target = display(r["targets"].get(k))
        if k in BANDS:
            target = "–".join(map(display, r["policy"][k]))
        lines.append(f"|{title}|{target}|" + "|".join(display(c[k]) for c in columns) + "|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {markdown_scope(a['scope'])} {a['code']} {a['message']}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 重复字段")
    return obj


def token(raw):
    if "e" in raw.lower() or len(raw) > 26:
        raise ValueError("禁止指数或超长数字")
    return number(raw, "JSON")


def parse(text):
    return json.loads(text, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true")
    src.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(render_markdown(report) if args.format == "md" else
              json.dumps(json_value(report), ensure_ascii=False, indent=2))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())

