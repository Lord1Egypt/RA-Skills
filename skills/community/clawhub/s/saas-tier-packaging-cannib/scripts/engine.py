#!/usr/bin/env python3
"""SaaS 套餐迁移与收入压力测试。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "SaaS 套餐分级定价（Good-Better-Best）、功能打包与老客降级蚕食（Cannibalization）模拟器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为定价模拟辅助工具，不构成最终审计结论或实际业绩预测。"
NAMES = ("Good", "Better", "Best")
ZERO, YEAR, PCT = D("0"), D("12"), D("100")
LABELS = {
    "DOWNGRADE_LEAKAGE": "降级损失占原 ARR 超限",
    "NEGATIVE_ARR": "净 ARR 变化为负",
    "CAP_MARGIN": "满额毛利率低于底线",
    "TIER_MARGIN": "迁入组合毛利率低于底线",
    "POWER_USER": "用量成本导致单户毛利率低于底线",
    "ACCOUNT_MARGIN": "席位成本已使单户毛利率低于底线",
    "NO_FIT": "无套餐覆盖需求",
    "PRICE_SHOCK": "最低可用月费超过支付意愿",
}


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅支持有限定点数")
    return D(token)


def num(value, key, places=0, positive=False, maximum=D("999999999999")):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = literal(value) if isinstance(value, str) else D(value)
    if key == "usage" and n.is_zero():
        places = 6  # 仅用量允许以定点零表示整数零。
    if (not n.is_finite() or not ZERO <= n <= maximum or (positive and not n)
            or n.as_tuple().exponent < -places):
        raise ValueError(f"{key} 范围或精度无效")
    return n if n else ZERO


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def identifier(value):
    if (not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", value)
            or value.lower() in {"nan", "infinity", "inf"}):
        raise ValueError("标识符无效")
    return value


def features(items):
    if not isinstance(items, list):
        raise ValueError("功能须为数组")
    result = {identifier(item) for item in items}
    if len(result) != len(items):
        raise ValueError("功能重复")
    return result


def parse_tiers(rows):
    if not isinstance(rows, list) or len(rows) != len(NAMES):
        raise ValueError("须提供三档套餐")
    tiers = []
    for name, row in zip(NAMES, rows):
        fields(row, "name price seats usage features")
        if row["name"] != name:
            raise ValueError("套餐须依次为 Good、Better、Best")
        tier = dict(name=name, price=num(row["price"], "price", 2, True),
                    seats=num(row["seats"], "seats", positive=True),
                    usage=num(row["usage"], "usage"), features=features(row["features"]))
        if tiers:
            prev = tiers[-1]
            if (tier["price"] <= prev["price"] or tier["seats"] < prev["seats"]
                    or tier["usage"] < prev["usage"] or not tier["features"] >= prev["features"]):
                raise ValueError("套餐价格须递增，容量与功能须逐档覆盖")
        tiers.append(tier)
    return tiers


def fixed(n, places=2):
    rounded = n.quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, "f")


def margin(price, cost):
    return fixed((price - cost) * PCT / price, 6) if price else None


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return simulate(data)


def simulate(data):
    fields(data, "tiers cohorts seat_cost usage_cost", "margin_floor_pct leakage_limit_pct")
    tiers = parse_tiers(data["tiers"])
    seat_cost = num(data["seat_cost"], "seat_cost", 6)
    usage_cost = num(data["usage_cost"], "usage_cost", 6)
    floor = num(data.get("margin_floor_pct", 60), "margin_floor_pct", 6, maximum=PCT)
    limit = num(data.get("leakage_limit_pct", 10), "leakage_limit_pct", 6, maximum=PCT)
    if not isinstance(data["cohorts"], list) or not data["cohorts"]:
        raise ValueError("cohorts 须为非空数组")
    alerts, migrations, checks = [], [], []
    seen = set()
    totals = {name: [ZERO, ZERO] for name in NAMES}
    before = after = lift = upsell = loss = churn = no_fit = accounts = retained = ZERO

    def alert(code, scope, target, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, scope=scope, target=target, message=LABELS[code]))

    def below(price, cost):
        return (price - cost) * PCT < floor * price

    for row in data["cohorts"]:
        fields(row, "id accounts current_tier current_price seats usage requires wtp", "grandfather")
        cid = identifier(row["id"])
        if cid in seen:
            raise ValueError("客群 id 重复")
        seen.add(cid)
        current = row["current_tier"]
        preserve = row.get("grandfather", False)
        if current not in NAMES or type(preserve) is not bool:
            raise ValueError("原档位或保留标记无效")
        count = num(row["accounts"], "accounts", positive=True)
        old = num(row["current_price"], "current_price", 2, True)
        seats = num(row["seats"], "seats", positive=True)
        usage = num(row["usage"], "usage")
        needs = features(row["requires"])
        wtp = num(row["wtp"], "wtp", 2)
        accounts += count
        before += old * count * YEAR
        candidate = next((t for t in tiers if seats <= t["seats"] and usage <= t["usage"]
                          and needs <= t["features"]), None)
        target, price, gates = None, ZERO, []
        if preserve:
            status, target, price = "GRANDFATHERED", "Legacy", old
        elif candidate is None:
            status = "NO_FIT_CHURN"
            no_fit += old * count * YEAR
            alert("NO_FIT", "cohort", cid, "WARNING")
        elif candidate["price"] > wtp:
            status = "PRICE_SHOCK_CHURN"
            churn += old * count * YEAR
            alert("PRICE_SHOCK", "cohort", cid, "WARNING")
        else:
            target, price = candidate["name"], candidate["price"]
            delta = (price - old) * count * YEAR
            base = tiers[NAMES.index(current)]
            if seats > base["seats"]:
                gates.append("seats")
            if usage > base["usage"]:
                gates.append("usage")
            if not needs <= base["features"]:
                gates.append("features")
            if delta > ZERO:
                status = "UPGRADE"
                if gates:
                    upsell += delta
                else:
                    lift += delta
            elif delta < ZERO:
                status = "DOWNGRADE"
                loss -= delta
            else:
                status = "UNCHANGED"

        base_cost = seats * seat_cost
        cost = base_cost + usage * usage_cost if price else ZERO
        if price:
            retained += count
            after += price * count * YEAR
            if not preserve:
                totals[target][0] += count
                totals[target][1] += cost * count
            if below(price, cost):
                alert("ACCOUNT_MARGIN" if below(price, base_cost) else "POWER_USER", "cohort", cid)
        migrations.append(dict(id=cid, accounts=fixed(count, 0), current_tier=current,
                               status=status, target=target, gates=gates, old_price=fixed(old),
                               new_price=fixed(price), monthly_cost=fixed(cost, 6),
                               margin_pct=margin(price, cost), arr_delta=fixed((price-old)*count*YEAR)))

    for tier in tiers:
        name, price = tier["name"], tier["price"]
        count, cost = totals[name]
        cap_cost = tier["seats"] * seat_cost + tier["usage"] * usage_cost
        if below(price, cap_cost):
            alert("CAP_MARGIN", "tier", name)
        if count and below(price * count, cost):
            alert("TIER_MARGIN", "tier", name)
        checks.append(dict(name=name, accounts=fixed(count, 0), cap_cost=fixed(cap_cost, 6),
                           cap_margin_pct=margin(price, cap_cost), actual_margin_pct=margin(price*count, cost)))

    if loss * PCT > before * limit:
        alert("DOWNGRADE_LEAKAGE", "portfolio", "ARR")
    if after < before:
        alert("NEGATIVE_ARR", "portfolio", "ARR")
    waterfall = dict(before_arr=fixed(before), price_lift=fixed(lift), gate_upsell=fixed(upsell),
                     downgrade_loss=fixed(loss), elasticity_churn=fixed(churn), no_fit_churn=fixed(no_fit),
                     net_change=fixed(after-before), after_arr=fixed(after),
                     leakage_pct=fixed(loss*PCT/before, 6), accounts_before=fixed(accounts, 0),
                     accounts_after=fixed(retained, 0), arpu_before=fixed(before/YEAR/accounts),
                     arpu_after=fixed(after/YEAR/retained) if retained else None)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, margin_floor_pct=fixed(floor, 6),
                leakage_limit_pct=fixed(limit, 6), net_change_floor="0", waterfall=waterfall,
                migrations=migrations, tier_checks=checks, alerts=alerts)


def build_demo_data():
    def group(cid, count, old, usage, needs, wtp, keep=False):
        return dict(id=cid, accounts=count, current_tier="Better", current_price=old,
                    seats=3, usage=usage, requires=needs, wtp=wtp, grandfather=keep)

    return dict(seat_cost=2, usage_cost="0.1", tiers=[
        dict(name="Good", price=50, seats=5, usage=100, features=["export"]),
        dict(name="Better", price=120, seats=10, usage=250, features=["export", "sync"]),
        dict(name="Best", price=200, seats=20, usage=1000, features=["export", "sync", "audit"])],
        cohorts=[group("Light", 40, 100, 60, ["export"], 100),
                 group("Core", 20, 100, 150, ["sync"], 120),
                 group("Heavy", 5, 120, 900, ["audit"], 220),
                 group("Sensitive", 5, 100, 120, [], 110),
                 group("Locked", 10, 100, 100, [], 90, True)])


def render_markdown(r):
    w = r["waterfall"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"{POLICY}：降级损失率上限 {r['leakage_limit_pct']}%，净增底线 0 元，毛利底线 {r['margin_floor_pct']}%。",
             "", "## ARR 瀑布（元）", "",
             f"原值 {w['before_arr']} + 提价 {w['price_lift']} + 门槛增收 {w['gate_upsell']} "
             f"− 降级 {w['downgrade_loss']} − 价格流失 {w['elasticity_churn']} "
             f"− 无匹配流失 {w['no_fit_churn']} = {w['after_arr']}。",
             f"净变化 {w['net_change']} 元，降级损失率 {w['leakage_pct']}%。",
             f"户数 {w['accounts_before']} → {w['accounts_after']}，月 ARPU（元）"
             f" {w['arpu_before']} → {w['arpu_after'] or '—'}。", "", "## 客群迁移", "",
             "|客群|户数|原档|状态|新档|门槛|原月费|新月费|单户月成本|毛利率%|ARR 变化|",
             "|---|---:|---|---|---|---|---:|---:|---:|---:|---:|"]
    for m in r["migrations"]:
        lines.append("|" + "|".join((m["id"], m["accounts"], m["current_tier"], m["status"],
                     m["target"] or "—", ",".join(m["gates"]) or "—", m["old_price"], m["new_price"],
                     m["monthly_cost"], m["margin_pct"] or "—", m["arr_delta"])) + "|")
    lines += ["", "## 套餐毛利", "", "|档位|户数|满额月成本|满额毛利率%|实际毛利率%|", "|---|---:|---:|---:|---:|"]
    for t in r["tier_checks"]:
        lines.append(f"|{t['name']}|{t['accounts']}|{t['cap_cost']}|{t['cap_margin_pct']}|{t['actual_margin_pct'] or '—'}|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}（{a['scope']} / {a['target']}）{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                              parse_int=literal, parse_float=literal, parse_constant=literal)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
