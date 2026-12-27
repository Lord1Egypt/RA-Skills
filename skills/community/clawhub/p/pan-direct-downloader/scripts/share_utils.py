#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分享链接文本解析与磁盘空间检查（夸克 / 百度通用）。

设计目标：用户直接粘贴「链接 + 提取码」整段文本时，自动补全 ?pwd=，
不必手工拼接 URL；同时提供下载前的可用空间检查。
"""

import ctypes
import os
import re
import shutil
import threading
import time
import urllib.parse

# 支持带或不带 https://、带 #/list/share/... 锚点的夸克 / 百度分享链接
SHARE_URL_RE = re.compile(
    r"(?:https?://)?(?:pan\.quark\.cn|pan\.baidu\.com)/s/[^\s<>\"'，。；、！？\)\]】]+",
    re.IGNORECASE,
)
PWD_QUERY_RE = re.compile(r"[?&](?:pwd|passcode)=([^&#]+)", re.IGNORECASE)
LABELED_PWD_RE = re.compile(
    r"(?:提取码|取件码|访问码|密码|口令|access\s*code|extraction\s*code|passcode|pwd|code)"
    r"\s*(?:是|为|is)?\s*[:：=]?\s*([A-Za-z0-9]{4})(?![A-Za-z0-9])",
    re.IGNORECASE,
)
STANDALONE_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z0-9]{4})(?![A-Za-z0-9])")
COMMON_WORDS = {
    "http", "https", "pan", "com", "cn", "file", "files", "share", "link",
    "copy", "code", "pwd", "save", "this", "that", "with", "from", "open",
    "the", "and", "for", "your", "download", "quark", "baidu", "pass",
    "name", "type", "size", "time", "date", "true", "false", "null",
}


def _append_pwd(url: str, pwd: str) -> str:
    """把提取码追加到链接的 query（保留 # 锚点）。"""
    if not pwd:
        return url
    base, sep, frag = url.partition("#")
    glue = "&" if "?" in base else "?"
    return f"{base}{glue}pwd={urllib.parse.quote(pwd)}{sep}{frag}"


def normalize_share_text(raw: str):
    """从任意粘贴文本中识别分享链接与提取码。

    返回 (normalized_url, pwd)；未找到分享链接时返回 ("", "")。
    - 已带 ?pwd= 的链接优先保留其提取码
    - 支持「链接 1234」「提取码：1234」「Access code: abcd」「密码是 abcd」等常见写法
    """
    if not raw:
        return "", ""
    text = str(raw).strip()
    m = SHARE_URL_RE.search(text)
    if not m:
        return "", ""
    url = m.group(0)
    if not url.lower().startswith("http"):
        url = "https://" + url
    url = url.rstrip(".,;:!?)]}>")

    q = PWD_QUERY_RE.search(url)
    pwd = urllib.parse.unquote(q.group(1)).strip() if q else ""
    if pwd:
        return url, pwd

    rest = text[:m.start()] + " " + text[m.end():]
    # 先找带标签的提取码
    labeled = LABELED_PWD_RE.findall(rest)
    if labeled:
        return _append_pwd(url, labeled[0]), labeled[0]

    # 再找链接「之后」独立的 4 位字母/数字 token（排除常见英文词）
    # 链接前面的独立 4 位串很可能是年份/编号，不作为提取码
    after_clean = LABELED_PWD_RE.sub(" ", text[m.end():])
    tokens = [t for t in STANDALONE_TOKEN_RE.findall(after_clean)
              if t.lower() not in COMMON_WORDS]
    if len(tokens) == 1:
        return _append_pwd(url, tokens[0]), tokens[0]
    return url, ""


def free_space(path: str) -> int:
    """返回 path 所在磁盘的可用字节数（优先 Windows API，失败回退 shutil）。"""
    p = os.path.abspath(path)
    while not os.path.isdir(p):
        parent = os.path.dirname(p)
        if parent == p:
            break
        p = parent
    try:
        if os.name == "nt":
            free = ctypes.c_ulonglong(0)
            if ctypes.windll.kernel32.GetDiskFreeSpaceExW(
                    ctypes.c_wchar_p(p), None, None, ctypes.byref(free)):
                return int(free.value)
    except Exception:
        pass
    try:
        return shutil.disk_usage(p).free
    except Exception:
        return 0


def remaining_bytes(picked, out_root: str) -> int:
    """估算实际还需写入的字节数（扣除已完成文件和 .part 已下部分）。"""
    from quark_dl import safe_name

    need = 0
    for e in picked:
        dest = os.path.join(out_root, *[safe_name(p) for p in e["path"].split("/")])
        if os.path.exists(dest) and os.path.getsize(dest) == e["size"]:
            continue
        part = dest + ".part"
        have = os.path.getsize(part) if os.path.exists(part) else 0
        need += max(0, int(e["size"]) - have)
    return need


class RateLimiter:
    """多线程共享的全局限速器（字节/秒），limit<=0 表示不限速。

    使用虚拟时钟顺序分配写入时间片，所有连接合计吞吐不超过 limit，
    且等待期间可被取消事件立即打断。
    """

    def __init__(self, limit_bps: int = 0):
        self.limit_bps = max(0, int(limit_bps or 0))
        self._lock = threading.Lock()
        self._next = 0.0

    def consume(self, n: int, cancel_event=None):
        if self.limit_bps <= 0 or n <= 0:
            return
        now = time.monotonic()
        with self._lock:
            start = max(now, self._next)
            end = start + n / self.limit_bps
            self._next = end
        wait = end - now
        if wait > 0:
            if cancel_event is not None:
                cancel_event.wait(wait)
            else:
                time.sleep(wait)
