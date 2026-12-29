#!/usr/bin/env python3
"""应急避难场所预案辅助校核。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "应急避难场所人均承载容量、防汛/危化疏散路径耗时校核与救援物资储备缺口审计器"
POLICY = "全部定额、阈值及判定规则均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供应急预案辅助预检，不构成正式人防审批、最终审计或现场疏散指令。"
ZERO = D("0")
ITEMS = {"water_l": "饮用水（升）", "rations": "口粮（份）", "blankets": "毛毯（条）",
         "tents": "帐篷（顶）", "toilets": "厕所（座）", "fuel_l": "发电机燃油（升）"}
HAZARDS = {"flood": "防汛", "chemical": "危化"}
NORMS = ("short_m2 long_m2 water_l_day rations_day blankets_each people_per_tent "
         "people_per_toilet fuel_l_hour generator_hours_day")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅含 {names}")


def number(obj, key, *, allow_zero=False, whole=False):
    raw = obj[key]
    if isinstance(raw, bool) or not isinstance(raw, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?", str(raw)):
        raise ValueError(f"{key} 须用普通十进制，整数最多九位，小数最多六位")
    value = D(raw)
    if value < ZERO or (not allow_zero and not value) or (whole and value % D(1)):
        raise ValueError(f"{key} 符号或整数约束不符")
    return value or ZERO


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def rows(data, key, names, seen):
    records = data[key]
    if not isinstance(records, list) or len(records) > 1000 or (key == "routes" and not records):
        raise ValueError(f"{key} 须为最多千条的数组，路线不能为空")
    for row in records:
        fields(row, names)
        code = row["id"]
        if not isinstance(code, str) or not re.fullmatch("[A-Z][A-Z0-9_-]{0,31}", code):
            raise ValueError("id 格式错误")
        if code in seen:
            raise ValueError(f"重复 id {code}")
        seen.add(code)
        yield row


def fixed(value):
    if not value:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def minutes(numerator, denominator):
    return fixed((numerator / denominator).quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def ceiling(total, size=D(1)):
    count, remainder = divmod(total, size)
    return count + D(1) if remainder else count


def calculate(data):
    with localcontext() as ctx:
        # Each input has at most 15 digits. The longest cross product has four factors.
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "as_of days shelter norms routes batches")
    start = day(data["as_of"])
    days = number(data, "days", whole=True)
    last = D(start.toordinal()) + days - D(1)
    if last > D(date.max.toordinal()):
        raise ValueError("保障期超出日期范围")
    end = date.fromordinal(int(last))
    fields(data["norms"], NORMS)
    norms = {k: number(data["norms"], k, whole=k.startswith("people_per_"))
             for k in NORMS.split()}
    if norms["long_m2"] < norms["short_m2"] or norms["generator_hours_day"] > D(24):
        raise ValueError("长期面积定额低于短期或每日发电超过24小时")
    site = data["shelter"]
    fields(site, "term gross_m2 obstacles_m2 lanes_m2 assigned_pop")
    term = site["term"]
    if term not in ("short", "long"):
        raise ValueError("term 限 short 或 long")
    pop = number(site, "assigned_pop", whole=True)
    area = (number(site, "gross_m2") - number(site, "obstacles_m2", allow_zero=True)
            - number(site, "lanes_m2", allow_zero=True))
    if area < ZERO:
        raise ValueError("扣减面积超过总面积")
    norm = norms[term + "_m2"]
    capacity = area // norm
    alerts = []
    seen = set()

    def alert(level, code, target, message):
        alerts.append(dict(level=level, code=code, target=target, message=message))

    if pop > capacity:
        alert("CRITICAL", "OVERLOAD", "shelter", f"超载 {fixed(pop - capacity)} 人")
    routes = []
    for row in rows(data, "routes", "id hazard distance_m speed_m_min width_m flow_per_m_min lead_min", seen):
        if row["hazard"] not in tuple(HAZARDS):
            raise ValueError("hazard 限 flood 或 chemical")
        distance = number(row, "distance_m", allow_zero=True)
        speed = number(row, "speed_m_min")
        flow = number(row, "width_m") * number(row, "flow_per_m_min")
        lead = number(row, "lead_min", allow_zero=True)
        numerator = distance * flow + pop * speed
        denominator = speed * flow
        late = numerator > lead * denominator
        if late:
            alert("CRITICAL", "OVERTIME", row["id"], "清空耗时超过预警提前量")
        routes.append(dict(id=row["id"], hazard=row["hazard"], travel_min=minutes(distance, speed),
                           bottleneck_min=minutes(pop, flow), clearance_min=minutes(numerator, denominator),
                           lead_min=fixed(lead), late=late))

    needs = dict(water_l=pop * days * norms["water_l_day"],
                 rations=ceiling(pop * days * norms["rations_day"]),
                 blankets=ceiling(pop * norms["blankets_each"]),
                 tents=ceiling(pop, norms["people_per_tent"]),
                 toilets=ceiling(pop, norms["people_per_toilet"]),
                 fuel_l=days * norms["fuel_l_hour"] * norms["generator_hours_day"])
    stock = dict.fromkeys(ITEMS, ZERO)
    excluded = dict.fromkeys(ITEMS, ZERO)
    for row in rows(data, "batches", "id item qty expires_on", seen):
        item = row["item"]
        if item not in tuple(ITEMS):
            raise ValueError("未知物资类型")
        qty = number(row, "qty", allow_zero=True, whole=item not in ("water_l", "fuel_l"))
        expiry = day(row["expires_on"])
        if expiry >= end:
            stock[item] += qty
        else:
            excluded[item] += qty
            expired = expiry < start
            reason = "已过期" if expired else "有效期未覆盖保障期"
            alert("WARNING", "EXPIRED" if expired else "EARLY_EXPIRY", row["id"],
                  f"{ITEMS[item]} {fixed(qty)} {reason}，有效至 {expiry}")
    supplies = {}
    for item, need in needs.items():
        gap = max(ZERO, need - stock[item])
        supplies[item] = dict(required=fixed(need), usable=fixed(stock[item]),
                              excluded=fixed(excluded[item]), gap=fixed(gap))
        if gap:
            alert("CRITICAL", "SHORTAGE", item, f"{ITEMS[item]}缺口 {fixed(gap)}")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=str(start), through=str(end),
                days=fixed(days), norms={k: fixed(v) for k, v in norms.items()},
                shelter=dict(term=term, effective_m2=fixed(area), m2_per_person=fixed(norm),
                             effective_capacity=fixed(capacity), assigned_pop=fixed(pop)),
                routes=routes, supplies=supplies, alerts=alerts)


def render_markdown(r):
    s = r["shelter"]
    term = "短期" if s["term"] == "short" else "长期"
    lines = [f"# {TITLE}", "", r["policy"], "", r["disclaimer"], "",
             f"保障期 {r['as_of']} 至 {r['through']}，共 {r['days']} 天。", "",
             "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} `{a['target']}` {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 场所容量", "",
              f"{term}有效面积 {s['effective_m2']} ㎡，定额 {s['m2_per_person']} ㎡/人，"
              f"容量 {s['effective_capacity']} 人，分配 {s['assigned_pop']} 人。",
              "", "## 疏散路径（分钟）", "", "按未舍入总耗时判定，展示最多六位小数。", "",
              "|路线|情景|行程|瓶颈|清空|提前量|判定|", "|---|---|---:|---:|---:|---:|---|"]
    for row in r["routes"]:
        status = "超时" if row["late"] else "未超时"
        lines.append(f"|{row['id']}|{HAZARDS[row['hazard']]}|{row['travel_min']}|"
                     f"{row['bottleneck_min']}|{row['clearance_min']}|{row['lead_min']}|{status}|")
    lines += ["", "## 物资储备", "", "|物资|需求|有效库存|剔除量|缺口|", "|---|---:|---:|---:|---:|"]
    for key, v in r["supplies"].items():
        lines.append(f"|{ITEMS[key]}|{v['required']}|{v['usable']}|{v['excluded']}|{v['gap']}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(as_of="2030-06-01", days=3,
                shelter=dict(term="short", gross_m2=1100, obstacles_m2=80, lanes_m2=40, assigned_pop=500),
                norms=dict(short_m2=2, long_m2=3, water_l_day=3, rations_day=3, blankets_each=1,
                           people_per_tent=5, people_per_toilet=25, fuel_l_hour=4, generator_hours_day=8),
                routes=[dict(id="R1", hazard="flood", distance_m=900, speed_m_min=60,
                             width_m=2, flow_per_m_min=25, lead_min=25),
                        dict(id="R2", hazard="chemical", distance_m=600, speed_m_min=60,
                             width_m=1, flow_per_m_min=25, lead_min=20)],
                batches=[dict(id=f"B{i}", item=k, qty=q, expires_on="2031-01-01")
                         for i, (k, q) in enumerate(zip(ITEMS, (4000, 4500, 500, 100, 20, 96)))]
                        + [dict(id="OLD", item="water_l", qty=500, expires_on="2030-05-31")])


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return result


def numeric_token(token):
    if not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", token):
        raise ValueError("数值格式或范围无效")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=numeric_token,
            parse_int=numeric_token, parse_constant=numeric_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
