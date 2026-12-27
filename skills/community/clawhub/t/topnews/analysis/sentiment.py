# -*- coding: utf-8 -*-
"""情感量化：基于词典的连续量表评分，输出 -1.0（极度悲观）~ +1.0（极度乐观）。"""
from __future__ import annotations

import math
import re
from typing import Iterable

from collectors.base import NewsItem

# 统一情绪阈值：新闻条目「利好/利空」、红绿图标、市场定性三处共用同一门槛，
# 消除"新闻判利空🟢但市场定性仍是震荡⚪"的口径分裂。
SENTIMENT_THRESHOLD = 0.15
STRONG_THRESHOLD = 0.35

# 强烈词权重 2，普通词权重 1
POSITIVE_STRONG = (
    "涨停", "大涨", "暴涨", "猛涨", "飙升", "创新高", "历史新高", "超预期", "远超预期",
    "大利好", "重大利好", "强劲", "爆发式", "翻倍", "巨额", "大幅增长", "高增长",
)
POSITIVE = (
    "利好", "上涨", "增长", "提升", "突破", "回购", "增持", "中标", "签订", "签约", "合作",
    "获批", "批准", "扩产", "提价", "盈利", "反弹", "回暖", "降准", "降息", "降费", "补贴",
    "支持", "振兴", "刺激", "回升", "收窄", "止跌", "超预期", "好于预期", "超募", "加码",
    "落地", "上线", "量产", "订单", "分红", "创新", "突破性", "强劲", "利好", "提振", "宽松",
    "优化", "升级", "加速", "扩大", "复苏", "改善", "新高", "首破", "首次", "夺冠", "第一",
)
NEGATIVE_STRONG = (
    "跌停", "大跌", "暴跌", "狂跌", "崩盘", "熔断", "历史新低", "创新低", "重大利空", "爆雷",
    "退市", "立案调查", "财务造假", "巨额亏损", "大幅下滑", "严重", "终止上市",
)
NEGATIVE = (
    "利空", "下跌", "下滑", "下降", "亏损", "减持", "处罚", "立案", "调查", "违规",
    "风险", "违约", "下调", "裁员", "制裁", "关税", "冲突", "战争", "衰退", "新低", "暂停",
    "终止", "失败", "诉讼", "问询", "警示", "质押", "平仓", "下修", "商誉", "减值", "不及预期",
    "低于预期", "疲软", "承压", "放缓", "收紧", "加息", "缩表", "抛售", "流出", "套现",
    "跌", "撤回", "取消", "驳回", "批评", "罚款", "整改", "债务", "逾期", "停产", "召回",
)


def _dedup(seq: Iterable[str]) -> tuple:
    """保序去重。"""
    return tuple(dict.fromkeys(seq))


def _build_lexicons():
    """预构建去重词典：同组内去重，且 STRONG 词从普通表剔除，杜绝重复计分。"""
    pos_strong = _dedup(POSITIVE_STRONG)
    neg_strong = _dedup(NEGATIVE_STRONG)
    pos_normal = tuple(k for k in _dedup(POSITIVE) if k not in pos_strong)
    neg_normal = tuple(k for k in _dedup(NEGATIVE) if k not in neg_strong)
    # 长词优先匹配顺序（长词先命中并遮蔽，避免子词重复计分）
    pos_strong = tuple(sorted(pos_strong, key=len, reverse=True))
    neg_strong = tuple(sorted(neg_strong, key=len, reverse=True))
    pos_normal = tuple(sorted(pos_normal, key=len, reverse=True))
    neg_normal = tuple(sorted(neg_normal, key=len, reverse=True))
    return pos_strong, pos_normal, neg_strong, neg_normal


(_POS_STRONG, _POS_NORMAL, _NEG_STRONG, _NEG_NORMAL) = _build_lexicons()

# 否定/反转短语：先替换再计数，避免「暂停加息」被判为利空
PHRASE_OVERRIDES = (
    ("暂停加息", "宽松"),
    ("不加息", "宽松"),
    ("加息预期降温", "宽松"),
    ("暂缓加息", "宽松"),
    ("不及预期", "低于预期"),
    # 机构观点类：语义为正面，避免被"风险"等字眼误判为利空
    ("风险消退", "利好"),
    ("风险解除", "利好"),
    ("逢低承接", "增持"),
    ("逢低买入", "增持"),
    ("逢低布局", "增持"),
    ("建议承接", "增持"),
    ("超预期反弹", "大涨"),
)


# 方向性短语规则：整段替换以遮蔽内部关键词，避免「加息可能性下降」被拆成
# 「加息 + 下降」双重计负。简单替换（PHRASE_OVERRIDES）先行，保留「加息预期降温」既有用例。
DIRECTIONAL_RULES = (
    (
        re.compile(
            r"(加息|收紧|缩表|关税|制裁)(的)?(可能性|预期|概率|风险)"
            r"(较此前|较前期|进一步|略有|大幅|明显)*(下降|回落|降温|降低|消退|减弱)"
        ),
        "政策预期趋稳",  # 词典中性词：既不计正也不计负
    ),
    (
        re.compile(
            r"(加息|收紧|缩表|关税|制裁)(的)?(可能性|预期|概率|风险)"
            r"(较此前|较前期|进一步|略有|大幅|明显)*(上升|升温|增强|加大|升高)"
        ),
        "政策风险升温",  # 含「风险」一词，保持偏空
    ),
)


def _normalize(text: str) -> str:
    for src, dst in PHRASE_OVERRIDES:
        text = text.replace(src, dst)
    for pattern, replacement in DIRECTIONAL_RULES:
        text = pattern.sub(replacement, text)
    return text


def _count_weighted(text: str, strong: tuple, normal: tuple) -> float:
    """长词优先遮蔽计数：命中长词后将其从文本遮蔽，避免子词重复命中。

    例如「立案调查」先命中 strong 长词，遮蔽后「立案」「调查」不再重复计分；
    「大跌」命中后「跌」不再计分。返回 strong_hits*2 + normal_hits。
    """
    masked = text
    strong_hits = normal_hits = 0
    for kw in strong:
        if kw in masked:
            strong_hits += 1
            masked = masked.replace(kw, "\x00" * len(kw))
    for kw in normal:
        if kw in masked:
            normal_hits += 1
            masked = masked.replace(kw, "\x00" * len(kw))
    return strong_hits * 2.0 + normal_hits


def _count(text: str, keywords: Iterable[str]) -> int:
    """兼容旧接口：普通计数（无遮蔽）。新逻辑请使用 _count_weighted。"""
    return sum(1 for keyword in keywords if keyword in text)


def score_text(*texts: str) -> float:
    """对多段文本打分，越靠前的文本权重越高（标题权重 2 倍）。"""
    pos = neg = 0.0
    weights = [2.0, 1.0] + [0.6] * max(0, len(texts) - 2)
    for weight, text in zip(weights, texts):
        if not text:
            continue
        text = _normalize(text)
        pos += weight * _count_weighted(text, _POS_STRONG, _POS_NORMAL)
        neg += weight * _count_weighted(text, _NEG_STRONG, _NEG_NORMAL)
    if pos == neg == 0:
        return 0.0
    # tanh 压缩到 (-1, 1)，分母 4 使单条标题级普通利好得分约 +0.45
    return round(math.tanh((pos - neg) / 4.0), 3)


def label(score: float) -> str:
    if score >= STRONG_THRESHOLD:
        return "强烈利好"
    if score >= SENTIMENT_THRESHOLD:
        return "利好"
    if score <= -STRONG_THRESHOLD:
        return "强烈利空"
    if score <= -SENTIMENT_THRESHOLD:
        return "利空"
    return "中性"


def sentiment_icon(score: float) -> str:
    if score >= SENTIMENT_THRESHOLD:
        return "🔴"
    if score <= -SENTIMENT_THRESHOLD:
        return "🟢"
    return "⚪"


def analyze(items: list) -> None:
    """就地填充 sentiment 与情感标签。"""
    for item in items:
        if item.kind != "news":
            continue
        item.sentiment = score_text(item.title, item.content)
        tag = label(item.sentiment)
        if tag not in item.tags:
            item.tags.append(tag)
