"""Opt-in local gist of foreground blocks.

Only short sanitized summaries leave this module; raw window titles never do.
Enable with {"matter_summary": true} in the private review config.
"""

import datetime as dt
import re
from collections import Counter

from .intervals import clip_event, overlap
from .models import normalize_title

MAX_MATTER = 20
GENERIC = {
    "",
    "(untitled)",
    "无标题",
    "新标签页",
    "登录",
    "首页",
    "主会话",
    "主对话",
    "简单问答",
    "查看网站引擎",
    "全局",
    "小程序",
    "询问",
    "账号信息",
    "新对话",
    "新建对话",
    "new chat",
    "[URL omitted]",
    "[已隐藏]",
    "未知",
    "Messages",
}
APP_WORDS = {
    "chatgpt",
    "codex",
    "豆包",
    "grok",
    "claude",
    "deepseek",
    "ego lite",
    "google",
    "百度翻译",
    "百度",
    "browser",
    "飞书",
    "微信",
    "微信 (窗口",
    "网易邮箱大师",
    "upwork",
    "docs",
    "sheet",
}
HEADING = re.compile(
    r"^#{1,6}\s*|^(?:github|gitlab)\s*$|^[\W\d_]+$",
    re.IGNORECASE,
)
SUFFIX = re.compile(
    r"\s*[-–—|｜·]\s*(?:chatgpt|codex|豆包|grok|claude|deepseek|ego lite|google(?:\s+chrome)?|"
    r"百度翻译|豆包浏览器|飞书|微信|网易邮箱大师|docs|sheet)\s*$",
    re.IGNORECASE,
)
ALLOWED = re.compile(r"[^\w\u4e00-\u9fff ()（）\-、·]")


def gist(title, safe, projects=()):
    """Return a short local summary or '' when nothing safe remains."""
    text = normalize_title(title or "")
    if text.casefold() in {item.casefold() for item in GENERIC}:
        return ""
    if safe(text) != text or re.search(r"窗口|封私信|新标签页", text):
        return ""
    previous = None
    while previous != text:
        previous = text
        text = SUFFIX.sub("", text).strip()
    parts = [p.strip() for p in re.split(r"[|｜]", text)]
    parts = [p for p in parts if p and p.casefold() not in APP_WORDS]
    parts = [p for p in parts if p.casefold() not in {x.casefold() for x in projects}]
    parts = [p for p in parts if p.casefold() not in {item.casefold() for item in GENERIC}]
    if not parts:
        return ""
    text = max(parts, key=lambda p: (len(p), p))
    text = SUFFIX.sub("", text).strip(" -–—:：·、")
    text = ALLOWED.sub(" ", text)
    text = re.sub(r"^\([^)]*\)\s*", "", " ".join(text.split()))
    text = text.strip(" ()（）-、·")
    if len(text) > MAX_MATTER:
        head = text[:MAX_MATTER]
        if re.search(r"[a-z0-9]$", head) and " " in head:
            head = head.rsplit(" ", 1)[0]
        text = head.strip(" ()（）-、·")
    if HEADING.match(text) or len(text) < 2:
        return ""
    if len(text) == 2 and text not in {"热榜", "映稿"}:
        return ""
    if text[0] in "=+-@":
        return ""
    return text


def annotate(blocks, windows, active, start, end, safe):
    """Attach block['matter'] from sanitized foreground titles, in memory only."""
    spans = [
        (dt.datetime.fromisoformat(block["start"]), dt.datetime.fromisoformat(block["end"]))
        for block in blocks
    ]
    scores = [Counter() for _ in blocks]
    for event in windows:
        left, right = clip_event(event, start, end)
        if right <= left:
            continue
        seconds = overlap(left, right, active)
        if seconds <= 0:
            continue
        title = (event.get("data") or {}).get("title") or ""
        for index, (opened, closed) in enumerate(spans):
            shared = min(right, closed) - max(left, opened)
            if shared.total_seconds() > 0:
                scores[index][title] += seconds * (shared / (right - left))
    for block, score in zip(blocks, scores):
        names = [name for name in block.get("projects", []) if isinstance(name, str)]
        best, best_seconds = "", 0.0
        for title, seconds in score.most_common(12):
            text = gist(title, safe, names)
            if text and seconds > best_seconds:
                best, best_seconds = text, seconds
        if best:
            block["matter"] = best
            block["matter_seconds"] = round(best_seconds, 1)
    return blocks
