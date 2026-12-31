#!/usr/bin/env python3
"""HAR 私有录制后的脱敏、报告清洗和原子发布。"""
import json
import os
import re
import tempfile
from urllib.parse import unquote_plus, urlsplit, urlunsplit

MASK = "<已脱敏>"
SENSITIVE_HEADERS = frozenset((
    "cookie", "set-cookie", "authorization", "proxy-authorization",
    "x-csrf-token", "x-xsrf-token", "x-api-key", "x-auth-token",
))
_SECRET = re.compile(
    r"(?:password|passwd|pwd|passcode|token|secret|sessionid|session|sid|"
    r"csrf|xsrf|authorization|cookie|apikey|accesskey|signature|credential|sessionkey)$", re.I)
_URL = re.compile(r"""https?://(?:<已脱敏>|[^\s'"<>])+""", re.I)


def sensitive(name):
    key = re.sub(r"[^a-z0-9]", "", unquote_plus(str(name)).lower())
    return bool(_SECRET.search(key)) or key in ("code", "key", "auth", "sig")


def _form(text):
    parts = []
    for pair in re.split(r"([&;])", text):
        name, sep, value = pair.partition("=")
        if sep and sensitive(name):
            pair = name + "=" + MASK
        elif sep and "://" in unquote_plus(value):
            # 嵌套跳转 URL 也可能带有认证参数。
            if re.search(r"[?&#;][^=&;]+=", unquote_plus(value)):
                pair = name + "=" + MASK
        parts.append(pair)
    return "".join(parts)


def redact_url(url):
    if not url:
        return url
    try:
        p = urlsplit(url)
    except ValueError:
        return MASK
    host = p.netloc.rsplit("@", 1)[-1]
    fragment = p.fragment
    if "?" in fragment:
        route, query = fragment.split("?", 1)
        fragment = route + "?" + _form(query)
    else:
        fragment = _form(fragment)
    return urlunsplit((p.scheme, host, p.path, _form(p.query), fragment))


def redact_text(text):
    return _URL.sub(lambda m: redact_url(m.group()), text)


def redact_report(value):
    """复制结构化结果，保留参数名、结构和普通取数参数。"""
    if isinstance(value, dict):
        named_secret = sensitive(value.get("name", ""))
        return {k: MASK if sensitive(k) or (named_secret and k == "value") else redact_report(v)
                for k, v in value.items()}
    if isinstance(value, list):
        return [redact_report(v) for v in value]
    if isinstance(value, str):
        if value.startswith(("/", "?")) and "?" in value:
            return redact_url(value)
        return redact_text(value)
    return value


def redact_har_body(text):
    """解析完整请求体后再截断展示。无法可靠识别的请求体整体隐藏。"""
    if not text:
        return text
    if text.lstrip().startswith(("{", "[")):
        try:
            return json.dumps(redact_report(json.loads(text)), ensure_ascii=False)
        except ValueError:
            return MASK
    if "=" in text and "\n" not in text and "\r" not in text:
        return _form(text)
    return MASK


def write_private_json(path, data):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def sanitize_har(path, destination=None):
    """仅处理本次录制的文件。解析失败抛错，成功才原子发布到目标。"""
    with open(path, encoding="utf-8") as f:
        har = json.load(f)
    entries = har["log"]["entries"]
    if not isinstance(entries, list):
        raise ValueError("HAR entries 格式错误")
    count = 0

    def replace(item, key, new_value):
        nonlocal count
        if key in item and item[key] != new_value:
            item[key] = new_value
            count += 1

    for page in har["log"].get("pages") or []:
        replace(page, "title", redact_text(page.get("title", "")))
    for entry in entries:
        for section in ("request", "response"):
            part = entry.get(section) or {}
            for key in ("url", "redirectURL"):
                replace(part, key, redact_url(part.get(key)))
            for h in part.get("headers") or []:
                name = h.get("name", "").lower()
                if name in SENSITIVE_HEADERS or sensitive(name):
                    replace(h, "value", MASK)
                elif name in ("referer", "location", ":path", "origin"):
                    replace(h, "value", redact_url(h.get("value")))
            for cookie in part.get("cookies") or []:
                replace(cookie, "value", MASK)
            body = part.get("postData") or {}
            for params in (part.get("queryString"), body.get("params")):
                for param in params or []:
                    value = param.get("value", "")
                    if sensitive(param.get("name", "")):
                        replace(param, "value", MASK)
                    elif isinstance(value, str):
                        replace(param, "value", redact_text(value))
            if body.get("text"):
                replace(body, "text", redact_har_body(body["text"]))
            # 录制器默认 omit。即使运行环境返回响应正文，也不随 HAR 发布。
            content = part.get("content") or {}
            replace(content, "text", MASK)
    write_private_json(destination or path, har)
    return count
