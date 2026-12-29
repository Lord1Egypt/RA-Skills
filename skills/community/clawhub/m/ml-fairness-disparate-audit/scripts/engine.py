#!/usr/bin/env python3
"""二分类评分模型公平性审计与阈值模拟。"""

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "AI/风控模型算法公平性（人口统计学均等、均等赔率与 80% 不利影响红线）确定性审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供 AI 治理辅助审计，非最终审计结论，不构成法律认定。"
ZERO = D(0)
DIR_LIMIT = D("0.80")
ODDS_LIMIT = D("0.10")
METRICS = ("accuracy", "dir", "demographic_parity_diff", "equalized_odds_diff")
# 除 Cf 外还需拦截默认可忽略的组合符、填充符、变体选择符及保留码位。
IGNORABLE = re.compile(
    r"[\u034f\u115f-\u1160\u17b4-\u17b5\u180b-\u180f\u2065\u3164"
    r"\ufe00-\ufe0f\uffa0\ufff0-\ufff8\U000e0000-\U000e0fff]"
)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def identifier(value):
    if (not isinstance(value, str) or not 1 <= len(value) <= 80 or value.strip() != value
            or IGNORABLE.search(value)
            or any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in value)):
        raise ValueError("标识须为 1 至 80 字符，禁止首尾空白、控制符、格式符、"
                         "默认可忽略字符、行段分隔符和代理码")
    return value


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅支持普通十进制，整数最多 18 位，小数最多 12 位")
    return D(raw) or ZERO


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 数值无效")
        value = format(value, "f")
    n = token(str(value))
    if key == "count":
        valid = n >= 1 and n == n.to_integral_value(rounding=ROUND_HALF_UP)
    elif key == "label":
        valid = n in (ZERO, D(1))
    else:
        valid = ZERO <= n <= 1
    if not valid:
        raise ValueError(f"{key} 超出范围或非整数")
    return n


def validate(data):
    fields(data, "records", "reference_group global_threshold group_thresholds")
    rows = data["records"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000000:
        raise ValueError("records 应含 1 至 1000000 条记录")
    seen, groups = set(), {}
    for row in rows:
        fields(row, "id group score label", "count")
        key = identifier(row["id"])
        if key in seen:
            raise ValueError("记录 id 重复")
        seen.add(key)
        groups.setdefault(identifier(row["group"]), []).append(
            (number(row["score"], "score"), number(row["label"], "label"),
             number(row.get("count", 1), "count")))
    if len(groups) < 2:
        raise ValueError("至少需要两个群体")
    ref = identifier(data["reference_group"]) if "reference_group" in data else None
    if ref is not None and ref not in groups:
        raise ValueError("未知参照组")
    overrides = data.get("group_thresholds", {})
    if not isinstance(overrides, dict) or any(identifier(g) not in groups for g in overrides):
        raise ValueError("group_thresholds 须为已知群体的阈值映射")
    return (groups, ref, number(data.get("global_threshold", "0.5"), "global_threshold"),
            {g: number(v, "group_thresholds") for g, v in overrides.items()})


def plain(n):
    return format(n, "f").rstrip("0").rstrip(".") if n and n.as_tuple().exponent < 0 else str(int(n))


@dataclass(frozen=True)
class Ratio:
    """使用正分母，比较与相减均保留精确值。"""
    num: D
    den: D

    def __lt__(self, other):
        return self.num * other.den < other.num * self.den

    def __sub__(self, other):
        return Ratio(self.num * other.den - other.num * self.den, self.den * other.den)

    def display(self):
        value = (self.num / self.den).quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
        return plain(value)


def show(rate):
    return None if rate is None else rate.display()


def group_metrics(rows, cutoff):
    tp = fp = tn = fn = score_sum = ZERO
    for score, label, count in rows:
        score_sum += score * count
        if score >= cutoff:
            if label:
                tp += count
            else:
                fp += count
        elif label:
            fn += count
        else:
            tn += count
    total = tp + fp + tn + fn
    rates = dict(selection_rate=Ratio(tp + fp, total),
                 tpr=Ratio(tp, tp + fn) if tp + fn else None,
                 fpr=Ratio(fp, fp + tn) if fp + tn else None,
                 precision=Ratio(tp, tp + fp) if tp + fp else None,
                 calibration_gap=Ratio(abs(score_sum - (tp + fn)), total))
    result = dict(threshold=plain(cutoff), count=int(total), tp=int(tp), fp=int(fp),
                  tn=int(tn), fn=int(fn), **{k: show(v) for k, v in rates.items()})
    return result, rates, tp + tn, total


def scenario(groups, ref, cutoff, overrides):
    alerts, details, selections = [], {}, {}
    tprs, fprs = [], []
    correct = total = ZERO

    def alert(level, code, message, group=None):
        alerts.append(dict(level=level, code=code, message=message, group=group))

    for g in sorted(groups):
        details[g], rates, hits, size = group_metrics(groups[g], overrides.get(g, cutoff))
        total += size
        correct += hits
        selections[g] = rates["selection_rate"]
        for key in ("tpr", "fpr", "precision"):
            if rates[key] is None:
                alert("WARNING", "UNDEFINED_" + key.upper(), f"{key} 分母为零", g)
        if rates["tpr"] is not None:
            tprs.append(rates["tpr"])
        if rates["fpr"] is not None:
            fprs.append(rates["fpr"])

    ref = ref or max(selections, key=selections.get)
    base, low = selections[ref], min(selections.values())
    impact = None
    if base.num:
        impact = Ratio(low.num * base.den, low.den * base.num)
        if impact.num < DIR_LIMIT * impact.den:
            alert("CRITICAL", "LOW_DIR", "DIR 低于 0.80")
    else:
        alert("WARNING", "UNDEFINED_DIR", "参照组选中率为零", ref)

    # 缺失分母时仍检查可观测极差，避免掩盖已证实的超限。
    gaps = [max(values) - min(values) for values in (tprs, fprs) if len(values) >= 2]
    odds = max(gaps) if len(tprs) == len(fprs) == len(groups) else None
    if odds is None:
        alert("WARNING", "INCOMPLETE_ODDS", "均等赔率数据不全，仅检查可计算的差距")
    if any(gap.num > ODDS_LIMIT * gap.den for gap in gaps):
        alert("CRITICAL", "HIGH_ODDS_DIFF", "可观测 TPR 或 FPR 极差超过 0.10")

    metrics = dict(accuracy=Ratio(correct, total), dir=impact,
                   demographic_parity_diff=max(selections.values()) - low,
                   equalized_odds_diff=odds)
    return dict(reference_group=ref, groups=details, alerts=alerts,
                **{k: show(v) for k, v in metrics.items()}), metrics


def calculate(data):
    with localcontext() as ctx:
        # 总样本数 < 10^24，两个极差相减的分母 < 10^96，留足除法舍入位。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        groups, ref, cutoff, overrides = validate(data)
        baseline, before = scenario(groups, ref, cutoff, {})
        simulated, after = scenario(groups, baseline["reference_group"], cutoff, overrides)
        delta = {k: show(after[k] - before[k]) if before[k] and after[k] else None for k in METRICS}
        return dict(policy=POLICY, disclaimer=NOTICE, dir_min="0.80", odds_max="0.10",
                    global_threshold=plain(cutoff), baseline=baseline, simulated=simulated,
                    delta=delta)


def build_demo_data():
    return dict(group_thresholds={"B": "0.4"}, records=[
        dict(id="A1", group="A", score="0.9", label=1, count=4),
        dict(id="A2", group="A", score="0.2", label=0, count=6),
        dict(id="B1", group="B", score="0.8", label=1, count=2),
        dict(id="B2", group="B", score="0.4", label=1, count=2),
        dict(id="B3", group="B", score="0.1", label=0, count=6)])


def md_id(s):
    return "".join(c if c.isalnum() else f"&#{ord(c)};" for c in s)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"阈值均为{r['policy']}。全局阈值 {r['global_threshold']}，"
             f"DIR 下限 {r['dir_min']}，均等赔率差上限 {r['odds_max']}。",
             "", "## 准确率与公平性", "", "|指标|全局|分组模拟|变化（模拟减全局）|",
             "|---|---:|---:|---:|"]
    for key, label in zip(METRICS, ("准确率", "DIR", "人口统计学均等差", "均等赔率最大差")):
        lines.append("|" + label + "|" + "|".join(r[k][key] or "不可算"
                     for k in ("baseline", "simulated", "delta")) + "|")
    for key, label in (("baseline", "全局阈值"), ("simulated", "分组模拟")):
        s = r[key]
        lines += ["", f"## {label}（参照组 {md_id(s['reference_group'])}）", "",
                  "|组|阈值|样本|TP|FP|TN|FN|选中率|TPR|FPR|精确率|校准差|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for group, row in s["groups"].items():
            cells = ["不可算" if v is None else str(v) for v in row.values()]
            lines.append("|" + md_id(group) + "|" + "|".join(cells) + "|")
        lines += ["", "### 风险提示", ""]
        for a in s["alerts"]:
            prefix = md_id(a["group"]) + " 组 " if a["group"] else ""
            lines.append(f"- **{a['level']}** {a['code']}　{prefix}{a['message']}")
        if not s["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="任一方案严重违规返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=token, parse_float=token,
            parse_constant=token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for k in ("baseline", "simulated")
                   for a in report[k]["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
