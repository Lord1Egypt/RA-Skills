"""单客户自然月 SaaS 额度与账单复核。"""
import argparse
import heapq
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "SaaS 按量计费（Usage-Based）、预付额度包（Credit Pack）扣减、阶梯超额与账单对账器"
ZERO, CENT, HUNDRED = D(0), D("0.01"), D(100)
SHOCK = D(150)
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作账单复核辅助工具，不构成最终审计结论。"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(value, key):
    require(isinstance(value, list), f"{key} 必须是数组")
    return value


def numeric_token(raw):
    require("e" not in raw and "E" not in raw and
            re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw), "十进制数格式或长度错误")
    return D(raw)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "重复 JSON 字段")
    return obj


def parse(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique)


def num(value, key, places=0, positive=False):
    require(not isinstance(value, bool) and isinstance(value, (str, int, D)), f"{key} 类型错误")
    n = numeric_token(str(value)) if not isinstance(value, D) else value
    require(n.is_finite() and ZERO <= n < D(10) ** 24 and n == n.quantize(D(1).scaleb(-places))
            and (not positive or n > ZERO), f"{key} 范围或精度错误")
    return n if n else ZERO


def fmt(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def stamp(value):
    require(isinstance(value, str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value), "时间须为 UTC 整秒")
    try:
        return datetime.fromisoformat(value[:-1])
    except ValueError:
        raise ValueError("日历日期或时间无效") from None


def identify(row, seen):
    key = row["id"]
    require(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key), "ID 格式错误")
    require(key not in seen, "ID 重复或保留")
    seen.add(key)
    return key


def replay(data, start, end, cutoff, included):
    seen = {"BASE"}
    packs = []
    pending = []

    def grant(key, kind, issued, expiry, amount):
        index = len(packs)
        packs.append(dict(id=key, kind=kind, issued=issued.isoformat()+"Z",
                          expires=expiry.isoformat()+"Z", granted=amount, used=ZERO,
                          expired=ZERO, remaining=amount))
        pending.append((issued, expiry, index))

    grant("BASE", "monthly", start, end, included)
    for p in rows(data["packs"], "packs"):
        fields(p, "id kind issued expires credits")
        key = identify(p, seen)
        issued, expiry = stamp(p["issued"]), stamp(p["expires"])
        require(p["kind"] in ("promo", "monthly", "annual", "rollover", "topup"), "包类别无效")
        require(issued < cutoff and max(issued, start) < expiry, "包有效期与观察期无交集")
        grant(key, p["kind"], issued, expiry, num(p["credits"], "credits", positive=True))

    pending.sort(reverse=True)
    active = []

    def advance(at):
        while pending and pending[-1][0] <= at:
            issued, expiry, index = pending.pop()
            heapq.heappush(active, (expiry, issued, index))
        while active and active[0][0] <= at:
            pack = packs[heapq.heappop(active)[2]]
            pack["expired"], pack["remaining"] = pack["remaining"], ZERO

    ledger = []
    total = excess = ZERO
    previous = start
    for event in rows(data["events"], "events"):
        fields(event, "id at units")
        key = identify(event, seen)
        at = stamp(event["at"])
        require(previous <= at < cutoff, "事件乱序或超出观察期")
        previous = at
        advance(at)
        left = units = num(event["units"], "units", positive=True)
        draws = []
        while left and active:
            pack = packs[active[0][2]]
            take = min(left, pack["remaining"])
            if take:
                draws.append(dict(pack=pack["id"], units=take))
                pack["used"] += take
                pack["remaining"] -= take
                left -= take
            if not pack["remaining"]:
                heapq.heappop(active)
        total += units
        excess += left
        ledger.append(dict(id=key, at=event["at"], units=units, draws=draws, overage=left))
    advance(cutoff)
    return packs, ledger, total, excess


def price(config, units):
    fields(config, "mode", "tiers block_size block_price")
    mode = config["mode"]
    lines = []
    size = None
    if mode == "block":
        fields(config, "mode block_size block_price")
        size = num(config["block_size"], "block_size", positive=True)
        rate = num(config["block_price"], "block_price", 12)
        blocks = (units + size - D(1)) // size
        lines.append(dict(up_to=None, quantity=blocks, rate=rate, exact=blocks * rate))
    else:
        require(mode in ("graduated", "volume"), "未知计费模式")
        fields(config, "mode tiers")
        tiers = rows(config["tiers"], "tiers")
        require(tiers, "阶梯不能为空")
        lower = ZERO
        for i, row in enumerate(tiers):
            fields(row, "up_to rate")
            upper = row["up_to"]
            require((upper is None) == (i == len(tiers)-1), "仅末档须无上限")
            if upper is not None:
                upper = num(upper, "up_to")
                require(upper > lower, "阶梯须严格递增")
            rate = num(row["rate"], "rate", 12)
            if mode == "graduated":
                qty = max(ZERO, min(units, upper) - lower if upper is not None else units - lower)
            else:
                qty = units if lower < units and (upper is None or units <= upper) else ZERO
            if qty:
                lines.append(dict(up_to=upper, quantity=qty, rate=rate, exact=qty * rate))
            lower = upper
    return size, lines, money(sum((line["exact"] for line in lines), ZERO))


def seconds(delta):
    return D(delta.days) * D(86400) + D(delta.seconds)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "month cutoff seats seat_price included packs events pricing minimum commit_units billed",
           "rollover_pct")
    month = data["month"]
    require(isinstance(month, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}", month), "月份格式错误")
    start = stamp(month + "-01T00:00:00Z")
    end = start.replace(year=start.year+1, month=1) if start.month == 12 else start.replace(month=start.month+1)
    cutoff = stamp(data["cutoff"])
    require(start < cutoff <= end, "截止时间越界")
    pct = num(data.get("rollover_pct", "20"), "rollover_pct", 12)
    require(pct <= HUNDRED, "结转比例超过 100%")
    included = num(data["included"], "included")
    commit = num(data["commit_units"], "commit_units", positive=True)
    seats = num(data["seats"], "seats")
    seat_price = num(data["seat_price"], "seat_price", 2)
    minimum = money(num(data["minimum"], "minimum", 2))
    billed = money(num(data["billed"], "billed", 2))
    packs, ledger, usage, excess = replay(data, start, end, cutoff, included)
    carry = None
    if cutoff == end:
        base = packs[0]
        carry = base["expired"] * pct // HUNDRED
        base["expired"] -= carry
    size, lines, charge = price(data["pricing"], excess)
    seat_fee = money(seats * seat_price)
    shortfall = money(max(ZERO, minimum - seat_fee - charge))
    total = seat_fee + charge + shortfall
    variance = billed - total
    elapsed, duration = seconds(cutoff-start), seconds(end-start)
    projected = usage * duration
    alerts = []
    if abs(variance) > CENT:
        alerts.append(dict(level="CRITICAL", code="INVOICE_VARIANCE", message="账单绝对差额超过 0.01 元"))
    if projected * HUNDRED > SHOCK * commit * elapsed:
        alerts.append(dict(level="WARNING", code="BILL_SHOCK", message="预计月用量超过承诺量的 150%"))
    return dict(policy=POLICY, disclaimer=NOTICE, month=month, cutoff=data["cutoff"],
                rollover_pct=pct, tolerance=CENT, shock_pct=SHOCK, packs=packs, ledger=ledger,
                rollover=carry, usage=usage, overage=excess, mode=data["pricing"]["mode"],
                block_size=size,
                lines=lines, seats=seats, seat_price=seat_price, seat_fee=seat_fee,
                overage_fee=charge, minimum=minimum, shortfall=shortfall, total=total,
                billed=billed, variance=variance, commit_units=commit,
                projected_units=money(projected / elapsed),
                projected_pct=money(projected * HUNDRED / (commit * elapsed)), alerts=alerts)


def demo():
    return dict(month="2026-04", cutoff="2026-05-01T00:00:00Z", seats=3, seat_price=50,
                included=1000, commit_units=1000, minimum=200, billed="210.02",
                packs=[dict(id="A", kind="annual", issued="2026-01-01T00:00:00Z",
                            expires="2027-01-01T00:00:00Z", credits=300),
                       dict(id="P", kind="promo", issued="2026-04-01T00:00:00Z",
                            expires="2026-04-10T00:00:00Z", credits=100)],
                events=[dict(id="E1", at="2026-04-03T00:00:00Z", units=500),
                        dict(id="E2", at="2026-04-20T00:00:00Z", units=1700)],
                pricing=dict(mode="graduated", tiers=[dict(up_to=500, rate="0.08"),
                                                      dict(up_to=None, rate="0.05")]))


def markdown(r):
    out = [f"# {TITLE}", "", f"{r['month']} · 截至 {r['cutoff']}（不含） · 金额单位为元",
           "", f"计费与阈值均为{POLICY}。{NOTICE}", "", "## 账单复核", "",
           f"平台 {r['billed']}，复算 **{r['total']}**，差额 {r['variance']}，容差 ±{CENT}。",
           f"席位 {fmt(r['seats'])} × {r['seat_price']} = {r['seat_fee']}，超额费 {r['overage_fee']}，"
           f"最低消费 {r['minimum']}，补差 {r['shortfall']}。", "",
           f"已用 {fmt(r['usage'])}，超额 {fmt(r['overage'])}，承诺 {fmt(r['commit_units'])}，"
           f"预计月用量 {fmt(r['projected_units'])}（{r['projected_pct']}%，预警线 {SHOCK}%）。", ""]
    for a in r["alerts"]:
        out.append(f"- **{a['level']}** {a['code']} {a['message']}")
    if not r["alerts"]:
        out.append("无预警。")
    carry = "未到月末" if r["rollover"] is None else fmt(r["rollover"])
    out += ["", "## 额度包", "", f"基础包结转比例 {fmt(r['rollover_pct'])}%，结转量 {carry}。", "",
            "|包|类别|发放|到期|初始|扣减|失效|余额|", "|---|---|---|---|---:|---:|---:|---:|"]
    for p in r["packs"]:
        out.append("|" + "|".join(fmt(v) if isinstance(v, D) else v for v in p.values()) + "|")
    out += ["", "## 用量流水", "", "|事件|时间|用量|依次扣减|超额|", "|---|---|---:|---|---:|"]
    for e in r["ledger"]:
        draws = "、".join(f"{d['pack']} × {fmt(d['units'])}" for d in e["draws"])
        out.append(f"|{e['id']}|{e['at']}|{fmt(e['units'])}|{draws or '—'}|{fmt(e['overage'])}|")
    out += ["", f"## 超额计价（{r['mode']}）", ""]
    if r["block_size"]:
        out += [f"每包 {fmt(r['block_size'])} 单位，数量按包计。", ""]
    out += ["|档位上限|数量|单价|未舍入费用|", "|---:|---:|---:|---:|"]
    for line in r["lines"]:
        out.append("|" + "|".join(fmt(v) if v is not None else "—" for v in line.values()) + "|")
    return "\n".join(out)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重差异返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, default=fmt))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
