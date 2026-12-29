#!/usr/bin/env python3
"""分类误判成本最优切点。"""

import argparse
import json
import re
import sys
from decimal import MAX_EMAX, MIN_EMIN, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import groupby
from pathlib import Path

TITLE = "分类误判成本最优切点"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，须人工复核，不构成最终审计结论。"
ZERO = D(0)


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, str):
        if "e" in value.lower() or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
            raise ValueError(f"{key} 仅接受普通十进制格式")
    n = D(value)
    if not n.is_finite():
        raise ValueError(f"{key} 必须有限")
    return n if n else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=number, parse_float=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"字段必须恰为 {keys}")


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    fields(data, "fp_cost fn_cost samples")
    fp = number(data["fp_cost"], "fp_cost")
    fn = number(data["fn_cost"], "fn_cost")
    if fp < ZERO or fn < ZERO:
        raise ValueError("误判成本不能为负")
    samples = data["samples"]
    if not isinstance(samples, list) or not samples:
        raise ValueError("samples 必须为非空数组")

    seen, rows, alerts = set(), [], []
    for i, row in enumerate(samples, 1):
        fields(row, "id score label weight")
        key = row["id"]
        if (not isinstance(key, str) or not key or key != key.strip()
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in key)):
            raise ValueError(f"第 {i} 条 id 无效")
        if key in seen:
            raise ValueError(f"第 {i} 条 id 重复")
        seen.add(key)
        score, label, weight = (number(row[k], k) for k in ("score", "label", "weight"))
        if weight < ZERO:
            raise ValueError(f"第 {i} 条权重不能为负")
        if label not in (ZERO, D(1)):
            alerts.append(dict(level="CRITICAL", code="NON_BINARY_LABEL", id=key,
                               label=plain(label), message=f"第 {i} 条标签非二元，已排除。"))
        else:
            rows.append((score, label, weight))

    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, fp_cost=plain(fp),
                  fn_cost=plain(fn), sample_count=len(samples), valid_count=len(rows),
                  alerts=alerts, best=None, candidates=[])
    if rows:
        # 乘积的整数位与小数位分别至多翻倍，另留求和进位和分位舍入空间。
        width = max(max(n.adjusted() + 1, -n.as_tuple().exponent)
                    for n in (fp, fn, *(row[2] for row in rows)))
        with localcontext() as ctx:
            ctx.prec = max(34, 4 * width + len(str(len(rows))) + 4)
            # 精度不改变指数范围，乘积、累加或分位进位均可能越过默认上限。
            ctx.Emax = MAX_EMAX
            ctx.Emin = MIN_EMIN
            ctx.rounding = ROUND_HALF_UP
            report["best"] = sweep(rows, fp, fn, report["candidates"])
    return report


def sweep(rows, fp, fn, candidates):
    rows.sort(reverse=True, key=lambda row: row[0])
    missed = sum((w for _, label, w in rows if label), ZERO)
    false_alarm = ZERO
    positives = 0

    def record(cutoff):
        cost = missed * fn + false_alarm * fp
        candidates.append(dict(cutoff=cutoff, positives=positives,
                               fp_weight=plain(false_alarm), fn_weight=plain(missed),
                               exact_cost=plain(cost),
                               cost=format(cost.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")))
        return cost

    minimum = record(None)
    best = candidates[0]
    for score, group in groupby(rows, key=lambda row: row[0]):
        for _, label, weight in group:
            positives += 1
            if label:
                missed -= weight
            else:
                false_alarm += weight
        cost = record(plain(score))
        # 正例数严格递增，相等时保留更早的候选。
        if cost < minimum:
            minimum, best = cost, candidates[-1]
    return best


def demo():
    return dict(fp_cost=2, fn_cost=3, samples=[
        dict(id="A", score="0.9", label=1, weight=2),
        dict(id="B", score="0.6", label=0, weight=1),
        dict(id="C", score="0.60", label=1, weight=1),
        dict(id="D", score="0.2", label=0, weight=2),
        dict(id="E", score="0.1", label=2, weight=1),
    ])


def rule(row):
    return "全部判负" if row["cutoff"] is None else "分数 ≥ " + row["cutoff"]


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"所有切点均为{POLICY}。{NOTICE}", "",
             f"有效样本 {r['valid_count']} / {r['sample_count']}，误报单价 {r['fp_cost']}，"
             f"漏报单价 {r['fn_cost']}。", "", "## 标签复核", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}标签值为 {a['label']}。"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未发现非二元标签。")
    best = r["best"]
    if not best:
        return "\n".join(lines + ["", "无有效样本，无法试算。"])
    lines += ["", "## 有效样本试算", "",
              f"最优规则为 **{rule(best)}**，判正 {best['positives']} 条，成本 {best['cost']}。",
              "", "|判正规则|判正数|误报权重|漏报权重|精确成本|舍入成本|",
              "|---|---:|---:|---:|---:|---:|"]
    for c in r["candidates"]:
        lines.append(f"|{rule(c)}|{c['positives']}|{c['fp_weight']}|{c['fn_weight']}|"
                     f"{c['exact_cost']}|{c['cost']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
