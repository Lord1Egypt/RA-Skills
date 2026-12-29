#!/usr/bin/env python3
"""单会员积分批次回放与兑换敞口情景估算。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "会员积分到期与兑换负债"
POLICY = "批次顺序、有效期、冲正、负余额阈值及估值参数均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，不构成最终审计或入账依据，须经专业人员复核。"
ZERO = D("0")
ONE = D("1")


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def identifier(value, seen=None):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", value):
        raise ValueError("标识格式无效")
    if seen is not None:
        if value in seen:
            raise ValueError("标识重复")
        seen.add(value)
    return value


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间须为 UTC 秒级时间")
    datetime.fromisoformat(value[:-1])
    return value  # 固定宽度、同一时区，可直接排序。


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -8 <= value.as_tuple().exponent <= 0:
            raise ValueError("数值精度或格式无效")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,8})?", raw):
        raise ValueError("限普通十进制，整数最多 30 位，小数最多 8 位")
    n = D(raw)
    if n < ZERO:
        raise ValueError("数值不得为负")
    return n or ZERO


def points(value):
    n = number(value)
    if not n or n != n.to_integral_value():
        raise ValueError("积分须为正整数")
    return n.to_integral_value()


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return replay(data)


def replay(data):
    fields(data, "as_of unit_value lots events scenarios")
    end = timestamp(data["as_of"])
    unit = number(data["unit_value"])
    for key in ("lots", "events", "scenarios"):
        rows = data[key]
        if not isinstance(rows, list) or len(rows) > 1000 or (key == "scenarios" and not rows):
            raise ValueError(f"{key} 须为最多 1000 项的数组，情景不能为空")

    seen = set()
    lots = []
    for row in data["lots"]:
        fields(row, "id issued_at expires_at points")
        key = identifier(row["id"], seen)
        start, stop = timestamp(row["issued_at"]), timestamp(row["expires_at"])
        if start >= stop or start > end:
            raise ValueError("发放须早于到期且不得晚于截止时刻")
        qty = points(row["points"])
        lots.append(dict(id=key, issued_at=start, expires_at=stop, points=qty,
                         available=qty, expired=ZERO, redeemed=ZERO))
    lots.sort(key=lambda lot: (lot["expires_at"], lot["id"]))

    def settle(at):
        total = ZERO
        for lot in lots:
            if lot["expires_at"] <= at:
                lot["expired"] += lot["available"]
                lot["available"] = ZERO
            elif lot["issued_at"] <= at:
                total += lot["available"]
        return total

    journal, alerts = [], []
    orders = {}
    gap = ZERO
    previous = ""
    for row in data["events"]:
        if not isinstance(row, dict) or row.get("type") not in ("redeem", "reverse"):
            raise ValueError("事件类型无效")
        reverse = row["type"] == "reverse"
        fields(row, "id type at points" + (" target" if reverse else ""))
        key = identifier(row["id"], seen)
        at = timestamp(row["at"])
        if not previous <= at <= end:
            raise ValueError("事件时间倒序或超过截止时刻")
        previous = at
        qty = points(row["points"])
        left = qty
        available = settle(at)
        parts = []
        target = None
        if not reverse:
            stack = orders[key] = []
            for lot in lots:
                if not left:
                    break
                if lot["issued_at"] > at or not lot["available"]:
                    continue
                take = min(left, lot["available"])
                lot["available"] -= take
                lot["redeemed"] += take
                available -= take
                left -= take
                stack.append((lot, take))
                parts.append(dict(lot_id=lot["id"], action="use", points=plain(take)))
            if left:
                gap += left
                stack.append((None, left))
                parts.append(dict(lot_id=None, action="shortfall", points=plain(left)))
                alerts.append(dict(level="CRITICAL", code="NEGATIVE_BALANCE",
                                   event_id=key, points=plain(left)))
        else:
            target = identifier(row["target"])
            if target not in orders:
                raise ValueError("冲正须指向在先兑换")
            stack = orders[target]
            while left:
                if not stack:
                    raise ValueError("累计冲正超过原兑换")
                lot, remaining = stack.pop()
                take = min(left, remaining)
                left -= take
                if remaining > take:
                    stack.append((lot, remaining - take))
                if lot is None:
                    gap -= take
                    action = "clear_gap"
                else:
                    lot["redeemed"] -= take
                    if at < lot["expires_at"]:
                        lot["available"] += take
                        available += take
                        action = "restore"
                    else:
                        lot["expired"] += take
                        action = "forfeit"
                        alerts.append(dict(level="WARNING", code="EXPIRED_REVERSAL",
                                           event_id=key, points=plain(take)))
                parts.append(dict(lot_id=lot["id"] if lot else None,
                                  action=action, points=plain(take)))
        journal.append(dict(id=key, type=row["type"], at=at, target=target,
                            points=plain(qty), parts=parts, balance=plain(available - gap)))

    available = settle(end)
    scenarios = []
    for row in data["scenarios"]:
        fields(row, "id breakage")
        key = identifier(row["id"], seen)
        rate = number(row["breakage"])
        if rate > ONE:
            raise ValueError("失效率不得超过 1")
        scenarios.append(dict(id=key, breakage=plain(rate),
                              exposure=money(available * unit * (ONE - rate))))
    for lot in lots:
        for field in ("points", "available", "expired", "redeemed"):
            lot[field] = plain(lot[field])
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=end,
                unit_value=plain(unit), available=plain(available), shortfall=plain(gap),
                balance=plain(available - gap), lots=lots, events=journal,
                scenarios=scenarios, alerts=alerts)


def build_demo_data():
    return dict(as_of="2026-04-01T00:00:00Z", unit_value="0.025",
                lots=[dict(id="A", issued_at="2026-01-01T00:00:00Z",
                           expires_at="2026-02-01T00:00:00Z", points=80),
                      dict(id="B", issued_at="2026-01-15T00:00:00Z",
                           expires_at="2026-12-01T00:00:00Z", points=50)],
                events=[dict(id="R", type="redeem", at="2026-01-20T00:00:00Z", points=90),
                        dict(id="V", type="reverse", target="R",
                             at="2026-02-01T00:00:00Z", points=20),
                        dict(id="S", type="redeem", at="2026-03-01T00:00:00Z", points=55),
                        dict(id="T", type="reverse", target="S",
                             at="2026-03-02T00:00:00Z", points=30)],
                scenarios=[dict(id="基准", breakage="0"), dict(id="模拟", breakage="0.2")])


def markdown_id(value, missing="—"):
    # 标识白名单不含反引号和表格分隔符，行内代码可保留下划线。
    return missing if value is None else f"`{value}`"


def render_markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"截至 {r['as_of']}，每分 {r['unit_value']} 元。可用 {r['available']} 分，"
             f"未冲缺口 {r['shortfall']} 分，净余额 {r['balance']} 分。", "",
             "## 风险提示", ""]
    for a in r["alerts"]:
        label = "超兑" if a["level"] == "CRITICAL" else "冲正时已过期"
        lines.append(f"- **{a['level']}** {a['code']} 事件 {markdown_id(a['event_id'])} {label} {a['points']} 分")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 批次结存", "", "|批次|发放时间|到期时间|发放|净兑换|过期|可用|",
              "|---|---|---|---:|---:|---:|---:|"]
    for b in r["lots"]:
        lines.append(f"|{markdown_id(b['id'])}|{b['issued_at']}|{b['expires_at']}|{b['points']}|"
                     f"{b['redeemed']}|{b['expired']}|{b['available']}|")
    lines += ["", "## 回放明细", "", "|时间|事件|操作|原单|积分|分摊|净余额|",
              "|---|---|---|---|---:|---|---:|"]
    labels = dict(use="扣减", shortfall="缺口", clear_gap="抵缺口", restore="退回", forfeit="失效")
    for e in r["events"]:
        parts = "，".join(f"{markdown_id(p['lot_id'], '账户')} {labels[p['action']]} {p['points']}"
                          for p in e["parts"])
        kind = "兑换" if e["type"] == "redeem" else "冲正"
        lines.append(f"|{e['at']}|{markdown_id(e['id'])}|{kind}|{markdown_id(e['target'])}|{e['points']}|"
                     f"{parts}|{e['balance']}|")
    lines += ["", "## 按可用积分估值（缺口另列）", "", "|情景|失效率（比例）|兑换敞口（元）|",
              "|---|---:|---:|"]
    lines.extend(f"|{markdown_id(s['id'])}|{s['breakage']}|{s['exposure']}|" for s in r["scenarios"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不支持科学计数法")
    return number(raw)


def load_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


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
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
