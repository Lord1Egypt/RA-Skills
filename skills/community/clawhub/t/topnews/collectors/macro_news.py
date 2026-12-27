# -*- coding: utf-8 -*-
"""宏观政策与国际要闻采集：东方财富快讯 + 新浪滚动财经。"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from typing import List

from .base import BaseCollector, CollectResult, NewsItem
from .us_stock import SINA_HEADERS, _to_float

logger = logging.getLogger(__name__)

EM_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
    "Referer": "https://kuaixun.eastmoney.com/",
    "Accept": "*/*",
}

# 东财快讯专栏：102 = 全部，_lstm 快讯
EM_KUAIXUN_URL = "https://newsapi.eastmoney.com/kuaixun/v1/getlist_102_ajaxResult_50_1_.html"
SINA_ROLL_URL = "https://feed.mix.sina.com.cn/api/roll/get?pageid=153&lid=2516&k=&num=50&page=1"

# 宏观/国际类关键词，用于过滤滚动流中的个股快讯
MACRO_KEYWORDS = (
    "央行", "国务院", "发改委", "财政部", "商务部", "证监会", "金融监管总局", "国家统计局",
    "GDP", "CPI", "PPI", "PMI", "社融", "LPR", "降准", "降息", "逆回购", "MLF",
    "美联储", "鲍威尔", "非农", "美国", "欧盟", "欧洲", "日本", "韩国", "俄罗斯",
    "关税", "制裁", "出口管制", "贸易", "外交", "峰会", "选举", "地缘", "冲突", "局势",
    "汇率", "人民币", "美元指数", "国债", "收益率", "油价", "金价", "OPEC", "IMF", "世行",
)


def _is_macro(text: str) -> bool:
    return any(keyword in text for keyword in MACRO_KEYWORDS)


def _is_advert(title: str) -> bool:
    """过滤「XX ETF 标的指数涨超」之类的基金营销软文。"""
    return "ETF" in title and any(k in title for k in ("标的指数", "涨超", "涨近", "盘中", "旗下"))


class MacroNewsCollector(BaseCollector):
    category = "宏观与国际"
    display_source = "东方财富/新浪财经"

    async def collect(self, limit: int = 30) -> CollectResult:
        items: List[NewsItem] = []
        errors: List[str] = []
        for name, loader in (("eastmoney", self._from_eastmoney), ("sina", self._from_sina)):
            try:
                items.extend(await loader())
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{name}: {exc}")
                logger.warning("%s 宏观新闻采集失败: %s", name, exc)

        # 去重 + 只保留宏观/国际类，按时间倒序
        seen = set()
        unique: List[NewsItem] = []
        for item in sorted(items, key=lambda x: x.published_at, reverse=True):
            if _is_advert(item.title):
                continue
            if not _is_macro(item.title + item.content):
                continue
            key = item.title[:30]
            if key in seen:
                continue
            seen.add(key)
            unique.append(item)
        unique = unique[:limit]
        return CollectResult(self.category, unique, ok=not errors or bool(unique), error="; ".join(errors))

    async def _from_eastmoney(self) -> List[NewsItem]:
        text = await self.fetch_text(EM_KUAIXUN_URL, headers=EM_HEADERS)
        prefix = "var ajaxResult="
        if prefix in text:
            text = text[text.index(prefix) + len(prefix):].rstrip(";")
        data = json.loads(text)
        rows = data.get("LivesList") or []
        items: List[NewsItem] = []
        for row in rows:
            title = (row.get("title") or row.get("digest") or "").strip()
            if not title:
                continue
            items.append(self.item(
                source="东方财富",
                title=title,
                content=(row.get("digest") or "").strip()[:300],
                url=row.get("url_w") or row.get("url_m") or "",
                published_at=_norm_time(row.get("showtime")),
            ))
        return items

    async def _from_sina(self) -> List[NewsItem]:
        data = await self.fetch_json(SINA_ROLL_URL, headers=SINA_HEADERS)
        rows = ((data or {}).get("result") or {}).get("data") or []
        items: List[NewsItem] = []
        for row in rows:
            title = (row.get("title") or "").strip()
            if not title:
                continue
            ctime = _to_float(row.get("ctime"))
            items.append(self.item(
                source=row.get("media_name") or "新浪财经",
                title=title,
                content=(row.get("intro") or "").strip()[:300],
                url=row.get("url") or "",
                published_at=_norm_time(ctime),
            ))
        return items


def _norm_time(value) -> str:
    if value is None or value == "":
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M:%S")
    text = str(value).strip()
    match = re.match(r"(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})日?\s*(\d{1,2}):(\d{2})", text)
    if match:
        y, mo, d, h, mi = match.groups()
        return f"{int(y):04d}-{int(mo):02d}-{int(d):02d} {int(h):02d}:{mi}:00"
    return text
