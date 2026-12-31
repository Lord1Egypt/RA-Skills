#!/usr/bin/env python3
"""无赔款优待等级稳态测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "无赔款优待等级稳态测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计、核保或定价结论。"
ZERO, ONE = D(0), D(1)
SCALE = D(10) ** 18
UNIT = D("0.000000000000000001")


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def numeric_token(token):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", token):
        raise ValueError("数值须为普通十进制，整数最多30位，小数最多18位")
    return D(token)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError(f"{key} 数值无效")
        n = value
    else:
        n = numeric_token(str(value))
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def tier_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,48}", value):
        raise ValueError("等级标识限1至48位汉字、英文字母、数字、下划线或短横线")
    return value


def rows(value, key):
    if not isinstance(value, list) or not 1 <= len(value) <= 32:
        raise ValueError(f"{key} 需要1至32项")
    return value


def model(data):
    fields(data, "claims tiers entry_tier", ("max_increase_pct",))
    probabilities = []
    previous = D(-1)
    for item in rows(data["claims"], "claims"):
        fields(item, "count probability")
        count = number(item["count"], "count")
        p = number(item["probability"], "probability")
        if count != count.to_integral_value() or count <= previous:
            raise ValueError("赔款次数须为严格递增的非负整数")
        if p > ONE:
            raise ValueError("单项概率不得超过1")
        probabilities.append(p)
        previous = count
    if sum(probabilities, ZERO) != ONE:
        raise ValueError("概率合计必须精确等于1")

    tiers = rows(data["tiers"], "tiers")
    index, rates = {}, []
    for row in tiers:
        fields(row, "id multiplier destinations")
        name = tier_id(row["id"])
        if name in index:
            raise ValueError("等级标识重复")
        index[name] = len(index)
        rate = number(row["multiplier"], "multiplier")
        if not rate:
            raise ValueError("保费系数必须为正")
        rates.append(rate)
    entry = tier_id(data["entry_tier"])
    if entry not in index:
        raise ValueError("入口等级不存在")
    matrix = []
    for row in tiers:
        targets = rows(row["destinations"], "destinations")
        if len(targets) != len(probabilities):
            raise ValueError("目的等级须逐项对应赔款次数")
        line = [ZERO] * len(index)
        for target, p in zip(targets, probabilities):
            if tier_id(target) not in index:
                raise ValueError("目的等级不存在")
            line[index[target]] += p
        matrix.append(line)
    return index, rates, entry, matrix


def stationary(matrix):
    """以公共分母返回稳态权重。Bareiss 消元保持所有中间结果为整数。"""
    n = len(matrix)
    a = [[(matrix[j][i] - D(int(i == j))) * SCALE for j in range(n)] + [ZERO]
         for i in range(n - 1)]
    a.append([ONE] * (n + 1))
    previous = ONE
    for k in range(n):
        pivot = max(range(k, n), key=lambda i: abs(a[i][k]))
        if not a[pivot][k]:
            raise ValueError("稳态解不唯一")
        a[k], a[pivot] = a[pivot], a[k]
        for i in range(k + 1, n):
            for j in range(k + 1, n + 1):
                a[i][j] = (a[k][k] * a[i][j] - a[i][k] * a[k][j]) / previous
            a[i][k] = ZERO
        previous = a[k][k]

    denominator = abs(previous)
    weights = [ZERO] * n
    for i in reversed(range(n)):
        known = sum((a[i][j] * weights[j] for j in range(i + 1, n)), ZERO)
        weights[i] = (denominator * a[i][n] - known) / a[i][i]
    if (min(weights) < ZERO or sum(weights, ZERO) != denominator or
            any(sum((weights[j] * matrix[j][i] for j in range(n)), ZERO) != weights[i]
                for i in range(n))):
        raise ValueError("稳态平衡校验失败")
    return weights, denominator


def show(value):
    rounded = value.quantize(UNIT, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        # 32 阶子式绝对值不超过 32! × 10^576，预留两个子式乘积及回代空间。
        ctx.prec = 1500
        ctx.rounding = ROUND_HALF_UP
        index, rates, entry, matrix = model(data)
        limit = number(data["max_increase_pct"], "max_increase_pct") if "max_increase_pct" in data else None
        weights, total = stationary(matrix)
        mean_num = sum((w * m for w, m in zip(weights, rates)), ZERO)
        base = rates[index[entry]]
        delta = mean_num - base * total
        alerts = []
        if limit is not None and delta * D(100) > limit * base * total:
            alerts.append(dict(level="CRITICAL", code="INCREASE_LIMIT",
                               message="长期平均保费系数相对入口的涨幅超过拟议上限（按未舍入值判断）。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, entry_tier=entry,
                    entry_multiplier=show(base), tier_order=list(index),
                    multipliers=list(map(show, rates)),
                    transition_matrix=[list(map(show, line)) for line in matrix],
                    stationary=[show(w / total) for w in weights],
                    mean_multiplier=show(mean_num / total), change=show(delta / total),
                    change_pct=show(delta * D(100) / (base * total)),
                    max_increase_pct=None if limit is None else show(limit), alerts=alerts)


def build_demo_data():
    return dict(entry_tier="标准", max_increase_pct=2,
                claims=[dict(count=0, probability="0.8"), dict(count=1, probability="0.15"),
                        dict(count=2, probability="0.05")],
                tiers=[dict(id="优待", multiplier="0.9", destinations=["优待", "标准", "加费"]),
                       dict(id="标准", multiplier=1, destinations=["优待", "加费", "加费"]),
                       dict(id="加费", multiplier=3, destinations=["标准", "加费", "加费"])])


def render_markdown(r):
    names = ["`" + name + "`" for name in r["tier_order"]]
    limit = r["max_increase_pct"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"模型参数及涨幅上限均为{POLICY}。",
             "", f"入口等级 `{r['entry_tier']}`，系数 {r['entry_multiplier']}。"
             f"长期平均系数 **{r['mean_multiplier']}**，差额 {r['change']}，相对变化 {r['change_pct']}%。",
             "", "涨幅上限：" + ("未设置" if limit is None else limit + "%"),
             "", "## 风险提示", ""]
    lines.extend([f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"]] or ["无预警。"])
    lines += ["", "## 稳态分布与转移矩阵", "", "右侧各列为从当前等级转入对应等级的概率。", "",
              "|当前等级|系数|稳态概率|" + "|".join(names) + "|", "|---|" + "---:|" * (2 + len(names))]
    for name, rate, weight, row in zip(names, r["multipliers"], r["stationary"], r["transition_matrix"]):
        lines.append("|" + "|".join([name, rate, weight, *row]) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=numeric_token, parse_int=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
