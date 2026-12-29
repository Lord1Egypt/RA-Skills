#!/usr/bin/env python3
"""分层债务超额抵押测试与补救。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分层债务超额抵押测试与补救"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或付款指令。"
ZERO = D(0)
ONE = D(1)


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,8})?", raw):
        raise ValueError("仅接受普通十进制，整数部分最多18位，小数最多8位")
    return D(raw)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -8 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 18:
            raise ValueError(f"{field} 数值超限")
        n = value
    else:
        n = decimal_token(str(value))
    if n < ZERO:
        raise ValueError(f"{field} 不得为负")
    return n or ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须恰含字段 {names}")


def validate(data):
    fields(data, "adjusted_par available_interest tranches")
    par = number(data["adjusted_par"], "adjusted_par")
    cash = number(data["available_interest"], "available_interest")
    rows = data["tranches"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("tranches 须为含 1 至 1000 层的数组")
    ids, ranks, ordered = set(), set(), []
    for row in rows:
        fields(row, "id priority balance k")
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[\w.-]{1,64}", name):
            raise ValueError("id 须为 1 至 64 个字母、数字、下划线、点或短横线")
        rank = number(row["priority"], "priority")
        if not rank or rank != rank.to_integral_value(rounding=ROUND_HALF_UP):
            raise ValueError("priority 须为正整数")
        if name in ids or rank in ranks:
            raise ValueError("id 或 priority 重复")
        ids.add(name)
        ranks.add(rank)
        k = number(row["k"], "k")
        if not k:
            raise ValueError("k 须大于零")
        ordered.append((rank, name, number(row["balance"], "balance"), k))
    return par, cash, sorted(ordered)


def show(n, denominator=ONE):
    # 输入边界内，两个不同的累计偿还目标至少相差 10^-60。
    value = (n / denominator).quantize(D("1e-64"), rounding=ROUND_HALF_UP)
    return format(value, "f").rstrip("0").rstrip(".") if value else "0"


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        par, cash, layers = validate(data)
        tests = []
        closing = []
        level = "OK"
        # 已偿总额 paid / den。每次直接重设为累计目标或现金上限，
        # 避免循环小数舍入影响下层比较，也避免分母逐层累乘。
        paid, den = ZERO, ONE
        prefix = ZERO
        offset = ZERO
        senior = 0
        for index, (rank, name, balance, k) in enumerate(layers):
            prefix += balance
            before = prefix * den - paid
            target = prefix * k - par
            old, base = paid, den
            status = "OK"
            if target * den > paid * k:
                if target > cash * k:
                    paid, den = cash, ONE
                    status = level = "CRITICAL"
                else:
                    paid, den = target, k
                    status = "WARNING"
                    if level == "OK":
                        level = status

            # 累计偿还额按原始本金区间分摊，游标只向次级移动。
            closing.append(dict(id=name, priority=int(rank), balance=show(balance)))
            payments = []
            while senior <= index:
                _, recipient, principal, _ = layers[senior]
                end = offset + principal
                left = max(offset * base, old)
                right = min(end * den, paid)
                amount = right * base - left * den
                if amount > ZERO:
                    payments.append(dict(id=recipient, amount=show(amount, den * base)))
                    closing[senior]["balance"] = show(end * den - right, den)
                if end * den > paid:
                    break
                offset = end
                senior += 1

            tests.append(dict(
                id=name, priority=int(rank), k=show(k), status=status,
                debt_before=show(before, base), diverted=show(paid * base - old * den, den * base),
                payments=payments, debt_after=show(prefix * den - paid, den),
                interest_after=show(cash * den - paid, den),
                unresolved_deficit=show(max(ZERO, target * den - paid * k), k * den)))
        return dict(policy=POLICY, disclaimer=NOTICE, status=level, adjusted_par=show(par),
                    available_interest=show(cash), tests=tests, closing_tranches=closing,
                    total_diverted=show(paid, den), distributable_cash=show(cash * den - paid, den))


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"测试倍数均为{r['policy']}。",
             f"调整后资产面值 {r['adjusted_par']}，可用利息 {r['available_interest']}，总体 {r['status']}。",
             "", "## 逐层测试", "", "|顺位|分层|倍数|测试前累计债务|转付|偿还明细|测试后累计债务|剩余利息|未补足还本额|状态|",
             "|---:|---|---:|---:|---:|---|---:|---:|---:|---|"]
    for t in r["tests"]:
        detail = "、".join(f"`{p['id']}` {p['amount']}" for p in t["payments"]) or "无"
        lines.append(f"|{t['priority']}|`{t['id']}`|{t['k']}|{t['debt_before']}|{t['diverted']}|"
                     f"{detail}|{t['debt_after']}|{t['interest_after']}|{t['unresolved_deficit']}|{t['status']}|")
    lines.extend(["", "## 期末本金", ""])
    lines.extend(f"- `{t['id']}`　{t['balance']}" for t in r["closing_tranches"])
    lines.extend(["", f"合计转付 {r['total_diverted']}，可分配现金 {r['distributable_cash']}。"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def demo():
    return dict(adjusted_par=990000, available_interest=60000, tranches=[
        dict(id="A", priority=1, balance=720000, k="1.3"),
        dict(id="B", priority=2, balance=140000, k="1.2"),
        dict(id="C", priority=3, balance=120000, k="1.1")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在未补足缺口时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_int=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique_object)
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
