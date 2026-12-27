#!/usr/bin/env python3
"""一批视频链接，或一个博主主页，每条视频出一份文字稿，另有一张总表。只用 Python 自带模块，3.9 以上。
Bulk video transcripts: one Markdown per video and one table, from a list of links or a creator's page.

    python3 transcripts.py --plan 链接1 链接2 …              先看最多花多少，不花钱
    python3 transcripts.py --file links.txt                  几个平台混着贴也行，分享文字原样粘贴
    python3 transcripts.py --creator 主页链接 --latest 20    一个博主最近 20 条视频
    python3 transcripts.py --en --creator https://www.tiktok.com/@nasa --latest 10

小红书、B 站、抖音、快手、视频号、TikTok、YouTube。断了用同一条命令再跑，取过的不再花钱。
Key 自己填进 .env，或放环境变量 DATAXAPI_API_KEY；以前用 DataXAPI 命令行登录过的也认。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import signal
import sqlite3
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import unquote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

# 加一个平台，只加这样一段。speech 为真的按分钟识别语音，长视频先回一个凭证；为假的取平台自己的字幕，稿子里不带标题，所以多查一次详情。
# video、creator 从链接里认出编号；list_url 为真的，作品列表直接收短链接。
PLATFORMS = {
    "youtube": {
        "name": ("YouTube", "YouTube"), "hosts": ("youtube.com", "youtu.be"), "speech": False,
        "video": r"(?:[?&]v=|youtu\.be/|/shorts/|/embed/|/live/)([\w-]{11})(?![\w-])", "link": "https://www.youtube.com/watch?v={}",
        "creator": r"youtube\.com/(?:channel/(UC[\w-]{22})|(?:@|c/|user/)([^/?#\s]+))", "keys": ("id", "username"),
        "list": "youtube.channels.videos.list", "detail": "youtube.videos.get", "author": "id",
    },
    "tiktok": {
        "name": ("TikTok", "TikTok"), "hosts": ("tiktok.com",), "speech": False,
        "video": r"/(?:video|photo)/(\d{15,20})", "short": r"(?:vm|vt)\.tiktok\.com/|tiktok\.com/t/",
        "creator": r"tiktok\.com/@([\w.-]+)/?(?:$|\?)", "keys": ("username",),
        "list": "tiktok.users.videos.list", "detail": "tiktok.videos.get", "author": "username",
    },
    "xiaohongshu": {
        "name": ("小红书", "Xiaohongshu (RedNote)"), "hosts": ("xiaohongshu.com", "xhslink.com", "rednote.com"), "speech": True,
        "video": r"/(?:explore|item|search_result)/([0-9a-f]{24})", "short": r"xhslink\.com/", "link": "https://www.xiaohongshu.com/explore/{}",
        "creator": r"/user/profile/([0-9a-f]{24})", "keys": ("id",), "list_url": True,
        "list": "xiaohongshu.users.notes.list", "detail": "xiaohongshu.notes.get", "author": "id",
    },
    "bilibili": {
        "name": ("B站", "Bilibili"), "hosts": ("bilibili.com", "b23.tv"), "speech": True,
        "video": r"(BV1[0-9A-Za-z]{9})", "short": r"b23\.tv/", "link": "https://www.bilibili.com/video/{}",
        "creator": r"space\.bilibili\.com/(\d+)", "keys": ("id",),
        "list": "bilibili.users.videos.list", "detail": "bilibili.videos.get", "author": "id",
    },
    "douyin": {
        "name": ("抖音", "Douyin"), "hosts": ("douyin.com", "iesdouyin.com"), "speech": True,
        "video": r"(?:/video/|/note/|modal_id=)(\d{15,20})", "short": r"v\.douyin\.com/", "link": "https://www.douyin.com/video/{}",
        "creator": r"/user/(MS4w[\w.-]+)", "keys": ("id",), "list_url": True,
        "list": "douyin.users.videos.list", "detail": "douyin.videos.get", "author": "id",
    },
    "kuaishou": {
        "name": ("快手", "Kuaishou"), "hosts": ("kuaishou.com", "gifshow.com", "chenzhongtech.com"), "speech": True,
        "video": r"/(?:short-video|photo)/(3x\w+)", "short": r"v\.kuaishou\.com/|/f/", "link": "https://www.kuaishou.com/short-video/{}",
        "creator": r"/profile/(\d+)(?:$|[/?])", "keys": ("id",),
        "list": "kuaishou.users.videos.list", "detail": "kuaishou.videos.get", "author": "id",
    },
    "wechat_channels": {
        "name": ("视频号", "WeChat Channels"), "hosts": ("weixin.qq.com",), "speech": True,
        "video": r"(?!)", "short": r"weixin\.qq\.com/sph/",
        "creator": r"(v2_[0-9a-f]+@finder)", "keys": ("id",),
        "list": "wechat_channels.users.videos.list", "detail": "wechat_channels.videos.get", "author": "id",
    },
}
BASE = "https://api.dataxapi.com/v1/"
SOURCE = "skill.account-videos-to-text"
HERE = Path(__file__).resolve().parent
KEEP = 23 * 3600  # 同一个请求编号 24 小时内重发不会扣第二次；留一小时余量
LONGEST = 7200  # 识别语音最长 2 小时
ACCOUNT = {"unauthorized", "forbidden", "insufficient_balance", "max_price_exceeded", "account_suspended", "key_scope_denied",
           "key_budget_exceeded", "run_budget_exceeded", "cost_cap_exceeded", "uncharged_cost_limit"}  # 再试下一条也一样
FINAL = {"not_found", "invalid_params", "request_not_served"}  # 再问一次也是这个回答
URL = re.compile(r"(?:https?://)?(?:[\w-]+\.)+(?:com|cn|tv|be)/[^\s<>\"'，。、；！）】》]+")
ENGLISH = False


def say(zh, en):
    return en if ENGLISH else zh


class Stop(Exception):
    """整次停下：Key、余额、网络。"""


class Later(Exception):
    """这一条这次没取到，再跑一次会补。"""


class Unasked(Exception):
    """只报价的时候，碰到要花钱才知道的事。"""


class OverCap(Exception):
    """再取一条就过上限了。"""

    def __init__(self, need):
        super().__init__(need)
        self.need = need


def usd(amount):
    text = f"{Decimal(amount):.6f}".rstrip("0")
    whole, _, part = text.partition(".")
    return f"${whole}.{part.ljust(2, '0')}"


# ---------- 花钱的部分：每个请求发出前先记下编号和最高价 ----------

class Store:
    """out/.progress.sqlite3：问过什么、答了什么、花了多少。"""

    def __init__(self, folder, cap):
        folder.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(folder / ".progress.sqlite3", check_same_thread=False, isolation_level=None)
        self.db.execute("create table if not exists asked(request text primary key, token text, sent real, cost text, answer text)")
        self.cap, self.turn, self.flying = cap, threading.Condition(), set()

    def total(self, settled=False):
        """这个文件夹一共花了多少，默认含还没结清、按最高价占着的。"""
        with self.turn:
            rows = self.db.execute("select cost from asked" + (" where answer is not null" if settled else "")).fetchall()
        return sum((Decimal(cost) for cost, in rows), Decimal(0))

    def answer(self, request):
        with self.turn:  # 几条线共用一个连接，读写都要排队
            row = self.db.execute("select answer from asked where request=? and answer is not null", (request,)).fetchone()
        return json.loads(row[0]) if row else None

    def begin(self, request, price):
        """占住最高价，返回请求编号。上限不够时，先等正在跑的那几条结清再看。"""
        with self.turn:
            while True:
                old = self.db.execute("select token, sent, cost from asked where request=?", (request,)).fetchone()
                if old and time.time() - old[1] > KEEP:
                    raise Later(say("上次问过、没等到回答，已经超过 23 小时；去控制台看那次扣没扣，要重新取就加 --refresh",
                                    "asked over 23 hours ago with no answer; check your usage page, then add --refresh to ask anew"))
                held = Decimal(old[2]) if old else Decimal(0)
                if self.total() - held + price <= self.cap:
                    break
                if not self.flying:
                    raise OverCap(price)
                self.turn.wait()
            token = old[0] if old else str(uuid.uuid4())
            self.db.execute("insert or replace into asked values(?,?,?,?,null)", (request, token, old[1] if old else time.time(), str(max(price, held))))
            self.flying.add(request)
            return token

    def settle(self, request, cost=None, answer=None):
        """有了回答就存下和它的花费；没有回答又确定没扣钱的，把占住的钱放回去。"""
        with self.turn:
            if answer is None:
                self.db.execute("delete from asked where request=?", (request,))
            else:
                self.db.execute("update asked set cost=?, answer=? where request=?", (str(cost), json.dumps(answer, ensure_ascii=False), request))
            self.flying.discard(request)
            self.turn.notify_all()

    def park(self, request):
        """还不知道扣没扣：钱继续占着，编号留着，下次用同一个编号再问。"""
        with self.turn:
            self.flying.discard(request)
            self.turn.notify_all()

    def forget(self, request):
        """这个问题要重新问。花过的钱仍然算在合计里。"""
        with self.turn:
            self.db.execute("update asked set request=? where request=?", (f"old {uuid.uuid4()}", request))


class Stay(HTTPRedirectHandler):
    """不跟跳转：urllib 会带着 Key 跳到别的域名去。"""

    def redirect_request(self, *_):
        return None


OPENER = build_opener(Stay)


def http(path, key=None, headers=None, timeout=180):
    """一次请求。回答不完整、断线都当成没有回答。"""
    ask = Request(BASE + path, headers={"User-Agent": SOURCE, "X-Source": SOURCE, **({"Authorization": f"Bearer {key}"} if key else {}), **(headers or {})})
    try:
        try:
            with OPENER.open(ask, timeout=timeout) as reply:
                got = json.load(reply)
        except HTTPError as error:
            with error:
                got = json.load(error)
        return got if isinstance(got, dict) and "code" in got else {"code": "no_answer"}
    except (OSError, HTTPException, ValueError):
        return {"code": "no_answer"}


class Api:
    def __init__(self, key, store, quoting=False):
        self.key, self.store, self.prices, self.spent, self.silent, self.quoting = key, store, {}, Decimal(0), 0, quoting

    def price(self, endpoint):
        if endpoint not in self.prices:
            got = http(f"catalog/capabilities/{endpoint}", timeout=60)
            try:
                rule = got["data"]["capability"]["pricing"]
                self.prices[endpoint] = {k: Decimal(rule.get(k) or "0") for k in ("price", "max_charge", "per_minute")}
            except (KeyError, TypeError):
                raise Stop(say("读不到今天的价格，过一会儿再试", "Could not read today's prices; try again shortly")) from None
        return self.prices[endpoint]

    def read_prices(self, platforms, listing):
        """几个接口的现价一起读，免费。"""
        wanted = [f"{x}.videos.transcript.get" for x in platforms] + [PLATFORMS[x]["detail"] for x in platforms] + [PLATFORMS[x]["list"] for x in listing]
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(self.price, dict.fromkeys(wanted)))

    def ask(self, endpoint, params, price=None, keep=lambda answer: True):
        """问一次，返回回答。问过的直接从本地读；keep 说不存的（还在识别）下次重新问。"""
        request = json.dumps([endpoint, params], sort_keys=True)
        saved = self.store and self.store.answer(request)
        if saved:
            return saved
        if self.quoting:
            raise Unasked(endpoint)
        price = self.price(endpoint)["max_charge"] if price is None else price
        tries = limited = 0
        while True:
            token = self.store.begin(request, price)
            got = http(f"{endpoint.replace('.', '/')}?{urlencode({**params, 'view': 'full'})}", self.key,
                       {"Idempotency-Key": token, "X-Max-Price": str(price)})
            code, message = got["code"], got.get("message" if ENGLISH else "message_zh") or got["code"]
            if code == "ok":
                self.silent = 0
                cost = Decimal(str(got["meta"]["billing"]["amount"]))
                if got["meta"].get("replayed"):  # 头一次的回答丢了，那次扣了多少另查一下（不花钱）
                    past = http(f"calls?{urlencode({'idempotency_key': token})}", self.key, timeout=60)
                    cost = Decimal(str((past.get("data") or {}).get("charged") or price))
                self.spent += cost
                answer = slim(got)
                self.store.settle(request, cost, answer if keep(answer) else None)
                return answer
            if code in FINAL:
                self.silent = 0
                cost = Decimal(str(got.get("amount") or 0)) if got.get("charged") else Decimal(0)
                self.spent += cost
                answer = {"code": code, "why": got.get("why"), "message": got.get("message"), "message_zh": got.get("message_zh")}
                self.store.settle(request, cost, answer)
                return answer
            clear = got.get("charged") is False and got.get("retry") != "same_key"
            self.store.settle(request) if clear else self.store.park(request)
            if code in ACCOUNT:
                raise Stop(message + (f" {got['top_up_url']}" if got.get("top_up_url") else ""))
            limited, tries = (limited + 1, tries) if code == "rate_limited" else (limited, tries + 1)
            wait = got.get("retry_after_seconds") or 4
            if limited >= 10 or tries >= (2 if got.get("retry") == "once" else 3) or wait > 90 or got.get("retry") in ("no", "after_fix"):
                self.silent += 1
                if self.silent >= 6:
                    raise Stop(say("连着 6 次没取到，先停下。过一会儿用同一条命令再跑", "Six in a row did not come back; stopping. Run the same command again in a while"))
                raise Later(say("没等到完整的回答", "no complete answer") if code == "no_answer" else message)
            time.sleep(wait)


def slim(got):
    """只留要用的：逐字的时间和下载地址不存。"""
    data = got.get("data") or {}
    if (data.get("item") or {}).get("segments"):
        data["item"]["segments"] = [{k: part.get(k) for k in ("start", "end", "text")} for part in data["item"]["segments"]]
    for item in [data.get("item") or {}, *(data.get("items") or [])]:
        item["ext"] = {k: v for k, v in (item.get("ext") or {}).items() if k in ("duration", "source")}
        item.pop("images", None)
    return {"code": "ok", "data": data, "page": got.get("page") or {}}


# ---------- 认链接 ----------

def label(platform):
    return PLATFORMS[platform]["name"][ENGLISH] if platform else ""


def read_link(text):
    """一个链接 → (平台, 是视频还是主页, 怎么问)。认不出返回 None。"""
    text = text.rstrip(".,;:!?)]}…")
    named = re.fullmatch(r"(\w+):([^/\s]+)", text)
    if named and named[1] in PLATFORMS:  # bilibili:8047632 这种写法，主页链接里没有编号时用
        return named[1], "creator", {PLATFORMS[named[1]]["keys"][-1]: named[2].lstrip("@")}, ""
    if re.fullmatch(r"v2_[0-9a-f]+@finder", text):
        return "wechat_channels", "creator", {"id": text}, ""
    host = re.match(r"(?:https?://)?([\w.-]+)", text)[1].lower()
    for platform, p in PLATFORMS.items():
        if not any(host == one or host.endswith("." + one) for one in p["hosts"]):
            continue
        url = text if text.startswith("http") else "https://" + text
        if video := re.search(p["video"], url):
            return platform, "video", {"id": video[1]}, url
        if creator := re.search(p["creator"], url):
            found = next(n for n, value in enumerate(creator.groups()) if value)
            return platform, "creator", {p["keys"][found]: unquote(creator.groups()[found])}, url
        if "short" in p and re.search(p["short"], url):
            return platform, "short", {"url": url}, url
        return platform, None, None, url
    return None


def blank(platform, url, target=None, **more):
    return {"platform": platform, "id": (target or {}).get("id"), "url": url, "target": target, "title": "", "author": "", "published": "",
            "seconds": None, "status": "todo", "why": "", "words": 0, "source": "", "lang": "", "segments": [], "text": "", "file": "", **more}


def describe(video, post):
    """把平台给的标题、作者、时长填进这一行，空的不盖掉已有的。"""
    author = post.get("author") or {}
    seconds = post.get("duration") or (post.get("ext") or {}).get("duration")
    title = post.get("title") or " ".join((post.get("text") or "").split())
    for name, value in (("title", title if len(title) <= 60 else title[:59] + "…"), ("author", author.get("name") or author.get("username")), ("published", post.get("published_at")),
                        ("seconds", seconds), ("url", post.get("url"))):
        if value and (name != "url" or not video["url"] or video["target"].get("url")):
            video[name] = value


def videos_from(links):
    """贴进来的一批 → 要转的视频，和要列作品的主页。"""
    rows, creators, seen = [], [], set()
    for text in links:
        got = read_link(text)
        platform, kind, target, url = got or (None, None, None, text)
        mark = json.dumps([platform, target or url], sort_keys=True)
        if mark in seen:
            continue
        seen.add(mark)
        if kind == "creator":
            creators.append((platform, target, url))
        elif kind in ("video", "short"):
            link = url if kind == "short" or "link" not in PLATFORMS[platform] else PLATFORMS[platform]["link"].format(target["id"])
            part = re.search(r"[?&]p=(\d+)", url)
            row = blank(platform, link.split("?")[0] if platform == "tiktok" else link, target)
            if platform == "bilibili" and part and int(part[1]) > 1:
                row.update(url=url, status="none", why=say(f"多 P 视频只能转第 1 P，这个链接是第 {part[1]} P", f"only part 1 of a multi-part video can be transcribed; this link is part {part[1]}"))
            rows.append(row)
        else:
            hint = say("快手主页链接换成 kuaishou:数字编号，或用 --creator 加这个人的任意一条视频链接", "use kuaishou:<numeric ID>, or --creator with a link to any of their videos") \
                if platform == "kuaishou" and "/profile/" in url else say("认不出这是哪个平台的视频", "not a video link this tool knows")
            rows.append(blank(platform, url, status="none", why=hint))
    return rows, creators


def list_creator(api, platform, target, url, latest):
    """一个主页最近 latest 条视频，图文不算。"""
    p, found, seen, cursor, pages = PLATFORMS[platform], [], set(), None, 0
    params = dict(target)
    if platform == "youtube" and "/shorts" in url:
        params["type"] = "short"
    price = api.price(p["list"])["max_charge"] * (2 if "url" in params else 1)  # 短链接要先查出是谁
    before = api.spent
    while sum(not v["pinned"] for v in found) < latest and pages < 100:
        got = api.ask(p["list"], {**params, **({"cursor": cursor} if cursor else {})}, price)
        if got["code"] != "ok":
            if pages:
                break
            raise Later(got.get("message" if ENGLISH else "message_zh") or got["code"])
        pages += 1
        for post in got["data"].get("items") or []:
            if post.get("type") == "video" and post["id"] not in seen:
                seen.add(post["id"])
                row = blank(platform, post.get("url") or p.get("link", "").format(post["id"]), {"id": post["id"]}, pinned=bool(post.get("is_pinned")), listed=True)
                describe(row, post)
                found.append(row)
        cursor = got["page"].get("next_cursor")
        if not cursor:
            break
    found = sorted(found, key=lambda v: v["published"] or "", reverse=True)[:latest]
    who = next((v["author"] for v in found if v["author"]), None) or next(iter(target.values()))
    print(say(f"{label(platform)} · {who}：最近 {len(found)} 条视频，翻了 {pages} 页，这一步花了 {usd(api.spent - before)}",
              f"{label(platform)} · {who}: latest {len(found)} videos, {pages} page(s) read, {usd(api.spent - before)} spent on this step"), flush=True)
    return found


def creator_of(api, link):
    """--creator 后面贴什么都行：主页链接、短链接，或这个人的任意一条视频链接。"""
    urls = URL.findall(link)
    got = read_link(urls[0] if urls else link.strip())
    if not got or not got[1]:
        raise Later(say("认不出这是谁的主页", "not a creator's page this tool knows"))
    platform, kind, target, url = got
    p = PLATFORMS[platform]
    if kind == "creator" or (kind == "short" and p.get("list_url")):
        return platform, target, url
    detail = api.ask(p["detail"], target)
    who = ((detail.get("data") or {}).get("item") or {}).get("author") or {}
    if not who.get(p["author"]):
        raise Later(say("从这条链接查不到作者，换成主页链接", "could not find the creator from this link; use the page link"))
    return platform, {p["keys"][-1] if p["author"] == "username" else "id": who[p["author"]]}, url


# ---------- 转一条 ----------

def transcript_request(video, captions):
    return {**video["target"], **({"lang": captions} if captions and not PLATFORMS[video["platform"]]["speech"] else {})}


def advance(api, video, captions):
    """往前走一步。返回还要等几秒（长视频在识别），或 None（这一条有结果了）。"""
    platform = video["platform"]
    p, endpoint = PLATFORMS[platform], f"{platform}.videos.transcript.get"
    if p["speech"] and (video["seconds"] or 0) > LONGEST:
        return finish(video, why=say("超过 2 小时，转不了", "over 2 hours, too long to transcribe"))
    known = bool(video.get("listed"))
    if not p["speech"] and not known:
        try:
            detail = api.ask(p["detail"], video["target"])
            if detail["code"] != "ok":
                return finish(video, why=say("视频看不到：删了、设了私密，或链接不对", "the video is deleted, private, or the link is wrong"))
            post, known = detail["data"]["item"], True
            describe(video, post)
            video["id"] = video["id"] or post.get("id")
        except Later:
            pass  # 只是标题没查到，稿子照取
    first = transcript_request(video, captions)
    got = api.ask(endpoint, first)
    item = (got.get("data") or {}).get("item") or {}
    if item.get("status") == "processing":
        job = item["job"]
        minutes = int(re.match(r"tr_(\d+)_", job)[1])
        rate = api.price(endpoint)
        video["cost"] = rate["price"] + minutes * rate["per_minute"]
        if not video.get("queued"):
            video["queued"] = time.time()
            print(say(f"  {label(platform)} · {video['title'][:30] or video['url']}：{minutes} 分钟，正在识别，好了就取",
                      f"  {label(platform)} · {video['title'][:30] or video['url']}: {minutes} minutes long, being transcribed, collected when ready"), flush=True)
            return item.get("retry_after_seconds") or 5
        got = api.ask(endpoint, {"job": job}, video["cost"], keep=lambda a: ((a.get("data") or {}).get("item") or {}).get("status") != "processing")
        if got.get("why") in ("job_gone", "no_such"):  # 凭证只留 24 小时，过了就重新交一次
            for old in (first, {"job": job}):
                api.store.forget(json.dumps([endpoint, old], sort_keys=True))
            if video.get("again"):
                raise Later(say("识别结果没取到", "the recognised text did not come back"))
            video.update(again=True, queued=None)
            return 0
        item = (got.get("data") or {}).get("item") or {}
        if item.get("status") == "processing":
            if time.time() - video["queued"] > 3600:
                raise Later(say("还在识别，过一会儿再跑来取", "still being recognised; run again later to collect it"))
            return item.get("retry_after_seconds") or 5
    if got["code"] != "ok":
        reasons = {"no_speech": say("没人说话（只有音乐或环境声）", "nobody speaks (music or background sound only)"),
                   "no_video": say("不是视频，是图文", "not a video but pictures")}
        plain = got.get("message" if ENGLISH else "message_zh") or got["code"]
        if got["code"] == "not_found" and not p["speech"]:
            some = f"“{captions}”" if captions else ""
            plain = say(f"{label(platform)} 上这条视频没有{some}字幕", f"{label(platform)} has no {captions + ' ' if captions else ''}captions for this video") if known \
                else say("没有字幕，或视频看不到", "no captions, or the video cannot be seen")
        elif got["code"] == "invalid_params" and "url" in video["target"]:
            plain = say("短链接打不开，或打开的是主页：主页请用 --creator", "the short link does not open, or opens a creator's page: use --creator for a page")
        return finish(video, why=reasons.get(got.get("why"), plain))
    describe(video, item.get("post") or {})
    video["id"] = video["id"] or item.get("post_id")
    segments = [s for s in item.get("segments") or [] if (s.get("text") or "").strip()]
    text = item.get("text") or " ".join(s["text"] for s in segments)
    video.update(segments=segments, lang=item.get("lang") or "", seconds=video["seconds"] or item.get("duration") or (segments[-1]["end"] if segments else None),
                 source="speech" if (item.get("ext") or {}).get("source") == "speech_recognition" else "captions")
    if not count(text):
        return finish(video, why=say("字幕里只有音乐和音效标注，没人说话", "the captions hold only music and sound labels, no speech") if text else say("返回里没有文字", "no text came back"))
    return finish(video, text)


def finish(video, text="", why=""):
    video.update(status="done" if text else "none", text=text, why=why, words=count(text))


def count(text):
    """字数：中日韩一字算一个，其他按词。[音乐] 这类标注不算。"""
    spoken = re.sub(r"\[[^\]]*\]|[♪♫]", " ", text)
    return len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]|[^\W_\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+(?:['’.-][^\W_\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+)*", spoken))


def run(api, videos, captions, parallel, checkpoint):
    """同时跑几条；长视频交上去之后先做别的，到点再来取。边跑边存，断电也留下已经取到的。返回为什么停下（没停是 None）。"""
    todo = [(0.0, n, v) for n, v in enumerate(videos) if v["status"] == "todo"]
    ready, busy, done, halt = threading.Condition(), 0, 0, []

    def work():
        nonlocal busy, done
        while True:
            with ready:
                while True:
                    if halt or not (todo or busy):
                        ready.notify_all()
                        return
                    todo.sort(key=lambda job: job[:2])
                    if todo and todo[0][0] <= time.time():
                        break
                    ready.wait(min(1.0, max(0.01, todo[0][0] - time.time())) if todo else 1.0)
                _, n, video = todo.pop(0)
                busy += 1
            wait = None
            try:
                wait = advance(api, video, captions)
            except Later as error:
                video.update(status="later", why=str(error))
            except OverCap as error:
                video.update(status="cap", why=say(f"到上限了：这条最多要 {usd(error.need)}", f"spending limit reached: this one needs up to {usd(error.need)}"))
            except Stop as error:
                halt.append(str(error))
            except Exception as error:  # 一条的回答古怪，不连累别的
                video.update(status="later", why=f"{type(error).__name__}: {error}")
            with ready:
                busy -= 1
                if wait is not None and not halt:
                    todo.append((time.time() + wait, n, video))
                elif video["status"] != "todo":
                    done += 1
                    shown = say(f"{video['words']} 字", f"{video['words']} words") if video["status"] == "done" else video["why"]
                    print(f"[{done}/{len(videos) - settled}] {label(video['platform'])} · {video['title'][:30] or video['url']} · {shown}", flush=True)
                ready.notify_all()

    settled = sum(v["status"] != "todo" for v in videos)
    threads = [threading.Thread(target=work, daemon=True) for _ in range(parallel)]
    for thread in threads:
        thread.start()
    saved, at = 0, 0.0
    try:
        while any(thread.is_alive() for thread in threads):
            threads[0].join(0.2) if threads[0].is_alive() else time.sleep(0.05)
            if done > saved and time.time() - at > 5:
                saved, at = done, time.time()
                checkpoint()
    except KeyboardInterrupt:  # 正在问的那几条编号已经记下，下次用同一个编号取回，不会扣两次
        halt.append(say("中途被停了", "it was interrupted"))
    return halt[0] if halt else None


# ---------- 写文件 ----------

def clock(seconds):
    if not seconds:
        return ""
    whole = int(float(seconds) + 0.5)
    return f"{whole // 3600}:{whole // 60 % 60:02d}:{whole % 60:02d}" if whole >= 3600 else f"{whole // 60}:{whole % 60:02d}"


def day(stamp):
    """中文平台按北京时间，英文输出按 UTC。"""
    if not stamp:
        return ""
    at = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return at.astimezone(timezone.utc if ENGLISH else timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")


def paragraphs(video):
    """把一句句的字幕连成段，每段开头写它从第几分几秒开始。"""
    if not video["segments"]:
        return video["text"]
    parts, text, start, last = [], "", 0, None
    for s in video["segments"]:
        line = " ".join(s["text"].split())
        gap = last is not None and s["start"] - last > 4
        if text and (len(text) > 700 or (gap and len(text) > 60) or (len(text) > (220 if re.search(r"[\u3400-\u9fff]", text) else 450) and re.search(r"[.!?。！？…”\"]$", text))):
            parts.append(f"[{clock(start) or '0:00'}] {text}")
            text = ""
        start = s["start"] if not text else start
        glue = "" if not text or re.search(r"[\u3040-\u30ff\u3400-\u9fff，。！？、；：]$", text) else " "
        text, last = text + glue + line, s["end"]
    return "\n\n".join(parts + [f"[{clock(start) or '0:00'}] {text}"])


def srt(video):
    at = lambda s: f"{int(s // 3600):02d}:{int(s // 60 % 60):02d}:{int(s % 60):02d},{int(round(s % 1 * 1000)) % 1000:03d}"
    return "\n".join(f"{n}\n{at(s['start'])} --> {at(s['end'])}\n{s['text'].strip()}\n" for n, s in enumerate(video["segments"], 1))


STATES = {"done": ("有", "yes"), "none": ("没有", "no"), "todo": ("还没取", "not yet"), "later": ("这次没取到", "not this time"), "cap": ("还没取", "not yet")}
SOURCES = {"speech": ("识别语音", "speech recognition"), "captions": ("平台字幕", "platform captions"), "": ("", "")}
COLUMNS = (("平台", "platform"), ("作者", "author"), ("标题", "title"), ("链接", "link"), ("发布时间", "published_utc"), ("时长", "length"),
           ("字数", "words"), ("有没有稿", "transcript"), ("为什么没有", "why_not"), ("稿子来源", "source"), ("字幕语言", "language"), ("文件", "file"))


def line(video):
    return [label(video["platform"]), video["author"], video["title"], video["url"], day(video["published"]), clock(video["seconds"]),
            video["words"] or "", STATES[video["status"]][ENGLISH], video["why"], SOURCES[video["source"]][ENGLISH], video["lang"], video["file"]]


def write(path, text, encoding="utf-8"):
    draft = path.with_name(path.name + ".tmp")
    with draft.open("w", encoding=encoding, newline="") as file:
        file.write(text)
    draft.replace(path)


def save(videos, out, with_srt):
    """每条一个 Markdown，一张总表，一份合集。"""
    bodies = []
    for n, v in enumerate(videos, 1):
        head = [v["title"] or v["url"], " · ".join(filter(None, (label(v["platform"]), v["author"], day(v["published"]), clock(v["seconds"]),
                say(f"{v['words']} 字", f"{v['words']} words") if v["words"] else "", SOURCES[v["source"]][ENGLISH] if v["words"] else ""))), v["url"]]
        body = paragraphs(v) if v["status"] == "done" else say("没有稿：", "No transcript: ") + (v["why"] or STATES[v["status"]][ENGLISH])
        block = f"{head[0]}\n\n{head[1]}\n{head[2]}\n\n{body}\n"
        if v["status"] in ("done", "none"):
            name = re.sub(r"[^\w-]", "_", str(v["id"] or f"link-{n}"))
            v["file"] = f"{v['platform'] or 'unknown'}-{name}.md"
            write(out / v["file"], "# " + block)
            if with_srt and v["status"] == "done" and v["segments"]:
                write(out / v["file"].replace(".md", ".srt"), srt(v))
        bodies.append("## " + block)
    table = [[c[ENGLISH] for c in COLUMNS], *map(line, videos)]
    with (out / "index.csv.tmp").open("w", encoding="utf-8-sig", newline="") as file:  # 带 BOM，Excel 打开中文不乱码
        writer = csv.writer(file)
        # = + - @ 开头的文字（前面有空格也算），Excel 会当公式算，前面加个单引号
        writer.writerows([["'" + c if isinstance(c, str) and re.match(r"\s*(?![+-]\d+(\.\d+)?$)[=+\-@＝＋－＠]", c) else c for c in row] for row in table])
    (out / "index.csv.tmp").replace(out / "index.csv")
    short = [[str(c).replace("|", "/").replace("\n", " ") for c in (row[0], row[2], row[5], row[6], row[7], row[8])] for row in table]
    rows = ["| " + " | ".join(row) + " |" for row in short]
    write(out / "all.md", say("# 全部文字稿", "# All transcripts") + "\n\n" + "\n".join([rows[0], "|---|---|---:|---:|---|---|", *rows[1:]]) + "\n\n" + "\n".join(bodies))


# ---------- 报价 ----------

def estimate(api, video, captions):
    """这一条还要花多少：(最多多少, 时长知不知道)。取过的是 0。"""
    p, endpoint = PLATFORMS[video["platform"]], f"{video['platform']}.videos.transcript.get"
    rate = api.price(endpoint)
    saved = lambda name, params: api.store and api.store.answer(json.dumps([name, params], sort_keys=True))
    cost = Decimal(0) if p["speech"] or video.get("listed") or saved(p["detail"], video["target"]) else api.price(p["detail"])["max_charge"]
    first = saved(endpoint, transcript_request(video, captions))
    job = ((first or {}).get("data") or {}).get("item", {}).get("job")
    if job:
        return (Decimal(0) if saved(endpoint, {"job": job}) else rate["price"] + int(re.match(r"tr_(\d+)_", job)[1]) * rate["per_minute"]), True
    if first:
        return cost, True
    if not p["speech"]:
        return cost + rate["price"], True
    if video["seconds"]:
        return (Decimal(0) if video["seconds"] > LONGEST else rate["price"] + -int(-float(video["seconds"]) // 60) * rate["per_minute"]), True
    return rate["max_charge"], False


def quote(api, videos, captions, cap, already, pages=()):
    """pages：还没列过作品的主页，每个 (列一页多少, 先查是谁多少)。"""
    todo = [v for v in videos if v["status"] == "todo"]
    total, unsure = Decimal(0), 0
    print(say(f"\n一共 {len(videos)} 条视频：", f"\n{len(videos)} videos:"))
    for platform in dict.fromkeys(v["platform"] for v in todo):
        mine = [estimate(api, v, captions) for v in todo if v["platform"] == platform]
        p, rate = PLATFORMS[platform], api.price(f"{platform}.videos.transcript.get")
        unknown = sum(not known for _, known in mine)
        if p["speech"]:
            how = say(f"每条 {usd(rate['price'])}，识别语音每分钟加 {usd(rate['per_minute'])}", f"{usd(rate['price'])} a video, plus {usd(rate['per_minute'])} a minute of speech recognition")
        else:
            how = say(f"字幕每条 {usd(rate['price'])}，单条链接查标题另加 {usd(api.price(p['detail'])['price'])}", f"captions {usd(rate['price'])} a video; a single link costs {usd(api.price(p['detail'])['price'])} more for its title and length")
        print(say(f"  {label(platform)} {len(mine)} 条，最多 {usd(sum(c for c, _ in mine))}（{how}）", f"  {label(platform)}: {len(mine)}, at most {usd(sum(c for c, _ in mine))} ({how})"))
        total, unsure = total + sum(c for c, _ in mine), unsure + unknown
    print(say(f"最多 {usd(total)}", f"At most {usd(total)}")
          + (say("，另加列作品，每页 ", ", plus listing the videos, a page at ") + say("、", ", ").join(dict.fromkeys(usd(page) for page, _ in pages)) if pages else "") + (say(f"，其中 {unsure} 条多长要跑起来才知道，先按 5 分钟以内算，更长的按实际分钟数", f"; the length of {unsure} is only known once it runs: counted as 5 minutes or less, longer ones cost by the minute") if unsure else "")
          + say(f"。上限 {usd(cap)}，这个文件夹已经花了 {usd(already)}。", f". Limit {usd(cap)}, {usd(already)} already spent in this folder."))
    # 每次开口前先占住这一次的最高价，所以上限要比总价多留一条的余地
    room = max((api.price(f"{v['platform']}.videos.transcript.get")["max_charge"] for v in todo if total), default=Decimal(0))
    need = (total + already + room + sum(page + who for page, who in pages)).quantize(Decimal("0.01"), "ROUND_CEILING")
    if need > cap:
        print(say(f"上限可能不够全部转完：能转几条是几条，剩下的写明。要一次转完，加 --max-spend {need}",
                  f"The limit may not cover all of them: it does as many as it can and names the rest. To do all, add --max-spend {need}"))


def find_key():
    """Key 依次找：环境变量、当前目录和本脚本目录的 .env、以前用 DataXAPI 命令行登录时存下的那一把。只发给 DataXAPI，不打印。"""
    if os.environ.get("DATAXAPI_API_KEY", "").strip():
        return os.environ["DATAXAPI_API_KEY"].strip()
    for file in (Path(".env"), HERE / ".env"):
        if file.exists():
            found = re.search(r"^\s*(?:export\s+)?DATAXAPI_API_KEY\s*=\s*[\"']?([^\s\"'#]+)", file.read_text("utf-8-sig"), re.M)
            if found:
                return found[1]
    try:
        login = Path(os.environ.get("DATAXAPI_CONFIG") or Path.home() / ".config" / "dataxapi" / "config.json")
        return str(json.loads(login.read_text("utf-8")).get("api_key") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def main():
    global ENGLISH
    ENGLISH = "--en" in sys.argv
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):  # 一行一行马上显示；Windows 命令行打不出的字换成问号，不报错
            stream.reconfigure(line_buffering=True, errors="replace")
    sign_up = say(f"https://dataxapi.com/zh/signin/?ref={SOURCE}", f"https://dataxapi.com/signin/?ref={SOURCE}")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("links", nargs="*", help="视频链接、主页链接、整段分享文字 / video links, creators' pages, share texts")
    parser.add_argument("--file", type=Path, help="链接写在文件里 / a file of links")
    parser.add_argument("--creator", action="append", default=[], help="一个博主：主页链接，或他任意一条视频的链接 / a creator's page, or a link to any of their videos")
    parser.add_argument("--latest", type=int, default=10, help="每个博主取最近几条视频，默认 10 / latest N videos of each creator")
    parser.add_argument("--max-spend", type=Decimal, default=Decimal("0.50"), help="这个输出文件夹一共最多花多少美元，默认 0.50 / the most this output folder may cost, in USD")
    parser.add_argument("--out", type=Path, default=Path("out"), help="输出文件夹，默认 out / output folder")
    parser.add_argument("--plan", action="store_true", help="只报价，不转 / quote only")
    parser.add_argument("--refresh", action="store_true", help="重新看主页有没有新视频，没有稿的再问一遍 / read creators' pages again and ask again for videos without a transcript")
    parser.add_argument("--srt", action="store_true", help="另存 SRT 字幕 / also save SRT subtitles")
    parser.add_argument("--captions", metavar="LANG", help="YouTube、TikTok 要哪种语言的字幕，如 en、es / caption language")
    parser.add_argument("--parallel", type=int, default=2, help="同时转几条，默认 2；充过值的账户可以到 8 / videos at a time")
    parser.add_argument("--en", action="store_true", help="output in English")
    args = parser.parse_args()
    if not args.max_spend.is_finite() or args.max_spend <= 0 or args.latest < 1 or not 1 <= args.parallel <= 8:
        parser.error("--max-spend > 0, --latest >= 1, --parallel 1-8")
    pasted = "\n".join(args.links + ([args.file.read_text("utf-8-sig")] if args.file else []))
    pasted = "\n".join(x for x in pasted.splitlines() if not x.lstrip().startswith("#"))
    links = URL.findall(pasted) + re.findall(rf"(?:^|\s)((?:{'|'.join(PLATFORMS)}):[^/\s]+|v2_[0-9a-f]+@finder)", pasted)
    if not links and not args.creator:
        parser.error(say("给几条视频链接，或 --creator 加主页链接", "give some video links, or --creator with a page link"))

    key = find_key()
    quoting = args.plan or not key  # 只报价：只读价格和这个文件夹里已经取过的，不发收费请求
    videos, creators = videos_from(links)
    guess = [read_link((URL.findall(link) or [link.strip()])[0]) for link in args.creator]
    listing = {c[0] for c in creators} | {g[0] for g in guess if g}
    halted, store = None, None
    try:
        if not quoting or (args.out / ".progress.sqlite3").exists():
            store = Store(args.out, args.max_spend)
        api = Api(key, store, quoting)
        api.read_prices({v["platform"] for v in videos if v["status"] == "todo"} | listing, listing)
        if not key:
            print(say("没有 Key，只报价，不花钱。", "No key: quote only, nothing is spent."))
        if args.refresh and store:
            if quoting:
                store.db.execute("begin")  # 报价不改记录：不提交，退出就作废
            lists = {p["list"] for p in PLATFORMS.values()}
            for request, answer, sent in store.db.execute("select request, answer, sent from asked where request like '[%'").fetchall():
                if json.loads(request)[0] in lists or (json.loads(answer)["code"] != "ok" if answer else time.time() - sent > KEEP):
                    store.forget(request)
        single = videos
        for dry in (True, False):  # 先只读价格和取过的，把最多花多少报出来，才开始花钱
            api.quoting, videos, pages = dry, list(single), []
            for link in [*args.creator, *creators]:
                url = link if isinstance(link, str) else link[2] or ":".join((link[0], *link[1].values()))
                try:
                    who = creator_of(api, link) if isinstance(link, str) else link
                    known = {(v["platform"], v["id"]) for v in videos}
                    videos += [v for v in list_creator(api, *who, args.latest) if (v["platform"], v["id"]) not in known]
                except Unasked:
                    platform, kind, _, url = read_link((URL.findall(link) or [link.strip()])[0]) if isinstance(link, str) else (link[0], "creator", None, url)
                    url = url or link
                    p = PLATFORMS[platform]
                    page = api.price(p["list"])["max_charge"]
                    find = Decimal(0) if kind == "creator" else page if kind == "short" and p.get("list_url") else api.price(p["detail"])["max_charge"]
                    pages.append((page, find))
                    print(say(f"{label(platform)} · {url}：列作品每页 {usd(page)}" + (f"，先查是谁 {usd(find)}" if find else "") + f"，再转最近 {args.latest} 条",
                              f"{label(platform)} · {url}: {usd(page)} for each page of the list" + (f", {usd(find)} to find whose it is" if find else "") + f", then the latest {args.latest} videos"))
                    videos += [blank(platform, "", {"id": f"?{len(pages)}-{n}"}, listed=True) for n in range(args.latest)]
                except (Later, OverCap) as error:
                    why = str(error) if isinstance(error, Later) else say("到上限了", "spending limit reached")
                    videos.append(blank(None, url, status="later", why=say("作品列表没取到：", "could not list the videos: ") + why))
                    print(f"{url}: {why}")
            quote(api, videos, args.captions, args.max_spend, store.total(settled=True) if store else Decimal(0), pages)
            if quoting or not pages:
                break
            print(say("\n先列作品，再按实际的条数和长度重报一次。", "\nListing the videos first; the quote is then made again from what is there."))
        if not key:
            print(say(f"领 Key，免费试用最多 333 次，不用绑卡：{sign_up}\n自己填进 .env 的 DATAXAPI_API_KEY= 后面，再跑同一条命令。",
                      f"Get a key, free trial of up to 333 calls, no card: {sign_up}\nPut it in .env after DATAXAPI_API_KEY= yourself, then run the same command."))
            return 0
        if args.plan:
            print(say("以上是报价，还没转，没花钱。去掉 --plan 再跑就开始。", "This is the quote: nothing was transcribed, nothing spent. Run it again without --plan to start."))
            return 0
        print()
        api.quoting = False
        halted = run(api, videos, args.captions, args.parallel, lambda: save(videos, args.out, args.srt))
    except Stop as error:
        halted = str(error)
    except KeyboardInterrupt:
        halted = say("中途被停了", "it was interrupted")
    if quoting:
        print(halted, file=sys.stderr)
        return 1
    save(videos, args.out, args.srt)
    states = [v["status"] for v in videos]
    left = sum(s in ("todo", "later", "cap") for s in states)
    print(say(f"\n有稿 {states.count('done')} 条，没有稿 {states.count('none')} 条" + (f"，还差 {left} 条" if left else "") + "。",
              f"\n{states.count('done')} with a transcript, {states.count('none')} without" + (f", {left} still to do" if left else "") + "."))
    for v in videos:
        if v["status"] != "done":
            print(f"  {label(v['platform'])} · {v['title'][:40] or v['url']}: {v['why'] or STATES[v['status']][ENGLISH]}")
    with store.turn:
        held = store.db.execute("select count(*) from asked where answer is null").fetchone()[0]
    print(say(f"这次花了 {usd(api.spent)}，这个文件夹一共 {usd(store.total())}", f"This run cost {usd(api.spent)}; this folder {usd(store.total())} in all")
          + (say(f"（含 {held} 个没等到回答的，按最高价先占着）", f" (with {held} unanswered, held at their top price)") if held else "") + say(f"。都在 {args.out}/：index.csv 总表，all.md 合集。", f". In {args.out}/: index.csv is the table, all.md has everything."))
    if halted:
        print(say(f"停下了：{halted}。用同一条命令再跑，会接着来。", f"Stopped: {halted}. Run the same command again to go on."))
    elif left:
        print(say("差的那几条，用同一条命令再跑一次就会补。", "Run the same command again for the rest."))
    return 1 if left or halted else 0


if __name__ == "__main__":
    for stop in (signal.SIGINT, signal.SIGTERM):  # 被超时掐断也先把取到的存好
        signal.signal(stop, signal.default_int_handler)
    sys.exit(main())
