#!/usr/bin/env python3
"""航段额外载油与加油成本比选。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "航段额外载油与加油成本比选"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作成本比选辅助工具，不构成最终审计结论或飞行放行依据。"
PARAMS = ("burn_fraction", "departure_spare_kg", "arrival_spare_kg",
          "next_need_kg", "origin_price_per_kg", "arrival_price_per_kg")
REASONS = {"DEPARTURE_SPACE": "超过出发端余量", "ARRIVAL_SPACE": "超过到达端余量",
           "NEXT_NEED": "超过下一航段加油需求", "LOSS": "净节省为负"}
ZERO = Decimal("0")


def demo():
    return dict(burn_fraction="0.05", departure_spare_kg=1200, arrival_spare_kg=1000,
                next_need_kg=950, origin_price_per_kg="5.2", arrival_price_per_kg="6",
                options=[dict(id="A", uplift_kg=500), dict(id="B", uplift_kg=1000),
                         dict(id="C", uplift_kg=1100), dict(id="D", uplift_kg=1300)])


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不接受科学计数法")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,63})(?:\.[0-9]{1,64})?", raw):
        raise ValueError("需要普通十进制数，整数和小数各限 64 位")
    return Decimal(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(source):
    return json.loads(source, parse_float=token, parse_int=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def number(obj, key):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -64 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 64:
            raise ValueError(f"{key} 数值无效")
    else:
        value = token(str(value))
    if value < ZERO:
        raise ValueError(f"{key} 不得为负")
    return value or ZERO


def plain(value):
    if not value:
        return "0"
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def require_fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("对象必须且只能包含 " + ", ".join(keys))


def calculate(data):
    require_fields(data, (*PARAMS, "options"))
    params = {key: number(data, key) for key in PARAMS}
    if params["burn_fraction"] >= Decimal("1"):
        raise ValueError("burn_fraction 必须小于 1")
    if not isinstance(data["options"], list):
        raise ValueError("options 必须是数组")
    candidates = {"ZERO": ZERO}
    for option in data["options"]:
        require_fields(option, ("id", "uplift_kg"))
        name = option["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[\w.-]{1,64}", name):
            raise ValueError("id 仅允许 1 至 64 个字母、汉字、数字、下划线、点或短横线")
        if name in candidates:
            raise ValueError("id 重复或使用保留的 ZERO")
        candidates[name] = number(option, "uplift_kg")

    with localcontext() as ctx:
        # 三个因子各最多 128 位，另留进位和金额舍入空间。
        ctx.prec = 400
        ctx.rounding = ROUND_HALF_UP
        return compare(params, candidates)


def compare(p, candidates):
    rows = []
    best = None
    status = "OK"
    retention = Decimal("1") - p["burn_fraction"]
    for name, uplift in candidates.items():
        delivered = uplift * retention
        cost = uplift * p["origin_price_per_kg"]
        avoided = delivered * p["arrival_price_per_kg"]
        saving = avoided - cost
        reasons = []
        if uplift > p["departure_spare_kg"]:
            reasons.append("DEPARTURE_SPACE")
        if delivered > p["arrival_spare_kg"]:
            reasons.append("ARRIVAL_SPACE")
        if delivered > p["next_need_kg"]:
            reasons.append("NEXT_NEED")
        if reasons:
            level = status = "CRITICAL"
        else:
            level = "OK"
            if saving < ZERO:
                reasons.append("LOSS")
                level = "WARN"
                if status == "OK":
                    status = level
            rank = (saving, -uplift)
            if best is None or rank > best:
                best = rank
                winner = name
        rows.append(dict(id=name, uplift_kg=plain(uplift), delivered_kg=plain(delivered),
                         origin_cost=plain(cost), avoided_cost=plain(avoided),
                         net_saving=plain(saving), level=level, reasons=reasons))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                parameters={k: plain(v) for k, v in p.items()}, options=rows,
                best_id=winner, best_net_saving=plain(best[0]),
                best_net_saving_rounded=plain(best[0].quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)))


def render_markdown(report):
    p = report["parameters"]
    lines = [f"# {TITLE}", "", f"参数均为{POLICY}。{NOTICE}", "",
             f"**{report['status']}**　最优方案 `{report['best_id']}`，净节省 {report['best_net_saving']} 元"
             f"（按分舍入 {report['best_net_saving_rounded']} 元）。", "",
             f"额外耗油比例 {p['burn_fraction']}，出发与到达余量分别为 {p['departure_spare_kg']} kg、"
             f"{p['arrival_spare_kg']} kg，下一航段需加油 {p['next_need_kg']} kg。",
             f"出发与到达单价分别为 {p['origin_price_per_kg']}、{p['arrival_price_per_kg']} 元/kg。",
             "", "超限行仅展示理论金额，不参与比选。", "",
             "|方案|加油 kg|送达 kg|出发成本 元|到达少支出 元|净节省 元|状态|原因|",
             "|---|---:|---:|---:|---:|---:|---|---|"]
    for row in report["options"]:
        reason = "、".join(REASONS[key] for key in row["reasons"]) or "—"
        lines.append("|`{id}`|{uplift_kg}|{delivered_kg}|{origin_cost}|{avoided_cost}|"
                     "{net_saving}|{level}|{reason}|".format(**row, reason=reason))
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="有 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
