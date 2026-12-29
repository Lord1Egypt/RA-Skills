#!/usr/bin/env python3
"""资产负债重定价缺口测算。"""

import argparse
from bisect import bisect_left
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "资产负债重定价缺口测算"
POLICY = "期限桶上界、测算期及情景参数均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不构成最终审计结论。"
ZERO = D("0")
DIVISOR = D("10000") * D("365")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅支持普通十进制数，整数部分最多30位，小数部分最多12位")
    return D(token)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 键重复")
        obj[key] = value
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=parse_number, parse_int=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def number(value, key, whole=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    n = parse_number(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n.adjusted() >= 30 or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 数值超限")
    if whole and n != n.to_integral_value():
        raise ValueError(f"{key} 必须为整天")
    return n if n else ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段必须且仅为 {names}")


def rows(data, key):
    items = data[key]
    if not isinstance(items, list) or not items:
        raise ValueError(f"{key} 必须为非空数组")
    return items


def money(value):
    rounded = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.00"


def summary(asset, liability, weighted):
    return dict(assets=money(asset), liabilities=money(liability),
                gap=money(asset - liability), income_impact=money(weighted / DIVISOR))


def calculate(data):
    with localcontext() as ctx:
        # 四因子乘积与汇总先保留精确分子，最后统一折算基点和年化天数。
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "horizon_days bucket_upper_days positions")
    horizon = number(data["horizon_days"], "horizon_days", True)
    if horizon <= ZERO:
        raise ValueError("horizon_days 必须为正")
    bounds = []
    alerts = []
    for raw in rows(data, "bucket_upper_days"):
        day = number(raw, "bucket_upper_days", True)
        if day < ZERO or (bounds and day < bounds[-1]):
            raise ValueError("桶上界须非负且不得逆序")
        if bounds and day == bounds[-1]:
            alerts.append(dict(level="CRITICAL", code="AMBIGUOUS_BUCKET",
                               message=f"上界 {int(day)} 天重复，暂停全部测算。"))
        bounds.append(day)

    ambiguous = bool(alerts)
    totals = [dict(asset=ZERO, liability=ZERO, weighted=ZERO) for _ in bounds]
    seen = set()
    details = []
    for p in rows(data, "positions"):
        fields(p, "id side balance reset_days pass_through shock_bp")
        key = p["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]{1,64}", key):
            raise ValueError("id 格式错误")
        if key in seen:
            raise ValueError("id 重复")
        seen.add(key)
        side = p["side"]
        if side not in ("asset", "liability"):
            raise ValueError("side 必须为 asset 或 liability")
        balance = number(p["balance"], "balance")
        reset = number(p["reset_days"], "reset_days", True)
        factor = number(p["pass_through"], "pass_through")
        shock = number(p["shock_bp"], "shock_bp")
        if balance < ZERO or not ZERO <= factor <= D("1"):
            raise ValueError("余额须非负，传导系数须在 0 至 1 之间")
        if reset < ZERO:
            alerts.append(dict(level="CRITICAL", code="NEGATIVE_TENOR",
                               message=f"{key} 重定价天数为负，已排除。"))
            continue
        if ambiguous:
            continue
        index = bisect_left(bounds, reset)
        if index == len(bounds):
            alerts.append(dict(level="CRITICAL", code="UNCOVERED_RESET",
                               message=f"{key} 超出最后桶上界，已排除。"))
            continue
        remaining = max(ZERO, horizon - reset)
        signed = balance if side == "asset" else -balance
        weighted = signed * factor * shock * remaining
        totals[index][side] += balance
        totals[index]["weighted"] += weighted
        details.append(dict(id=key, side=side, balance=money(balance),
                            reset_days=int(reset), upper_days=int(bounds[index]),
                            remaining_days=int(remaining), income_impact=money(weighted / DIVISOR)))

    buckets = [dict(upper_days=int(day), **summary(**values))
               for day, values in zip(bounds, totals)] if not ambiguous else []
    total = None
    if details:
        total = summary(**{k: sum((t[k] for t in totals), ZERO)
                           for k in ("asset", "liability", "weighted")})
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, horizon_days=int(horizon),
                complete=not alerts, alerts=alerts, details=details, buckets=buckets, total=total)


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"测算期 {report['horizon_days']} 天，金额单位为元。", "", "## 复核提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
    if report["complete"]:
        lines.append("无预警。")
    if report["total"] is None:
        return "\n".join(lines + ["", "无可汇总头寸。"])
    lines += ["", "## 重定价缺口（仅含已纳入头寸）", "",
              "|上界（含，天）|资产|负债|缺口|净利息收入影响|", "|---:|---:|---:|---:|---:|"]
    for b in report["buckets"] + [report["total"]]:
        lines.append(f"|{b.get('upper_days', '合计')}|{b['assets']}|{b['liabilities']}|"
                     f"{b['gap']}|{b['income_impact']}|")
    lines += ["", "## 头寸明细", "", "|编号|方向|余额|重定价天数|桶上界|剩余天数|收入影响|",
              "|---|---|---:|---:|---:|---:|---:|"]
    for p in report["details"]:
        side = "资产" if p["side"] == "asset" else "负债"
        lines.append(f"|{p['id']}|{side}|{p['balance']}|{p['reset_days']}|"
                     f"{p['upper_days']}|{p['remaining_days']}|{p['income_impact']}|")
    return "\n".join(lines)


def demo():
    return dict(horizon_days=365, bucket_upper_days=[30, 90, 365], positions=[
        dict(id="A", side="asset", balance=365000, reset_days=30, pass_through="0.8", shock_bp=100),
        dict(id="L", side="liability", balance=200000, reset_days=60, pass_through="0.6", shock_bp=100),
        dict(id="X", side="asset", balance=50000, reset_days=-1, pass_through=1, shock_bp=100),
    ])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        if args.demo:
            data = demo()
        elif args.input == Path("-"):
            data = load_json(sys.stdin.buffer.read().decode("utf-8-sig"))
        else:
            data = load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as error:
        print(f"输入无效，{error}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
