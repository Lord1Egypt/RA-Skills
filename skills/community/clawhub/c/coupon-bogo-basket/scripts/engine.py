"""满减赠品叠加与退货重算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "满减赠品叠加与退货重算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供离线辅助测算，须经专业复核，不构成最终审计结论。"
ZERO = D("0.00")
CENT = D("0.01")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def array(value, key, low, high):
    if not isinstance(value, list) or not low <= len(value) <= high:
        raise ValueError(f"{key} 需要 {low} 至 {high} 项")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", value):
        raise ValueError("标识符格式无效")
    return value


def token(raw):
    if len(raw) > 48 or not re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", raw):
        raise ValueError("仅接受普通十进制数")
    return raw


def number(value, key, *, count=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = value if isinstance(value, D) else D(token(str(value)))
    if not n.is_finite() or n < 0 or (positive and not n) or n > D("1000000000000000"):
        raise ValueError(f"{key} 超出范围")
    if count:
        if n != n.to_integral_value() or n > D("1000000000000"):
            raise ValueError(f"{key} 需要有效整数")
        return abs(n).quantize(D("1"), rounding=ROUND_HALF_UP)
    if n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 最多两位小数")
    return abs(n).quantize(CENT, rounding=ROUND_HALF_UP)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(raw):
    # Preserve number tokens separately from string IDs.
    def decimal_token(s):
        return D(token(s))
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def validate(data):
    fields(data, "lines offers subsidy_limit", "returns")
    limit = number(data["subsidy_limit"], "subsidy_limit")
    prices, quantities, offers = {}, {}, {}
    for row in array(data["lines"], "lines", 1, 100):
        fields(row, "id price qty")
        key = identifier(row["id"])
        if key in prices:
            raise ValueError("商品行 ID 重复")
        prices[key] = number(row["price"], "price", positive=True)
        quantities[key] = number(row["qty"], "qty", count=True, positive=True)
    for row in array(data["offers"], "offers", 0, 10):
        if not isinstance(row, dict) or row.get("kind") not in ("coupon", "gift"):
            raise ValueError("kind 仅限 coupon 或 gift")
        gift = row["kind"] == "gift"
        fields(row, "id kind eligible threshold " + ("item qty" if gift else "amount"), "group")
        key = identifier(row["id"])
        if key in offers:
            raise ValueError("优惠 ID 重复")
        ids = [identifier(i) for i in array(row["eligible"], "eligible", 1, len(prices))]
        if len(set(ids)) != len(ids) or not set(ids) <= prices.keys():
            raise ValueError("eligible 重复或引用未知商品")
        rule = dict(eligible=sorted(ids), threshold=number(row["threshold"], "threshold"))
        if "group" in row:
            rule["group"] = identifier(row["group"])
        if gift:
            item = identifier(row["item"])
            qty = number(row["qty"], "qty", count=True, positive=True)
            if item not in prices or qty > quantities[item]:
                raise ValueError("赠品不存在或数量超过原订单")
            rule.update(item=item, qty=qty)
        else:
            rule["amount"] = number(row["amount"], "amount", positive=True)
        offers[key] = rule
    return prices, quantities, offers, limit


def allocate(balance, ids, amount):
    """Largest remainders using exact Decimal cents and integer division."""
    total = sum((balance[i] for i in ids), ZERO)
    target = min(amount, total) / CENT
    if not target:
        return {}
    shares, residues = {}, {}
    for i in ids:
        shares[i], residues[i] = divmod(target * balance[i], total)
    left = target - sum(shares.values(), ZERO)
    result = {}
    for i in sorted(ids, key=lambda k: (-residues[k], k)):
        units = shares[i]
        if left:
            units += D(1)
            left -= D(1)
        if units:
            result[i] = units * CENT
            balance[i] -= result[i]
    return result


def evaluate(ids, gross, prices, quantities, offers):
    groups = set()
    paid = quantities.copy()
    parts = {}
    for key in ids:
        rule = offers[key]
        if "group" in rule:
            if rule["group"] in groups:
                return None
            groups.add(rule["group"])
        if "item" in rule:
            i = rule["item"]
            paid[i] -= rule["qty"]
            if paid[i] < 0:
                return None
            parts[key] = {i: prices[i] * rule["qty"]}
    balance = {i: prices[i] * paid[i] for i in prices}
    for key in ids:
        rule = offers[key]
        base = sum((balance[i] for i in rule["eligible"]), ZERO)
        if base < rule["threshold"] or not base:
            return None
    for key in ids:
        rule = offers[key]
        if "amount" in rule:
            parts[key] = allocate(balance, rule["eligible"], rule["amount"])
            if not parts[key]:
                return None
    payable = sum(balance.values(), ZERO)
    return dict(ids=list(ids), discount=gross - payable, payable=payable,
                allocations=parts, net=balance)


def basket(prices, quantities, offers, pool):
    gross = sum((prices[i] * quantities[i] for i in prices), ZERO)
    options = []
    best = None
    for size in range(len(pool) + 1):
        for ids in combinations(sorted(pool), size):
            plan = evaluate(ids, gross, prices, quantities, offers)
            if plan is None:
                continue
            options.append({k: plan[k] for k in ("ids", "discount", "payable")})
            if best is None or plan["payable"] < best["payable"]:
                best = plan
    return dict(gross=gross, quantities=quantities.copy(), options=options, best=best)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        prices, quantities, offers, limit = validate(data)
        checkout = basket(prices, quantities, offers, offers)
        chosen = checkout["best"]
        alerts, history = [], []

        def audit(stage, seq, collected):
            subsidy = max(ZERO, stage["gross"] - collected)
            stage.update(subsidy=subsidy, overrun=max(ZERO, subsidy - limit))
            if stage["overrun"]:
                alerts.append(dict(seq=seq, level="CRITICAL", code="SUBSIDY_OVERRUN"))

        audit(checkout, 0, chosen["payable"])
        refunded = ZERO
        previous = ZERO
        for event in array(data.get("returns", []), "returns", 0, 50):
            fields(event, "seq items refund")
            seq = number(event["seq"], "seq", count=True, positive=True)
            if seq <= previous:
                raise ValueError("退货序号必须严格递增")
            previous = seq
            seen = set()
            for row in array(event["items"], "items", 1, len(prices)):
                fields(row, "id qty")
                i = identifier(row["id"])
                qty = number(row["qty"], "qty", count=True, positive=True)
                if i in seen or i not in quantities or qty > quantities[i]:
                    raise ValueError("退货行重复、未知或超出剩余数量")
                seen.add(i)
                quantities[i] -= qty
            refund = number(event["refund"], "refund")
            refunded += refund
            stage = basket(prices, quantities, offers, chosen["ids"])
            gap = chosen["payable"] - stage["best"]["payable"] - refunded
            stage.update(seq=int(seq), refund=refund, refunded=refunded,
                         due=max(ZERO, gap), excess=max(ZERO, -gap))
            if gap < 0:
                alerts.append(dict(seq=int(seq), level="CRITICAL", code="EXCESS_REFUND"))
            elif gap > 0:
                alerts.append(dict(seq=int(seq), level="WARN", code="REFUND_DUE"))
            audit(stage, int(seq), chosen["payable"] - refunded)
            history.append(stage)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, subsidy_limit=limit,
                    checkout=checkout, returns=history, alerts=alerts)


def build_demo_data():
    return dict(lines=[dict(id="A", price=50, qty=3), dict(id="B", price=20, qty=1)],
                offers=[dict(id="C", kind="coupon", threshold=100, eligible=["A"], amount=15),
                        dict(id="G", kind="gift", threshold=100, eligible=["A"], item="B", qty=1)],
                subsidy_limit=35, returns=[
                    dict(seq=1, items=[dict(id="A", qty=1)], refund=50),
                    dict(seq=2, items=[dict(id="A", qty=1)], refund=51)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"全部规则及门槛均为{POLICY}。金额单位为元。",
             NOTICE, "", f"商户补贴上限 {report['subsidy_limit']}", "", "## 风险提示"]
    labels = {"SUBSIDY_OVERRUN": "补贴超限", "EXCESS_REFUND": "超退或需追回", "REFUND_DUE": "尚需退款"}
    for a in report["alerts"]:
        lines.append(f"- 第 {a['seq']} 阶段 **{a['level']}** {a['code']} {labels[a['code']]}")
    if not report["alerts"]:
        lines.append("无预警。")
    for stage in [report["checkout"], *report["returns"]]:
        best = stage["best"]
        lines += ["", "## " + (f"退货 {stage['seq']}" if "seq" in stage else "结账（阶段 0）"),
                  "", f"原价合计 {stage['gross']}，补贴 {stage['subsidy']}，超限 {stage['overrun']}。"]
        if "seq" in stage:
            lines.append(f"本次实退 {stage['refund']}，累计实退 {stage['refunded']}，"
                         f"待退 {stage['due']}，需追回 {stage['excess']}。")
        lines += ["", "|可用组合|优惠|应付|", "|---|---:|---:|"]
        for opt in stage["options"]:
            names = " + ".join(opt["ids"]) or "无优惠"
            mark = "（选中）" if opt["ids"] == best["ids"] else ""
            lines.append(f"|`{names}`{mark}|{opt['discount']}|{opt['payable']}|")
        lines += ["", "|商品|剩余件数|优惠分摊|净额|", "|---|---:|---|---:|"]
        for i, net in best["net"].items():
            parts = "、".join(f"`{k}` {v[i]}" for k, v in best["allocations"].items() if i in v)
            lines.append(f"|`{i}`|{stage['quantities'][i]}|{parts or '无'}|{net}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


class SingleSource(argparse.Action):
    """The exclusive group handles mixed sources. Reject repeats as they occur."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            raise argparse.ArgumentError(self, "只能指定一次")
        setattr(namespace, self.dest, self.const if self.nargs == 0 else values)


def input_path(value):
    if not value or any(ord(c) < 32 or 0x7F <= ord(c) <= 0x9F for c in value):
        raise argparse.ArgumentTypeError("输入路径不能为空或含控制字符")
    return Path(value)


def main(argv=None):
    # Defer help until argparse has checked every source, including those after -h.
    parser = Parser(description=f"{TITLE}。测算时必须指定一次 --demo 或 --input。",
                    allow_abbrev=False, add_help=False)
    parser.add_argument("-h", "--help", action="store_true", help="显示帮助并退出")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--demo", action=SingleSource, nargs=0, const=True)
    source.add_argument("--input", action=SingleSource, type=input_path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    if args.help:
        parser.print_help()
        return 0
    if not args.demo and args.input is None:
        parser.error("测算时必须指定 --demo 或 --input")
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())

