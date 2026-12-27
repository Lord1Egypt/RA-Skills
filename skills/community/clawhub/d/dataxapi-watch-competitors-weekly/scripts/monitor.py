#!/usr/bin/env python3
"""每天看同行有什么变化：小红书、抖音、公众号、视频号、B站、快手、微博、TikTok、Instagram、YouTube、X。
See what changed at your competitors each day on TikTok, Instagram, YouTube, X and seven Chinese platforms.

    python3 monitor.py plan    先看这次最多花多少，不花钱 / the most this run can cost, free
    python3 monitor.py run     查一次，写日报，推送 / check once, write the report, post it
    python3 monitor.py push    只把没推成功的日报再推一次，不花钱 / post again what did not go through, free

名单和设置在 watchlist.txt，Key 和群机器人地址放环境变量或同目录的 .env。名单第一个 [标题] 用中文写，日报就是中文；用英文写，就是英文。
The list and settings are in watchlist.txt, the key and webhooks in the environment or .env. Reports are in the language of the list's first [heading].
历史 History: data/monitor.db    日报 Reports: data/reports/    只用 Python 自带模块，3.9 以上 / Python 3.9+, standard library only
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import hmac
import io
import json
import os
import re
import shlex
import sqlite3
import subprocess
import sys
import threading
import time
import unicodedata
import uuid
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime
from decimal import Decimal
from http.client import HTTPException
from itertools import groupby
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote_plus, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

HOUR, DAY = 3600, 86400
# 加一个平台，只加这样一段。值是接口编号；"搜索" 和 "账号作品" 后面是固定参数，写几份就查几遍，合起来去重。
# "英文" 是英文名单和日报里的叫法，第一个用来显示。没有 "搜索" 的平台，搜索分不出什么是新发的，所以不能盯关键词。
PLATFORMS = {
    "小红书": {
        "英文": ("Xiaohongshu", "RedNote"),
        "搜索": ("xiaohongshu.notes.search", {"sort": "latest", "published_within": "week"}),
        "账号作品": "xiaohongshu.users.notes.list",
        "名字找账号": "xiaohongshu.users.search",
        "链接找账号": "xiaohongshu.users.get",
        "账号编号": r"(?:^|/user/profile/)([0-9a-f]{24})\b",
        "主页": "https://www.xiaohongshu.com/user/profile/{}",
        "认号": ("主页链接", "小红书号", "the profile link"),  # 名字对不上时让人贴什么；平台上的号叫什么
        "作品编号": r"(?:^|/explore/|/item/)([0-9a-f]{24})\b",
        "作品详情": "xiaohongshu.notes.get",
        "作品数字": "xiaohongshu.notes.get",
        "重点补": ("xiaohongshu.notes.get", "url"),  # 账号列表不带能打开的链接，标了重点的补一次
    },
    "抖音": {
        "英文": ("Douyin",),
        # 近一天和近一周给的结果不完全一样，两遍合起来更全
        "搜索": ("douyin.videos.search", {"sort": "latest", "published_within": "day"}, {"sort": "latest", "published_within": "week"}),
        "账号作品": "douyin.users.videos.list",
        "名字找账号": "douyin.users.search",
        "链接找账号": "douyin.users.get",
        "账号编号": r"(?:^|/user/)(MS4w[\w.-]+)",
        "主页": "https://www.douyin.com/user/{}",
        "认号": ("主页链接", "抖音号", "the profile link"),
        "作品编号": r"(?:^|/video/|/note/|modal_id=)(\d{15,20})\b",
        "作品详情": "douyin.videos.get",
        "作品数字": "douyin.videos.metrics",
    },
    "公众号": {
        "英文": ("WeChat", "WeChat Official Accounts"),
        "搜索": ("wechat.posts.search", {"type": "article", "sort": "latest", "published_within": "week"}),
        "账号作品": "wechat_mp.accounts.articles.list",
        "名字找账号": "wechat.accounts.search",
        "链接找账号": "wechat_mp.articles.get",  # 贴这个号任意一篇文章的链接
        "账号编号": r"^(gh_\w+)",
        "认号": ("这个号任意一篇文章的链接", "微信号", "a link to any of its articles"),
        "作品编号": r"(?!)",  # 文章只按链接查，编号由返回里来
        "作品详情": "wechat_mp.articles.get",
        "作品数字": "wechat_mp.articles.metrics",
        "作品按链接": True,
        "重点补": ("wechat_mp.articles.metrics", "views"),  # 列表不带阅读数，标了重点的满 24 小时补一次
    },
    "视频号": {
        "英文": ("WeChat Channels",),
        "搜索": ("wechat_channels.videos.search", {"sort": "latest", "published_within": "week"}),
        "搜索编号会变": True,  # 编号会过期，按 账号名 + 发布时间 认同一条
        "账号作品": "wechat_channels.users.videos.list",
        "名字找账号": "wechat_channels.users.search",
        "链接找账号": "wechat_channels.videos.get",  # 贴这个号任意一条视频的分享链接
        "账号编号": r"(v2_\w+@finder)",
        "认号": ("这个号任意一条视频的分享链接", "视频号", "the share link of any of its videos"),
        "作品编号": r"^(\d{17,20})\b",
        "作品详情": "wechat_channels.videos.get",
        "作品数字": "wechat_channels.videos.get",
    },
    "B站": {
        "英文": ("Bilibili",),
        "搜索": ("bilibili.videos.search", {"sort": "latest"}),
        "账号作品": "bilibili.users.videos.list",
        "名字找账号": "bilibili.users.search",
        "账号编号": r"(?:^|space\.bilibili\.com/)(\d+)\b",
        "主页": "https://space.bilibili.com/{}",
        "认号": ("主页链接（space.bilibili.com/数字）", "UID", "the profile link (space.bilibili.com/number)"),
        "作品编号": r"\b(BV1\w{9})\b",
        "作品详情": "bilibili.videos.get",
        "作品数字": "bilibili.videos.get",
        "作品单查": True,  # 账号列表里没有赞和收藏
    },
    "快手": {
        "英文": ("Kuaishou",),
        "账号作品": "kuaishou.users.videos.list",
        "名字找账号": "kuaishou.users.search",
        "链接找账号": "kuaishou.videos.get",  # 主页链接里没有账号编号，贴这个号任意一条作品的链接
        "账号编号": r"^(\d{4,})\b",
        "认号": ("这个号任意一条作品的链接", "快手号", "a link to any of its videos"),
        "作品编号": r"(?:^|/short-video/)(3x\w{10,})\b",
        "作品详情": "kuaishou.videos.get",
        "作品数字": "kuaishou.videos.get",
    },
    "微博": {
        "英文": ("Weibo",),
        "搜索": ("weibo.posts.search", {}),
        "账号作品": "weibo.users.posts.list",
        "名字找账号": "weibo.users.search",
        "账号编号": r"(?:^|weibo\.c(?:om|n)/(?:u/)?)(\d{6,})\b",
        "主页": "https://weibo.com/u/{}",
        "认号": ("主页链接（weibo.com/u/数字）", "微博", "the profile link (weibo.com/u/number)"),
        "作品编号": r"(?:^|/detail/|/status/)(\d{16})\b",
        "作品详情": "weibo.posts.get",
        "作品数字": "weibo.posts.get",
    },
    "TikTok": {
        "英文": ("TikTok",),
        # 近一天那遍会给出近一周那遍漏掉的新视频
        "搜索": ("tiktok.videos.search", {"sort": "latest", "published_within": "day"}, {"sort": "latest", "published_within": "week"}),
        "账号作品": "tiktok.users.videos.list",
        "账号参数": "username",
        "账号编号": r"(?:^@?(?=[A-Za-z0-9_.]+$)|tiktok\.com/@)([A-Za-z0-9_.]+)",
        "主页": "https://www.tiktok.com/@{}",
        "认号": ("@账号名或主页链接", "TikTok", "the @handle or the profile link"),
        "作品编号": r"(?:^|/video/|/photo/)(\d{17,20})\b",
        "作品详情": "tiktok.videos.get",
        "作品数字": "tiktok.videos.get",
        "不比": ("shares",),  # 同一条的分享数，TikTok 有两种算法轮着给，前后相减没意义
    },
    "Instagram": {
        "英文": ("Instagram",),
        "账号作品": "instagram.users.posts.list",
        "账号参数": "username",
        "排得不严": True,  # 主页的格子可以自己排，不是严格从新到旧
        "账号编号": r"(?:^@?(?=[A-Za-z0-9_.]+$)|instagram\.com/(?!(?:p|reel|reels|tv|stories|share|explore)/))([A-Za-z0-9_.]+)",
        "主页": "https://www.instagram.com/{}/",
        "认号": ("@账号名或主页链接", "Instagram", "the @handle or the profile link"),
        "作品编号": r"(?:^(?=[\w-]+$)|/p/|/reel/|/reels/|/tv/)([\w-]+)",
        "作品详情": "instagram.posts.get",
        "作品数字": "instagram.posts.get",
        "作品单查": True,  # 同一条的评论数，列表和单查算法不一样
        "列表会滞后": 3 * HOUR,  # 账号列表有时是旧的一份：2026-12-24 同一份原样给了一个多小时，新帖不在里面
    },
    "YouTube": {
        "英文": ("YouTube",),
        "账号作品": ("youtube.channels.videos.list", {"type": "short"}, {"type": "video"}),
        "账号参数": "username",
        "账号按编号": r"UC[\w-]{22}",
        "账号编号": r"(?:^@?(?=[A-Za-z0-9_.-]+$)|youtube\.com/(?:channel/|@))([A-Za-z0-9_.-]+)",
        "主页": "https://www.youtube.com/@{}",
        "认号": ("@账号名或频道主页链接", "YouTube", "the @handle or the channel link"),
        "作品编号": r"(?:[?&]v=|youtu\.be/|/shorts/|/live/|/embed/|^)([\w-]{11})(?![\w-])",
        "作品详情": "youtube.videos.get",
        "作品数字": "youtube.videos.get",
        "零当没给": ("likes",),  # 频道把赞数藏起来时给的是 0
        "作品单查": True,  # 列表里常常没有赞和评论
        "按先后认时间": True,  # 列表从新到旧，但有时整页不给发布时间
        "标题只看单查": True,  # 频道同时试几个标题时，列表这次给这个、下次给那个，视频页的没变
    },
    "X": {
        "英文": ("X", "Twitter"),
        "搜索": ("x.posts.search", {"sort": "latest"}),
        "账号作品": "x.users.posts.list",
        "账号往前看": 6 * HOUR,  # 严格从新到旧，有的号一天发两百条，不必多翻一整天
        "列表会滞后": 3 * HOUR,  # 同 Instagram：一条的浏览数停在 41,153 一个小时，再跳到 210,977；单查的数和页面上一致
        "作品单查": True,
        "账号参数": "username",
        "账号编号": r"(?:^@?(?=\w+$)|\b(?:x|twitter)\.com/(?!i/|\w+/status/))(\w+)",
        "主页": "https://x.com/{}",
        "认号": ("@账号名或主页链接", "X", "the @handle or the profile link"),
        "作品编号": r"(?:^|/status/)(\d{15,20})\b",
        "作品详情": "x.posts.get",
        "作品数字": "x.posts.get",
    },
}
MODES = {"关键词": ("keyword", "keywords"), "账号": ("account", "accounts"), "作品": ("post", "posts", "video", "videos")}
SETTINGS = {
    "每次最多花": 0.5, "每月最多花": 10.0, "关键词最多翻几页": 3, "账号最多翻几页": 10, "几小时内不重查": 6.0,
    "涨得快至少涨": 100, "涨得快至少涨百分之": 50.0, "公众号阅读数等几小时": 24.0, "重点词": "",
}
SETTINGS_EN = dict(zip(SETTINGS, (
    "max per run", "max per month", "max keyword pages", "max account pages", "skip if checked within hours",
    "growing fast from", "growing fast from percent", "wechat reads after hours", "priority words")))
PAGES = ("关键词最多翻几页", "账号最多翻几页")  # 这两个可以在前面写平台名，只管那个平台
METRICS = {"likes": "赞", "comments": "评", "favorites": "藏", "shares": "转", "views": "播放"}
METRICS_EN = {"likes": "likes", "comments": "comments", "favorites": "saves", "shares": "shares", "views": "views"}
KINDS = {"新发": "New", "涨得快": "Growing fast", "改了标题": "Title changed", "重点文章的阅读数": "Reads of priority articles",
         "盯着的作品": "Posts you follow", "时间不明": "No publish time", "补录": "Found late"}

BASE = "https://api.dataxapi.com/v1/"
SOURCE = "skill.watch-competitors-weekly"
COMMAND = "python3 monitor.py"
if __package__:  # 从 PyPI 装的：命令是包名，名单默认在当前文件夹
    SOURCE, COMMAND = "pypi-social-media-monitor", "social-media-monitor"
ASK = "还没换成编号"
ENGLISH = False  # 名单第一个 [标题] 是英文，就全用英文
GONE = ("not_found", "invalid_params")  # 再查也一样的回答
LATER = ("timeout", "upstream_failed", "rate_limited", "no_answer")  # 过一会儿往往就有的，这一趟最后再试一轮；没取到的不扣费
KEEP = 23 * HOUR  # 同一个编号 24 小时内重发不会再扣费；留一小时余量，过了就不再重发
OVERLAP = {"账号": DAY, "关键词": 2 * HOUR}  # 翻到上次查完的时间，再往前多看这么久
SHORT = re.compile("少给了|left out")
RESUME = HOUR / 2  # 断了半小时以内重跑，接着那一趟；再久就算新的一趟，从最新一条看起
WORKERS = 4  # 最多同时查几个对象；账户允许的更少就按账户的来

SCHEMA = """
create table if not exists runs(id integer primary key, started real, state text, file text, push text);
create table if not exists names(platform text, mode text, line text, ref text, name text, who text, note text, run int, primary key(platform, mode, line));
create table if not exists looked(obj text, id text, primary key(obj, id));
create table if not exists objects(obj text primary key, name text, base real, line real, start real, cursor text, flaw text,
    done real, tried real default 0, misses int default 0);
create table if not exists calls(key text primary key, run int, month text, target text, endpoint text, params text,
    reserve text, state text, charged text, sent real);
create table if not exists posts(platform text, id text, title text, author text, url text, published real, kind text, run int,
    seen int, focus int default 0, extra int default 0, primary key(platform, id));
create table if not exists hits(obj text, platform text, id text, primary key(obj, id));
create index if not exists hits_by_post on hits(platform, id);
create table if not exists titles(platform text, id text, source text, title text, primary key(platform, id, source));
create table if not exists changes(run int, platform text, id text, old text, new text, primary key(run, platform, id));
create table if not exists stats(platform text, id text, run int, at real, likes int, comments int, favorites int, shares int, views int,
    primary key(platform, id, run));
create table if not exists checks(run int, obj text, pages int default 0, items int default 0, status text, why text, primary key(run, obj));
create table if not exists copies(obj text primary key, digest text);
create table if not exists pushes(run int, channel text, state text, primary key(run, channel));
"""


class Stop(Exception):
    """整次停下：Key、余额、上限、网络。"""

    def __init__(self, message, charged=0):
        super().__init__(message)
        self.charged = charged


class Miss(Exception):
    """这一个没取到。charged 是扣了多少，None 是还不知道。"""

    def __init__(self, message, code=None, charged=0):
        super().__init__(message)
        self.code, self.charged = code, charged


def T(chinese, english):
    return english if ENGLISH else chinese


def sign_up():
    return f"https://dataxapi.com/{T('zh/', '')}signin/?ref={SOURCE}"


def keys_page():
    return f"https://dataxapi.com/{T('zh/', '')}console/keys/?ref={SOURCE}"


def now():
    return time.time()


def stamp(value):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def clock(at, form=None):
    return datetime.fromtimestamp(at).strftime(form or T("%m-%d %H:%M", "%b %d %H:%M")) if at else T("时间不明", "time unknown")


def usd(value):
    return f"${Decimal(value).quantize(Decimal('0.0001')).normalize():f}"


def clean(value, size=80):
    """平台上的文字当数据用：去掉换行和会被群里当成格式、@人的符号。"""
    value = re.sub(r"\s+", " ", str(value or "")).strip().translate(str.maketrans("[]<>*`|", "【】＜＞＊＇｜"))
    return value if len(value) <= size else value[: size - 1] + "…"


def bare(value):
    """比标题用：只留字和数字，空格、标点、表情不算改。"""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", value or "")).lower()


class Stay(HTTPRedirectHandler):
    """不跟跳转：urllib 跳到别的域名也会带着 Key。"""

    def redirect_request(self, *_):
        return None


def http(url, headers=None, data=None, timeout=120):
    keyed = "Authorization" in (headers or {})
    try:
        with (build_opener(Stay).open if keyed else urlopen)(Request(url, data=data, headers=headers or {}), timeout=timeout) as response:
            return response.status, response.read()
    except HTTPError as error:
        with error:
            return error.code, error.read()


def has(word, text):
    """重点词在不在里面，不分大小写。英文按整词比，new 不会对上 news。"""
    return bool(re.search(T(re.escape(word), rf"(?<!\w){re.escape(word)}(?!\w)"), text, re.I))


def split(obj):
    return obj.split("|", 2)


def tag(platform, mode, text):
    return T(f"{platform} · {mode}「{clean(text, 30)}」", f"{PLATFORMS[platform]['英文'][0]} · {MODES[mode][0]} “{clean(text, 50)}”")


def ways(platform, mode):
    """一个关键词或账号怎么翻：(接口, [每一遍的固定参数])。"""
    way = PLATFORMS[platform]["搜索" if mode == "关键词" else "账号作品"]
    return (way, [{}]) if isinstance(way, str) else (way[0], list(way[1:]))


def called(platform, mode, ref):
    """查这个对象要带的参数。"""
    spec = PLATFORMS[platform]
    if mode == "关键词":
        return {"query": ref}
    return {spec.get("账号参数", "id") if not re.fullmatch(spec.get("账号按编号", "(?!)"), ref) else "id": ref}


def flat(text):
    return re.sub(r"\s+", "", text).lower()


HEADS = {flat(name + word): (platform, mode) for platform, spec in PLATFORMS.items() for name in (platform, *spec["英文"])
         for mode, words in MODES.items() for word in (mode, *words)}


def is_link(line):
    return "://" in line or ".com/" in line


def read_list(path):
    """名单：[设置] 里是 名字 = 值；[平台 盯法] 下面一行一个。返回 (设置, [(平台, 盯法, 那一行, 是否重点)])。"""
    global ENGLISH
    if not path.exists():
        if __package__:
            sys.exit(f"还没有名单 {path}。新建这个文件，写上要盯的，比如：\n\n[小红书 关键词]\n露营咖啡\n\n[抖音 账号]\nhttps://www.douyin.com/user/…\n\n"
                     f"No list at {path} yet. Create that file and name what to watch, for example:\n\n[TikTok accounts]\n@starbucks\n\n[X keywords]\nmatcha latte\n\n"
                     f"全部写法 / Everything it can hold: https://github.com/data-x-api/social-media-monitor#readme")
        sys.exit(f"还没有名单 {path.name}。从 examples/ 里复制一份改：cp examples/xiaohongshu.txt {path.name}\n"
                 f"No {path.name} yet. Copy one from examples/ and edit it: cp examples/tiktok.txt {path.name}")
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("gb18030")  # Windows 记事本的老编码
    heading = next((line for line in map(str.strip, text.splitlines()) if line[:1] in ("[", "【")), "")
    ENGLISH = bool(heading) and not re.search(r"[\u4e00-\u9fff]", heading)
    settings, rows, section = dict(SETTINGS), {}, None
    known = {**{flat(name): name for name in SETTINGS}, **{flat(name): zh for zh, name in SETTINGS_EN.items()}}
    known.update({flat(name + key): f"{platform} {zh}" for platform, spec in PLATFORMS.items() for name in (platform, *spec["英文"])
                  for key, zh in list(known.items()) if zh in PAGES})
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        head = re.fullmatch(r"[\[【](.*?)[\]】]", line)
        if head:
            name = flat(head[1])
            section = "设置" if name in ("设置", "settings") else HEADS.get(name)
            if not section:
                sys.exit(T(f"名单第 {number} 行看不懂：{line}。能写 [设置]，或 [平台 盯法]，比如 [小红书 关键词]。平台：{'、'.join(PLATFORMS)}；盯法：{'、'.join(MODES)}",
                           f"Line {number} of the list is not a heading I know: {line}. Write [settings] or [platform what], for example [TikTok accounts]. "
                           f"Platforms: {', '.join(s['英文'][0] for s in PLATFORMS.values())}; what: keywords, accounts, posts"))
            if section != "设置" and section[1] == "关键词" and "搜索" not in PLATFORMS[section[0]]:
                sys.exit(T(f"名单第 {number} 行：{section[0]}能盯账号和作品，不能盯关键词。它的搜索不按发布时间排，分不出哪条是新发的",
                           f"Line {number} of the list: {PLATFORMS[section[0]]['英文'][0]} can be watched by account and by post, not by keyword. Its search is not in order of time, so it cannot tell what is new"))
        elif section is None:
            sys.exit(T(f"名单第 {number} 行前面少了一行 [平台 盯法]，比如 [小红书 关键词]", f"Line {number} of the list needs a heading above it, for example [TikTok accounts]"))
        elif section == "设置":
            name, _, value = (part.strip() for part in line.partition("="))
            key = known.get(flat(name))
            if not key:
                sys.exit(T(f"名单第 {number} 行没有这个设置：{name}。能写的有：{'、'.join(SETTINGS)}", f"Line {number} of the list is not a setting: {name}. You can write: {', '.join(SETTINGS_EN.values())}"))
            try:
                settings[key] = value if key == "重点词" else type(SETTINGS[key.split(" ")[-1]])(value)
                if key != "重点词" and not 0 <= settings[key] < float("inf"):
                    raise ValueError
            except ValueError:
                sys.exit(T(f"名单第 {number} 行，{name} 要填数字，现在是：{value}", f"Line {number} of the list: {name} takes a number, not: {value}"))
        else:
            focus = re.search(r"\s*[\[【](?:重点|priority)[\]】]$", line, re.I)
            line = line[: focus.start()] if focus else line
            rows[(*section, line)] = bool(focus) or rows.get((*section, line), False)
    if not rows:
        sys.exit(T("名单里还没有要盯的对象", "The list has nothing to watch yet"))
    # 中文按空格也分；英文的词组里有空格，只按逗号分
    settings["重点词"] = [word.strip() for word in re.split(T(r"[,，、\s]+", r"[,，、]+"), settings["重点词"]) if word.strip()]
    return settings, [(*key, focus) for key, focus in rows.items()]


class Monitor:
    def __init__(self, path, again=False):
        self.settings, self.rows = read_list(path)
        self.again, self.run, self.started, self.stopped, self.prices, self.notes, self.missed, self.above = again, None, None, None, {}, {}, [], {}
        self.turn, self.workers = threading.Lock(), 1
        self.data = path.parent / "data"
        (self.data / "reports").mkdir(parents=True, exist_ok=True)
        self.lock = sqlite3.connect(self.data / "lock.db", timeout=0)  # 程序一退出，锁自动放开
        try:
            self.lock.execute("begin exclusive")
        except sqlite3.OperationalError:
            self.lock.close()
            sys.exit(T("另一次运行还没结束，等它跑完再来", "Another run has not finished yet, wait for it"))
        self.db = sqlite3.connect(self.data / "monitor.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()
        self.lock.close()

    def all(self, sql, *values):
        return self.db.execute(sql, values).fetchall()

    def one(self, sql, *values):
        return self.db.execute(sql, values).fetchone()

    # ---- 花钱的请求 ----------------------------------------------------------

    def free(self, path):
        """不收费的查询：价格、余额、一次调用的记录。"""
        for pause in (1, 3, 0):
            try:
                status, raw = http(BASE + path, self.headers(), timeout=60)
                return status, json.loads(raw)
            except (OSError, ValueError, HTTPException) as error:
                why = error
                time.sleep(pause)
        if "CERTIFICATE_VERIFY_FAILED" in str(why):
            raise Stop(T("这台电脑的 Python 没装根证书。Mac 上双击“应用程序/Python 3.x/Install Certificates.command”，再跑一次",
                         "This Python has no root certificates. On a Mac, open Applications/Python 3.x/Install Certificates.command, then run again"))
        raise Stop(T("连不上 DataXAPI，检查一下网络。没花钱，恢复后再跑一次就行", "Cannot reach DataXAPI. Check the network and run again; nothing was spent"))

    def headers(self):
        return {"Authorization": "Bearer " + os.environ.get("DATAXAPI_API_KEY", ""), "User-Agent": SOURCE, "X-Source": SOURCE}

    def load_prices(self):
        status, body = self.free("catalog/capabilities")
        try:
            self.prices = {c["id"]: Decimal(c["pricing"]["max_charge"]) for c in body["data"]["capabilities"] if c.get("pricing")}
        except (KeyError, TypeError):
            raise Stop(T("没读到价格目录，先不查。没花钱，过一会儿再跑", "Could not read the price list, so nothing was checked or spent. Run again in a while"))

    def price(self, endpoint):
        if endpoint not in self.prices:
            raise Miss(T("价格目录里现在没有这个接口，先不查", "This endpoint is not in the price list now, so it was not checked"))
        return self.prices[endpoint]

    def spent(self, column, value, but=""):
        """已扣的，加上还没收到回答、按最多算的。"""
        return sum((Decimal(r["charged"] or r["reserve"]) for r in self.all(f"select * from calls where {column}=? and key<>?", value, but)), Decimal(0))

    def month(self):
        """本月花了多少。没等到回答的还不知道扣没扣，另说，不混在里面。"""
        this = clock(now(), "%Y-%m")
        held = sum((Decimal(r["reserve"]) for r in self.all("select reserve from calls where month=? and state in ('sent','lost')", this)), Decimal(0))
        return usd(self.spent("month", this) - held) + (T(f"（另有最多 {usd(held)} 没等到回答，先占着上限）", f" (and at most {usd(held)} more that got no answer, held against the limit)") if held else "")

    def waiting(self, target):
        return self.one("select * from calls where target=? and state='sent'", target)

    def buy(self, target, endpoint, params, apply):
        """唯一花钱的地方。编号先存盘再发；上次没等到回答的，先用原来的编号取回来。
        扣费和数据在同一个事务里存，所以断在哪一步，重跑都接得上。"""
        call = self.waiting(target)
        if call and now() - call["sent"] > KEEP:
            with self.db:
                self.db.execute("update calls set run=? where key=?", (self.run, call["key"]))
                self.settle(call["key"], "lost", call["reserve"])
            call = None
        unsure = call is not None  # 上次发过，没等到回答
        if not call:
            call = {"key": str(uuid.uuid4()), "run": self.run, "month": clock(now(), "%Y-%m"), "target": target, "endpoint": endpoint,
                    "params": json.dumps(params, ensure_ascii=False), "reserve": str(self.price(endpoint)), "state": "sent", "charged": None, "sent": now()}
        call = {**dict(call), "run": self.run}
        for column, name in (("run", "每次最多花"), ("month", "每月最多花")):
            limit = Decimal(str(self.settings[name]))
            if self.spent(column, call[column], call["key"]) + Decimal(call["reserve"]) > limit:
                raise Stop(T(f"到了你设的“{name}”{usd(limit)}。想多查，把名单里的“{name}”调大再跑，查完的不重查，没查完的从最新一条看起",
                             f"reached your “{SETTINGS_EN[name]}”, {usd(limit)}. To check more, raise it in the list and run again: what is finished is not checked twice"))
        with self.db:
            self.db.execute("insert or replace into calls values(:key,:run,:month,:target,:endpoint,:params,:reserve,:state,:charged,:sent)", call)
        try:
            self.turn.release()  # 等回答的时候让别的对象先走；读写历史都在锁里
            try:
                body, charged = self.send(call, unsure)
            finally:
                self.turn.acquire()
        except (Miss, Stop) as error:
            if error.charged is not None:  # None：扣没扣还不知道，编号留着下次取回
                with self.db:
                    self.settle(call["key"], "failed", error.charged)
            raise
        with self.db:
            self.settle(call["key"], "done", charged)
            apply(call, body)

    def seen_in(self, call, body):
        """这份回答是哪一趟看到的。以前发出、现在才取回的旧回答，算发出那一趟的，不能当成刚看的。"""
        if call["sent"] >= self.started or not body["meta"].get("replayed"):
            return self.run
        return self.one("select max(id) n from runs where started<=?", call["sent"])["n"]

    def settle(self, key, state, charged):
        self.db.execute("update calls set state=?, charged=? where key=?", (state, str(charged), key))

    def send(self, call, unsure):
        """返回 (回答, 扣了多少)。unsure：这个编号有过没等到回答的时候，之后说“没扣费”的临时报错不算数，要等到它自己的结果。"""
        url = BASE + call["endpoint"].replace(".", "/") + "?" + urlencode(json.loads(call["params"]))
        headers = {**self.headers(), "Idempotency-Key": call["key"], "X-Max-Price": call["reserve"]}
        for left in (3, 2, 1, 0):
            try:
                body = json.loads(http(url, headers)[1])
                code = body["code"]
            except (OSError, ValueError, HTTPException, KeyError, TypeError):  # 断线、没收全、网关报错：扣没扣不知道，只能用原编号再要
                body, code = {}, None
            if code == "ok":
                return self.receipt(body, call)
            retry, charged = body.get("retry", "same_key"), body.get("charged")
            unsure = unsure or charged is None
            charged = None if unsure and retry != "no" else Decimal(str(body.get("amount") or call["reserve"])) if charged else 0
            stop = {
                "unauthorized": T(f"Key 不对，或者已经停用、过期。到这里看一下，再重新设 DATAXAPI_API_KEY：{keys_page()}",
                                  f"the key is wrong, disabled or expired. Look here, then set DATAXAPI_API_KEY again: {keys_page()}"),
                "account_suspended": T("这个 DataXAPI 账户已停用，写信到 support@dataxapi.com 问一下", "this DataXAPI account is suspended, write to support@dataxapi.com"),
                "insufficient_balance": T("余额不够了。充值后再跑一次，查完的不重查：", "not enough balance. Top up and run again, what is finished is not checked twice: ") + (body.get("top_up_url") or keys_page()),
                "key_budget_exceeded": T(f"这把 Key 自己的花费上限到了。到这里调：{keys_page()}", f"this key has reached its own spending limit. Change it here: {keys_page()}"),
                "cost_cap_exceeded": T("这个账户今天的额度用完了，明天再跑", "this account has used up its allowance for today, run again tomorrow"),
            }.get(code)
            if stop:
                raise Stop(stop, None if unsure else charged)
            if left and retry in ("yes", "once", "same_key") and not (retry == "once" and left < 3) and code != "uncharged_cost_limit":
                time.sleep(min(float(body.get("retry_after_seconds") or 3), 60))
                continue
            if charged is None:
                raise Miss(T("没等到回答。编号已经存好，下次先用它取回，不会多扣", "no answer came. The request number is kept, and the next run fetches the answer with it at no extra charge"), "no_answer", None)
            raise Miss({"not_found": T("查不到：不存在、设为私密或已经删了", "not found: it does not exist, is private or was deleted"), "invalid_params": T("编号或链接不对", "the ID or link is not right"),
                        "timeout": T("平台这次没来得及给，没扣费", "the platform did not answer in time, not charged"), "upstream_failed": T("这次没取到，没扣费", "nothing came this time, not charged"),
                        "max_price_exceeded": T("这次要花的比目录价多，没查。账号要贴主页链接，不能贴作品链接", "it would cost more than the listed price, so it was not checked. For an account give the profile link, not a post"),
                        }.get(code) or body.get(T("message_zh", "message")) or code, code, charged)

    def receipt(self, body, call):
        """这次扣了多少。重发取回来的写的是 0，要按请求号查当时扣的。"""
        try:
            charged = Decimal(str(body["meta"]["billing"]["amount"]))
            if not (charged.is_finite() and charged >= 0):
                raise ValueError
        except (KeyError, TypeError, ValueError, ArithmeticError):  # 没写扣了多少，才按上限记
            raise Miss(T("返回的内容不完整", "the answer was not complete"), "incomplete", Decimal(call["reserve"]))
        if body["meta"].get("replayed"):
            try:
                charged = Decimal(str(self.free(f"calls/{body['request_id']}")[1]["data"]["charged"]))
            except (Stop, KeyError, TypeError, ArithmeticError):
                raise Miss(T("取回来了，但没查到当时扣了多少，下次再取，不会多扣", "the answer came, but not what it cost; the next run fetches it again at no extra charge"), "no_answer", None)
        try:
            data = body["data"]
            whole = isinstance(data.get("item"), dict) or (isinstance(body["page"]["has_more"], bool) and all(isinstance(i, dict) for i in data["items"]))
        except (KeyError, TypeError, AttributeError):
            whole = False
        if not whole:  # 内容缺了，扣多少写着：按写着的记
            raise Miss(T("返回的内容不完整", "the answer was not complete"), "incomplete", charged)
        return body, charged

    # ---- 名单里的一行 → 编号 -------------------------------------------------

    def resolve(self, platform, mode, line):
        """不花钱：返回 (编号, 名字)；还不知道编号时返回 (None, 为什么)。"""
        if mode == "关键词":
            return line, line
        found = re.match(r"(?:编号|id)[:：]\s*(\S+)\s*([^｜|]*)", line, re.I)
        if found and mode == "账号":
            return found[1], found[2].strip()
        found = re.search(PLATFORMS[platform][mode + "编号"], line)
        if found:
            # 账号名不分大小写，编号分
            ref = called(platform, mode, found[1]).get("username", "").lower() if mode == "账号" else ""
            return ref or found[1], line[found.end():].strip() if found.start() == 0 else ""
        known = self.one("select * from names where platform=? and mode=? and line=?", platform, mode, line)
        if known and known["ref"]:
            return known["ref"], known["name"]
        if mode == "作品" and not is_link(line):
            return None, T("这一行要填作品的链接、分享文案或编号", "give the post's link, share text or ID")
        if mode == "账号" and ("链接找账号" if is_link(line) else "名字找账号") not in PLATFORMS[platform]:
            return None, T(f"换成{PLATFORMS[platform]['认号'][0]}", f"use {PLATFORMS[platform]['认号'][2]} instead")
        return None, self.notes.get((platform, mode, line)) or (known["note"] if known and (not self.again or known["run"] == self.run) else ASK)

    def look_up(self, platform, mode, line):
        """花一次钱把链接或名字换成编号，存下来以后不再查。名字对不上唯一一个就列出来让人选，不猜。"""
        spec, link = PLATFORMS[platform], is_link(line)

        def save(ref=None, name="", who="", note=None):
            self.db.execute("insert or replace into names values(?,?,?,?,?,?,?,?)", (platform, mode, line, ref, name, who, note, self.run))
            self.notes[platform, mode, line] = note

        def about(i):
            ext, fans = i.get("ext") or {}, (i.get("metrics") or {}).get("followers")
            parts = [{True: T("【有认证】", "verified"), False: T("没认证", "not verified")}.get(i.get("verified")), ext.get("owner_name") and T("主体 ", "owner ") + clean(ext["owner_name"], 40), clean(i.get("bio"), 40),
                     fans and T(f"粉丝 {fans}", f"{fans} followers"), i.get("username") and f"{spec['认号'][1]} {i['username']}", i.get("url")]
            return "｜".join(p for p in parts if p)

        def apply(call, body):
            if link:
                item = body["data"]["item"]
                who = item if mode == "作品" or call["endpoint"].endswith("users.get") else item.get("author") or {}
                if not who.get("id"):
                    save(note=T("这个链接里没读到编号，换一个链接", "no ID in this link, try another"))
                    return
                save(who["id"], who.get("name") or "", about(who) if mode == "账号" else "")
                if mode == "作品":
                    self.see_work(platform, who["id"], item, call, body)
                return
            found = {}
            for i in body["data"]["items"]:
                found.setdefault(i.get("id"), i)
            items = [i for ref, i in found.items() if ref]
            same = [i for i in items if (i.get("name") or "").strip().casefold() == line.casefold()]
            proved = [i for i in same if i.get("verified")]
            # 排第一、名字一样，而且只有它叫这个名字，或同名的里面只有它有认证，才算认准
            if same and same[0] is items[0] and (len(same) == 1 or (len(proved) == 1 and proved[0] is items[0])):
                save(items[0]["id"], items[0]["name"], about(items[0]))
                return
            note = T(f"搜到 {len(items)} 个号，拿不准是哪个。最省事：把名单里这一行换成{spec['认号'][0]}。或者从下面挑一个，整行贴过去换掉它：",
                     f"{len(items)} accounts found, and it is not certain which one you mean. Easiest: put {spec['认号'][2]} on this line instead. Or paste one of these over it:")
            for i in items[:6] + [i for i in items[6:] if i in proved]:
                note += f"\n    {T('编号', 'id')}:{i['id']} {clean(i.get('name'), 30)}" + "｜" * bool(about(i)) + about(i)
            save(note=note if items else T(f"没搜到这个名字，换成{spec['认号'][0]}试试", f"no account by this name, try {spec['认号'][2]}"))

        try:
            self.buy(f"{platform}|找{mode}|{line}", spec["作品详情" if mode == "作品" else "链接找账号" if link else "名字找账号"],
                     {"url" if link else "query": line}, apply)
        except Miss as miss:
            self.notes[platform, mode, line] = str(miss)
            if miss.code in GONE:
                with self.db:
                    save(note=T(f"{miss}。改好这一行再跑", f"{miss}. Fix this line and run again"))
        self.say(tag(platform, mode, line), T("对上了", "found") if not self.notes.get((platform, mode, line)) else T("没对上，日报里有说明", "not settled, see the report"), f"{platform}|找{mode}|{line}")

    def who(self, obj):
        """这个账号是谁：认证、主体或简介、主页。"""
        platform, mode, ref = split(obj)
        known = self.one("select who from names where platform=? and mode=? and ref=? and who<>''", platform, mode, ref)
        pasted = next((line.partition("｜")[2] for p, m, line, _ in self.rows if (p, m) == (platform, mode) and ref in line), "")
        return known["who"] if known else pasted or self.home(platform, ref) or T(f"编号 {ref}", f"ID {ref}")

    def home(self, platform, ref):
        """账号主页的网址；没有网页的平台是空的。"""
        spec = PLATFORMS[platform]
        page = spec.get("主页", "").format(ref)
        return page.replace("/@", "/channel/") if re.fullmatch(spec.get("账号按编号", "(?!)"), ref) else page

    # ---- 看到一条作品 --------------------------------------------------------

    def same_copy(self, obj, items, at):
        """第一页是不是和上次拿到的一模一样。两天内发的、有人看的帖子，数字不会一点不动，动都没动就是旧的一份。"""
        count = lambda i, m: (i.get("metrics") or {}).get(m) or 0
        digest = hashlib.sha256(json.dumps([(i["id"], i.get("metrics")) for i in items], sort_keys=True).encode()).hexdigest()
        old = self.one("select digest from copies where obj=?", obj)
        self.db.execute("insert or replace into copies values(?,?)", (obj, digest))
        return bool(old) and old["digest"] == digest and any(
            (stamp(i.get("published_at")) or 0) > at - 2 * DAY and (count(i, "likes") >= 50 or count(i, "views") >= 1000) for i in items)

    def order(self, obj, state, items, number, turned):
        """从新到旧的列表没给发布时间时，看它排在谁的上面、谁的下面，认出是新发还是早就有的。
        返回每条最晚是什么时候发的（不知道是 None），和没见过又没时间的那些算哪一类。"""
        base, line, latest, kinds = state.get("base"), state.get("line") or state.get("base"), [], {}
        seen = [self.one("select published, kind from hits join posts using(platform,id) where obj=? and id=?", obj, i["id"]) for i in items]
        for item, old in zip(items, seen):
            latest.append(stamp(item.get("published_at")) or (old and (old["published"] or (base if old["kind"] == "起点" else line))) or None)
        above = self.above.get((obj, number)) if turned else None
        for at, item in enumerate(items):
            if latest[at]:
                above = latest[at]
            elif base and above and above <= line:
                kinds[item["id"]], latest[at] = "起点" if above <= base else "补录", above
            elif base:
                below = next((n for n in range(at + 1, len(items)) if latest[n]), None)
                if below is not None and (seen[below] or latest[below] > line):
                    kinds[item["id"]] = "新发"
        self.above[obj, number] = above
        return latest, kinds

    def see(self, obj, state, item, source, at, run, placed=None):
        """state 是这个对象在这一页之前的样子。编号没见过、发布时间又晚于它上次查完，才算新发。"""
        platform, mode, _ = split(obj)
        pid, published = item["id"], stamp(item.get("published_at"))
        title = item.get("title") or item.get("text") or ""
        line, base = state.get("line"), state.get("base")
        first = self.db.execute("insert or ignore into hits values(?,?,?)", (obj, platform, pid)).rowcount
        old = self.one("select * from posts where platform=? and id=?", platform, pid)
        if mode == "作品" or base is None or (published and published <= base):
            kind = "起点"  # 开始盯之前就有的，哪天看到都只记下来
        elif published is None:
            kind = "起点" if not line and state.get("start") == base else placed or "时间不明"  # 第一次盯分两遍看时，第二遍也还是起点
        else:
            kind = "新发" if published > (line or base) else "补录"
        author, url = (item.get("author") or {}).get("name"), item.get("url")
        url = url if re.match(r"https?://", url or "") else None
        focus = bool(obj in self.focus or any(has(word, f"{title} {item.get('text') or ''}") for word in self.settings["重点词"]))
        if old is None:
            self.db.execute("insert into posts(platform,id,title,author,url,published,kind,run,seen,focus) values(?,?,?,?,?,?,?,?,?,?)",
                            (platform, pid, title, author, url, published, kind, self.run, self.run, focus))
        else:
            self.db.execute("update posts set title=?, author=coalesce(?,author), url=coalesce(?,url), published=coalesce(?,published), seen=?, focus=max(focus,?)"
                            " where platform=? and id=?", (title or old["title"], author, url, published, self.run, focus, platform, pid))
            rank = ("新发", "时间不明", "补录", "起点")
            # 别的对象把它当起点记过、但对这个对象是新的，照样报；已经报过的不再报。
            # 记起点时没给时间、现在给的时间比开始盯还晚：那时是预告（YouTube 首播），现在才真发出来。
            late = old["published"] is None and published and old["kind"] == "起点" and kind in ("新发", "补录")
            if late or first and rank.index(kind) < rank.index(old["kind"]) and (old["run"] == self.run or (kind, old["kind"]) == ("新发", "起点")):
                self.db.execute("update posts set kind=?, run=? where platform=? and id=?", (kind, self.run, platform, pid))
        field = "标题" if item.get("title") else "正文"
        self.title(platform, pid, f"{source} {field}", title if field == "标题" else title[:600])
        if mode == "作品" or not (PLATFORMS[platform].get("列表会滞后") and self.followed(platform, pid)):  # 单独盯着的只记单查的数，不和列表混着比
            self.count(platform, pid, item.get("metrics"), at, run)

    def followed(self, platform, pid):
        return bool(self.one("select 1 from hits where obj=?", f"{platform}|作品|{pid}"))

    def title(self, platform, pid, source, title):
        """只拿同一个接口前后两次的标题比：不同接口给的写法本来就不一样。没标题的比正文开头，[亲亲] 这种表情有时给有时不给，链接有时短有时长，都不算。"""
        if PLATFORMS[platform].get("标题只看单查") and not source.startswith(PLATFORMS[platform]["作品详情"]):
            return
        head = lambda t: bare(t) if source.endswith("标题") else bare(re.sub(r"\[[^\[\]\s]{1,8}\]|https?://[\x21-\x7e]+…?", "", t))[:45]
        if not head(title):
            return
        old = self.one("select title from titles where platform=? and id=? and source=?", platform, pid, source)
        if old and head(old["title"]) != head(title):
            self.db.execute("insert into changes values(?,?,?,?,?) on conflict(run,platform,id) do update set new=excluded.new", (self.run, platform, pid, old["title"], title))
        self.db.execute("insert or replace into titles values(?,?,?,?)", (platform, pid, source, title))

    def count(self, platform, pid, metrics, at, run):
        metrics = metrics or {}
        metrics = {**metrics, "shares": metrics.get("shares") if metrics.get("shares") is not None else metrics.get("reposts")}  # 微博、X 的转发叫 reposts
        hidden = PLATFORMS[platform].get("零当没给", ())
        values = [v if isinstance(v, int) and not isinstance(v, bool) and (v or m not in hidden) else None for m, v in ((m, metrics.get(m)) for m in METRICS)]
        if any(v is not None for v in values):  # 平台没给的留空，不当 0
            self.db.execute("insert into stats values(?,?,?,?,?,?,?,?,?) on conflict(platform,id,run) do update set at=excluded.at, "
                            + ", ".join(f"{m}=coalesce(excluded.{m},{m})" for m in METRICS), (platform, pid, run, at, *values))

    # ---- 查一个对象 ----------------------------------------------------------

    def mark(self, obj, status, why="", pages=0, items=0):
        self.db.execute("insert into checks values(?,?,?,?,?,?) on conflict(run,obj) do update set pages=pages+excluded.pages, items=max(items,excluded.items),"
                        " status=excluded.status, why=excluded.why", (self.run, obj, pages, items, status, why))

    def pages(self, obj):
        return (self.one("select pages from checks where run=? and obj=?", self.run, obj) or {"pages": 0})["pages"]

    def state(self, obj):
        return dict(self.one("select * from objects where obj=?", obj) or {"misses": 0})

    def recent(self, at):
        """这一趟里查的，或者没过“几小时内不重查”。"""
        return bool(at) and ((self.run and at >= self.started) or (not self.again and now() - at < self.settings["几小时内不重查"] * HOUR))

    def fresh(self, obj):
        return self.recent(self.state(obj).get("done")) and not self.waiting(obj)

    def check(self, obj, name):
        """查一个对象。每一步存完才走下一步。"""
        platform, mode, ref = split(obj)
        with self.db:
            self.db.execute("insert or ignore into objects(obj) values(?)", (obj,))
            self.db.execute("update objects set tried=?, name=coalesce(nullif(?,''),name) where obj=?", (now(), name, obj))
            if not self.fresh(obj) and self.state(obj)["misses"] >= 2 and not self.again:
                self.mark(obj, "没查", T("连着两次查不到（不存在、设为私密或已经删了），先停查了。确认还在，加 --again 跑一次；不要了，就从名单里删掉",
                                           "not found twice running (it does not exist, is private or was deleted), so it is no longer checked. If it is still there, run once with --again; if you are done with it, take it off the list"))
                return
        try:  # 刚查过的，里面一步都不走
            (self.check_work if mode == "作品" else self.check_pages)(obj, platform, mode, ref)
        except Miss as miss:
            with self.db:
                self.db.execute("update objects set misses=misses+? where obj=?", (miss.code in GONE, obj))
                self.mark(obj, "没查全", str(miss))
            if miss.code in LATER:
                self.missed.append((obj, name))
        with self.db:
            self.db.execute("insert or ignore into checks(run,obj,status,why) values(?,?,'刚查过','')", (self.run, obj))

    def limit(self, platform, mode):
        """最多翻几页。前面写了平台名的，只管那个平台；查两遍的多给一页。"""
        name = mode + "最多翻几页"
        return max(1, self.settings.get(f"{platform} {name}", self.settings[name])) + len(ways(platform, mode)[1]) - 1

    def steady(self, platform, mode, item):
        """搜索给的编号会变的平台：同一个账号、同一秒发的算同一条，关键词和账号两边都看到也只算一条。"""
        name, at = (item.get("author") or {}).get("name"), item.get("published_at")
        made = "s" + hashlib.sha1(f"{name}|{at}".encode()).hexdigest()[:20]
        if mode == "账号":
            return made if self.one("select 1 from posts where platform=? and id=?", platform, made) else item["id"]
        known = self.one("select id from posts where platform=? and author=? and published=?", platform, name, stamp(at))
        return known["id"] if known else made

    def check_pages(self, obj, platform, mode, ref):
        spec = PLATFORMS[platform]
        endpoint, passes = ways(platform, mode)
        limit = self.limit(platform, mode)
        overlap = spec.get(mode + "往前看", OVERLAP[mode])

        def begins(state):
            """是不是第一次盯：只记起点，每一遍看一页就够。"""
            return not state["line"] and (not state["base"] or state["start"] == state["base"])

        def turn(state):
            """该翻哪一页：(第几遍, 翻页标记, 请求参数)。第一次盯关键词只要一页当起点，用最后一遍。"""
            number, _, cursor = (state["cursor"] or "").rpartition(":")
            number = int(number) if number else len(passes) - 1 if mode == "关键词" and begins(state) else 0
            return number, cursor, {**passes[number], **called(platform, mode, ref), **({"cursor": cursor} if cursor else {})}

        def apply(call, body):
            state, page = self.state(obj), body["page"]
            number, turned, params = turn(state)
            run = self.seen_in(call, body)
            kind, last = passes[number].get("type"), number == len(passes) - 1
            kind = kind if kind not in ("short", "video") else None  # YouTube 的 Shorts 返回里也叫 video
            items = [i for i in body["data"]["items"] if i.get("id") and i.get("type") in (None, kind or i.get("type"))]
            if spec.get("搜索编号会变"):
                items = [{**i, "id": self.steady(platform, mode, i)} for i in items]
            at, since = stamp(body["meta"].get("fetched_at")) or now(), None if begins(state) else state["line"] or state["base"]
            if run != self.run or json.loads(call["params"]) != params:
                for item in items:  # 以前没等到的那一页：内容收下，这一趟照样从最新一条看起
                    self.see(obj, state, item, call["endpoint"], at, run)
                return
            if not state["cursor"]:
                state.update(start=at, flaw=None)
                self.db.execute("delete from looked where obj=?", (obj,))
            again = spec.get("列表会滞后") and mode == "账号" and not turned and self.same_copy(obj, items, at)
            newest = self.one("select max(published) p from hits join posts using(platform,id) where obj=?", obj)["p"]
            latest, kinds = self.order(obj, state, items, number, turned) if spec.get("按先后认时间") else ([stamp(i.get("published_at")) for i in items], {})
            for item in items:
                self.see(obj, state, item, call["endpoint"], at, run, kinds.get(item["id"]))
                self.db.execute("insert or ignore into looked values(?,?)", (obj, item["id"]))
            count = self.one("select count(*) n from looked where obj=?", obj)["n"]
            cursor = page.get("next_cursor") if page["has_more"] else None
            lost = sum(w.get("count") or 1 for w in body.get("warnings") or [] if w.get("code") == "items_dropped") + sum(not i.get("id") for i in body["data"]["items"])
            if again:
                state["flaw"] = T("平台给的还是上次那一份，数字都没动，之后新发的还不在里面", "the platform gave the same copy of the list as last time, with every number unchanged; anything posted since is not in it yet")
            elif lost:
                state["flaw"] = T(f"平台这次少给了 {lost} 条", f"the platform left out {lost} this time")
            elif page["has_more"] and not (cursor and body["data"]["items"]):
                state["flaw"] = T("平台说后面还有，但没给全", "the platform said there was more but did not give it")
            elif last and not turned and not (count if mode == "账号" else items) and newest and (mode == "账号" or newest > at - 5 * DAY):
                state["flaw"] = T("这次一条都没给，但以前明明有", "nothing came this time, though there were posts before")
            # 翻到哪一刻了：账号从新到旧，看最后一条非置顶的；搜索偶尔夹一条老的，看这一页中间那条
            dated = [p for i, p in zip(items, latest) if p and not i.get("is_pinned")]
            reach = (max(dated) if spec.get("排得不严") else dated[-1] if mode == "账号" else sorted(dated)[len(dated) // 2]) if dated else None
            met = (last or mode == "账号") and (since is None or bool(reach) and reach < since - overlap)
            ended = last and (met or not cursor) or bool(again)
            # 平台少给，可能下次就补上，先不算查全；连着两次都少，就是那一条本来就给不全，进度推到上一趟开始的时候，
            # 这样每段时间至少看过两遍，日报里写明少了
            before = self.one("select why, started from checks join runs on runs.id=run where obj=? and run<? and pages>0 order by run desc", obj, self.run)
            short = bool(state["flaw"] and SHORT.search(state["flaw"]) and before and SHORT.search(before["why"]))
            whole, full = ended and (short or not state["flaw"]), not ended and self.pages(obj) + 1 >= limit
            after = None if ended else f"{number}:{cursor}" if cursor and not met else f"{number + 1}:"
            if whole and since is None:
                why = T(f"看了最新的 {count} 条，当起点", f"read the latest {count}, the starting point") if count else T("一条内容都没有，核对一下名单里这一行", "nothing there, check this line of the list")
            elif whole and short:
                why = T(f"看了 {count} 条。{state['flaw']}，上次也是，看不出是哪条", f"read {count}. {state['flaw'].capitalize()}, as it did last time, and does not say which")
            elif whole and mode == "账号":
                why = T(f"看了 {count} 条，查全了", f"read {count}, complete")
            elif whole:
                why = T(f"看了 {count} 条，接上了上次（{clock(since)}）", f"read {count}, back to the last check ({clock(since)})") if met else T(f"搜索给的 {count} 条都看了", f"read all {count} the search gave")
                if at - since > 7 * DAY and passes[-1].get("published_within"):
                    why += T(f"。离上次 {(at - since) / DAY:.0f} 天，搜索只看近一周，更早的没看到", f". The last check was {(at - since) / DAY:.0f} days ago and this search covers the past week, so what came before is missing")
            elif full:
                why = T(f"翻满 {limit} 页，还没接上上次（{clock(since)}）", f"hit the {limit}-page limit before reaching the last check ({clock(since)})")
                if reach and state["start"] > reach:  # 照这几页的疏密，估一下要翻几页
                    need = max(-int(-limit * (state["start"] - since + overlap) // (state["start"] - reach)), limit + 1) - len(passes) + 1
                    pages = T(f"要接上大约得翻 {need} 页，想看全就把“{mode}最多翻几页”调大", f"It would take about {need} pages: to see everything, raise “{SETTINGS_EN[mode + '最多翻几页']}”")
                    if reach < since:  # 上次查完以后的都看到了，差的是再往前多看的那一段
                        why = T(f"翻满 {limit} 页，看到 {clock(reach)}。有的内容会晚些才出现，上次查完（{clock(since)}）之前的 {overlap // HOUR} 小时也要看一遍，这段还没看完。{pages}",
                                f"hit the {limit}-page limit at {clock(reach)}. Some posts show up late, so the {overlap // HOUR} hours before the last check ({clock(since)}) are read again, and that part is not finished. {pages}")
                    else:
                        why += T(f"，只连着看到 {clock(reach)}。{pages}", f"; read back to {clock(reach)} only. {pages}")
            else:
                why = state["flaw"] if ended else T("查到一半断了", "cut off half way")
            # 进度只在查全时推进，推进到看第一页的时刻。翻页标记只留给这一趟断了重跑用，翻完、翻满都扔掉
            self.db.execute("update objects set base=coalesce(base,?), line=?, start=?, cursor=?, flaw=?, done=?, misses=0, name=coalesce(name,?) where obj=?", (
                at, max(before["started"], state["line"] or 0) if whole and short else state["start"] if whole else state["line"], None if ended or full else state["start"], None if full else after, state["flaw"],
                max(call["sent"], self.started) if whole else state["done"], next((i["author"].get("name") for i in items if mode == "账号" and i.get("author")), None), obj))
            self.mark(obj, "查全" if whole else "没查全", why, 1, count)

        if not self.pages(obj):  # 这一趟还没看过它：以前留下的翻页标记不算数，从最新一条看起
            with self.db:
                self.db.execute("update objects set cursor=null, start=null, flaw=null where obj=?", (obj,))
        restarted = False
        while not self.fresh(obj):
            state = self.state(obj)
            if self.pages(obj) and not state["start"]:
                return  # 这一趟翻完了，只是没翻全，留给下次
            try:
                self.buy(obj, endpoint, turn(state)[2], apply)
            except Miss as miss:
                if restarted or not str(miss.code).startswith("cursor_"):
                    raise
                restarted = True  # 翻页标记过期了：从头翻，见过的不会重复报
                with self.db:
                    self.db.execute("update objects set cursor=null where obj=?", (obj,))

    def see_work(self, platform, ref, item, call, body):
        """作品第一次查详情。数字另有接口的，详情里的数字不用，免得前后不是一回事。"""
        spec = PLATFORMS[platform]
        metrics = item.get("metrics") if spec["作品数字"] == spec["作品详情"] else None
        self.see(f"{platform}|作品|{ref}", {}, {**item, "id": ref, "metrics": metrics}, call["endpoint"],
                 stamp(body["meta"].get("fetched_at")) or now(), self.seen_in(call, body))

    def check_work(self, obj, platform, mode, ref):
        spec = PLATFORMS[platform]

        def done(at):
            self.db.execute("insert or ignore into hits values(?,?,?)", (obj, platform, ref))
            self.db.execute("update objects set done=?, misses=0, name=(select title from posts where platform=? and id=?) where obj=?", (at, platform, ref, obj))
            self.mark(obj, "查全", "", 0, 1)

        def apply(call, body):
            item = body["data"]["item"]
            if call["endpoint"] == spec["作品详情"]:
                self.see_work(platform, ref, item, call, body)
            else:
                self.count(platform, ref, item.get("metrics"), stamp(body["meta"].get("fetched_at")) or now(), self.seen_in(call, body))
                self.db.execute("update posts set seen=? where platform=? and id=?", (self.run, platform, ref))
            if call["endpoint"] == spec["作品数字"] and self.seen_in(call, body) == self.run:  # 取回的是旧数字就再查一次
                done(max(call["sent"], self.started))

        while not self.fresh(obj):
            post = self.one("select * from posts where platform=? and id=?", platform, ref)
            counted = self.one("select at from stats where platform=? and id=? and run=?", platform, ref, self.run)
            if post and counted and not self.waiting(obj) and not spec.get("作品单查"):  # 这次的列表里已经有它的数字，不再花钱查
                with self.db:
                    done(max(now(), self.started))
                return
            self.buy(obj, spec["作品数字" if post else "作品详情"], {"url": post["url"]} if spec.get("作品按链接") else {"id": ref}, apply)

    def extras(self):
        """标了重点的新内容，各补一次：公众号补阅读数，小红书账号的笔记补能打开的链接。"""
        due = []
        for platform, spec in PLATFORMS.items():
            endpoint, need = spec.get("重点补", (None, None))
            hours = self.settings["公众号阅读数等几小时"] if need == "views" else 0
            due += [(platform, endpoint, dict(post)) for post in self.all(
                "select * from posts where platform=? and focus=1 and extra=0 and kind='新发' and published between ? and ? order by published",
                platform, now() - 7 * DAY, now() - hours * HOUR) if need == "views" or not post["url"]]
        return due

    def add_extra(self, platform, endpoint, post):
        pid = post["id"]

        def apply(call, body):
            item = body["data"]["item"]
            self.count(platform, pid, item.get("metrics"), stamp(body["meta"].get("fetched_at")) or now(), self.run)
            self.db.execute("update posts set extra=?, url=coalesce(?,url) where platform=? and id=?", (self.run, item.get("url"), platform, pid))

        try:
            self.buy(f"{platform}|重点|{pid}", endpoint, {"url": post["url"]} if PLATFORMS[platform].get("作品按链接") else {"id": pid}, apply)
        except Miss as miss:
            if miss.code in GONE:
                with self.db:
                    self.db.execute("update posts set extra=-1 where platform=? and id=?", (platform, pid))

    # ---- 一次运行 ------------------------------------------------------------

    def targets(self):
        """名单 → [(对象, 名字)]；还没有编号的进 self.unknown。"""
        self.focus, self.unknown, rows = set(), [], {}
        for platform, mode, line, focus in self.rows:
            ref, name = self.resolve(platform, mode, line)
            if ref:
                obj = f"{platform}|{mode}|{ref}"
                rows[obj] = rows.get(obj) or name
                self.focus |= {obj} if focus else set()
            else:
                self.unknown.append((platform, mode, line, name))
        return list(rows.items())

    def label(self, obj):
        platform, mode, ref = split(obj)
        return tag(platform, mode, self.state(obj).get("name") or ref)

    def say(self, label, text, target):
        """查完一个说一声，免得屏幕上半天没动静。"""
        cost = sum((Decimal(r["charged"] or 0) for r in self.all("select charged from calls where run=? and target=?", self.run, target)), Decimal(0))
        print(f"{clock(now(), '%H:%M:%S')} {label}" + T(f"：{text}｜", f": {text} | ") + usd(cost), flush=True)

    def each(self, jobs):
        """互不相关的几件事同时做。每件只在等回答时让出锁；有一件要整次停，还没开始的就不查了。"""
        def work(job):
            with self.turn:
                try:
                    if not self.stopped:
                        job()
                except Stop as stop:
                    self.stopped = self.stopped or str(stop)
                except BaseException:
                    self.stopped = self.stopped or T("程序出错了", "the program failed")
                    raise

        pool = ThreadPoolExecutor(self.workers)
        going = [pool.submit(work, job) for job in jobs]
        wait(going)
        pool.shutdown()
        for one in going:
            one.result()

    def idle(self):
        """刚查过、没有欠着的事，就不开新的一次。"""
        targets = self.targets()
        asked = all(note != ASK for *_, note in self.unknown)
        return not self.again and asked and bool(targets) and all(self.fresh(obj) for obj, _ in targets) and not self.extras()

    def go(self):
        """开一次；上次没走到写日报就断了的，接着那一次走。返回这次写的日报。"""
        files, old = [], self.one("select * from runs where state='open'")
        if old:
            self.run, self.started = old["id"], old["started"]
            if now() - self.started > RESUME:  # 断了太久：查到的先出一份，再开新的一次
                self.stopped = T("这一次查到一半断了，没查完的在下一份日报里从头查", "this run was cut off half way; the rest is checked from the newest post in the next report")
                files.append(self.save_report([obj for obj, _ in self.targets()]))
                old = None
        if not old:
            self.started, name, same = now(), clock(now(), "%Y-%m-%d_%H%M"), 0
            while self.one("select 1 from runs where file=?", name + (f"-{same}" if same else "")):
                same += 1
            with self.db:
                self.run = self.db.execute("insert into runs(started,state,file) values(?,'open',?)", (self.started, name + (f"-{same}" if same else ""))).lastrowid
        self.stopped = None
        try:
            self.load_prices()
            rate = (self.free("account")[1].get("data") or {}).get("rate") or {}
            self.workers = max(1, min(WORKERS, rate.get("concurrent") or 1))
        except Stop as stop:
            self.stopped = str(stop)
        self.targets()
        asks = [u[:3] for u in self.unknown if u[3] == ASK]
        if not self.stopped:
            print(T(f"名单上 {len(self.rows)} 个，最多同时查 {self.workers} 个，要几分钟。中途断了就马上原样再跑一次，半小时内会接着查。",
                    f"{len(self.rows)} on the list, up to {self.workers} at a time; it takes a few minutes. If it is cut off, run the same command again right away: within half an hour it picks up where it stopped."), flush=True)
        self.each([lambda ask=ask: self.look_up(*ask) for ask in asks])
        if self.stopped:
            self.notes.update({ask: self.notes.get(ask) or T("停在它前面了", "the run stopped before it") for ask in asks})
        targets = self.targets()

        def check(obj, name):
            self.check(obj, name)
            row = self.one("select * from checks where run=? and obj=?", self.run, obj)
            self.say(self.label(obj), row["why"] or T(row["status"].replace("查全", "查到了"), {"查全": "found", "刚查过": "checked a short while ago"}.get(row["status"], "not finished")), obj)

        # 作品放最后：列表里已经有数字的就不用单查。其余先查最久没查的，免得上限总卡住同几个。
        order = sorted(targets, key=lambda t: self.state(t[0]).get("tried") or 0)
        for works in (False, True):
            self.each([lambda t=t: check(*t) for t in order if (split(t[0])[1] == "作品") == works])
        missed, self.missed = self.missed, []
        self.each([lambda t=t: check(*t) for t in missed])
        self.each([lambda extra=extra: self.add_extra(*extra) for extra in self.extras()])
        if self.stopped:
            with self.db:
                for obj, name in targets:
                    self.db.execute("insert or ignore into objects(obj,name) values(?,nullif(?,''))", (obj, name))
                    self.db.execute("insert or ignore into checks(run,obj,status,why) values(?,?,'没查',?)", (self.run, obj, T("停在它前面了", "the run stopped before it")))
        return files + [self.save_report([obj for obj, _ in targets])]

    def unfinished(self):
        """这一趟有没有没查完的，或者名单里还没对上的。有就不算成功，只看退出码的定时任务也知道没查齐。"""
        return bool(self.unknown or self.one("select 1 from checks where run=? and status in ('没查全','没查')", self.run))

    def save_report(self, order):
        """先把日报写到本地，再把这次标成写完；推送在后面，推不出去只重推。"""
        markdown, push, table = self.report(order)
        name = self.one("select file from runs where id=?", self.run)["file"]
        folder = self.data / "reports"
        for suffix, content in ((".csv", table), (".md", markdown)):
            temp = folder / (name + suffix + ".tmp")
            temp.write_bytes(content.encode("utf-8-sig" if suffix == ".csv" else "utf-8"))
            os.replace(temp, folder / (name + suffix))
        with self.db:
            self.db.execute("update runs set state='saved', push=? where id=?", (push, self.run))
            self.db.executemany("insert into pushes values(?,?,'等')", [(self.run, c) for c in CHANNELS if os.environ.get(CHANNELS[c][0])])
        return folder / (name + ".md")

    # ---- 日报 ----------------------------------------------------------------

    def growth(self, platform, pid):
        """这次和上一次有效记录比：[(指标, 从, 到, 隔几秒)]。缺的数跳过。
        列表会滞后的平台，隔得太近的两次说不准是几分钟里涨的，往前找隔得够久的那次比；单独盯的作品是单查的，不受影响。"""
        lag = 0 if self.followed(platform, pid) else PLATFORMS[platform].get("列表会滞后", 0)
        rows = self.all("select * from stats where platform=? and id=? and run<=? order by run desc", platform, pid, self.run)
        if not rows or rows[0]["run"] != self.run:
            return []
        pairs = [(m, next((r for r in rows[1:] if r[m] is not None and rows[0]["at"] - r["at"] >= lag), None)) for m in METRICS if rows[0][m] is not None and m not in PLATFORMS[platform].get("不比", ())]
        return [(m, r[m], rows[0][m], rows[0]["at"] - r["at"]) for m, r in pairs if r and rows[0]["at"] > r["at"]]

    def report(self, order):
        """返回 (Markdown 日报, 推到群里的, 表格)。"""
        run, checks = self.run, {r["obj"]: r for r in self.all("select * from checks where run=?", self.run)}
        labels = {obj: self.label(obj) for obj in [*order, *checks]}
        rank, blocks = {obj: i for i, obj in enumerate(labels)}, {obj: {} for obj in labels}
        changes = {(r["platform"], r["id"]): r for r in self.all("select * from changes where run=?", run)}
        news, rises, tally, rows = [], [], dict.fromkeys(("新发", "涨得快", "改了标题", "补录", "时间不明"), 0), []
        heat = {}  # 日报里的一行 -> 多热。群里放不下全部时，先留热的

        def word(platform, m):
            if (platform, m) == ("公众号", "views"):
                return T("阅读", "reads")
            return T(METRICS[m], "reposts" if m == "shares" and platform in ("微博", "X") else METRICS_EN[m])

        def much(platform, m, value):
            return T("10 万+", "100,000+") if (platform, m) == ("公众号", "views") and value > 100000 else T(f"{value}", f"{value:,}")

        def show(platform, some):
            return T(" ", ", ").join(T(f"{word(platform, m)} {much(platform, m, n)}", f"{much(platform, m, n)} {word(platform, m)[:-1] if n == 1 else word(platform, m)}") for m, n in some)

        def moved(platform, some):
            return T("，", ", ").join(f"{word(platform, m)} {much(platform, m, a)} → {much(platform, m, b)}" for m, a, b, _ in some)

        def span(seconds):
            unit = lambda n, zh, en: T(f"{n} {zh}", f"{n} {en}" + "s" * (n != "1"))
            if seconds < HOUR:
                return unit(f"{max(1, int(seconds // 60))}", "分钟", "minute")
            return unit(f"{seconds / HOUR:.0f}", "小时", "hour") if seconds < 48 * HOUR else unit(f"{seconds / DAY:.1f}".replace(".0", ""), "天", "day")

        within = lambda seconds, what: T(f"{span(seconds)}里 {what}", f"{what} in {span(seconds)}")
        quote, bar = (lambda title: T(f"《{title}》", f"“{title}”")), T("｜", " | ")

        for post in self.all("select * from posts where seen=? or run=? or extra=? order by published desc", run, run, run):
            platform, pid = post["platform"], post["id"]
            found = sorted((h["obj"] for h in self.all("select obj from hits where platform=? and id=?", platform, pid) if h["obj"] in rank), key=rank.get)
            if not found:
                continue
            title, block, mode = clean(post["title"]) or T("（没有标题）", "(no text)"), blocks[found[0]], split(found[0])[1]
            stats = self.one("select * from stats where platform=? and id=? and run=?", platform, pid, run)
            numbers = show(platform, [(m, stats[m]) for m in METRICS if stats and stats[m] is not None])
            home = next((self.home(platform, split(o)[2]) for o in found if split(o)[1] == "账号"), "")
            link = f"[{title}]({post['url']})" if post["url"] else title + T(f"（[主页]({home})）", f" ([profile]({home}))") if home else title
            link += f"{bar}{clean(post['author'], 20)}" if post["author"] and mode != "账号" else ""
            moves = self.growth(platform, pid)
            kinds = []

            def add(kind, line, hot=0):
                block.setdefault(kind, []).append(line)
                heat[line] = hot
                if kind in tally:
                    tally[kind] += 1
                    kinds.append(kind)

            acts = [(m, stats[m]) for m in ("likes", "comments", "favorites", "shares") if stats and stats[m]]
            hot = sum(n for _, n in acts)
            if post["run"] == run and post["kind"] != "起点":
                also = bar + T("也在 ", "also in ") + T("、", ", ").join(labels[o] for o in found[1:]) if len(found) > 1 else ""
                add(post["kind"], f"- {clock(post['published'])} {link}{bar + numbers if numbers else ''}{also}", hot)
                if post["kind"] == "新发" and post["focus"]:
                    told = show(platform, acts)
                    news.append((any(o in self.focus for o in found), hot, post["published"], labels[found[0]], quote(title) + (T(f"（{told}）", f" ({told})") if told else "")))
            weigh = lambda x: (x[2] - x[1]) / (100 if x[0] == "views" and platform != "公众号" else 1)  # 看的人比点赞的多得多，100 次播放抵 1 个赞
            fast = [x for x in moves if weigh(x) >= max(1, self.settings["涨得快至少涨"]) and (x[2] - x[1]) * 100 >= x[1] * self.settings["涨得快至少涨百分之"]]
            if fast:
                top = max(fast, key=weigh)
                most = weigh(top)
                add("涨得快", f"- {link}{bar}{within(fast[0][3], moved(platform, fast))}", most)
                rises.append((most, T(f"《{title}》{span(fast[0][3])}里{moved(platform, [top])}", f"“{title}” {within(fast[0][3], moved(platform, [top]))}")))
            if (platform, pid) in changes:
                add("改了标题", f"- {link}{bar}{T('原来叫', 'was ')}{quote(clean(changes[platform, pid]['old']))}", hot)
            if post["extra"] == run and platform == "公众号" and stats:
                add("重点文章的阅读数", f"- {link}{bar}{T('发出 ', '')}{span(stats['at'] - post['published'])}{T('', ' after posting')}{bar}{numbers}", hot)
            for obj in found:
                if split(obj)[1] == "作品":
                    blocks[obj]["盯着的作品"] = [f"- {link}{bar}" + (
                        within(moves[0][3], moved(platform, [x for x in moves if x[1] != x[2]]) or T("数字没动", "no change in the numbers")) if moves else numbers or T("平台没给数字", "the platform gave no numbers"))]
                likes = next((x for x in moves if x[0] == "likes"), None)
                rows.append([T("、".join(kinds), ", ".join(KINDS[k] for k in kinds)) or (T("起点", "Starting point") if post["run"] == run else T("没变化", "No change")),
                             T(platform, PLATFORMS[platform]["英文"][0]), T(split(obj)[1], MODES[split(obj)[1]][0]), clean(self.state(obj).get("name") or split(obj)[2], 30),
                             clock(post["published"], "%Y-%m-%d %H:%M"), post["title"], post["author"], *(stats[m] if stats else None for m in METRICS),
                             likes and likes[2] - likes[1], likes and round(likes[3] / HOUR, 1), post["url"] or home])

        fine = [o for o in labels if o in checks and checks[o]["status"] == "查全"]
        first = [o for o in fine if split(o)[1] != "作品" and not self.one("select 1 from checks where obj=? and run<? and pages>0", o, run)]
        capped = lambda why: "翻满" in why or "-page limit" in why
        short = [f"- {labels[o]}{T('：', ': ')}{c['why']}" + (T("。看到的都在上面", ". What was seen is above") * bool(c["items"]) + ("" if capped(c["why"]) else T("，下次从最新一条看起，一直补到上次", "; the next run starts from the newest post and reads back to the last check"))) * (c["status"] == "没查全")
                 for o, c in checks.items() if c["status"] in ("没查全", "没查")]
        lines = [f"- {tag(p, m, line)}{T('：', ': ')}{note if note != ASK else T(ASK, 'the ID has not been looked up yet')}" for p, m, line, note in self.unknown]
        count = T("，", ", ").join(T(f"{kind} {n} 条", f"{n} {'titles changed' if kind == '改了标题' and n > 1 else KINDS[kind].lower()}") for kind, n in tally.items() if n)
        # 先看哪 3 条：标了 [重点] 的对象在前，其余互动多的在前，没有数字的看时间；不够 3 条拿涨得快的补
        news, new = sorted(news, reverse=True)[:3], {}
        for *_, label, text in news:
            new.setdefault(label, []).append(text)
        big = [T(f"{label} 有新的{'、'.join(texts)}", f"new at {label}: {', '.join(texts)}") for label, texts in new.items()] + [text for _, text in sorted(rises, reverse=True)][:3 - len(news)]
        if big:
            head = T(f"先看：{'；'.join(big)}。一共{count}。", f"Look at first: {'; '.join(big)}. In all: {count}.")
        elif count:
            head = T(f"没有大事。{count}。", f"Nothing big. {count}.")
        elif first:
            items = sum(checks[o]["items"] for o in first)
            head = T(f"第一次查，记下了 {items} 条现有内容当起点，下次开始报新的。", f"First check: {items} posts noted as the starting point. New ones are reported from the next run on.")
        elif fine:
            head = T("查到的部分没有变化。", "No change in the part that was checked.") if short or lines or any(SHORT.search(checks[o]["why"]) for o in fine) else T("没有变化。", "No change.")
        else:
            head = T("这次没查成。", "Nothing could be checked this time.")
        head += T(f"有 {len(short)} 个没查完，不能当成没更新，原因在下面。", f" {len(short)} not finished: that does not mean nothing was posted, the reason is below.") if short else ""
        head += T(f"名单里有 {len(lines)} 行还没对上，看下面怎么改。", f" {len(lines)} on the list not settled yet, see below what to change.") if lines else ""
        if not short and not self.stopped:
            modes = {split(o)[1] for o in fine if o not in first} - {split(o)[1] for o in fine if SHORT.search(checks[o]["why"])}
            done = [text for mode, text in (("账号", T("账号都查全了", "every account read in full")), ("关键词", T("关键词看完了搜索给的新内容", "every keyword read back to the last check")),
                                            ("作品", T("作品都查到了", "every post found"))) if mode in modes]
            head += T("，".join(done) + "。" * bool(done), " Checked: " * bool(done) + ", ".join(done) + "." * bool(done))

        waiting = self.all("select reserve from calls where run=? and state='sent'", run)
        lost = self.all("select reserve from calls where run=? and state='lost'", run)
        held, gone = (sum((Decimal(r["reserve"]) for r in rows), Decimal(0)) for rows in (waiting, lost))
        cost = T("这次花了 ", "This run cost ") + usd(self.spent("run", run) - held - gone)
        cost += T(f"，另有 {len(waiting)} 次没等到回答，最多 {usd(held)}，下次取回时记准", f", and {len(waiting)} more got no answer yet: at most {usd(held)}, settled when the next run fetches them") if waiting else ""
        cost += T(f"，另有 {len(lost)} 次超过一天没等到回答，最多 {usd(gone)}，扣没扣在控制台的调用记录里看", f", and {len(lost)} more got no answer for over a day: at most {usd(gone)}, your console lists every call and what it was charged") if lost else ""
        month, cap = self.month(), usd(self.settings["每月最多花"])
        cost += T(f"。本月 {month}，上限 {cap}。", f". This month: {month} of {cap}.")

        body, tail = [], []
        met = self.all("select * from names where run=? and mode='账号' and ref is not null", run)
        if met:
            change = ["公众号换成它一篇文章的链接"] + ["视频号、快手换成它一条视频的链接"] * any(r["platform"] in ("视频号", "快手") for r in met)
            body = [T(f"**这次认下的账号，看一眼认没认错**（错了就把名单里那一行换成主页链接，{'，'.join(change)}）", "**Accounts settled this time: check they are the ones you meant** (if not, put the profile link on that line)")]
            body += [T(f"- {r['platform']}「{clean(r['line'], 30)}」", f"- {PLATFORMS[r['platform']]['英文'][0]} “{clean(r['line'], 30)}” ") + f"→ {clean(r['name'], 30)}{bar}{self.who(r['platform'] + '|账号|' + r['ref'])}" for r in met]
        notes = {"补录": T("（上次查完之前发的，这次才第一次看到）", " (posted before the last check, seen for the first time now)"), "时间不明": T("（平台没给发布时间，自己看一眼）", " (the platform gave no time, have a look)")}
        for obj, block in blocks.items():
            body += [f"## {labels[obj]}"] if block else []
            for kind in KINDS:
                body += [f"**{T(kind, KINDS[kind])}**{notes.get(kind, '')}", *block[kind]] if kind in block else []
        if short or self.stopped:
            tail = [T("## 没查完的", "## Not finished"), *([T(f"**停下的原因：{self.stopped}**", f"**Why it stopped: {self.stopped}**")] if self.stopped else []), *short]
        tail += [T("## 名单里还没对上的", "## On the list, not settled yet"), *lines] if lines else []
        checked = [T("## 查了哪些", "## What was checked")]
        for obj in fine:
            line = f"- {labels[obj]}{T('：', ': ')}{checks[obj]['why'] or T('查到了', 'found')}"
            if obj in first:
                newest = self.one("select title, published from hits join posts using(platform,id) where obj=? order by published desc", obj)
                line += T("。最近一条 ", ". Latest: ") + clock(newest["published"]) + T("", " ") + quote(clean(newest["title"], 30)) if newest else ""
            elif not blocks[obj] and not SHORT.search(checks[obj]["why"]):
                line += T("，没有变化", ", no change")
            checked.append(line + (T("。盯的是：", ". Watching: ") + self.who(obj) if split(obj)[1] == "账号" else ""))
        checked += [f"- {labels[o]}" + T(f"：{self.settings['几小时内不重查']:g} 小时内刚查过，没重查", f": checked within {self.settings['几小时内不重查']:g} hours, not checked again") for o in labels if o in checks and checks[o]["status"] == "刚查过"]
        words = {split(o)[0] for o in labels if split(o)[1] == "关键词"}
        if words:
            week = all(ways(p, "关键词")[1][-1].get("published_within") for p in words)
            checked.append(T(f"关键词看的是{'近一周、' * week}按最新排的搜索结果，给几条看几条，不等于平台上全部的；从结果里消失不代表删除。",
                             f"Keywords are read from the platform's own search, newest first{', past week' * week}: what the search gives, not everything on the platform. A post that drops out of the results was not necessarily deleted."))

        slow = list(dict.fromkeys(PLATFORMS[split(o)[0]]["英文"][0] for o in labels if split(o)[1] == "账号" and PLATFORMS[split(o)[0]].get("列表会滞后")))
        if slow:
            checked.append(T(f"{'、'.join(slow)} 的账号列表有时会晚一两个小时。这次还没出现的，下次会报在“补录”里。",
                             f"An account's list on {' and '.join(slow)} can be an hour or two behind. What it did not show yet comes in the next report, under “Found late”."))

        title, markdown = T("同行早报 ", "Competitor watch ") + clock(self.started), ""
        for line in (f"# {title}", f"**{head}**", cost, *body, *tail, *checked):
            markdown += ("\n" if line.startswith("- ") and markdown.rsplit("\n", 1)[-1].startswith(("- ", "    ")) else "\n\n") + line
        sheet = io.StringIO()
        # = + - @ 开头的文字（前面有空格也算），Excel 会当公式算，前面垫一个单引号
        csv.writer(sheet).writerows([
            T(["情况", "平台", "盯法", "对象", "发布时间", "标题", "作者", "赞", "评论", "收藏", "转发", "播放或阅读", "赞比上次多", "隔几小时", "链接"],
              ["Status", "Platform", "Watched by", "Target", "Published", "Title or text", "Author", "Likes", "Comments", "Saves", "Shares", "Views or reads", "Likes gained", "Over hours", "Link"]),
            *(["'" + v if isinstance(v, str) and re.match(r"\s*(?![+-]\d+(\.\d+)?$)[=+\-@＝＋－＠]", v) else v for v in row] for row in rows)])
        return markdown.strip() + "\n", json.dumps({"title": title, "head": f"**{head}**", "body": [[line, heat.get(line)] for line in body], "tail": [*tail, cost]}, ensure_ascii=False), sheet.getvalue()

    # ---- 推送 ----------------------------------------------------------------

    def push(self):
        """把写好还没推出去的日报推掉。返回（推成几条，没推成几条），没推成的都说清为什么。"""
        sent = failed = 0
        for row in self.all("select p.run, channel, push, started, file from pushes p join runs r on r.id=p.run where p.state='等' order by p.run, p.rowid"):
            env, sender, channel = CHANNELS[row["channel"]]
            channel = T(row["channel"], channel)
            hook = os.environ.get(env)
            if now() - row["started"] > 3 * DAY:
                state, failed = "没推", failed + 1
                print(T(f"{channel}没推成功：这份日报过了三天，不再推。它在 data/reports/{row['file']}.md",
                        f"Not posted to {channel}: this report is more than three days old, so it is no longer posted. It is in data/reports/{row['file']}.md"))
            elif not hook:
                failed += 1
                print(T(f"{channel}没推成功：没有找到群机器人地址 {env}。日报在 data/reports/{row['file']}.md。三天内在 .env 里填回地址，再运行这一条就会补推：{self.by_hand}",
                        f"Not posted to {channel}: {env} is not set. The report is in data/reports/{row['file']}.md. Put the address back in .env within three days, then post it with: {self.by_hand}"))
                continue
            else:
                try:
                    url, body = sender(hook, json.loads(row["push"]))
                    status, raw = http(url, {"Content-Type": "application/json", "User-Agent": SOURCE}, json.dumps(body, ensure_ascii=False).encode(), 30)
                    if row["channel"] in ("Slack", "Discord"):  # 这两个推成了只回 ok 或空的
                        if not 200 <= status < 300:
                            raise ValueError(f"{status} {raw.decode(errors='replace')}")
                    else:
                        raw = json.loads(raw)
                        code = raw.get("code", raw.get("errcode"))
                        if code != 0:
                            raise ValueError(f"{code} {raw.get('msg') or raw.get('errmsg')}")
                    state, sent = "推了", sent + 1
                except (OSError, ValueError, HTTPException, AttributeError) as error:
                    failed += 1
                    print(T(f"{channel}没推成功（{clean(error, 120)}）。日报已存在本地，下次运行先补推，不用重新花钱；现在就想补推：{self.by_hand}",
                            f"Could not post to {channel} ({clean(error, 120)}). The report is saved, and the next run posts it first at no cost. To post it now: {self.by_hand}"))
                    continue
            with self.db:
                self.db.execute("update pushes set state=? where run=? and channel=?", (state, row["run"], row["channel"]))
        return sent, failed

    # ---- 先看花多少 ----------------------------------------------------------

    def plan(self):
        self.load_prices()
        usual = most = Decimal(0)
        targets = self.targets()
        upto = lambda low, high: usd(low) + (T("，最多 ", ", at most ") + usd(high) if high > low else "")
        print(T("这次要查：", "This run would check:"))
        for obj, name in targets:
            platform, mode, ref = split(obj)
            spec, state = PLATFORMS[platform], self.state(obj)
            label = tag(platform, mode, name or state.get("name") or ref) + T("：", ": ")
            if self.fresh(obj):
                print(f"- {label}" + T(f"不查。{self.settings['几小时内不重查']:g} 小时内刚查过", f"skipped, checked within {self.settings['几小时内不重查']:g} hours"))
                continue
            if state["misses"] >= 2 and not self.again:
                print(f"- {label}" + T("不查。连着两次查不到了", "skipped, not found twice running"))
                continue
            if mode == "作品":
                known = self.one("select 1 from posts where platform=? and id=?", platform, ref)
                ends = {spec["作品数字"]} | (set() if known else {spec["作品详情"]})
                low = high = sum(self.price(e) for e in ends)
            else:
                endpoint, passes = ways(platform, mode)
                price, limit = self.price(endpoint), self.limit(platform, mode)
                last = self.one("select pages from checks where obj=? and pages>0 order by run desc", obj)
                low = high = price * (len(passes) if mode == "账号" else 1)  # 第一次每一遍只看一页，当起点
                if state.get("base"):
                    low, high = price * min(max(last["pages"], len(passes)), limit), price * limit
            owed = Decimal((self.waiting(obj) or {"reserve": 0})["reserve"])  # 上次没等到回答的，先取回来
            low, high = low + owed, high + owed
            usual, most = usual + low, most + high
            print(f"- {label}{upto(low, high)}")
        for platform, mode, line, note in self.unknown:
            spec, label = PLATFORMS[platform], tag(platform, mode, line) + T("：", ": ")
            if note != ASK:
                print(f"- {label}" + T("不查。", "skipped: ") + note)
                continue
            find = self.price(spec["作品详情" if mode == "作品" else "链接找账号" if is_link(line) else "名字找账号"])
            then = self.price(spec["作品数字"]) if mode == "作品" else self.price(ways(platform, mode)[0]) * len(ways(platform, mode)[1])
            then = Decimal(0) if mode == "作品" and spec["作品数字"] == spec["作品详情"] else then
            usual, most = usual + find + then, most + find + then
            print(f"- {label}{usd(find + then)}" + T(f"（第一次要换成编号 {usd(find)}，以后不用）", f" ({usd(find)} of it to look up the ID, this first time only)"))
        due = self.extras()
        extra = sum((self.price(e) for _, e, _ in due), Decimal(0))
        if due:
            usual, most = usual + extra, most + extra
            print(T(f"- 重点内容补 {len(due)} 条：{usd(extra)}", f"- Extra look at {len(due)} priority posts: {usd(extra)}"))
        # 新内容要查了才知道有几条，所以有重点的，最多只能说到上限；第一次只记起点，没有新内容
        more = (self.focus or self.settings["重点词"]) and any(self.state(o).get("base") and "重点补" in PLATFORMS[split(o)[0]] for o, _ in targets)
        if more:
            print(T("- 标了重点的新内容另补：公众号每篇补一次阅读数，小红书账号每条补一次链接，都算在上限里",
                    "- New priority posts get one extra call each: the reads of a WeChat article, the link of a Xiaohongshu note. It counts towards the cap"))
        month = self.spent("month", clock(now(), "%Y-%m"))
        cap = min(Decimal(str(self.settings["每次最多花"])), max(Decimal(0), Decimal(str(self.settings["每月最多花"])) - month))
        ceiling = cap if more else min(most, cap)
        print(T(f"\n一般花 {usd(min(usual, cap))}，最多花 {usd(ceiling)}，到了就停。本月已花 {self.month()}，上限 {usd(self.settings['每月最多花'])}。",
                f"\nUsually {usd(min(usual, cap))}, at most {usd(ceiling)}, then it stops. Spent this month: {self.month()} of {usd(self.settings['每月最多花'])}."))
        print(T(f"上面这些账号和作品的编号、链接或名字，还有关键词，会发给 DataXAPI 去查；名单里别的内容和群机器人地址不发。\n"
                f"查到的标题（没标题的存正文）、作者、链接、时间和点赞这类数字，存在 {self.data}，一直留着，好和下次比。不想要了，删掉这个文件夹就行。",
                f"The IDs, links or names of the accounts and posts above, and the keywords, are sent to DataXAPI to be looked up; nothing else in the list is, nor your webhooks.\n"
                f"Titles (or the text, where there is no title), authors, links, times and counts are kept in {self.data} until you delete that folder, to compare with next time."))
        if os.environ.get("DATAXAPI_API_KEY"):
            status, body = self.free("account")
            if status == 200:
                print(T(f"账户余额 {usd(body['data']['balance'])}。", f"Account balance: {usd(body['data']['balance'])}."))
            elif status == 401:
                print(T(f"Key 不对，或者已经停用、过期：{keys_page()}", f"The key is wrong, disabled or expired: {keys_page()}"))
        else:
            print(T(f"还没设 Key。免费试用最多 333 次，不用绑卡：{sign_up()}", f"No key set yet. Free trial, up to 333 calls, no card: {sign_up()}"))


# ---- 群机器人：地址放环境变量，没设就不推 ----------------------------------------


def fit(message, size, gap="\n"):
    """按群里的长度上限裁：开头、没查完的和花费优先留；中间每一类先留最热的 8 条，还放不下就 5、3、1 条，不让一个热词把后面的挤掉。"""
    lines = [message["title"], message["head"], *(line for part in message["tail"][:-1] for line in part.splitlines()), message["tail"][-1]]
    size -= 100
    while len(gap.join(lines).encode()) > size and len(lines) > 3:
        lines.pop(-2)
    room = size - len(gap.join(lines).encode())
    for most in (8, 5, 3, 1):
        body = []
        for listed, group in groupby(message["body"], key=lambda x: x[1] is not None):
            group = list(group)
            kept = sorted(sorted(range(len(group)), key=lambda i: -group[i][1])[:most]) if listed else range(len(group))
            body += [group[i][0] for i in kept]
            body += [T(f"- 还有 {len(group) - len(kept)} 条，在本地日报里", f"- {len(group) - len(kept)} more in the saved report")] if len(kept) < len(group) else []
        if len(gap.join(["", *body]).encode()) <= room:
            return gap.join(lines[:2] + body + lines[2:])
    short = []
    for line in body:
        room -= len((line + gap).encode())
        if room < 0:
            short.append(T("……还有，完整的在本地日报里", "… the rest is in the saved report"))
            break
        short.append(line)
    return gap.join(lines[:2] + short + lines[2:])


def feishu(hook, message):
    # 标题在卡片顶上，正文不再写一遍；机器人按“关键词”放行的，看的是正文，所以“同行早报”留在最后一行。
    # 最后一行单独一段，跟在列表后面会被并进最后一条
    text, cost = fit(message, 9000).split("\n", 1)[1].rsplit("\n", 1)
    card = {"schema": "2.0", "header": {"title": {"tag": "plain_text", "content": message["title"]}, "template": "blue"},
            "body": {"elements": [{"tag": "markdown", "content": part} for part in (text, T(f"同行早报：{cost}", f"Competitor watch: {cost}"))]}}
    body = {"msg_type": "interactive", "card": card}
    secret = os.environ.get("FEISHU_SECRET")
    if secret:
        body["timestamp"] = str(int(now()))
        body["sign"] = base64.b64encode(hmac.new(f"{body['timestamp']}\n{secret}".encode(), b"", hashlib.sha256).digest()).decode()
    return hook, body


def wecom(hook, message):
    return hook, {"msgtype": "markdown", "markdown": {"content": fit(message, 4000)}}


def dingtalk(hook, message):
    secret = os.environ.get("DINGTALK_SECRET")
    if secret:
        at = str(int(now() * 1000))
        sign = base64.b64encode(hmac.new(secret.encode(), f"{at}\n{secret}".encode(), hashlib.sha256).digest()).decode()
        hook += f"&timestamp={at}&sign={quote_plus(sign)}"
    return hook, {"msgtype": "markdown", "markdown": {"title": message["title"], "text": fit(message, 9000, "\n\n")}}


def slack(hook, message):
    # Slack 自己的写法：*粗体*，<网址|文字>；& < > 要转义
    text = fit(message, 3900).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"<\2|\1>", text).replace("**", "*")
    return hook, {"text": re.sub(r"(?m)^## (.+)$", r"*\1*", re.sub(r"\A(.+)$", r"*\1*", text, count=1, flags=re.M)), "unfurl_links": False, "unfurl_media": False}


def discord(hook, message):
    title, text = fit(message, 4000).split("\n", 1)
    return hook, {"embeds": [{"title": title, "description": re.sub(r"(?m)^## (.+)$", r"\n**\1**", text), "color": 0x3370FF}], "allowed_mentions": {"parse": []}}


CHANNELS = {"飞书": ("FEISHU_WEBHOOK", feishu, "Feishu"), "企业微信": ("WECOM_WEBHOOK", wecom, "WeCom"), "钉钉": ("DINGTALK_WEBHOOK", dingtalk, "DingTalk"),
            "Slack": ("SLACK_WEBHOOK", slack, "Slack"), "Discord": ("DISCORD_WEBHOOK", discord, "Discord")}


def load_env(path):
    """定时任务里没有平时终端的环境变量，所以也读名单旁边的 .env；已经设好的环境变量优先。"""
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            name, equals, value = line.strip().removeprefix("export ").partition("=")
            if equals and not name.startswith("#") and value.strip():
                os.environ.setdefault(name.strip(), value.strip().strip("'\""))
    if not os.environ.get("DATAXAPI_API_KEY"):  # 已用 DataXAPI CLI 登录时，从用户配置读取已保存的 Key
        try:
            login = Path(os.environ.get("DATAXAPI_CONFIG") or Path.home() / ".config" / "dataxapi" / "config.json")
            os.environ["DATAXAPI_API_KEY"] = str(json.loads(login.read_text(encoding="utf-8")).get("api_key") or "")
        except (OSError, ValueError, AttributeError):
            pass


def push_by_hand(given):
    """照抄就能补推的命令：脚本和名单都用这次敲的路径，带空格的加引号。"""
    windows = os.name == "nt"
    words = [COMMAND] if __package__ else ["py" if windows else "python3", sys.argv[0]]
    words += ["push", *(["--list", given] if given else [])]
    return subprocess.list2cmdline(words) if windows else shlex.join(words)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.replace("python3 monitor.py", COMMAND), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("plan", "run", "push"))
    parser.add_argument("--list", help="名单文件，默认是同目录的 watchlist.txt / the list, watchlist.txt in this folder unless given")
    parser.add_argument("--again", action="store_true", help="刚查过的、之前没查到的也再查一次，会照常花钱 / check again what was just checked or not found, at the usual cost")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    path = Path(args.list or ("watchlist.txt" if __package__ else Path(__file__).resolve().parent / "watchlist.txt")).resolve()
    load_env(path.parent / ".env")
    if args.command == "run" and not re.fullmatch(r"[!-~]+", os.environ.get("DATAXAPI_API_KEY", "")):
        read_list(path)  # 先看名单，好知道用哪种话说
        sys.exit(T(f"还没设 Key。拿一把（免费试用最多 333 次，不用绑卡）：{sign_up()}\n然后在名单旁边的 .env 里写一行：DATAXAPI_API_KEY=你的Key",
                   f"No key set yet. Get one (free trial, up to 333 calls, no card): {sign_up()}\nThen write this line in .env next to your list: DATAXAPI_API_KEY=your key"))
    monitor = Monitor(path, args.again)
    monitor.by_hand = push_by_hand(args.list)
    try:
        if args.command == "plan":
            monitor.plan()
            return 0
        sent, failed = monitor.push()
        if args.command == "push":
            print(T(f"推成了 {sent} 条，{failed} 条没推成，原因在上面", f"Posted: {sent}. Not posted: {failed}, for the reasons above") if failed
                  else T(f"没推的都推完了，共 {sent} 条", f"Everything has been posted: {sent}") if sent else T("没有等着推的日报", "Nothing is waiting to be posted"))
            return 1 if failed else 0
        if not monitor.one("select 1 from runs where state='open'") and monitor.idle():
            hours = f"{monitor.settings['几小时内不重查']:g}"
            print(T(f"{hours} 小时内刚查过，这次没重查，没花钱。日报在 data/reports/。一定要再查：加 --again",
                    f"Checked within {hours} hours, so not checked again and nothing spent. Reports are in data/reports/. To check anyway, add --again"))
            return 1 if failed else 0
        if not monitor.one("select 1 from runs"):  # 头一次：先说清要查什么、最多花多少，再开始花钱；以后定时跑，不再说
            monitor.plan()
        for file in monitor.go():
            print(file.read_text(encoding="utf-8"))
            print(T(f"日报：{file}\n表格：{file.with_suffix('.csv')}\n", f"Report: {file}\nTable: {file.with_suffix('.csv')}\n"))
        return 1 if monitor.push()[1] or failed or monitor.stopped or monitor.unfinished() else 0
    except (Stop, Miss) as error:
        print(error)
        return 1
    except KeyboardInterrupt:
        print(T("停了。已经查到的和花掉的都存好了。半小时内再跑会接着查，过后就从最新一条看起",
                "Stopped. What was found and spent is saved. Run again within half an hour to pick up here; after that it starts from the newest post"), flush=True)
        os._exit(130)  # 不等还没回来的请求；它们的编号已经存盘，下次取回
    finally:
        monitor.close()


if __name__ == "__main__":
    sys.exit(main())
