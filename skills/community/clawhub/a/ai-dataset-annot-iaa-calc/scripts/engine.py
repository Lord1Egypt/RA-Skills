#!/usr/bin/env python3
"""离线单标签数据集一致性与泄漏核验。"""

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import defaultdict
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "AI 训练与标注数据集质控（Cohen's Kappa / Fleiss' Kappa 一致性、类别失衡与数据泄漏核验器）"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，不构成最终审计或验收结论。"
DEFAULTS = {"imbalance_cap": "5", "min_accuracy": "0.8"}
ZERO = D(0)
ONE = D(1)


def fixed(value):
    return format(value if value else ZERO, "f")


def ratio(num, den):
    if not den:
        return None
    return fixed((num / den).quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def decimal_input(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("阈值须为十进制数")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,6})(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError("阈值格式无效，最多六位小数")
    return D(value)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {optional or '无'}")


def identifier(value):
    if not isinstance(value, str) or not value or value.strip() != value or not value.isprintable():
        raise ValueError("标识须为非空可打印字符串且两端无空白")
    return value


def roster(values, minimum):
    if not isinstance(values, list) or len(values) < minimum:
        raise ValueError(f"清单至少需要 {minimum} 项")
    if len({identifier(v) for v in values}) != len(values):
        raise ValueError("清单含重复标识")
    return values


def fingerprint(text):
    if not isinstance(text, str):
        raise ValueError("text 须为字符串")
    normalized = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    if not normalized:
        raise ValueError("text 不能为空")
    return hashlib.sha256(normalized.encode("utf-8")).digest()


class Agreement:
    def __init__(self, size):
        self.size = D(size)
        self.items = self.matches = ZERO
        self.totals = defaultdict(D)
        self.second = defaultdict(D)

    def add(self, votes):
        self.items += ONE
        if self.size == 2:
            left, right = votes
            self.totals[left] += ONE
            self.second[right] += ONE
            if left == right:
                self.matches += ONE
        else:
            counts = defaultdict(D)
            for vote in votes:
                counts[vote] += ONE
                self.totals[vote] += ONE
            self.matches += sum((n * (n - ONE) for n in counts.values()), ZERO)

    def report(self):
        # 将观察一致率与机会一致率通分，避免中间舍入。
        n, m = self.items, self.size
        if m == 2:
            method = "cohen"
            scale = n * n
            observed = self.matches * n
            expected = sum((v * self.second.get(k, ZERO) for k, v in self.totals.items()), ZERO)
        else:
            method = "fleiss"
            scale = n * m * n * m * (m - ONE)
            observed = self.matches * n * m
            expected = sum((v * v for v in self.totals.values()), ZERO) * (m - ONE)
        return dict(method=method, items=int(n), observed=ratio(observed, scale),
                    expected=ratio(expected, scale), kappa=ratio(observed - expected, scale - expected))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "labels annotators samples", "thresholds")
    labels = roster(data["labels"], 1)
    raters = roster(data["annotators"], 2)
    samples = data["samples"]
    if not isinstance(samples, list) or not samples:
        raise ValueError("samples 须为非空数组")
    config = data.get("thresholds", {})
    fields(config, "", "imbalance_cap min_accuracy")
    limits = {k: decimal_input(config.get(k, v)) for k, v in DEFAULTS.items()}
    if not ONE <= limits["imbalance_cap"] <= D("1000000") or not ZERO <= limits["min_accuracy"] <= ONE:
        raise ValueError("阈值越界")

    counts = dict.fromkeys(labels, ZERO)
    evaluated = dict.fromkeys(raters, ZERO)
    correct = evaluated.copy()
    agreement = Agreement(len(raters))
    seen = set()
    train = {}
    held = []
    alerts = []

    def alert(code, message, level="WARNING"):
        alerts.append(dict(level=level, code=code, message=message))

    def checked(value, position):
        if value is None or (isinstance(value, str) and not value.strip()):
            alert("MISSING_LABEL", position + "缺少标签", "CRITICAL")
        elif identifier(value) not in counts:
            alert("UNKNOWN_LABEL", position + "标签未登记", "CRITICAL")
        else:
            return value
        return None

    for i, row in enumerate(samples, 1):
        fields(row, "id split text", "label annotations")
        split = row["split"]
        if split not in ("train", "val", "test"):
            raise ValueError(f"样本 {i} 的 split 无效")
        sid = identifier(row["id"])
        if (split, sid) in seen:
            raise ValueError(f"样本 {i} 在同一分区重复 ID")
        seen.add((split, sid))
        keys = (("ID", sid), ("TEXT", fingerprint(row["text"])))
        if split == "train":
            for key in keys:
                train.setdefault(key, i)
        else:
            held.append((i, split, keys))

        target = checked(row.get("label"), f"样本 {i} 最终")
        if target is not None:
            counts[target] += ONE
        annotations = row.get("annotations", {})
        if not isinstance(annotations, dict) or not annotations.keys() <= evaluated.keys():
            raise ValueError(f"样本 {i} 的 annotations 格式错误或含未登记标注员")
        votes = []
        for j, rater in enumerate(raters, 1):
            vote = checked(annotations.get(rater), f"样本 {i} 标注员 {j} ")
            if vote is not None:
                votes.append(vote)
                if target is not None:
                    evaluated[rater] += ONE
                    if vote == target:
                        correct[rater] += ONE
        if len(votes) == len(raters):
            agreement.add(votes)

    for i, split, keys in held:
        for key in keys:
            if key in train:
                alert(key[0] + "_LEAK", f"{split} 样本 {i} 与 train 样本 {train[key]} "
                      + ("ID 相同" if key[0] == "ID" else "规范化文本相同"), "CRITICAL")

    stats = agreement.report()
    if not stats["items"]:
        alert("NO_COMPLETE_ITEMS", "没有全员有效投票的样本")
    elif stats["kappa"] is None:
        alert("UNDEFINED_KAPPA", "机会一致率为 1，Kappa 无定义")
    low, high = min(counts.values()), max(counts.values())
    if not low:
        alert("EMPTY_CLASS", "存在零频类别，类别比无定义")
    if high > low * limits["imbalance_cap"]:
        alert("IMBALANCE", "类别失衡超过上限")
    quality = []
    for j, rater in enumerate(raters, 1):
        n, hits = evaluated[rater], correct[rater]
        quality.append(dict(index=j, evaluated=int(n), correct=int(hits), accuracy=ratio(hits, n)))
        if not n:
            alert("NO_REFERENCE", f"标注员 {j} 无有效对照")
        elif hits < n * limits["min_accuracy"]:
            alert("ANNOTATOR_OUTLIER", f"标注员 {j} 与最终标签一致率低于下限")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                thresholds={k: fixed(v) for k, v in limits.items()}, sample_count=len(samples),
                agreement=stats, class_counts=[int(v) for v in counts.values()],
                imbalance_ratio=ratio(high, low), annotators=quality, alerts=alerts)


def render_markdown(r):
    a, t = r["agreement"], r["thresholds"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"阈值（{POLICY}）为类别比上限 {t['imbalance_cap']}，标注员一致率下限 {t['min_accuracy']}。",
             "", "## 一致性与分布", "",
             f"共 {r['sample_count']} 条，{a['items']} 条参与 {a['method'].title()} Kappa 计算。",
             "", f"观察一致率 {a['observed'] or '无定义'}，机会一致率 {a['expected'] or '无定义'}，"
             f"Kappa **{a['kappa'] or '无定义'}**。", "",
             f"按标签清单顺序计数 {r['class_counts']}，类别比 {r['imbalance_ratio'] or '无定义'}。",
             "", "## 标注员与最终标签对照", "", "|序号|有效数|一致数|一致率|", "|---:|---:|---:|---:|"]
    for q in r["annotators"]:
        lines.append(f"|{q['index']}|{q['evaluated']}|{q['correct']}|{q['accuracy'] or '无定义'}|")
    lines.extend(["", "## 风险提示", ""])
    lines.extend(f"- **{x['level']}** {x['code']}　{x['message']}" for x in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    return dict(labels=["通过", "复核"], annotators=["A", "B", "C"], samples=[
        dict(id="S1", split="train", text="示例  甲", label="通过",
             annotations=dict(A="通过", B="通过", C="通过")),
        dict(id="S2", split="train", text="示例乙", label="复核",
             annotations=dict(A="复核", B="复核", C="通过")),
        dict(id="S3", split="val", text="示例 甲", label="通过",
             annotations=dict(A="通过", B="通过", C="复核")),
        dict(id="S2", split="test", text="示例丙", label="复核",
             annotations=dict(A="复核", B="复核", C="复核"))])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 对象含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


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
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=decimal_input, parse_float=decimal_input, parse_constant=decimal_input)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 无法读取输入或编码、数值、嵌套深度无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
