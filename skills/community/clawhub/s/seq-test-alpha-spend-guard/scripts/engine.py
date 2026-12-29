#!/usr/bin/env python3
"""双侧序贯试验的离散观察边界与早停审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from functools import lru_cache
from pathlib import Path

TITLE = "序贯实验（Sequential Testing）Alpha 消耗函数（O'Brien-Fleming / Pocock）防偷看早停核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为统计核验辅助工具，非最终审计或临床决策。条件功效假设当前效应延续至计划终点。"
ZERO, ONE = D(0), D(1)
NAIVE = D("1.96")
UNIT = D("0.000000000001")
SCALE = D("0.3989422804_0143267793_9946059934_3818684759")


def fixed(x):
    return format(x.normalize(), "f") if x else "0"


def rounded(x):
    return x.quantize(UNIT, rounding=ROUND_HALF_UP)


def density(x):
    return SCALE * (-x * x / 2).exp()


def tail(x):
    """标准正态右尾。中心用正项级数，远尾用 Mills 比连分式。"""
    if x < 0:
        return ONE - tail(-x)
    if x > 24:
        return ZERO  # 低于本设计最小增量和报告精度
    if x >= 7:
        r = ZERO
        for k in range(64, 0, -1):
            r = D(k) / (x + r)
        return density(x) / (x + r)
    term = total = x
    square = x * x
    k = 3
    while term > D("1e-38"):
        term *= square / k
        total += term
        k += 2
    return D("0.5") - total * density(x)


def quantile(p):
    """正右尾分位数。"""
    lo, hi = ZERO, D(20)
    for _ in range(104):
        mid = (lo + hi) / 2
        if tail(mid) > p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


@lru_cache(maxsize=1)
def gauss_rule():
    # 16 点 Gauss-Legendre 正根初值，递推求根和权重。
    nodes = []
    for start in ("0.095", "0.282", "0.458", "0.618", "0.755", "0.866", "0.945", "0.989"):
        x = D(start)
        for _ in range(10):
            a, b = ONE, x
            for k in range(2, 17):
                a, b = b, ((2*k-1)*x*b - (k-1)*a) / k
            derivative = 16 * (a - x*b) / (ONE - x*x)
            step = b / derivative
            x -= step
            if abs(step) < D("1e-35"):
                break
        weight = 2 / ((ONE - x*x)*derivative*derivative)
        nodes.extend([(x, weight), (-x, weight)])
    return tuple(nodes)


def survivors(previous, bound, sd):
    """布朗运动 B(t) 在此前均未越界的无条件密度，利用对称性仅保存正半轴。"""
    panels = int(bound / D("0.75")) + 1
    half = bound / (2 * panels)
    result = []
    for i in range(panels):
        for node, weight in gauss_rule():
            x = (2*i + 1 + node) * half
            value = sum(w * (density((x-y)/sd) + density((x+y)/sd))
                        for y, w in previous)
            result.append((x, value * weight * half / sd))
    return result


def crossing_bound(previous, sd, target, t):
    # 正侧首次越界概率为增量的一半。带区间保护的 Newton 迭代。
    lo, hi = ZERO, D(20) * t.sqrt()
    b = quantile(target) * t.sqrt()
    for _ in range(80):
        prob = slope = ZERO
        for y, w in previous:
            left, right = (b-y)/sd, (b+y)/sd
            prob += w * (tail(left) + tail(right))
            slope += w * (density(left) + density(right))
        if abs(prob-target) <= target * D("1e-21"):
            return b
        if prob > target:
            lo = b
        else:
            hi = b
        candidate = b + (prob-target)*sd/slope if slope else lo
        b = candidate if lo < candidate < hi else (lo+hi)/2
    raise ValueError("边界求解未收敛")


@lru_cache(maxsize=32)
def design(method, alpha, times):
    z = quantile(alpha / 2)
    previous = [(ZERO, D("0.5"))]  # 对称展开后为原点单位质量
    last_t = spent = ZERO
    rows = []
    for t in times:
        root = t.sqrt()
        sd = (t-last_t).sqrt()
        if t == ONE:
            cumulative = alpha
        elif method == "obf":
            cumulative = 2 * tail(z/root)
        else:
            cumulative = alpha * (ONE + (ONE.exp()-ONE)*t).ln()
        delta = cumulative - spent
        if not last_t:
            bound = z if method == "obf" else root * quantile(delta/2)
        else:
            bound = crossing_bound(previous, sd, delta/2, t)
        rows.append((cumulative, delta, rounded(bound/root)))
        if t < ONE:
            previous = survivors(previous, bound, sd)
        last_t, spent = t, cumulative
    return tuple(rows)


def power(z, t, final_z):
    mean = abs(z) / t.sqrt()
    sd = (ONE-t).sqrt()
    return rounded(tail((final_z-mean)/sd) + tail((final_z+mean)/sd))


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(v, name, low, high):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{name} 需要十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,12})?", v):
        raise ValueError(f"{name} 格式无效")
    x = D(v)
    if not x.is_finite() or not low <= x <= high or x.as_tuple().exponent < -12:
        raise ValueError(f"{name} 超出范围或精度")
    return x or ZERO


def count(v):
    if type(v) is not int or not 1 <= v <= 1000000000:
        raise ValueError("样本数须为 1 至 1000000000 的整数")
    return v


def validate(data):
    fields(data, "n_max looks", "method alpha futility_threshold")
    maximum = count(data["n_max"])
    method = data.get("method", "obf")
    if method not in ("obf", "pocock"):
        raise ValueError("method 限 obf 或 pocock")
    alpha = number(data.get("alpha", "0.05"), "alpha", D("0.001"), D("0.2"))
    cutoff = number(data.get("futility_threshold", "0.2"), "futility_threshold", ZERO, ONE)
    looks = data["looks"]
    if not isinstance(looks, list) or not 1 <= len(looks) <= 20:
        raise ValueError("looks 须有 1 至 20 项")
    ids, rows = set(), []
    last = 0
    closed = False
    for row in looks:
        fields(row, "id n", "z action extend_to")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,31}", key) or key in ids:
            raise ValueError("id 无效或重复")
        ids.add(key)
        n = count(row["n"])
        if n > maximum or D(n-last)*20 < maximum:
            raise ValueError("观察须递增、间隔至少为总样本的 5% 且不得超过 n_max")
        last = n
        action = row.get("action", "continue")
        if action not in ("continue", "success", "futility", "extend"):
            raise ValueError("action 无效")
        if ("extend_to" in row) != (action == "extend"):
            raise ValueError("extend 与 extend_to 须配对")
        if action == "extend" and count(row["extend_to"]) <= maximum:
            raise ValueError("extend_to 必须超过 n_max")
        if "z" in row:
            if closed:
                raise ValueError("计划空档或停止决定之后不可再有观测")
            z = number(row["z"], "z", -20, 20)
            closed = action != "continue"
        else:
            if "action" in row:
                raise ValueError("决定缺少 z")
            closed, z, action = True, None, None
        rows.append((key, n, D(n)/maximum, z, action, row.get("extend_to")))
    if last != maximum:
        raise ValueError("计划须包含 n_max 终点")
    return maximum, method, alpha, cutoff, rows


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        maximum, method, alpha, cutoff, rows = validate(data)
        plan = design(method, alpha, tuple(r[2] for r in rows))
        alerts, results = [], []
        for (key, n, t, z, action, extension), (spent, delta, boundary) in zip(rows, plan):
            result = dict(id=key, n=n, t=fixed(rounded(t)), alpha_spent=fixed(spent),
                          alpha_increment=fixed(delta), critical_z=fixed(boundary),
                          z=None, action=action, extend_to=extension, naive_pass=None,
                          sequential_pass=None, conditional_power=None, futility_eligible=None)
            results.append(result)
            if z is None:
                continue
            naive, passed = abs(z) >= NAIVE, abs(z) >= boundary
            result.update(z=fixed(z), naive_pass=naive, sequential_pass=passed)
            eligible = False
            if t < ONE:
                cp = power(z, t, plan[-1][2])
                eligible = not passed and cp <= cutoff
                result.update(conditional_power=fixed(cp), futility_eligible=eligible)

            def alert(level, code, message):
                alerts.append(dict(id=key, level=level, code=code, message=message))

            if action == "extend":
                alert("CRITICAL", "SAMPLE_EXTENSION", "超计划扩样，原边界不能直接沿用。")
            if action == "success" and not passed:
                if naive and t < ONE:
                    alert("CRITICAL", "PEEKING", "仅通过固定门槛，提前宣告成功有假阳性风险。")
                else:
                    alert("CRITICAL", "INVALID_SUCCESS", "宣告成功未达到序贯门槛。")
            elif naive and not passed and t < ONE:
                alert("WARNING", "NAIVE_ONLY", "仅通过固定门槛，不能据此提前宣告成功。")
            if action == "futility" and not eligible:
                alert("CRITICAL", "INVALID_FUTILITY", "未满足期中无效早停条件。")
            elif eligible and action == "continue":
                alert("WARNING", "LOW_POWER", "条件功效偏低，可复核无效早停。")
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, method=method,
                    n_max=maximum, alpha=fixed(alpha), naive_z=fixed(NAIVE),
                    futility_threshold=fixed(cutoff), looks=results, alerts=alerts)


def build_demo_data():
    return dict(n_max=1000, looks=[dict(id="L1", n=250, z="0.1"),
                                  dict(id="L2", n=500, z="2.1", action="success"),
                                  dict(id="L3", n=1000)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"观察计划与阈值均为{POLICY}。方法 {r['method']}，最大样本 {r['n_max']}，"
             f"双侧 α {r['alpha']}，固定 Z {r['naive_z']}，无效阈值 {r['futility_threshold']}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['id']} {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 观察计划与核验", "",
              "|编号|样本|信息比例|累计 α|新增 α|临界 Z|观测 Z|决定|扩至|固定通过|序贯通过|条件功效|可无效早停|",
              "|" + "---|"*13]
    actions = {"continue": "观察", "success": "成功", "extend": "扩样", "futility": "无效早停"}

    def cell(key, value):
        if value is None:
            return "—"
        if isinstance(value, bool):
            return "是" if value else "否"
        if key == "action":
            return actions[value]
        return str(value)

    for row in r["looks"]:
        lines.append("|" + "|".join(cell(k, v) for k, v in row.items()) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限值")


def parse_decimal(token):
    if "e" in token.lower():
        raise ValueError("禁止科学计数法")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_decimal,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, json.JSONDecodeError):
        print("[ERROR] 无法读取有效 UTF-8 JSON 或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
