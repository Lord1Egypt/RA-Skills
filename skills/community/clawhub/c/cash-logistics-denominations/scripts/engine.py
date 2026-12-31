#!/usr/bin/env python3
"""金库配钞最少捆数规划。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "金库配钞最少捆数规划"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作配钞辅助工具，不构成最终审计结论或出库指令。"
ZERO = D(0)
CENT = D("0.01")
LIMIT = D("1000000000000000000")


def token(raw):
    if len(raw) > 64 or "e" in raw.lower() or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("仅接受长度不超过 64 的普通十进制数")
    return D(raw)


def number(value, key, *, count=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 数值类型无效")
    n = token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or not ZERO <= n <= LIMIT or (positive and not n):
        raise ValueError(f"{key} 超出允许范围")
    if n % (D(1) if count else CENT):
        raise ValueError(f"{key} 必须为整数" if count else f"{key} 金额须精确到分")
    return abs(n).to_integral_value() if count else abs(n)


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅含 {keys}")


def records(data, key, keys):
    rows = data[key]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 32:
        raise ValueError(f"{key} 须有 1 至 32 条记录")
    seen = set()
    for row in rows:
        fields(row, keys)
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", name):
            raise ValueError(f"{key} 标识无效")
        if name in seen:
            raise ValueError(f"{key} 标识重复")
        seen.add(name)
        yield row


def solve(target, stock):
    """按金额保留最小的 (捆数, 各面额负捆数, 各行负捆数)。"""
    faces = list(dict.fromkeys(row[1] for row in stock))
    base = (ZERO,) * len(stock)
    if not target:
        return base
    available = sum((value * qty for _, _, _, qty, value in stock), ZERO)
    if target > available:
        return None
    if target == available:
        return tuple(row[3] for row in stock)

    # 最后一类直接用差额反查，避免为单类大额请求展开全部库存。
    dp = {ZERO: (ZERO, (ZERO,) * len(faces), base)}
    budget = D("2000000")
    best = None
    for i, (_, face, _, qty, value) in enumerate(stock):
        j = faces.index(face)
        remaining = min(qty, target // value)
        last = i == len(stock) - 1
        block = D(1)
        while remaining or last:
            take = min(block, remaining)
            budget -= len(dp)
            if budget < ZERO:
                raise ValueError("超出动态规划计算容量")
            # 金额降序保证每个二进制分组至多使用一次。
            for amount in sorted(dp, reverse=True):
                if last:
                    take, residue = divmod(target - amount, value)
                    if residue or take > remaining:
                        continue
                dest = amount + take * value
                if dest > target:
                    continue
                total, groups, counts = dp[amount]
                candidate = (
                    total + take,
                    groups[:j] + (groups[j] - take,) + groups[j + 1:],
                    counts[:i] + (counts[i] - take,) + counts[i + 1:],
                )
                if last:
                    if best is None or candidate < best:
                        best = candidate
                elif dest not in dp or candidate < dp[dest]:
                    dp[dest] = candidate
                    if len(dp) > 100000:
                        raise ValueError("超出动态规划状态容量")
            if last:
                break
            remaining -= take
            block *= 2
    return None if best is None else tuple(abs(n) for n in best[2])


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        fields(data, "denominations requests")
        stock = []
        for row in records(data, "denominations", "id face_value bundle_size stock"):
            face = number(row["face_value"], "face_value", positive=True)
            size = number(row["bundle_size"], "bundle_size", count=True, positive=True)
            qty = number(row["stock"], "stock", count=True)
            stock.append((row["id"], face, size, qty, face * size))
        stock.sort(key=lambda row: (-row[1], row[0]))
        results = []
        for row in records(data, "requests", "id cash"):
            cash = number(row["cash"], "cash")
            plan = solve(cash, stock)
            items = []
            for i, (name, face, size, qty, value) in enumerate(stock):
                used = ZERO if plan is None else plan[i]
                items.append(dict(id=name, face_value=money(face), bundle_size=int(size),
                                  bundle_value=money(value), stock=int(qty), used=int(used),
                                  unused=int(qty - used), subtotal=money(used * value)))
            results.append(dict(id=row["id"], cash=money(cash),
                                status="CRITICAL" if plan is None else "OK",
                                code="UNREACHABLE" if plan is None else "EXACT",
                                min_bundles=None if plan is None else int(sum(plan, ZERO)),
                                items=items))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数标记为{POLICY}。各请求独立试算，金额单位为元。"]
    for r in report["results"]:
        lines += ["", f"## 请求 {r['id']}（{r['cash']} 元）", "",
                  "**CRITICAL** UNREACHABLE 无法整捆精确配出，未扣库存。"
                  if r["min_bundles"] is None else f"OK EXACT 最少 {r['min_bundles']} 捆。",
                  "", "|编号|面额|张/捆|每捆金额|库存捆数|使用|剩余|小计|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|"]
        lines.extend("|" + "|".join(map(str, item.values())) + "|" for item in r["items"])
    return "\n".join(lines)


def build_demo_data():
    return dict(denominations=[
        dict(id="A", face_value=100, bundle_size=100, stock=2),
        dict(id="B", face_value=50, bundle_size=100, stock=3)],
        requests=[dict(id="甲", cash=25000), dict(id="乙", cash=25100)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=token,
                      parse_int=token, parse_constant=token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="无法配出时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(r["status"] == "CRITICAL" for r in report["results"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
