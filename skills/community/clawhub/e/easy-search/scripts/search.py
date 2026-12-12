#!/usr/bin/env python3
"""
Easy Search - No-API-key web search with single-engine and multi-engine modes.
Version 1.4.3 - strict aggregate exit code, localized output labels, intitle ranking,
network-only proxy hints, plus all v1.4.2 capabilities (language-aware auto selection,
hard operator filters, clean snippets, query intent parsing, relevance re-ranking,
parallel aggregation, real vertical results).

Features:
- Zero third-party dependency by default; ddgs / requests are optional enhancements
- Auto engine selection with 5-minute health cache and region-aware scoring
- Automatic failover, in-memory session warm-up retry and endpoint fallback
- Single-engine mode (backward compatible) and multi-engine aggregation
- 18 engine entries (7 mainland-direct + 10 global + 1 calculator) and 9 vertical sites
- URL normalization removes tracking params; relevance scoring ranks authoritative,
  query-matching and multi-source hits first (not just engine rank)
- Query intent: site:/filetype:/intitle:/exact-phrase/-exclude feed into ranking
- Parallel aggregation (4 workers) with per-engine isolation; link-only fallback
- Real results from GitHub and Stack Overflow verticals (no key, best effort)
- Link-only mode (--links): no network request, always produces clickable search URLs
- Time filter, region preference, interactive mode, cache and network diagnostics
"""

import argparse
import concurrent.futures
import hashlib
import json
import os
import random
import re
import sys
import time
import base64
import html as _html
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import List, Dict, Optional, Tuple

# Try to import the DuckDuckGo library. The package was renamed to `ddgs`;
# the old name `duckduckgo_search` is kept as a fallback for older environments.
try:
    from ddgs import DDGS
    HAS_DDGS = True
    DDGS_PACKAGE = "ddgs"
except ImportError:
    try:
        from duckduckgo_search import DDGS
        HAS_DDGS = True
        DDGS_PACKAGE = "duckduckgo_search"
    except ImportError:
        HAS_DDGS = False
        DDGS_PACKAGE = None

# Library errors that are expected (rate limit, timeout, ...) and must be reported, not crash.
DDGS_ERRORS: Tuple = (OSError, ValueError, RuntimeError)
for _mod in ("ddgs.exceptions", "duckduckgo_search.exceptions"):
    try:
        _exc = __import__(_mod, fromlist=["DDGSException"])
        DDGS_ERRORS = DDGS_ERRORS + (_exc.DDGSException,)
        break
    except ImportError:
        continue

# Try to import requests for better HTTP handling
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


# ============================================================================
# Configuration
# ============================================================================

VERSION = "1.4.3"

USER_AGENTS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
]

CACHE_DIR = Path.home() / ".easysearch_cache"
CACHE_TTL = 3600  # 1 hour
MAX_RESULTS = 20  # hard cap per request (no pagination)

# Engine health cache
ENGINE_HEALTH_CACHE = {
    "last_check": 0,
    "ttl": 300,  # 5 minutes
    "data": {},
    "best_engine": None
}

# Engine priorities (higher = preferred)
# Adjusted based on reliability and snippet quality
ENGINE_PRIORITY = {
    "duckduckgo": 100,
    "startpage": 95,
    "bing-cn": 92,
    "bing": 90,
    "bing-int": 88,
    "sogou": 85,
    "weixin": 82,
    "brave": 80,
    "ecosia": 78,
    "google": 70,
    "google-hk": 68,
    "so360": 60,
    "yahoo": 55,
    "yandex": 50,
    "shenma": 45,
    "baidu": 40,
    "qwant": 30,
    "wolframalpha": 20,
}

# Region bonus on top of ENGINE_PRIORITY. "auto" adds nothing (pure static priority).
REGION_BONUS = {
    "cn": {"bing": 60, "bing-cn": 65, "bing-int": 60, "sogou": 60,
           "weixin": 55, "so360": 55, "baidu": 50, "shenma": 40},
    "global": {},
}

# Engine groups for --cn / --global. wolframalpha is a calculator entry (link only).
ENGINE_GROUPS = {
    "bing-cn": "cn", "bing-int": "cn", "baidu": "cn", "so360": "cn",
    "sogou": "cn", "weixin": "cn", "shenma": "cn",
    "duckduckgo": "global", "google": "global", "google-hk": "global",
    "startpage": "global", "brave": "global", "yandex": "global",
    "ecosia": "global", "yahoo": "global", "qwant": "global",
    "bing": "global", "wolframalpha": "global",
}

# Only these are probed in `auto` / --check-engines to keep health checks fast.
HEALTH_CHECK_ENGINES = [
    "duckduckgo", "startpage", "bing", "sogou", "brave",
    "google", "so360", "yandex", "baidu",
]

# Vertical sites are link-only by default; they are never counted as core engines.
VERTICAL_ENGINES = {
    "github": ("GitHub", "https://github.com/search?q={query}&type=repositories"),
    "stackoverflow": ("Stack Overflow", "https://stackoverflow.com/search?q={query}"),
    "zhihu": ("知乎", "https://www.zhihu.com/search?type=content&q={query}"),
    "bilibili": ("哔哩哔哩", "https://search.bilibili.com/all?keyword={query}"),
    "toutiao": ("今日头条", "https://so.toutiao.com/search?keyword={query}"),
    "juejin": ("掘金", "https://juejin.cn/search?query={query}"),
    "scholar": ("Google 学术", "https://scholar.google.com/scholar?q={query}"),
    "baiduxs": ("百度学术", "https://xueshu.baidu.com/s?wd={query}"),
    "weibo": ("微博", "https://s.weibo.com/weibo?q={query}"),
}

# Tracking parameters removed before deduplication.
TRACKING_PARAMS = {
    "utm", "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid", "spm", "from", "isappinstalled", "ie", "f",
    "rsv_bp", "rsv_sug3", "oq", "msclkid", "ref", "referrerpolicy",
}

# ----------------------------------------------------------------------------
# Query intent + relevance ranking
# 搜索质量核心：把「用户真正要找的」排在「引擎恰好排前面的」之前。
# ----------------------------------------------------------------------------

# 域名权威度：技术文档、官方文档、高质量社区。命中即加权。
AUTHORITATIVE_HOSTS = {
    "github.com", "gist.github.com", "github.io", "docs.python.org",
    "developer.mozilla.org", "stackoverflow.com", "wikipedia.org", "arxiv.org",
    "pypi.org", "npmjs.com", "readthedocs.io", "w3.org", "rfc-editor.org",
    "learn.microsoft.com", "docs.microsoft.com", "developer.android.com",
    "cloud.tencent.com", "developer.aliyun.com", "juejin.cn", "runoob.com",
    "zhihu.com", "segmentfault.com", "infoq.cn", "sciencedirect.com",
    "springer.com", "ieee.org", "acm.org", "nature.com", "kaggle.com",
}

# 明显的低质/聚合站特征：只做降权，不硬过滤（避免误伤）。
LOW_QUALITY_HINTS = ("spam", "farm", "clickbait", "landing", "promo-page", "ad-network")


def parse_query_intent(query: str) -> Dict:
    """把操作符解析成排序信号。

    site: / filetype: / intitle: / "精确短语" / -排除词 不再只是原样传给引擎，
    也会本地参与打分：site 限定域名加权，intitle 命中标题强加权，排除词降权，
    精确短语强加权。
    """
    raw = query or ""
    text = raw
    sites: List[str] = []
    phrases: List[str] = []
    excluded: List[str] = []
    intitles: List[str] = []
    filetype = None

    def _site(m):
        sites.append(m.group(1).strip().lower())
        return " "

    def _filetype(m):
        nonlocal filetype
        filetype = m.group(1).strip().lower()
        return " "

    def _intitle(m):
        intitles.append(m.group(1).strip().lower())
        return " "

    def _phrase(m):
        phrases.append(m.group(1).strip())
        return " "

    def _exclude(m):
        excluded.append(m.group(1).strip().lower())
        return " "

    text = re.sub(r"\bsite:([^\s]+)", _site, text, flags=re.I)
    text = re.sub(r"\bfiletype:([^\s]+)", _filetype, text, flags=re.I)
    text = re.sub(r"\bintitle:([^\s]+)", _intitle, text, flags=re.I)
    text = re.sub(r'"([^"]+)"', _phrase, text)
    text = re.sub(r"(?<!\w)-([^\s]+)", _exclude, text)

    # 关键词：英文按词，中文按 2-gram（无分词依赖也能匹配）
    keywords: List[str] = []
    for tok in re.findall(r"[A-Za-z0-9_.+#]+|[\u4e00-\u9fff]+", text):
        if re.match(r"^[A-Za-z0-9]", tok):
            if len(tok) > 1:
                keywords.append(tok.lower())
        elif len(tok) == 1:
            keywords.append(tok)
        else:
            keywords.extend(tok[i:i + 2] for i in range(len(tok) - 1))

    return {
        "raw": raw,
        "keywords": keywords,
        "phrases": phrases,
        "sites": sites,
        "filetype": filetype,
        "intitles": intitles,
        "excluded": excluded,
    }


def relevance_score(intent: Dict, item: Dict) -> float:
    """给单条结果打相关性分。分高了不一定对，但分低了一定不优先。"""
    if not intent or not any(intent.get(k) for k in
                             ("keywords", "phrases", "sites", "excluded", "filetype", "intitles")):
        return 0.0

    title = (item.get("title") or "").lower()
    snippet = (item.get("snippet") or "").lower()
    url = item.get("url") or ""
    try:
        host = urllib.parse.urlparse(url).netloc.lower().replace("www.", "")
    except ValueError:
        host = ""

    score = 0.0
    for kw in intent["keywords"]:
        if kw in title:
            score += 4.0
        elif kw in snippet:
            score += 1.5

    for phrase in intent["phrases"]:
        p = phrase.lower()
        if p in title:
            score += 8.0
        elif p in snippet:
            score += 3.0

    for term in intent.get("intitles", []):
        if term in title:
            score += 6.0
        elif term in snippet:
            score += 1.0

    if intent["sites"]:
        if any(site in host for site in intent["sites"]):
            score += 12.0
        else:
            score -= 6.0  # site: 限定下，非目标域名明显降权

    if intent["filetype"]:
        path = urllib.parse.urlparse(url).path.lower()
        if path.endswith("." + intent["filetype"]):
            score += 2.0
        else:
            score -= 1.0

    if any(host == h or host.endswith("." + h) for h in AUTHORITATIVE_HOSTS):
        score += 2.5
    if any(h in host for h in LOW_QUALITY_HINTS):
        score -= 5.0
    if any(x in title or x in snippet for x in intent["excluded"]):
        score -= 20.0
    if not snippet:
        score -= 0.5

    return score


def rank_by_relevance(items: List[Dict], intent: Dict) -> List[Dict]:
    """稳定排序：同分时保持引擎原始顺序。"""
    scored = [(-relevance_score(intent, item), i, item) for i, item in enumerate(items)]
    scored.sort(key=lambda x: (x[0], x[1]))
    return [x[2] for x in scored]


def query_without_site_operator(query: str) -> str:
    """Strip site: and -exclude operators before querying a vertical API."""
    text = re.sub(r'\bsite:\S+', ' ', query or '', flags=re.I)
    text = re.sub(r'(?<!\w)-[^\s]+', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def _host_of(url: str) -> str:
    try:
        return urllib.parse.urlparse(url).netloc.lower().replace("www.", "")
    except ValueError:
        return ""


_SERP_HOST_RE = re.compile(
    r'(?:^|\.)(?:baidu|bing|google|sogou|so|360kan|yahoo|qwant|ecosia|brave|yandex)\.(?:com|cn|net|org)$'
)
_LOGIN_NAV_RE = re.compile(r'log in|sign in|remembered accounts|welcome to|download|登录|首页', re.I)


def is_low_quality_result(item: Dict) -> bool:
    """Drop search-result pages and bare homepages that parsers often mistake
    for organic hits. These were the main source of irrelevant Bing results.
    """
    url = item.get("url") or ""
    try:
        parsed = urllib.parse.urlparse(url)
    except ValueError:
        return False
    host = parsed.netloc.lower().replace("www.", "")
    path = parsed.path.rstrip("/")
    query = parsed.query.lower()
    if _SERP_HOST_RE.search(host) and (
        path in ("/s", "/search", "/web")
        or re.match(r'^(q|wd|query|keyword)=', query)
    ):
        return True
    # A bare domain root with login/navigation copy is not an answer to a
    # specific query (e.g. bing returning chatgpt.com for "GPT-5 features").
    if not path and _LOGIN_NAV_RE.search(
        (item.get("title") or "") + " " + (item.get("snippet") or "")
    ):
        return True
    return False


def apply_intent_filters(items: List[Dict], intent: Optional[Dict]) -> List[Dict]:
    """Apply explicit operators as real constraints, not just ranking hints."""
    sites = [s.lower() for s in (intent or {}).get("sites") or []]
    excluded = [x.lower() for x in (intent or {}).get("excluded") or []]
    filetype = ((intent or {}).get("filetype") or "").lower()
    out = []
    for item in items:
        url = item.get("url") or ""
        title = (item.get("title") or "").lower()
        snippet = (item.get("snippet") or "").lower()
        host = _host_of(url)
        if sites and not any(s in host for s in sites):
            continue
        if filetype and not urllib.parse.urlparse(url).path.lower().endswith("." + filetype):
            continue
        if excluded and any(x in title or x in snippet for x in excluded):
            continue
        if is_low_quality_result(item):
            continue
        out.append(item)
    return out


def language_bonus(engine: str, lang: Optional[str]) -> int:
    """Prefer engines that actually index the query's language by default."""
    if not lang:
        return 0
    if lang == "zh":
        return {
            # Sogou is deliberately lower: its captcha rate makes it a poor
            # default even though its parsing works when it does respond.
            "baidu": 110, "so360": 90, "bing-cn": 55, "sogou": 30,
            "weixin": 45, "shenma": 40, "bing-int": -10,
            "bing": -25, "duckduckgo": -20, "startpage": -20, "brave": -20,
            "google": -20, "google-hk": -20, "ecosia": -20, "yahoo": -20,
            "qwant": -20,
        }.get(engine, 0)
    return {
        "bing": 45, "bing-int": 40, "duckduckgo": 35, "startpage": 30,
        "brave": 25, "google": 25, "google-hk": 20, "ecosia": 20, "yahoo": 15,
        "baidu": -35, "sogou": -35, "so360": -35, "weixin": -35, "shenma": -35,
    }.get(engine, 0)


def engine_score(engine: str, region: str = "auto", lang: Optional[str] = None) -> int:
    """Static priority, plus an explicit region bonus or language-aware bonus."""
    score = ENGINE_PRIORITY.get(engine, 0)
    if region != "auto":
        return score + REGION_BONUS.get(region, {}).get(engine, 0)
    return score + language_bonus(engine, lang)
    """Static priority plus region bonus."""
    if region == "auto":
        return ENGINE_PRIORITY.get(engine, 0)
    return ENGINE_PRIORITY.get(engine, 0) + REGION_BONUS.get(region, {}).get(engine, 0)


# ----------------------------------------------------------------------------
# User-facing language: EASYSEARCH_LANG=zh|en|auto (default auto = follow the query)
# ----------------------------------------------------------------------------
CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def current_lang(query: Optional[str] = None) -> str:
    setting = os.environ.get("EASYSEARCH_LANG", "auto").lower()
    if setting in ("zh", "en"):
        return setting
    if query and CJK_RE.search(query):
        return "zh"
    if query is not None:
        return "en"
    system_lang = (os.environ.get("LANG") or os.environ.get("LC_ALL") or "").lower()
    return "zh" if system_lang.startswith("zh") else "en"


def T(zh: str, en: str, query: Optional[str] = None) -> str:
    """Pick the user-facing string by language."""
    return zh if current_lang(query) == "zh" else en


# Proxy advice is only meaningful for genuine transport failures. Anti-bot
# blocks, captchas, empty parses and operator filtering must not suggest a proxy.
_NETWORK_ERROR_RE = re.compile(
    r"timeout|timed[ -]?out|connect(?:ion)?|unreachable|refused|dns|ssl|"
    r"network|socket|tunnel|errno|urlerror|remote end closed|"
    r"name or service not known|name resolution", re.I)


def is_network_error(error: Optional[str]) -> bool:
    """True only when the failure text indicates a network/transport problem."""
    return bool(error) and bool(_NETWORK_ERROR_RE.search(str(error)))


# Time filter URL parameters
TIME_FILTERS = {
    "day": {"google": "&tbs=qdr:d", "bing": "&filters=ex1:\"ez1\"", "baidu": "&lm=1"},
    "week": {"google": "&tbs=qdr:w", "bing": "&filters=ex1:\"ez2\"", "baidu": "&lm=7"},
    "month": {"google": "&tbs=qdr:m", "bing": "&filters=ex1:\"ez3\"", "baidu": "&lm=30"},
    "year": {"google": "&tbs=qdr:y", "bing": "&filters=ex1:\"ez4\"", "baidu": "&lm=365"},
}

# HTML-based search engine configurations with snippet patterns
ENGINES = {
    "google": {
        "name": "Google",
        "url_template": "https://www.google.com/search?q={query}&num={num}",
        "result_patterns": [
            # Title and URL
            (r'<h3[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h3>', "title_url"),
            (r'<a[^>]*href="(/url\?q=[^"]+)"[^>]*>([^<]+)</a>', "google_redirect"),
        ],
        "snippet_patterns": [
            r'<div[^>]*class="[^"]*VwiC3b[^"]*"[^>]*>(.*?)</div>',
            r'<span[^>]*class="[^"]*aCOpRe[^"]*"[^>]*>(.*?)</span>',
        ],
    },
    "bing": {
        "name": "Bing",
        "url_template": "https://www.bing.com/search?q={query}&count={num}",
        "result_patterns": [
            (r'<h2[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h2>', "title_url"),
        ],
        "snippet_patterns": [
            r'<p[^>]*class="b_lineclamp[^"]*"[^>]*>(.*?)</p>',
            r'<div[^>]*class="b_caption"[^>]*>.*?<p>(.*?)</p>',
        ],
        "result_container": r'<li[^>]*class="b_algo"[^>]*>(.*?)</li>',
    },
    "duckduckgo": {
        "name": "DuckDuckGo",
        "url_template": "https://duckduckgo.com/html/?q={query}",
        "result_patterns": [
            (r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', "title_url"),
        ],
        "snippet_patterns": [
            r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>',
        ],
        "result_container": r'<div[^>]*class="result[^"]*"[^>]*>(.*?)</div>',
    },
    "baidu": {
        "name": "Baidu",
        "url_template": "https://www.baidu.com/s?wd={query}&rn={num}",
        "result_patterns": [
            (r'<h3[^>]*class=[\'"][^\'"]*[tT][^\'"]*[\'"][^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', "baidu_link"),
        ],
        "snippet_patterns": [
            r'<span[^>]*class="[^"]*content-right[^"]*"[^>]*>(.*?)</span>',
            r'<div[^>]*class="[^"]*c-abstract[^"]*"[^>]*>(.*?)</div>',
        ],
    },
    "startpage": {
        "name": "Startpage",
        "url_template": "https://www.startpage.com/do/search?q={query}",
        "result_patterns": [
            # Startpage: find title in h2, then look for external URL before it
            (r'<h2[^>]*class="wgl-title[^"]*"[^>]*>([^<]+)</h2>', "title_with_context"),
        ],
        "snippet_patterns": [
            r'<p[^>]*class="wgl-description[^"]*"[^>]*>(.*?)</p>',
        ],
        # URL pattern to search before title
        "url_pattern": r'href="(https://[^"]+)"',
        "url_filter": ["startpage", "proxy", "app.startpage"],  # URLs containing these are filtered out
    },
    "sogou": {
        "name": "Sogou",
        "url_template": "https://www.sogou.com/web?query={query}&num={num}",
        "result_patterns": [
            (r'<h3[^>]*><a[^>]*href="([^"]+)"[^>]*target="_blank"[^>]*>([^<]+)</a>', "title_url"),
            (r'<a[^>]*class="[^"]*vr-title[^"]*"[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', "title_url"),
        ],
        "snippet_patterns": [
            r'<p[^>]*class="[^"]*str-text-info[^"]*"[^>]*>(.*?)</p>',
            r'<div[^>]*class="[^"]*str_text_info[^"]*"[^>]*>(.*?)</div>',
        ],
    },
    "so360": {
        "name": "360 Search",
        "url_template": "https://www.so.com/s?q={query}&pn=0&rn={num}",
        "result_patterns": [
            (r'<h3[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h3>', "title_url"),
        ],
        "snippet_patterns": [
            r'<p[^>]*class="[^"]*desc[^"]*"[^>]*>(.*?)</p>',
        ],
    },
    "brave": {
        "name": "Brave Search",
        "url_template": "https://search.brave.com/search?q={query}",
        "result_patterns": [
            (r'<a[^>]*class="[^"]*result-header[^"]*"[^>]*href="([^"]+)"[^>]*>.*?<span[^>]*>([^<]+)</span>', "title_url"),
            (r'<cite[^>]*>([^<]+)</cite>.*?<a[^>]*href="([^"]+)"', "reverse"),
        ],
        "snippet_patterns": [
            r'<p[^>]*class="[^"]*snippet[^"]*"[^>]*>(.*?)</p>',
        ],
    },
    "yandex": {
        "name": "Yandex",
        "url_template": "https://yandex.com/search/?text={query}&numdoc={num}",
        "result_patterns": [
            (r'<h2[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*target="_blank"[^>]*>([^<]+)</a>', "title_url"),
        ],
        "snippet_patterns": [
            r'<span[^>]*class="[^"]*extended-text[^"]*"[^>]*>(.*?)</span>',
        ],
    },
    "bing-cn": {
        "name": "必应中国",
        "url_template": "https://cn.bing.com/search?q={query}&ensearch=0",
        "result_patterns": [
            (r'<h2[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h2>', "title_url"),
        ],
        "snippet_patterns": [
            r'<p[^>]*class="b_lineclamp[^"]*"[^>]*>(.*?)</p>',
        ],
        "result_container": r'<li[^>]*class="b_algo"[^>]*>(.*?)</li>',
    },
    "bing-int": {
        "name": "必应国际（国内入口）",
        "url_template": "https://cn.bing.com/search?q={query}&ensearch=1",
        "result_patterns": [
            (r'<h2[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h2>', "title_url"),
        ],
        "snippet_patterns": [
            r'<p[^>]*class="b_lineclamp[^"]*"[^>]*>(.*?)</p>',
        ],
        "result_container": r'<li[^>]*class="b_algo"[^>]*>(.*?)</li>',
    },
    "weixin": {
        "name": "微信搜索",
        "url_template": "https://weixin.sogou.com/weixin?type=2&query={query}",
        "result_patterns": [
            (r'<a[^>]*href="(https://mp\.weixin\.qq\.com/[^"]+)"[^>]*>(.*?)</a>', "title_url"),
        ],
        "snippet_patterns": [],
    },
    "shenma": {
        "name": "神马搜索",
        "url_template": "https://m.sm.cn/s?q={query}",
        "result_patterns": [
            (r'<h3[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h3>', "title_url"),
        ],
        "snippet_patterns": [],
    },
    "google-hk": {
        "name": "Google 香港",
        "url_template": "https://www.google.com.hk/search?q={query}&num={num}",
        "result_patterns": [
            (r'<h3[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h3>', "title_url"),
            (r'<a[^>]*href="(/url\?q=[^"]+)"[^>]*>([^<]+)</a>', "google_redirect"),
        ],
        "snippet_patterns": [
            r'<div[^>]*class="[^"]*VwiC3b[^"]*"[^>]*>(.*?)</div>',
        ],
    },
    "ecosia": {
        "name": "Ecosia",
        "url_template": "https://www.ecosia.org/search?q={query}",
        "result_patterns": [
            (r'<h2[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h2>', "title_url"),
            (r'<h3[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h3>', "title_url"),
        ],
        "snippet_patterns": [],
    },
    "yahoo": {
        "name": "Yahoo",
        "url_template": "https://search.yahoo.com/search?p={query}",
        "result_patterns": [
            (r'<h3[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h3>', "title_url"),
        ],
        "snippet_patterns": [],
    },
    "qwant": {
        "name": "Qwant",
        "url_template": "https://www.qwant.com/?q={query}",
        "result_patterns": [
            (r'<h2[^>]*><a[^>]*href="([^"]+)"[^>]*>([^<]+)</a></h2>', "title_url"),
        ],
        "snippet_patterns": [],
    },
    "wolframalpha": {
        "name": "WolframAlpha",
        "url_template": "https://www.wolframalpha.com/input?i={query}",
        "result_patterns": [],
        "snippet_patterns": [],
        "extract": False,
    },
}


# ============================================================================
# Proxy Detection
# ============================================================================

def get_proxy_url() -> Optional[str]:
    """Get proxy URL from environment variables."""
    return (os.environ.get("ALL_PROXY") or
            os.environ.get("HTTPS_PROXY") or
            os.environ.get("HTTP_PROXY") or
            os.environ.get("https_proxy") or
            os.environ.get("http_proxy"))


def has_working_proxy() -> bool:
    """Check if a working proxy is configured."""
    proxy = get_proxy_url()
    return bool(proxy)


# ============================================================================
# URL Cleaning
# ============================================================================

def clean_url(url: str, engine: str = "") -> str:
    """Clean and normalize URLs from search results."""
    if not url:
        return url

    original_url = url

    try:
        # Decode HTML entities first
        url = url.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        url = url.replace('&quot;', '"').replace('&#39;', "'")

        # DuckDuckGo redirect
        if "duckduckgo.com/l/" in url and "uddg=" in url:
            parsed = urllib.parse.urlparse(url)
            params = urllib.parse.parse_qs(parsed.query)
            if "uddg" in params:
                url = urllib.parse.unquote(params["uddg"][0])

        # Baidu redirect
        elif "baidu.com/baidu.php" in url or "baidu.com/link?" in url:
            parsed = urllib.parse.urlparse(url)
            params = urllib.parse.parse_qs(parsed.query)
            if "url" in params:
                url = urllib.parse.unquote(params["url"][0])

        # Sogou redirect
        elif "sogou.com/link?" in url:
            parsed = urllib.parse.urlparse(url)
            params = urllib.parse.parse_qs(parsed.query)
            if "url" in params:
                url = urllib.parse.unquote(params["url"][0])

        # Google redirect
        elif url.startswith("/url?q=") or "/url?q=" in url:
            match = re.search(r'[?&]q=([^&]+)', url)
            if match:
                url = urllib.parse.unquote(match.group(1))

        # Protocol-relative URL
        elif url.startswith("//"):
            url = "https:" + url

        # Remove tracking parameters
        url = re.sub(r'[?&](utm_\w+|referrerpolicy|fbclid|gclid|msclkid|sessionid|__mk_|cvid|pcvid)=[^&]*', '', url)
        url = re.sub(r'[?&]$', '', url)

        # Ensure scheme
        if not url.startswith(("http://", "https://")):
            if re.match(r'^[a-zA-Z0-9][-a-zA-Z0-9]*\.', url):
                url = "https://" + url
            else:
                return original_url

        return url.strip()

    except (AttributeError, ValueError, re.error):
        return original_url


def clean_html(text: str) -> str:
    """Decode entities first, then strip tags (an escaped &lt;a&gt; must not
    re-emerge as a literal tag after decoding), and collapse whitespace."""
    if not text:
        return ""
    # Decode common entities before stripping tags
    text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    text = text.replace('&quot;', '"').replace('&#39;', "'").replace('&nbsp;', ' ')
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', text)
    # Snippets of redirect-heavy pages keep double-escaped link fragments like
    # &amp;lt;a href=...&amp;gt; — strip the literal tags they decode into.
    text = re.sub(r'</?a\b[^>]*>', '', text)
    # Clean whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text


# Page-embedded JSON that leaks into snippets from Baidu/360 result blocks.
# Example: "...将加快推动人工智 "}],"clamp":2}],"isSingleLine":false..."
_JSON_RESIDUE_RE = re.compile(
    r'\s*["\'\}\]]+\s*,\s*["\']?[A-Za-z_][A-Za-z0-9_]*["\']?\s*:'
)
_TRAILING_JSON_RE = re.compile(
    r'\s*["\'\}\]]+\s*[,]?\s*(?:"[A-Za-z_][A-Za-z0-9_]*"\s*:\s*)?[A-Za-z_][A-Za-z0-9_]*\s*[:=]?\s*["\'\}\]]*\s*$'
)


def clean_snippet(text: str) -> str:
    """Remove embedded page-state JSON and template noise from a snippet.

    Search engines increasingly embed pre-rendered JSON inside the visible
    result block. Letting that through pollutes both the human-readable output
    and the local relevance score.
    """
    if not text:
        return ""
    text = clean_html(text)
    m = _JSON_RESIDUE_RE.search(text)
    if m:
        text = text[:m.start()]
    text = _TRAILING_JSON_RE.sub('', text)
    text = re.sub(r'\s+', ' ', text).strip(' \t\r\n"\'')
    return text.strip()


# ============================================================================
# Per-engine HTML extractors (rewritten 2026-11 against live page structures)
# ============================================================================

_REDIRECT_CACHE: Dict[str, str] = {}


def resolve_redirect(url: str, timeout: int = 8) -> str:
    """Unwrap search-engine redirect links.
    Handles: bing /ck/a?...&u=a1<base64url>, sogou /link (JS redirect page),
    baidu /link and so360 /link (HTTP 302). Returns the final URL, or the
    original wrapper URL when unwrapping fails (it still opens in a browser)."""
    if url in _REDIRECT_CACHE:
        return _REDIRECT_CACHE[url]
    resolved = url

    # 1) Bing packs the target into a base64url `u=a1...` parameter
    m = re.search(r"[?&]u=a1([A-Za-z0-9_-]{10,})", url)
    if m:
        try:
            b64 = m.group(1)
            b64 += "=" * (-len(b64) % 4)
            decoded = base64.urlsafe_b64decode(b64).decode("utf-8", "replace")
            if decoded.startswith("http"):
                _REDIRECT_CACHE[url] = decoded
                return decoded
        except (ValueError, UnicodeDecodeError):
            pass

    # 2) HTTP 302 -> Location header; 200 + JS/meta refresh -> parse the target
    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    try:
        handlers = []
        proxy = get_proxy_url()
        if proxy:
            handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
        opener = urllib.request.build_opener(_NoRedirect(), *handlers)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENTS[0]})
        with opener.open(req, timeout=timeout) as resp:
            if 300 <= resp.status < 400:
                resolved = urllib.parse.urljoin(url, resp.headers.get("Location", url))
            else:
                body = resp.read(8000).decode("utf-8", "replace")
                jm = (re.search(r'window\.location\.replace\("([^"]+)"\)', body)
                      or re.search(r'http-equiv=["\']?refresh["\']?[^>]*url=([^"\'>]+)', body, re.I))
                if jm:
                    resolved = urllib.parse.urljoin(url, _html.unescape(jm.group(1)).strip())
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            loc = e.headers.get("Location")
            if loc:
                resolved = urllib.parse.urljoin(url, _html.unescape(loc.strip()))
    except (urllib.error.URLError, OSError, ValueError):
        pass

    _REDIRECT_CACHE[url] = resolved
    return resolved


def normalize_url(url: str) -> str:
    """Normalize a result URL for deduplication: drop tracking params, keep real query."""
    try:
        p = urllib.parse.urlparse(url)
        host = p.netloc.lower().replace("www.", "")
        qs = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
              if k.lower() not in TRACKING_PARAMS]
        path = p.path.rstrip("/")
        query = urllib.parse.urlencode(sorted(qs))
        return urllib.parse.urlunparse((p.scheme.lower(), host, path, "", query, ""))
    except (ValueError, AttributeError):
        return url


def _dedupe(results: List[Dict], max_results: int) -> List[Dict]:
    seen, out = set(), []
    for r in results:
        key = normalize_url(r["url"])
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
        if len(out) >= max_results:
            break
    return out


def build_search_links(engine_ids: List[str], query: str, time_filter: Optional[str] = None,
                       num: int = 5) -> Dict[str, str]:
    """Generate clickable search URLs without any network request."""
    q = urllib.parse.quote(query, safe=":=")
    codes = {"day": "d", "week": "w", "month": "m", "year": "y"}
    links = {}
    for eid in engine_ids:
        if eid in ENGINES:
            tpl = ENGINES[eid]["url_template"]
        elif eid in VERTICAL_ENGINES:
            tpl = VERTICAL_ENGINES[eid][1]
        else:
            continue
        url = tpl.format(query=q, num=num + 5)
        if time_filter:
            if eid in ("google", "google-hk"):
                url += "&tbs=qdr:" + codes.get(time_filter, "d")
            elif eid == "sogou":
                url += "&tsn=" + {"day": "1", "week": "2", "month": "3", "year": "4"}.get(time_filter, "1")
            elif eid == "duckduckgo":
                url += "&df=" + codes.get(time_filter, "d")
        links[eid] = url
    return links


def merge_results(per_engine: List[Tuple[str, List[Dict]]], limit: int,
                  query: Optional[str] = None) -> List[Dict]:
    """Merge results; with a query, relevance outranks raw engine position.

    排序优先级：查询相关性 > 多源命中 > 引擎原始名次。
    不传 query 时退化为旧行为（多源优先），保持调用方兼容。
    """
    merged, order = {}, []
    for engine_id, results in per_engine:
        for rank, item in enumerate(results):
            key = normalize_url(item.get("url", ""))
            if not key:
                continue
            if key not in merged:
                merged[key] = {
                    "title": item.get("title", "No title"),
                    "url": item.get("url", ""),
                    "engines": [engine_id],
                    "best_rank": rank,
                    "snippet": clean_snippet(item.get("snippet", "")),
                }
                order.append(key)
            else:
                entry = merged[key]
                if engine_id not in entry["engines"]:
                    entry["engines"].append(engine_id)
                entry["best_rank"] = min(entry["best_rank"], rank)
                if not entry["snippet"] and item.get("snippet"):
                    entry["snippet"] = clean_snippet(item["snippet"])
    items = [merged[k] for k in order]
    intent = parse_query_intent(query) if query else None
    items = apply_intent_filters(items, intent)
    if intent:
        def final_score(x: Dict) -> float:
            score = relevance_score(intent, x)
            score += 3.0 * (len(x["engines"]) - 1)        # 多源交叉验证
            score += max(0.0, 2.0 - 0.4 * x["best_rank"])  # 引擎名次只做小加权
            return score

        items.sort(key=final_score, reverse=True)
    else:
        items.sort(key=lambda x: (-len(x["engines"]), x["best_rank"]))
    return items[:limit]


def _text_window_snippet(html: str, pos: int, span: int = 1600, limit: int = 200) -> str:
    """Plain-text snippet taken from the page right after an anchor."""
    window = html[pos: pos + span]
    window = re.sub(r"<script.*?</script>|<style.*?</style>", " ", window, flags=re.S)
    text = clean_html(window)
    # 窗口可能把下一个标签拦腰截断，剥不掉残留的 "<a href=..."，在残余 "<" 处截断
    cut = re.search(r"<[a-zA-Z!/]", text)
    if cut:
        text = text[: cut.start()]
    return clean_snippet(text[:limit])


def _extract_bing(page: str) -> List[Dict]:
    out = []
    for block in re.findall(r'<li class="b_algo".*?</li>', page, re.S):
        m = re.search(r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not m:
            continue
        url = resolve_redirect(m.group(1).replace("&amp;", "&"))
        if not url.startswith("http"):
            continue
        sm = re.search(r'<p class="b_lineclamp[^"]*"[^>]*>(.*?)</p>', block, re.S)
        out.append({"title": clean_html(m.group(2)), "url": url,
                    "snippet": clean_snippet(sm.group(1)) if sm else ""})
    return out


def _extract_sogou(page: str) -> List[Dict]:
    out = []
    for m in re.finditer(r'<a[^>]*href="(/link\?url=[^"]+)"[^>]*>(.*?)</a>', page, re.S):
        title = clean_html(m.group(2)).strip()
        if not title or len(title) < 2:
            continue
        # skip ads (广告/推广 markers in the immediate preceding markup)
        if re.search(r"(广告|推广|e_17846|sogou_ad)", page[max(0, m.start() - 400): m.start()]):
            continue
        url = resolve_redirect("https://www.sogou.com" + m.group(1).replace("&amp;", "&"))
        if not url.startswith("http"):
            continue
        out.append({"title": title, "url": url, "snippet": _text_window_snippet(page, m.end())})
    return out


def _extract_so360(page: str) -> List[Dict]:
    out = []
    for block in re.findall(r'<li class="res-list".*?</li>', page, re.S):
        m = re.search(r'<h3[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not m:
            continue
        url = m.group(1).replace("&amp;", "&")
        title = clean_html(m.group(2))
        if not title or not url.startswith("http"):
            continue
        if "so.com/link" in url:
            url = resolve_redirect(url)
        if not url.startswith("http"):
            continue
        sm = re.search(r'<p class="res-desc[^"]*"[^>]*>(.*?)</p>', block, re.S)
        out.append({"title": title, "url": url,
                    "snippet": clean_snippet(sm.group(1)) if sm else ""})
    return out


def _extract_baidu(page: str) -> List[Dict]:
    """Baidu: /link?url= wrappers need login cookies to unwrap (plain 502 otherwise),
    but each result container carries the real URL in its mu="..." attribute."""
    out = []
    blocks = re.split(r'(?=<div[^>]*class="[^"]*\bresult\b[^"]*\bc-container)', page)
    for block in blocks[1:]:
        m = re.search(r'<h3[^>]*>\s*(?:<div[^>]*>\s*)?<a[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not m:
            continue
        title = clean_html(m.group(2)).strip()
        if not title:
            continue
        href = m.group(1).replace("&amp;", "&")
        # h3 锚点本身指向百度自家页面（如 trust.baidu.com 官方徽章卡）→ 整块跳过
        if re.search(r"https?://[\w.-]*baidu\.com", href) and "/link?url=" not in href:
            continue
        url = ""
        mu = re.search(r'\bmu="([^"]+)"', block)
        if mu:
            url = _html.unescape(mu.group(1)).strip()
        if not url or re.search(r"https?://[\w.-]*baidu\.com", url):
            # no usable mu: try unwrapping the wrapped link (ads excluded)
            if "baidu.php" in href:
                continue  # 推广位，跳过
            if "/link?url=" in href:
                url = resolve_redirect(href)
            else:
                continue
        if not url.startswith("http") or re.search(r"https?://[\w.-]*baidu\.com", url):
            continue
        am = re.search(r'<span class="content-right[^"]*"[^>]*>(.*?)</span>', block, re.S)
        snippet = clean_snippet(am.group(1))[:200] if am else _text_window_snippet(block, m.end(), span=1200)
        out.append({"title": title, "url": url, "snippet": snippet})
    return out


def _extract_weixin(page: str) -> List[Dict]:
    """微信公众号文章：只取 mp.weixin.qq.com 正文链接。"""
    out = []
    for m in re.finditer(r'<a[^>]*href="(https://mp\.weixin\.qq\.com/[^"]+)"[^>]*>(.*?)</a>',
                         page, re.S):
        title = clean_html(m.group(2)).strip()
        if len(title) < 4:
            continue
        out.append({"title": title, "url": _html.unescape(m.group(1)), "snippet": ""})
    return out


def _extract_h3_links(page: str) -> List[Dict]:
    """通用 h3>a 提取器，用于尚无专用解析器的引擎。"""
    out = []
    for m in re.finditer(r'<h3[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, re.S):
        url = clean_url(m.group(1).replace("&amp;", "&"))
        title = clean_html(m.group(2)).strip()
        if url.startswith("http") and len(title) >= 4:
            out.append({"title": title, "url": url, "snippet": ""})
    return out


EXTRACTORS = {
    "bing": _extract_bing,
    "bing-cn": _extract_bing,
    "bing-int": _extract_bing,
    "sogou": _extract_sogou,
    "so360": _extract_so360,
    "baidu": _extract_baidu,
    "weixin": _extract_weixin,
    "google-hk": _extract_h3_links,
    "ecosia": _extract_h3_links,
    "yahoo": _extract_h3_links,
    "shenma": _extract_h3_links,
    "qwant": _extract_h3_links,
}


# ============================================================================
# Search Implementation: duckduckgo_search library
# ============================================================================

def search_with_ddgs(
    query: str,
    max_results: int = 5,
    proxy: Optional[str] = None,
    timeout: int = 30,
    time_filter: Optional[str] = None,
    max_retries: int = 2
) -> Tuple[List[Dict], Optional[str]]:
    """
    Search using duckduckgo_search library with retry support.
    Returns (results, error_message).
    """
    if not HAS_DDGS:
        return [], f"{DDGS_PACKAGE or 'ddgs'} library not installed"

    results = []
    last_error = None

    for attempt in range(max_retries):
        try:
            kwargs = {"timeout": timeout}
            if proxy:
                kwargs["proxies"] = proxy

            with DDGS(**kwargs) as ddgs:
                # Build search parameters
                search_params = {"keywords": query, "max_results": max_results}

                # Time filter for DDGS
                if time_filter:
                    timelimit_map = {"day": "d", "week": "w", "month": "m", "year": "y"}
                    if time_filter in timelimit_map:
                        search_params["timelimit"] = timelimit_map[time_filter]

                for r in ddgs.text(**search_params):
                    results.append({
                        "title": r.get("title", "No title"),
                        "url": r.get("href", r.get("url", "")),
                        "snippet": r.get("body", r.get("snippet", "")),
                    })

            if results:
                return results, None

        except DDGS_ERRORS as e:
            last_error = str(e)
            if attempt < max_retries - 1:
                time.sleep(1)  # Wait before retry
                continue

    return [], last_error or "No results found"


# ============================================================================
# Search Implementation: HTML scraping (fallback)
# ============================================================================

def _decode_bytes(raw: bytes) -> str:
    for encoding in ('utf-8', 'gbk', 'gb2312', 'latin-1'):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', errors='replace')


def fetch_html(url: str, timeout: int = 15, warmup: bool = False) -> Tuple[Optional[str], Optional[str]]:
    """Fetch HTML. With warmup=True, on 403/418/429/503 visit the site homepage
    once with the same in-memory cookie session, wait 2s, then retry once."""
    proxy = get_proxy_url()
    user_agent = random.choice(USER_AGENTS)
    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    opener = urllib.request.build_opener(*handlers) if handlers else urllib.request.build_opener()

    def _get(target: str) -> str:
        req = urllib.request.Request(
            target,
            headers={"User-Agent": user_agent,
                     "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                     "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}
        )
        with opener.open(req, timeout=timeout) as resp:
            return _decode_bytes(resp.read())

    requests_error = None
    if HAS_REQUESTS:
        try:
            proxies = {"http": proxy, "https": proxy} if proxy else None
            resp = requests.get(
                url,
                headers={"User-Agent": user_agent, "Accept": "text/html,application/xhtml+xml"},
                timeout=timeout, proxies=proxies, allow_redirects=True
            )
            if resp.status_code == 200:
                return resp.text, None
            if warmup and resp.status_code in (403, 418, 429, 503):
                requests_error = f"HTTP {resp.status_code}"
        except requests.RequestException as e:
            requests_error = str(e)

    try:
        return _get(url), None
    except urllib.error.HTTPError as e:
        if warmup and e.code in (403, 418, 429, 503):
            try:
                parsed = urllib.parse.urlparse(url)
                _get(f"{parsed.scheme}://{parsed.netloc}/")
                time.sleep(2)
                return _get(url), None
            except urllib.error.HTTPError as e2:
                return None, f"HTTP {e2.code}（会话预热后仍被拦截，建议换引擎或改用 --links）"
            except (urllib.error.URLError, OSError, ValueError) as e2:
                return None, f"HTTP {e.code} 后会话预热失败（{type(e2).__name__}）"
        detail = str(e) if not requests_error else f"HTTP {e.code}; requests: {requests_error}"
        return None, detail
    except (urllib.error.URLError, OSError, ValueError) as e:
        detail = str(e) if not requests_error else f"{e}; requests: {requests_error}"
        return None, detail


def extract_snippet(html: str, engine: str) -> str:
    """Extract snippet text from HTML using engine-specific patterns."""
    if engine not in ENGINES:
        return ""

    config = ENGINES[engine]
    for pattern in config.get("snippet_patterns", []):
        match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
        if match:
            return clean_snippet(match.group(1))

    return ""


def parse_html_results(html: str, engine: str, max_results: int) -> List[Dict]:
    """Parse search results from HTML with snippet extraction."""
    if engine not in ENGINES:
        return []

    results = []
    seen_urls = set()

    config = ENGINES[engine]

    # Dedicated extractors (updated against live page structures); fall back to
    # the generic container patterns below when they find nothing.
    extractor = EXTRACTORS.get(engine)
    if extractor:
        try:
            custom = extractor(html)
        except (re.error, ValueError, AttributeError, OSError):
            custom = []
        if custom:
            return _dedupe(custom, max_results)

    # Blocked-encounter indicators only gate the legacy parsing path; real pages
    # may legitimately contain these words (e.g. "blocked" inside Bing JS).
    blocked_indicators = ["百度安全验证", "captcha", "验证码", "access denied", "请输入验证码"]
    for indicator in blocked_indicators:
        if indicator.lower() in html.lower():
            return []  # Engine blocked us

    # Try to parse results by container first (more accurate snippet matching)
    container_pattern = config.get("result_container")
    if container_pattern:
        containers = re.findall(container_pattern, html, re.IGNORECASE | re.DOTALL)
        for container in containers:
            if len(results) >= max_results:
                break

            # Extract title and URL
            for pattern, pattern_type in config["result_patterns"]:
                match = re.search(pattern, container, re.IGNORECASE | re.DOTALL)
                if match:
                    if pattern_type in ("title_url", "google_redirect", "baidu_link"):
                        url = clean_url(match.group(1), engine)
                        title = clean_html(match.group(2))
                    elif pattern_type == "reverse":
                        title = clean_html(match.group(1))
                        url = clean_url(match.group(2), engine)
                    else:
                        continue

                    if not url or url.startswith("#") or url.startswith("javascript:"):
                        continue

                    url_key = url.split("?")[0]
                    if url_key in seen_urls:
                        continue
                    seen_urls.add(url_key)

                    # Extract snippet from container
                    snippet = extract_snippet(container, engine)

                    results.append({
                        "title": title or "No title",
                        "url": url,
                        "snippet": snippet
                    })
                    break

    # Fallback: parse results individually
    if not results:
        # Special handling for engines with separate title and URL patterns (like Startpage)
        titles = []
        urls = []
        has_separate_patterns = False
        has_context_pattern = False

        for pattern, pattern_type in config["result_patterns"]:
            if pattern_type == "title_with_context":
                # Find titles and search for URLs before each title
                has_context_pattern = True
                title_matches = list(re.finditer(pattern, html, re.IGNORECASE | re.DOTALL))
                url_pattern = config.get("url_pattern", r'href="(https://[^"]+)"')
                url_filters = config.get("url_filter", [])

                for title_match in title_matches:
                    title = clean_html(title_match.group(1))
                    # Search for URL in window before title
                    start = max(0, title_match.start() - 2000)
                    window = html[start:title_match.end()]

                    url_matches = re.findall(url_pattern, window)
                    # Filter out internal URLs
                    external_urls = [u for u in url_matches if not any(f in u.lower() for f in url_filters)]

                    if external_urls:
                        url = clean_url(external_urls[-1], engine)  # Use the last URL (closest to title)
                        if url and url not in seen_urls:
                            seen_urls.add(url)
                            results.append({
                                "title": title or "No title",
                                "url": url,
                                "snippet": ""
                            })
                            if len(results) >= max_results:
                                break

            elif pattern_type == "title_only":
                titles = re.findall(pattern, html, re.IGNORECASE | re.DOTALL)
                has_separate_patterns = True
            elif pattern_type == "url_only":
                urls = re.findall(pattern, html, re.IGNORECASE | re.DOTALL)
                has_separate_patterns = True

        if has_context_pattern:
            pass  # Already handled above
        elif has_separate_patterns and titles and urls:
            # Match titles with URLs (they should be in order)
            for i, title in enumerate(titles):
                if len(results) >= max_results:
                    break
                if i < len(urls):
                    url = clean_url(urls[i], engine)
                    if url and not url.startswith("#") and not url.startswith("javascript:"):
                        url_key = url.split("?")[0]
                        if url_key not in seen_urls:
                            seen_urls.add(url_key)
                            results.append({
                                "title": clean_html(title) or "No title",
                                "url": url,
                                "snippet": ""
                            })

        # Standard pattern matching
        if not results:
            for pattern, pattern_type in config["result_patterns"]:
                if pattern_type in ("title_only", "url_only"):
                    continue  # Skip these, already handled above

                matches = re.findall(pattern, html, re.IGNORECASE | re.DOTALL)

            for match in matches:
                if len(results) >= max_results:
                    break

                if pattern_type in ("title_url", "google_redirect", "baidu_link"):
                    url, title = match[0], match[1]
                elif pattern_type == "reverse":
                    title, url = match[0], match[1]
                else:
                    continue

                url = clean_url(url, engine)

                if not url or url.startswith("#") or url.startswith("javascript:"):
                    continue

                url_key = url.split("?")[0]
                if url_key in seen_urls:
                    continue
                seen_urls.add(url_key)

                results.append({
                    "title": clean_html(title) if title else "No title",
                    "url": url.strip(),
                    "snippet": ""  # Snippet extraction not available in fallback mode
                })

    return results


def search_with_html(
    query: str,
    engine: str,
    max_results: int = 5,
    timeout: int = 15,
    time_filter: Optional[str] = None
) -> Tuple[List[Dict], Optional[str]]:
    """Search by scraping HTML. Tries endpoint fallbacks and reports captcha stops."""
    if engine not in ENGINES:
        return [], f"Unknown engine: {engine}"
    config = ENGINES[engine]
    if config.get("extract") is False:
        return [], "该引擎为计算型入口，仅提供链接（--links）"

    q = urllib.parse.quote_plus(query)
    url = config["url_template"].format(query=q, num=max_results + 5)
    if time_filter and time_filter in TIME_FILTERS and engine in TIME_FILTERS[time_filter]:
        url += TIME_FILTERS[time_filter][engine]

    candidates = [url]
    if engine == "duckduckgo":
        candidates.append("https://lite.duckduckgo.com/lite/?q=" + q)
    if engine in ("google", "google-hk"):
        candidates.append(url + "&gbv=1")

    errors = []
    for candidate in candidates:
        html, error = fetch_html(candidate, timeout, warmup=True)
        if html is None:
            errors.append(error or "请求失败")
            continue
        low = html.lower()
        if ("captcha" in low or "验证码" in html or "人机校验" in html) and len(low) < 6000:
            errors.append("验证码/人机校验，已停止该引擎请求（不规避）")
            break
        results = parse_html_results(html, engine, max_results)
        if results:
            return results, None
        errors.append("未解析到结果（页面结构变化或地区重定向）")
    return [], "; ".join(errors) or "No results found"


# ============================================================================
# Caching
# ============================================================================

def get_cache_key(query: str, engine: str, time_filter: Optional[str] = None) -> str:
    key = f"{query}:{engine}:{time_filter or 'all'}"
    return hashlib.md5(key.encode()).hexdigest()


def get_cached_result(query: str, engine: str, time_filter: Optional[str] = None) -> Optional[Dict]:
    try:
        cache_file = CACHE_DIR / f"{get_cache_key(query, engine, time_filter)}.json"
        if cache_file.exists():
            if time.time() - cache_file.stat().st_mtime < CACHE_TTL:
                return json.loads(cache_file.read_text())
    except (OSError, ValueError):
        pass
    return None


def save_to_cache(query: str, engine: str, result: Dict, time_filter: Optional[str] = None):
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file = CACHE_DIR / f"{get_cache_key(query, engine, time_filter)}.json"
        cache_file.write_text(json.dumps(result, ensure_ascii=False))
    except OSError:
        pass


# ============================================================================
# Engine Health Check with Caching
# ============================================================================

def check_engine_health(engine: str, timeout: int = 10) -> Tuple[bool, float, str]:
    """
    Check if a search engine is working.
    Returns (is_healthy, response_time, method_used).
    """
    start_time = time.time()

    # Special handling for DuckDuckGo with library
    if engine == "duckduckgo" and HAS_DDGS:
        results, error = search_with_ddgs("test", max_results=1, timeout=timeout)
        response_time = time.time() - start_time
        if results:
            return True, response_time, "ddgs"
        return False, response_time, f"ddgs_error: {error}"[:50]

    # HTML-based check for other engines
    results, error = search_with_html("test", engine, max_results=1, timeout=timeout)
    response_time = time.time() - start_time

    if results:
        return True, response_time, "html"

    return False, response_time, f"html_error: {error}"[:50] if error else "no results"


def get_best_available_engine(timeout: int = 10, force_refresh: bool = False,
                              region: str = "auto", lang: Optional[str] = None) -> Tuple[str, Dict]:
    """
    Find the best available search engine.
    All engines are probed in parallel (cached for 5 minutes); only healthy ones are ranked.
    With no explicit region, engine preference follows the query language so a Chinese
    query does not get handed to Bing and an English query does not get handed to Sogou.
    Returns (best_engine, health_status).
    """
    import threading

    current_time = time.time()
    health_expired = current_time - ENGINE_HEALTH_CACHE["last_check"] >= ENGINE_HEALTH_CACHE["ttl"]
    if force_refresh or health_expired or not ENGINE_HEALTH_CACHE["data"]:
        health_status = {}
        lock = threading.Lock()

        def check(e: str):
            is_healthy, response_time, method = check_engine_health(e, timeout)
            with lock:
                health_status[e] = {
                    "healthy": is_healthy,
                    "response_time": response_time,
                    "method": method
                }

        threads = [threading.Thread(target=check, args=(e,), daemon=True) for e in HEALTH_CHECK_ENGINES]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=timeout + 5)

        # Engines whose probe thread did not return in time count as unhealthy
        for e in HEALTH_CHECK_ENGINES:
            health_status.setdefault(e, {"healthy": False, "response_time": timeout + 5, "method": "probe timeout"})

        ENGINE_HEALTH_CACHE["last_check"] = current_time
        ENGINE_HEALTH_CACHE["data"] = health_status

    health_status = ENGINE_HEALTH_CACHE["data"]

    best_engine = None
    best_score = -1
    for engine, status in health_status.items():
        if status["healthy"]:
            score = engine_score(engine, region, lang)
            if score > best_score:
                best_score = score
                best_engine = engine

    if best_engine is None:
        best_engine = "bing"  # Default fallback when no engine passed the health check

    ENGINE_HEALTH_CACHE["best_engine"] = best_engine
    return best_engine, health_status


# ============================================================================
# Main Search Function with Auto-Selection
# ============================================================================

def search(
    query: str,
    engine: str = "auto",
    max_results: int = 5,
    timeout: int = 30,
    use_cache: bool = True,
    auto_fallback: bool = True,
    time_filter: Optional[str] = None,
    region: str = "auto"
) -> Dict:
    """
    Perform web search with automatic engine selection and failover.

    Args:
        query: Search query
        engine: Engine to use ("auto" or specific engine name)
        max_results: Maximum number of results
        timeout: Request timeout
        use_cache: Use cached results
        auto_fallback: Auto-switch to other engines on failure
        time_filter: Time filter (day/week/month/year)
        region: "auto" (static priority) or "cn" / "global" (region bonus)

    Returns:
        Dict with query, engine, results, and metadata
    """
    original_engine = engine
    max_results = max(1, min(max_results, MAX_RESULTS))  # hard cap, no pagination
    lang = current_lang(query)

    # Auto-select best engine
    if engine == "auto":
        engine, health = get_best_available_engine(timeout=timeout // 2, region=region, lang=lang)
        print(T(f"[自动选择引擎：{engine}]", f"[Auto-selected engine: {engine}]", query), file=sys.stderr)

    # Check cache
    if use_cache:
        cached = get_cached_result(query, engine, time_filter)
        if cached:
            cached["cached"] = True
            return cached

    # Try primary engine
    results = []
    error = None
    method = "unknown"

    # Try DuckDuckGo with library first
    if engine == "duckduckgo" and HAS_DDGS:
        proxy = get_proxy_url()
        results, error = search_with_ddgs(query, max_results, proxy, timeout, time_filter=time_filter)
        method = "duckduckgo_search library"
        if results:
            print(T(f"[使用 {DDGS_PACKAGE or 'ddgs'} 库]", f"[Used: {DDGS_PACKAGE or 'ddgs'} library]", query), file=sys.stderr)

    # Fallback to HTML scraping
    if not results and engine in ENGINES:
        results, error = search_with_html(query, engine, max_results, timeout, time_filter=time_filter)
        method = "HTML scraping"

    # Auto-fallback to other engines
    if not results and auto_fallback:
        print(T("[主引擎失败，尝试其他引擎…]", "[Primary engine failed, trying alternatives...]", query), file=sys.stderr)

        # Order by priority (plus region bonus when a region is set)
        fallback_order = sorted(
            HEALTH_CHECK_ENGINES,
            key=lambda x: engine_score(x, region, lang),
            reverse=True
        )

        for fallback_engine in fallback_order:
            if fallback_engine == engine:
                continue

            if fallback_engine == "duckduckgo" and HAS_DDGS:
                proxy = get_proxy_url()
                results, error = search_with_ddgs(query, max_results, proxy, timeout, time_filter=time_filter)
            elif fallback_engine in ENGINES:
                results, error = search_with_html(query, fallback_engine, max_results, timeout, time_filter=time_filter)

            if results:
                engine = fallback_engine
                print(T(f"[切换到：{engine}]", f"[Fallback to: {engine}]", query), file=sys.stderr)
                break

    # Explicit operators are hard constraints in single-engine mode as well.
    raw_count = len(results)
    intent = parse_query_intent(query)
    if results:
        results = apply_intent_filters(results, intent)
        if (intent["sites"] or intent["excluded"] or intent["phrases"]
                or intent["filetype"] or intent["intitles"]):
            results = rank_by_relevance(results, intent)

    filtered_out = bool(raw_count and not results)
    result = {
        "query": query,
        "engine": engine,
        "method": method,
        "results": results[:max_results],
        "total": len(results[:max_results]),
        "result_count": len(results[:max_results]),
    }

    if time_filter:
        result["time_filter"] = time_filter

    if not results:
        if filtered_out:
            result["error"] = T(
                "按 site:/filetype:/排除词 过滤后没有匹配结果；可改用 --vertical github、--links，或放宽限定条件。",
                "No result satisfies the site:/filetype:/exclude constraints; try --vertical github, --links, or relax the operator.",
                query)
        else:
            result["error"] = error or T("没有找到结果", "No results found", query)
        result["engine"] = original_engine if original_engine != "auto" else engine

        # Proxy advice is shown only for real network failures, never for
        # operator filtering, captchas or page-parse misses.
        if is_network_error(error):
            if not get_proxy_url():
                result["hint"] = T(
                    "未配置代理。若搜索持续失败，请设置 ALL_PROXY 环境变量，或用 --region cn 优先国内引擎。",
                    "No proxy configured. If search keeps failing, set ALL_PROXY, or use --region cn to prefer engines reachable from mainland China.",
                    query)
            else:
                result["hint"] = T(
                    "检测到网络问题，请检查代理设置（ALL_PROXY）。",
                    "Network issue detected. Check your proxy settings (ALL_PROXY).",
                    query)

    # Save to cache
    if use_cache and results:
        save_to_cache(query, engine, result, time_filter)

    return result


# ============================================================================
# Multi-engine aggregation
# ============================================================================

def search_vertical(engine_id: str, query: str, max_results: int = 5,
                    timeout: int = 15) -> Tuple[List[Dict], Optional[str]]:
    """Best-effort real results from key-free public APIs.

    GitHub / Stack Exchange 的公开搜索接口都不需要 API key；失败时返回错误，
    由调用方降级为搜索链接。绝不为了拿结果去猜测或硬编码任何凭证。
    """
    q = urllib.parse.quote_plus(query)
    if engine_id == "github":
        url = ("https://api.github.com/search/repositories?q=" + q +
               "&sort=relevance&per_page=" + str(max_results))
        raw, err = fetch_html(url, timeout)
        if raw is None:
            return [], err
        try:
            data = json.loads(raw)
            items = data.get("items", [])
            return [{
                "title": it.get("full_name") or it.get("name", "No title"),
                "url": it.get("html_url", ""),
                "snippet": (it.get("description") or "")[:200],
            } for it in items if it.get("html_url")], None
        except (ValueError, TypeError, AttributeError) as e:
            return [], f"GitHub API 响应解析失败: {e}"

    if engine_id == "stackoverflow":
        url = ("https://api.stackexchange.com/2.3/search/advanced?order=desc"
               "&sort=relevance&q=" + q + "&site=stackoverflow&pagesize=" + str(max_results))
        raw, err = fetch_html(url, timeout)
        if raw is None:
            return [], err
        try:
            data = json.loads(raw)
            return [{
                "title": it.get("title", "No title"),
                "url": it.get("link", ""),
                "snippet": "",
            } for it in data.get("items", []) if it.get("link")], None
        except (ValueError, TypeError, AttributeError) as e:
            return [], f"Stack Exchange API 响应解析失败: {e}"

    return [], "该垂直站仅支持链接模式（--links）"


def search_multiple(
    query: str,
    engine_ids: List[str],
    max_results: int = 5,
    timeout: int = 30,
    use_cache: bool = True,
    time_filter: Optional[str] = None,
    region: str = "auto",
    delay: float = 1.0,
    parallel: bool = True,
) -> Dict:
    """并行抓取多个引擎，按 URL 去重并按相关性排序。

    单引擎失败被隔离，不影响其他引擎；并行模式下不再强制 sleep，
    聚合延迟从「各引擎耗时之和」降到「最慢引擎耗时」。
    delay 参数保留给 parallel=False 的串行兼容场景。
    """
    # A site: constraint on a vertical site is best answered by that site's
    # public API rather than by a general engine that ignores the operator.
    intent = parse_query_intent(query)
    auto_verticals = []
    for site, eid in (("github.com", "github"), ("stackoverflow.com", "stackoverflow")):
        if any(site in s for s in intent["sites"]) and eid not in engine_ids:
            auto_verticals.append(eid)
    if auto_verticals:
        engine_ids = list(engine_ids) + auto_verticals

    def _fetch_one(eid: str):
        if eid in VERTICAL_ENGINES:
            items, err = search_vertical(eid, query_without_site_operator(query), max_results, timeout)
            if items:
                return eid, items, None
            return eid, [], f"{err or '无结果'}（已降级为搜索链接）"
        if ENGINES.get(eid, {}).get("extract") is False:
            return eid, [], "计算型入口，仅提供链接"
        res = search(query, engine=eid, max_results=max_results, timeout=timeout,
                     use_cache=use_cache, auto_fallback=False,
                     time_filter=time_filter, region=region)
        if "error" in res:
            return eid, [], res.get("error", "无结果")
        return eid, res.get("results", []), None

    use_parallel = parallel and len(engine_ids) > 1
    if use_parallel:
        with concurrent.futures.ThreadPoolExecutor(
                max_workers=min(len(engine_ids), 4)) as pool:
            futures = [pool.submit(_fetch_one, eid) for eid in engine_ids]
            outcomes = [f.result() for f in futures]
    else:
        outcomes = []
        for i, eid in enumerate(engine_ids):
            outcomes.append(_fetch_one(eid))
            if i < len(engine_ids) - 1:
                time.sleep(max(delay, 0.5))

    per_engine, ok, failed = [], [], []
    for eid, items, err in outcomes:
        if err:
            failed.append({"engine": eid, "reason": err})
        else:
            ok.append(eid)
            per_engine.append((eid, items))

    raw_merged = merge_results(per_engine, max_results, None)
    merged = merge_results(per_engine, max_results, query)
    hint = None
    if raw_merged and not merged:
        hint = T(
            "结果被 site:/filetype:/排除词 全部过滤；可改用 --vertical github、--links，或放宽限定条件。",
            "All results were removed by site:/filetype:/exclude; try --vertical github, --links, or relax the operator.",
            query)
    out = {
        "query": query,
        "mode": "aggregate",
        "engines": engine_ids,
        "engines_ok": ok,
        "engines_failed": failed,
        "parallel": use_parallel,
        "intent": intent,
        "result_count": len(merged),
        "total": len(merged),
        "results": [
            {"rank": i, "title": r["title"], "url": r["url"],
             "engines": r["engines"], "snippet": r.get("snippet", "")}
            for i, r in enumerate(merged, 1)
        ],
        "search_links": build_search_links(engine_ids, query, time_filter, max_results),
        "searched_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    if hint:
        out["hint"] = hint
    # Every engine failed and nothing was returned: this is an engine failure,
    # so surface a top-level error (and therefore exit code 1). As long as at
    # least one result survives, aggregation still exits 0.
    if not ok and not merged:
        out["error"] = T(
            "所有引擎均失败且无结果；请检查网络/代理，或改用 --links 手动打开搜索链接。",
            "All engines failed and returned no results; check network/proxy, or use --links to open search URLs manually.",
            query,
        )
    return out


# ============================================================================
# Output Formatting
# ============================================================================

def format_markdown(results: Dict) -> str:
    q = results.get("query")
    lines = [f"## {T('搜索结果', 'Search Results', q)}: {q or 'Unknown'}", ""]

    if "error" in results:
        lines.append(f"**{T('错误', 'Error', q)}**: {results['error']}")
        if "hint" in results:
            lines.append("")
            lines.append(f"**{T('提示', 'Hint', q)}**: {results['hint']}")
        links = results.get("search_links") or {}
        if links:
            lines.append("")
            lines.append("## " + T(
                "搜索链接（点击查看完整结果）", "Search links (open to see full results)", q))
            for eid, url in links.items():
                lines.append(f"- [{eid}]({url})")
        return "\n".join(lines)

    if results.get("mode") == "aggregate":
        lines.append(
            f"{T('模式', 'Mode', q)}: **aggregate** ｜ "
            f"{T('成功引擎', 'Engines OK', q)}: "
            f"{', '.join(results.get('engines_ok', [])) or T('无', 'none', q)}"
        )
        failed = results.get("engines_failed", [])
        if failed:
            lines.append(T("失败引擎", "Failed engines", q) + ": " + "; ".join(
                f"{x['engine']} ({x.get('reason', 'unknown')})" for x in failed))
    else:
        lines.append(f"{T('引擎', 'Engine', q)}: **{str(results.get('engine', 'Unknown')).upper()}**")
    if results.get("method"):
        lines.append(f"{T('方法', 'Method', q)}: _{results['method']}_")
    if results.get("time_filter"):
        lines.append(f"{T('时间', 'Time', q)}: _{results['time_filter']}_")
    lines.append("")

    for i, item in enumerate(results.get("results", []), 1):
        title = item.get("title") or T("无标题", "No title", q)
        url = item.get("url", "#")
        snippet = item.get("snippet", "")

        lines.append(f"{i}. [{title}]({url})")
        if item.get("engines"):
            lines.append(f"   - {T('来源', 'Sources', q)}: {', '.join(item['engines'])}")
        if snippet:
            snippet_text = snippet[:200] + "..." if len(snippet) > 200 else snippet
            lines.append(f"   > {snippet_text}")
        lines.append("")

    if results.get("cached"):
        lines.append(f"_({T('来自缓存', 'from cache', q)})_")

    links = results.get("search_links") or {}
    if links:
        lines.append("## " + T(
            "搜索链接（点击在浏览器查看完整结果）",
            "Search links (open in browser for full results)", q))
        lines.append(f"| {T('引擎', 'Engine', q)} | {T('链接', 'Link', q)} |")
        lines.append("|---|---|")
        for eid, url in links.items():
            lines.append(f"| {eid} | {url} |")
        lines.append("")

    return "\n".join(lines)


def format_csv(results: Dict) -> str:
    import io
    import csv

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Title", "URL", "Snippet", "Engine", "Sources"])

    for item in results.get("results", []):
        snippet = item.get("snippet", "")
        writer.writerow([
            item.get("title", ""),
            item.get("url", ""),
            snippet[:150] if snippet else "",
            results.get("engine", ""),
            ",".join(item.get("engines", []))
        ])

    return output.getvalue()


def format_simple(results: Dict) -> str:
    """Simple format for quick reading; labels follow EASYSEARCH_LANG."""
    q = results.get("query")
    lines = []
    for i, item in enumerate(results.get("results", []), 1):
        title = item.get("title") or T("无标题", "No title", q)
        url = item.get("url", "#")
        lines.append(f"{i}. {title}")
        lines.append(f"   {url}")
        if item.get("engines"):
            lines.append(f"   {T('来源', 'Sources', q)}: {', '.join(item['engines'])}")
        if item.get("snippet"):
            lines.append(f"   {item['snippet'][:100]}...")
        lines.append("")
    links = results.get("search_links") or {}
    if links:
        lines.append(T("搜索链接", "Search links", q) + ":")
        for eid, url in links.items():
            lines.append(f"  {eid}: {url}")
    return "\n".join(lines)


# ============================================================================
# Interactive Mode
# ============================================================================

def interactive_mode(default_engine: str = "auto", default_format: str = "md"):
    """Run interactive search mode."""
    print("=" * 50)
    print("  Easy Search Interactive Mode")
    print("  Type your query to search, or use commands:")
    print("  :engine <name>  - Change engine")
    print("  :format <fmt>   - Change format (json/md/csv/simple)")
    print("  :check          - Check engine health")
    print("  :help           - Show help")
    print("  :quit / :exit   - Exit")
    print("=" * 50)
    print()

    engine = default_engine
    fmt = default_format

    while True:
        try:
            user_input = input(f"[{engine}]> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        # Handle commands
        if user_input.startswith(":"):
            cmd = user_input.lower()

            if cmd in (":quit", ":exit", ":q"):
                print("Goodbye!")
                break

            elif cmd == ":help":
                print("\nCommands:")
                print("  :engine <name>  - Change search engine")
                print("                    Options: auto, duckduckgo, bing, google, baidu, sogou, so360, brave, yandex")
                print("  :format <fmt>   - Change output format")
                print("                    Options: json, md, csv, simple")
                print("  :check          - Check which engines are available")
                print("  :help           - Show this help")
                print("  :quit           - Exit interactive mode")
                print()

            elif cmd.startswith(":engine "):
                new_engine = user_input[8:].strip()
                if new_engine in list(ENGINES.keys()) + ["auto"]:
                    engine = new_engine
                    print(f"Engine set to: {engine}")
                else:
                    print(f"Unknown engine. Options: auto, {', '.join(ENGINES.keys())}")

            elif cmd.startswith(":format "):
                new_fmt = user_input[8:].strip()
                if new_fmt in ["json", "md", "csv", "simple"]:
                    fmt = new_fmt
                    print(f"Format set to: {fmt}")
                else:
                    print("Unknown format. Options: json, md, csv, simple")

            elif cmd == ":check":
                print("Checking engines...")
                best, health = get_best_available_engine(force_refresh=True)
                for eng, status in sorted(health.items(), key=lambda x: x[1]["response_time"]):
                    status_str = "OK" if status["healthy"] else "FAIL"
                    time_str = f"{status['response_time']:.2f}s"
                    print(f"  {eng:12} {status_str:4}  {time_str:>6}")
                print(f"\nBest engine: {best}")

            else:
                print(f"Unknown command: {cmd}")
                print("Type :help for available commands")

            continue

        # Perform search
        result = search(user_input, engine=engine)

        # Output result
        if fmt == "json":
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif fmt == "md":
            print(format_markdown(result))
        elif fmt == "csv":
            print(format_csv(result))
        else:
            print(format_simple(result))

        print()


# ============================================================================
# CLI
# ============================================================================

def resolve_engine_ids(args):
    """Resolve --engines / --cn / --global / --all / --vertical into an id list."""
    ids = []
    if args.all:
        ids = list(ENGINES.keys())
    elif args.cn:
        ids = [e for e, g in ENGINE_GROUPS.items() if g == "cn"]
    elif getattr(args, "global_", False):
        ids = [e for e, g in ENGINE_GROUPS.items() if g == "global"]
    elif getattr(args, "engines", None):
        ids = [x.strip() for x in args.engines.split(",") if x.strip()]
    if getattr(args, "vertical", None):
        ids += [x.strip() for x in args.vertical.split(",") if x.strip()]
    unknown = [e for e in ids if e not in ENGINES and e not in VERTICAL_ENGINES]
    return ids, unknown


def main():
    parser = argparse.ArgumentParser(
        description=f"Easy web search v{VERSION} - No API key required",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s Python tutorial
  %(prog)s -q "AI news" --engine auto
  %(prog)s "React hooks" --engine duckduckgo --format md
  %(prog)s -q "latest news" --time day
  %(prog)s "RAG 评测" --engines bing-cn,baidu,sogou --format md
  %(prog)s "AI 新闻" --cn --time day --links
  %(prog)s "transformer" --all --vertical github --format md
  %(prog)s --interactive
  %(prog)s --check-engines

Engine Options:
  auto        - Auto-select best available engine (default)
  duckduckgo  - Use DuckDuckGo (preferred, uses library if available)
  bing        - Use Bing
  google      - Use Google
  baidu       - Use Baidu (Chinese content)
  sogou       - Use Sogou (Chinese content)
  so360       - Use 360 Search (Chinese content)
  brave       - Use Brave Search
  yandex      - Use Yandex

Time Filter Options:
  day         - Results from last 24 hours
  week        - Results from last week
  month       - Results from last month
  year        - Results from last year

Output Formats:
  json        - JSON format (default)
  md          - Markdown format
  csv         - CSV format
  simple      - Simple text format
        """
    )

    parser.add_argument("query", nargs="?", help="Search query (can be positional)")
    parser.add_argument("--query", "-q", help="Search query (alternative flag)")
    parser.add_argument("--engine", "-e", default="auto",
                        choices=["auto"] + list(ENGINES.keys()),
                        help="Single engine (default: auto); backward compatible")
    parser.add_argument("--engines", help="Comma-separated engine ids for aggregation, e.g. bing-cn,baidu,sogou")
    parser.add_argument("--cn", action="store_true", help="Aggregate all mainland-direct engines")
    parser.add_argument("--global", dest="global_", action="store_true", help="Aggregate all global engines")
    parser.add_argument("--all", action="store_true", help="Aggregate all 18 engine entries")
    parser.add_argument("--vertical", help="Append vertical sites: github,zhihu,bilibili,scholar,baiduxs,...")
    parser.add_argument("--links", action="store_true",
                        help="Link-only mode: no network request, always output clickable search URLs")
    parser.add_argument("--delay", type=float, default=1.0,
                        help="Delay between engines in serial aggregate mode, seconds (default: 1.0)")
    parser.add_argument("--no-parallel", action="store_true",
                        help="Aggregate engines serially instead of 4-worker parallel (used with --delay)")
    parser.add_argument("--results", "-r", type=int, default=5,
                        help="Number of results (default: 5)")
    parser.add_argument("--format", "-f", default="json",
                        choices=["json", "md", "csv", "simple"],
                        help="Output format (default: json)")
    parser.add_argument("--time", "-t", dest="time_filter",
                        choices=["day", "week", "month", "year"],
                        help="Time filter for results")
    parser.add_argument("--region", default="auto", choices=["auto", "cn", "global"],
                        help="Region hint for engine selection: 'cn' prefers engines reachable from mainland China, "
                             "'auto' uses static priority only (default: auto)")
    parser.add_argument("--timeout", type=int, default=30,
                        help="Request timeout (default: 30)")
    parser.add_argument("--no-cache", action="store_true",
                        help="Disable caching")
    parser.add_argument("--no-fallback", action="store_true",
                        help="Disable automatic engine fallback")
    parser.add_argument("--clear-cache", action="store_true",
                        help="Clear result cache")
    parser.add_argument("--check-engines", action="store_true",
                        help="Check which engines are available")
    parser.add_argument("--diagnose", action="store_true",
                        help="Run network diagnostics")
    parser.add_argument("--interactive", "-i", action="store_true",
                        help="Start interactive mode")
    parser.add_argument("--version", "-v", action="version",
                        version=f"%(prog)s {VERSION}")

    args = parser.parse_args()

    # Handle cache clearing
    if args.clear_cache:
        try:
            import shutil
            if CACHE_DIR.exists():
                shutil.rmtree(CACHE_DIR)
            print(T("缓存已清空。", "Cache cleared."))
        except OSError as e:
            print(T(f"清空缓存失败：{e}", f"Error clearing cache: {e}"))
        return

    # Handle engine health check
    if args.check_engines:
        print(T("正在检查搜索引擎...", "Checking search engines..."))
        print()
        best, health = get_best_available_engine(force_refresh=True, region=args.region)
        for engine, status in sorted(health.items(), key=lambda x: x[1]["response_time"]):
            status_str = "OK" if status["healthy"] else "FAIL"
            time_str = f"{status['response_time']:.2f}s" if status["response_time"] else "N/A"
            method = status.get("method", "unknown")
            print(f"  {engine:12} {status_str:4}  {time_str:>6}  ({method})")
        print()
        print(f"Best engine: {best}") if current_lang() == "en" else print(f"最佳引擎：{best}")
        # Add proxy hint if all engines fail
        healthy_count = sum(1 for s in health.values() if s["healthy"])
        if healthy_count == 0 and not get_proxy_url():
            print()
            print(T("所有引擎均不可用。建议设置代理：", "All engines failed. Consider setting a proxy:"))
            print("  export ALL_PROXY='http://127.0.0.1:7890'")
        return

    # Handle network diagnostics
    if args.diagnose:
        print("=" * 50)
        print("  Easy Search Network Diagnostics")
        print("=" * 50)
        print()

        # Check proxy
        proxy = get_proxy_url()
        print(f"Proxy: {proxy if proxy else 'Not configured'}")
        print()

        # Check dependencies
        print("Dependencies:")
        print(f"  ddgs ({DDGS_PACKAGE or 'not installed'}): {'Installed' if HAS_DDGS else 'Not installed'}")
        print(f"  requests: {'Installed' if HAS_REQUESTS else 'Not installed'}")
        print()

        # Test connectivity
        print("Network connectivity:")
        test_urls = [
            ("Bing", "https://www.bing.com"),
            ("Google", "https://www.google.com"),
            ("DuckDuckGo", "https://duckduckgo.com"),
        ]

        import socket
        socket.setdefaulttimeout(5)

        for name, url in test_urls:
            try:
                if HAS_REQUESTS:
                    resp = requests.get(url, timeout=5, headers={"User-Agent": USER_AGENTS[0]})
                    status = f"OK ({resp.status_code})"
                else:
                    import urllib.request
                    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENTS[0]})
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        status = f"OK ({resp.status})"
            except (OSError, ValueError) as e:
                status = f"FAIL ({str(e)[:30]})"
            print(f"  {name:15} {status}")

        print()

        # Recommendations
        print("Recommendations:")
        if not proxy:
            print("  - No proxy configured. If connectivity fails, try:")
            print("    export ALL_PROXY='http://127.0.0.1:7890'")
        if not HAS_DDGS:
            print("  - Install ddgs (formerly duckduckgo_search) for better stability:")
            print("    pip install ddgs")
        if not HAS_REQUESTS:
            print("  - Install requests for better HTTP handling:")
            print("    pip install requests")

        return

    # Handle interactive mode
    if args.interactive:
        interactive_mode(default_engine=args.engine, default_format=args.format)
        return

    # Get query from positional or flag argument (both use dest "query")
    query = args.query

    # Require query for search
    if not query:
        parser.error("Query is required for search (positional or --query/-q)")
    if args.delay < 0:
        parser.error("--delay must be >= 0")

    engine_ids, unknown = resolve_engine_ids(args)
    if unknown:
        parser.error("未知引擎: " + ", ".join(unknown) + "；用 --help 查看可用引擎")

    if args.links or engine_ids:
        if not engine_ids:
            engine_ids = [args.engine] if args.engine != "auto" else ["bing-cn", "baidu", "sogou"]
        links = build_search_links(engine_ids, query, args.time_filter, args.results)
        if args.links:
            result = {
                "query": query,
                "mode": "links",
                "engines": engine_ids,
                "search_links": links,
                "hint": T("链接模式未发起任何网络请求，点击即可在浏览器查看完整结果。",
                          "Link mode made no network request; open a link in your browser.", query),
            }
        else:
            result = search_multiple(
                query, engine_ids, args.results, args.timeout,
                use_cache=not args.no_cache, time_filter=args.time_filter,
                region=args.region, delay=args.delay,
                parallel=not args.no_parallel,
            )
    else:
        result = search(
            query,
            engine=args.engine,
            max_results=args.results,
            timeout=args.timeout,
            use_cache=not args.no_cache,
            auto_fallback=not args.no_fallback,
            time_filter=args.time_filter,
            region=args.region
        )
        result["search_links"] = build_search_links(
            [result.get("engine", args.engine)], query, args.time_filter, args.results)

    # Output
    if args.format == "md":
        print(format_markdown(result))
    elif args.format == "csv":
        print(format_csv(result))
    elif args.format == "simple":
        print(format_simple(result))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))

    # Exit codes: 0 = results returned, 1 = no results / engine error (2 = usage error, set by argparse)
    sys.exit(1 if "error" in result else 0)


if __name__ == "__main__":
    main()