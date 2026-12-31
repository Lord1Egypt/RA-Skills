#!/usr/bin/env python3
"""按风险从低到高汇总跨类别配对。"""

import argparse
import json
import re
import sys
from decimal import MAX_EMAX, MIN_EMIN, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "信用评级违约排序效力核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论或授信建议。"
ZERO, ONE, TWO = D("0"), D("1"), D("2")
UNIT = D("0.000001")


def raw_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("只接受普通十进制数")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(text):
    return json.loads(text, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = raw_number(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{key} 必须为非负有限数")
    if key == "min_auc":
        if n > ONE:
            raise ValueError("min_auc 不能大于 1")
    else:
        if n != n.to_integral_value():
            raise ValueError(f"{key} 必须为整数")
        n = n.to_integral_value()
    return n if n else ZERO


def validate(data):
    if not isinstance(data, dict) or not {"grades"} <= data.keys() <= {"grades", "min_auc"}:
        raise ValueError("必填 grades，可选 min_auc")
    if not isinstance(data["grades"], list) or not data["grades"]:
        raise ValueError("grades 必须为非空数组")
    limit = number(data.get("min_auc", "0.5"), "min_auc")
    seen = set()
    rows = []
    for i, row in enumerate(data["grades"]):
        if not isinstance(row, dict) or row.keys() != {"id", "defaults", "survivors"}:
            raise ValueError(f"grades[{i}] 仅需 id、defaults、survivors")
        name = row["id"]
        if (not isinstance(name, str) or not name or name.strip() != name
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in name)):
            raise ValueError(f"grades[{i}] 的 id 无效")
        if name in seen:
            raise ValueError("等级 id 重复")
        seen.add(name)
        rows.append((name, number(row["defaults"], "defaults"),
                     number(row["survivors"], "survivors")))
    return rows, limit


def fixed(value):
    rounded = value.quantize(UNIT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, ".6f")


def calculate(data):
    rows, limit = validate(data)
    # 各类合计位数上界。预留配对乘积、阈值小数和六位舍入边界的精度。
    digits = max(n.adjusted() for _, d, s in rows for n in (d, s)) + 1 + len(str(len(rows)))
    with localcontext() as ctx:
        # 有效位数不含前导零。为极小下限及超大配对积分别放宽指数两端。
        ctx.Emin = MIN_EMIN
        ctx.Emax = MAX_EMAX
        ctx.prec = max(34, 2 * digits + len(limit.as_tuple().digits) + 16)
        ctx.rounding = ROUND_HALF_UP
        defaults = survivors = wins = ties = ZERO
        detail = []
        for name, d, s in rows:
            correct, tied = d * survivors, d * s
            detail.append(dict(id=name, defaults=format(d, "f"), survivors=format(s, "f"),
                               correct_pairs=format(correct, "f"), tied_pairs=format(tied, "f")))
            wins += correct
            ties += tied
            defaults += d
            survivors += s
        pairs = defaults * survivors
        if not pairs:
            raise ValueError("违约与未违约合计均须大于零")
        score = TWO * wins + ties
        denominator = TWO * pairs
        boundary = limit * denominator
        status = "CRITICAL" if score < boundary else "WARNING" if score == boundary else "OK"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, min_auc=format(limit, "f"),
                    status=status, grades=detail, defaults=format(defaults, "f"),
                    survivors=format(survivors, "f"), correct_pairs=format(wins, "f"),
                    tied_pairs=format(ties, "f"), total_pairs=format(pairs, "f"),
                    auc=fixed(score / denominator), accuracy_ratio=fixed((score - pairs) / pairs))


def render_markdown(r):
    reason = {"CRITICAL": "低于", "WARNING": "等于", "OK": "高于"}[r["status"]]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", "## 核算结果", "",
             f"**{r['status']}**　未舍入 AUC {reason}下限 {r['min_auc']}（{POLICY}）。",
             "", f"AUC 为 {r['auc']}，准确率比（AR）为 {r['accuracy_ratio']}。",
             "", f"跨类配对共 {r['total_pairs']} 对，同级配对计半。",
             "", "## 等级明细（风险从低到高）", "",
             "|等级|违约|未违约|正确配对|同级配对|", "|---|---:|---:|---:|---:|"]
    for row in r["grades"] + [dict(r, id="合计")]:
        label = re.sub(r"([!-/:-@\[-\x60{-~])", r"\\\1", row["id"])
        lines.append(f"|{label}|{row['defaults']}|{row['survivors']}|"
                     f"{row['correct_pairs']}|{row['tied_pairs']}|")
    return "\n".join(lines)


def build_demo_data():
    return {"grades": [{"id": "低", "defaults": 2, "survivors": 80},
                       {"id": "中", "defaults": 3, "survivors": 40},
                       {"id": "高", "defaults": 5, "survivors": 20}], "min_auc": "0.80"}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
