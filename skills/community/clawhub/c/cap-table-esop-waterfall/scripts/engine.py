"""单轮融资、转股与退出分配模拟。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import product
from pathlib import Path

TITLE = "创业公司股权稀释、ESOP 期权池、SAFE/可转债转股与清算优先权瀑布模拟器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助财务模拟，不构成法律或投资建议，不能替代最终审计。"
Z, ONE, H = D(0), D(1), D(100)
UNIT = D("0.0001")
CENT = D("0.01")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段错误，必需 {required}，可选 {optional or '无'}")


def number(v, key, places=2, signed=False, positive=False):
    require(not isinstance(v, bool) and isinstance(v, (D, int, str))
            and re.fullmatch(r"-?[0-9]{1,16}(?:[.][0-9]{1,4})?", str(v)),
            f"{key} 需要普通十进制数")
    n = D(v)
    # 仅整数字段兼容 -0.0 等零值写法。金额必须先按原始小数位数校验。
    if places == 0 and n.is_zero():
        n = Z
    require(n.is_finite() and n.as_tuple().exponent >= -places and abs(n) <= D("1e15")
            and (signed or n >= Z) and (not positive or n > Z), f"{key} 范围或精度错误")
    return n or Z


def fixed(n, step=CENT):
    value = n.quantize(step, rounding=ROUND_HALF_UP)
    return format(abs(value) if not value else value, "f")


def price(n):
    return fixed(n, D("1e-32")).rstrip("0").rstrip(".")


def split_units(total, weights):
    """整单位最大余数法。以余数原值比较，避免循环小数影响并列。"""
    base = sum(weights.values(), Z)
    if not base:
        require(not total, "分配权重为空")
        return dict.fromkeys(weights, Z)
    raw = {k: total * w for k, w in weights.items()}
    result = {k: v // base for k, v in raw.items()}
    left = total - sum(result.values(), Z)
    for k in sorted(raw, key=lambda i: (-(raw[i] % base), i)):
        if not left:
            break
        result[k] += ONE
        left -= ONE
    return result


def percentages(weights):
    return {k: fixed(v * UNIT, UNIT) for k, v in split_units(H / UNIT, weights).items()}


def waterfall(value, issued, prefs):
    # 每个优先股持有人独立选择。全程按分结算。
    ids = sorted(prefs)
    tiers = sorted({p["rank"] for p in prefs.values()})
    choices = [k for k in ids if not prefs[k]["participating"] or "limit" in prefs[k]]

    def settle(converted):
        remaining = value * H
        first = dict.fromkeys(issued, Z)
        residual = first.copy()
        active = {k: w for k, w in issued.items() if k not in prefs or k in converted}
        limits = {}
        for tier in tiers:
            group = {k: prefs[k]["claim"] for k in ids
                     if prefs[k]["rank"] == tier and k not in converted}
            paid = min(remaining, sum(group.values(), Z))
            first.update(split_units(paid, group))
            remaining -= paid
            for k in group:
                if prefs[k]["participating"]:
                    active[k] = issued[k]
                    if "limit" in prefs[k]:
                        limits[k] = prefs[k]["limit"] - first[k]
        while remaining:
            base = sum(active.values(), Z)
            capped = [k for k in active if k in limits and
                      remaining * active[k] >= limits[k] * base]
            if not capped:
                residual.update(split_units(remaining, active))
                break
            for k in capped:
                residual[k] = limits[k]
                remaining -= limits[k]
                del active[k]
        totals = {k: first[k] + residual[k] for k in issued}
        require(sum(totals.values(), Z) == value * H, "清算不平衡")
        return totals, first, residual

    cache = {}

    def payouts(state):
        if state not in cache:
            cache[state] = settle(state)[0]
        return cache[state]

    states = (frozenset(k for k, bit in zip(choices, bits) if bit)
              for bits in product((False, True), repeat=len(choices)))
    for state in sorted(states, key=len):
        amounts = payouts(state)
        if all(amounts[k] >= payouts(state ^ {k})[k] for k in choices):
            totals, first, rest = settle(state)
            rows = []
            for k in issued:
                mode = "common" if k not in prefs else "converted" if k in state else "preferred"
                rows.append(dict(id=k, mode=mode, preference=fixed(first[k] / H),
                                 residual=fixed(rest[k] / H), total=fixed(totals[k] / H)))
            return dict(exit=fixed(value), distributed=fixed(sum(totals.values(), Z) / H),
                        payouts=rows)
    return None


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 112
        ctx.rounding = ROUND_HALF_UP
        return simulate(data)


def simulate(data):
    fields(data, "holders pool round exits", "instruments authorized_shares declared_pct")
    for key, low, high in (("holders", 1, 100), ("instruments", 0, 50), ("exits", 1, 30)):
        items = data.get(key, [])
        require(isinstance(items, list) and low <= len(items) <= high, f"{key} 数组长度错误")
    exits = [number(x, "exits") for x in data["exits"]]
    require(all(a < b for a, b in zip(exits, exits[1:])), "退出金额必须严格递增")
    alerts = []
    report = dict(policy=POLICY, disclaimer=NOTICE, alerts=alerts)
    shares, votes, prefs, kinds = {}, {}, {}, {"ESOP": "pool"}
    founders = Z

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    def register(row, kind):
        k = row["id"]
        require(isinstance(k, str) and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,31}", k)
                and k not in kinds, "标识无效、重复或保留")
        kinds[k] = kind
        votes[k] = number(row.get("votes", 1), "votes", 0)
        return k

    def preference(k, row, amount):
        fields(row, "rank multiple participating", "cap_multiple")
        multiple = number(row["multiple"], "multiple", 4, positive=True)
        require(type(row["participating"]) is bool, "participating 必须是布尔值")
        p = dict(rank=number(row["rank"], "rank", 0, positive=True),
                 participating=row["participating"],
                 claim=(amount * multiple * H).quantize(ONE, rounding=ROUND_HALF_UP))
        require(p["claim"] > Z, "优先额不足一分")
        if "cap_multiple" in row:
            cap = number(row["cap_multiple"], "cap_multiple", 4)
            require(p["participating"] and cap >= multiple, "参与上限冲突")
            p["limit"] = (amount * cap * H).quantize(ONE, rounding=ROUND_HALF_UP)
        prefs[k] = p

    for row in data["holders"]:
        fields(row, "id kind shares", "votes investment preference")
        kind = row["kind"]
        require(kind in ("founder", "common", "preferred"), "股种无效")
        k = register(row, kind)
        shares[k] = number(row["shares"], "shares", 0, signed=True)
        require(shares[k] != Z, "持股不可为零")
        if shares[k] < Z:
            alert("NEGATIVE_SHARES", f"{k} 持股为负")
        if kind == "preferred":
            fields(row, "id kind shares investment preference", "votes")
            preference(k, row["preference"], number(row["investment"], "investment", positive=True))
        else:
            fields(row, "id kind shares", "votes")
            if kind == "founder":
                founders += shares[k]
    require("founder" in kinds.values(), "需要创始人")
    pool = data["pool"]
    fields(pool, "shares timing target_pct")
    reserve = number(pool["shares"], "pool.shares", 0, signed=True)
    if reserve < Z:
        alert("NEGATIVE_SHARES", "池股数为负")
    target = number(pool["target_pct"], "target_pct", 4)
    if target >= H:
        alert("POOL_CONFLICT", "池目标达到或超过百分之百")
    require(pool["timing"] in ("pre", "post"), "timing 无效")
    deal = data["round"]
    fields(deal, "id pre_money investment preference", "votes")
    investor = register(deal, "preferred")
    valuation = number(deal["pre_money"], "pre_money", positive=True)
    cash = number(deal["investment"], "investment", positive=True)
    preference(investor, deal["preference"], cash)
    require(len(prefs) <= 8, "优先股最多八笔")
    instruments = []
    for row in data.get("instruments", []):
        fields(row, "id kind principal", "interest cap discount_pct votes")
        require(row["kind"] in ("SAFE", "note") and
                ("interest" not in row or row["kind"] == "note"), "转股工具类型错误")
        k = register(row, row["kind"])
        amount = number(row["principal"], "principal", positive=True) + number(row.get("interest", 0), "interest")
        require("cap" in row or "discount_pct" in row, "缺少转股条件")
        cap = number(row["cap"], "cap", positive=True) if "cap" in row else None
        discount = number(row.get("discount_pct", 0), "discount_pct", 4)
        require(discount < H, "折扣必须小于百分之百")
        instruments.append((k, amount, cap, valuation * (H - discount) / H))
    authorized = number(data["authorized_shares"], "authorized_shares", 0, positive=True) if "authorized_shares" in data else None
    declared = {}
    if "declared_pct" in data:
        mapping = data["declared_pct"]
        require(isinstance(mapping, dict) and mapping.keys() == kinds.keys(),
                "declared_pct 须列出所有标识及 ESOP")
        declared = {k: number(v, "declared_pct", 4) for k, v in mapping.items()}
    if alerts:
        return report

    def top_up():
        # 达到最低目标所需的最小非负整股数。
        deficit = target * sum(shares.values(), Z) - (H - target) * reserve
        if deficit <= Z:
            return Z
        whole, remainder = divmod(deficit, H - target)
        return whole + (ONE if remainder else Z)

    before = sum(shares.values(), Z) + reserve
    extra = top_up() if pool["timing"] == "pre" else Z
    base = before + extra
    conversions = []

    def issue(k, amount, effective):
        shares[k] = (amount * base / effective).quantize(ONE, rounding=ROUND_HALF_UP)
        if not shares[k]:
            alert("ZERO_ISSUE", f"{k} 转换后不足半股")

    issue(investor, cash, valuation)
    for k, amount, cap, discounted in instruments:
        use_cap = cap is not None and cap < discounted
        effective = cap if use_cap else discounted
        issue(k, amount, effective)
        conversions.append(dict(id=k, amount=fixed(amount), cap_price=price(cap / base) if cap else None,
                                discount_price=price(discounted / base), basis="cap" if use_cap else "discount",
                                price=price(effective / base), shares=fixed(shares[k], ONE)))
    if alerts:
        return report
    if pool["timing"] == "post":
        extra = top_up()
    fd = dict(shares, ESOP=reserve + extra)
    total = sum(fd.values(), Z)
    voting = {k: v * votes.get(k, Z) for k, v in fd.items()}
    vote_sum = sum(voting.values(), Z)
    if not vote_sum:
        alert("NO_VOTES", "总表决权为零")
    if authorized and total > authorized:
        alert("OVER_ALLOCATED", "完全稀释股数超过授权股数，授权占用超过百分之百")
    target_base = before if pool["timing"] == "pre" else total
    if reserve * H > target * target_base and not extra:
        alert("POOL_RETAINED", "既有池高于目标，未缩减", "WARNING")
    ownership = percentages(fd)
    if declared:
        if sum(declared.values(), Z) != H:
            alert("OWNERSHIP_TOTAL", "申报的完全稀释持股合计不等于百分之百")
        elif any(declared[k] != D(ownership[k]) for k in fd):
            alert("OWNERSHIP_MISMATCH", "申报的持股比例与股数分摊结果不符")
    vote_pct = percentages(voting) if vote_sum else dict.fromkeys(fd)
    rows = [dict(id=k, kind=kinds[k], shares=fixed(v, ONE), ownership_pct=ownership[k],
                 votes=fixed(voting[k], ONE), vote_pct=vote_pct[k]) for k, v in fd.items()]
    founder_after = sum((D(pct) for k, pct in ownership.items() if kinds[k] == "founder"), Z)
    owned = sum((D(x) for x in ownership.values()), Z)
    voted = sum((D(x) for x in vote_pct.values()), Z) if vote_sum else None
    if owned != H or (vote_sum and voted != H):
        alert("RECONCILIATION", "比例合计冲突")
    report.update(pre_money=fixed(valuation), post_money=fixed(valuation + cash),
                  pricing_shares=fixed(base, ONE), price=price(valuation / base),
                  pool_added=fixed(extra, ONE), conversions=conversions, cap_table=rows,
                  total_shares=fixed(total, ONE), ownership_pct=fixed(owned, UNIT),
                  total_votes=fixed(vote_sum, ONE), vote_pct=fixed(voted, UNIT) if vote_sum else None,
                  founder_before_pct=fixed(founders * H / before, UNIT),
                  founder_after_pct=fixed(founder_after, UNIT),
                  founder_dilution_pct=fixed((total - before) * H / total, UNIT), waterfalls=[])
    for value in exits:
        result = waterfall(value, shares, prefs)
        if result is None:
            alert("NO_STABLE_ELECTION", f"{fixed(value)} 无稳定转普组合，跳过此档")
        else:
            report["waterfalls"].append(result)
    return report

def demo():
    terms = dict(rank=1, multiple=1, participating=False)
    return dict(holders=[dict(id="F", kind="founder", shares=800000, votes=2),
                         dict(id="A", kind="preferred", shares=100000, investment=500000,
                              preference=dict(rank=2, multiple=2, participating=True, cap_multiple=3))],
                pool=dict(shares=100000, timing="pre", target_pct=5),
                round=dict(id="B", pre_money=10000000, investment=2000000, preference=terms),
                instruments=[dict(id="S", kind="SAFE", principal=400000, cap=8000000, discount_pct=10),
                             dict(id="N", kind="note", principal=175000, interest=5000, discount_pct=10)],
                authorized_shares=1200000, exits=[1000000, 6000000, 30000000])


def markdown(r):
    lines = [f"# {TITLE}", "", r["policy"], "", r["disclaimer"], "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    if "cap_table" not in r:
        return "\n".join(lines + ["", "存在股数或目标冲突，暂停模拟。"])
    lines += ["", "## 定价与转股", "",
              f"投前 {r['pre_money']} 元，投后 {r['post_money']} 元，定价基数 {r['pricing_shares']} 股，"
              f"每股 {r['price']} 元，新增池 {r['pool_added']} 股。"]
    for c in r["conversions"]:
        lines.append(f"- {c['id']} 本息 {c['amount']} 元，上限价 {c['cap_price'] or '—'}，"
                     f"折扣价 {c['discount_price']}，采用 {c['basis']}，每股 {c['price']} 元，获 {c['shares']} 股。")
    lines += ["", "## 完全稀释股本与表决权", "",
              f"创始人从 {r['founder_before_pct']}% 降至 {r['founder_after_pct']}%，相对稀释 {r['founder_dilution_pct']}%。",
              "", "|标识|类型|股数|持股%|票数|表决%|", "|---|---|---:|---:|---:|---:|"]
    for row in r["cap_table"]:
        lines.append("|" + "|".join(x or "—" for x in row.values()) + "|")
    lines.append(f"|合计||{r['total_shares']}|{r['ownership_pct']}|{r['total_votes']}|{r['vote_pct'] or '—'}|")
    for w in r["waterfalls"]:
        lines += ["", f"## 退出 {w['exit']} 元，已分配 {w['distributed']} 元", "",
                  "|标识|方式|优先额|剩余分配|合计|", "|---|---|---:|---:|---:|"]
        lines.extend("|" + "|".join(row.values()) + "|" for row in w["payouts"])
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def literal(s):
    require("e" not in s.lower() and len(s) <= 22, "请使用普通十进制")
    return D(s)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=literal, parse_int=literal,
            parse_constant=literal, object_pairs_hook=unique)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件不可读、编码、嵌套或数字无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
