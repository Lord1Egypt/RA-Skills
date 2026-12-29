#!/usr/bin/env python3
"""离线单样本 OCR、ASR、NER 与检测评测。"""
import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "OCR / 语音识别 ASR / 实体抽取 NER 确定性评测器（CER / WER / Entity-F1 / BBox-IoU）"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助评测工具，不作为最终验收或审计结论。"
ZERO, ONE = D(0), D(1)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {optional or '无'}")


def number(value, upper=ONE):
    if isinstance(value, bool) or not isinstance(value, (str, D, int)):
        raise ValueError("需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,12})?", value):
        raise ValueError("十进制字符串格式错误")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= upper or n.as_tuple().exponent < -12:
        raise ValueError(f"数值应在 0 至 {upper} 之间，最多 12 位小数")
    return n if n else ZERO


def plain(n):
    return format(n, "f")


def score(pair):
    a, b = pair
    if not b:
        return None
    return plain((a / b).quantize(D("0.000000"), rounding=ROUND_HALF_UP))


def string(value):
    if not isinstance(value, str):
        raise ValueError("需要字符串")
    value.encode("utf-8")
    return value


def identifier(value):
    if not re.fullmatch(r"[\w-]{1,64}", string(value)):
        raise ValueError("标识或类别格式错误")
    return value


def edits(ref, hyp):
    # Rolling rows retain distance and the S/D/I counts of the chosen path.
    prev = [(D(j), ZERO, ZERO, D(j)) for j in range(len(hyp) + 1)]
    for i, left in enumerate(ref, 1):
        row = [(D(i), ZERO, D(i), ZERO)]
        for j, right in enumerate(hyp, 1):
            if left == right:
                row.append(prev[j - 1])
                continue
            a, s, d, k = prev[j - 1]
            b, u, v, w = prev[j]
            c, x, y, z = row[-1]
            if a <= b and a <= c:
                row.append((a + ONE, s + ONE, d, k))
            elif b <= c:
                row.append((b + ONE, u, v + ONE, w))
            else:
                row.append((c + ONE, x, y, z + ONE))
        prev = row
    distance, s, d, ins = prev[-1]
    n = D(len(ref))
    return (dict(n_ref=int(n), S=int(s), D=int(d), I=int(ins), distance=int(distance),
                 error_rate=score((distance, n)), accuracy=score((max(ZERO, n - distance), n))),
            (distance, n))


def transcript(obj, metrics):
    fields(obj, "reference hypothesis", "ignore_case ignore_punctuation")
    options = {k: obj.get(k, False) for k in ("ignore_case", "ignore_punctuation")}
    if any(type(v) is not bool for v in options.values()):
        raise ValueError("规范化开关必须为布尔值")

    def normalize(text):
        text = string(text)
        if options["ignore_case"]:
            text = text.casefold()
        if options["ignore_punctuation"]:
            text = "".join(c for c in text if not unicodedata.category(c).startswith("P"))
        if len(text) > 10000:
            raise ValueError("规范化文本过长")
        return text

    ref, hyp = map(normalize, (obj["reference"], obj["hypothesis"]))
    if not ref.strip() or D(len(ref)) * D(len(hyp)) > D(4000000):
        raise ValueError("参考文本为空或对齐规模过大")
    options["cer"], metrics["cer"] = edits(ref, hyp)
    options["wer"], metrics["wer"] = edits(ref.split(), hyp.split())
    return options


def records(rows, is_box):
    if not isinstance(rows, list) or len(rows) > 200:
        raise ValueError("每侧最多 200 条记录，须为数组")
    result, ids = [], set()
    for item in rows:
        fields(item, "box" if is_box else "start end label", "id")
        if "id" in item:
            key = identifier(item["id"])
            if key in ids:
                raise ValueError("同侧 ID 重复")
            ids.add(key)
        if is_box:
            box = item["box"]
            if not isinstance(box, list) or len(box) != 4:
                raise ValueError("框须含四个坐标")
            x, y, r, b = (number(v, D(1000000000)) for v in box)
            if x >= r or y >= b:
                raise ValueError("框须有正宽高")
            result.append((x, y, r, b))
        else:
            a, b = item["start"], item["end"]
            if type(a) is not int or type(b) is not int or not 0 <= a < b <= 1000000000:
                raise ValueError("跨度须为有效非负整数半开区间")
            result.append((D(a), D(b), identifier(item["label"])))
    return result


def sides(obj, is_box=False):
    fields(obj, "gold predicted", "iou_threshold" if is_box else "")
    gold, pred = (records(obj[k], is_box) for k in ("gold", "predicted"))
    if not gold and not pred:
        raise ValueError("两侧不能同时为空")
    return gold, pred


def matching(edges):
    # Augmenting paths may reassign an earlier prediction to another gold item.
    owner = {}

    def assign(i, seen):
        for j in edges[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in owner or assign(owner[j], seen):
                owner[j] = i
                return True
        return False

    for i in range(len(edges)):
        assign(i, set())
    return sorted((i, j) for j, i in owner.items())


def stats(gold, pred, hits):
    g, p, t = D(gold), D(pred), D(hits)
    ratios = dict(precision=(t, p or ONE), recall=(t, g or ONE), f1=(t + t, p + g))
    return (dict(tp=hits, fp=int(p - t), fn=int(g - t),
                 **{k: score(v) for k, v in ratios.items()}), ratios)


def entities(obj, metrics):
    gold, pred = sides(obj)
    labels = sorted({s[2] for s in gold + pred})
    result = {}
    for mode in ("strict", "partial"):
        by_type = {}
        total = ZERO
        # Sum exact rational F1 values before a single macro rounding.
        with localcontext() as ctx:
            ctx.prec = 1250  # at most 400 factors, each <= 400
            num, den = ZERO, ONE
            for label in labels:
                gs = [s for s in gold if s[2] == label]
                ps = [s for s in pred if s[2] == label]
                edges = [[j for j, g in enumerate(gs)
                          if (p == g if mode == "strict" else p[0] < g[1] and g[0] < p[1])]
                         for p in ps]
                hits = len(matching(edges))
                total += D(hits)
                by_type[label], ratios = stats(len(gs), len(ps), hits)
                a, b = ratios["f1"]
                num, den = num * b + a * den, den * b
            macro = (num, den * D(len(labels)))
            metrics[mode + "_macro_f1"] = macro
            macro_score = score(macro)
        micro, ratios = stats(len(gold), len(pred), int(total))
        metrics[mode + "_micro_f1"] = ratios["f1"]
        result[mode] = dict(by_type=by_type, micro=micro, macro_f1=macro_score)
    return result


def iou(a, b):
    def area(box):
        return (box[2] - box[0]) * (box[3] - box[1])

    width = max(ZERO, min(a[2], b[2]) - max(a[0], b[0]))
    height = max(ZERO, min(a[3], b[3]) - max(a[1], b[1]))
    inter = width * height
    return inter, area(a) + area(b) - inter


def detection(obj, metrics):
    gold, pred = sides(obj, True)
    threshold = number(obj.get("iou_threshold", "0.50"))
    matrix, edges = [], []
    for p in pred:
        pairs = [iou(p, g) for g in gold]
        matrix.append([score(pair) for pair in pairs])
        edges.append([j for j, (a, b) in enumerate(pairs) if a >= threshold * b])
    matches = matching(edges)
    summary, ratios = stats(len(gold), len(pred), len(matches))
    for key in ("precision", "recall"):
        metrics["bbox_" + key] = ratios[key]
    return dict(iou_threshold=plain(threshold), iou_matrix=matrix,
                matches=[list(pair) for pair in matches], **summary)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 80, ROUND_HALF_UP
        fields(data, "", "text ner bbox sla")
        report = dict(policy=POLICY, disclaimer=NOTICE, sla={}, alerts=[])
        metrics = {}
        for key, fn in (("text", transcript), ("ner", entities), ("bbox", detection)):
            if key in data:
                report[key] = fn(data[key], metrics)
        if not metrics:
            raise ValueError("至少提供一个评测模块")
        sla = data.get("sla", {})
        fields(sla, "", " ".join(metrics))
        ctx.prec = 1250
        for name in sorted(sla):
            maximum = name in ("cer", "wer")
            limit = number(sla[name], D(10000) if maximum else ONE)
            a, b = metrics[name]
            report["sla"][name] = plain(limit)
            failed = a > limit * b if maximum else a < limit * b
            if failed:
                report["alerts"].append(dict(level="CRITICAL", metric=name, actual=score((a, b)),
                                             rule="<=" if maximum else ">=", limit=plain(limit)))
        return report


def build_demo_data():
    return dict(text=dict(reference="样本 A", hypothesis="样本 b!", ignore_case=True,
                          ignore_punctuation=True),
                ner=dict(gold=[dict(start=0, end=2, label="物料")],
                         predicted=[dict(start=0, end=1, label="物料")]),
                bbox=dict(gold=[dict(box=[0, 0, 4, 2])],
                          predicted=[dict(box=[0, 0, 2, 2]), dict(box=[5, 0, 6, 2])]),
                sla=dict(cer="0.25", strict_micro_f1="0.90", bbox_precision="0.80"))


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"全部阈值均为{POLICY}，按未舍入值判定。",
             "", "## 验收提示", ""]
    for key, limit in r["sla"].items():
        op = "≤" if key in ("cer", "wer") else "≥"
        lines.append(f"- {key} {op} {limit}")
    for a in r["alerts"]:
        lines.append(f"- **CRITICAL** {a['metric']} 实测 {a['actual']}，未达标")
    if not r["alerts"]:
        lines.append("未触发预警。" if r["sla"] else "未配置 SLA。")
    if "text" in r:
        t = r["text"]
        lines += ["", "## 文本识别", "",
                  f"忽略大小写 {t['ignore_case']}，删除标点 {t['ignore_punctuation']}", "",
                  "|指标|参考长度|S|D|I|距离|错误率|准确率|", "|---|---|---|---|---|---|---|---|"]
        for key in ("cer", "wer"):
            lines.append(f"|{key.upper()}|" + "|".join(map(str, t[key].values())) + "|")

    def table(rows):
        lines.extend(["", "|类别|TP|FP|FN|精确率|召回率|F1|", "|---|---|---|---|---|---|---|"])
        for label, row in rows:
            lines.append(f"|{label}|" + "|".join(str(row[k]) for k in
                         ("tp", "fp", "fn", "precision", "recall", "f1")) + "|")

    for mode, title in (("strict", "严格匹配"), ("partial", "部分重叠")):
        if "ner" in r:
            n = r["ner"][mode]
            lines += ["", f"## 实体抽取 · {title}", "", f"Macro-F1 {n['macro_f1']}"]
            table([*n["by_type"].items(), ("微平均", n["micro"])])
    if "bbox" in r:
        b = r["bbox"]
        lines += ["", f"## 检测框 · IoU ≥ {b['iou_threshold']}"]
        table([("全部", b)])
        lines += ["", "IoU 矩阵（预测行、金标列）", ""]
        lines.extend(f"- {i}　" + " / ".join(row) for i, row in enumerate(b["iou_matrix"]))
        lines += ["", f"匹配索引（预测、金标） {b['matches']}"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def invalid_constant(_):
    raise ValueError("禁止非有限数")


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
            args.input.read_text(encoding="utf-8-sig"), parse_float=D,
            parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
