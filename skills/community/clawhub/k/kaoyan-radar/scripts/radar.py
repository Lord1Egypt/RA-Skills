#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
radar.py — 多源资源搜索 + 三态验链（零第三方依赖，Python 3.8+ 标准库）

设计原则
  1. 一个站点 = SOURCES 里一条注册表记录；加站点只加一条，主流程不动。
  2. 采集与判断分离：脚本只负责拿到结构化候选、归一去重、判活；
     「哪个更相关」交给模型，按 --json 输出喂给它。
  3. 三态判定：ALIVE / DEAD / UNKNOWN。被反爬、验证码、登录墙拦住的
     一律 UNKNOWN，绝不臆断为失效。
  4. 不读、不发任何账号凭证。所有请求都是匿名访问。

常用命令
  python radar.py sources
  python radar.py search "流浪地球" --verify
  python radar.py search "VLC" --cat 1,3 --pan quark,baidu
  python radar.py verify https://pan.quark.cn/s/xxxx https://pan.baidu.com/s/xxxx
  python radar.py probe
"""

from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import html
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

# 最近一次 HTTP 响应的头（小写键）。用于在不改 _http 返回值签名的前提下旁路读取
# Retry-After 等头信息。多线程下是「最后一次写入生效」，只影响退避时长，不影响正确性。
_LAST_HEADERS = {}

VERSION = "0.6.0"
# 缓存结构版本：解析逻辑一改就 bump，避免读到旧结构的缓存
CACHE_SCHEMA = "v4"
DEFAULT_TIMEOUT = 20
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
CACHE_DIR = os.path.join(os.path.expanduser("~"), ".cache", "pan-radar")

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


# ───────────────────────── 站点注册表 ─────────────────────────
# 加站点：复制一条，改 id / name / adapter / endpoints 即可。
# adapter 对应下面 _search_xxx 函数；capabilities.verify 说明能否拿到真实分享直链。

SOURCES = {
    "baoku": {
        "name": "宝库搜索（好搜新 API）",
        "adapter": "baoku",
        "endpoints": ["https://api.baoku.us.ci"],
        "site": "https://baoku.us.ci",
        "api_path": "/api/search",
        "health_path": "/health",
        "note": "官方 REST 接口；with_links=1 直接带 links[]；支持分类/平台过滤；匿名 60 次/分钟",
        "capabilities": {"direct_link": True, "category": True},
        "priority": 1,                 # ⭐ 主力源：直链齐、分类全、限流明确
        "enabled": True,
    },
    "pansou": {
        "name": "PanSou 公共镜像",
        "adapter": "pansou",
        "endpoints": [
            "https://so.qlf.net.cn",       # 实测：影音/夸克/磁力 召回最好的镜像
            "https://pan.andwitcom.com",   # 备援（2026-12 实测常见空结果）
        ],
        "note": "多镜像竞速；POST /api/search；覆盖夸克/UC/磁力等；so.252035.xyz 已 502 剔除",
        "capabilities": {"direct_link": True, "category": False},
        "priority": 2,                 # 第二：影音/磁力召回强，兜底宝库没有的资源
        "enabled": True,
    },
    "haosou": {
        "name": "好搜资源站（旧分片接口）",
        "adapter": "haosou",
        "endpoints": ["https://haosou.us.ci"],
        "index_path": "/index-posts.json",
        "post_path": "/p/{pid}",       # 实测：只认数字 id，/p/{slug}.html 会 308 回 /p/{id}
        "note": "全站索引 + 详情页取直链；只在标题匹配；详情页 /p/{id} 含网盘外链",
        "capabilities": {"direct_link": True, "category": True},
        "priority": 9,
        "enabled": False,              # 与 baoku 同源数据，默认停用避免重复；--source haosou 可单开
    },
}

# 来源优先级在打分里的加权（数值来自 SOURCES.priority；越小越优先）
# 宝库两个场景都给正分：它直链齐、有分类、有版本号，条目普遍比聚合镜像干净。
# 曾经影音场景给宝库 0、PanSou 12（理由是「宝库影视只有 40 余条」），
# 2026-12-09 实测该分类已有 556 条，且 PanSou 在影音上大量是磁力，理由已不成立。
# ⚠ 这份加分**只在标题确实命中查询词时才生效**（见 _score 里的 hit_kws 判断）：
#   否则一条仅因同分类被带回来的宝库杂鱼，会借着这 15 分反超别家的精确命中结果。
# ⚠ 同一份资源被两源同时命中时，主记录固定取宝库（见 _merge 里的 priority 比较）。
SRC_BONUS = {"media": {1: 15, 2: 0}, "other": {1: 15, 2: 0}}


# ───────────────────────── 意图识别：搜的是什么 ─────────────────────────
#
# 这个技能用得最多的是「一份内容有多个版本」的检索，但影音和软件的"好结果"标准完全不同：
#   · 影音看 清晰度 / 语言 / 字幕 / 集数齐不齐 / 是否完结
#   · 软件看 版本号 / 渠道 / 是否官方发布 / 平台与位数
# 所以先用关键词把 kind 判出来，源加权、默认偏好词、分类降权都跟着变。
# 判不出来时默认按影音处理（这是本技能的主用途），但不切换源顺序——宁可两边都搜。

KIND_WORDS = {
    "影音": [
        "电影", "剧", "电视剧", "番剧", "动漫", "动画", "纪录片", "综艺", "美剧", "英剧",
        "日剧", "韩剧", "港剧", "国漫", "剧场版", "ova", "ova", "上映", "票房", "导演",
        "主演", " BluRay".strip().lower(), "remux", "web-dl", "webdl", "hdtv", "hevc",
        "hdr", "杜比", "dolby", "中字", "国语", "粤语", "双语", "内封", "内嵌", "字幕",
        "4k", "2160p", "1080p", "720p", "蓝光", "原盘", "全集", "完结", "更新至",
    ],
    "游戏": ["游戏", "整合包", "汉化", "steam", "switch", "ps4", "ps5", "xbox", "模拟器",
           "单机", "联机", "mod整合"],
    "电子书": ["电子书", "epub", "mobi", "azw3", "pdf", "txt", "全集", "册", "小说",
             "著作", "套装", "出版", "kindle", "扫描版"],
    "音乐": ["无损", "flac", "ape", "wav", "专辑", "歌曲", "ost", "原声", "hires"],
    "课程": ["课程", "教程", "网课", "培训", "讲义", "资料", "题库", "考研", "公开课"],
    "软件": ["软件", "客户端", "安装包", "便携版", "免安装", "官方版", "正版",
           "安卓", "apk", "exe", "ios", "ipa", "mac", "win", "linux", "插件", "扩展",
           "开源", "open source", "github", "release",
           # 常见工具名单独列：用户搜「VLC」「7-Zip」要的是安装包，
           # 不列就会被兜底判成影音、然后被作品分组，表格结构全错。
           "vlc", "obs", "gimp", "libreoffice", "7-zip", "7zip", "firefox", "chrome",
           "python", "vscode", "wps", "office", "adobe", "photoshop",
           "浏览器", "播放器", "输入法", "驱动", "windows",
           "电脑版", "电视版", "手机版"],
}

# 影音场景下，宝库这些分类基本是噪声（搜作品名返回一堆安卓 App）
MEDIA_BAD_CATS = {"安卓软件", "安卓游戏", "电脑软件", "电脑游戏", "影音软件", "TV软件", "电视直播"}

# 影音场景下「原著/电子书/有声书」不是用户要的片子：搜某部作品时
# 「同名作品套装全册」「增补修订版」会混进前几组。降权而不剔除——
# 用户有时确实想顺手找原著。
MEDIA_BOOK_NOISE = re.compile(
    r"(套装|全册|\d{1,3}\s*册|部曲|增补|修订版|epub|mobi|azw3|电子书|原著小说|有声书|有声剧|演播|广播剧)", re.I)

# 影音质量词：用户没说也要让"4K / 中字 / 完结"这些排前面一点，但权重压得很低，
# 只做同档内的微调，绝不盖过用户自己提的限定
MEDIA_AUTO_PREFER = ["4k", "2160p", "1080p", "中字", "国语", "内嵌", "内封", "hevc",
                     "hdr", "杜比", "完结", "全", "bluray", "remux"]

# 影音的强格式特征：集数、季数、分辨率、季集号
_MEDIA_STRONG = re.compile(
    r"(全\s*\d{1,4}\s*[集话期]|第\s*[一二三四五六七八九十\d]{1,3}\s*[季部]|更新至\s*\d|"
    r"\d{3,4}\s*p(?!\w)|s\d{1,2}\s*e\d{1,2}|\d{4}\s*年)")


def _classify_kind(kws, prefs=()):
    """判断用户要的是影音 / 软件 / 游戏 / 电子书 / 音乐 / 课程。

    返回 (kind, confident)：confident=False 表示只是按默认值兜底（影音），
    这时不切换源顺序，两边都搜。
    """
    text = (" ".join(kws) + " " + " ".join(prefs)).lower()
    score = {}
    for kind, words in KIND_WORDS.items():
        hit = [w for w in words if w and w in text]
        if hit:
            score[kind] = len(hit)
    # 影音的强特征常常是格式而不是词："全30集""第2季""2160P""S01E03"
    if _MEDIA_STRONG.search(text):
        score["影音"] = score.get("影音", 0) + 2
    if not score:
        return "影音", False
    # 有明确的软件/游戏/电子书特征时优先信它——"某个商业软件的安装包" 不该被判成影音
    for hard in ("软件", "游戏", "电子书", "课程", "音乐"):
        if score.get(hard, 0) >= 1 and score.get(hard, 0) >= score.get("影音", 0):
            return hard, True
    if score.get("影音", 0) >= 1:
        return "影音", True
    best = max(score, key=lambda k: score[k])
    return best, True


# ───────────────────────── 记忆：用户只要哪些盘 ─────────────────────────
#
# 放在用户目录而不是技能目录：技能同步时会 rm -rf 重拷，记忆不能被冲掉。

PREFS_PATH = os.path.join(os.path.expanduser("~"), ".pan-radar", "prefs.json")


def load_prefs():
    try:
        with open(PREFS_PATH, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            d.setdefault("pan_only", [])
            d.setdefault("pan_exclude", [])
            d.setdefault("sources", [])
            return d
    except Exception:
        pass
    return {"pan_only": [], "pan_exclude": [], "sources": []}


def save_prefs(d):
    try:
        os.makedirs(os.path.dirname(PREFS_PATH), exist_ok=True)
        with open(PREFS_PATH, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        return True
    except Exception:
        return False


def _pan_set(raw):
    """把 "quark,baidu 阿里" 这类输入归一成 {quark, baidu, aliyun}。"""
    out = set()
    for x in re.split(r"[,，\s/、]+", str(raw or "")):
        x = x.strip()
        if not x:
            continue
        p = _pan(x)
        if p and p != "other":
            out.add(p)
        elif p == "other":
            out.add("other")
    return out


def _src_rank(rec):
    """一条记录命中的来源里最高优先级（数字最小者）。"""
    prios = [SOURCES[s]["priority"] for s in rec.get("sources") or [] if s in SOURCES]
    return min(prios) if prios else 99


# ───────────────────────── 本地查询缓存 ─────────────────────────
#
# PanSou 自己是 CACHE_TTL=60 分钟，我们以前每搜一次就全量重打一遍，纯属浪费。
# 只缓存「采集结果」，不缓存验链结论——链接活不活必须现查。

def _cache_file(key):
    h = hashlib.sha1(key.encode("utf-8")).hexdigest()[:20]
    return os.path.join(CACHE_DIR, "q_" + h + ".json")


def cache_get(key, ttl):
    if ttl <= 0:
        return None
    p = _cache_file(key)
    try:
        if time.time() - os.path.getmtime(p) > ttl:
            return None
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def cache_set(key, data):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        p = _cache_file(key)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, p)
    except Exception:
        pass


def cache_clear():
    n = 0
    try:
        for name in os.listdir(CACHE_DIR):
            if name.startswith("q_") and name.endswith(".json"):
                os.remove(os.path.join(CACHE_DIR, name))
                n += 1
    except Exception:
        pass
    return n


# 分类编号（好搜）1-9，0 为未分类
CATEGORY_LABEL = {
    1: "安卓软件", 2: "安卓游戏", 3: "电脑软件", 4: "电脑游戏", 5: "影音软件",
    6: "TV软件", 7: "TV影视", 8: "电视直播", 9: "其他", 0: "未分类",
}

PAN_LABEL = {
    "quark": "夸克", "baidu": "百度", "aliyun": "阿里", "uc": "UC", "115": "115",
    "xunlei": "迅雷", "tianyi": "天翼", "mobile": "移动", "123": "123",
    "pikpak": "PikPak", "magnet": "磁力", "ed2k": "电驴", "guangya": "光雅",
    "direct": "直链", "google_play": "Play商店", "other": "其他",
}

# 网盘可用性排序（仅供默认排序参考，最终相关性由模型判断）
PAN_RANK = {
    "quark": 9, "aliyun": 8, "115": 7, "baidu": 6, "tianyi": 5,
    "mobile": 4, "123": 3, "uc": 2, "xunlei": 1, "magnet": 0, "ed2k": 0,
}

# 网盘别名归一（不同源叫法不一）
PAN_ALIAS = {
    "quark": "quark", "夸克": "quark",
    "baidu": "baidu", "百度": "baidu",
    "aliyun": "aliyun", "ali": "aliyun", "阿里": "aliyun", "alipan": "aliyun",
    "uc": "uc", "115": "115", "xunlei": "xunlei", "迅雷": "xunlei",
    "tianyi": "tianyi", "189": "tianyi", "天翼": "tianyi",
    "mobile": "mobile", "139": "mobile", "移动": "mobile",
    "123": "123", "pikpak": "pikpak",
    "magnet": "magnet", "ed2k": "ed2k", "guangya": "guangya",
    "direct": "direct", "直链": "direct", "官链": "direct",
    "google_play": "google_play", "play": "google_play",
}


# ───────────────────────── HTTP 基础 ─────────────────────────

def _http(url, method="GET", payload=None, timeout=DEFAULT_TIMEOUT, headers=None):
    """返回 (status, text)；4xx/5xx 不抛异常，交给调用方判定。"""
    h = {"User-Agent": UA, "Accept": "*/*", "Accept-Encoding": "gzip"}
    if headers:
        h.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)

    def _read(resp):
        global _LAST_HEADERS
        try:
            _LAST_HEADERS = {k.lower(): v for k, v in resp.headers.items()}
        except Exception:
            _LAST_HEADERS = {}
        raw = resp.read()
        if (resp.headers.get("Content-Encoding") or "").lower() == "gzip":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        return raw.decode("utf-8", "replace")

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, _read(resp)
    except urllib.error.HTTPError as e:
        try:
            return e.code, _read(e)
        except Exception:
            return e.code, ""
    except Exception as e:
        raise RuntimeError(f"{type(e).__name__}: {e}")


def _json(text):
    return json.loads(text)


def _hit(haystack, kw):
    """关键词命中判定：先按整串匹配，再退化为「所有切词都出现」（不分先后）。

    多词查询（"Photoshop 2024" / "流浪地球 4K"）如果只认整串，标题里稍微多个
    空格或换个语序就会被全判掉——宝库因此曾对这类查询恒返 0 条。
    """
    h = str(haystack or "").lower()
    k = str(kw or "").strip().lower()
    if not k:
        return True
    if k in h:
        return True
    toks = [t for t in re.split(r"[\s/|,，、+·]+", k) if t]
    return len(toks) > 1 and all(t in h for t in toks)


def _pan(value):
    key = str(value or "").strip().lower()
    return PAN_ALIAS.get(key, key)


def _guess_platform(title):
    """从标题猜适用平台：用户说"装在电视上"，结果却给个 .ipa 就是错付。

    只认"安装包/版本"语境，避免误伤片名（曾把电影《苹果》标成 iOS）。
    """
    t = str(title or "").lower()
    if ".ipa" in t or "ios版" in t or "ios端" in t or "苹果版" in t or "苹果端" in t:
        return "iOS"
    if ".apk" in t or "apk" in t or "安卓版" in t or "安卓端" in t or "android版" in t:
        return "安卓"
    if any(k in t for k in ("windows", "win版", "pc版", ".exe", "mac版")):
        return "电脑"
    # 只认明确的终端说法："电视剧""电视台"不是平台标签（曾把「某书名(书 演播有声书 电视剧)」标成 TV 版）
    if any(k in t for k in ("tv版", "tv端", "tv客户端", "电视端", "电视盒子", "大屏版", "云视听")):
        return "TV"
    return ""


_TITLE_JUNK = re.compile(
    r"(点击链接保存|复制本段内容|无需下载极速|打开[「“\"][^」”\"]{0,12}[」”\"]\s*(?:APP|App|app)"
    r"|更多(?:精品|优质)?资源|持续更新中|公众号[：:]?\s*\S{2,12})")

# 源站爱往标题里塞的营销话，删掉不影响用户判断
_TITLE_NOISE = re.compile(
    r"(资源分享|资源下载|免费分享|免费下载|整理打包|打包下载|高清资源|网盘资源|"
    r"请勿商用|仅供学习|如有侵权[^。]*。?|建议收藏|一键三连|求三连|"
    r"\s*[-—·|｜]?\s*(?:资源|分享|下载)\s*$)")

# emoji / 变体选择符 / 零宽字符 / 私用区
_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200b-\u200f\u2060-\u2064\ufeff]")
# 方块、几何、制表符（◀ ▉ ─ ◆）——源站装饰用，看着就乱
_BLOCK = re.compile("[\u2500-\u25FF\u2B1B-\u2B1F]")


def _clean_title(t):
    """砍掉源站塞进标题的模板话（"点击链接保存，或者复制本段内容，打开「阿里云盘」APP…"）。

    只做"从模板词处截断"，不删中段，避免误伤真正的版本信息。
    注意：`_tidy_title` 必须在原串上先做符号清理，否则模板词前的 emoji 会顶进来。
    """
    t = str(t or "").strip()
    m = _TITLE_JUNK.search(t)
    if m and m.start() > 2:
        t = t[: m.start()].rstrip(" ，,。、-—|~")
    return t or str(t)


def _tidy_title(t):
    """把源站标题洗成人能一眼看懂的干净标题。

    做的是**纯机械清洗**：去 emoji / 方块符号 / 零宽字符、去掉营销话、
    统一分隔符、中英文之间补空格、折叠重复。不改写语义、不增删事实，
    所以洗出来的一定还是原文的信息子集。
    """
    raw = str(t or "")
    t = _EMOJI.sub("", raw)
    t = _BLOCK.sub(" ", t)
    t = _clean_title(t)
    t = _TITLE_NOISE.sub("", t)
    # 源站抓取时残留的单字母/数字前缀（"L 某书名…"、"Q 某长剧"），后面紧跟中文才删
    t = re.sub(r"^[A-Za-z0-9]{1,2}\s+(?=[\u4e00-\u9fff《（(【])", "", t)
    t = t.replace("\u3000", " ").replace("\xa0", " ")
    # 分隔符统一成 " · "：竖线、破折号、多个连字符、夹在中文里的下划线
    t = re.sub(r"\s*[|｜]+\s*", " · ", t)
    t = re.sub(r"\s+[-–—]{1,4}\s+", " · ", t)
    t = re.sub(r"\s*[·]\s*[-–—_]{1,4}\s*", " · ", t)
    t = re.sub(r"[-–—_]{2,}", " ", t)
    t = re.sub(r"(?<=[\u4e00-\u9fff）)])\s*_+\s*", " ", t)
    t = re.sub(r"\s*_+\s*(?=[\u4e00-\u9fff（(])", " ", t)
    t = re.sub(r"[·]+", "·", t)
    t = re.sub(r"·\s*·", "·", t)
    t = re.sub(r"^[\s·]+|[\s·]+$", "", t)
    # 括号内不留多余空白与前缀标点
    t = re.sub(r"([（(【\[])\s*[·,，、:：]\s*", r"\1", t)
    t = re.sub(r"[（(【\[]\s+", "（", t)
    t = re.sub(r"\s+[）)】\]]", "）", t)
    # 中文与英文单词之间补一个空格（"TV客户端" → "TV 客户端"）。
    # 单字母不拆：「B站」「T恤」「Q Q」拆开反而更乱；数字也不动（"套装23册" 不该变成 "套装 23 册"）
    t = re.sub(r"([\u4e00-\u9fff])([A-Za-z]{2,})", r"\1 \2", t)
    t = re.sub(r"([A-Za-z]{2,})([\u4e00-\u9fff])", r"\1 \2", t)
    # 完全重复的相邻词只留一个
    t = re.sub(r"([\u4e00-\u9fff]{2,8})\s*[·、,，]\s*\1(?=$|[^）)】\]])", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" ·-—_,，。、~")
    return t or raw.strip()


def _record(title, pan, url, **extra):
    rec = {"title": _tidy_title(title), "pan": _pan(pan), "url": str(url or "").strip()}
    plat = _guess_platform(rec["title"])
    if plat:
        rec["platform_hint"] = plat
    rec.update({k: v for k, v in extra.items() if v not in (None, "", [])})
    return rec


def _rec_text(rec):
    """一条记录用来做关键词匹配的全部文字。

    标题可能已被 work_title 替换成规格描述，作品名落在 msg_title 上，
    所以两处都要看，否则一条正确的资源会被判成「不相关」。
    """
    return f"{rec.get('title','')} {rec.get('msg_title','')} {rec.get('note','')}"


# ───────────────────────── 规格结构化 ─────────────────────────
#
# 用户不该靠读一条 80 字的长标题来判断「这是 4K 还是 1080P、有没有中字、全几集」。
# 这里把标题压成几个可枚举的标签，表格里一眼能比。

_CN_NUM = {"一": "1", "二": "2", "三": "3", "四": "4", "五": "5",
           "六": "6", "七": "7", "八": "8", "九": "9", "十": "10"}

_RE_RES = re.compile(r"(?<![a-z0-9])(2160p|1080p|720p|480p|8k|4k)(?![a-z0-9])", re.I)
_RE_SEASON = re.compile(r"第\s*([一二三四五六七八九十]|\d{1,3})\s*[季部]")
_RE_SEASON_EN = re.compile(r"(?<![a-z])(?:s|season\s*)(\d{1,2})(?![0-9])", re.I)
_RE_EPS = re.compile(r"(?:全\s*(\d{1,4})\s*[集话期]|(\d{1,4})\s*[集话]\s*全|更新至\s*(\d{1,4}))")
_RE_SUB = re.compile(r"(中英双字|中英字幕|中文硬字|中文字幕|简繁字幕|中字|简体|繁体|无字幕|生肉)")
_RE_AUDIO = re.compile(r"(国语|普通话|沪语|粤语|英语|日语|韩语|原声|多音轨|国英双语)")
_RE_CODEC = re.compile(r"(h\.?265|hevc|x265|h\.?264|x264|av1)(?![a-z0-9])", re.I)
_RE_PACK = re.compile(r"(合集|全集|打包|系列全|全\s*[一二三四五六七八九十\d]\s*季|1\s*-\s*2\s*季)")
_RE_BRACKET_SIZE = re.compile(r"[\[【（(]\s*(\d+(?:\.\d+)?)\s*([GMT]B?)\s*[\]】）)]", re.I)
# 电子书/有声书的「规格」不是清晰度而是册数与格式：搜书名时这一列才有东西可写
_RE_VOL = re.compile(r"(?:全\s*|共\s*)?(\d{1,3})\s*册")
_RE_FMT = re.compile(r"(?<![a-z])(epub|mobi|azw3|azw|pdf|txt|docx|mp3|m4a|flac|mkv|mp4|rmvb)(?![a-z])", re.I)


def _season_of(text, fallback=""):
    """从标题里取季号，统一成 S1 / S2。取不到就返回 fallback。

    季号只认 1–9：源站常把「第1-2季」粘连成「第12季」、把分辨率里的
    S0 当成季号，认大了反而分组更乱。
    """
    t = str(text or "")
    m = _RE_SEASON.search(t)
    if m:
        v = _CN_NUM.get(m.group(1), m.group(1))
        if v.isdigit() and 1 <= int(v) <= 9:
            return "S" + str(int(v))
    m = _RE_SEASON_EN.search(t)
    if m:
        v = int(m.group(1))
        if 1 <= v <= 9:
            return "S" + str(v)
    return fallback


def _extract_specs(rec):
    """把「4K / 全36集 / 中字 / 国语 / 74.8G」抽成结构化标签。

    只从标题里抽取已经写着的东西，一个字都不新增——抽不到就不给这个标签。
    """
    t = str(rec.get("title") or "")
    note = str(rec.get("note") or "")
    text = f"{t} {note}"
    sp = {}

    m = _RE_RES.search(text)
    if m:
        sp["res"] = "4K" if m.group(1).lower() in ("4k", "2160p") else m.group(1).upper()
    m = _RE_EPS.search(text)
    if m:
        n = m.group(1) or m.group(2)
        sp["eps"] = f"全{n}集" if n else f"更新至{m.group(3)}集"
    m = _RE_SUB.search(text)
    if m:
        sp["sub"] = m.group(1)
    m = _RE_AUDIO.search(text)
    if m:
        sp["audio"] = m.group(1)
    m = _RE_CODEC.search(text)
    if m:
        sp["codec"] = m.group(1).upper().replace(".", "")
    m = _RE_PACK.search(text)
    if m:
        sp["pack"] = "合集"
    m = _RE_VOL.search(text)
    if m:
        sp["vol"] = f"{m.group(1)}册"
    fmts = []
    for f in _RE_FMT.findall(text):
        u = f.upper()
        if u not in fmts:
            fmts.append(u)
    if fmts:
        sp["fmt"] = "/".join(fmts[:3])
    if not rec.get("size"):
        m = _RE_BRACKET_SIZE.search(text)
        if m:
            sp["size"] = f"{m.group(1)}{m.group(2).upper()}"
    return sp


def _spec_line(rec):
    """给表格用的一行规格文字，如 `4K · 全36集 · 中字 · 国语 · H265 · 74.8G`。

    抽不到规格时，用「标题去掉作品名后的残余」补（「某作品 (2021)」剩下 2021），
    连残余都没有才写「未标规格」——不要拿作品名重复一遍占着规格列。
    """
    sp = rec.get("specs") or {}
    size = _fmt_size(rec.get("size")) or sp.get("size") or ""
    parts = [sp.get(k) for k in ("res", "eps", "vol", "sub", "audio", "codec", "fmt")]
    parts = [x for x in parts if x]
    if size:
        parts.append(size)
    if sp.get("pack"):
        parts.append(sp["pack"])
    line = " · ".join(dict.fromkeys(parts))
    if line:
        return line
    t = str(rec.get("title") or "")
    wn = _work_name(rec) or ""
    rest = t.replace(wn, "", 1).strip(" ·-—:：（）()[]【】") if wn else t
    # 残渣只有年份或一两个字（「2026」「某作者」）时不要塞进规格列：
    # 用户会以为那是版本信息，其实只是标题没被切干净。
    if len(rest) <= 3 or re.fullmatch(r"(?:19|20)\d{2}", rest):
        return "未标规格"
    return _clip(rest, 40) or "未标规格"


_WORK_STRIP = re.compile(
    r"(全\s*\d{1,4}\s*[集话期]|第\s*[\d一二三四五六七八九十]{1,3}\s*[季部]|"
    # 「更新至14」「更新06」「更06」「更至06」都是同一个意思：进度标记，不是作品名的一部分。
    # 少了这一支，「某剧 更06」会算出独立的作品键，同一部剧被劈成两组、版本数也被拆散。
    r"更\s*新?\s*至?\s*\d{1,4}\s*[集话期]?|"
    r"\d{3,4}\s*[pP]|4K|8K|中字|中英双字|国语|粤语|完结|合集|全集|蓝光|原盘)", re.I)

# 标题开头的站点标签，如「[夸克网盘]」「【高清】」「[迅雷]」——不是作品名，先摘掉再去切
_LEAD_TAG = re.compile(r"^\s*(?:[\[【][^\]】]{1,24}[\]】]\s*)+")
# 作品名尾部的孤立噪音词：「某作品 1-2部+某作品 语言」里的那个「语言」
_TRAIL_NOISE = re.compile(
    r"(?:\s*[·\-+＋]?\s*(?:语言|字幕|音轨|配音|版本|正式版|完整版|未删减|高清|收藏版))+\s*$")


def _work_name(rec):
    """从一条记录里取「作品名」——去掉规格、季号、年份后的主体。

    分组必须按作品名而不是按搜索词分组：搜某部作品时，它本身、续作
    「外传」是三个不同的条目，按主词分组会把它们糊成一组，
    用户点开才发现是衍生剧。

    两个踩过的坑：
    - 「[夸克网盘] 《某作品2》 (2024)」直接按 `[` 切会切出空串，害得《某作品2》
      落回搜索词、被并进第一部里。所以先摘掉开头的站点标签。
    - 书名号《》不是分隔符，是作品名的一部分：「《某作品2》2024 动作 科幻…」
      要取到「某作品2」，不能把《》后面的宣传词一起抓进来。
    """
    for src in (rec.get("msg_title"), rec.get("title")):
        t = _LEAD_TAG.sub("", str(src or "").strip())
        if not t:
            continue
        # 只在括号和 " · " 处切：连字符要留着，否则「某作品 1-2部」会被切成「某作品 1」
        seg = re.split(r"[\[\【（(]|\s+·\s+", t)[0].strip()
        m = re.match(r"《([^》]{1,40})》", seg)
        if m:                                   # 《某作品2》2024 动作… → 某作品2
            seg = m.group(1)
        seg = re.sub(r"[\(（]\s*(?:19|20)\d{2}\s*[\)）]", "", seg)
        seg = _WORK_STRIP.sub("", seg).strip(" ：:·-—,，")
        seg = _TRAIL_NOISE.sub("", seg).strip()
        if len(_norm_title(seg)) >= 2:
            return seg
    return ""


def _digits_norm(s):
    """中文数字归一成阿拉伯数字，只用于分组键：「某作品六部曲」和「某作品6部曲」是同一个东西。"""
    return re.sub(r"[一二三四五六七八九]", lambda m: _CN_NUM.get(m.group(), m.group()), str(s or ""))


def _work_key(rec, kws):
    """归到「同一个作品」的键：作品主体名 + 季。"""
    base = _work_name(rec)
    if not base:
        # 标题里没写作品名（只有「1080P 全36集」这种规格）时，才回落到用户搜的主词
        base = _norm_title(kws[0]) if kws else _norm_title(rec.get("title"))[:10]
    else:
        base = _norm_title(base)
    season = _season_of(rec.get("title"))
    if not season:
        season = _season_of(rec.get("msg_title") or "")
    if not season:                                  # 标题没写季，就用查询词里的季
        for k in kws:
            season = _season_of(k)
            if season:
                break
    # 「某剧2」和「某剧第2季」是同一季的两种写法：尾部数字正好等于季号时把数字去掉，
    # 否则同一季会被劈成两个组、各占一行额度。续作没写季号时不会被合并。
    m = re.search(r"(?<=[^\d])\s*([1-9])$", base)
    if m and season and season == "S" + m.group(1):
        base = base[:m.start()].strip(" ：:·-—")
    return (_digits_norm(base), season or "")


def _mode(values):
    """确定性的众数：次数优先，次数相同取**最早出现**的那个。

    不能写 `max(set(values), key=values.count)`——str 的哈希每次进程启动都重新加盐，
    同票时 set 的遍历顺序会变，同一部片的年份标签会在 2021 / 2024 之间随机跳。
    """
    tally = {}
    for v in values:
        tally[v] = tally.get(v, 0) + 1
    best, best_n = "", -1
    for v in values:                       # 按首次出现顺序走，天然稳定
        if tally[v] > best_n:
            best, best_n = v, tally[v]
    return best


def _work_label(recs, kws, season):
    """作品名 + 季 + 年份，给分组标题用。

    用组内记录的「作品主体名」投票，而不是直接用搜索词——搜某部作品时
    第 2 组可能是它的续作，标题写原名会让用户以为这是同一部。
    """
    names = [n for n in (_work_name(r) for r in recs[:8]) if n]
    label = _mode(names) if names else (kws[0] if kws else "")
    if season and not re.search(r"第\s*[\d一二三四五六七八九十]+\s*[季部]", label):
        label += f" 第{season[1:]}季"
    # 年份取组内众数：同一部片的各份分享标题不一定都写年份，取第一条会随机
    years = [m.group(1) for r in recs
             for m in [re.search(r"(?<!\d)((?:19|20)\d{2})(?!\d)", str(r.get("title") or ""))] if m]
    if years:
        yr = _mode(years)
        if yr not in label:
            label += f"（{yr}）"
    return label or (kws[0] if kws else "")


def _fresh_bonus(rec):
    """新鲜度：最近一周分享的排在前面。竞品的核心排序因子之一。"""
    d = str(rec.get("date") or "")
    try:
        dt = datetime.date.fromisoformat(d)
    except Exception:
        return 0
    age = (datetime.date.today() - dt).days
    if age < 0:
        return 0
    if age <= 7:
        return 9
    if age <= 30:
        return 5
    if age <= 180:
        return 2
    return 0


# ───────────────────────── 适配器：PanSou ─────────────────────────

# PanSou 的 cloud_types 白名单，和我们 _pan() 的输出一致；不在表里的不能下发
PANSOU_CLOUD_TYPES = {"baidu", "aliyun", "quark", "guangya", "tianyi", "uc",
                      "mobile", "115", "pikpak", "xunlei", "123", "magnet", "ed2k"}

_MAX_LINKS_PER_MSG = 200       # 单条消息理论上能带 255 个链接，兜一个上限防爆炸


def _clean_work_title(wt, msg_title):
    """PanSou 的 work_title 往往是「消息标题 - 🔥🔥【剧名】【4K】【全36集】…」。

    它比 note（只有消息标题）信息量大得多——真实规格都在这儿。
    这里把前缀的消息标题切掉，再走同一套机械清洗。
    """
    t = str(wt or "").strip()
    mt = str(msg_title or "").strip()
    if mt and t.startswith(mt):
        t = t[len(mt):]
    t = t.lstrip(" -—–·|｜:：,，")
    t = _tidy_title(t)
    return t or _tidy_title(mt)


def _parse_content_meta(content):
    """从 content 里抠评分/年份/海报/详情页。

    实测只有部分源会写（某部作品 97 条里 3 条有），所以是「有则显示」，
    抽不到就当没有，绝不编。
    """
    c = str(content or "")
    if not c:
        return {}
    out = {}
    m = re.search(r"评分[:：]\s*([\d.]+)", c)
    if m:
        out["rating"] = m.group(1)
    m = re.search(r"年份[:：]\s*((?:19|20)\d{2})", c)
    if m:
        out["year"] = m.group(1)
    m = re.search(r"海报[:：]\s*(https?://\S+)", c)
    if m:
        out["poster"] = m.group(1)
    m = re.search(r"详情页[:：]\s*(https?://\S+)", c)
    if m:
        out["detail_url"] = m.group(1)
    return out


def _pansou_one(base, kw, timeout, cloud_types=None):
    """解析 PanSou 返回。

    用 res=all 而不是 merge：merge 丢掉了 work_title，而 work_title 才是
    「这条链接具体是什么规格」的信息源（note 只重复消息标题）。
    一条消息带很多链接时，它们是同一作品的不同分享，全部收下、交给作品级分组处理。
    """
    payload = {"kw": kw, "res": "all", "src": "all"}
    if cloud_types:
        payload["cloud_types"] = sorted(cloud_types)
    st, txt = _http(base.rstrip("/") + "/api/search", "POST", payload, timeout)
    if st != 200:
        raise RuntimeError(f"HTTP {st}")
    d = _json(txt)
    if d.get("code") not in (0, None):
        raise RuntimeError(str(d.get("message") or f"code={d.get('code')}"))
    data = d.get("data") or d

    out = []
    for msg in data.get("results") or []:
        mt = msg.get("title") or ""
        links = (msg.get("links") or [])[:_MAX_LINKS_PER_MSG]
        if not links:
            continue
        extra = _parse_content_meta(msg.get("content"))
        # 链接自带的 datetime 常常是 0001-01-01（插件没返回分享时间），
        # 这时要能回落到消息时间，不能直接取前 10 位就当日期用完。
        date = _fmt_date(msg.get("datetime"))
        multi = len(links) > 1
        for lk in links:
            url = lk.get("url") or ""
            if not url:
                continue
            ldate = _fmt_date(lk.get("datetime")) or date
            wt = lk.get("work_title") or ""
            title = _clean_work_title(wt, mt) if wt else _tidy_title(mt)
            rec = _record(title, lk.get("type") or _pan_from_url(url), url,
                          pwd=lk.get("password") or "",
                          size=lk.get("size"),
                          date=ldate,
                          note=msg.get("source") or "")
            if wt and mt and _norm_title(title) != _norm_title(mt):
                rec["msg_title"] = _tidy_title(mt)      # 保留作品名，供分组用
            if multi:
                rec["from_bundle"] = True
            rec.update(extra)
            out.append(rec)

    # 兼容只有 merged_by_type 的镜像（没有 work_title，只能拿 note 当标题）
    if not out:
        for pan, items in (data.get("merged_by_type") or {}).items():
            for it in items or []:
                url = it.get("url") or ""
                if not url:
                    continue
                out.append(_record(
                    it.get("note") or it.get("title") or "",
                    pan, url,
                    pwd=it.get("password") or "",
                    size=it.get("size"),
                    files=it.get("file_count"),
                    date=_fmt_date(it.get("datetime")),
                    note=it.get("source") or "",
                ))
    # 再兜一层：扁平 results
    if not out:
        for it in data.get("results") or []:
            url = it.get("url") or ""
            if url:
                out.append(_record(it.get("note") or "", it.get("pan_type") or "", url,
                                   pwd=it.get("password") or "", size=it.get("size")))
    return out, int(data.get("total") or len(out))


def _search_pansou(kw, timeout, cloud_types=None):
    """多镜像竞速，但不是「谁先到用谁」——先到不等于更好。

    实测踩过的坑：备援镜像先返回 19 条（还全没日期），把首选镜像的 119 条
    直接盖掉了，用户拿到的结果少了 6 倍还全是 `—` 日期。
    所以策略是：首选镜像回来就用它；备援先到则先记着，再给首选 2 秒机会，
    两边都到就比「结果条数 + 有日期的条数」，谁信息多要谁。
    """
    bases = list(SOURCES["pansou"]["endpoints"])
    box = queue.Queue()

    def worker(base):
        try:
            recs, _total = _pansou_one(base, kw, timeout, cloud_types)
            box.put((base, recs, None))
        except Exception as e:
            box.put((base, None, e))

    threads = [threading.Thread(target=worker, args=(b,), daemon=True) for b in bases]
    for t in threads:
        t.start()

    errors = []
    primary = bases[0]
    deadline = time.time() + timeout + 2
    grace = None                      # 备援先到时，留给首选镜像的额外等待窗口
    best = None                       # (score, base, recs, hits)

    while True:
        remain = deadline - time.time()
        if grace is not None:
            remain = min(remain, grace - time.time())
        if remain <= 0:
            break
        try:
            base, recs, err = box.get(timeout=remain)
        except queue.Empty:
            break
        if err is not None:
            errors.append(f"{base}: {type(err).__name__}: {err}")
            continue
        hits = sum(1 for r in recs if _hit(_rec_text(r), kw))
        if not hits:
            errors.append(f"{base}: 返回 {len(recs)} 条但无关键词真实命中")
            continue
        score = len(recs) + sum(1 for r in recs if r.get("date"))
        if best is None or score > best[0]:
            best = (score, base, recs, hits)
        if base == primary:
            break                     # 首选镜像到了，不必再等
        if grace is None:
            grace = time.time() + 2.0  # 给首选 2 秒机会
    if best:
        return best[2], {"endpoint": best[1], "hits": best[3], "errors": errors}
    errors.append("等待窗口内无可用结果")
    return [], {"endpoint": None, "hits": 0, "errors": errors}


# ───────────────────────── 适配器：宝库搜索（好搜新 API） ─────────────────────────

# baoku 服务端静态索引硬上限 22 条：page_size > 22 会落回 D1 全表扫描（慢 20 倍、烧额度）
BAOKU_PAGE_SIZE = 22
# 每次查询最多翻几页。1 页 = 1 个请求；实测 2 页拿不到更多可用结果
BAOKU_MAX_PAGES = 1

# 2026-12-10 起 /api/search 退役（返回 ok:false / API_MOVED），检索改走 /v2/search。
# 路径不写死：读 /capabilities.json 的 endpoints.search.path，本地缓存 6 小时，
# 一次 CLI 运行只多一次探测，之后直接读缓存文件。
BAOKU_CAPS_TTL = 6 * 3600
_BAOKU_PATH = None


def _baoku_probe(base, timeout):
    """读 /capabilities.json，返回 {path, static_max, ts}；失败返回 None。"""
    try:
        st, txt = _http(base + "/capabilities.json", timeout=min(timeout, 10))
        if st == 200:
            d = _json(txt)
            ep = ((d.get("endpoints") or {}).get("search") or {})
            path = str(ep.get("path") or "").strip()
            if path.startswith("/"):
                return {"path": path,
                        "static_max": int(ep.get("page_size_static_max") or 0) or None,
                        "ts": time.time()}
    except Exception:
        pass
    return None


def _baoku_search_path(base, timeout, use_cache=True):
    """解析并缓存检索路径；探测失败时退回配置里的旧路径，保证不会因为探测而搜不了。"""
    global _BAOKU_PATH
    if _BAOKU_PATH:
        return _BAOKU_PATH
    cache = os.path.join(CACHE_DIR, "baoku-caps.json")
    if use_cache:
        try:
            d = _json(open(cache, encoding="utf-8").read())
            if time.time() - float(d.get("ts") or 0) < BAOKU_CAPS_TTL \
                    and str(d.get("path") or "").startswith("/"):
                _BAOKU_PATH = d["path"]
                return _BAOKU_PATH
        except Exception:
            pass
    d = _baoku_probe(base, timeout)
    if d:
        _BAOKU_PATH = d["path"]
        try:
            os.makedirs(CACHE_DIR, exist_ok=True)
            with open(cache, "w", encoding="utf-8") as f:
                f.write(json.dumps(d, ensure_ascii=False))
        except Exception:
            pass
    else:
        _BAOKU_PATH = SOURCES["baoku"]["api_path"]
    return _BAOKU_PATH



# ── 静态索引直查（CNB 主源，Worker API 兜底）──
try:
    from baoku_static import Shards as _BShards, search as _static_search
except Exception:  # noqa: BLE001
    _BShards = None
    _static_search = None

def _search_baoku(kw, timeout, cats=None, limit=50, sort="relevance"):
    """宝库检索入口：整串无命中时自动退化为「最长单词」重搜一次，再用原词本地复核。

    实测（2026-12-08）宝库的倒排对多词查询基本无效：
    `q=Photoshop` → total=3，但 `q=Photoshop 2024` / `q=Photoshop2024` / `q=Office 2021` → total=0。
    不退化的话，主力源对「软件名 + 版本号」这类最常见的查询恒返 0。
    """
    out, info = _baoku_fetch(kw, kw, timeout, cats, limit, sort)
    if out:
        return out, info
    toks = [t for t in re.split(r"[\s/|,，、+·]+", kw.strip()) if len(t) >= 2]
    if len(toks) < 2:
        return out, info
    alt = max(toks, key=len)
    recs, info2 = _baoku_fetch(alt, kw, timeout, cats, limit, sort)
    if recs:
        info2.setdefault("errors", []).append(f"宝库整串 0 条，已退化为「{alt}」检索并按原词复核")
        info2["fallback_q"] = alt
        return recs, info2
    return out, info



def _baoku_fetch_static(q, match_kw, cats=None, limit=50):
    """静态索引直查：CNB + Worker 双源竞速，分片并行。

    结果转成与 /api/search 一样的 out/info 结构，下游不用改。
    失败抛异常，由调用方回退到原 API。
    """
    if _BShards is None:
        raise RuntimeError("baoku_static 模块不可用")
    r = _static_search(_BShards(), q, page=1,
                       page_size=min(int(limit or 22), 22),
                       category=(cats or [None])[0] or "")
    out = []
    for it in r.get("items") or []:
        title = it.get("title") or ""
        if match_kw and not _hit(title, match_kw):
            continue
        cat = it.get("category") or ""
        if cats and cat and cat not in cats:
            continue
        cand = []
        for l in it.get("links") or []:
            # 卡片里的 links 是 dict（platform/url/pwd），不是数组
            if isinstance(l, dict):
                plat = _pan(str(l.get("platform") or "")) or _pan_from_url(str(l.get("url") or ""))
                url = str(l.get("url") or "").strip()
                pwd = str(l.get("pwd") or "").strip()
            elif isinstance(l, (list, tuple)) and len(l) >= 2:
                plat = _pan(str(l[0]) or "") or _pan_from_url(str(l[1]) or "")
                url = str(l[1]).strip()
                pwd = str(l[2]).strip() if len(l) > 2 else ""
            else:
                continue
            if not plat:
                continue
            m = re.search(r"[?&](?:pwd|password|passcode)=([A-Za-z0-9]{1,12})", url)
            if m:
                if m.group(1) not in PWD_PLACEHOLDER:
                    pwd = pwd or m.group(1)
                url = _strip_pwd(url)
            cand.append({"pan": plat, "url": url, "pwd": pwd})
        if not cand:
            continue
        cand.sort(key=lambda c: (PAN_RANK.get(c["pan"], 0), 1 if c["pwd"] else 0), reverse=True)
        main = cand[0]
        note = " ".join(x for x in [cat, it.get("size") or "", "/".join((it.get("tags") or [])[:3])] if x)
        out.append(_record(
            title, main["pan"], main["url"], pwd=main["pwd"], cat=cat, note=note,
            date=_fmt_date(it.get("updated_at") or ""),
            size_hint=it.get("size") or "",
            index_id=it.get("id"),
            pans=sorted({c["pan"] for c in cand}, key=lambda p: -PAN_RANK.get(p, 0)),
            alt_urls=[c["url"] for c in cand[1:]],
        ))
    return out, {"endpoint": "cnb-static", "hits": len(out),
                 "total": r.get("total") or 0, "mode": r.get("mode") or "token", "errors": []}


def _baoku_fetch(q, match_kw, timeout, cats=None, limit=50, sort="relevance"):
    """GET {capabilities 里的检索路径}?q=&with_links=1，links[] 里直接给 platform/url/pwd。

    - 中文是 bigram 倒排，「流浪地球」会命中「共生地球」，所以必须本地再按标题过滤。
    - 匿名限流 60 次/分钟；5 分钟结果缓存，不要加随机参数绕过。
    - 端点退役时（API_MOVED / 404）自动重新探测一次再重试，不把整个源判死。
    """
    # 静态优先：CNB 国内 0.14s，Worker API 1-5s；静态失败自动回退 API
    if os.environ.get("BAOKU_STATIC", "1") == "1":
        try:
            return _baoku_fetch_static(q, match_kw, cats, limit)
        except Exception:  # noqa: BLE001
            pass
    global _BAOKU_PATH
    s = SOURCES["baoku"]
    base = s["endpoints"][0]
    out, errors, total = [], [], 0
    page = 1
    rate_attempts = 0
    moved = 0
    path = _baoku_search_path(base, timeout)
    while len(out) < limit and page <= BAOKU_MAX_PAGES:
        params = {"q": q, "page": page, "page_size": BAOKU_PAGE_SIZE, "with_links": 1, "sort": sort}
        if cats:
            params["category"] = cats[0]           # 接口只支持单个分类
        qs = urllib.parse.urlencode(params)
        st, txt = _http(f"{base}{path}?{qs}", timeout=timeout)
        if st == 429:
            if rate_attempts < 2:
                rate_attempts += 1
                try:
                    wait = float((_LAST_HEADERS or {}).get("retry-after") or 2.0)
                except (TypeError, ValueError):
                    wait = 2.0
                time.sleep(min(wait, 5.0))
                continue
            raise RuntimeError("触发限流 429（匿名 60 次/分钟），已重试 2 次仍失败")
        if st == 404 and moved < 1:
            moved += 1
            _BAOKU_PATH = None
            path = _baoku_search_path(base, timeout, use_cache=False)
            continue
        if st != 200:
            raise RuntimeError(f"HTTP {st}")
        d = _json(txt)
        if not d.get("ok"):
            err = d.get("error") or {}
            if (err.get("code") or "") == "API_MOVED" and moved < 1:
                moved += 1
                _BAOKU_PATH = None
                path = _baoku_search_path(base, timeout, use_cache=False)
                continue
            raise RuntimeError(f"{err.get('code') or 'ERROR'}: {err.get('message') or ''}".strip())
        total = d.get("total") or 0
        items = d.get("items") or []
        if not items:
            break
        for it in items:
            title = it.get("title") or ""
            if match_kw and not _hit(title, match_kw):   # 剔除 bigram 误召回
                continue
            cat = it.get("category") or ""
            if cats and cat and cat not in cats:   # 服务端已过滤时兜底
                continue
            tags = "/".join((it.get("tags") or [])[:3])
            # 一个资源常常同时给了夸克/百度/阿里/UC 四个链接——那是同一份东西的
            # 不同入口，不是四条结果。合成一条，网盘列列出所有可用入口。
            cand = []
            for link in it.get("links") or []:
                url = str(link.get("url") or "").strip()
                if not url:
                    continue
                pan = _pan(link.get("platform") or "") or _pan_from_url(url)
                if not pan:
                    continue
                pwd = str(link.get("pwd") or "").strip()
                # 提取码也可能直接拼在链接上（?pwd=a1b2），占位符口径要和字段一致
                m_url = re.search(r"[?&](?:pwd|password|passcode)=([A-Za-z0-9]{1,12})", url)
                url_pwd = m_url.group(1) if m_url else ""
                if url_pwd in PWD_PLACEHOLDER:
                    url = _strip_pwd(url)
                    url_pwd = ""
                if not pwd:
                    pwd = url_pwd
                if pwd in PWD_PLACEHOLDER:
                    pwd = ""
                    url = _strip_pwd(url)
                cand.append({"pan": pan, "url": url, "pwd": pwd})
            if not cand:
                continue
            # 主链接取「网盘优先级高 + 有提取码」的那个，其余留作备用入口
            cand.sort(key=lambda c: (PAN_RANK.get(c["pan"], 0), 1 if c["pwd"] else 0), reverse=True)
            main = cand[0]
            note = " ".join(x for x in [cat, it.get("size") or "", tags] if x)
            out.append(_record(
                title, main["pan"], main["url"], pwd=main["pwd"], cat=cat, note=note,
                date=_fmt_date(it.get("updated_at") or it.get("created_at")),
                size_hint=it.get("size") or "",
                index_id=it.get("id"),
                site_source=it.get("source") or "",
                site_url=it.get("source_url") or "",
                pans=sorted({c["pan"] for c in cand}, key=lambda p: -PAN_RANK.get(p, 0)),
                alt_urls=[c["url"] for c in cand[1:]],
            ))
        if len(items) < BAOKU_PAGE_SIZE:
            break
        page += 1
    return out, {"endpoint": base, "hits": len(out), "total": total, "errors": errors}


# ───────────────────────── 适配器：好搜 ─────────────────────────

def _haosou_index(timeout, ttl=1800):
    base = SOURCES["haosou"]["endpoints"][0]
    path = os.path.join(CACHE_DIR, "haosou-index.json")
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl:
        try:
            with open(path, encoding="utf-8") as f:
                return _json(f.read()), "cache"
        except Exception:
            pass
    st, txt = _http(base + SOURCES["haosou"]["index_path"], timeout=max(timeout, 40))
    if st != 200:
        raise RuntimeError(f"HTTP {st}")
    data = _json(txt)
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(txt)
    except Exception:
        pass
    return data, "network"


def _search_haosou(kw, timeout, cats=None):
    base = SOURCES["haosou"]["endpoints"][0]
    data, origin = _haosou_index(timeout)
    out = []
    for entry in data or []:
        # 格式：[id, 标题, 分类编号, 路径标识, 日期, 封面, 网盘数组]
        if not isinstance(entry, list) or len(entry) < 7:
            continue
        pid, title, cat, _slug, date, _cover, pans = entry[:7]
        if cats and int(cat or 0) not in cats:
            continue
        if not _hit(title, kw):          # 只在标题中匹配，按站点约定
            continue
        out.append(_record(
            title, (pans or ["unknown"])[0], f"{base}/p/{pid}",
            pans=[_pan(p) for p in (pans or [])],
            cat=CATEGORY_LABEL.get(int(cat or 0), "未分类"),
            date=str(date or ""),
            index_id=pid,
            pending_links=True,          # 直链要抓详情页才有
        ))
    return out, {"endpoint": base, "hits": len(out), "index_origin": origin,
                 "index_size": len(data or []), "errors": []}


# 详情页里可能出现的外链主机 → 网盘代号
PAN_HOST = {
    "pan.quark.cn": "quark", "pan.baidu.com": "baidu", "yun.baidu.com": "baidu",
    "www.aliyundrive.com": "aliyun", "www.alipan.com": "aliyun", "alipan.com": "aliyun",
    "cloud.189.cn": "tianyi", "yun.139.com": "mobile", "caiyun.139.com": "mobile",
    "115.com": "115", "115cdn.com": "115", "anxia.com": "115",
    "pan.xunlei.com": "xunlei", "drive.uc.cn": "uc", "fast.uc.cn": "uc",
    "www.123pan.com": "123", "www.123684.com": "123",
    "mypikpak.com": "pikpak",
}


def _pan_from_url(url):
    host = urllib.parse.urlparse(url).netloc.lower()
    for h, pan in PAN_HOST.items():
        if host == h or host.endswith("." + h):
            return pan
    return ""


def _haosou_links(base, pid, timeout):
    """兜底：抓详情页 HTML，抽网盘直链 + 提取码。返回 [(pan, url, pwd), ...]"""
    st, txt = _http(f"{base}/p/{pid}", timeout=timeout)
    if st != 200:
        raise RuntimeError(f"详情页 HTTP {st}")
    txt = html.unescape(txt)
    # 页面里提取码可能写在正文，也可能直接拼在百度链接的 pwd= 上
    page_pwd = ""
    m = re.search(r"(?:提取码|密码|访问码|提取密码)\s*[:：]?\s*([A-Za-z0-9]{4,8})", txt)
    if m:
        page_pwd = m.group(1)
    out, seen = [], set()
    for url in re.findall(r'href="(https?://[^"\'\s]+)"', txt):
        pan = _pan_from_url(url)
        if not pan:
            continue
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        pwd = (q.get("pwd") or q.get("password") or [""])[0] or page_pwd
        # 百度：share/init?surl=XXX 是短链的等价形式，还原成标准的 /s/1XXX?pwd=
        if pan == "baidu" and "/share/init" in url:
            surl = (q.get("surl") or [""])[0]
            if surl:
                url = f"https://pan.baidu.com/s/1{surl}"
                if pwd:
                    url += f"?pwd={pwd}"
        elif pwd and "pwd=" not in url and pan == "baidu":
            url += ("&" if "?" in url else "?") + f"pwd={pwd}"
        key = (pan, url)
        if key in seen:
            continue
        seen.add(key)
        out.append({"pan": pan, "url": url, "pwd": pwd, "pwd_bad": False})
    return out


# 好搜的正文分片：/posts/{n}.json，n = (id - 100001) // 300
# 一个分片约 870 KB，含该区间内每个帖子的 dl 字段（网盘链接 + 提取码），
# 所以「N 个帖子」通常只需 1 个请求，比逐条抓详情页快得多。
SHARD_ID0 = 100001
SHARD_PER = 300
# 站点把老帖的提取码写成了占位符，见到就当没有，不能原样给用户
PWD_PLACEHOLDER = {"a1b2", "aaaa", "0000"}


def _shard_no(pid):
    try:
        return (int(pid) - SHARD_ID0) // SHARD_PER
    except (TypeError, ValueError):
        return None


def _shard_cache_path(n):
    return os.path.join(CACHE_DIR, f"haosou-posts-{n}.json")


def _haosou_shard(base, n, timeout, ttl=1800):
    path = _shard_cache_path(n)
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < ttl:
        try:
            with open(path, encoding="utf-8") as f:
                return _json(f.read())
        except Exception:
            pass
    st, txt = _http(f"{base}/posts/{n}.json", timeout=max(timeout, 40))
    if st != 200:
        raise RuntimeError(f"分片 {n} HTTP {st}")
    data = _json(txt)
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(txt)
    except Exception:
        pass
    return data


def _strip_pwd(url):
    p = urllib.parse.urlparse(url)
    pairs = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
             if k.lower() not in ("pwd", "password", "passcode")]
    return urllib.parse.urlunparse(p._replace(query=urllib.parse.urlencode(pairs)))


def _links_from_entry(entry):
    """分片里的 dl = [{'p': 网盘, 'u': 链接, 'c': 提取码, 'l': 按钮文案, 'w': 权重}]"""
    out, seen = [], set()
    for e in (entry or {}).get("dl") or []:
        if not isinstance(e, dict):
            continue
        url = str(e.get("u") or "").strip()
        if not url:
            continue
        pan = _pan(e.get("p")) or _pan_from_url(url)
        if not pan:
            continue
        pwd = str(e.get("c") or "").strip()
        pwd_bad = False
        if pwd in PWD_PLACEHOLDER:
            m = re.search(r"提取码\s*[:：]?\s*([A-Za-z0-9]{4,8})", str(e.get("l") or ""))
            pwd = m.group(1) if m else ""
            if not pwd:                       # 链接上带的也是占位码，一并清掉
                url = _strip_pwd(url)
                pwd_bad = True
        key = (pan, url)
        if key in seen:
            continue
        seen.add(key)
        out.append({"pan": pan, "url": url, "pwd": pwd, "pwd_bad": pwd_bad})
    return out


def hydrate_haosou(records, timeout, max_posts=12):
    """把「只有站点页」的好搜记录，换成真实网盘直链。

    优先读 /posts/{n}.json 分片（一请求覆盖 300 条），取不到再退回详情页。
    """
    pending = [r for r in records if r.get("pending_links")][:max_posts]
    if not pending:
        return records, {"posts": 0, "links": 0, "shards": 0, "errors": []}
    base = SOURCES["haosou"]["endpoints"][0]

    # 1) 按分片归组，并发拉分片
    groups = {}
    for r in pending:
        n = _shard_no(r.get("index_id"))
        if n is not None:
            groups.setdefault(n, []).append(r)
    shards, errors, need_page = {}, [], []

    def fetch_shard(n):
        try:
            shards[n] = _haosou_shard(base, n, timeout)
        except Exception as e:
            errors.append(f"分片 {n}: {type(e).__name__}: {e}")

    ts = [threading.Thread(target=fetch_shard, args=(n,), daemon=True) for n in groups]
    for t in ts:
        t.start()
    for t in ts:
        t.join(timeout=max(timeout, 30) * 2)

    got_map = {}
    for n, recs in groups.items():
        sh = shards.get(n) or {}
        for r in recs:
            links = _links_from_entry(sh.get(str(r["index_id"])))
            if links:
                got_map[r["url"]] = links
            else:
                need_page.append(r)

    # 2) 分片里没有的（新帖/结构变动）退回详情页
    if need_page:
        box = {}

        def fetch_page(rec):
            try:
                box[rec["url"]] = (_haosou_links(base, rec["index_id"], timeout), None)
            except Exception as e:
                box[rec["url"]] = (None, f"{type(e).__name__}: {e}")

        ts = [threading.Thread(target=fetch_page, args=(r,), daemon=True) for r in need_page]
        for t in ts:
            t.start()
        for t in ts:
            t.join(timeout=max(timeout, 20) * 2)
        for r in need_page:
            got, err = box.get(r["url"], (None, "详情页抓取超时"))
            if got:
                got_map[r["url"]] = got
            elif err:
                errors.append(f"{r['url']}: {err}")

    # 3) 按原顺序展开
    out, links = [], 0
    for r in records:
        if not r.get("pending_links"):
            out.append(r)
            continue
        got = got_map.get(r["url"])
        if not got:
            r.pop("pending_links", None)
            r["note"] = (r.get("note") or "") + "（未取到网盘直链）"
            out.append(r)
            continue
        for item in got:
            child = dict(r)
            child.pop("pending_links", None)
            child.update({"pan": item["pan"], "url": item["url"],
                          "post_url": r["url"], "pans": [item["pan"]]})
            if item.get("pwd"):
                child["pwd"] = item["pwd"]
            elif item.get("pwd_bad"):
                child["note"] = ((child.get("note") or "") + "站点未给有效提取码").strip()
            out.append(child)
            links += 1
    return out, {"posts": len(pending), "links": links, "shards": len(shards),
                 "errors": errors}


# ───────────────────────── 归一 / 去重 / 排序 ─────────────────────────

def _canonical(rec):
    url = rec.get("url") or ""
    if url.startswith("magnet:"):
        m = re.search(r"btih:([0-9a-fA-F]{32,40})", url)
        return "magnet:" + (m.group(1).lower() if m else url)
    if url.startswith("ed2k:"):
        return url
    p = urllib.parse.urlparse(url)
    host = p.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    path = p.path.rstrip("/")
    sid = re.search(r"/(?:s|t|w/i)/([A-Za-z0-9_-]{6,})", path)
    if sid:
        return f"{host}/s/{sid.group(1)}"
    return f"{host}{path}"


def _merge(records):
    merged = {}
    order = []
    for r in records:
        key = _canonical(r)
        if not key:
            continue
        if key not in merged:
            r["_key"] = key
            r["sources"] = [r["source"]]
            merged[key] = r
            order.append(key)
        else:
            tgt = merged[key]
            # 同一份资源被多个源命中时，主记录（标题/链接/分类）取优先级最高的源，
            # 也就是「完全同版本优先宝库」，而不是谁先返回就用谁（原先是竞速顺序，随机）。
            if SOURCES.get(r["source"], {}).get("priority", 99) < \
                    SOURCES.get(tgt.get("source"), {}).get("priority", 99):
                keep_sources = tgt["sources"]
                keep_pans = tgt.get("pans") or []
                r["_key"] = key
                r["sources"] = keep_sources
                r["pans"] = keep_pans or r.get("pans")
                merged[key] = r
                tgt = r
            if r["source"] not in tgt["sources"]:
                tgt["sources"].append(r["source"])
            for field in ("pwd", "size", "files", "date", "cat", "note"):
                if not tgt.get(field) and r.get(field):
                    tgt[field] = r[field]
            if r.get("pans"):
                tgt["pans"] = sorted(set((tgt.get("pans") or []) + r["pans"]))
    for rec in merged.values():
        # 「来源」列按站点优先级排列：宝库在前，PanSou 其后
        rec["sources"].sort(key=lambda s: SOURCES.get(s, {}).get("priority", 99))
    return [merged[k] for k in order]


def _norm_title(t):
    """标题归一：去空白、去装饰符号、去包裹符号、去开头的单字母前缀。

    用于判「是不是同一个版本」，所以书名号/引号要一并去掉——
    「某书名」和「《某书名》」在用户眼里就是同一条，不该各占一行。
    """
    t = re.sub(r"[\s\u200b\u200c\u200d\ufe0f]+", "", str(t or ""))
    t = re.sub(r"[🅱📺✨🔶◀▉⭐🔥💡🎬🎨📦]+", "", t)
    t = re.sub(r"^[A-Za-z0-9]{1,2}(?=[\u4e00-\u9fff《（(])", "", t)
    t = t.strip("《》〈〉「」『』【】（）()[]{}〖〗\"'“”‘’,，.。·")
    return t.lower()


MAGNET_PANS = {"magnet", "ed2k"}


def _is_magnet_only(rec):
    """这条记录只有磁力/电驴，没有任何网盘分享。"""
    pans = [p for p in (rec.get("pans") or [rec.get("pan")]) if p]
    return bool(pans) and all(p in MAGNET_PANS for p in pans)


def _demagnetize(records):
    """磁力/电驴做兜底：只要有一份真网盘版，就不列磁力版。

    实测反例（2026-12-09 搜「无声的回响」）：PanSou 回来 190 多条磁力，
    种子名天生信息全（全14集/中文字幕/国语/H265 全中），规格分比夸克那条高，
    组内前 3 行全是磁力，能直接转存的夸克被挤到第 4 行。
    用户要的是能一键保存到自己网盘的链接，磁力只是「实在没有网盘」时的备选。

    整批都是磁力时照常给（冷门资源本来就没人转存）。要强制看磁力用 --magnet。
    """
    if not records:
        return records, 0
    if not any(_is_magnet_only(r) for r in records):
        return records, 0
    kept = [r for r in records if not _is_magnet_only(r)]
    if not kept:
        return records, 0
    return kept, len(records) - len(kept)


def _dedupe_same_title(records):
    """同一版本被多个人重复分享（标题一字不差 + 同网盘）时只留一条最好的。

    保守口径：标题必须完全一致才合并，避免把不同清晰度/不同合集误当成重复。
    优先留：存活 > 优先级高的源 > 有提取码的。被合并掉的链接挂在 alt_urls 上备查。
    """
    rank = {"ALIVE": 0, "SKIP": 1, "UNKNOWN": 2, "DEAD": 3}

    def quality(x):
        # 同一条资源被多人重复分享时，稳定地挑同一条：可打开 > 优先级高的源 > 有码 > 日期新
        d = str(x.get("date") or "").replace("-", "")
        return (rank.get(x.get("verdict"), 1),
                SOURCES.get((x.get("sources") or ["?"])[0], {}).get("priority", 99),
                0 if _eff_pwd(x) else 1,
                -int(d) if d.isdigit() else 0)

    reps, order = {}, []
    for r in records:
        key = (_norm_title(r.get("title")), r.get("pan"))
        if not key[0]:
            continue
        if key not in reps:
            reps[key] = r
            order.append(key)
            continue
        cur = reps[key]
        if quality(r) < quality(cur):
            r["alt_urls"] = (cur.get("alt_urls") or []) + [cur["url"]]
            reps[key] = r
        else:
            cur.setdefault("alt_urls", []).append(r["url"])
    return [reps[k] for k in order]


def _date_key(rec):
    """日期排序用：同分时新的排前面。没有日期的算最旧。"""
    d = str(rec.get("date") or "").replace("-", "")
    return int(d) if d.isdigit() and len(d) == 8 else 0


def _exact_rank(rec, kws):
    """标题与查询词的关系：0=就是它，1=以它开头，2=含它，3=不相关。

    排序时先按这个分组，再按分数——用户带上年份搜某部作品时，
    精确匹配的那条必须排在同名的别的作品前面，分数高也不行。
    """
    tn = _norm_title(rec.get("title"))
    if not tn:
        return 3
    bare_tn = tn.strip("《》（）()【】[] ")
    for k in kws:
        kn = _norm_title(k).strip("《》（）()【】[] ")
        if not kn:
            continue
        if bare_tn == kn:
            return 0
        if tn.startswith(kn):
            return 1
    return 2


def _score(rec, kws, prefs=(), kind="other"):
    """相关度打分。kws 是搜索词（同义词列表），prefs 是用户意图里的偏好词。

    偏好词来自模型做过的语义识别（"要 TV 版"→ TV/大屏/安卓），命中就大幅加分，
    让「搜完再按真实意图重排」由脚本确定性地完成，而不是靠模型手工挑。
    kind 决定"谁算好结果"：影音场景 PanSou 权重高于宝库，软件场景反过来。
    """
    if isinstance(kws, str):
        kws = [kws]
    media = kind == "影音"
    s = len(rec.get("sources") or []) * 10
    s += PAN_RANK.get(rec.get("pan"), 0)
    text = _rec_text(rec)
    # 命中越多查询词越切题（名称+年份都中的是真目标，只中年份的是同年的别的东西）
    hit_kws = [k for k in kws if k and _hit(text, k)]
    if hit_kws:
        s += 5 * min(3, len(hit_kws))
    # 来源加分：**只在标题确实命中查询词时才给**。宝库的加分已提到 15，若无条件加，
    # 一条只因同分类被带回来的宝库杂鱼（标题里根本没有片名）会反超别家的精确命中结果。
    if hit_kws:
        s += SRC_BONUS["media" if media else "other"].get(_src_rank(rec), 0)
    # 偏好词：首个命中给足权重，后面的递减——避免一条标题堆满形容词就刷到最前
    hits = [p for p in prefs if p and _hit(text, p)]
    if hits:
        s += 10 + 3 * (len(hits) - 1)
    if media:
        # 清晰度/中字/完结只做同档微调（最多 +6），不盖过用户自己提的限定
        auto = [p for p in MEDIA_AUTO_PREFER if p in text.lower()]
        if auto:
            s += min(6, 3 * len(auto))
        # 规格越全（4K/集数/字幕/音轨）说明这条整理得越清楚，值得往前放
        sp = rec.get("specs") or {}
        s += min(5, sum(1 for k in ("res", "eps", "sub", "audio", "codec", "vol", "fmt") if sp.get(k)))
        # 一个规格都抽不到的（标题只有片名）往后放一点：同组里别人写了 4K/集数，
        # 用户先看到信息全的那条更省事。只降 6 分，不改变它「确实切题」的事实。
        if not sp:
            s -= 6
        # 搜剧名却返回一堆安卓 App —— 宝库的经典噪声，直接压下去
        if rec.get("cat") in MEDIA_BAD_CATS:
            s -= 8
        # 电子书/有声书不是「片」：降权 12 分，让它排到正片后面，但不剔除
        if MEDIA_BOOK_NOISE.search(rec.get("title") or ""):
            s -= 12
        # 新鲜度：影音是「正在更新」的东西，分享日期就是活跃度。
        # 之前只把日期当同分兜底，结果一部前天才有人分享的新剧，排在几个月前的
        # 老纪录片后面（实测：搜「无声」时新剧排第 7）。这里给近期条目小幅加权，
        # 上限 +8，不足以盖过「片名精确命中」，只用来分开同档里的新旧。
        dk = _date_key(rec)
        if dk:
            try:
                age = (datetime.date.today()
                       - datetime.date(dk // 10000, dk // 100 % 100, dk % 100)).days
            except ValueError:
                age = None
            if age is not None and -1 <= age <= 3:
                s += 8
            elif age is not None and age <= 7:
                s += 5
            elif age is not None and age <= 30:
                s += 2
    # 标题就是用户要找的那个东西（而非"含它的某个合集/杂鱼"）→ 排在前面
    tn = _norm_title(rec.get("title"))
    for k in kws:
        kn = _norm_title(k)
        if not kn or not tn:
            continue
        bare = kn.strip("《》（）()【】[] ")
        if tn.strip("《》（）()【】[] ") == bare:
            s += 30                              # 片名就是它，最硬的正相关
            break
        if not tn.startswith(bare):
            # 关键词埋在中间（书名/标题里夹带作品名的那种）在影音搜索里基本是杂鱼
            if media and bare in tn:
                s -= 4
        if tn.startswith(bare):
            s += 16
            break
        if bare in tn[:14]:
            s += 6
            break
    # 影音：标题比名称多出一大截（"XX之我被老板娘包围了"），多半不是正片
    if media and tn:
        for kn in (_norm_title(k) for k in kws if k):
            extra = len(tn) - len(kn)
            if kn and kn in tn and extra >= 4:
                s -= min(10, 2 * extra)
                break
    if len(rec.get("title") or "") > 45:        # 超长标题多是合集/打包，作为主结果价值低
        s -= 5
    if _eff_pwd(rec):
        s += 1
    # 新鲜度：最近一周分享的排前面。日期一直有（实测 415/415 有效），
    # 以前只当同分 tiebreak，太浪费——竞品都把时间当核心排序因子。
    s += _fresh_bonus(rec)
    return s


def _fmt_size(n):
    try:
        n = int(n)
    except Exception:
        return ""
    if n <= 0:
        return ""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024.0
    return ""


def _fmt_date(d):
    """把各源五花八门的日期（2026-12-08T10:00+08:00 / 20261208 / 2026/12/8）规整成 YYYY-MM-DD。

    明显不合理的一律返回空串，宁可显示“—”，也不给用户一个假日期。
    """
    s = str(d or "").strip()
    if not s:
        return ""
    m = re.search(r"(20\d{2})[-/._年](\d{1,2})[-/._月](\d{1,2})", s) or \
        re.search(r"(20\d{2})(\d{2})(\d{2})", s)
    if not m:
        return ""
    try:
        dt = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return ""
    if dt.year < 2000 or dt > datetime.date.today() + datetime.timedelta(days=1):
        return ""
    return dt.strftime("%Y-%m-%d")


# 这几个网盘的分享页支持 `?pwd=` 直接带码打开，拼上去用户点一下就进
_PWD_PARAM_HOSTS = ("pan.baidu.com", "yun.baidu.com", "alipan.com", "aliyundrive.com",
                    "pan.quark.cn", "drive.uc.cn", "115.com", "pan.xunlei.com")


def _embed_pwd(rec):
    """把有效提取码拼进链接本身——表格里就不用再单列一列「提取码」了。"""
    url = str(rec.get("url") or "")
    pwd = _eff_pwd(rec)
    if not url or not pwd:
        return url
    host = (urllib.parse.urlparse(url).hostname or "").lower()
    if not any(host == h or host.endswith("." + h) for h in _PWD_PARAM_HOSTS):
        return url                                  # 磁力/第三方直链没有提取码概念
    if re.search(r"[?&](?:pwd|password|passcode)=", url):
        return url                                  # 链接本来就有码
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}pwd={pwd}"


# ───────────────────────── 三态验链 ─────────────────────────

# 只要服务端（任何平台）回包里的 message 命中这些词，就是「确定失效」而不是「未知」。
# 原则不变：认不出的状况一律 UNKNOWN，绝不见了「异常/繁忙/超时」就臆断为失效。
DEAD_MSG_RE = re.compile(r"已失效|失效了|链接失效|地址已失效|不存在|已被取消|已取消分享|"
                         r"已被删除|已被作者删除|已过期|来晚了|违规|封禁|不可查看")

BAIDU_DEAD = ["链接不存在", "页面不存在", "分享的文件已经被取消", "该链接分享内容已经被取消",
              "你来晚了", "分享已过期", "已取消分享"]
BAIDU_ALIVE = ["请输入提取码", "提取文件", "保存到网盘", "给您分享了", "分享的文件",
               "转存到", "下载到", "有效期"]

RENDER_DEAD = {
    "alipan.com": ["分享不存在", "来晚了", "已被取消", "链接已失效", "违规"],
    "pan.xunlei.com": ["该文件已过期", "来晚了", "分享已取消", "已被作者删除", "分享不存在"],
    "115.com": ["分享已取消", "已过期", "不存在"],
    "cloud.189.cn": ["分享不存在", "已失效", "已取消"],
    "yun.139.com": ["分享不存在", "已失效", "已取消"],
}


def _verify_quark(url, timeout, pwd=""):
    """夸克分享页自用的公开接口：不需要登录，不需要渲染。

    实测状态码（2026-12-09 复校）：
      0     正常
      41006 分享不存在
      41007 提取码错误（链接本身存在）
      41008 需要提取码
      41011 分享地址已失效（HTTP 404，与 41006 是两种不同的失效原因）
      41031 分享者账号被封禁，查看受限
    """
    m = re.search(r"/s/([A-Za-z0-9_-]{6,})", urllib.parse.urlparse(url).path)
    if not m:
        return "UNKNOWN", "URL 里找不到分享 ID"
    api = "https://drive-pc.quark.cn/1/clouddrive/share/sharepage/token?pr=ucpro&fr=pc"
    st, txt = _http(api, "POST", {"pwd_id": m.group(1), "passcode": pwd or ""}, timeout)
    try:
        d = _json(txt)
    except Exception:
        return "UNKNOWN", f"接口返回非 JSON（HTTP {st}）"
    code = d.get("code")
    msg = str(d.get("message") or "")
    if st == 200 and code == 0:
        exp = (d.get("data") or {}).get("expired_at")
        exp_s = ""
        if isinstance(exp, (int, float)) and exp > 0:
            exp_s = time.strftime("%Y-%m-%d", time.localtime(exp / 1000))
        return "ALIVE", (f"有效期至 {exp_s}" if exp_s else "接口返回正常")
    if code == 41006 or "不存在" in msg:
        return "DEAD", "分享不存在（41006）"
    if code == 41011:
        # HTTP 404 + 「分享地址已失效」。和 41006 是两套不同的失效原因，都必须判死，
        # 否则会被当成「未知 code」留在结果里（2026-12-09 用户实测踩到）。
        return "DEAD", "分享地址已失效（41011）"
    if code == 41031:
        return "DEAD", "分享者账号被封禁，链接不可查看（41031）"
    if code == 41007:
        return "ALIVE", "链接存在，但提取码不对"
    if code == 41008:
        return "ALIVE", "链接存在，需提取码"
    # 兜底：服务端已明确说失效的，不管 code 是几都判死；只说「异常/繁忙」的仍留未知。
    if DEAD_MSG_RE.search(msg):
        return "DEAD", f"服务端报失效（code={code} {msg}）"
    return "UNKNOWN", f"code={code} {msg}".strip()


ALI_API = "https://api.aliyundrive.com/adrive/v3/share_link/get_share_by_anonymous"


def _verify_aliyun(url, timeout):
    """阿里云盘匿名分享查询：200 返回分享元信息，4xx 带错误码。"""
    m = re.search(r"/s/([A-Za-z0-9]+)", urllib.parse.urlparse(url).path)
    if not m:
        return "UNKNOWN", "URL 里找不到 share_id"
    st, txt = _http(ALI_API, "POST", {"share_id": m.group(1)}, timeout)
    try:
        d = _json(txt)
    except Exception:
        return "UNKNOWN", f"接口返回非 JSON（HTTP {st}）"
    if st == 200 and d.get("share_name") is not None:
        bits = []
        name = d.get("share_name") or d.get("display_name") or ""
        if name:
            bits.append(f"名称 {name}")
        if d.get("file_count"):
            bits.append(f"{d['file_count']} 个文件")
        if d.get("has_pwd"):
            bits.append("需提取码")
        exp = str(d.get("expiration") or "")
        if len(exp) >= 10:
            bits.append(f"失效时间 {exp[:10]}")
        return "ALIVE", "；".join(bits) or "接口返回正常"
    code = str(d.get("code") or "")
    msg = str(d.get("message") or "")
    if "Cancelled" in code:
        return "DEAD", "作者已取消分享"
    if "NotFound" in code:
        return "DEAD", "分享不存在"
    if "Expired" in code:
        return "DEAD", "分享已过期"
    if DEAD_MSG_RE.search(code + " " + msg):
        return "DEAD", f"服务端报失效（{code} {msg}）".strip()
    return "UNKNOWN", f"{code} {msg}".strip()


def _verify_baidu(url, timeout):
    st, txt = _http(url, timeout=timeout)
    if st == 404:
        return "DEAD", "页面不存在（HTTP 404）"
    if st != 200:
        return "UNKNOWN", f"HTTP {st}"
    m = re.search(r"<title>(.*?)</title>", txt, re.S | re.I)
    title = (m.group(1) if m else "").strip()
    for k in BAIDU_DEAD:
        if k in title or k in txt:
            return "DEAD", f"页面含「{k}」"
    for k in BAIDU_ALIVE:
        if k in txt:
            return "ALIVE", f"页面含「{k}」"
    return "UNKNOWN", "未命中任何判定特征，需人工确认"


def _render_text(url, timeout):
    """可选的 Tier2：装了 Playwright 才渲染，否则返回 None。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(user_agent=UA)
            page.goto(url, timeout=max(timeout, 20) * 1000, wait_until="domcontentloaded")
            page.wait_for_timeout(2500)
            text = page.inner_text("body")
            browser.close()
            return text
    except Exception:
        return None


def _verify_generic(url, timeout):
    host = urllib.parse.urlparse(url).netloc.lower()
    if host.endswith("haosou.us.ci"):
        return "SKIP", "站点页不含直链，无法在线判活"
    text = _render_text(url, timeout)
    if text is None:
        return "UNKNOWN", "该平台需浏览器渲染，当前环境未装 Playwright"
    for domain, kws in RENDER_DEAD.items():
        if host.endswith(domain):
            for k in kws:
                if k in text:
                    return "DEAD", f"渲染页含「{k}」"
            return "ALIVE", "渲染页未见失效特征"
    return "UNKNOWN", "该平台未配置判定特征，需人工确认"


def verify(url, timeout=DEFAULT_TIMEOUT, pwd=""):
    """返回 (verdict, reason)。verdict ∈ ALIVE / DEAD / UNKNOWN / SKIP"""
    url = (url or "").strip()
    if not url:
        return "SKIP", "空链接"
    host = urllib.parse.urlparse(url).netloc.lower()
    if url.startswith("magnet:"):
        return "SKIP", "磁力链不支持在线判活"
    if url.startswith("ed2k:"):
        return "SKIP", "电驴链不支持在线判活"
    try:
        if host.endswith("pan.quark.cn") or host.endswith("quark.cn"):
            return _verify_quark(url, timeout, pwd)
        if host.endswith("pan.baidu.com"):
            return _verify_baidu(url, timeout)
        if host.endswith("alipan.com") or host.endswith("aliyundrive.com"):
            return _verify_aliyun(url, timeout)
        if host.endswith("drive.uc.cn"):
            return "UNKNOWN", "UC 分享页有短信验证墙，无法匿名判活"
        return _verify_generic(url, timeout)
    except Exception as e:
        return "UNKNOWN", f"请求异常：{type(e).__name__}"


def _eff_pwd(rec):
    """记录自带的有效提取码：字段优先，其次链接上的 pwd=。"""
    pwd = str(rec.get("pwd") or "").strip()
    if pwd and pwd not in PWD_PLACEHOLDER:
        return pwd
    m = re.search(r"[?&](?:pwd|password|passcode)=([A-Za-z0-9]{1,12})", rec.get("url") or "")
    if m and m.group(1) not in PWD_PLACEHOLDER:
        return m.group(1)
    return ""


def _mark_needs_pwd(rec):
    """判定「链接活着，但打开时必须要提取码」。质检靠这个标记剔除。"""
    reason = str(rec.get("verdict_reason") or "")
    if any(k in reason for k in ("提取码", "41008")):
        rec["needs_pwd"] = True
        if "错误" in reason or "41007" in reason:
            rec["pwd_wrong"] = True
    return rec


def _verify_order(records, cap, grouping):
    """决定「先验哪些」：影音场景按作品轮流取样，而不是按全局顺序取前 N。

    病根：一条消息能带 164 个链接，全是同一部剧。按顺序取前 40 条验链，
    40 条全花在这一部剧上，其它作品一条都没验、最后按「未验」沉底——
    用户看到的 10 条全是同一部剧的不同分享。
    """
    if not grouping:
        return records[:cap]
    buckets, order = {}, []
    for r in records:
        k = r.get("work") or ("", "")
        if k not in buckets:
            buckets[k] = []
            order.append(k)
        buckets[k].append(r)
    # 第 1 组是用户最可能要的那部作品，先给它一批名额（与展示配额同步：第 1 组 3 行）。
    # 否则组数多于 cap 时每组只轮到第 1 名，第 1 组的第 2、3 名永远验不到，最后按
    # 「没轮到」沉底 —— 实测搜「两京十五日」时，宝库那条干净的「（2026）」正是这样
    # 被挤掉的：它分数最高，却因为组内排第 2 且 200 多个版本里轮不到验链，一条不显示。
    picked, taken = [], {k: 0 for k in order}
    first = order[0] if order else None
    if first:
        n = min(cap, 8, len(buckets[first]))
        picked.extend(buckets[first][:n])
        taken[first] = n
    while len(picked) < cap:
        added = False
        for k in order:
            if len(picked) >= cap:
                break
            idx = taken[k]
            if idx < len(buckets[k]):
                picked.append(buckets[k][idx])
                taken[k] = idx + 1
                added = True
        if not added:
            break
    return picked


def verify_many(records, timeout, limit=None):
    targets = [r for r in records if r.get("url")][:limit] if limit else list(records)
    if not targets:
        return records
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(verify, r["url"], timeout, _eff_pwd(r)): r
                   for r in targets}
        for fut in as_completed(futures):
            rec = futures[fut]
            try:
                verdict, reason = fut.result()
            except Exception as e:
                verdict, reason = "UNKNOWN", f"{type(e).__name__}"
            rec["verdict"] = verdict
            rec["verdict_reason"] = reason
            _mark_needs_pwd(rec)
    return records


# ───────────────────────── 输出 ─────────────────────────

VERDICT_MARK = {"ALIVE": "存活", "DEAD": "失效", "UNKNOWN": "待复核", "SKIP": "不判"}


def _clip(text, n):
    text = re.sub(r"\s+", " ", str(text or "")).strip().replace("|", "／")
    return text if len(text) <= n else text[: n - 1] + "…"


def _group_works(records, kws, cap, prefs=(), kind="影音"):
    """按作品归组并分配展示额度，总数不超过 cap 行。

    关键是**第一组多给几条**：用户搜某部作品，最相关那条下面有 10 个版本，
    只给 1 条就失去了「比版本」的意义；后面那些沾边的作品各给 1 条点到为止。
    """
    buckets, order = {}, []
    for r in records:
        k = r.get("work") or _work_key(r, kws)
        if k not in buckets:
            buckets[k] = []
            order.append(k)
        buckets[k].append(r)

    # 「第1季」与「没写季」是同一部剧。单季剧的分享一半带 S01、一半不带（种子名的
    # Silent.Echoes.S01 就是唯一线索），不合并会变成「192 个版本」+「另 5 个版本」两组，
    # 用户以为有两部、还找不到那 5 条。只在「无季组已存在」时并，多季剧不受影响。
    for k in list(buckets):
        if k[1] == "S1" and (k[0], "") in buckets:
            tgt = (k[0], "")
            for r in buckets.pop(k):
                r["work"] = tgt
                buckets[tgt].append(r)
            if k in order:
                order.remove(k)

    order = order[:cap]

    # 组标题必须在「按规格重排」之前算：年份众数平票时取组内最先出现的那条，
    # 而最先出现那条正是分数最高的那条；先排序再算标签，标签会跟着规格一起跳。
    labels = {k: _work_label(buckets[k], kws, k[1]) for k in order}

    # 组内按**分数**排，不再按「抽得出几个规格」硬排。
    # 原来只按规格数量排，等于把 _score 整条链路（相关性、来源权重、新鲜度）在组内
    # 全部作废：宝库那条「两京十五日（2026）」标题干净、抽不到 4K/集数，反而排在
    # 「4K//，，热映中……」这类堆词标题之后，最后被 quota 挤掉、一条都不显示。
    # 规格分在 _score 里已经有了（抽到最多 +5，抽不到 -6），不需要在这里按数量再强排一次。
    # 组内排序三层：
    #   1. 可打开的优先 —— 验链结论是硬事实，不能因为一条没验到的高分排到前面。
    #   2. 分数按 10 分一档 —— 差 10 分以上说明相关性确实不同，让分数说话；
    #      10 分以内算同档。
    #   3. 同档内「有规格的优先」—— 保留原设计意图（用户要拿这一列比版本），
    #      但只当微调，不再让规格数量一票否决相关性。
    # 之前是「规格数量硬排」，副作用是宝库那条标题干净的记录（抽不到 4K/集数）
    # 直接沉底、被 quota 挤掉一条都不显示；反过来纯按分数排，一条「未标规格」
    # 又会顶到首行。分档是这两者的折中。
    vrank = {"ALIVE": 0, "SKIP": 1, "UNKNOWN": 2, "DEAD": 9}

    def _inkey(r):
        sc = _score(r, kws, prefs, kind)
        return (vrank.get(r.get("verdict"), 3),
                -(sc // 10),
                0 if r.get("specs") else 1,
                -sc,
                -len(r.get("specs") or {}),
                -_date_key(r))

    for k in buckets:
        buckets[k].sort(key=_inkey)

    quota, remaining = {}, cap
    for i, k in enumerate(order):
        if remaining <= 0:
            break
        want = 3 if i == 0 else 1
        quota[k] = min(want, len(buckets[k]), remaining)
        remaining -= quota[k]
    rounds = 0
    while remaining > 0 and rounds < 6:
        for k in order:
            if remaining <= 0:
                break
            if quota.get(k) and quota[k] < min(len(buckets[k]), 5):
                quota[k] += 1
                remaining -= 1
        rounds += 1
    return [(k, buckets[k][:quota[k]], labels[k]) for k in order if quota.get(k)]


def _verdict_mark(r):
    """未验 / 无法判的要标出来，否则用户会默认这些也都验过。"""
    v = r.get("verdict")
    if v == "UNKNOWN":
        return "·未验"
    if v == "SKIP":
        return "·不判"
    return ""


def _headline(records, meta):
    """表头不能一概写「链接均已核验可打开」。

    有 UNKNOWN（迅雷这类要浏览器渲染的平台）时那句话就是假的，用户会以为全都验过。
    2026-12-09 用户就是被这句误导：5 条里 2 条已失效，1 条根本没验。
    """
    if not meta.get("verify"):
        return "未做验链（--no-verify），以下链接没有经过检测"
    live = sum(1 for r in records if r.get("verdict") == "ALIVE")
    unk = sum(1 for r in records if r.get("verdict") in ("UNKNOWN", "SKIP"))
    if not unk:
        return "链接均已核验可打开"
    if live:
        return f"{live} 条已核验可打开，{unk} 条本机无法验活（网盘列标 ·未验），可能已失效"
    return f"{unk} 条均未能验活（标 ·未验），打开前请自行确认"


def render_markdown(records, kw, meta):
    """给人看的最终表。**不出现任何来源/过程信息**：用户只要结果。

    影音场景走「作品级分组」：一个作品一小节，组内只列版本差异；
    其余场景走平铺表。两种都不出现来源名、镜像、限流这些过程信息。
    """
    if meta.get("groups"):
        return _render_grouped(records, kw, meta)

    lines = [f"# 网盘搜索 · {kw}", ""]
    lines.append(f"- 共 **{len(records)}** 条，{_headline(records, meta)}")
    lines += ["", "| # | 标题 | 网盘 | 链接 | 日期 |", "|---|---|---|---|---|"]
    for i, r in enumerate(records, 1):
        pans = r.get("pans") or [r.get("pan") or "?"]
        pan_txt = "/".join(PAN_LABEL.get(p, "其他") if p else "其他" for p in pans[:3])
        if r.get("cat"):
            pan_txt += f"·{r['cat']}"
        elif r.get("platform_hint"):
            pan_txt += f"·{r['platform_hint']}"      # 没有分类时补平台，避免把 .ipa 当安卓给出去
        pan_txt += _verdict_mark(r)
        size = _fmt_size(r.get("size"))
        title = _clip(r.get("title"), 60)            # 软件类关键信息在尾部（版本号/渠道），60 字才够
        if size and size not in title:
            title += f"（{size}）"
        date = _fmt_date(r.get("date")) or "—"
        lines.append(f"| {i} | {title} | {pan_txt} | {r.get('url','')} | {date} |")
    remain = meta.get("remaining") or 0
    if remain:
        lines += ["", f"> 另有 **{remain}** 条同类结果未列出，需要可以继续看。"]
    return _append_debug(lines, meta)


def _render_grouped(records, kw, meta):
    """影音场景：一个作品一节，组内比版本。"""
    gs = meta.get("groups") or []
    lines = [f"# 网盘搜索 · {kw}", ""]
    lines.append(f"- 共 **{len(gs)}** 部作品 · **{len(records)}** 个可用版本，{_headline(records, meta)}")
    idx = 0
    for gi, g in enumerate(gs, 1):
        shown = g.get("shown") or 1
        head = f"### {gi}. {g.get('label') or kw}"
        if g.get("versions", 1) > 1:
            head += f" · {g['versions']} 个版本"
        if g.get("rating"):
            head += f" · ★{g['rating']}"
        lines += ["", head, "", "| 规格 | 网盘 | 链接 | 日期 |", "|---|---|---|---|"]
        for _ in range(shown):
            if idx >= len(records):
                break
            r = records[idx]
            idx += 1
            spec = _spec_line(r) or _clip(r.get("title"), 46)
            pans = r.get("pans") or [r.get("pan") or "?"]
            pan_txt = "/".join(PAN_LABEL.get(p, "其他") if p else "其他" for p in pans[:2])
            if r.get("platform_hint"):
                pan_txt += f"·{r['platform_hint']}"
            pan_txt += _verdict_mark(r)
            date = _fmt_date(r.get("date")) or "—"
            lines.append(f"| {spec} | {pan_txt} | {r.get('url','')} | {date} |")
        floor = g.get("versions", 1) - shown
        if floor > 0:
            lines.append(f"| _另有 {floor} 个版本…_ | | | |")
    remain = meta.get("remaining") or 0
    if remain:
        lines += ["", f"> 另有 **{remain}** 条同类资源未列出，需要可以继续看。"]
    return _append_debug(lines, meta)


def _source_warnings(meta):
    """源故障必须在正常输出里说清楚。

    主力源（宝库，priority 1）报错时它会静默返回 0 条，用户只看到备用源的结果，
    很容易以为是「网上就没有这份资源」或「这工具没搜到」。实测 2026-12-09 宝库
    `/api/search` 全天 500（其他端点正常），症状就是这种静默降级。
    """
    srcs = meta.get("sources") or []
    if not srcs:
        return []
    alive = [m for m in srcs if m.get("hits")]
    out = []
    for m in srcs:
        if m.get("hits"):
            continue
        errs = [e for e in (m.get("errors") or []) if e]
        if not errs:
            continue
        role = "主力源" if SOURCES.get(m.get("id"), {}).get("priority") == 1 else "备用源"
        out.append(f"> ⚠ {role}「{m.get('name')}」本次 0 条：{_clip('；'.join(errs), 80)}")
    if out and alive:
        names = "、".join(m.get("name") or m.get("id") for m in alive)
        out.append(f"> 结果全部来自 {names}，可能漏掉故障源独有的资源；过一会儿重搜可再试。")
    return out


def _append_debug(lines, meta):
    warns = _source_warnings(meta)
    if meta.get("dropped_magnet"):
        warns = warns + [f"> 已隐去 {meta['dropped_magnet']} 条磁力/电驴版"
                         f"（有网盘版时只列网盘，--magnet 可显示）"]
    if not meta.get("debug"):
        if warns:
            lines += [""] + warns
        return "\n".join(lines)
    extra = list(warns)
    if meta.get("dropped_need_pwd"):
        extra.append(f"- 质检：{meta['dropped_need_pwd']} 条链接活着但必须要提取码、站点又没给码，已剔除")
    if meta.get("dropped_dead"):
        extra.append(f"- 质检：{meta['dropped_dead']} 条经验链已失效，未展示")
    if meta.get("kind"):
        extra.append(f"- 意图：{meta['kind']}"
                     + ("（自动判断）" if meta.get("kind_confident") else "（兜底默认，未切换源顺序）"))
    if meta.get("cloud_types"):
        extra.append("- 服务端过滤：" + ",".join(meta["cloud_types"]))
    if meta.get("cache_hits"):
        extra.append(f"- 缓存命中：{meta['cache_hits']} 个来源请求走了本地缓存")
    if meta.get("memory"):
        extra.append("- 记忆生效：" + "；".join(meta["memory"]))
    notes = [n for m in meta.get("sources") or [] for n in m.get("errors") or []]
    if notes:
        extra.append(f"- 采集提示：{_clip('；'.join(notes), 200)}")
    stat = "；".join(f"{m['name']} {m['hits']} 条" for m in meta.get("sources") or [])
    if stat:
        extra.append(f"- 来源明细：{stat}")
    if extra:
        lines += [""] + extra
    return "\n".join(lines)


def cmd_sources(args):
    print(f"网盘搜索 v{VERSION} · 站点健康检查\n")
    ordered = sorted(SOURCES.items(), key=lambda kv: kv[1].get("priority", 99))
    seq = 0
    for sid, s in ordered:
        if not s.get("enabled", True):
            print(f"- {s['name']}（{sid}）：已停用（--source {sid} 可单开）")
            continue
        seq += 1
        base = s["endpoints"][0]
        if s["adapter"] == "baoku":
            probe_url = base + s.get("health_path", "/health")
        elif s["adapter"] == "pansou":
            probe_url = base + "/api/health"
        else:
            probe_url = base + s.get("index_path", "/")
        try:
            t0 = time.time()
            st, txt = _http(probe_url, timeout=args.timeout)
            dt = (time.time() - t0) * 1000
            ok = "正常" if st == 200 else f"HTTP {st}"
            print(f"{seq}. {s['name']}（{sid}）：{ok}　{dt:.0f}ms　{_clip(s['note'], 40)}")
            if s["adapter"] == "pansou":
                for extra in s["endpoints"][1:]:
                    try:
                        st2, _ = _http(extra + "/api/health", timeout=args.timeout)
                        print(f"    └ 镜像 {extra}：{'正常' if st2 == 200 else f'HTTP {st2}'}")
                    except Exception as e:
                        print(f"    └ 镜像 {extra}：不可达（{type(e).__name__}）")
        except Exception as e:
            print(f"{seq}. {s['name']}（{sid}）：不可达（{type(e).__name__}）")


def cmd_prefs(args):
    """查看/修改用户记忆：只搜哪些盘、不搜哪些盘、固定哪几个源。

    这是**跨会话持久化**的（存在 ~/.pan-radar/prefs.json），用户说一次
    "以后只要夸克和阿里"，之后每次搜索都自动生效，不需要再问。
    """
    d = load_prefs()
    changed = []

    if getattr(args, "reset", False):
        d = {"pan_only": [], "pan_exclude": [], "sources": []}
        changed.append("已清空全部记忆")

    if getattr(args, "only", ""):
        if args.only.strip().lower() in ("", "all", "全部", "不限"):
            d["pan_only"] = []
            changed.append("取消「只要」限制")
        else:
            d["pan_only"] = sorted(_pan_set(args.only))
            changed.append("只搜：" + "/".join(d["pan_only"]))
    if getattr(args, "exclude", ""):
        if args.exclude.strip().lower() in ("", "none", "无", "清空"):
            d["pan_exclude"] = []
            changed.append("取消「不搜」限制")
        else:
            d["pan_exclude"] = sorted(_pan_set(args.exclude))
            changed.append("不搜：" + "/".join(d["pan_exclude"]))
    if getattr(args, "sources", ""):
        if args.sources.strip().lower() in ("", "all", "全部"):
            d["sources"] = []
            changed.append("取消固定源")
        else:
            d["sources"] = [x.strip() for x in re.split(r"[,，\s]+", args.sources) if x.strip()]
            changed.append("固定源：" + ",".join(d["sources"]))

    # 同一张盘不能既"只要"又"不搜"，后者赢
    both = set(d.get("pan_only") or []) & set(d.get("pan_exclude") or [])
    if both:
        d["pan_only"] = [p for p in d.get("pan_only") or [] if p not in both]
        changed.append("冲突已按「不搜」处理：" + "/".join(sorted(both)))

    if changed:
        d["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        ok = save_prefs(d)
        if not ok:
            print(f"写入失败：{PREFS_PATH}", file=sys.stderr)
            return 1

    if getattr(args, "json", False):
        print(json.dumps({"path": PREFS_PATH, "changed": changed, **d},
                         ensure_ascii=False, indent=1))
        return 0

    if changed:
        for c in changed:
            print(f"· {c}")
        print()
    only = d.get("pan_only") or []
    excl = d.get("pan_exclude") or []
    srcs = d.get("sources") or []
    print(f"记忆文件：{PREFS_PATH}")
    print(f"· 只搜：{'/'.join(PAN_LABEL.get(p, p) for p in only) if only else '不限'}")
    print(f"· 不搜：{'/'.join(PAN_LABEL.get(p, p) for p in excl) if excl else '无'}")
    print(f"· 固定源：{','.join(srcs) if srcs else '不限'}")
    if d.get("updated_at"):
        print(f"· 更新于：{d['updated_at']}")
    if not any((only, excl, srcs)):
        print("\n（当前没有记忆，搜索会覆盖所有网盘）")
    return 0


def cmd_search(args):
    kws = [k.strip() for k in args.keyword if k and k.strip()]
    if not kws:
        print("请给出关键词", file=sys.stderr)
        return 2
    kw = kws[0]                                   # 主词：用于标题与提示

    # 受限词与词典清理保持同一口径，静默不返回结果
    if re.search(r"破解|修改器|修改版|作弊菜单|激活码|内购破解", kw, re.I):
        print("没有匹配的结果", file=sys.stderr)
        return 0

    limit = args.limit or 10
    cats_n, cat_names = None, []
    if args.cat:
        nums = set()
        for x in re.split(r"[,，\s]+", args.cat):
            x = x.strip()
            if not x:
                continue
            if x.isdigit():
                nums.add(int(x))
            else:
                cat_names.append(x)      # 宝库用中文分类名（安卓软件/游戏/电子书…）
        cats_n = nums or None
    if cats_n and "haosou" not in (args.source or "").split(",") and \
            not SOURCES["haosou"].get("enabled", True):
        print("提示：数字分类（1-9）只对旧好搜接口生效，宝库请用中文分类名（见 `radar.py cats`）",
              file=sys.stderr)
    pans = {_pan(x) for x in re.split(r"[,，\s]+", args.pan)} if args.pan else None
    prefs = [x for x in re.split(r"[,，\s]+", getattr(args, "prefer", "") or "") if x]
    want = {x.strip() for x in args.source.split(",")} if args.source else \
           {sid for sid, s in SOURCES.items() if s.get("enabled", True)}

    # ── 记忆：用户指定过只搜/不搜哪些盘，以后每次自动套用 ──
    mem = load_prefs() if getattr(args, "use_memory", True) else {"pan_only": [], "pan_exclude": [], "sources": []}
    mem_only = set(mem.get("pan_only") or [])
    mem_excl = set(mem.get("pan_exclude") or [])
    mem_note = []
    if not args.pan and mem_only:                 # 命令行显式 --pan 优先于记忆
        pans = set(mem_only)
        mem_note.append("只用 " + "/".join(sorted(mem_only)))
    if mem_excl:
        if pans:
            pans = pans - mem_excl
        else:
            # 没指定只搜哪些盘时，"排除"要在收集后过滤，见下方 exclude_filter
            pass
        mem_note.append("排除 " + "/".join(sorted(mem_excl)))
    if not args.source and mem.get("sources"):
        fixed = {x for x in mem["sources"] if x in SOURCES}
        if fixed:
            want = fixed
            mem_note.append("固定源 " + ",".join(sorted(fixed)))

    # ── 意图：影音 / 软件 / 电子书 / 游戏…，决定源加权与分类降权 ──
    kind, kind_confident = _classify_kind(kws, prefs)
    if getattr(args, "kind", ""):
        kind, kind_confident = args.kind, True

    # ── 服务端网盘过滤：把「只搜夸克」下发成 cloud_types，让服务端先筛 ──
    # 实测某长剧全量 415 条，只留夸克 209 条——省一半流量、少一半解析。
    cloud_types = None
    if pans and pans <= PANSOU_CLOUD_TYPES and pans:
        cloud_types = set(pans)
    ct_key = ",".join(sorted(cloud_types)) if cloud_types else ""

    meta = {"sources": [], "verify": args.verify, "debug": getattr(args, "debug", False),
            "query": kws, "prefer": prefs, "dropped_need_pwd": 0, "dropped_dead": 0,
            "dropped_magnet": 0,
            "kind": kind, "kind_confident": kind_confident, "memory": sorted(set(mem_note)),
            "cloud_types": sorted(cloud_types) if cloud_types else [], "cache_hits": 0}

    cache_ttl = 0 if getattr(args, "refresh", False) else int(getattr(args, "cache_ttl", 1800) or 0)
    collected = []

    def _absorb(sid, s, recs, info):
        for r in recs:
            r["source"] = sid
        collected.extend(recs)
        entry = {"id": sid, "name": s["name"], "hits": len(recs),
                 "errors": (info or {}).get("errors") or []}
        if (info or {}).get("total"):
            entry["upstream_total"] = info["total"]
        meta["sources"].append(entry)

    tasks = {}
    with ThreadPoolExecutor(max_workers=max(2, len(want) * len(kws))) as pool:
        for q in kws:
            for sid in want:
                s = SOURCES.get(sid)
                if not s:
                    print(f"未知站点：{sid}", file=sys.stderr)
                    continue
                ck = f"{CACHE_SCHEMA}|{sid}|{q}|{ct_key}"
                cv = cache_get(ck, cache_ttl) if cache_ttl else None
                if cv is not None:
                    meta["cache_hits"] += 1
                    _absorb(sid, s, cv.get("recs") or [], cv.get("info") or {})
                    continue
                fn = globals()["_search_" + s["adapter"]]
                if s["adapter"] == "haosou":
                    fut = pool.submit(fn, q, args.timeout, cats_n)
                elif s["adapter"] == "baoku":
                    fut = pool.submit(fn, q, args.timeout, cat_names or None, limit)
                elif s["adapter"] == "pansou":
                    fut = pool.submit(fn, q, args.timeout, cloud_types)
                else:
                    fut = pool.submit(fn, q, args.timeout)
                tasks[fut] = (sid, s, q, ck)

        for fut in as_completed(tasks):
            sid, s, q, ck = tasks[fut]
            try:
                recs, info = fut.result()
            except Exception as e:
                meta["sources"].append({"id": sid, "name": s["name"], "hits": 0,
                                        "errors": [f"{type(e).__name__}: {e}"]})
                continue
            # 报错的空结果不缓存：否则源恢复后半小时内还在吐 0 条（宝库 500 那天就是这样）
            if cache_ttl and not (not recs and (info or {}).get("errors")):
                cache_set(ck, {"recs": recs, "info": info})
            _absorb(sid, s, recs, info)

    if pans:
        collected = [r for r in collected
                     if r.get("pan") in pans or (set(r.get("pans") or []) & pans)]
    if mem_excl:                        # 记忆里说"不要百度盘"，那百度链接这条记录就不该出现
        collected = [r for r in collected if r.get("pan") not in mem_excl]
    # 多词查询：第一个词是主词，必须命中；其余词只加分。
    # 否则带年份搜某部作品会把几百条"这一年出的别的东西"全捞进来（实测 164 条杂鱼）。
    if len(kws) > 1:
        collected = [r for r in collected
                     if _hit(_rec_text(r), kws[0])]

    records = _merge(collected)
    # 规格与作品键要在第一次排序之前算好，_score 会用到「规格完整度」
    grouping = (kind == "影音")
    for r in records:
        r["specs"] = _extract_specs(r)
        if grouping:
            r["work"] = _work_key(r, kws)
    records.sort(key=lambda r: (_exact_rank(r, kws), -_score(r, kws, prefs, kind), -_date_key(r)))

    # 先做一次"轻量去重"：同一标题同网盘的重复分享先合掉，
    # 免得把验链配额浪费在重复项上（否则验了 40 条，去重后只剩 8 条有判定的）
    records = _dedupe_same_title(records)

    # 好搜只给站点页：抓详情页把直链补进来（默认开）
    if not getattr(args, "no_links", False):
        cap = getattr(args, "link_posts", 0) or max(limit * 2, 12)
        records, hmeta = hydrate_haosou(records, args.timeout, max_posts=cap)
        meta["hydrate"] = hmeta

    if args.verify:
        cap = args.verify_limit or max(limit * 4, 24)
        # 验链队列按作品轮流取：否则 164 条「某长剧 第一季」会把配额全吃掉，
        # 其它作品一条都验不到，最后按"未验"沉底，用户看到的全是同一个剧。
        verify_many(_verify_order(records, cap, grouping), args.timeout, cap)
        # 质检 1：链接活着、但打开必须要提取码，而站点压根没给码 —— 这种不该出现在结果里
        if not getattr(args, "keep_need_pwd", False):
            kept = []
            for r in records:
                if r.get("needs_pwd") and not _eff_pwd(r):
                    meta["dropped_need_pwd"] += 1
                    continue
                kept.append(r)
            records = kept
        # 质检 2：验出来已经失效的，直接不展示 —— 用户看到的每一条都必须是能打开的
        kept = []
        for r in records:
            if r.get("verdict") == "DEAD":
                meta["dropped_dead"] += 1
                continue
            kept.append(r)
        records = kept

    # 排序：可打开 > 无法判定（磁力/验证墙）> 待复核 > 还没轮到验的，同档内按相关分。
    # 这一步必须在 `if args.verify` 之外：--no-verify 时整块被跳过，记录会保持 merge
    # 顺序（等于随机），组内再按分数排也救不回来。没验的记录 verdict 为空，统一落到
    # rank=3，排序结果退化为「精确匹配 → 相关分 → 新鲜度」，正是要的效果。
    _rank = {"ALIVE": 0, "SKIP": 1, "UNKNOWN": 2, "DEAD": 9}
    records.sort(key=lambda r: (_rank.get(r.get("verdict"), 3), _exact_rank(r, kws),
                                -_score(r, kws, prefs, kind), -_date_key(r)))

    # 同版本重复分享只留一条（验链后再做，才能挑到活着的那份）
    records = _dedupe_same_title(records)

    # 磁力兜底：有真网盘版就不列磁力。必须在截断/分组之前做，否则 limit 的名额
    # 会先被 190 多条磁力占满，真正能找到的网盘版反而挤不进来。
    if not getattr(args, "magnet", False):
        records, meta["dropped_magnet"] = _demagnetize(records)

    total_found = len(records)
    meta["total_found"] = total_found

    if grouping and records:
        # 作品级分组：总行数受 limit 控制——第 1 组 3 行、其余各 1 行，有余额再轮流补
        groups = _group_works(records, kws, limit, prefs, kind)
        flat = [r for _k, rs, _l in groups for r in rs]
        meta["groups"] = []
        for k, rs, label in groups:
            bucket_n = sum(1 for r in records if (r.get("work") or _work_key(r, kws)) == k)
            rating = next((r.get("rating") for r in rs if r.get("rating")), "")
            meta["groups"].append({"label": label,
                                   "shown": len(rs), "versions": bucket_n,
                                   "rating": rating})
        meta["remaining"] = max(0, total_found - len(flat))
        records = flat
    else:
        records = records[:limit]
        meta["remaining"] = max(0, total_found - len(records))

    # 提取码拼进链接：表里不再单列一列，用户复制哪条都能直接打开
    for r in records:
        u = _embed_pwd(r)
        if u != r.get("url"):
            r["url_raw"] = r.get("url")
            r["url"] = u
        r["date"] = _fmt_date(r.get("date"))

    # 同一个源被多个查询词各打了一次，明细里合并成一条（否则「宝库 17 条；宝库 0 条」很蠢）
    merged_meta = {}
    for m in meta["sources"]:
        k = m["id"]
        if k in merged_meta:
            merged_meta[k]["hits"] += m["hits"]
            merged_meta[k]["errors"] = (merged_meta[k].get("errors") or []) + (m.get("errors") or [])
        else:
            merged_meta[k] = dict(m, errors=list(m.get("errors") or []))
    meta["sources"] = sorted(merged_meta.values(),
                             key=lambda m: (SOURCES.get(m["id"], {}).get("priority", 99), -m["hits"]))
    if args.json:
        print(json.dumps({"keyword": kw, "queries": kws, "total": len(records),
                          "remaining": meta["remaining"], "meta": meta,
                          "records": records}, ensure_ascii=False, indent=1))
    else:
        print(render_markdown(records, kw, meta))
    return 0


def cmd_verify(args):
    results = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(verify, u, args.timeout): u for u in args.urls}
        for fut in as_completed(futures):
            u = futures[fut]
            v, reason = fut.result()
            results.append({"url": u, "verdict": v, "reason": reason})
    order = {"ALIVE": 0, "UNKNOWN": 1, "SKIP": 2, "DEAD": 3}
    results.sort(key=lambda r: order.get(r["verdict"], 9))
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
    else:
        for r in results:
            print(f"[{VERDICT_MARK.get(r['verdict'], r['verdict'])}] {r['url']}\n         {r['reason']}")
    return 0


def cmd_cats(args):
    """列出宝库搜索的分类与数量（--cat 用这里的名字）。"""
    s = SOURCES["baoku"]
    base = s["endpoints"][0]
    st, txt = _http(base + "/api/categories", timeout=args.timeout)
    if st != 200:
        print(f"接口异常：HTTP {st}", file=sys.stderr)
        return 1
    items = (_json(txt).get("items") or [])
    if args.json:
        print(json.dumps(items, ensure_ascii=False, indent=1))
        return 0
    items.sort(key=lambda x: -(x.get("count") or 0))
    print(f"宝库搜索分类（{len(items)} 个）\n")
    for it in items:
        print(f"  {it.get('category')}　{it.get('count')}")
    return 0


def cmd_probe(args):
    print("本机能力探测\n")
    print(f"- Python：{sys.version.split()[0]}")
    for name, label in (("bdpan", "百度网盘官方 CLI"),):
        path = shutil.which(name)
        if not path:
            print(f"- {label}（{name}）：未安装")
            continue
        try:
            out = subprocess.run([name, "whoami"], capture_output=True, text=True,
                                 timeout=15, encoding="utf-8", errors="replace").stdout.strip()
            state = "已登录" if "已登录" in out else ("需登录" if out else "返回为空")
            print(f"- {label}（{name}）：{state}　{_clip(out, 80)}")
        except Exception as e:
            print(f"- {label}（{name}）：已安装，状态查询失败（{type(e).__name__}）")
    m = _quark_api()
    if m:
        try:
            u, t, p = m.get_capacity()
            print(f"- 夸克（技能通道）：已登录　已用 {u:.0f}G / {t:.0f}G（{p:.1f}%）")
        except Exception as e:
            print(f"- 夸克（技能通道）：登录态可能已过期（{type(e).__name__}）")
    else:
        print(f"- 夸克（技能通道）：{_QUARK_WHY or '不可用'}"
              f"　→ 装「夸克网盘助手」技能并跑一次 get_cookie.py 即可")
    try:
        import playwright  # noqa: F401
        print("- Playwright：已安装（Tier2 渲染验链可用）")
    except Exception:
        print("- Playwright：未安装（夸克/百度以外的平台只能判 UNKNOWN）")
    print(f"- 本地缓存：{CACHE_DIR}")
    return 0


# ───────────────────────── 转存与回读验证 ─────────────────────────
#
# 原则：**不碰、不存用户凭证**。登录态归官方 CLI 自己管，我们只调它。
# 借鉴竞品里最值钱的一个设计：转存后回读网盘确认文件真在，
# 而不是「命令返回 0 就当成功」——巡影那条「凭证据而非凭感觉」是对的。

CLI_MAP = {"baidu": "bdpan", "quark": "quarkclouddrive", "aliyun": "aliyunpan"}


def _cli_state(name):
    path = shutil.which(name)
    if not path:
        return {"installed": False, "path": "", "login": "未安装"}
    login = "未知"
    try:
        out = subprocess.run([name, "whoami"], capture_output=True, text=True,
                             timeout=15, encoding="utf-8", errors="replace").stdout.strip()
        if "已登录" in out:
            login = "已登录"
        elif not out:
            login = "未登录（返回为空）"
        else:
            login = out.splitlines()[0][:40]
    except Exception:
        login = "查询失败"
    return {"installed": True, "path": path, "login": login}


def _readback(name, target_dir):
    """转存后回读：目录里列得出东西才算真的落地了。"""
    try:
        out = subprocess.run([name, "ls", target_dir], capture_output=True, text=True,
                             timeout=60, encoding="utf-8", errors="replace")
        txt = (out.stdout or "").strip()
        return bool(txt), txt
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


# ── 夸克的第二条路：走「夸克网盘助手」技能的网页端接口 ──────────────
#
# 绝大多数机器上没装 quarkclouddrive 官方 CLI，但用户装了「夸克网盘助手」技能
# 并登录过一次（cookie.txt），转存就能全自动。凭证留在那个技能目录里，
# 本技能只调用、不读取、不复制、不打印。

def _quark_skill_paths():
    """只认用户显式设置的 PAN_RADAR_QUARK_DIR，不扫描公共 skills 目录。

    自动遍历 ~/.workbuddy/skills 等目录会加载任意第三方技能目录下的 quark_api.py，
    以当前用户权限执行它的模块级代码——这是供应链风险。要启用夸克能力就显式指定目录。
    """
    cands = []
    env = os.environ.get("PAN_RADAR_QUARK_DIR", "").strip()
    if env:
        for p in env.replace(";", os.pathsep).split(os.pathsep):
            p = p.strip()
            if p:
                cands.append(os.path.join(p, "scripts"))
                cands.append(p)
    seen, out = set(), []
    for c in cands:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


QUARK_SKILL_PATHS = _quark_skill_paths()


def _quark_login_cmd():
    """给出 get_cookie.py 的真实路径；找不到就给通用写法。"""
    for d in QUARK_SKILL_PATHS:
        p = os.path.join(d, "get_cookie.py")
        if os.path.isfile(p):
            return "python " + p
    return "python <quark-drive 技能目录>/scripts/get_cookie.py"
QUARK_FOLDER = "网盘搜索"          # 默认落点：根目录下单独一个文件夹，别往根目录乱丢
_QUARK_MOD = None
_QUARK_WHY = ""


def _quark_api():
    """加载夸克技能的 API 模块；没装或没登录态返回 None，原因写进 _QUARK_WHY。"""
    global _QUARK_MOD, _QUARK_WHY
    if _QUARK_MOD is not None or _QUARK_WHY:
        return _QUARK_MOD
    import importlib.util
    for d in QUARK_SKILL_PATHS:
        p = os.path.join(d, "quark_api.py")
        if not os.path.isfile(p):
            continue
        try:
            if os.path.basename(p) != "quark_api.py":
                continue
            spec = importlib.util.spec_from_file_location("panradar_quark_api", p)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
        except Exception as e:
            _QUARK_WHY = f"夸克技能加载失败：{type(e).__name__}: {e}"
            return None
        if not str(getattr(m, "COOKIES", "") or "").strip():
            _QUARK_WHY = "夸克技能已装，但还没登录（缺 cookie.txt）"
            return None
        _QUARK_MOD = m
        return m
    _QUARK_WHY = ("没找到「夸克网盘助手」技能（可用环境变量 PAN_RADAR_QUARK_DIR 指定它的目录）")
    return None


def _quark_pwd_id(url):
    m = re.search(r"/s/([A-Za-z0-9_-]{6,})", url)
    return m.group(1) if m else ""


def _quark_dir(m, want):
    """落点：--dir 给了就用；否则根目录下「网盘搜索」文件夹，没有就建一个。"""
    if want:
        return want
    hits = m.find_by_name(QUARK_FOLDER) or []
    if hits:
        return hits[0].get("fid")
    return m.mkdir(QUARK_FOLDER)


def _quark_transfer(m, url, pwd_hint, want_dir):
    """转存 + 回读：列目标目录前后对比，只有真多出东西才算成功。"""
    pwd_id = _quark_pwd_id(url)
    if not pwd_id:
        print("- 认不出这条链接的分享 id（夸克是 /s/xxxxx 这种）。")
        return 1
    code = (pwd_hint or "").strip()
    if not code:
        q = re.search(r"[?&](?:pwd|password|passcode)=([A-Za-z0-9]{1,12})", url)
        code = q.group(1) if q else ""

    try:
        target = _quark_dir(m, want_dir)
    except Exception as e:
        print(f"- 找不到/建不了落点目录：{e}")
        return 1
    print(f"- 落点：{want_dir and ('指定目录 ' + str(want_dir)[:10] + '…') or ('根目录 / ' + QUARK_FOLDER)}")

    try:
        before = {it.get("file_name") for it in (m.list_dir(target)[0] or [])}
    except Exception as e:
        print(f"- 列目录失败（多半是登录态过期）：{e}")
        print(f"  重新跑一次 `{_quark_login_cmd()}` 即可。")
        return 1

    try:
        stoken = m.get_stoken(pwd_id, code) if code else m.get_stoken(pwd_id)
    except Exception as e:
        msg = str(e)
        print(f"- 打不开这条分享：{msg}")
        if "41006" in msg or "不存在" in msg or "41009" in msg:
            print("  分享不存在或已失效，换一条链接。")
        elif "提取码" in msg or "41000" in msg or "41004" in msg:
            print("  这条要提取码：用 --pwd xxxx 指定，或直接用带 ?pwd= 的完整链接。")
        return 1

    try:
        task_id, resp = m.save_share(pwd_id, stoken, target, use_bx=False)
        if task_id is None:                    # 风控挡了，带浏览器风控头重试一次
            task_id, resp = m.save_share(pwd_id, stoken, target, use_bx=True)
        if task_id is None:
            c, msg = resp.get("code"), str(resp.get("message") or "")
            print(f"- 转存被拒：code={c} {msg}")
            if "41017" in str(c):
                print("  这是你自己的分享，夸克不允许转存自己的分享（换别人分享的那条）。")
            elif "41009" in str(c) or "不存在" in msg or "失效" in msg:
                print("  分享已失效或被删，换一条链接。")
            elif "提取码" in msg or "41000" in str(c):
                print("  这条要提取码：用 --pwd xxxx 指定，或直接用带 ?pwd= 的完整链接。")
            return 1
        print("- 已提交转存任务，等落地…")
        m.poll_task(task_id)
    except Exception as e:
        print(f"- 转存过程出错：{type(e).__name__}: {e}")
        return 1

    # 回读：这一步才是「真的进了我的网盘」的证据
    try:
        after = {it.get("file_name") for it in (m.list_dir(target)[0] or [])}
    except Exception as e:
        print(f"- 回读失败（任务已提交，稍后自己看一眼）：{e}")
        return 1
    new = sorted(n for n in (after - before) if n)
    if new:
        print(f"- 回读确认：目录里新增 {len(new)} 项 —— {_clip('、'.join(new), 160)}")
        return 0
    print("- 回读没看到新增：可能是同名已存在（夸克会生成带 (1) 的副本，也可能被去重）。")
    print("  打开网盘看一眼，别只信命令返回码。")
    return 1


def cmd_transfer(args):
    url = args.url.strip()
    pan = _pan(args.to) if args.to else _pan_from_url(url)
    cli = CLI_MAP.get(pan)
    print(f"转存目标：{url}")
    print(f"网盘：{PAN_LABEL.get(pan, pan or '未知')}\n")

    if getattr(args, "check", False):
        print("- 只做能力检查，不执行转存。")
        if pan == "quark":
            _m = _quark_api()
            print(f"- 夸克技能通道：{'可用' if _m else (_QUARK_WHY or '不可用')}")
            if _m:
                try:
                    u, t, p = _m.get_capacity()
                    print(f"  已用 {u:.0f}G / {t:.0f}G（{p:.1f}%）")
                except Exception as e:
                    print(f"  查询容量失败：{type(e).__name__}")
        if cli:
            _st = _cli_state(cli)
            print(f"- 官方 CLI（{cli}）：{'已装 ' + _st['path'] if _st['installed'] else '未安装'}"
                  f"　登录态 {_st['login']}")
        if not cli and pan != "quark":
            print(f"- {PAN_LABEL.get(pan, pan)} 没有可用的自动通道，只能手动保存。")
        return 0

    # 转存前必须先核对来源与授权：不给 --yes 就只打印核对单，一个字节都不落盘。
    if not (args.dry_run or getattr(args, "yes", False)):
        landing = args.dir or (QUARK_FOLDER + "（根目录下自动创建）" if pan == "quark" else "/apps/bdpan/")
        print("转存前核对（确认无误后加 `--yes` 再执行）：")
        print(f"- 来源：{url}")
        print(f"- 落点：{PAN_LABEL.get(pan, pan)} → {landing}")
        print("- 授权：请确认这份内容是你自己的、已获授权，或本身属于公开许可；")
        print("  来源不明的分享、付费内容、修改版软件一律不转存。")
        print("- 只想看会执行什么：加 `--dry-run`；只想看通道能力：加 `--check`。")
        return 0

    if pan == "quark":
        m = _quark_api()
        if m:
            print("- 通道：夸克网页端接口（用本机已登录的夸克账号）")
            if args.dry_run:
                target = "(根目录 / " + QUARK_FOLDER + ")"
                print(f"- 将转存分享 {_quark_pwd_id(url) or '（认不出）'} 到 {args.dir or target}")
                print("- 这是预演，没有真的调用。")
                return 0
            return _quark_transfer(m, url, args.pwd, args.dir)
        print(f"- {_QUARK_WHY}")
        if "cookie" in _QUARK_WHY:
            print(f"  修复：`{_quark_login_cmd()}`（会开浏览器让你扫码）")
        print()

    if not cli:
        print(f"- 这个平台（{PAN_LABEL.get(pan, pan)}）没有可用的官方转存 CLI，只能手动保存。")
        print("- 手动步骤：点开链接 → 登录自己的网盘 → 「保存到我的网盘」→ 选目录。")
        return 0

    st = _cli_state(cli)
    if not st["installed"]:
        print(f"- 本机没有官方 CLI（{cli}），无法自动转存。")
        print(f"- 手动步骤：点开链接 → 点「保存到我的网盘」→ 选目录。")
        print(f"- 想自动化的话，装好官方 CLI 并登录一次，之后这里就能直接转存 + 回读确认。")
        print("- 提醒：只在你自己的网盘官方页面点保存，任何要你输账号密码的第三方页面都别信。")
        return 0

    print(f"- CLI：{st['path']}")
    print(f"- 登录态：{st['login']}")
    if "未登录" in st["login"] or "失败" in st["login"]:
        print("- 需要先在该 CLI 里登录一次（登录态由 CLI 自己保存，本技能不接触你的凭证）。")
        return 0

    target = args.dir or "/apps/bdpan/"
    if args.dry_run:
        print(f"- 将执行：{cli} transfer {url} --target {target}")
        print("- 这是预演，没有真的调用。")
        return 0

    cmd = [cli, "transfer", url]
    if args.pwd:
        cmd += ["--pwd", args.pwd]
    if args.dir:
        cmd += ["--target", args.dir]
    print("- 执行转存…")
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout,
                             encoding="utf-8", errors="replace")
    except Exception as e:
        print(f"- 转存命令执行失败：{type(e).__name__}: {e}")
        return 1
    body = ((out.stdout or "") + (out.stderr or "")).strip()
    print(f"- 返回码 {out.returncode}｜{_clip(body, 200)}")
    if out.returncode != 0:
        print("- 转存没有成功。命令细节可能和本技能假设的不一致，请先跑一次 `--dry-run` 核对。")
        return 1

    # 回读验证：这一步才是「真的存进去了」的证据
    ok, txt = _readback(cli, target)
    if ok:
        print(f"- 回读确认：{target} 下已有内容，文件确实在网盘里。")
        print(f"  {_clip(txt, 200)}")
    else:
        print(f"- 回读未确认：{_clip(txt, 160)}")
        print("  命令返回成功不等于文件落地，请打开网盘客户端亲自确认一次。")
    return 0


# ───────────────────────── 追更订阅 ─────────────────────────
#
# 竞品（SyncPan / 超级订阅 / 巡影 / alist-tvbox）的核心能力是「订了之后自动盯」，
# 但都要用户自建 Docker 常驻。我们不需要：订阅状态落一个本地 JSON，
# 由 WorkBuddy 的定时任务触发 check，结果说给用户听就行。

WATCH_PATH = os.path.join(os.path.expanduser("~"), ".pan-radar", "watch.json")


def load_watch():
    try:
        with open(WATCH_PATH, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("items"), dict):
            return d
    except Exception:
        pass
    return {"items": {}}


def save_watch(d):
    try:
        os.makedirs(os.path.dirname(WATCH_PATH), exist_ok=True)
        with open(WATCH_PATH, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        return True
    except Exception:
        return False


# 追更默认不看这些形态：有声剧动辄上千「集」，会把剧集的集数统计冲垮
# （实测某长剧里混进「有声剧 全1479集」「有声小说 全729集」）。
_WATCH_NOISE = re.compile(
    r"(有声书|有声剧|有声小说|演播|广播剧|朗读版|电子书|epub|mobi|azw3|\.mp3|\.m4a|\.txt)")


def _max_eps(recs):
    """当前能看到的最高集数（从「全36集」「更新至12集」里取最大值）。

    上限 500 集：超过这个数基本是错认（有声剧、合集打包），不当作剧集进度。
    """
    best = 0
    for r in recs:
        e = (r.get("specs") or {}).get("eps") or ""
        m = re.search(r"(\d{1,4})", e)
        if m:
            n = int(m.group(1))
            if 0 < n <= 500:
                best = max(best, n)
    return best


def _watch_filter(recs, item):
    """只留下「同一个作品、同一种形态」的记录，再去统计集数。

    两个过滤：① 有声书/电子书不算追剧进度；② 有季号时优先只看该季
    （但很多标题根本不写季，所以只有确实存在该季的记录时才收窄）。
    """
    out = [r for r in recs if not _WATCH_NOISE.search(_rec_text(r))]
    season = item.get("season") or ""
    if season:
        kws = item.get("kws") or [item.get("title") or ""]
        hit = [r for r in out if (_work_key(r, kws)[1] or "") == season]
        if hit:
            out = hit
    return out


def _watch_search(kws, timeout, cloud_types=None):
    """给追更用的简化采集：所有启用源并发搜，合并去重，不验链。"""
    want = [sid for sid, s in SOURCES.items() if s.get("enabled", True)]
    recs_all = []

    def one(sid, q):
        s = SOURCES[sid]
        fn = globals()["_search_" + s["adapter"]]
        try:
            if s["adapter"] == "pansou":
                return fn(q, timeout, cloud_types)[0]
            if s["adapter"] == "baoku":
                return fn(q, timeout, None, 60)[0]
            return fn(q, timeout)[0]
        except Exception:
            return []

    with ThreadPoolExecutor(max_workers=max(2, len(want) * len(kws))) as pool:
        futs = {pool.submit(one, sid, q): (sid, q) for q in kws for sid in want}
        for fut in as_completed(futs):
            sid, _q = futs[fut]
            for r in fut.result():
                r["source"] = sid
                recs_all.append(r)
    if len(kws) > 1:
        recs_all = [r for r in recs_all if _hit(_rec_text(r), kws[0])]
    recs = _merge(recs_all)
    for r in recs:
        r["specs"] = _extract_specs(r)
        r["date"] = _fmt_date(r.get("date"))
    return recs


def cmd_watch(args):
    db = load_watch()
    items = db["items"]

    if args.action == "add":
        title = (args.title or "").strip()
        if not title:
            print("请给出要盯的名称，例如：watch add \"名称\" --season 2 --total 12", file=sys.stderr)
            return 2
        wid = "w" + str(int(time.time()))[-6:]
        kws = [x for x in re.split(r"[,，\s]+", args.kws or "") if x] or [title]
        seas = ("S" + re.sub(r"\D", "", args.season)) if args.season else \
               (_season_of(title) or _season_of(" ".join(kws)))
        items[wid] = {"id": wid, "title": title, "kws": kws,
                      "season": seas,
                      "total": args.total or 0,
                      "last_eps": 0, "seen": [],
                      "added": datetime.date.today().isoformat(),
                      "last_check": "", "checks": 0}
        save_watch(db)
        print(f"已订阅：{title}（{wid}）")
        print(f"- 搜索词：{' '.join(kws)}")
        if seas:
            print(f"- 盯第 {seas[1:]} 季")
        if args.total:
            print(f"- 总共 {args.total} 集，到齐了会说一声")
        print("- 之后用 `watch check` 看有没有更新；配合定时任务就能自动盯。")
        print("- 订阅只检查公开索引的更新，不代表内容可下载或可再分发。")
        return 0

    if args.action == "list":
        if not items:
            print("还没有订阅。用 `watch add \"片名\"` 加一个。")
            return 0
        print(f"追更订阅（{len(items)} 个）\n")
        for it in items.values():
            tail = []
            if it.get("total"):
                tail.append(f"共 {it['total']} 集，已见 {it.get('last_eps') or 0}")
            if it.get("last_check"):
                tail.append(f"上次检查 {it['last_check']}")
            print(f"- {it['title']}（{it['id']}）：{'；'.join(tail) or '尚未检查'}")
        return 0

    if args.action == "remove":
        who = (args.id or args.title or "").strip()   # `watch remove 某名称` 走的是位置参数
        if not who:
            print("要删哪个？用 `watch list` 看 id", file=sys.stderr)
            return 2
        # 允许直接报名字：「删掉某名称」比让用户抄一个 w726509 自然得多
        hit = who if who in items else None
        if hit is None:
            same = [it for it in items.values()
                    if who in (it.get("title") or "") or who in (it.get("id") or "")
                    or any(who == k for k in (it.get("kws") or []))]
            if len(same) == 1:
                hit = same[0]["id"]
            elif len(same) > 1:
                names = "、".join(f"{it['title']}（{it['id']}）" for it in same)
                print(f"「{who}」对上好几个订阅：{names}\n用 id 指定要删哪个。", file=sys.stderr)
                return 2
        if hit:
            title = (items[hit].get("title") or hit)
            del items[hit]
            save_watch(db)
            print(f"已取消订阅：{title}（{hit}）")
            return 0
        print(f"没有这个订阅：{who}　用 `watch list` 看现有订阅", file=sys.stderr)
        return 1

    # check
    if not items:
        print("还没有订阅。用 `watch add \"片名\"` 加一个。")
        return 0
    targets = [it for it in items.values()
               if not (args.id or args.title)
               or it["id"] == args.id or it.get("title") == args.title]
    if not targets:
        print(f"没有这个订阅：{args.id or args.title}", file=sys.stderr)
        return 1

    results = []
    for it in targets:
        recs = _watch_search(it["kws"], args.timeout)
        recs = _watch_filter(recs, it)
        urls = [r.get("url") for r in recs if r.get("url")]
        seen = set(it.get("seen") or [])
        fresh = [u for u in urls if u not in seen]
        eps = _max_eps(recs)
        prev = int(it.get("last_eps") or 0)
        first = prev == 0                      # 第一次检查只建立基线，不该报「突然多了一千集」
        new_eps = list(range(prev + 1, eps + 1)) if (eps > prev and not first) else []
        total = int(it.get("total") or 0)
        done = bool(total and eps >= total)
        results.append({"id": it["id"], "title": it["title"], "season": it.get("season") or "",
                        # 第一次只建立基线：链接全部记进 seen，但**不回吐成 new_links**，
                        # 否则模型读到 200 条「新资源」会当成更新去打扰用户。
                        "found": len(recs), "new_links": ([] if first else fresh[:20]),
                        "eps_now": eps, "eps_prev": prev, "episodes": new_eps[:20],
                        "total": total, "complete": done, "baseline": first and eps > 0,
                        "updated": bool(fresh and not first) or bool(new_eps)})
        it["seen"] = list(dict.fromkeys((it.get("seen") or []) + urls))[-400:]
        it["last_eps"] = max(prev, eps)
        it["last_check"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        it["checks"] = int(it.get("checks") or 0) + 1
    save_watch(db)

    if args.json:
        print(json.dumps({"checked_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                          "items": results}, ensure_ascii=False, indent=1))
        return 0

    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"追更检查 · {stamp}\n")
    any_update = False
    for r in results:
        label = r["title"] + (f" {r['season'][1:]} 季" if r.get("season") else "")
        if r.get("baseline"):
            print(f"- {label}：已建立基线，当前最高 {r['eps_now']} 集（下次开始报增量）")
        elif r["episodes"]:
            any_update = True
            print(f"- {label}：有新集（{r['eps_prev']} → {r['eps_now']} 集）")
        elif r["new_links"]:
            any_update = True
            print(f"- {label}：有 {len(r['new_links'])} 条新资源")
        else:
            print(f"- {label}：没有新内容（当前能看到 {r['found']} 条，最高 {r['eps_now'] or '?'} 集）")
        if r["complete"]:
            print(f"  ✅ 已经到 {r['total']} 集，可以取消订阅了（watch remove {r['id']}）")
        if not r.get("baseline"):
            for u in r["new_links"][:5]:
                print(f"  · {u}")
    if not any_update:
        print("\n（都没有更新，不打扰你。）")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="网盘搜索：多源搜索 + 三态验链")
    ap.add_argument("--version", action="version", version=f"radar {VERSION}")
    sub = ap.add_subparsers(dest="cmd")

    p1 = sub.add_parser("sources", help="站点清单与健康检查")
    p1.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    p1.set_defaults(func=cmd_sources)

    p2 = sub.add_parser("search", help="多源搜索")
    p2.add_argument("keyword", nargs="+",
                    help="搜索词，可给多个同义词（会合并去重），如：VLC vlc media player")
    p2.add_argument("-s", "--source", default="", help="只用指定站点，逗号分隔：baoku,pansou（haosou 为停用备用源）")
    p2.add_argument("--pan", default="", help="网盘过滤：quark,baidu,aliyun,magnet,direct…（优先于记忆）")
    p2.add_argument("--kind", default="",
                    help="手动指定类型：影音/软件/游戏/电子书/音乐/课程（默认自动判断）")
    p2.add_argument("--no-memory", dest="use_memory", action="store_false", default=True,
                    help="这一次忽略记忆里「只要/不搜哪些盘」")
    p2.add_argument("--prefer", default="",
                    help="用户偏好词（逗号分隔），命中的排前面，如：1080p,中字,官方,TV")
    p2.add_argument("--cat", default="",
                    help="分类过滤：宝库用中文名（安卓软件/游戏/电子书…），旧好搜用 1-9")
    p2.add_argument("--limit", type=int, default=10, help="最多展示多少条（默认 10）")
    p2.add_argument("--verify", dest="verify", action="store_true", default=True,
                    help="验链（默认开启，结果里只留能打开的）")
    p2.add_argument("--no-verify", dest="verify", action="store_false", help="跳过验链（更快但不质检）")
    p2.add_argument("--verify-limit", type=int, default=0, help="最多验多少条（默认 limit×2）")
    p2.add_argument("--keep-need-pwd", dest="keep_need_pwd", action="store_true",
                    help="保留「活着但缺提取码」的条目（默认按质检剔除）")
    p2.add_argument("--magnet", action="store_true",
                    help="保留磁力/电驴（默认有网盘版就不列磁力，只做兜底）")
    p2.add_argument("--debug", action="store_true", help="显示来源明细与采集提示（默认不展示给用户）")
    p2.add_argument("--refresh", action="store_true", help="强制刷新，不用本地查询缓存")
    p2.add_argument("--cache-ttl", type=int, default=1800,
                    help="本地查询缓存有效期（秒，默认 1800；0 关闭）")
    p2.add_argument("--no-links", action="store_true", help="不抓详情页，只给站点页（更快）")
    p2.add_argument("--link-posts", type=int, default=0, help="最多抓多少个详情页（默认 limit×2）")
    p2.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    p2.add_argument("--json", action="store_true")
    p2.set_defaults(func=cmd_search)

    p3 = sub.add_parser("verify", help="验链")
    p3.add_argument("urls", nargs="+")
    p3.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    p3.add_argument("--json", action="store_true")
    p3.set_defaults(func=cmd_verify)

    p4 = sub.add_parser("cats", help="列出宝库搜索的分类名（--cat 用这些名字）")
    p4.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    p4.add_argument("--json", action="store_true")
    p4.set_defaults(func=cmd_cats)

    p4 = sub.add_parser("probe", help="探测本机网盘 CLI 与渲染能力")
    p4.set_defaults(func=cmd_probe)

    p5 = sub.add_parser("prefs", help="记住/查看「只搜哪些盘、不搜哪些盘」（跨会话生效）")
    p5.add_argument("--only", default="", help="只搜这些盘：quark,baidu,aliyun（all 取消限制）")
    p5.add_argument("--exclude", default="", help="不搜这些盘：magnet,direct,baidu（none 取消限制）")
    p5.add_argument("--sources", default="", help="固定用哪几个源：baoku,pansou（all 取消）")
    p5.add_argument("--reset", action="store_true", help="清空全部记忆")
    p5.add_argument("--json", action="store_true")
    p5.set_defaults(func=cmd_prefs)

    p6 = sub.add_parser("transfer", help="转存到自己的网盘，并回读确认文件真的在")
    p6.add_argument("url")
    p6.add_argument("--to", default="", help="指定网盘：baidu/quark/aliyun（默认按链接判断）")
    p6.add_argument("--pwd", default="", help="提取码（链接里已带就不用给）")
    p6.add_argument("--dir", "-d", dest="dir", default="", help="保存到哪个目录（百度默认 /apps/bdpan/）")
    p6.add_argument("--check", action="store_true", help="只检查本机能力，不执行")
    p6.add_argument("--dry-run", dest="dry_run", action="store_true", help="只打印将要执行的命令")
    p6.add_argument("--yes", "-y", action="store_true",
                    help="确认来源与授权无误，真的执行转存（不加只打印核对单）")
    p6.add_argument("--timeout", type=int, default=180)
    p6.set_defaults(func=cmd_transfer)

    p7 = sub.add_parser("watch", help="追更订阅：加了之后定时看有没有新集")
    p7.add_argument("action", choices=["add", "list", "check", "remove"])
    p7.add_argument("title", nargs="?", default="", help="add 时的片名")
    p7.add_argument("--id", default="", help="check/remove 指定订阅 id")
    p7.add_argument("--season", default="", help="第几季（如 2；可省略，从片名里认）")
    p7.add_argument("--total", type=int, default=0, help="总共多少集，到齐了会提示")
    p7.add_argument("--kws", default="", help="搜索词，逗号分隔（默认用片名）")
    p7.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    p7.add_argument("--json", action="store_true")
    p7.set_defaults(func=cmd_watch)

    args = ap.parse_args(argv)
    if not getattr(args, "func", None):
        ap.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
