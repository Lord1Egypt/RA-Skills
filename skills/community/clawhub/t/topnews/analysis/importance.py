# -*- coding: utf-8 -*-
"""重要性评估：输出 1-10 分，综合事件级别、来源权重、紧迫度与时效。"""
from __future__ import annotations

import math
from typing import Optional

from collectors.base import NewsItem

# 政策/宏观级（+3）
TOPIC_TOP = (
    "央行", "国务院", "证监会", "美联储", "降准", "降息", "财政部", "发改委", "政治局", "中央经济工作会议",
    "两会", "关税", "制裁", "出口管制", "注册制", "印花税", "T+0", "退市新规", "平准基金", "汇金",
)
# 市场/行业级（+2）
TOPIC_HIGH = (
    "中美", "贸易", "芯片", "半导体", "人工智能", "算力", "AI", "光模块", "PCB", "数据中心",
    "新能源", "锂电池", "固态电池", "机器人", "低空经济", "军工", "券商", "房地产", "收储",
    "有色", "稀土", "黄金", "原油", "OPEC", "创新药", "集采", "反垄断", "并购重组", "重组",
)
# 公司级（+1）
TOPIC_MID = ("业绩", "财报", "净利润", "营收", "中标", "签约", "订单", "增持", "回购", "减持", "分红", "涨停", "跌停")

# 盘面综述类电报：属于结果而非催化，重要性封顶
ROUNDUP_KEYWORDS = ("涨停分析", "跌停分析", "午评", "收评", "复盘", "早报", "日报", "午间公告")

# 未确认问答类：官方未给出实质结论，不因话题关键词与电报级别被抬高重要性
UNCONFIRMED_PHRASES = (
    "建议询问", "尚未回应", "不予置评", "暂无回应", "未予回应",
    "有待确认", "尚不清楚", "不便评论", "没有回应", "不作评论",
)

# 财联社 level：A=头条/重大，B=重要，C=普通
CLS_LEVEL_BONUS = {"A": 3.0, "B": 2.0, "C": 0.0, "": 0.0}


def rate(item: NewsItem, now_ts: Optional[float] = None) -> int:
    if item.kind != "news":
        return 5
    text = f"{item.title} {item.content}"
    score = 3.0

    score += 3.0 if any(k in text for k in TOPIC_TOP) else 0.0
    score += 2.0 if any(k in text for k in TOPIC_HIGH) else 0.0
    score += 1.0 if any(k in text for k in TOPIC_MID) else 0.0

    # 未确认问答（如「建议询问主管部门」）不叠加电报级别加成
    unconfirmed = any(k in item.title for k in UNCONFIRMED_PHRASES)
    level = str(item.metrics.get("cls_level") or "").upper()
    if not unconfirmed:
        score += CLS_LEVEL_BONUS.get(level, 0.0)

    # 【】包裹的电报通常是重点
    if item.title.startswith("【"):
        score += 0.5

    # 阅读热度：10 万阅读约 +1.5，上限 +1.5
    reading = item.metrics.get("reading_num")
    if isinstance(reading, (int, float)) and reading > 0:
        score += min(1.5, math.log10(reading + 1) / math.log10(100000) * 1.5)

    # 标题含强烈情绪词时提高权重
    if any(k in item.title for k in ("暴涨", "大跌", "突发", "重磅", "紧急", "刚刚", "历史首次")):
        score += 1.0

    score = int(max(1, min(10, round(score))))
    if unconfirmed:
        score = min(score, 5)
    # 盘面综述类电报（涨停分析/午评/收评）是结果而非催化，重要性封顶 6
    if any(k in item.title for k in ROUNDUP_KEYWORDS):
        score = min(score, 6)
    return score


def importance_label(score: int) -> str:
    if score >= 8:
        return "高"
    if score >= 6:
        return "中"
    return "低"


def analyze(items: list) -> None:
    for item in items:
        item.importance = rate(item)
