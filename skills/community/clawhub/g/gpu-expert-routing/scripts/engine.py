#!/usr/bin/env python3
"""稀疏专家路由溢出核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "稀疏专家路由溢出核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论。"
ZERO = D(0)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.as_tuple().exponent < -36 or value.adjusted() >= 36:
            raise ValueError(f"{key} 数值越界")
        value = format(value, "f")
    raw = str(value)
    if "e" in raw.lower() or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,35})(?:\.[0-9]{1,36})?", raw):
        raise ValueError(f"{key} 须用普通十进制，整数和小数部分各最多 36 位")
    return D(raw) or ZERO


def parse_number(raw):
    return number(raw, "JSON 数字")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 对象有重复字段")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=parse_number,
                      parse_int=parse_number, parse_constant=parse_number,
                      object_pairs_hook=unique_object)


def fields(obj, expected):
    if not isinstance(obj, dict) or obj.keys() != set(expected.split()):
        raise ValueError(f"必须且仅可包含字段 {expected}")


def records(value, key):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{key} 必须为非空数组")
    return value


def token_id(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError("token_id 不能为空、含首尾空白或非法字符")
    return value


def collect(tokens, count):
    groups = {}
    ids = set()
    assignments = ZERO
    for item in records(tokens, "tokens"):
        fields(item, "token_id routes")
        tid = token_id(item["token_id"])
        if tid in ids:
            raise ValueError("token_id 重复")
        ids.add(tid)
        seen = set()
        total = ZERO
        for route in records(item["routes"], "routes"):
            fields(route, "expert_id weight")
            eid = number(route["expert_id"], "expert_id")
            if eid != eid.to_integral_value() or not ZERO <= eid < count:
                raise ValueError("expert_id 必须为从 0 起算的有效整数索引")
            if eid in seen:
                raise ValueError("同一令牌存在重复专家路由")
            seen.add(eid)
            weight = number(route["weight"], "weight")
            if not ZERO <= weight <= 1:
                raise ValueError("weight 必须在 [0,1] 内")
            groups.setdefault(eid, []).append((weight, tid))
            total += weight
            assignments += 1
        if total != 1:
            raise ValueError("每个令牌的 weight 之和必须精确为 1")
    return groups, ids, assignments


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        fields(data, "expert_count capacity_factor tokens")
        count = number(data["expert_count"], "expert_count")
        factor = number(data["capacity_factor"], "capacity_factor")
        if count <= ZERO or count != count.to_integral_value() or factor <= ZERO:
            raise ValueError("expert_count 须为正整数，capacity_factor 须为正数")
        groups, lost, assignments = collect(data["tokens"], count)
        # 用精确余数判断是否进位，避免循环小数在整数边界误判。
        slots, remainder = divmod(assignments * factor, count)
        if remainder:
            slots += 1
        experts = []
        mass = dropped = ZERO
        for eid, routes in sorted(groups.items()):
            routes.sort(key=lambda pair: (-pair[0], pair[1]))
            kept_ids, dropped_ids = [], []
            for weight, tid in routes:
                if D(len(kept_ids)) < slots:
                    kept_ids.append(tid)
                    lost.discard(tid)
                else:
                    dropped_ids.append(tid)
                    dropped += 1
                    mass += weight
            experts.append(dict(expert_id=int(eid), kept_tokens=kept_ids, dropped_tokens=dropped_ids))
        return dict(skill_id="499_gpu_expert_routing", policy=POLICY, disclaimer=NOTICE,
                    status="CRITICAL" if lost else "WARNING" if dropped else "OK",
                    expert_count=int(count), capacity_factor=format(factor.normalize(), "f"),
                    assignments=int(assignments), slots_per_expert=int(slots),
                    dropped_routes=int(dropped),
                    dropped_gate_mass=format(mass.quantize(D("0.000001"), rounding=ROUND_HALF_UP), "f"),
                    unrouted_tokens=sorted(lost), experts=experts)


def build_demo_data():
    return dict(expert_count=3, capacity_factor="1", tokens=[
        dict(token_id="T03", routes=[dict(expert_id=0, weight=1)]),
        dict(token_id="T01", routes=[dict(expert_id=0, weight=1)]),
        dict(token_id="T02", routes=[dict(expert_id=0, weight="0.6"),
                                     dict(expert_id=1, weight="0.4")]),
        dict(token_id="T04", routes=[dict(expert_id=0, weight=1)])])


def display_ids(ids):
    # 先标明每个 ID 的边界，再转义 Markdown，避免与分隔符或空名单混淆。
    quoted = (json.dumps(tid, ensure_ascii=False) for tid in ids)
    return "、".join(re.sub(r"([\\|<>*&_\x60\[\]~!])", r"\\\1", s) for s in quoted) or "无"


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], f"容量系数与告警分级均为{r['policy']}。",
             "", f"## 核算结果 · {r['status']}", "",
             f"- 专家数 {r['expert_count']}，容量系数 {r['capacity_factor']}，"
             f"候选路由 {r['assignments']} 条，每位专家 {r['slots_per_expert']} 个槽位。",
             f"- 丢弃 {r['dropped_routes']} 条，丢弃门控权重合计 {r['dropped_gate_mass']}。",
             f"- 无存活路由的令牌：{display_ids(r['unrouted_tokens'])}",
             "", "## 收到候选路由的专家", "", "|专家索引|保留令牌|丢弃令牌|", "|---:|---|---|"]
    for row in r["experts"]:
        lines.append(f"|{row['expert_id']}|{display_ids(row['kept_tokens'])}|"
                     f"{display_ids(row['dropped_tokens'])}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
