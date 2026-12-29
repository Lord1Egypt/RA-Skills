#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""下载直链与 HTTP 重定向的域名白名单校验。

只允许夸克 / 百度官方 API 与其官方 CDN，以及本机回环地址（仅用于 Edge CDP 登录）。
任何返回的非白名单直链或 30x 跳转目标都会被拒绝，避免跟随未知第三方域名。
跨源跳转时自动剥离调用方显式传入的敏感请求头（Cookie / Authorization 等），
避免凭据被带到其它官方主机。
"""

from urllib.parse import urljoin, urlparse

# 精确匹配的官方 API 主机
ALLOWED_EXACT_HOSTS = frozenset({
    "pan.quark.cn",
    "drive.quark.cn",
    "drive-pc.quark.cn",
    "drive-h.quark.cn",
    "vt.quark.cn",
    "pan.baidu.com",
    "passport.baidu.com",
    "d.pcs.baidu.com",
})

# 后缀匹配：夸克 CDN（dl-c-*.drive.quark.cn）、百度 PCS CDN（*.pcs.baidu.com）、百度存储节点（*.baidupcs.com）
# 刻意不开放整个 *.baidu.com，仅覆盖实际使用的官方 API 与 CDN 子域
ALLOWED_HOST_SUFFIXES = (".drive.quark.cn", ".pcs.baidu.com", ".baidupcs.com")

MAX_REDIRECTS = 6
_REDIRECT_CODES = frozenset((301, 302, 303, 307, 308))

# 跨源跳转时会被剥离的敏感请求头（大小写不敏感）
_SENSITIVE_LOWER = frozenset((
    "cookie", "cookie2", "cookie2;", "authorization",
    "proxy-authorization", "proxy-authorisation", "proxy-auth", "proxy-authority",
))


class BlockedURL(ValueError):
    """目标域名或协议不在允许范围内。"""


def is_allowed_host(host: str, *, allow_local: bool = False) -> bool:
    """判断主机名是否属于允许范围（大小写不敏感）。"""
    h = (host or "").strip().lower().rstrip(".")
    if not h:
        return False
    if allow_local and h in ("127.0.0.1", "localhost"):
        return True
    return h in ALLOWED_EXACT_HOSTS or h.endswith(ALLOWED_HOST_SUFFIXES)


def check_url(url: str, *, allow_local: bool = False) -> str:
    """校验 URL 并返回规范化主机名；不合法时抛出 BlockedURL。"""
    try:
        p = urlparse(url)
    except Exception as e:
        raise BlockedURL(f"无法解析 URL：{e}") from e
    host = (p.hostname or "").lower()
    if p.username or p.password:
        raise BlockedURL("拒绝携带凭据信息的 URL")
    if allow_local and p.scheme in ("http", "ws") and host in ("127.0.0.1", "localhost"):
        return host
    if p.scheme != "https":
        raise BlockedURL(f"拒绝非 HTTPS 链接（{p.scheme or '无协议'}）")
    if p.port not in (None, 443):
        raise BlockedURL(f"拒绝非标准端口（{p.port}）")
    if not is_allowed_host(host, allow_local=allow_local):
        raise BlockedURL(f"拒绝非授权域名：{host or '空主机'}")
    return host


def _same_origin(a: str, b: str) -> bool:
    """两 URL 是否同源（协议 + 主机 + 端口）。"""
    try:
        pa, pb = urlparse(a), urlparse(b)
        return (pa.scheme == pb.scheme and pa.hostname == pb.hostname
                and (pa.port or 0) == (pb.port or 0))
    except Exception:
        return False


def _stripped_headers(headers):
    """返回剥掉敏感请求头的新 headers（不修改原对象）。"""
    if not headers:
        return headers
    try:
        out = {}
        for k, v in headers.items():
            if str(k).strip().lower() in _SENSITIVE_LOWER:
                continue
            out[k] = v
        return out
    except Exception:
        return headers


def guarded_request(session, method: str, url: str, *,
                    max_redirects: int = MAX_REDIRECTS,
                    allow_local: bool = False, **kwargs):
    """逐跳校验重定向目标，仅在白名单域名内跟随；返回最终 Response。

    每跳在发起请求之前校验目标 URL；跨源跳转时剥离显式传入的敏感请求头
    （Cookie / Authorization 等），Cookie 由带域限定的容器按目标主机自行匹配。
    任何非白名单目标立即抛 BlockedURL，绝不连接到未授权主机。
    """
    method = (method or "GET").upper()
    cur = url
    seen = set()
    kwargs["allow_redirects"] = False
    sent = kwargs.get("headers")
    first = ""
    for hop in range(max_redirects + 1):
        check_url(cur, allow_local=allow_local)
        if cur in seen:
            raise BlockedURL("检测到重定向循环")
        seen.add(cur)
        if hop == 0:
            first = cur
            hop_headers = sent
        elif _same_origin(first, cur):
            hop_headers = sent
        else:
            hop_headers = _stripped_headers(sent)
        call_kwargs = dict(kwargs)
        if sent is not None:
            call_kwargs["headers"] = hop_headers
        if method == "GET":
            r = session.get(cur, **call_kwargs)
        else:
            r = session.request(method, cur, **call_kwargs)
        if r.status_code in _REDIRECT_CODES and method != "GET":
            # 非 GET 请求（含凭据/表单的 POST）不回发跳转：避免 307/308 把凭据请求体重发到别的主机
            r.close()
            raise BlockedURL("非 GET 请求遇到重定向，已中止（不重发凭据请求体）")
        if r.status_code not in _REDIRECT_CODES or not r.headers.get("Location"):
            return r
        if hop >= max_redirects:
            r.close()
            raise BlockedURL(f"重定向次数超过 {max_redirects} 次")
        nxt = urljoin(cur, r.headers["Location"])
        r.close()
        cur = nxt
    raise BlockedURL("重定向次数过多")


def guarded_get(session, url: str, *, max_redirects: int = MAX_REDIRECTS,
                allow_local: bool = False, **kwargs):
    """guarded_request 的 GET 便捷入口（兼容旧调用）。"""
    return guarded_request(session, "GET", url, max_redirects=max_redirects,
                           allow_local=allow_local, **kwargs)


def guarded_post(session, url: str, *, max_redirects: int = MAX_REDIRECTS,
                 allow_local: bool = False, **kwargs):
    """guarded_request 的 POST 便捷入口。"""
    return guarded_request(session, "POST", url, max_redirects=max_redirects,
                           allow_local=allow_local, **kwargs)


def read_prefix(resp, limit: int = 400) -> str:
    """流式读取响应正文的限长前缀，避免错误响应被整段读入内存。"""
    out = []
    got = 0
    try:
        for ch in resp.iter_content(1024):
            if ch:
                out.append(ch)
                got += len(ch)
                if got >= limit:
                    break
    except Exception:
        pass
    try:
        if not out:
            # 非流式响应（或测试桩）没有可迭代的分块时，才回退到 text，并只截取限长前缀
            txt = getattr(resp, "text", "") or ""
            return str(txt)[:limit]
    except Exception:
        pass
    try:
        data = b"".join(out)[:limit]
    except Exception:
        data = ""
    try:
        return data.decode("utf-8", "replace")
    except Exception:
        return ""
