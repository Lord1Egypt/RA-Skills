#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_site — L0 侦察层：给一个 URL，自动回答「这是什么站？数据在哪？要不要浏览器？」

**这是本 skill 的分水岭**：取代"让用户 F12 → Network → 手工记录 URL/参数/Cookie"。
侦察完直接给出通道推荐（C1–C5）与可执行的下一步，而不是让人猜。

三种侦察深度
============
    默认（仅 HTTP）      快、无浏览器。足以判定 SSR 站点、发现数据岛、识别分页形态
    --with-browser       加 HAR 接口嗅探 → 常能发现可重放的 JSON 接口，
                         从而把任务从 C3/C4 **降级到 C1**（成本差一个量级）
    --cdp <endpoint>     用用户已登录的浏览器侦察内部系统（免抓 Cookie）

用法
====
    python3 probe_site.py https://example.invalid/list
    python3 probe_site.py https://example.invalid/list --cookie-env WEB_USE_COOKIE
    python3 probe_site.py https://example.invalid/list --with-browser --har rec.har
    python3 probe_site.py https://example.invalid/list --cdp http://127.0.0.1:9333
    python3 probe_site.py https://example.invalid/list --json          # 只输出 profile.json
    python3 probe_site.py https://example.invalid/list --with-browser --out profile.json --interact "#search" --approve interact

    python3 probe_site.py --selftest      # 离线自测（不发网络请求）
"""
from __future__ import print_function

import argparse
import json
import os
import shlex
import re
import sys
import tempfile
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    import html_extract as hx
except ImportError as e:
    sys.exit("缺少同目录 html_extract.py（%s）" % e)

__version__ = "2.9.0"

import credentials
import access_policy
from har_guard import (redact_har_body, redact_report, redact_text, redact_url,
                       sanitize_har, sensitive, write_private_json)

# 静态资源后缀：嗅探时直接排除
_STATIC_EXT = (".js", ".css", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg",
               ".ico", ".woff", ".woff2", ".ttf", ".eot", ".map", ".mp4", ".mp3",
               ".webm", ".zip", ".gz", ".pdf", ".avif")
# 统计 / 监控 / 广告域名：必然不是业务数据接口
_NOISE_HOST = ("google-analytics", "googletagmanager", "doubleclick", "facebook",
               "hm.baidu.com", "sentry", "clarity.ms", "hotjar", "cloudflareinsights",
               "cnzz.com", "51.la", "umeng", "bugsnag", "newrelic", "datadog",
               "adsystem", "advert", "matomo", "growingio", "beacon", "track.")
# 数据接口的强特征字段名
_DATA_KEY_HINTS = ("rows", "total", "list", "data", "items", "records", "content",
                   "result", "results", "datas", "row", "entries", "docs", "count")
# 分页参数名
_PAGE_PARAMS = ("page", "pagenum", "pageno", "pageindex", "pagesize", "size",
                "limit", "offset", "cursor", "start", "skip", "current", "pn", "p")
# 登录页特征
_LOGIN_HINTS = ("login", "signin", "sign-in", "sso", "passport", "auth",
                "登录", "统一身份认证", "用户名", "密码")


# ---------------------------------------------------------------------------
# HTTP 侦察
# ---------------------------------------------------------------------------
class RobotsDenied(Exception):
    """侦察目标或同源跳转受 robots 限制。"""


def _parse_robots(text):
    """合并 web-use 专属组，缺省使用所有通配组。"""
    groups = []
    agents, rules = [], []
    sitemaps = []
    for line in text.lstrip("\ufeff").splitlines():
        name, sep, value = line.partition("#")[0].partition(":")
        if not sep:
            continue
        name, value = name.strip().lower(), value.strip()
        if name == "sitemap" and value:
            sitemaps.append(value)
        elif name == "user-agent":
            if rules:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(value.lower())
        elif agents and name in ("disallow", "allow", "crawl-delay"):
            rules.append((name, value))
    groups.append((agents, rules))
    agent = "web-use" if any("web-use" in names for names, _ in groups) else "*"
    selected = [(k, v) for names, rules in groups if agent in names for k, v in rules if v]
    disallow = [v for k, v in selected if k == "disallow"]
    allow = [v for k, v in selected if k == "allow"]
    delay = next((v for k, v in selected if k == "crawl-delay" and v.isdecimal()), None)
    return {"exists": True, "agent": agent, "disallow_count": len(disallow),
            "disallow": disallow, "allow": allow, "target_disallowed": False,
            "crawl_delay": int(delay) if delay and len(delay) < 10 else None,
            "sitemaps": sitemaps[:5]}


def _robots_path(value):
    """统一非 ASCII 字符与百分号编码，保留编码的路径分隔符。"""
    from urllib.parse import quote

    def normalize(match):
        char = chr(int(match.group(1), 16))
        if char.isascii() and (char.isalnum() or char in "-._~"):
            return char
        return match.group().upper()

    return re.sub(r"%([0-9a-fA-F]{2})", normalize, quote(value, safe="/%?&=;:+*,$!@'()[]"))


def _matches_rule(path, rule):
    # 只解释 * 和末尾 $，不把站点返回的规则当正则执行。
    exact = rule.endswith("$")
    parts = (rule[:-1] if exact else rule).split("*")
    if len(parts) == 1:
        return path == parts[0] if exact else path.startswith(parts[0])
    if not path.startswith(parts[0]):
        return False
    pos = len(parts[0])
    for part in parts[1:-1]:
        start = path.find(part, pos)
        if start < 0:
            return False
        pos = start + len(part)
    return path.endswith(parts[-1], pos) if exact else path.find(parts[-1], pos) >= 0


def _path_disallowed(path, disallow, allow):
    """最长匹配优先，同长时 Allow 优先。"""
    target = _robots_path(path or "/")
    best = (-1, True)
    for allowed, rules in ((False, disallow), (True, allow)):
        for item in rules:
            rule = _robots_path(item)
            if rule and _matches_rule(target, rule):
                best = max(best, (len(rule), allowed))
    return not best[1]


def probe_http(url, cookie=None, timeout=30, verify_ssl=True, robots_authorized=False):
    """纯 HTTP 侦察：状态、重定向链、响应头、编码、robots、登录页特征。

    返回 dict。注意：**不抛异常**，网络错误也返回结构化结果，
    让调用方能看到"卡在哪一步"。
    """
    from urllib.parse import urljoin
    out = {
        "url": url, "final_url": None, "ok": False, "error": None,
        "status": None, "redirect_chain": [],
        "content_type": None, "server": None, "encoding_http": None,
        "encoding_meta": None, "encoding_final": None, "encoding_source": None,
        "bytes": 0, "html": None, "is_html": False, "is_json": False,
        "json_sample": None, "auth_required": False, "login_hints": [],
        "robots": None, "sitemap": None,
        "security_headers": {}, "set_cookie_count": 0, "cors": None,
    }
    try:
        import requests
    except ImportError:
        out["blocked"] = True
        out["error"] = "requests 未安装"
        return out

    import web_client as wc
    rr = None
    try:
        s = wc.make_session(cookie, target=url)
        public = wc.make_session(target=url)
        robots_url = urljoin(url, "/robots.txt")
        rr = public.get(robots_url, timeout=min(timeout, 10), verify=verify_ssl,
                        allow_redirects=False)
        if rr.status_code == 200:
            policy = _parse_robots(rr.content.decode("utf-8-sig", "replace"))
            out["robots"] = policy
            if policy["sitemaps"]:
                out["sitemap"] = policy["sitemaps"][0]

            def check_target(path):
                if _path_disallowed(path, policy["disallow"], policy["allow"]):
                    policy["target_disallowed"] = True
                    if not robots_authorized:
                        raise RobotsDenied("robots.txt 限制此路径，已暂停。确认有权访问后可加 --robots-authorized")

            s.check_path = check_target
        elif rr.status_code not in (404, 410, 204) and not robots_authorized:
            raise RobotsDenied("robots.txt 无法确认（HTTP %d），已暂停。确认有权访问后可加 --robots-authorized"
                               % rr.status_code)
        r = s.get(url, timeout=timeout, allow_redirects=True, verify=verify_ssl)
    except (RobotsDenied, wc.OriginError) as e:
        out.update(blocked=True, error=str(e))
        return out
    except Exception as e:
        out["error"] = "%s: %s" % (type(e).__name__, redact_text(str(e))[:200])
        if rr is None:
            out["blocked"] = True
            out["error"] = "robots.txt 预检失败，请检查网络后重试。" + out["error"]
        return out

    out["status"] = r.status_code
    out["final_url"] = r.url
    out["redirect_chain"] = [{"status": h.status_code, "url": h.headers.get("Location", "")}
                             for h in r.history]
    h = r.headers
    out["content_type"] = h.get("Content-Type", "")
    out["server"] = h.get("Server", "")
    out["bytes"] = len(r.content)
    out["set_cookie_count"] = len(h.get("Set-Cookie", "").split(",")) if h.get("Set-Cookie") else 0
    out["cors"] = h.get("Access-Control-Allow-Origin")
    out["security_headers"] = {k: h.get(k) for k in
                               ("Content-Security-Policy", "X-Frame-Options",
                                "Strict-Transport-Security", "X-Robots-Tag")
                               if h.get(k)}
    out["ok"] = 200 <= r.status_code < 400

    raw = r.content
    ct = (out["content_type"] or "").lower()
    out["is_json"] = "json" in ct
    out["is_html"] = ("html" in ct) or (not out["is_json"] and raw[:512].lstrip()[:1] == b"<")

    # 编码三源仲裁（复用 L2）
    enc_http, src1 = hx.detect_encoding(dict(h), None)
    out["encoding_http"] = enc_http if src1 == "http_header" else None
    enc_meta, src2 = hx.detect_encoding(None, raw)
    out["encoding_meta"] = enc_meta if src2 == "meta_tag" else None
    enc, src = hx.detect_encoding(dict(h), raw)
    out["encoding_final"], out["encoding_source"] = enc, src
    out["encoding_conflict"] = bool(out["encoding_http"] and out["encoding_meta"]
                                    and out["encoding_http"] != out["encoding_meta"])

    if out["is_json"]:
        try:
            data = hx.loads_tolerant(raw) if hasattr(hx, "loads_tolerant") else json.loads(
                raw.decode(enc, "replace"))
            out["json_sample"] = _summarize_json(data)
        except Exception as e:
            out["json_sample"] = {"error": str(e)[:120]}
    elif out["is_html"]:
        try:
            text, _, _ = hx.decode_html(raw, dict(h))
            out["html"] = text
        except Exception as e:
            out["error"] = "HTML 解码失败: %s" % e
            out["html"] = raw.decode(enc, "replace")

    # 登录态判定
    blob = "%s %s" % (out["final_url"] or "", (out["html"] or "")[:4000])
    blob_l = blob.lower()
    hints = [w for w in _LOGIN_HINTS if w in blob_l or w in blob]
    # 重定向到登录页 / 页面里有登录表单 → 需要认证
    has_pwd_field = bool(re.search(r'<input[^>]+type=["\']password["\']', blob, re.I))
    redirected_to_login = any("login" in (c.get("url") or "").lower()
                             or "sso" in (c.get("url") or "").lower()
                             for c in out["redirect_chain"])
    if has_pwd_field or redirected_to_login or (len(hints) >= 2 and out["bytes"] < 20000):
        out["auth_required"] = True
        out["login_hints"] = hints[:5]
    elif hints and out["bytes"] < 8000:
        out["auth_required"] = True
        out["login_hints"] = hints[:5]

    policy = out["robots"] or {}
    if not out["sitemap"] and not _path_disallowed("/sitemap.xml", policy.get("disallow", []),
                                                      policy.get("allow", [])):
        try:
            sm = public.get(urljoin(url, "/sitemap.xml"), timeout=10, verify=verify_ssl,
                            allow_redirects=False)
            if sm.status_code == 200 and sm.content.strip():
                out["sitemap"] = sm.url
        except requests.RequestException:
            pass
    return out


def _summarize_json(data, depth=0):
    """把 JSON 响应压缩成"结构摘要"：只留 key 与数组长度，不留业务数据（避免泄漏与体积爆炸）。"""
    if depth > 4:
        return "..."
    if isinstance(data, dict):
        out = {}
        for k, v in list(data.items())[:24]:
            out[k] = _summarize_json(v, depth + 1)
        return out
    if isinstance(data, list):
        return {"__array_len__": len(data),
                "__sample__": _summarize_json(data[0], depth + 1) if data else None}
    if isinstance(data, str):
        return "str(%d)" % len(data)
    return type(data).__name__


# ---------------------------------------------------------------------------
# HTML 结构侦察
# ---------------------------------------------------------------------------
def probe_html(html_text, url=""):
    """在 HTTP 拿到的原始 HTML 上做结构分析（框架/表格/链接/分页/数据岛/表单）。"""
    if not html_text:
        return {"error": "无 HTML 内容"}
    fw = hx.detect_framework(html_text)
    tables = hx.extract_tables(html_text)
    # 交叉验证：页面已含数据表时，"可见文本少"的 SPA 空壳启发式不得一票否决——
    # 表格数据行本身就是内容已在服务端渲染的最硬证据（比字符数启发式可靠）。
    # 原始判定保留在 needs_browser_raw / reason_raw，便于溯源。
    _strong = [t for t in tables if (t.get("score") or 0) >= 0.30 and t.get("n_rows", 0) >= 2]
    if _strong and (fw.get("needs_browser") or fw.get("spa_shell")):
        fw["needs_browser_raw"] = fw.get("needs_browser")
        fw["reason_raw"] = fw.get("reason")
        fw["spa_shell_raw"] = fw.get("spa_shell")
        fw["needs_browser"] = False
        fw["spa_shell"] = False
        fw["table_override"] = True
        fw["reason"] = ("可见文本仅 %d 字符，但 HTML 已含数据表（%s，%d 行 × %d 列）"
                        "——表格即数据已渲染的硬证据 → C2 够用" % (
                            fw.get("visible_chars", 0), _strong[0].get("selector"),
                            _strong[0].get("n_rows", 0), _strong[0].get("n_cols", 0)))
    links = hx.extract_links(html_text, url)
    pager = hx.detect_paginator(html_text, url)
    forms = _probe_forms(html_text)
    iframe = _probe_iframes(html_text, url)
    return {
        "framework": fw,
        "tables": [{k: t.get(k) for k in
                    ("selector", "n_rows", "n_cols", "score", "headers", "caption",
                     "is_nested", "in_form", "merged_cells")}
                   for t in tables[:8]],
        "table_count": len(tables),
        "best_table": ({k: v for k, v in tables[0].items() if k not in ("rows", "grid")}
                       if tables else None),
        "links": {
            "total": len(links),
            "same_host": sum(1 for l in links if l.get("same_host")),
            "needs_click": sum(1 for l in links if l.get("needs_click")),
            "sample": [{"text": l["text"], "url": l["abs_url"]}
                       for l in links[:15]],
        },
        "paginator": {k: v for k, v in pager.items() if k != "candidates"},
        "paginator_candidates": pager.get("candidates", [])[:6],
        "forms": forms,
        "iframes": iframe,
        "meta": _probe_meta(html_text),
    }


def _probe_meta(html_text):
    """抽 title / og:* / description，用于命名产出文件。"""
    root = hx.parse_html(html_text)
    m = {}
    t = root.xpath("//title/text()")
    m["title"] = hx.clean_text(t[0]) if t else ""
    for prop in ("og:title", "og:description", "og:type", "og:site_name", "description"):
        got = root.xpath("//meta[@property='%s']/@content" % prop) or \
              root.xpath("//meta[@name='%s']/@content" % prop)
        if got:
            m[prop.replace(":", "_")] = hx.clean_text(got[0])[:200]
    return m


def _probe_forms(html_text):
    """找登录/查询表单：C4 通道要知道该填哪些字段、提交到哪。"""
    root = hx.parse_html(html_text)
    forms = []
    for f in root.xpath("//form")[:6]:
        fields = []
        for inp in f.xpath(".//input|.//select|.//textarea"):
            typ = (inp.get("type") or "text").lower()
            if typ in ("hidden",):
                fields.append({"name": inp.get("name") or "", "type": typ,
                               "value": "<已脱敏>", "hidden": True})
                continue
            fields.append({
                "name": inp.get("name") or inp.get("id") or "",
                "type": typ,
                "placeholder": inp.get("placeholder") or "",
                "required": inp.get("required") is not None,
                "id": inp.get("id") or "",
            })
        action = f.get("action") or ""
        forms.append({
            "action": hx._urljoin("", action),
            "method": (f.get("method") or "get").lower(),
            "id": f.get("id") or "",
            "is_login": bool(f.xpath(".//input[@type='password']")),
            "fields": fields[:14],
            "submit_selector": hx._element_selector(
                (f.xpath(".//button[@type='submit']|.//input[@type='submit']|.//button") or [None])[0]),
        })
    return forms


def _probe_iframes(html_text, url):
    """找 iframe：数据可能在 iframe 里，主页面 selector 会找不到。"""
    root = hx.parse_html(html_text)
    out = []
    for f in root.xpath("//iframe")[:8]:
        src = f.get("src") or f.get("data-src") or ""
        out.append({"src": hx._urljoin(url, src), "id": f.get("id") or "",
                    "name": f.get("name") or "",
                    "selector": hx._element_selector(f)})
    return out


# ---------------------------------------------------------------------------
# HAR 接口嗅探（核心价值：把 C3/C4 降级到 C1）
# ---------------------------------------------------------------------------
def sniff_apis_from_har(har_path, base_url="", top_n=12):
    """从 HAR 里挑出「疑似业务数据接口」并打分排序，给出可重放的 curl。

    打分逻辑（实测调出来的权重）：
        content-type 含 json                     +40
        响应体是数组且长度 > 3                    +25
        数组元素是对象且 key 数 > 4               +15
        命中 rows/total/list/data/items 等字段名  +15
        请求参数含 page/size/limit/offset/cursor  +10
        同源                                     +5
        GET（可重放性最好）                        +3
        静态资源后缀                              -100
        统计/监控/广告域名                         -50
        POST 且请求体巨大（可能是提交而非查询）      -8

    返回 list[{url, method, score, why[], params, sample_keys, array_len,
               replayable, curl, response_shape}]，按分数降序。
    """
    if not har_path or not os.path.exists(har_path):
        return {"error": "HAR 文件不存在: %s" % har_path, "apis": []}
    try:
        with open(har_path, encoding="utf-8") as f:
            har = json.load(f)
    except Exception as e:
        return {"error": "HAR 解析失败: %s" % e, "apis": []}

    from urllib.parse import urlparse, parse_qs, urlunparse
    base_host = (urlparse(base_url).netloc or "").lower() if base_url else ""
    entries = har.get("log", {}).get("entries", [])
    results = []
    for e in entries:
        req = e.get("request", {})
        resp = e.get("response", {})
        url = req.get("url", "")
        if not url:
            continue
        method = (req.get("method") or "GET").upper()
        score, why = 0, []
        parsed = urlparse(url)
        path_lower = parsed.path.lower()
        host = (parsed.netloc or "").lower()

        # 排除项
        if any(path_lower.endswith(ext) or (ext + "?") in path_lower for ext in _STATIC_EXT):
            continue
        if any(n in host for n in _NOISE_HOST):
            continue

        ct = ""
        for hh in resp.get("headers", []):
            if hh.get("name", "").lower() == "content-type":
                ct = hh.get("value", "").lower()
                break
        if "json" in ct:
            score += 40
            why.append("响应 content-type=json (+40)")
        else:
            # 非 JSON 且非 HTML → 多半是静态资源或二进制
            if ct and "html" not in ct and "json" not in ct:
                score -= 30
                why.append("响应类型 %s (-30)" % ct[:30])

        # 响应体分析
        body_txt = (resp.get("content", {}).get("text") or "")
        array_len, sample_keys, shape = None, [], None
        if body_txt:
            try:
                data = json.loads(body_txt, strict=False)
                shape = _summarize_json(data)
                arr = _find_array(data)
                if arr is not None:
                    array_len = len(arr)
                    if array_len > 3:
                        score += 25
                        why.append("响应含数组长度 %d (+25)" % array_len)
                    if arr and isinstance(arr[0], dict):
                        sample_keys = list(arr[0].keys())[:20]
                        if len(sample_keys) > 4:
                            score += 15
                            why.append("数组元素含 %d 个字段 (+15)" % len(sample_keys))
                if isinstance(data, dict):
                    hit = [k for k in data.keys() if str(k).lower() in _DATA_KEY_HINTS]
                    if hit:
                        score += 15
                        why.append("命中数据字段名 %s (+15)" % ",".join(hit[:4]))
                    for k in ("total", "count", "totalCount", "totalElements"):
                        if k in data:
                            score += 5
                            why.append("含总数 %s (+5)" % k)
                            break
            except Exception:
                pass
        if not body_txt:
            score -= 12
            why.append("HAR 未录响应体 (-12)；重录时去掉 content=omit")

        # 分页参数
        qs = {k.lower(): v for k, v in parse_qs(parsed.query).items()}
        page_hits = [k for k in qs if k in _PAGE_PARAMS]
        if page_hits:
            score += 10
            why.append("含分页参数 %s (+10)" % ",".join(page_hits))
        # 同源
        if base_host and host == base_host:
            score += 5
            why.append("同源 (+5)")
        elif base_host:
            score -= 3
        if method == "GET":
            score += 3
            why.append("GET 易重放 (+3)")
        else:
            post_size = (req.get("postData", {}) or {}).get("text", "")
            if len(post_size) > 4000:
                score -= 8
                why.append("POST 体较大，可能是提交而非查询 (-8)")

        # 请求头里有哪些凭据（重放要用）
        auth_headers = {}
        for hh in req.get("headers", []):
            n = hh.get("name", "").lower()
            if n in ("cookie", "authorization", "x-csrf-token", "xsrf-token",
                     "x-requested-with", "referer", "x-token", "token"):
                auth_headers[hh["name"]] = _mask(hh.get("value", ""))

        # 可重放性：有凭据 + GET/带 JSON 体
        replayable = score >= 45
        results.append({
            "url": redact_url(url),
            "method": method,
            "score": score,
            "why": why,
            "params": redact_report({k: v[0] if len(v) == 1 else v for k, v in qs.items()}),
            "sample_keys": sample_keys,
            "array_len": array_len,
            "response_shape": shape,
            "status": resp.get("status"),
            "replayable": replayable,
            "auth_headers_present": list(auth_headers.keys()),
            "auth_headers_masked": auth_headers,
            "curl": _build_curl(req, method),
        })
    results.sort(key=lambda d: -d["score"])
    return {"count": len(entries), "candidates": len(results),
            "apis": results[:top_n],
            "all_urls": [r["url"][:120] for r in results]}


def _mask(v):
    """脱敏凭据（写进 profile.json 的不能是完整 Cookie）。"""
    v = str(v or "")
    return "<已脱敏> (len=%d)" % len(v)


def _find_array(data, depth=0):
    """在嵌套 JSON 里找出「最像数据列表」的数组。"""
    if depth > 4:
        return None
    if isinstance(data, list):
        if data and isinstance(data[0], dict):
            return data
        return data if len(data) > 3 else None
    if isinstance(data, dict):
        # 优先找命中数据字段名的
        for k in _DATA_KEY_HINTS:
            if k in data and isinstance(data[k], list):
                got = _find_array(data[k], depth + 1)
                if got is not None:
                    return got
        for v in data.values():
            got = _find_array(v, depth + 1)
            if got is not None and len(got) > 1:
                return got
    return None


def _build_curl(req, method):
    """生成可直接粘贴运行的 curl（凭据留占位，不写真实值）。"""
    url = redact_url(req.get("url", ""))
    parts = ["curl -s --url %s" % shlex.quote(url)]
    if method != "GET":
        parts.append("-X %s" % shlex.quote(method))
    for hh in req.get("headers", []):
        name = hh.get("name", "")
        if sensitive(name):
            value = "<从浏览器复制>"
        elif name.lower() in ("content-type", "x-requested-with", "referer"):
            value = redact_url(hh.get("value", ""))[:80]
        else:
            continue
        parts.append("-H " + shlex.quote("%s: %s" % (name, value)))
    pd = (req.get("postData", {}) or {}).get("text", "")
    if pd:
        parts.append("--data-raw " + shlex.quote(redact_har_body(pd)[:400]))
    return " \\\n  ".join(parts)


# ---------------------------------------------------------------------------
# 浏览器侦察（HAR 嗅探）
# ---------------------------------------------------------------------------
def probe_with_browser(url, cookie=None, har_path=None, cdp_endpoint=None,
                       channel="auto", interact=None, timeout=45, wait_selector=None,
                       scroll=False, headed=False, verbose=True,
                       browser=None, attach=None, scenario=None, skip_inspect=False, policy=None):
    """启浏览器访问页面并录 HAR，然后嗅探接口。

    interact: 可选的自然语言/选择器提示，让侦察过程触发更多接口
              （例如点开筛选、翻一页），从而嗅到列表接口。
    browser/attach/scenario/skip_inspect: 选择层透传。v2.4.0 修：CLI 早就有这几个参数，
              但没接到这里 —— 是死参数，指定了浏览器也不生效。
    """
    import browser_engine as be
    policy = policy or access_policy.BrowserPolicy(url)
    if interact:
        policy.require("interact")
    destination = har_path
    result = {"har_path": None, "har_kept": False, "browser_ok": False,
              "rendered": None, "error": None, "interactions": []}
    with tempfile.TemporaryDirectory(prefix="wb_probe_") as temp_dir:
        har_path = os.path.join(temp_dir, "probe.har")
        kwargs = {"channel": "cdp" if cdp_endpoint else channel,
                  "cdp_endpoint": cdp_endpoint, "headless": not headed,
                  "timeout_ms": timeout * 1000, "record_har": har_path,
                  "check_mem": True, "log_to_stderr": True, "policy": policy}
        # 选择层透传（只传显式给出的，None 不覆盖 engine 内部的向后兼容默认值）
        if browser:
            kwargs["browser"] = browser
        if attach:
            kwargs["attach"] = attach
        if scenario:
            kwargs["scenario"] = scenario
        if skip_inspect:
            kwargs["skip_inspect"] = True
        session = be.BrowserSession(**kwargs)
        try:
            session.start()
            result["browser_ok"] = True
            result["channel"] = session.channel_used
            if cookie:
                session.set_cookie_header(cookie, target_url=url)
            session.goto(url, timeout_ms=timeout * 1000)
            if wait_selector:
                session.wait_selector(wait_selector, timeout_ms=15000)
            else:
                session.wait_ms(2500)
            if scroll:
                result["scroll"] = session.scroll_to_bottom(max_rounds=6, settle_ms=800)
            # 交互：点翻页/展开，触发更多接口
            if interact:
                result["interactions"] = _do_interactions(session, interact)
            policy.verify_writes()
            html = session.content()
            result["rendered"] = probe_html(html, session.page.url)
            result["rendered"]["final_url"] = session.page.url
            result["rendered"]["title"] = session.page.title()
            # DOM 里的表格（渲染后）
            result["rendered"]["dom_tables"] = [
                {k: v for k, v in table.items() if k not in ("grid", "rows")}
                for table in session.table_rows("table")[:5]]
            result["screenshot"] = None
            try:
                shot = os.path.splitext(destination or har_path)[0] + ".png"
                session.screenshot(shot, full_page=False)
                result["screenshot"] = shot if destination else None
            except Exception:
                pass
        except Exception as e:
            result["error"] = "%s: %s" % (type(e).__name__, redact_text(str(e))[:250])
            if verbose:
                print("  [浏览器侦察失败] %s" % result["error"], file=sys.stderr)
        finally:
            session.close()
            session.kill_leftover()

        result["blocked_requests"] = sorted(policy.blocked)
        if os.path.exists(har_path):
            result["sniffed"] = sniff_apis_from_har(har_path, url)
            if destination:
                try:
                    result["har_sanitized_fields"] = sanitize_har(har_path, destination)
                    result.update(har_path=destination, har_kept=True,
                                  har_warning="已处理已知凭据字段，业务数据仍需保密。")
                except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                    result["error"] = "HAR 脱敏或发布失败：%s" % type(exc).__name__
            else:
                result["har_cleanup"] = "临时 HAR 已清理。"
        else:
            result["sniffed"] = {"apis": [], "error": "HAR 未生成"}
            if destination and not result["error"]:
                result["error"] = "当前会话未生成 HAR"
    return result


def _do_interactions(session, spec):
    """执行少量交互以触发更多接口。spec 可以是选择器（逗号分隔）或关键词。"""
    log = []
    targets = [t.strip() for t in re.split(r"[,;]", spec) if t.strip()]
    for t in targets[:6]:
        clicked = False
        # 先当选择器试
        for sel in (t, "text=%s" % t, "a:has-text('%s')" % t,
                    "button:has-text('%s')" % t):
            try:
                loc = session.page.locator(sel).first
                if loc.count() > 0:
                    session.policy.check_click(loc)
                    loc.click(timeout=4000)
                    session.page.wait_for_timeout(1500)
                    log.append({"target": t, "selector": sel, "clicked": True})
                    clicked = True
                    break
            except access_policy.PolicyError:
                raise
            except Exception:
                continue
        if not clicked:
            log.append({"target": t, "clicked": False,
                        "note": "未找到可点击元素"})
    return log


# ---------------------------------------------------------------------------
# 通道推荐（决策树的代码实现）
# ---------------------------------------------------------------------------
def recommend_channel(http_info, html_info, browser_info=None):
    """按「成本递增，能用低的绝不用高的」推荐通道，并给出可执行的下一步。

    返回 {channel, reason, fallback, confidence, next_steps[], scaffold_cmd}
    """
    fw = (html_info or {}).get("framework") or {}
    tables = (html_info or {}).get("tables") or []
    pager = (html_info or {}).get("paginator") or {}
    islands = fw.get("data_islands") or []
    auth = (http_info or {}).get("auth_required")
    sniffed = ((browser_info or {}).get("sniffed") or {}).get("apis") or []
    best_api = next((a for a in sniffed if a.get("replayable")), None)

    # C1：嗅探到可重放的 JSON 接口 —— 最优
    if best_api:
        return {
            "channel": "C1",
            "reason": "HAR 嗅探到可重放的 JSON 数据接口（score=%d，%s）——"
                      "无需浏览器，成本最低" % (
                          best_api["score"],
                          "含分页参数" if any(k in best_api["params"] for k in _PAGE_PARAMS)
                          else "数组长度 %s" % best_api.get("array_len")),
            "confidence": "high",
            "fallback": "C2" if tables else "C3",
            "endpoint": {"url": best_api["url"], "method": best_api["method"],
                         "params": best_api["params"],
                         "sample_keys": best_api["sample_keys"],
                         "curl": best_api["curl"],
                         "auth_headers": best_api["auth_headers_present"]},
            "next_steps": [
                "先用 curl 验证接口可重放（凭据从浏览器复制）",
                "填 config.json：list.url / list.params / fields.id",
                "设置 system.cookie_env 或 system.cookie_keyring",
                "python3 export_main.py --check && python3 export_main.py --limit 20 --dry-run",
            ],
            "scaffold_cmd": "python3 scaffold_export.py ~/my-export --mode api",
        }

    # C1 备选：URL 本身就是 JSON 接口
    if (http_info or {}).get("is_json") and (http_info or {}).get("json_sample"):
        return {
            "channel": "C1", "confidence": "high",
            "reason": "目标 URL 直接返回 JSON（无需浏览器）",
            "fallback": "C2",
            "next_steps": ["确认分页参数名（page/size 或 offset/limit）",
                           "填 config.json 的 list 段",
                           "python3 export_main.py --check"],
            "scaffold_cmd": "python3 scaffold_export.py ~/my-export --mode api",
        }

    # C2：原始 HTML 里已有数据表
    # 交叉验证（与 probe_html 双保险）：存在强数据表时，表格本身就是内容已渲染的
    # 硬证据，优先于「可见文本太少」的空壳启发式——否则短小的列表页会被误推去 C3。
    strong_tables = [t for t in tables if (t.get("score") or 0) >= 0.30 and t.get("n_rows", 0) >= 2]
    _needs_browser = bool(fw.get("needs_browser")) or bool(fw.get("spa_shell"))
    if strong_tables and _needs_browser:
        _needs_browser = False
    if strong_tables and not _needs_browser:
        return {
            "channel": "C2", "confidence": "high" if len(strong_tables) >= 1 else "medium",
            "reason": "原始 HTML 已含数据表（%d 个候选，最高分 %.2f，%d 行 x %d 列），"
                      "框架判定为 %s → lxml 解析即可，不必启浏览器" % (
                          len(strong_tables), strong_tables[0]["score"],
                          strong_tables[0]["n_rows"], strong_tables[0]["n_cols"],
                          fw.get("name", "?")),
            "fallback": "C3",
            "target": {"selector": strong_tables[0]["selector"],
                       "headers": strong_tables[0]["headers"][:12],
                       "n_rows": strong_tables[0]["n_rows"]},
            "pagination": {"type": pager.get("type"),
                           "detail": pager.get("template") or pager.get("next_url")
                                     or pager.get("selector"),
                           "total_hint": pager.get("total_hint"),
                           "max_page": pager.get("max_page")},
            "next_steps": [
                "确认表格选择器：%s" % strong_tables[0]["selector"],
                "确认唯一标识列（去重与增量的前提）：%s"
                % (strong_tables[0]["headers"][:6],),
                ("分页是 URL 参数型，可直接构造：page={page}"
                 if pager.get("type") == "url_param" else
                 "分页需点击（%s）→ 若要翻页建议升级到 C3"
                 % pager.get("type")),
                "python3 scrape_html.py --limit 3 先小样本验证",
            ],
            "scaffold_cmd": "python3 scaffold_export.py ~/my-export --mode html",
        }

    # C2 变体：有数据岛（内嵌 JSON），跳过渲染
    if islands and not fw.get("spa_shell"):
        return {
            "channel": "C2", "confidence": "medium",
            "reason": "页面含数据岛（%s）——内嵌 JSON 可正则直取，跳过浏览器渲染"
                      % islands[0]["label"],
            "fallback": "C3",
            "target": {"data_island": islands[0]["label"], "note": islands[0]["note"]},
            "next_steps": ["在 HTML 里定位 %s，用正则或 json 解析取出数据" % islands[0]["label"],
                           "若数据岛只是骨架（无业务数据）则升级到 C3"],
            "scaffold_cmd": "python3 scaffold_export.py ~/my-export --mode html",
        }

    # C3：SPA 需渲染（但若已判定需要登录，优先走 C4/C5——渲染匿名空壳没有意义）
    if (fw.get("needs_browser") or fw.get("spa_shell")) and not auth:
        return {
            "channel": "C3", "confidence": "high",
            "reason": fw.get("reason") or "内容靠 JS 渲染，必须启浏览器",
            "fallback": "C4",
            "next_steps": [
                "python3 browser_fetch.py <url> --mode tables -o out/",
                "若数据需点击/登录才出现 → 升级 C4（加 --wait-selector / --scroll）",
                "**强烈建议先录 HAR 找接口**：browser_fetch.py <url> --mode har --har r.har "
                "然后 probe_site.py --from-har r.har —— 常能降级到 C1",
            ],
            "scaffold_cmd": "python3 scaffold_export.py ~/my-export --mode browser",
        }

    # C4 / C5：需要登录或交互
    if auth:
        return {
            "channel": "C5" if (http_info or {}).get("login_hints") and
                     any("sso" in h.lower() for h in (http_info or {}).get("login_hints", []))
                     else "C4",
            "confidence": "medium",
            "reason": "需要登录（线索：%s）。若无导出接口且登录态复杂（SSO/二次验证/Cookie 短命），"
                      "用 C5 接管已登录浏览器最省事" % (http_info or {}).get("login_hints", []),
            "fallback": "C3",
            "forms": (html_info or {}).get("forms", []),
            "next_steps": [
                "方式A（推荐，免抓凭据）：用户以调试端口起浏览器后接管：\n"
                "    google-chrome --remote-debugging-port=9333 "
                "--user-data-dir=$HOME/.config/chrome-cdp &\n"
                "    python3 browser_fetch.py <url> --mode tables --channel cdp",
                "方式B：browser_fetch.py --cookie-env WEB_USE_COOKIE",
                "方式C：browser_fetch.py --state-env WEB_USE_STATE",
                "登录后**务必录一次 HAR**，很可能发现 C1 接口，从此不必开浏览器",
            ],
            "scaffold_cmd": "python3 scaffold_export.py ~/my-export --mode browser",
        }

    # 兜底
    did_html = fw.get("visible_chars") is not None or bool(tables)
    if did_html:
        reason = ("未能明确判定（可见文本 %s 字符、表格 %d 个）。建议 --with-browser "
                  "录 HAR 找接口" % (fw.get("visible_chars"), len(tables)))
        next_steps = ["python3 probe_site.py <url> --with-browser --har r.har",
                      "看 profile.json 的 sniffed_apis 有没有可重放接口"]
    else:
        reason = ("仅凭 HAR 未发现可重放接口（%d 个候选均不可重放）。数据可能内嵌在 "
                  "HTML/JS 里，或接口需特定参数/登录态才返回数组" % len(sniffed))
        next_steps = [
            "补做 HTTP/HTML 侦察：python3 probe_site.py <url>",
            "带登录态重录 HAR：browser_fetch.py <url> --mode har --cookie-env WEB_USE_COOKIE --har r.har",
            "直接渲染兜底：browser_fetch.py <url> --mode tables -o out/",
        ]
    return {
        "channel": "C3", "confidence": "low",
        "reason": reason,
        "fallback": "C4",
        "next_steps": next_steps,
        "scaffold_cmd": "python3 scaffold_export.py ~/my-export --mode browser",
    }


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def probe(url, args):
    t0 = time.time()
    cookie, _ = credentials.for_cli(args) if not args.from_har else (None, None)
    policy = access_policy.BrowserPolicy(url, args.allow_origin, args.approve) if not args.from_har else None
    if args.interact and policy:
        policy.require("interact")

    profile = {
        "probe_version": __version__,
        "target": url,
        "probed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "args": {k: v for k, v in vars(args).items()
                 if k not in ("json", "out", "selftest") and v not in (None, False)},
        "http": None, "html": None, "browser": None,
        "recommendation": None, "warnings": [], "compliance": None,
    }

    if not args.from_har:
        if not args.quiet:
            print("[1/3] HTTP 侦察 %s" % redact_url(url))
        http_info = probe_http(url, cookie=cookie, timeout=args.timeout,
                               verify_ssl=not args.insecure,
                               robots_authorized=getattr(args, "robots_authorized", False))
        profile["http"] = {k: v for k, v in http_info.items() if k != "html"}
        html_text = http_info.get("html") or ""
        if html_text:
            if not args.quiet:
                print("[2/3] HTML 结构分析（%d 字节，编码 %s/%s）"
                      % (http_info["bytes"], http_info["encoding_final"],
                         http_info["encoding_source"]))
            profile["html"] = probe_html(html_text, http_info.get("final_url") or url)
        else:
            profile["html"] = {"error": "未取到 HTML（is_json=%s, error=%s）"
                                        % (http_info.get("is_json"), http_info.get("error"))}
        # 合规提示
        rb = (http_info.get("robots") or {})
        profile["compliance"] = {
            "robots_exists": bool(http_info.get("robots")),
            "target_disallowed": rb.get("target_disallowed"),
            "disallow_count": rb.get("disallow_count"),
            "crawl_delay": rb.get("crawl_delay"),
            "sitemap": http_info.get("sitemap"),
            "note": "命中限制时暂停，需用户明确授权后再继续。",
        }
        if http_info.get("blocked"):
            profile["blocked"] = True
            profile["warnings"].append(http_info["error"])
            profile["recommendation"] = {"channel": "STOP", "reason": http_info["error"]}
            profile["elapsed_sec"] = round(time.time() - t0, 1)
            return _output_profile(profile, args)
        if rb.get("target_disallowed"):
            profile["warnings"].append("robots.txt 命中限制，本次已显式声明授权")
        if http_info.get("encoding_conflict"):
            profile["warnings"].append(
                "HTTP 头声明编码(%s)与 HTML meta(%s)冲突，已按 meta 处理；"
                "若出现乱码请检查" % (http_info.get("encoding_http"),
                                     http_info.get("encoding_meta")))
        if http_info.get("auth_required"):
            profile["warnings"].append("检测到需要登录（线索：%s）"
                                       % http_info.get("login_hints"))
        if (profile["html"].get("iframes") or []):
            profile["warnings"].append(
                "页面含 %d 个 iframe，数据可能在 iframe 里，主页面选择器会找不到"
                % len(profile["html"]["iframes"]))

    # 浏览器侦察
    browser_info = None
    if args.from_har:
        if not args.quiet:
            print("[2/3] 从已有 HAR 嗅探接口：%s" % args.from_har)
        browser_info = {"sniffed": sniff_apis_from_har(args.from_har, url),
                        "har_path": args.from_har, "browser_ok": False,
                        "note": "从已有 HAR 分析，未启动浏览器"}
        profile["browser"] = {k: v for k, v in browser_info.items() if k != "sniffed"}
        profile["browser"]["sniffed_summary"] = _sniff_summary(browser_info["sniffed"])
    elif args.with_browser or args.cdp_endpoint:
        if not args.quiet:
            print("[2/3] 浏览器侦察 + HAR 接口嗅探%s"
                  % ("（CDP 接管 %s）" % redact_url(args.cdp_endpoint) if args.cdp_endpoint else ""))
        # 不给 --har 时不落盘：probe_with_browser 用私有临时目录，嗅探完即删
        har = args.har
        browser_info = probe_with_browser(
            url, cookie=cookie, policy=policy, har_path=har, cdp_endpoint=args.cdp_endpoint,
            channel=args.channel, interact=args.interact, timeout=args.timeout,
            wait_selector=args.wait_selector, scroll=args.scroll,
            headed=args.headed, verbose=not args.quiet,
            browser=getattr(args, "browser", None),
            attach=getattr(args, "attach", None),
            scenario=getattr(args, "scenario", None),
            skip_inspect=bool(getattr(args, "no_inspect", False)))
        profile["browser"] = {k: v for k, v in browser_info.items() if k != "sniffed"}
        profile["browser"]["sniffed_summary"] = _sniff_summary(browser_info.get("sniffed"))
        if browser_info.get("error"):
            profile["warnings"].append("浏览器侦察失败：%s" % browser_info["error"])
        # 渲染后可能发现原始 HTML 里没有的表格
        rt = (browser_info.get("rendered") or {}).get("tables") or []
        ot = (profile.get("html") or {}).get("tables") or []
        if len(rt) > len(ot):
            profile["warnings"].append(
                "渲染后表格数 %d > 原始 %d，证实需要浏览器（C3+）" % (len(rt), len(ot)))
    else:
        if not args.quiet:
            print("[2/3] 跳过浏览器侦察（加 --with-browser 可自动嗅探接口，常能把 C3 降到 C1）")

    # 推荐
    if not args.quiet:
        print("[3/3] 通道推荐")
    rec = recommend_channel(profile.get("http"), profile.get("html"), browser_info)
    profile["recommendation"] = rec

    # v2.3.0：侦察报告补"用哪个浏览器 + 怎么接管"。
    # 只在推荐通道确实需要浏览器时才算——推荐 C1/C2 时加这段是噪音。
    try:
        need_browser = str(rec.get("channel", "")).startswith(("C3", "C4", "C5"))
    except Exception:
        need_browser = False
    if need_browser:
        try:
            import browser_inventory as bi
            item, reason = bi.resolve(
                getattr(args, "browser", None),
                scenario=getattr(args, "scenario", None) or "interactive")
            plan = bi.plan_attach(item, getattr(args, "attach", None) or "auto",
                                  False) if item else None
            profile["browser_choice"] = {
                "recommended": item["id"] if item else None,
                "path": item.get("path") if item else None,
                "kernel": item.get("kernel") if item else None,
                "running": item.get("running") if item else None,
                "reason": reason,
                "attach_mode": plan["mode"] if plan else None,
                "attach_reason": plan["reason"] if plan else None,
                "user_action": plan["user_action"] if plan else None,
            }
        except Exception as e:
            profile["browser_choice"] = {"error": "%s: %s" % (type(e).__name__, str(e)[:150])}
    profile["elapsed_sec"] = round(time.time() - t0, 1)

    # HAR 明细（放最后，体积大）
    if browser_info and browser_info.get("sniffed"):
        profile["sniffed_apis"] = browser_info["sniffed"]

    return _output_profile(profile, args)


def _output_profile(profile, args):
    profile = redact_report(profile)
    if args.out:
        write_private_json(args.out, profile)
    if args.json:
        print(json.dumps(profile, ensure_ascii=False, indent=2))
    else:
        _print_report(profile)
    if args.out and not args.json:
        print("\n系统画像已写入：%s" % args.out)
    return profile


def _sniff_summary(sniffed):
    """HAR 嗅探结果的摘要（profile.json 主体只放摘要，明细放 sniffed_apis）。"""
    if not sniffed:
        return None
    apis = sniffed.get("apis") or []
    return {
        "har_entries": sniffed.get("count"),
        "candidates": sniffed.get("candidates"),
        "replayable": sum(1 for a in apis if a.get("replayable")),
        "top": [{"score": a["score"], "method": a["method"],
                 "url": a["url"][:150], "array_len": a.get("array_len"),
                 "sample_keys": (a.get("sample_keys") or [])[:10],
                 "replayable": a.get("replayable")} for a in apis[:6]],
        "error": sniffed.get("error"),
    }


def _print_report(p):
    """给人读的侦察报告。"""
    h = p.get("http") or {}
    html = p.get("html") or {}
    rec = p.get("recommendation") or {}
    fw = html.get("framework") or {}
    line = "=" * 70
    print("\n" + line)
    print("  站点侦察报告  %s" % p["target"])
    print(line)
    if h:
        if h.get("status") is None:
            # 预检或重定向被拦截时没有最终响应，不能推断编码、认证状态。
            print("  HTTP     : 未取得目标响应")
            if h.get("error") and not p.get("blocked"):
                print("  错误     : %s" % h["error"])
        else:
            print("  HTTP     : %s  %s  (%s 字节)" % (
                h["status"], (h.get("content_type") or "类型未知")[:40], h.get("bytes", 0)))
            if h.get("redirect_chain"):
                print("  重定向   : %d 跳 → %s" % (len(h["redirect_chain"]),
                                                  (h.get("final_url") or "")[:70]))
            print("  编码     : %s（来源 %s）%s"
                  % (h.get("encoding_final") or "未知", h.get("encoding_source") or "未知",
                     "  ⚠ HTTP头与meta冲突" if h.get("encoding_conflict") else ""))
            print("  认证     : %s%s" % ("需要登录" if h.get("auth_required") else "无需登录",
                                         ("  线索: %s" % h.get("login_hints")) if h.get("login_hints") else ""))
        rb = h.get("robots") or {}
        if rb:
            print("  robots   : Disallow %d 条%s%s"
                  % (rb.get("disallow_count", 0),
                     "  ⚠ 目标路径被 Disallow" if rb.get("target_disallowed") else "",
                     "  Crawl-delay=%s" % rb.get("crawl_delay") if rb.get("crawl_delay") else ""))
    if fw:
        print("  框架     : %s%s" % (fw.get("name"),
                                     ("  (全部: %s)" % ",".join(fw.get("all_matches", [])))
                                     if len(fw.get("all_matches", [])) > 1 else ""))
        print("             %s" % fw.get("reason"))
        if fw.get("data_islands"):
            print("  数据岛   : %s" % ", ".join(i["label"] for i in fw["data_islands"]))
    tabs = html.get("tables") or []
    if tabs:
        print("  表格     : %d 个" % len(tabs))
        for t in tabs[:4]:
            print("             score=%.2f  %s行x%s列  %s  %s"
                  % (t.get("score", 0), t.get("n_rows"), t.get("n_cols"),
                     t.get("selector", "")[:40], (t.get("headers") or [])[:5]))
    pg = html.get("paginator") or {}
    if pg.get("type") and pg["type"] != "none":
        print("  分页     : %s%s%s"
              % (pg["type"],
                 "  参数=%s 模板=%s" % (pg.get("param"), (pg.get("template") or "")[:50])
                 if pg.get("param") else "",
                 "  总量≈%s" % pg.get("total_hint") if pg.get("total_hint") else ""))
    lk = html.get("links") or {}
    if lk:
        print("  链接     : %d 个（同源 %s，需点击 %s）"
              % (lk.get("total", 0), lk.get("same_host"), lk.get("needs_click")))
    ifr = html.get("iframes") or []
    if ifr:
        print("  iframe   : %d 个 ⚠ 数据可能在里面" % len(ifr))
        for i in ifr[:3]:
            print("             %s" % (i.get("src") or "")[:80])
    fm = html.get("forms") or []
    if fm:
        print("  表单     : %d 个%s" % (len(fm), "（含登录表单）" if any(f.get("is_login") for f in fm) else ""))

    bs = p.get("browser") or {}
    sm = bs.get("sniffed_summary") or {}
    if sm:
        print("  接口嗅探 : HAR %s 条 → 候选 %s 个，可重放 %s 个"
              % (sm.get("har_entries"), sm.get("candidates"), sm.get("replayable")))
        for a in (sm.get("top") or [])[:5]:
            print("             score=%-4d %s %s%s"
                  % (a["score"], a["method"], a["url"][:78],
                     "  ← 可重放" if a.get("replayable") else ""))
            if a.get("sample_keys"):
                print("                      字段: %s" % (a["sample_keys"][:8],))

    print(line)
    if p.get("blocked"):
        print("  ★ 侦察暂停 : STOP")
    else:
        print("  ★ 推荐通道 : %s   （置信度 %s，兜底 %s）"
              % (rec.get("channel"), rec.get("confidence"), rec.get("fallback")))
    print("    理由     : %s" % rec.get("reason"))
    if rec.get("endpoint"):
        e = rec["endpoint"]
        print("    接口     : %s %s" % (e["method"], e["url"][:90]))
        if e.get("params"):
            print("    参数     : %s" % json.dumps(e["params"], ensure_ascii=False)[:150])
        if e.get("sample_keys"):
            print("    字段     : %s" % (e["sample_keys"][:10],))
        if e.get("auth_headers"):
            print("    需带凭据 : %s" % ", ".join(e["auth_headers"]))
    if rec.get("next_steps"):
        print("    下一步   :")
        for i, s in enumerate(rec["next_steps"], 1):
            print("      %d) %s" % (i, s))
    if rec.get("scaffold_cmd"):
        print("    生成骨架 : %s" % rec["scaffold_cmd"])
    if p.get("warnings"):
        print(line)
        print("  ⚠ 警告:")
        for w in p["warnings"]:
            print("    - %s" % w)
    comp = p.get("compliance") or {}
    if comp.get("robots_exists"):
        print(line)
        print("  合规提示 : %s" % comp.get("note"))
    print("  耗时     : %s 秒" % p.get("elapsed_sec"))
    print(line)


# ---------------------------------------------------------------------------
# 离线自测（不发任何网络请求）
# ---------------------------------------------------------------------------
_FIX_HAR = {
    "log": {"entries": [
        {"request": {"method": "GET",
                     "url": "https://x.test/api/list?page=1&size=20&view=demo",
                     "headers": [{"name": "Cookie", "value": "sid=" + "a" * 40},
                                 {"name": "X-Requested-With", "value": "XMLHttpRequest"}]},
         "response": {"status": 200,
                      "headers": [{"name": "Content-Type", "value": "application/json"}],
                      "content": {"text": json.dumps({
                          "total": 128, "rows": [{"ticketId": str(i), "subject": "工单%d" % i,
                                                  "status": "待回应", "createDT": "2026-09-01",
                                                  "owner": "张三"} for i in range(20)]})}}},
        {"request": {"method": "GET", "url": "https://x.test/static/app.min.js",
                     "headers": []},
         "response": {"status": 200, "headers": [{"name": "Content-Type", "value": "application/javascript"}],
                      "content": {"text": "console.log(1)"}}},
        {"request": {"method": "GET", "url": "https://google-analytics.example.invalid/collect?v=1",
                     "headers": []},
         "response": {"status": 200, "headers": [{"name": "Content-Type", "value": "image/gif"}],
                      "content": {}}},
        {"request": {"method": "POST", "url": "https://x.test/api/export/task/add",
                     "headers": [{"name": "Content-Type", "value": "application/x-www-form-urlencoded"}],
                     "postData": {"text": "field[]=a&" + "x" * 5000}},
         "response": {"status": 200,
                      "headers": [{"name": "Content-Type", "value": "application/json"}],
                      "content": {"text": json.dumps({"state": 0, "id": 99})}}},
        {"request": {"method": "GET", "url": "https://cdn.x.test/api/other/data",
                     "headers": []},
         "response": {"status": 200, "headers": [{"name": "Content-Type", "value": "application/json"}],
                      "content": {"text": json.dumps({"a": 1})}}},
    ]}
}

_FIX_SSR = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>列表页</title></head>
<body>
<nav><a href="/">首页</a><a href="/news">新闻</a></nav>
<div class="total">共 256 条</div>
<table class="data-table" id="list">
<thead><tr><th>编号</th><th>标题</th><th>状态</th><th>创建时间</th></tr></thead>
<tbody>
<tr><td>1001</td><td><a href="/detail/1001">示例工单 A</a></td><td>待回应</td><td>2026-09-01</td></tr>
<tr><td>1002</td><td><a href="/detail/1002">示例工单 B</a></td><td>已关闭</td><td>2026-09-02</td></tr>
<tr><td>1003</td><td><a href="/detail/1003">示例工单 C</a></td><td>处理中</td><td>2026-09-03</td></tr>
</tbody></table>
<div class="pager"><a href="/list?page=1">1</a><a href="/list?page=2">2</a>
<a href="/list?page=2">下一页</a></div>
<footer>版权所有</footer></body></html>"""

_FIX_LOGIN = """<!DOCTYPE html><html><head><title>统一身份认证</title></head><body>
<form action="/sso/login" method="post" id="loginForm">
<input type="hidden" name="_csrf" value="tok123">
<input type="text" name="username" placeholder="用户名" required>
<input type="password" name="password" placeholder="密码" required>
<button type="submit" id="btn">登录</button></form></body></html>"""


def _selftest():
    ok, fail = [], []

    def check(name, cond, detail=""):
        (ok if cond else fail).append(
            "%s %s%s" % ("PASS" if cond else "FAIL", name,
                         ("  → " + str(detail)[:150]) if detail and not cond else ""))

    import tempfile
    tmp = tempfile.mkdtemp(prefix="wb_probe_test_")

    # --- 1) HAR 嗅探与打分 ---
    har_path = os.path.join(tmp, "t.har")
    with open(har_path, "w", encoding="utf-8") as f:
        json.dump(_FIX_HAR, f)
    sn = sniff_apis_from_har(har_path, "https://x.test/list")
    apis = sn["apis"]
    check("HAR-解析条目数", sn["count"] == 5, sn["count"])
    check("HAR-排除静态js", not any("/static/app.min.js" in a["url"] for a in apis))
    check("HAR-排除统计域名", not any("google-analytics" in a["url"] for a in apis))
    top = apis[0]
    check("HAR-数据接口排第一", "/api/list" in top["url"], top["url"][:60])
    check("HAR-打分足够高可重放", top["score"] >= 60 and top["replayable"] is True, top["score"])
    check("HAR-识别分页参数", "page" in top["params"] and "size" in top["params"], top["params"])
    check("HAR-提取样本字段", "ticketId" in top["sample_keys"], top["sample_keys"])
    check("HAR-数组长度", top["array_len"] == 20, top["array_len"])
    check("HAR-生成curl", top["curl"].startswith("curl -s"), top["curl"][:40])
    check("HAR-curl凭据留占位不泄漏", "从浏览器复制" in top["curl"] and "a" * 40 not in top["curl"])
    check("HAR-记录需要的凭据头", "Cookie" in top["auth_headers_present"], top["auth_headers_present"])
    check("HAR-凭据已脱敏", "len=" in list(top["auth_headers_masked"].values())[0],
          top["auth_headers_masked"])
    check("HAR-响应结构摘要不泄漏业务数据",
          "工单" not in json.dumps(top["response_shape"], ensure_ascii=False),
          json.dumps(top["response_shape"], ensure_ascii=False)[:80])
    big_post = [a for a in apis if "task/add" in a["url"]]
    check("HAR-大POST体被降权", big_post and any("POST 体较大" in w for w in big_post[0]["why"]),
          big_post[0]["why"] if big_post else None)
    cross = [a for a in apis if "cdn.x.test" in a["url"]]
    check("HAR-跨域接口被降权", cross and any("同源" in w for w in cross[0]["why"]) is False)
    check("HAR-文件不存在时不抛异常",
          sniff_apis_from_har("/nonexistent/x.har")["error"].startswith("HAR"))
    # 空 HAR
    empty = os.path.join(tmp, "empty.har")
    with open(empty, "w", encoding="utf-8") as f:
        json.dump({"log": {"entries": []}}, f)
    check("HAR-空文件安全", sniff_apis_from_har(empty)["candidates"] == 0)

    # --- 1b) v2.7.2：HAR 落盘前脱敏 + 权限收紧（防 Cookie/Authorization 泄漏）---
    san = json.loads(json.dumps(_FIX_HAR))
    san["log"]["entries"][0]["response"]["headers"].append(
        {"name": "Set-Cookie", "value": "sess=abc123"})
    san["log"]["entries"][0]["request"]["cookies"] = [
        {"name": "sid", "value": "a" * 40}]
    san["log"]["entries"][3]["request"]["postData"]["text"] = (
        "username=u&password=secret123&token=zzz")
    har_san = os.path.join(tmp, "san.har")
    with open(har_san, "w", encoding="utf-8") as f:
        json.dump(san, f)
    changed = sanitize_har(har_san)
    raw = open(har_san, encoding="utf-8").read()
    check("HAR-脱敏有替换计数", changed >= 4, changed)
    check("HAR-Cookie头原值已清除", "sid=" + "a" * 40 not in raw and "aaaa" * 5 not in raw)
    check("HAR-Set-Cookie原值已清除", "abc123" not in raw)
    check("HAR-请求体密码/令牌已清除",
          "secret123" not in raw and "zzz" not in raw and "<已脱敏>" in raw)
    check("HAR-redact_har_body纯函数",
          "密码" not in redact_har_body("password=密码&user=u")
          and "<已脱敏>" in redact_har_body("password=密码&user=u"))
    try:
        mode = os.stat(har_san).st_mode & 0o777
    except OSError:
        mode = -1
    check("HAR-保留文件权限0600", mode == 0o600, oct(mode))

    # --- 2) HTML 结构侦察 ---
    hi = probe_html(_FIX_SSR, "https://x.test/list")
    check("HTML-表格被发现", hi["table_count"] >= 1)
    bt = hi["best_table"]
    check("HTML-表头正确", bt["headers"] == ["编号", "标题", "状态", "创建时间"], bt["headers"])
    check("HTML-行数正确", bt["n_rows"] == 3, bt["n_rows"])
    check("HTML-框架判定为SSR不需浏览器", hi["framework"]["needs_browser"] is False,
          hi["framework"]["reason"])
    check("HTML-分页识别为url_param", hi["paginator"]["type"] == "url_param", hi["paginator"]["type"])
    check("HTML-分页模板可用", "{page}" in (hi["paginator"].get("template") or ""),
          hi["paginator"].get("template"))
    check("HTML-总量线索", hi["paginator"]["total_hint"] == 256, hi["paginator"]["total_hint"])
    check("HTML-链接统计", hi["links"]["total"] >= 5, hi["links"]["total"])
    check("HTML-title提取", "列表页" in hi["meta"]["title"], hi["meta"]["title"])
    check("HTML-页脚不算表格", all("版权所有" not in str(t.get("headers")) for t in hi["tables"]))

    # --- 3) 表单与登录页侦察 ---
    lf = probe_html(_FIX_LOGIN, "https://x.test/sso")
    check("表单-发现1个", len(lf["forms"]) == 1, len(lf["forms"]))
    f0 = lf["forms"][0]
    check("表单-识别为登录表单", f0["is_login"] is True)
    check("表单-action提取", f0["action"] == "/sso/login", f0["action"])
    check("表单-method", f0["method"] == "post")
    names = [x["name"] for x in f0["fields"]]
    check("表单-字段名齐全", "username" in names and "password" in names, names)
    check("表单-隐藏CSRF被标记", any(x.get("hidden") and x["name"] == "_csrf" for x in f0["fields"]))
    check("表单-隐藏字段值已移除", "tok123" not in json.dumps(f0))
    check("表单-提交按钮选择器", f0["submit_selector"] == "#btn", f0["submit_selector"])

    # --- 4) iframe 侦察 ---
    ifr = probe_html('<html><body><iframe src="/inner/data" id="f1"></iframe></body></html>',
                     "https://x.test/p")
    check("iframe-被发现", len(ifr["iframes"]) == 1)
    check("iframe-src补全绝对地址", ifr["iframes"][0]["src"] == "https://x.test/inner/data",
          ifr["iframes"][0]["src"])

    # --- 5) 通道推荐：C2（SSR 表格） ---
    http_stub = {"auth_required": False, "is_json": False, "encoding_conflict": False}
    rec = recommend_channel(http_stub, hi)
    check("推荐-SSR表格给C2", rec["channel"] == "C2", rec)
    check("推荐-C2置信度高", rec["confidence"] == "high", rec["confidence"])
    check("推荐-C2给出选择器", rec["target"]["selector"] and "list" in rec["target"]["selector"],
          rec["target"])
    check("推荐-C2给出分页信息", rec["pagination"]["type"] == "url_param", rec["pagination"])
    check("推荐-C2骨架命令为html模式", "--mode html" in rec["scaffold_cmd"], rec["scaffold_cmd"])
    check("推荐-C2下一步含唯一标识提示",
          any("唯一标识" in s for s in rec["next_steps"]), rec["next_steps"])

    # --- 6) 通道推荐：C1（嗅到可重放接口，优先级最高） ---
    rec1 = recommend_channel(http_stub, hi, {"sniffed": sn})
    check("推荐-嗅到接口时优先C1而非C2", rec1["channel"] == "C1", rec1["channel"])
    check("推荐-C1给出接口详情", "/api/list" in rec1["endpoint"]["url"], rec1["endpoint"]["url"][:60])
    check("推荐-C1骨架命令为api模式", "--mode api" in rec1["scaffold_cmd"])
    check("推荐-C1下一步含curl验证", any("curl" in s for s in rec1["next_steps"]))

    # --- 7) 通道推荐：C1（URL 直接是 JSON） ---
    recj = recommend_channel({"is_json": True, "json_sample": {"rows": 1}}, {})
    check("推荐-JSON直出给C1", recj["channel"] == "C1", recj)

    # --- 8) 通道推荐：C3（SPA 空壳） ---
    spa_html = probe_html("""<html><head><script src="/_next/static/main.js"></script>
<script src="/_next/static/w.js"></script></head><body><div id="__next"></div></body></html>""")
    rec3 = recommend_channel({"auth_required": False, "is_json": False}, spa_html)
    check("推荐-SPA空壳给C3", rec3["channel"] == "C3", rec3["channel"])
    check("推荐-C3提示先录HAR找接口", any("HAR" in s for s in rec3["next_steps"]), rec3["next_steps"])

    # --- 9) 通道推荐：C2 数据岛变体 ---
    island_html = probe_html("""<html><head><script id="__NEXT_DATA__" type="application/json">
{"props":{"pageProps":{"rows":[{"id":1},{"id":2},{"id":3}]}}}</script></head>
<body><div>这是一段足够长的可见文本内容，用于让框架判定认为页面已经服务端渲染，
从而不需要启动浏览器就能拿到数据。这段文字需要超过三百个字符才能通过可见文本量的判据，
所以这里多写一些说明性文字来填充长度，确保 visible_chars 大于 300 的阈值。
填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充
填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充
填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充
填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充填充</div>
</body></html>""")
    rec2i = recommend_channel({"auth_required": False, "is_json": False}, island_html)
    check("推荐-数据岛走C2跳过渲染", rec2i["channel"] == "C2", rec2i["channel"])
    check("推荐-数据岛说明理由", "数据岛" in rec2i["reason"], rec2i["reason"])

    # --- 10) 通道推荐：C4/C5（需登录） ---
    rec4 = recommend_channel({"auth_required": True, "is_json": False,
                              "login_hints": ["login", "密码"]}, lf)
    check("推荐-需登录给C4或C5", rec4["channel"] in ("C4", "C5"), rec4["channel"])
    check("推荐-SSO线索给C5",
          recommend_channel({"auth_required": True, "is_json": False,
                             "login_hints": ["sso"]}, lf)["channel"] == "C5")
    check("推荐-登录场景给出三种凭据方案", len(rec4["next_steps"]) >= 3, len(rec4["next_steps"]))
    check("推荐-登录场景给出CDP命令",
          any("remote-debugging-port" in s for s in rec4["next_steps"]))

    # --- 11) 兜底分支 ---
    recd = recommend_channel({"auth_required": False, "is_json": False},
                             {"framework": {"visible_chars": 10}, "tables": []})
    check("推荐-无法判定时给低置信度", recd["confidence"] == "low", recd)
    check("推荐-兜底建议先录HAR", any("--with-browser" in s for s in recd["next_steps"]))

    # --- 12) robots 合规判定 ---
    check("robots-Disallow命中",
          _path_disallowed("/admin/users", ["/admin"], []) is True)
    check("robots-Allow优先于Disallow",
          _path_disallowed("/admin/public", ["/admin"], ["/admin/public"]) is False)
    check("robots-未命中", _path_disallowed("/list", ["/admin"], []) is False)
    check("robots-根Disallow", _path_disallowed("/list", ["/"], []) is True)
    check("robots-更具体的限制", _path_disallowed("/a/b", ["/a/b"], ["/a"]))
    check("robots-同长允许", not _path_disallowed("/a", ["/a"], ["/a"]))
    check("robots-通配与结尾", _path_disallowed("/x/a.pdf", ["/*.pdf$"], []) and
          not _path_disallowed("/x/a.pdf?q=1", ["/*.pdf$"], []))
    check("robots-编码", _path_disallowed("/%61/%E9%A1%B5", ["/a/页"], []))
    rules = _parse_robots("User-agent: other\nDisallow: /\nUser-agent: *\nDisallow: /a # note")
    check("robots-分组", rules["disallow"] == ["/a"])

    # --- 13) JSON 摘要不泄漏业务数据 ---
    sm = _summarize_json({"rows": [{"id": "1001", "name": "张三的秘密数据"}], "total": 9})
    dumped = json.dumps(sm, ensure_ascii=False)
    check("JSON摘要-不泄漏业务值", "张三" not in dumped and "1001" not in dumped, dumped)
    check("JSON摘要-保留结构信息", sm["rows"]["__array_len__"] == 1, sm)
    check("JSON摘要-记录字段名", "id" in json.dumps(sm), dumped)

    # --- 14) 数组定位 ---
    check("find_array-顶层数组", len(_find_array([{"a": 1}] * 5)) == 5)
    check("find_array-嵌套rows", len(_find_array({"code": 0, "rows": [{"a": 1}] * 8})) == 8)
    check("find_array-深层data.list",
          len(_find_array({"data": {"list": [{"x": 1}] * 6}})) == 6)
    check("find_array-无数组返回None", _find_array({"a": 1}) is None)

    # --- 15) 脱敏 ---
    check("mask-短值完全隐藏", "abc" not in _mask("abc"))
    check("mask-长值只保留长度", "len=" in _mask("k" * 100) and "k" not in _mask("k" * 100))

    # --- 16) 报告渲染不崩（含所有分支） ---
    for rec_x, h_x, html_x, bs_x in [
        (rec, http_stub, hi, None),
        (rec1, http_stub, hi, {"sniffed_summary": _sniff_summary(sn), "browser_ok": True}),
        (rec3, {"auth_required": False}, spa_html, None),
        (rec4, {"auth_required": True, "login_hints": ["sso"]}, lf, None),
    ]:
        prof = {"target": "https://x.test/", "http": h_x, "html": html_x,
                "browser": bs_x, "recommendation": rec_x, "warnings": ["测试警告"],
                "compliance": {"robots_exists": True, "note": "n"}, "elapsed_sec": 1.0}
        try:
            import io as _io
            from contextlib import redirect_stdout
            buf = _io.StringIO()
            with redirect_stdout(buf):
                _print_report(prof)
            out_txt = buf.getvalue()
            check("报告-渲染成功(%s)" % rec_x["channel"],
                  rec_x["channel"] in out_txt and len(out_txt) > 200, len(out_txt))
        except Exception as e:
            check("报告-渲染成功(%s)" % rec_x["channel"], False, "%s: %s" % (type(e).__name__, e))

    import shutil
    shutil.rmtree(tmp, ignore_errors=True)

    # --- v2.5.0：选择层透传必须真的接到执行路径（此前 CLI 有参数、函数不收，是死参数）---
    import inspect as _inspect
    _sig = _inspect.signature(probe_with_browser)
    for _p in ("browser", "attach", "scenario", "skip_inspect"):
        check("透传-probe_with_browser 接收 %s" % _p, _p in _sig.parameters)
    _src = open(os.path.abspath(__file__), encoding="utf-8").read()
    check("透传-调用处真的传了 browser/attach/scenario/skip_inspect",
          all(s in _src for s in ('browser=getattr(args, "browser"',
                                  'attach=getattr(args, "attach"',
                                  'scenario=getattr(args, "scenario"',
                                  'skip_inspect=bool(getattr(args, "no_inspect"')))
    check("透传-CLI 定义了 --no-inspect", '"--no-inspect"' in _src)

    print("=" * 68)
    print("  probe_site.py --selftest (v%s, 离线，无网络请求)" % __version__)
    print("=" * 68)
    for line in ok:
        print("  " + line)
    for line in fail:
        print("  " + line)
    print("-" * 68)
    print("  通过 %d / %d" % (len(ok), len(ok) + len(fail)))
    print("=" * 68)
    return 0 if not fail else 1


def main():
    ap = argparse.ArgumentParser(
        description="L0 侦察：给一个 URL，自动判定数据在哪、要不要浏览器、走哪个通道")
    ap.add_argument("url", nargs="?", help="目标 URL")
    ap.add_argument("--out", help="profile.json 输出路径")
    ap.add_argument("--json", action="store_true", help="stdout 输出完整 JSON")
    ap.add_argument("--quiet", action="store_true", help="不打印进度")
    # 认证
    credentials.add_options(ap)
    access_policy.add_options(ap)
    ap.add_argument("--cookie-file", help="Cookie 文件（一行 k1=v1; k2=v2）")
    ap.add_argument("--insecure", action="store_true", help="跳过 SSL 校验（内网自签证书）")
    # 浏览器侦察
    ap.add_argument("--with-browser", action="store_true",
                    help="启浏览器录 HAR 嗅探接口（常能把 C3 降到 C1）")
    ap.add_argument("--cdp-endpoint", help="用已登录浏览器侦察，如 http://127.0.0.1:9333")
    ap.add_argument("--browser", help="用哪个浏览器：chrome / qax(奇安信) / 360 / 绝对路径")
    ap.add_argument("--attach", choices=["auto", "never", "prefer", "require"],
                    help="接管策略（影响侦察报告里的推荐接管方式）")
    ap.add_argument("--scenario", choices=["interactive", "unattended"],
                    help="场景（影响自动选择浏览器的判据顺序）")
    ap.add_argument("--no-inspect", action="store_true",
                    help="跳过官方 chrome://inspect 接管通道（它每次连接都要人工点「允许」，"
                         "侦察若用于定时/无人值守必须加）")
    ap.add_argument("--channel", default="auto",
                    choices=["auto", "system-chrome", "mirror-chromium"])
    ap.add_argument("--har", help="HAR 输出路径（显式指定才保留；落盘前自动脱敏）")
    ap.add_argument("--robots-authorized", action="store_true",
                    help="仅在用户明确确认有权访问该站点受限路径后使用")
    ap.add_argument("--from-har", help="不启浏览器，直接分析已有 HAR")
    ap.add_argument("--interact", help="侦察时点几下以触发更多接口（选择器或文本，逗号分隔）")
    ap.add_argument("--wait-selector", help="等待该选择器出现")
    ap.add_argument("--scroll", action="store_true", help="侦察时滚动触发懒加载")
    ap.add_argument("--headed", action="store_true", help="显示浏览器窗口")
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--selftest", action="store_true", help="离线自测")
    args = ap.parse_args()

    if args.selftest:
        sys.exit(_selftest())
    if not args.url and not args.from_har:
        ap.error("需要 url（或 --from-har），或用 --selftest")
    if args.json:
        args.quiet = True
    if args.har and args.out and os.path.realpath(args.har) == os.path.realpath(args.out):
        ap.error("HAR 和报告需要不同的输出路径")
    if args.from_har and args.out and os.path.realpath(args.from_har) == os.path.realpath(args.out):
        ap.error("报告输出路径与输入 HAR 相同")
    try:
        profile = probe(args.url or "", args)
    except access_policy.PolicyError as exc:
        ap.error(str(exc))
    if profile.get("blocked"):
        sys.exit(3)
    if not args.from_har and (profile.get("browser") or {}).get("error"):
        sys.exit(1)
    if args.har and not (profile.get("browser") or {}).get("har_kept"):
        sys.exit(1)


if __name__ == "__main__":
    if "--selftest" in sys.argv[1:]:
        sys.exit(_selftest())
    main()
