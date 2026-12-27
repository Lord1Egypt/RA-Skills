"""360 图片 (image.so.com) adapter — reliable JSON endpoint for Chinese queries.

The returned `img` URLs are hot-linkable from a plain UA.  License is not
exposed by the aggregation API, so results are marked unknown on purpose.
"""

from __future__ import annotations

import json
import urllib.parse

from .base import SourceError, http_json, result

NAME = "so360"
TYPES = ("image",)
DESCRIPTION = "360 图片搜索（国内可用，无授权信息，商用前须核实版权）"

_API = "https://image.so.com/j"


def available() -> bool:
    return True


def search(keyword: str, limit: int, asset_type: str) -> list[dict]:
    if asset_type != "image":
        return []
    pn = min(60, max(30, limit * 6))
    url = f"{_API}?q={urllib.parse.quote(keyword)}&src=srp&sn=0&pn={pn}"
    # 360 在反爬/限流时会返回 HTML 或空响应，http_json 内部的 json.loads
    # 抛 JSONDecodeError。转成带可操作提示的 SourceError，notes 才能给出
    # 下一步，而不是把裸异常文本塞进台账。
    try:
        data = http_json(url)
    except json.JSONDecodeError as exc:
        raise SourceError(
            "HTTP 200 但返回非 JSON（可能被反爬/限流）："
            "改用 --source commons 或稍后重试；360 仅供中文兜底"
        ) from exc
    out: list[dict] = []
    for item in data.get("list", []):
        img = item.get("img") or ""
        if not img.startswith("http"):
            continue
        out.append(result(
            source=NAME,
            asset_type="image",
            url=img,
            title=(item.get("title") or "").strip(),
            page=(item.get("link") or "").replace("&amp;", "&"),
            author="",
            license="unknown（第三方聚合索引，请核实版权）",
            width=item.get("width"),
            height=item.get("height"),
        ))
        if len(out) >= limit:
            break
    return out


__all__ = ["NAME", "TYPES", "DESCRIPTION", "available", "search", "SourceError"]
