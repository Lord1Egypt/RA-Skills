# -*- coding: utf-8 -*-
"""voice — 作者声音保持度度量（v5.36.0，重构叙事第三模块·纯函数）。

对比原稿与改稿的「声音保真」三指标（口径：风格自然化不该把作者自己的
节奏和用词习惯一并抹平——分数降了、声音也要还在）：
  1. drift_len    句长分布偏移（分位数差均值/原稿均值，0~1+，越低越保真）
  2. ttr_ratio    词汇多样性比（改稿 TTR / 原稿 TTR；0.85~1.15 视为保持）
  3. opener_sim   句首二元组分布 Jaccard（句式节奏保持度，0~1，越高越保真）

grade: 保持（drift≤0.15 且 ttr 在带内且 opener≥0.5）/
       轻微漂移（三项不全部达标但至多一项越界）/
       明显漂移（两项及以上越界——提示检查改写是否句式过度统一化）。
短文本（<6 句）不判 grade（数据不足），指标照算。
纯函数：只依赖 hxt_core.split_sentences，零副作用零缓存。
"""
import re
from collections import Counter


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[。！？；!?;])\s*|(?<=\.)\s+|\n+", text)
            if len(s.strip()) >= 2]


def _ttr(text):
    words = re.findall(r"[A-Za-z]+|[\u3400-\u9fff]", text)
    return len(set(words)) / max(1, len(words))


def _quantiles(sorted_xs, qs=(0.25, 0.5, 0.75)):
    out = []
    for q in qs:
        k = max(0, min(len(sorted_xs) - 1, int(round(q * (len(sorted_xs) - 1)))))
        out.append(sorted_xs[k])
    return out


def voice_retention(orig, new):
    """返回 {drift_len, ttr_ratio, opener_sim, flags, grade, note}。"""
    so, sn = _sentences(orig), _sentences(new)
    lo = sorted(len(s) for s in so)
    ln = sorted(len(s) for s in sn)
    # ① 句长分布偏移：四分位差均值 / 原稿中位（原稿为基准尺）
    qo = _quantiles(lo)
    qn = _quantiles(ln)
    base = max(1, qo[1])
    drift_len = round(sum(abs(a - b) for a, b in zip(qo, qn)) / (3 * base), 3)
    # ② 词汇多样性比
    t_o, t_n = _ttr(orig), _ttr(new)
    ttr_ratio = round(t_n / t_o, 3) if t_o else 1.0
    # ③ 句首二元组 Jaccard
    bi_o = Counter("".join(s[:2]) for s in so)
    bi_n = Counter("".join(s[:2]) for s in sn)
    inter = sum((bi_o & bi_n).values())
    union = sum((bi_o | bi_n).values())
    opener_sim = round(inter / union, 3) if union else 1.0
    # ④ 判级
    flags = []
    if drift_len > 0.15:
        flags.append("句长节奏漂移")
    if not (0.85 <= ttr_ratio <= 1.15):
        flags.append("词汇多样性偏移")
    if opener_sim < 0.5:
        flags.append("句首结构漂移")
    enough = len(so) >= 6 and len(sn) >= 6
    if not enough:
        grade = "短文本（不判级）"
    elif not flags:
        grade = "保持"
    elif len(flags) == 1:
        grade = "轻微漂移"
    else:
        grade = "明显漂移"
    note = {
        "保持": "改写保留了作者原节奏与用词面。",
        "轻微漂移": "单一维度越界——对照指标名复核是否改写过度。",
        "明显漂移": "多项越界——检查改写是否把句式统一化（全部改成同构句/"
                   "词汇面大幅收敛）；风格自然化≠重写。",
    }.get(grade, "文本过短（<6 句），指标仅供参考、不判级。")
    return {"drift_len": drift_len, "ttr_ratio": ttr_ratio,
            "opener_sim": opener_sim, "flags": flags,
            "grade": grade, "note": note,
            "n_sents": [len(so), len(sn)]}
