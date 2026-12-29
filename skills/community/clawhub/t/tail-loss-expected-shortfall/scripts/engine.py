#!/usr/bin/env python3
"""投资组合尾部期望损失测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "投资组合尾部期望损失测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，不构成最终审计结论或投资建议。"
ZERO, ONE, CENT = D("0"), D("1"), D("0.01")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,60}(?:\.[0-9]{1,60})?", raw):
        raise ValueError("需要普通十进制数，整数和小数部分各最多 60 位")
    return D(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 对象含重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    n = value if isinstance(value, D) else token(str(value))
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 60
            or not -60 <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{field} 需要非负普通十进制数，整数和小数各至多 60 位")
    return n if n else ZERO


def identifier(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError("情景或交易台 ID 无效")
    return value


def validate(data):
    required = {"confidence", "scenarios"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"es_limit"}:
        raise ValueError("必填 confidence、scenarios，仅可选 es_limit")
    confidence = number(data["confidence"], "confidence")
    if not ZERO < confidence < ONE:
        raise ValueError("置信度必须严格介于 0 和 1 之间")
    limit = number(data["es_limit"], "es_limit") if "es_limit" in data else None
    if not isinstance(data["scenarios"], list) or not data["scenarios"]:
        raise ValueError("scenarios 必须为非空数组")
    rows, seen = [], set()
    total_weight = ZERO
    for row in data["scenarios"]:
        if not isinstance(row, dict) or row.keys() != {"id", "weight", "desks"}:
            raise ValueError("每个情景必须且只能有 id、weight、desks")
        key = identifier(row["id"])
        if key in seen:
            raise ValueError("情景 ID 重复")
        seen.add(key)
        weight = number(row["weight"], "weight")
        total_weight += weight
        desks = row["desks"]
        if not isinstance(desks, dict) or not desks:
            raise ValueError("desks 必须是非空对象")
        losses = {identifier(k): number(v, "交易台损失") for k, v in desks.items()}
        if rows and losses.keys() != rows[0][3].keys():
            raise ValueError("各情景交易台集合必须一致")
        rows.append((sum(losses.values(), ZERO), key, weight, losses))
    if total_weight != ONE:
        raise ValueError("权重合计必须精确等于 1")
    rows.sort(key=lambda row: (-row[0], row[1]))
    return confidence, limit, rows


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def reconcile(parts, mass, es):
    # 按未舍入贡献与独立舍入值的差额排序，每台最多调一分。
    rounded = {k: money(v / mass) for k, v in parts.items()}
    gap = es - sum(rounded.values(), ZERO)
    if gap:
        step = CENT if gap > ZERO else -CENT
        order = sorted(parts, key=lambda k: (step * (rounded[k] * mass - parts[k]), k))
        for key in order:
            rounded[key] += step
            gap -= step
            if not gap:
                break
    if sum(rounded.values(), ZERO) != es:
        raise ValueError("交易台贡献与组合 ES 不平")
    return {k: plain(v) for k, v in rounded.items()}


def calculate(data):
    with localcontext() as ctx:
        # 最多 60 位整数、60 位小数，乘权后最多 120 位小数，另留累加与除法保护位。
        ctx.prec = 300
        ctx.rounding = ROUND_HALF_UP
        confidence, limit, rows = validate(data)
        remaining = mass = ONE - confidence
        parts = dict.fromkeys(sorted(rows[0][3]), ZERO)
        weighted = ZERO
        scenarios = []
        for loss, key, weight, desks in rows:
            used = min(weight, remaining)
            remaining -= used
            weighted += loss * used
            for name, amount in desks.items():
                parts[name] += amount * used
            scenarios.append(dict(id=key, loss=plain(loss), weight=plain(weight),
                                  tail_weight=plain(used)))
        if remaining or sum(parts.values(), ZERO) != weighted:
            raise ValueError("尾部权重或加权损失核对失败")
        es = money(weighted / mass)
        status = "OK"
        if limit is not None:
            boundary = limit * mass
            if weighted > boundary:
                status = "CRITICAL"
            elif weighted == boundary:
                status = "WARNING"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                    confidence=plain(confidence), es_limit=None if limit is None else plain(limit),
                    tail_mass=plain(mass), weighted_tail_loss=plain(weighted),
                    expected_shortfall=plain(es), scenarios=scenarios,
                    desk_contributions=reconcile(parts, mass, es))


def build_demo_data():
    return {"confidence": "0.95", "es_limit": 90000, "scenarios": [
        {"id": "常态", "weight": "0.90", "desks": {"甲": 1200, "乙": 800}},
        {"id": "承压", "weight": "0.08", "desks": {"甲": 50000, "乙": 30000}},
        {"id": "极端", "weight": "0.02", "desks": {"甲": 90000, "乙": 30000}},
    ]}


def cell(value):
    return re.sub(r"([!-/:-@\[-\x60{-~])", r"\\\1", value)


def render_markdown(r):
    limit = r["es_limit"] if r["es_limit"] is not None else "未设置"
    lines = [f"# {TITLE}", "", NOTICE, "", f"置信度与限额均为{POLICY}。",
             "", f"置信度 {r['confidence']}，尾部概率 {r['tail_mass']}，"
             f"尾部加权损失 {r['weighted_tail_loss']}。",
             "", f"**组合 ES {r['expected_shortfall']}**，限额 {limit}，状态 {r['status']}。",
             "按舍入前 ES 判断，等于限额预警，超过限额触发严重提示。",
             "", "## 情景排序与截取", "", "|情景|组合损失|原权重|纳入权重|", "|---|---:|---:|---:|"]
    lines.extend(f"|{cell(x['id'])}|{x['loss']}|{x['weight']}|{x['tail_weight']}|"
                 for x in r["scenarios"])
    lines += ["", "## 交易台贡献", "", "|交易台|调平后贡献|", "|---|---:|"]
    contributions = r["desk_contributions"]
    lines.extend(f"|{cell(k)}|{v}|" for k, v in contributions.items())
    if "合计" in contributions:
        lines.extend(["", f"**交易台贡献合计：{r['expected_shortfall']}**"])
    else:
        lines.append(f"|合计|{r['expected_shortfall']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="超限返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
