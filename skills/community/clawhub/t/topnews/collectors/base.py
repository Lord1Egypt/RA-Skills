# -*- coding: utf-8 -*-
"""采集器基础设施：统一的数据模型与 HTTP 客户端封装。"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

import httpx

from config import REQUEST_HEADERS, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)


@dataclass
class NewsItem:
    """所有采集器统一产出的数据单元。"""

    category: str
    title: str
    content: str = ""
    source: str = ""
    url: str = ""
    published_at: str = ""
    # news = 新闻资讯；quote = 行情报价；metric = 资金/统计指标
    kind: str = "news"
    # 以下字段由 analysis 模块填充
    sentiment: float = 0.0
    importance: int = 5
    sectors: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    # 行情/指标的结构化数值，供报告生成器使用
    metrics: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CollectResult:
    category: str
    items: List[NewsItem]
    ok: bool = True
    error: str = ""


class BaseCollector:
    """异步采集器基类，子类只需实现 collect()。"""

    category = "base"
    display_source = ""

    def __init__(self, timeout: Optional[float] = None, headers: Optional[Dict[str, str]] = None):
        self.timeout = timeout or REQUEST_TIMEOUT
        self.headers = headers or REQUEST_HEADERS
        self._client: Optional[httpx.AsyncClient] = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                headers=self.headers,
                follow_redirects=True,
            )
        return self._client

    def item(self, **kwargs: Any) -> NewsItem:
        kwargs.setdefault("source", self.display_source)
        return NewsItem(category=self.category, **kwargs)

    async def fetch_text(self, url: str, headers: Optional[Dict[str, str]] = None,
                         encoding: Optional[str] = None, retries: int = 1) -> str:
        last_error: Optional[Exception] = None
        for attempt in range(retries + 1):
            try:
                resp = await self.client.get(url, headers=headers)
                resp.raise_for_status()
                if encoding:
                    resp.encoding = encoding
                return resp.text
            except Exception as exc:  # noqa: BLE001 - 网络层任何异常都应降级
                last_error = exc
                if attempt < retries:
                    await asyncio.sleep(0.8)
        assert last_error is not None
        raise last_error

    async def fetch_json(self, url: str, headers: Optional[Dict[str, str]] = None,
                         retries: int = 1) -> Any:
        text = await self.fetch_text(url, headers=headers, retries=retries)
        import json

        return json.loads(text)

    async def collect(self) -> CollectResult:
        raise NotImplementedError

    async def close(self) -> None:
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()


def format_pct(value: Optional[float]) -> str:
    if value is None:
        return "--"
    return f"{value:+.2f}%"


def format_yi(value: Optional[float]) -> str:
    """元 → 亿元。"""
    if value is None:
        return "--"
    return f"{value / 1e8:+.2f}亿"
