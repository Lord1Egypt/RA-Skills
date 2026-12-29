#!/usr/bin/env python3
"""离线超赔再保险分层结算。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "超赔再保险分层摊回与复效"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，须由专业人员复核，不作为最终审计或结算依据。"
ZERO = D("0")
CENT = D("0.01")


def raw_decimal(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多24位，小数最多6位")
    return D(token)


def number(row, key, places=2, positive=False):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是数字")
    n = raw_decimal(str(value))
    if n < ZERO or (positive and not n) or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 符号或小数位数无效")
    return n if n else ZERO


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def fields(row, keys):
    if not isinstance(row, dict) or set(row) != set(keys.split()):
        raise ValueError(f"字段必须且只能包含 {keys}")


def records(data, key):
    rows = data[key]
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} 必须为非空数组")
    return rows


def identifier(row, key, seen=None):
    value = row[key]
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value):
        raise ValueError(f"{key} 标识无效")
    if seen is not None:
        if value in seen:
            raise ValueError(f"{key} 重复")
        seen.add(value)
    return value


def day(row, key):
    value = row[key]
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"{key} 需要 YYYY-MM-DD")
    return date.fromisoformat(value)


def read_layers(data):
    layers = []
    seen = set()
    top = ZERO
    for row in records(data, "layers"):
        fields(row, "layer_id attachment limit aggregate_limit reinstatements base_premium rate_pct")
        lid = identifier(row, "layer_id", seen)
        attachment = number(row, "attachment")
        limit = number(row, "limit", positive=True)
        aggregate = number(row, "aggregate_limit", positive=True)
        count = number(row, "reinstatements", 6)
        if count != count.to_integral_value() or aggregate > limit * (D(1) + count):
            raise ValueError("复效次数须为整数，累计限额不得超过初始及复效总容量")
        if attachment < top:
            raise ValueError("层次重叠或未按起赔点升序排列")
        top = attachment + limit
        layers.append(dict(layer_id=lid, attachment=attachment, limit=limit,
                           aggregate_limit=aggregate, reinstatements=count,
                           base_premium=number(row, "base_premium"),
                           rate_pct=number(row, "rate_pct", 6)))
    return layers


def group_losses(period, start, end, loss_ids, occurrence_ids):
    groups = {}
    previous = start
    for row in records(period, "losses"):
        fields(row, "loss_id occurrence_id date amount")
        loss_id = identifier(row, "loss_id", loss_ids)
        oid = identifier(row, "occurrence_id")
        when = day(row, "date")
        if not previous <= when <= end:
            raise ValueError("损失日期逆序或超出保障期")
        previous = when
        if oid in occurrence_ids:
            raise ValueError("事故编号跨期复用")
        if oid not in groups:
            groups[oid] = dict(occurrence_id=oid, date=when.isoformat(), loss_ids=[], gross=ZERO)
        groups[oid]["loss_ids"].append(loss_id)
        groups[oid]["gross"] += number(row, "amount", positive=True)
    occurrence_ids.update(groups)
    return groups.values()


def settle(layer, gross, remaining):
    # 累计限额已受复效总容量约束，累计余额超过当前保障的部分可用于复效。
    limit = layer["limit"]
    available = min(limit, remaining)
    claim = min(limit, max(ZERO, gross - layer["attachment"]))
    paid = min(claim, available)
    restored = min(paid, remaining - available)
    balance = remaining - paid
    premium = (layer["base_premium"] * layer["rate_pct"] * restored
               / (D(100) * limit)).quantize(CENT, rounding=ROUND_HALF_UP)
    detail = dict(layer_id=layer["layer_id"], eligible=money(claim), recovery=money(paid),
                  shortfall=money(claim - paid), reinstated=money(restored),
                  premium=money(premium), protection=money(available - paid + restored),
                  aggregate_left=money(balance))
    alert = None
    if paid < claim:
        alert = ("CRITICAL", "RECOVERY_SHORTFALL", "累计额度不足，出现摊回缺口")
    elif paid and not balance:
        alert = ("WARNING", "EXHAUSTED", "累计额度刚好用尽")
    return detail, balance, paid, premium, alert


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        fields(data, "layers periods")
        layers = read_layers(data)
        alerts, events = [], []
        period_ids, loss_ids, occurrence_ids = set(), set(), set()
        last_end = None
        total_gross = total_paid = total_premium = ZERO
        for period in records(data, "periods"):
            fields(period, "period_id start end losses")
            pid = identifier(period, "period_id", period_ids)
            start, end = day(period, "start"), day(period, "end")
            if start > end or (last_end and start <= last_end):
                raise ValueError("保障期倒置、重叠或逆序")
            last_end = end
            remaining = {layer["layer_id"]: layer["aggregate_limit"] for layer in layers}
            for event in group_losses(period, start, end, loss_ids, occurrence_ids):
                gross = event["gross"]
                total_gross += gross
                details = []
                for layer in layers:
                    lid = layer["layer_id"]
                    detail, remaining[lid], paid, premium, alert = settle(layer, gross, remaining[lid])
                    details.append(detail)
                    total_paid += paid
                    total_premium += premium
                    if alert:
                        level, code, message = alert
                        alerts.append(dict(level=level, code=code, message=message, period_id=pid,
                                           occurrence_id=event["occurrence_id"], layer_id=lid))
                event.update(period_id=pid, gross=money(gross), layers=details)
                events.append(event)
        terms = []
        for layer in layers:
            term = dict(layer)
            for key in ("attachment", "limit", "aggregate_limit", "base_premium"):
                term[key] = money(layer[key])
            term["reinstatements"] = int(layer["reinstatements"])
            term["rate_pct"] = format(layer["rate_pct"].normalize(), "f")
            terms.append(term)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, layers=terms, events=events,
                    total_gross=money(total_gross), total_recovery=money(total_paid),
                    total_premium=money(total_premium), alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"全部规则与参数为{POLICY}。{NOTICE}", "",
             f"总损失 {report['total_gross']} 元，摊回 {report['total_recovery']} 元，"
             f"复效保费 {report['total_premium']} 元。", "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append("- **{level}** {code} `{period_id}` / `{occurrence_id}` / `{layer_id}` "
                     "{message}".format(**a))
    if not report["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## 每期分层参数（元）", ""])
    for layer in report["layers"]:
        lines.append("- `{layer_id}` 起赔点 {attachment}，每次限额 {limit}，累计限额 {aggregate_limit}，"
                     "复效 {reinstatements} 次，基础保费 {base_premium}，复效费率 {rate_pct}%。".format(**layer))
    for e in report["events"]:
        lines.extend(["", "## 保障期 `{period_id}` · 事故 `{occurrence_id}`".format(**e), "",
                      f"{e['date']} 起，损失记录 `" + "`、`".join(e["loss_ids"]) + f"`，合计 {e['gross']} 元。", "",
                      "|层|层内应摊|实摊|缺口|复效额|复效保费|下次保障|累计余额|",
                      "|---|---:|---:|---:|---:|---:|---:|---:|"])
        for detail in e["layers"]:
            lines.append("|`{layer_id}`|{eligible}|{recovery}|{shortfall}|{reinstated}|{premium}|"
                         "{protection}|{aggregate_left}|".format(**detail))
    return "\n".join(lines)


def build_demo_data():
    return dict(layers=[
        dict(layer_id="L1", attachment=100000, limit=200000, aggregate_limit=400000,
             reinstatements=1, base_premium=12000, rate_pct=100),
        dict(layer_id="L2", attachment=300000, limit=500000, aggregate_limit=500000,
             reinstatements=0, base_premium=8000, rate_pct=0)],
        periods=[dict(period_id="P1", start="2026-01-01", end="2026-12-31", losses=[
            dict(loss_id="A", occurrence_id="X", date="2026-02-01", amount=80000),
            dict(loss_id="B", occurrence_id="X", date="2026-02-02", amount=220000),
            dict(loss_id="C", occurrence_id="Y", date="2026-06-01", amount=400000),
            dict(loss_id="D", occurrence_id="Z", date="2026-10-01", amount=350000)])])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_input(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_int=raw_decimal,
                      parse_float=raw_decimal, parse_constant=raw_decimal)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="本地 UTF-8 JSON")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现摊回缺口时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
