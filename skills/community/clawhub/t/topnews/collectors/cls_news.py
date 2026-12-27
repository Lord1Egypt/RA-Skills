# -*- coding: utf-8 -*-
"""财联社电报采集（v1 签名接口，零密钥）。

签名算法：sign = md5(sha1(按 key 字典序拼接的 query 串))
旧接口 nodeapi/telegraphList 已于 2026-10 下线（404）。
"""
from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from typing import List, Optional

from .base import BaseCollector, CollectResult

logger = logging.getLogger(__name__)

CLS_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
    "Referer": "https://www.cls.cn/telegraph",
    "Accept": "application/json, text/plain, */*",
}

BASE_PARAMS = {
    "app": "CailianpressWeb",
    "os": "web",
    "sv": "7.7.5",
    "rn": "50",
    "last_time": "0",
}


def make_sign(params: dict) -> str:
    raw = "&".join(f"{key}={params[key]}" for key in sorted(params))
    sha1 = hashlib.sha1(raw.encode("utf-8")).hexdigest()
    return hashlib.md5(sha1.encode("utf-8")).hexdigest()


def _first_subject(item: dict) -> str:
    subjects = item.get("subjects") or []
    if isinstance(subjects, list) and subjects:
        first = subjects[0]
        if isinstance(first, dict):
            return str(first.get("subject_name") or first.get("subject") or "")
    return ""


class CLSNewsCollector(BaseCollector):
    category = "财联社新闻"
    display_source = "财联社"

    async def collect(self, limit: int = 50) -> CollectResult:
        params = dict(BASE_PARAMS, rn=str(limit))
        params["sign"] = make_sign(params)
        url = "https://www.cls.cn/v1/roll/get_roll_list?" + "&".join(
            f"{key}={value}" for key, value in params.items()
        )
        try:
            data = await self.fetch_json(url, headers=CLS_HEADERS)
        except Exception as exc:  # noqa: BLE001
            logger.error("财联社采集失败: %s", exc)
            return CollectResult(self.category, [], ok=False, error=str(exc))

        if data.get("errno") not in (0, "0", None):
            error = f"errno={data.get('errno')} {data.get('msg')}"
            logger.error("财联社接口返回错误: %s", error)
            return CollectResult(self.category, [], ok=False, error=error)

        rows = (data.get("data") or {}).get("roll_data") or []
        items: List = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            title = (row.get("title") or "").strip()
            brief = (row.get("brief") or row.get("content") or "").strip()
            if not title:
                title = brief[:48]
            if not title:
                continue
            ctime = _to_int(row.get("ctime"))
            items.append(self.item(
                title=title,
                content=brief[:300],
                url=row.get("share_url") or "",
                published_at=_format_ts(ctime),
                tags=[tag for tag in (_first_subject(row), row.get("level")) if tag],
                metrics={
                    "cls_level": str(row.get("level") or ""),
                    "reading_num": _to_int(row.get("reading_num")),
                    "in_roll": row.get("in_roll"),
                    "ctime": ctime,
                },
            ))
        return CollectResult(self.category, items)


def _to_int(value) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _format_ts(ctime: Optional[int]) -> str:
    if not ctime:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return datetime.fromtimestamp(ctime).strftime("%Y-%m-%d %H:%M:%S")
