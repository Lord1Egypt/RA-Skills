#!/usr/bin/env python3
"""基于两期原始样本的分箱漂移审计。"""

import argparse
from bisect import bisect_left
from collections import Counter
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "机器学习特征库 PSI 群体稳定性指数、CSI 特征漂移与分箱缺失突变确定性审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助定位漂移线索，不构成最终审计结论。"
_DECIMAL_CONTEXT = Context(prec=80, rounding=ROUND_HALF_UP)
ZERO = D(0)
DEFAULTS = dict(warn="0.10", critical="0.25", missing_pp="5", shift_pct="20",
                epsilon="0.000001")
LEVELS = ("OK", "WARN", "CRITICAL")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError(f"字段缺失或多余，必填 {', '.join(required) or '无'}，可选 {', '.join(optional) or '无'}")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, D, int)):
        raise ValueError("需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,12})?", value):
        raise ValueError("十进制字符串格式不正确")
    n = D(value)
    if not n.is_finite() or n.copy_abs() > D("1e15") or n.as_tuple().exponent < -12:
        raise ValueError("数值绝对值不得超过 10 的 15 次方，最多 12 位小数")
    return n if n else ZERO


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w.-]{1,64}", value):
        raise ValueError("标识或类别须为 1 至 64 个字母、数字、下划线、点或短横线")
    return value


def settings(obj):
    with localcontext(_DECIMAL_CONTEXT):
        fields(obj, (), DEFAULTS)
        p = {k: number(obj.get(k, v)) for k, v in DEFAULTS.items()}
        if not (ZERO < p["warn"] < p["critical"] and ZERO < p["epsilon"] < 1
                and ZERO < p["missing_pp"] <= 100 and p["shift_pct"] > ZERO):
            raise ValueError("阈值或平滑参数范围冲突")
        return p


def quantile(values, q):
    pos = D(len(values) - 1) * q
    i = int(pos)
    return values[i] + (values[min(i + 1, len(values) - 1)] - values[i]) * (pos - i)


def boundaries(row, baseline):
    if "cuts" not in row:
        return sorted({quantile(baseline, D(i) / 10) for i in range(1, 10)}) if baseline else []
    cuts = row["cuts"]
    if not isinstance(cuts, list) or not 1 <= len(cuts) <= 100:
        raise ValueError("cuts 需为 1 至 100 个切点")
    result = list(map(number, cuts))
    if any(a >= b for a, b in zip(result, result[1:])):
        raise ValueError("切点必须严格递增")
    return result


def grade(index, policy):
    if index >= policy["critical"]:
        return "SEVERE_DRIFT", "CRITICAL"
    if index >= policy["warn"]:
        return "MODERATE_DRIFT", "WARN"
    return "STABLE", "OK"


def distribution(labels, expected, actual, epsilon):
    # 仅替换零频率，再分别归一。原始整数累计频数用于 KS。
    totals = [sum(counts.values(), ZERO) for counts in (expected, actual)]
    # 保留保护位，统一比值方向与累加顺序，避免换期或重命名打破并列。
    with localcontext(_DECIMAL_CONTEXT) as work:
        work.prec = 128
        weights = []
        for counts, total in zip((expected, actual), totals):
            denom = total * (1 + epsilon * (len(labels) - len(counts)))
            weights.append([(D(counts[k]) or epsilon * total) / denom for k in labels])
        terms = []
        for e, a in zip(*weights):
            low, high = sorted((e, a))
            terms.append((high - low) * (high / low).ln())
        index = sum(sorted(terms), ZERO)

    # 回到 80 位计算精度。KS 和并列时的首箱均按原箱序确定。
    ce = ca = max_gap = ZERO
    bins = []
    for k, e, a, term in zip(labels, *weights, terms):
        ce += expected[k]
        ca += actual[k]
        max_gap = max(max_gap, abs(ca * totals[0] - ce * totals[1]))
        bins.append(dict(bin=k, expected=expected[k], actual=actual[k],
                         expected_pct=+e, actual_pct=+a, contribution=+term))
    return +index, max_gap / (totals[0] * totals[1]), bins


def numeric_stats(expected, actual, limit, signals):
    result = {}
    for name in ("mean", "iqr"):
        # 均值保留分子与分母，避免循环小数在阈值处误报或漏报。
        def parts(values):
            if not values:
                return None, D(1)
            if name == "mean":
                return sum(values, ZERO), D(len(values))
            return quantile(values, D("0.75")) - quantile(values, D("0.25")), D(1)

        e, ne = parts(expected)
        a, na = parts(actual)
        shift = None
        if e is not None and a is not None:
            delta = (a * ne - e * na) * 100
            base = abs(e) * na
            if base:
                shift = delta / base
                if abs(delta) >= limit * base:
                    signals.append(name.upper() + "_SHIFT")
            elif delta:
                signals.append(name.upper() + "_FROM_ZERO")
            else:
                shift = ZERO
        result[name] = dict(expected=None if e is None else e / ne,
                            actual=None if a is None else a / na, shift_pct=shift)
    return result


def audit(row, policy):
    fields(row, ("id", "kind", "expected", "actual"), ("cuts",))
    key = label(row["id"])
    kind = row["kind"]
    if kind not in ("score", "numeric", "categorical"):
        raise ValueError("kind 无效")
    categorical = kind == "categorical"
    if categorical and "cuts" in row:
        raise ValueError("类别不允许指定切点")
    samples = []
    missing = []
    sizes = []
    convert = label if categorical else number
    for side in ("expected", "actual"):
        raw = row[side]
        if not isinstance(raw, list) or not 1 <= len(raw) <= 100000:
            raise ValueError(f"{side} 需为 1 至 100000 条样本")
        samples.append(sorted(convert(v) for v in raw if v is not None))
        sizes.append(D(len(raw)))
        missing.append(len(raw) - len(samples[-1]))

    e, a = samples
    signals = []
    ne, na = sizes
    change = (missing[1] * ne - missing[0] * na) * 100
    if change >= policy["missing_pp"] * ne * na:
        signals.append("MISSING_SPIKE")
    if not e or not a:
        signals.append("ALL_MISSING")
    unseen = []
    cuts = []
    stats = None
    if categorical:
        labels = sorted(set(e).union(a))
        if len(labels) > 1000:
            raise ValueError("合并类别数超过 1000")
        unseen = sorted(set(a).difference(e))
        if unseen:
            signals.append("UNSEEN_LEVEL")
        counts = [Counter(values) for values in samples]
    else:
        cuts = boundaries(row, e)
        labels = list(range(len(cuts) + 1))
        counts = [Counter(bisect_left(cuts, v) for v in values) for values in samples]
        stats = numeric_stats(e, a, policy["shift_pct"], signals)
    if any(missing):
        labels.append(None)
        for c, n in zip(counts, missing):
            if n:
                c[None] = n
    index, ks, bins = distribution(labels, *counts, policy["epsilon"])
    drift, level = grade(index, policy)
    if signals and level == "OK":
        level = "WARN"
    top = None
    top_kind = "none"
    if index:
        top = max(bins, key=lambda b: b["contribution"])["bin"]
        top_kind = "missing" if top is None else ("category" if categorical else "interval")
    return dict(id=key, kind=kind, metric="PSI" if kind == "score" else "CSI",
                index=index, grade=drift, level=level, ks=ks, cuts=cuts, bins=bins,
                missing_expected=missing[0] / ne, missing_actual=missing[1] / na,
                missing_delta_pp=change / (ne * na), unseen=unseen, stats=stats,
                signals=signals, top_bin=top, top_bin_kind=top_kind)


def fixed(n):
    with localcontext(_DECIMAL_CONTEXT):
        rounded = n.quantize(D("1e-18"))
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    with localcontext(_DECIMAL_CONTEXT):
        fields(data, ("features",), ("policy",))
        p = settings(data.get("policy", {}))
        rows = data["features"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 500:
            raise ValueError("features 需为 1 至 500 项")
        results = [audit(row, p) for row in rows]
        if len({r["id"] for r in results}) != len(results):
            raise ValueError("重复特征 ID")
        results.sort(key=lambda r: (-LEVELS.index(r["level"]), -r["index"], r["id"]))
        return dict(title=TITLE, policy_status=POLICY, policy=p, disclaimer=NOTICE,
                    level=results[0]["level"], results=results)


def demo():
    return dict(features=[
        dict(id="模型评分", kind="score", cuts=[600], expected=[550, 650] * 5,
             actual=[550] * 7 + [650] * 3),
        dict(id="设备类型", kind="categorical", expected=["A", "B"] * 5,
             actual=["A"] * 6 + ["C", "C", None, None]),
        dict(id="运行时长", kind="numeric", expected=[2, 4, 6, 8], actual=[2, 4, 6, 8])])


def md_label(value):
    return str(value).replace("_", r"\_")


def markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"策略 {POLICY}。综合等级 **{report['level']}**。",
             f"预警线 {fixed(p['warn'])}，严重线 {fixed(p['critical'])}，"
             f"缺失增幅 {fixed(p['missing_pp'])} 个百分点，统计量偏移 {fixed(p['shift_pct'])}%，"
             f"平滑值 {fixed(p['epsilon'])}。", "", "## 漂移排查顺序", "",
             "|标识|指标|指数|分级|等级|KS|缺失增幅（百分点）|",
             "|---|---|---:|---|---|---:|---:|"]
    for r in report["results"]:
        lines.append(f"|{md_label(r['id'])}|{r['metric']}|{fixed(r['index'])}|{r['grade']}|"
                     f"{r['level']}|{fixed(r['ks'])}|{fixed(r['missing_delta_pp'])}|")
    for r in report["results"]:
        top = r["top_bin"]
        if r["top_bin_kind"] == "none":
            top = "无"
        elif r["top_bin_kind"] == "missing":
            top = "缺失箱（null）"
        elif r["top_bin_kind"] == "category":
            top = f"类别「{md_label(top)}」"
        lines += ["", f"### {md_label(r['id'])}", "", f"最大贡献箱 {top}。排查信号 {', '.join(r['signals']) or '无'}。",
                  f"缺失率 {fixed(r['missing_expected'])} → {fixed(r['missing_actual'])}。"
                  f"新增类别 {', '.join(map(md_label, r['unseen'])) or '无'}。"]
        if r["stats"]:
            lines.append("右闭切点（箱号从 0 起） " + (", ".join(map(fixed, r["cuts"])) or "无"))
            for name, title in (("mean", "均值"), ("iqr", "四分位距")):
                s = r["stats"][name]
                values = ["不可用" if v is None else fixed(v) for v in s.values()]
                lines.append(f"- {title} {values[0]} → {values[1]}，变化（%）{values[2]}")
        lines += ["", "|箱或类别|基准数|生产数|基准平滑占比|生产平滑占比|贡献|",
                  "|---|---:|---:|---:|---:|---:|"]
        for b in r["bins"]:
            k = "缺失箱（null）" if b["bin"] is None else md_label(b["bin"])
            lines.append(f"|{k}|{b['expected']}|{b['actual']}|{fixed(b['expected_pct'])}|"
                         f"{fixed(b['actual_pct'])}|{fixed(b['contribution'])}|")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def invalid_constant(_):
    raise ValueError("不允许非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重漂移时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if str(args.input) == "-" else args.input.read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=D, parse_int=D,
                              parse_constant=invalid_constant, object_pairs_hook=unique)
        report = calculate(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, default=fixed, ensure_ascii=False, indent=2, allow_nan=False))
        return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
