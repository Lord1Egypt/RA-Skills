#!/usr/bin/env python3
"""编辑网址解析，以及 parser 局部补丁的字段过滤。

网络请求不在这里。fetch_work.py 与 apply_changes.py 共用本模块。
"""

from __future__ import annotations

import re
import urllib.parse

EDIT_KINDS = ("vectors", "editor")
RICHTEXT_TYPE = "richText"
RICHTEXT_KEY = "richTextCode"
MAX_RICHTEXT_LENGTH = 200_000
HEX_COLOR = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
WORK_ID = re.compile(r"[A-Za-z0-9_-]{8,64}")
CDN_HOST = "svg-cdn.creatby.com"
# 与编辑器 richTextHtmlRules / 微信图文规则一致。服务端入库前还会再清一次。
FORBIDDEN_TAGS = {
    "script",
    "iframe",
    "x-iframe",
    "object",
    "embed",
    "form",
    "input",
    "button",
    "style",
    "link",
    "title",
    "meta",
    "head",
    "body",
    "video",
    "audio",
    "canvas",
    "math",
    "foreignobject",
    "animate",
    "animatetransform",
    "animatemotion",
}
TAG_NAME = re.compile(r"</?\s*([a-zA-Z][\w:-]*)\b")
EVENT_ATTR = re.compile(r"""(?:\s|/)on[a-z]+\s*=""", re.IGNORECASE)
URL_ATTR = re.compile(
    r"""(?:href|src|action|formaction|poster)\s*=\s*(?:"([^"]*)"|'([^']*)')""",
    re.IGNORECASE,
)
STYLE_ATTR = re.compile(
    r"""style\s*=\s*(?:"([^"]*)"|'([^']*)')""",
    re.IGNORECASE,
)
DANGEROUS_URL = re.compile(
    r"^\s*(?:javascript|vbscript|data|file|about)\s*:",
    re.IGNORECASE,
)
DANGEROUS_STYLE = re.compile(
    r"expression\s*\(|@import|behavior\s*:|url\s*\(\s*['\"]?\s*(?:javascript|vbscript|data|file|about)\s*:",
    re.IGNORECASE,
)
FORBIDDEN_STYLE_PROPS = {"position", "float"}


def parse_work_url(raw: str, api_base: str) -> str:
    """从编辑网址取出作品 ID。主机必须与 api_base 一致。"""
    base = urllib.parse.urlparse(api_base.strip())
    parsed = urllib.parse.urlparse(raw.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(
            "请贴微排版作品编辑网址，例如 https://weipaiban.cn/vectors/作品ID"
        )
    host = parsed.hostname.lower().rstrip(".")
    base_host = (base.hostname or "").lower().rstrip(".")
    if host != base_host:
        raise ValueError("编辑网址的主机必须与 WEIPAIBAN_API_BASE 一致")
    parts = [part for part in parsed.path.split("/") if part]
    if parts and parts[0] == "links":
        raise ValueError(
            "这是预览链接。请改贴编辑网址：/vectors/作品ID 或 /editor/作品ID"
        )
    if len(parts) != 2 or parts[0] not in EDIT_KINDS:
        raise ValueError("编辑网址路径只能是 /vectors/作品ID 或 /editor/作品ID")
    return validate_work_id(parts[1])


def validate_work_id(raw: str) -> str:
    work_id = raw.strip()
    if not WORK_ID.fullmatch(work_id):
        raise ValueError("作品 ID 无法识别")
    return work_id


def edit_url(api_base: str, work_id: str) -> str:
    return f"{api_base.rstrip('/')}/vectors/{work_id}"


def is_richtext(element: dict) -> bool:
    return str(element.get("type") or "") == RICHTEXT_TYPE


def richtext_content_key(element: dict) -> str | None:
    """只认元素上已经存在的 richTextCode，不新增键。"""
    if RICHTEXT_KEY in element and isinstance(element.get(RICHTEXT_KEY), str):
        return RICHTEXT_KEY
    return None


def _style_value(match: re.Match[str]) -> str:
    return match.group(1) if match.group(1) is not None else match.group(2) or ""


def _check_style(style: str) -> None:
    if DANGEROUS_STYLE.search(style):
        raise ValueError("富文本样式含有不允许的值")
    for part in style.split(";"):
        name = part.split(":", 1)[0].strip().lower()
        if name in FORBIDDEN_STYLE_PROPS:
            raise ValueError(f"富文本样式不允许 {name}")


def validate_richtext_html(value: object) -> str:
    """按富文本规则检查 HTML。不合规则拒绝，不在这里改写。"""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("富文本内容不能为空")
    html = value.strip()
    if len(html) > MAX_RICHTEXT_LENGTH:
        raise ValueError(f"富文本内容不能超过 {MAX_RICHTEXT_LENGTH} 个字符")
    for match in TAG_NAME.finditer(html):
        name = match.group(1).lower()
        if name == "div":
            raise ValueError("富文本用 section，不要用 div")
        if name in FORBIDDEN_TAGS:
            raise ValueError(f"富文本不允许标签 {name}")
    if EVENT_ATTR.search(html):
        raise ValueError("富文本不允许事件属性")
    for match in URL_ATTR.finditer(html):
        url = _style_value(match).strip()
        if DANGEROUS_URL.match(url):
            raise ValueError("富文本不允许危险协议")
    for match in STYLE_ATTR.finditer(html):
        _check_style(_style_value(match))
    visible = re.sub(r"<[^>]+>", "", html)
    visible = visible.replace("&nbsp;", " ").replace("&#160;", " ").strip()
    if not visible and not re.search(r"<(?:img|svg)\b", html, re.IGNORECASE):
        raise ValueError("富文本内容不能为空")
    return html


def clip(value: object, limit: int = 40) -> str:
    text = str(value or "").replace("\n", " ").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def preview_element(element: dict) -> str:
    kind = str(element.get("type") or "")
    if kind == "text":
        return clip(element.get("text"))
    if kind == "rect":
        return str(element.get("fill") or "")
    if kind == "image":
        image = element.get("image") if isinstance(element.get("image"), dict) else {}
        width = image.get("width") or element.get("width")
        height = image.get("height") or element.get("height")
        if width and height:
            return f"{width}×{height}"
        return "图片"
    if kind == "slideshow":
        assets = element.get("assets") if isinstance(element.get("assets"), list) else []
        return f"{len(assets)} 张"
    if is_richtext(element):
        key = richtext_content_key(element)
        if not key:
            return "富文本（无内容字段）"
        return f"{key}: {clip(element.get(key))}"
    return kind or "未知"


def is_cdn_src(src: object) -> bool:
    if not isinstance(src, str) or not src:
        return False
    parsed = urllib.parse.urlparse(src)
    return (
        parsed.scheme == "https"
        and (parsed.hostname or "").lower() == CDN_HOST
        and bool(parsed.path)
    )


def _require_fill(value: object) -> str:
    if not isinstance(value, str) or not HEX_COLOR.fullmatch(value):
        raise ValueError("fill 必须是 #RGB 或 #RRGGBB")
    return value


def _require_text(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("文本不能为空")
    return value


def _image_src(patch: dict) -> str:
    image = patch.get("image")
    if not isinstance(image, dict) or "src" not in image:
        raise ValueError("图片补丁只能是 image.src")
    src = image.get("src")
    if not is_cdn_src(src):
        raise ValueError("image.src 必须是 https://svg-cdn.creatby.com 的永久链接")
    return src


def _existing_asset_ids(element: dict) -> set[str]:
    assets = element.get("assets")
    if not isinstance(assets, list):
        return set()
    return {
        asset["id"]
        for asset in assets
        if isinstance(asset, dict) and isinstance(asset.get("id"), str)
    }


def _slideshow_assets(element: dict, patch: dict) -> list[dict]:
    assets = patch.get("assets")
    if not isinstance(assets, list) or not assets:
        raise ValueError("轮播补丁必须是非空 assets 数组")
    known = _existing_asset_ids(element)
    cleaned = []
    seen: set[str] = set()
    for asset in assets:
        if not isinstance(asset, dict):
            raise ValueError("轮播 asset 必须是对象")
        asset_id = asset.get("id")
        src = asset.get("src")
        if not isinstance(asset_id, str) or not asset_id.strip():
            raise ValueError("轮播 asset 缺少 id")
        if asset_id not in known:
            raise ValueError(f"轮播里没有 asset {asset_id}")
        if asset_id in seen:
            raise ValueError(f"轮播 asset 重复：{asset_id}")
        seen.add(asset_id)
        if not is_cdn_src(src):
            raise ValueError("轮播 src 必须是 https://svg-cdn.creatby.com 的永久链接")
        cleaned.append({"id": asset_id, "src": src})
    return cleaned


def normalize_change(element: dict, patch: dict) -> tuple[dict, list[str]]:
    """按元素类型留下允许的字段。非法字段记入 dropped；补丁变空则报错。"""
    if not isinstance(patch, dict) or not patch:
        raise ValueError("补丁不能为空")
    kind = str(element.get("type") or "")
    dropped = [key for key in patch if key not in _allowed_keys(element)]
    kept = {key: patch[key] for key in patch if key not in dropped}

    if is_richtext(element):
        content_key = richtext_content_key(element)
        if not content_key:
            raise ValueError("该富文本元素没有可更新的内容字段")
        extra = [key for key in kept if key != content_key]
        dropped.extend(extra)
        if content_key not in kept:
            raise ValueError(f"富文本只能更新已有字段 {content_key}")
        return {content_key: validate_richtext_html(kept[content_key])}, dropped

    if kind == "text":
        result: dict = {}
        if "text" in kept:
            result["text"] = _require_text(kept["text"])
        if "fill" in kept:
            result["fill"] = _require_fill(kept["fill"])
        if not result:
            raise ValueError("文本元素只能更新 text 或 fill")
        return result, dropped

    if kind == "rect":
        if "fill" not in kept:
            raise ValueError("矩形元素只能更新 fill")
        return {"fill": _require_fill(kept["fill"])}, dropped

    if kind == "image":
        if "image" not in kept:
            raise ValueError("图片元素只能更新 image.src")
        image = patch.get("image")
        extra = []
        if isinstance(image, dict):
            extra = [key for key in image if key != "src"]
        return {"image": {"src": _image_src(patch)}}, dropped + [f"image.{key}" for key in extra]

    if kind == "slideshow":
        if "assets" not in kept:
            raise ValueError("轮播元素只能更新 assets")
        return {"assets": _slideshow_assets(element, patch)}, dropped

    raise ValueError(f"不支持的元素类型：{kind or '空'}")


def _allowed_keys(element: dict) -> set[str]:
    kind = str(element.get("type") or "")
    if is_richtext(element):
        key = richtext_content_key(element)
        return {key} if key else set()
    if kind == "text":
        return {"text", "fill"}
    if kind == "rect":
        return {"fill"}
    if kind == "image":
        return {"image"}
    if kind == "slideshow":
        return {"assets"}
    return set()


def build_payload(elements: list[dict], changes: list[dict]) -> dict:
    """合并为 POST /parser 的 elements 对象。"""
    if not isinstance(elements, list):
        raise ValueError("elements 必须是数组")
    if not isinstance(changes, list) or not changes:
        raise ValueError("没有任何改动")

    by_id: dict[str, dict] = {}
    for element in elements:
        if isinstance(element, dict) and isinstance(element.get("id"), str):
            by_id[element["id"]] = element

    payload: dict[str, dict] = {}
    dropped: dict[str, list[str]] = {}
    for change in changes:
        if not isinstance(change, dict):
            raise ValueError("每一条改动必须是对象")
        element_id = change.get("elementId")
        if not isinstance(element_id, str) or not element_id:
            raise ValueError("改动缺少 elementId")
        if element_id in payload:
            raise ValueError(f"元素重复：{element_id}")
        element = by_id.get(element_id)
        if element is None:
            raise ValueError(f"作品里没有元素 {element_id}")
        patch = change.get("patch")
        if not isinstance(patch, dict):
            raise ValueError(f"元素 {element_id} 缺少 patch")
        normalized, removed = normalize_change(element, patch)
        payload[element_id] = normalized
        if removed:
            dropped[element_id] = removed

    if not payload:
        raise ValueError("没有任何可提交的改动")
    return {"elements": payload, "dropped": dropped}


def self_test() -> None:
    base = "https://weipaiban.cn"
    assert (
        parse_work_url("https://weipaiban.cn/vectors/6a9ec6334e0964e53a1139bb", base)
        == "6a9ec6334e0964e53a1139bb"
    )
    assert (
        parse_work_url(
            "https://weipaiban.cn/editor/6a9ec6334e0964e53a1139bb/?from=share",
            base,
        )
        == "6a9ec6334e0964e53a1139bb"
    )
    assert (
        parse_work_url("http://127.0.0.1:3000/editor/abc12345", "http://127.0.0.1:3000")
        == "abc12345"
    )
    for bad in (
        "https://weipaiban.cn/links/preview123",
        "https://evil.com/vectors/6a9ec6334e0964e53a1139bb",
        "https://weipaiban.cn/vectors/6a9ec6334e0964e53a1139bb/edit",
        "not-a-url",
    ):
        try:
            parse_work_url(bad, base)
        except ValueError:
            continue
        raise AssertionError(bad)

    elements = [
        {"id": "t1", "type": "text", "text": "旧标题", "fill": "#333333"},
        {"id": "r1", "type": "rect", "fill": "#dddddd"},
        {
            "id": "i1",
            "type": "image",
            "image": {"src": "https://svg-cdn.creatby.com/old.png", "width": 800, "height": 600},
        },
        {
            "id": "s1",
            "type": "slideshow",
            "assets": [{"id": "a1", "src": "https://svg-cdn.creatby.com/a.png"}],
        },
        {"id": "h1", "type": "richText", "richTextCode": "<p>旧</p>", "text": "旧"},
    ]
    built = build_payload(
        elements,
        [
            {"elementId": "t1", "patch": {"text": "新标题", "fill": "#112233", "width": 10}},
            {"elementId": "r1", "patch": {"fill": "#1a5c2e", "text": "忽略"}},
            {
                "elementId": "i1",
                "patch": {
                    "image": {
                        "src": "https://svg-cdn.creatby.com/new.png?x-oss-process=image/resize,m_lfit,w_1080,h_1080",
                        "width": 1080,
                    }
                },
            },
            {
                "elementId": "s1",
                "patch": {
                    "assets": [{"id": "a1", "src": "https://svg-cdn.creatby.com/b.png", "title": "x"}]
                },
            },
            {"elementId": "h1", "patch": {"richTextCode": "<p>新</p>", "text": "新"}},
        ],
    )
    assert built["elements"]["t1"] == {"text": "新标题", "fill": "#112233"}
    assert "width" in built["dropped"]["t1"]
    assert built["elements"]["r1"] == {"fill": "#1a5c2e"}
    assert built["elements"]["i1"] == {
        "image": {
            "src": "https://svg-cdn.creatby.com/new.png?x-oss-process=image/resize,m_lfit,w_1080,h_1080"
        }
    }
    assert "image.width" in built["dropped"]["i1"]
    assert built["elements"]["s1"]["assets"] == [
        {"id": "a1", "src": "https://svg-cdn.creatby.com/b.png"}
    ]
    assert built["elements"]["h1"] == {"richTextCode": "<p>新</p>"}
    assert "text" in built["dropped"]["h1"]

    try:
        build_payload(elements, [])
    except ValueError:
        pass
    else:
        raise AssertionError("空改动应失败")

    try:
        build_payload(
            elements,
            [{"elementId": "i1", "patch": {"image": {"src": "https://example.com/a.png"}}}],
        )
    except ValueError:
        pass
    else:
        raise AssertionError("站外图片应失败")

    try:
        build_payload(elements, [{"elementId": "missing", "patch": {"fill": "#fff"}}])
    except ValueError:
        pass
    else:
        raise AssertionError("未知元素应失败")

    fill_only, removed = normalize_change(elements[0], {"fill": "#abcdef"})
    assert fill_only == {"fill": "#abcdef"}
    assert removed == []
    try:
        normalize_change(
            elements[3],
            {"assets": [{"id": "missing", "src": "https://svg-cdn.creatby.com/b.png"}]},
        )
    except ValueError:
        pass
    else:
        raise AssertionError("未知轮播 asset 应失败")

    styled = {"id": "h2", "type": "richText", "richTextCode": "<section><p>旧</p></section>"}
    patch, dropped = normalize_change(
        styled,
        {"richTextCode": '<section style="color:#333"><p>新<strong>粗</strong></p></section>'},
    )
    assert patch == {
        "richTextCode": '<section style="color:#333"><p>新<strong>粗</strong></p></section>'
    }
    assert dropped == []
    missing_field = {"id": "h3", "type": "richText", "text": "<p>旧</p>"}
    try:
        normalize_change(missing_field, {"richTextCode": "<p>新</p>"})
    except ValueError:
        pass
    else:
        raise AssertionError("缺少 richTextCode 应失败")
    for illegal in (
        "<script>alert(1)</script><p>新</p>",
        "<div><p>新</p></div>",
        '<p><a href="javascript:alert(1)">新</a></p>',
        '<p style="position:absolute">新</p>',
        '<p onclick="alert(1)">新</p>',
        "<p></p>",
        '<svg><animate attributeName="x"/></svg>',
    ):
        try:
            normalize_change(elements[4], {"richTextCode": illegal})
        except ValueError:
            continue
        raise AssertionError(illegal)
    try:
        normalize_change(elements[4], {"richTextCode": "   "})
    except ValueError:
        pass
    else:
        raise AssertionError("空白富文本应失败")
    assert preview_element({"type": "rect", "fill": "#abc"}) == "#abc"
    assert preview_element(elements[4]) == "richTextCode: <p>旧</p>"
    print("ok")


if __name__ == "__main__":
    self_test()
