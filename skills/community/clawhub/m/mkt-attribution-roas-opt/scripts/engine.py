#!/usr/bin/env python3
"""多触点营销归因、渠道效率审计与预算重分配。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多触点营销归因（首次/末次/线性/时间衰减/U型）、渠道 ROAS/CAC 与预算重分配优化器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，不构成最终审计或投放承诺。预算模拟假设渠道历史回报率保持不变。"
MODELS = {"first": "首次", "last": "末次", "linear": "线性", "decay": "时间衰减", "u": "U型"}
ZERO, ONE = D("0"), D("1")
CENT, UNIT = D("0.01"), D("0.000000000001")
DEFAULTS = dict(roas_floor="1", cac_ceiling="200", half_life_days="7",
                margin="1", shift_cap="0.10", model="linear")


def rounded(value, step=CENT):
    result = value.quantize(step, rounding=ROUND_HALF_UP)
    return result if result else result.copy_abs()


def fixed(value, step=CENT):
    return format(rounded(value, step), "f")


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填项为 {required or '无'}")


def rows(items, limit):
    if not isinstance(items, list) or not 1 <= len(items) <= limit:
        raise ValueError(f"列表长度须在 1 至 {limit} 之间")
    return items


def number(raw, key, places=2):
    if isinstance(raw, bool) or not isinstance(raw, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1," + str(places) + r"})?", str(raw)):
        raise ValueError(f"{key} 最多 12 位整数、{places} 位小数")
    value = D(raw)
    if value < ZERO:
        raise ValueError(f"{key} 不得为负")
    return value.copy_abs()


def identifier(key, seen=None):
    if not isinstance(key, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,39}", key):
        raise ValueError("标识符格式无效")
    if seen is not None:
        if key in seen:
            raise ValueError("标识符重复")
        seen.add(key)
    return key


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间须为 UTC 秒级时间戳")
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("日期或时间无效") from None


def settings(raw):
    fields(raw, "", DEFAULTS)
    p = DEFAULTS | raw
    if p["model"] not in tuple(MODELS):
        raise ValueError("预算模型无效")
    for key in DEFAULTS:
        if key != "model":
            p[key] = number(p[key], key, 6)
    if not p["half_life_days"] or max(p["shift_cap"], p["margin"]) > ONE:
        raise ValueError("半衰期须大于零，毛利率与预算比例须在 0 至 1 之间")
    return p


class DecayWeights(list):
    def __init__(self, times, half_life):
        self.period = half_life * D(86400)
        self.offsets = []
        super().__init__()
        for time in times:
            delta = times[-1] - time
            seconds = D(delta.days * 86400 + delta.seconds)
            whole, remainder = divmod(seconds, self.period)
            self.offsets.append((int(whole), remainder))
            self.append(D(2) ** (-seconds / self.period))

    def rounds_up(self, count, units, lower):
        # 比较 2 × 总单位数 × 前缀权重 与 (2 × 下档单位数 + 1) × 总权重。
        # 从末触往前取整倍半衰期不超过 bits 的项，同余数组乘 2**bits 后系数为整数。
        cutoff = 2 * lower + ONE
        bits = 256
        with localcontext() as ctx:
            while True:
                # 2**bits < 10**(bits/3)，最多 1000 项、单项系数小于 2 × 10**14。
                # 整数组内求和精确，余数幂和跨组求和的绝对误差远小于 1/4。
                ctx.prec = bits // 3 + 40
                groups = {}
                omitted = len(self)
                while omitted:
                    whole, remainder = self.offsets[omitted - 1]
                    if whole > bits:
                        break
                    omitted -= 1
                    coefficient = (2 * units if omitted < count else ZERO) - cutoff
                    groups[remainder] = groups.get(remainder, ZERO) + coefficient * (1 << (bits - whole))

                # 末触系数为负，若各组完全抵消，必已包含前缀项，剩余更早项只能为正。
                if not any(groups.values()):
                    return True
                difference = sum((c * D(2) ** (-r / self.period)
                                  for r, c in groups.items() if c), ZERO)
                # 未计入的每项缩放后权重小于 1。无法确定符号时扩大范围和精度。
                if abs(difference) > omitted * 2 * units + D("0.25"):
                    return difference > ZERO
                bits *= 2


def weights(times, half_life):
    n = len(times)
    ends = [ONE] + [ZERO] * (n - 1)
    position = [ONE] * n
    if n > 2:
        # 首尾各占中间总权重的两倍。
        edge = D(2) * D(n - 2)
        position = [edge] + [ONE] * (n - 2) + [edge]
    decay = DecayWeights(times, half_life)
    return dict(first=ends, last=ends[::-1], linear=[ONE] * n, decay=decay, u=position)


def allocate(parts, revenue):
    total = sum(parts, ZERO)

    def cumulative_round(value, step):
        raw = value * cumulative / total
        if isinstance(parts, DecayWeights):
            lower, remainder = divmod(raw, step)
            # 64 位近似值可能落在中点任一侧，也可能恰好等于中点。
            if abs(remainder - step / 2) < D("1e-40"):
                up = parts.rounds_up(count, value / step, lower)
                return (lower + ONE if up else lower) * step
        return rounded(raw, step)

    cumulative = paid = credited = ZERO
    for count, part in enumerate(parts, 1):
        cumulative += part
        amount = cumulative_round(revenue, CENT)
        credit = cumulative_round(ONE, UNIT)
        yield amount - paid, credit - credited
        paid, credited = amount, credit


def estimated_gain(data, spends, after):
    # 按渠道合并净调拨额，通分累加 (新支出 - 原支出) × 收入 / 原支出。
    numerator, denominator = ZERO, ONE
    with localcontext() as ctx:
        for key, cost in spends.items():
            change = after[key] - cost
            if not change:
                continue
            # 每个支出因子最多增加 12 位整数和 2 位小数，保留全部乘积位数。
            ctx.prec += 14
            numerator = numerator * cost + change * data[key][0] * denominator
            denominator *= cost
        return fixed(numerator / denominator)


def advisor(totals, spends, p):
    paid = sorted(k for k, cost in spends.items() if cost)
    gap = {k: (totals["first"][k][0] - totals["last"][k][0]) / spends[k] for k in paid}
    ranking = [dict(channel=k, first_minus_last=fixed(gap[k], UNIT), assist=gap[k] > ZERO)
               for k in sorted(paid, key=lambda k: -gap[k])]
    data = totals[p["model"]]
    rate = {k: data[k][0] / spends[k] for k in paid}
    order = sorted(paid, key=rate.get)
    # 每个渠道的调入或调出上限均按原始支出计算，不向上突破一分。
    room = {k: (spends[k] * p["shift_cap"] // CENT) * CENT for k in paid}
    after = spends.copy()
    moves = []
    i, j = 0, len(order) - 1
    while i < j:
        low, high = order[i], order[j]
        if rate[low] == rate[high]:
            break
        amount = min(room[low], room[high])
        if amount:
            after[low] -= amount
            after[high] += amount
            room[low] -= amount
            room[high] -= amount
            moves.append(dict(source=low, target=high, amount=fixed(amount)))
        if not room[low]:
            i += 1
        if not room[high]:
            j -= 1
    return dict(ranking=ranking, moves=moves, new_spend={k: fixed(v) for k, v in after.items()},
                estimated_revenue_gain=estimated_gain(data, spends, after))


def metrics(model, key, cost, amount, credit, p, alerts):
    def flag(code, level="CRITICAL"):
        alerts.append(dict(level=level, model=model, channel=key, code=code))

    if not cost:
        flag("ZERO_SPEND", "WARN")
    else:
        if amount < p["roas_floor"] * cost:
            flag("LOW_ROAS")
        if cost > p["cac_ceiling"] * credit:
            flag("HIGH_CAC" if credit else "NO_CREDIT")
    cac = fixed(cost / credit) if credit else None
    return dict(spend=fixed(cost), revenue=fixed(amount), credit=fixed(credit, UNIT),
                roas=fixed(amount / cost, UNIT) if cost else None, cac=cac, cpa=cac,
                payback_ratio=fixed(amount * p["margin"] / cost, UNIT) if cost else None)


def calculate(data):
    with localcontext(Context(prec=64, rounding=ROUND_HALF_UP)):
        return audit(data)


def audit(data):
    fields(data, "channels conversions", ["policy"])
    p = settings(data.get("policy", {}))
    spends = {}
    channel_ids = set()
    for row in rows(data["channels"], 1000):
        fields(row, "id spend")
        spends[identifier(row["id"], channel_ids)] = number(row["spend"], "spend")
    totals = {m: {k: [ZERO, ZERO] for k in spends} for m in MODELS}
    paths, alerts = [], []
    conversion_ids, touch_ids = set(), set()
    revenue = ZERO
    for row in rows(data["conversions"], 10000):
        fields(row, "id at revenue touches")
        cid = identifier(row["id"], conversion_ids)
        end = timestamp(row["at"])
        value = number(row["revenue"], "revenue")
        revenue += value
        touches, times = [], []
        for t in rows(row["touches"], 1000):
            fields(t, "id channel at")
            identifier(t["id"], touch_ids)
            if identifier(t["channel"]) not in spends:
                raise ValueError("未知渠道")
            time = timestamp(t["at"])
            if time > end or (times and time < times[-1]):
                raise ValueError("触点逆序或晚于转化")
            times.append(time)
            touches.append(dict(**t, attribution={}))
        for model, parts in weights(times, p["half_life_days"]).items():
            paid = units = ZERO
            for t, (amount, credit) in zip(touches, allocate(parts, value), strict=True):
                balance = totals[model][t["channel"]]
                balance[0] += amount
                balance[1] += credit
                paid += amount
                units += credit
                t["attribution"][model] = dict(revenue=fixed(amount), credit=fixed(credit, UNIT))
            if paid != value or units != ONE:
                alerts.append(dict(level="CRITICAL", model=model, conversion=cid, code="PATH_MISMATCH"))
        paths.append(dict(id=cid, at=row["at"], revenue=fixed(value), touches=touches))

    models = {}
    for model, data_by_channel in totals.items():
        variance = sum((v[0] for v in data_by_channel.values()), ZERO) - revenue
        delta = sum((v[1] for v in data_by_channel.values()), ZERO) - D(len(paths))
        if variance or delta:
            alerts.append(dict(level="CRITICAL", model=model, code="TOTAL_MISMATCH"))
        channels = {k: metrics(model, k, spends[k], *v, p, alerts)
                    for k, v in data_by_channel.items()}
        models[model] = dict(revenue_variance=fixed(variance), credit_variance=fixed(delta, UNIT),
                             channels=channels)
    cost = sum(spends.values(), ZERO)
    return dict(title=TITLE, policy_tag=POLICY, disclaimer=NOTICE,
                policy={k: format(v, "f") if isinstance(v, D) else v for k, v in p.items()},
                total_revenue=fixed(revenue), total_spend=fixed(cost),
                mer=fixed(revenue / cost, UNIT) if cost else None,
                conversions=paths, models=models, advisor=advisor(totals, spends, p), alerts=alerts)


def build_demo_data():
    return {
        "channels": [{"id": "Reach", "spend": "120"}, {"id": "Search", "spend": "80"},
                     {"id": "Display", "spend": "60"}],
        "policy": {"margin": "0.6"},
        "conversions": [
            {"id": "C1", "at": "2026-04-15T12:00:00Z", "revenue": "360", "touches": [
                {"id": "T1", "channel": "Reach", "at": "2026-04-01T12:00:00Z"},
                {"id": "T2", "channel": "Display", "at": "2026-04-08T12:00:00Z"},
                {"id": "T3", "channel": "Search", "at": "2026-04-15T12:00:00Z"}]},
            {"id": "C2", "at": "2026-04-16T12:00:00Z", "revenue": "240", "touches": [
                {"id": "T4", "channel": "Search", "at": "2026-04-16T10:00:00Z"}]}]}


def render_markdown(r):
    p, a = r["policy"], r["advisor"]
    lines = ["# " + TITLE, "", NOTICE, "", "## 参数与汇总", "", POLICY,
             f"半衰期 {p['half_life_days']} 天，毛利率 {p['margin']}，ROAS 下限 {p['roas_floor']}，"
             f"CAC 上限 {p['cac_ceiling']}，调整上限比例 {p['shift_cap']}。",
             f"总收入 {r['total_revenue']}，总支出 {r['total_spend']}，MER {r['mer'] or '—'}",
             "", "## 风险提示", ""]
    for item in r["alerts"]:
        scope = item.get("channel", item.get("conversion", "汇总"))
        lines.append(f"- {item['level']} {MODELS[item['model']]} {scope} {item['code']}")
    if not r["alerts"]:
        lines.append("无异常")
    for key, model in r["models"].items():
        lines += ["", "## " + MODELS[key], "",
                  f"收入差额 {model['revenue_variance']}，份额差额 {model['credit_variance']}", "",
                  "|渠道|支出|收入|转化份额|ROAS|CPA/CAC|毛利回收比|", "|---|---|---|---|---|---|---|"]
        for channel, values in model["channels"].items():
            cells = [values[k] or "—" for k in ("spend", "revenue", "credit", "roas", "cac", "payback_ratio")]
            lines.append("|" + "|".join([channel] + cells) + "|")
    lines += ["", "## 首次减末次 ROAS 排名", ""]
    for v in a["ranking"]:
        lines.append(f"- {v['channel']} {v['first_minus_last']}" + ("（潜在助攻）" if v["assist"] else ""))
    lines += ["", "## 预算模拟（" + MODELS[p["model"]] + "）", ""]
    for v in a["moves"]:
        lines.append(f"- {v['source']} → {v['target']} {v['amount']}")
    lines += ["", "模拟支出 " + "，".join(f"{k} {v}" for k, v in a["new_spend"].items()),
              "", "预计收入增量 " + a["estimated_revenue_gain"]]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 键重复")
    return obj


def literal(token):
    if "e" in token.lower() or len(token) > 20 or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("仅接受有限普通十进制数")
    return D(token)


def read_input(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                      parse_int=literal, parse_float=literal, parse_constant=literal)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("请选择 --demo 或 --input 文件，格式限 json 或 md")


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
        print(render_markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, indent=2))
        return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0
    except OSError:
        print("输入错误，无法读写文件", file=sys.stderr)
    except (ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"输入错误，{exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
