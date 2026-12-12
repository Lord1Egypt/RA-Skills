#!/usr/bin/env python3
"""文本统计指纹：句长、段落长度、对白占比、套话密度、高频 n-gram。

两种用法:
    python3 style_profile.py <稿件.txt> [--json]                 # 打印该稿的统计指纹
    python3 style_profile.py --compare <作者样本.txt> <改稿.txt>  # 改稿与作者样本的偏差（越小越像）

"像不像作者"只能从统计上逼近，不能替代读者判断；偏差大只说明该复查，不说明一定不像。
"""
import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import safe_io  # noqa: E402

RULES_PATH = Path(__file__).resolve().parent.parent / "references" / "lint-rules.json"
QUOTE_START = re.compile(r"^\s*[“\"「『]")
ANY_QUOTE = re.compile(r"[“\"「『].*?[”\"」』]", re.S)
CJK = re.compile(r"[\u4e00-\u9fff]+")
DASH = "——"
STATS_ERRORS = (KeyError, ValueError, TypeError, re.error, OSError)


def load_rules():
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def validate_rules(rules):
    """校验规则结构，缺键/坏正则给出可操作提示，不抛出裸异常。"""
    if not isinstance(rules, dict):
        raise ValueError("规则文件顶层必须是 JSON 对象")
    missing = [k for k in ("rules", "cliche4", "cliche4_weight", "whitelist", "ngram", "stats_thresholds")
               if k not in rules]
    if missing:
        raise ValueError("规则文件缺少：%s；从 references/lint-rules.json 复制完整模板后只改需要的值"
                         % "、".join(missing))
    if not isinstance(rules["rules"], list) or not rules["rules"]:
        raise ValueError("rules 必须是非空数组")
    for i, r in enumerate(rules["rules"], 1):
        if not isinstance(r, dict):
            raise ValueError("第 %d 条规则必须是对象" % i)
        miss = [k for k in ("id", "name", "regex", "weight") if k not in r]
        if miss:
            raise ValueError("第 %d 条规则缺少 %s" % (i, "、".join(miss)))
        r.setdefault("category", "自定义")
        r.setdefault("genre_weight", {})
        try:
            re.compile(r["regex"])
        except re.error as e:
            raise ValueError("第 %d 条规则 regex 非法：%s（规则 %s）" % (i, e, r["id"]))
        try:
            float(r["weight"])
        except (TypeError, ValueError):
            raise ValueError("第 %d 条规则 weight 不是数字：%r" % (i, r["weight"]))
    return rules


def load_rules_file(path):
    """读自定义规则：以内置规则为底做合并，缺键自动补齐，返回 (rules, 警告)。"""
    data, err = safe_io.read_json(path, "规则文件")
    if err:
        return None, err
    if not isinstance(data, dict):
        return None, "规则文件顶层必须是 JSON 对象：%s" % path
    merged = dict(load_rules())
    warns = []
    for key, val in data.items():
        if key in ("stats_thresholds", "ngram") and isinstance(val, dict):
            sub = dict(merged.get(key, {}))
            sub.update(val)
            merged[key] = sub
        else:
            if key not in merged:
                warns.append("未知规则键已忽略：%s" % key)
            else:
                merged[key] = val
    try:
        validate_rules(merged)
    except ValueError as e:
        return None, str(e)
    return merged, "；".join(warns) if warns else ""


def split_paragraphs(text):
    return [p.strip() for p in re.split(r"\n+", text) if p.strip()]


def split_sentences(par):
    return [s for s in re.split(r"[。！？!?…]+", par) if s.strip()]


def _cv(values):
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    if mean == 0:
        return 0.0
    sd = math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))
    return sd / mean


def _quantile(values, q):
    if not values:
        return 0
    s = sorted(values)
    idx = min(len(s) - 1, int(round(q * (len(s) - 1))))
    return s[idx]


def text_stats(text, rules=None):
    rules = rules or load_rules()
    paras = split_paragraphs(text)
    sent_lens = [len(s) for p in paras for s in split_sentences(p)]
    para_lens = [len(p) for p in paras]
    kilo = max(1.0, len(text) / 1000.0)
    dialogue_paras = sum(1 for p in paras if QUOTE_START.match(p))
    dialogue_chars = sum(len(m.group(0)) for m in ANY_QUOTE.finditer(text))
    return {
        "chars": len(text),
        "paragraphs": len(paras),
        "sentence_mean": round(sum(sent_lens) / len(sent_lens), 1) if sent_lens else 0,
        "sentence_cv": round(_cv(sent_lens), 2),
        "para_q1": _quantile(para_lens, 0.25),
        "para_median": _quantile(para_lens, 0.5),
        "para_q3": _quantile(para_lens, 0.75),
        "para_cv": round(_cv(para_lens), 2),
        "dialogue_para_ratio": round(dialogue_paras / len(paras), 2) if paras else 0,
        "dialogue_char_ratio": round(dialogue_chars / len(text), 2) if text else 0,
        "dash_per_kilo": round(text.count(DASH) / kilo, 1),
        "di_per_kilo": round(len(re.findall(r"[\u4e00-\u9fff]地[\u4e00-\u9fff]", text)) / kilo, 1),
        "cliche4_per_kilo": round(len(re.findall(rules["cliche4"], text)) / kilo, 1),
        "simile_per_kilo": round(len(re.findall(r"仿佛|似乎|宛如|好似|犹如|像|如同", text)) / kilo, 1),
    }


def top_ngrams(text, rules=None, extra_stop=None):
    """返回复现率异常高的 2–4 字短语（AI 稿的「她知道」「这一刻」类高频短语）。extra_stop 传人名等正常复现词。"""
    rules = rules or load_rules()
    cfg = rules["ngram"]
    stop = set(cfg["stop"]) | set(extra_stop or ())
    counter = Counter()
    for run in CJK.findall(text):
        for n in range(cfg["min_len"], cfg["max_len"] + 1):
            for i in range(len(run) - n + 1):
                g = run[i:i + n]
                if g in stop or any(n in g or g in n for n in (extra_stop or ())):
                    continue
                counter[g] += 1
    kilo = max(1.0, len(text) / 1000.0)
    out = []
    for g, c in counter.most_common(400):
        if c < cfg["min_count"] or c / kilo < cfg["per_kilo"]:
            break
        # 去掉被更长短语包含的子串（如「这一刻」覆盖「这一」）
        if any(g != h and g in h for h, _ in out):
            continue
        out.append((g, c))
        if len(out) >= 12:
            break
    return out


# 参与作者相似度对比的特征及权重
FEATURES = [
    ("sentence_mean", 1.0), ("sentence_cv", 1.0), ("para_median", 0.5), ("para_cv", 1.0),
    ("dialogue_char_ratio", 1.5), ("dash_per_kilo", 0.5), ("di_per_kilo", 0.5), ("cliche4_per_kilo", 0.5),
]


def profile_distance(a, b):
    """a=作者样本，b=改稿。每项为相对偏差（0=一致，1=差一倍），overall 为加权和（<0.5 接近，>1.0 偏离）。"""
    rows = []
    total = 0.0
    wsum = 0.0
    for key, w in FEATURES:
        x, y = float(a.get(key, 0)), float(b.get(key, 0))
        denom = max(abs(x), abs(y), 1e-6)
        d = abs(x - y) / denom if denom > 1e-6 else 0.0
        rows.append({"feature": key, "author": x, "draft": y, "deviation": round(d, 2), "weight": w})
        total += d * w
        wsum += w
    return {"features": rows, "overall": round(total / wsum, 2)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="文本统计指纹")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--compare", nargs=2, metavar=("作者样本", "改稿"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.compare:
        text_a, err = safe_io.read_text(a.compare[0], "作者样本")
        if err:
            safe_io.warn(err)
            return 2
        text_b, err = safe_io.read_text(a.compare[1], "改稿")
        if err:
            safe_io.warn(err)
            return 2
        try:
            sa, sb = text_stats(text_a), text_stats(text_b)
            dist = profile_distance(sa, sb)
        except STATS_ERRORS as e:
            safe_io.warn("风格比对失败：%s（检查 references/lint-rules.json 是否完整）" % e)
            return 2
        if a.json:
            print(json.dumps({"author": sa, "draft": sb, "distance": dist}, ensure_ascii=False, indent=2))
            return 0
        print("作者样本 vs 改稿 偏差 %.2f（<0.5 接近，>1.0 偏离）" % dist["overall"])
        for r in dist["features"]:
            flag = "  ←" if r["deviation"] > 0.8 else ""
            print("  %-20s 作者 %-7s 改稿 %-7s 偏差 %.2f%s" % (r["feature"], r["author"], r["draft"], r["deviation"], flag))
        return 0
    if not a.file:
        ap.error("需要稿件文件或 --compare")
    text, err = safe_io.read_text(a.file, "稿件")
    if err:
        safe_io.warn(err)
        return 2
    try:
        stats = text_stats(text)
        grams = top_ngrams(text)
    except STATS_ERRORS as e:
        safe_io.warn("统计失败：%s（检查 references/lint-rules.json 是否完整）" % e)
        return 2
    if a.json:
        print(json.dumps({"stats": stats, "top_ngrams": grams}, ensure_ascii=False, indent=2))
        return 0
    print("统计指纹")
    for k, v in stats.items():
        print("  %-20s %s" % (k, v))
    print("高频短语（复现率异常）")
    print("  " + ("  ".join("%s×%d" % g for g in grams) if grams else "无"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
