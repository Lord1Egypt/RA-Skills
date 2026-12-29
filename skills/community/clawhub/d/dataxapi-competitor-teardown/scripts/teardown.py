#!/usr/bin/env python3
"""One website in, one report out: where its visitors come from, which words and pages bring them, the ads it runs,
what people say about it, and whether AI assistants recommend it. Every line links to where it was read.

    python3 teardown.py photoroom.com --plan                                      the most it can cost; free
    python3 teardown.py photoroom.com --brand Photoroom \\
        --ask "best background remover app" --ask "how to make product photos with AI"
    python3 teardown.py insta360.com --brand Insta360 --cn 影石 --versus DJI,GoPro   adds Xiaohongshu and Douyin
    python3 teardown.py photoroom.com --brand Photoroom --quick                   a first look for a fifth of the price
    python3 teardown.py --render --out teardown-photoroom.com                     puts findings.md on top; free, offline

Writes report.html (one file, opens anywhere), report.md and report.json into teardown-<site>/. The script fetches,
sorts and counts; what it means is for whoever reads it: write that into findings.md and run --render.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shlex
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dataxapi_client as dx  # noqa: E402
from dataxapi_client import Api, Missed, Stop, Store, say, share, short, usd  # noqa: E402

SOURCE = "skill.competitor-teardown"
CLOSE = 0.45  # below it, "similar" sites are whatever everybody visits
ASSISTANTS = (("chatgpt.answers.get", "ChatGPT"), ("google_search.ai_overviews.get", "Google AI Overview"))


# ---------- what is asked ----------

def calls_for(site, brand, cn, questions, region, quick=False):
    """name -> (endpoint, parameters). The wording of each search is what was found to bring opinions and not noise."""
    calls = {
        "traffic": ("similarweb.sites.metrics", {"domain": site}),
        "similar": ("similarweb.sites.related", {"domain": site}),
        "overview": ("semrush.domains.metrics", {"domain": site, "region": region}),
        "pages": ("seo.domains.pages.list", {"domain": site, "region": region}),
        "words": ("seo.domains.ranked_keywords.list", {"domain": site, "region": region}),
        "google_ads": ("google.domains.ads.list", {"domain": site}),
        "meta_ads": ("meta.ads.search", {"query": brand}),
        "reddit_review": ("reddit.posts.search", {"query": f"{brand} review", "published_within": "year"}),
        "reddit_versus": ("reddit.posts.search", {"query": f"{brand} alternative", "published_within": "year"}),
        "x": ("x.posts.search", {"query": f'"{brand}" vs -giveaway'}),
        "youtube": ("youtube.videos.search", {"query": f"{brand} review", "published_within": "year"}),
        "trustpilot": ("trustpilot.companies.reviews.list", {"domain": site}),
    }
    if quick:  # the two dear ones: the overview holds the first few words of its own
        del calls["pages"], calls["words"]
    if cn:
        calls["xiaohongshu"] = ("xiaohongshu.notes.search", {"query": f"{cn} 避雷"})
        calls["douyin"] = ("douyin.videos.search", {"query": f"{cn} 值得买吗"})
    for n, question in enumerate(questions):
        for endpoint, _ in ASSISTANTS:
            calls[f"ai {n} {endpoint}"] = (endpoint, {"prompt": question, "country": region})
    return calls


# ---------- reading the answers ----------

COUNTRIES = dict(pair.split(":") for pair in (
    "US:美国 CN:中国 HK:中国香港 TW:中国台湾 MO:中国澳门 JP:日本 KR:韩国 IN:印度 ID:印度尼西亚 PH:菲律宾 VN:越南 TH:泰国 MY:马来西亚 SG:新加坡 PK:巴基斯坦 BD:孟加拉国 "
    "GB:英国 DE:德国 FR:法国 IT:意大利 ES:西班牙 NL:荷兰 PL:波兰 RU:俄罗斯 UA:乌克兰 TR:土耳其 SE:瑞典 CH:瑞士 BE:比利时 PT:葡萄牙 RO:罗马尼亚 "
    "CA:加拿大 MX:墨西哥 BR:巴西 AR:阿根廷 CO:哥伦比亚 CL:智利 PE:秘鲁 AU:澳大利亚 NZ:新西兰 EG:埃及 NG:尼日利亚 ZA:南非 KE:肯尼亚 MA:摩洛哥 SA:沙特阿拉伯 AE:阿联酋 IL:以色列 IR:伊朗").split())
FORMATS = {"video": "视频", "image": "图片", "text": "文字", "carousel": "轮播"}


def country(code, name=None):
    return say(name or code, COUNTRIES.get(code) or name or code)


def form(name):
    return say(name, FORMATS.get(name, name)) or "?"


def flat(text):
    return re.sub(r"[^\w]+", "", str(text or "").lower())


def lead(text, most=220):
    text = " ".join(str(text or "").split())
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0] + "…"


def day(stamp):
    return (stamp or "")[:10]


def host(url):
    return re.sub(r"^www\.", "", (urlsplit(url or "").hostname or "").lower())


def moment(stamp):
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def days_since(stamp):
    return max(0, (datetime.now(timezone.utc) - moment(stamp)).days) if moment(stamp) else None


def ran_for(ad):
    """Days from an ad's first showing to its last."""
    first, last = moment(ad.get("first_shown_at")), moment(ad.get("last_shown_at"))
    return max(0, (last - first).days) if first and last else None


def running(ad):
    """Seen in the last week: an ad that stopped is not one that is kept on."""
    return ad.get("last_shown_at") is None or (days_since(ad["last_shown_at"]) or 0) <= 7


def own_profile(url):
    """A person's own page on the site (/@someone): not one of its pages to compete with, and nobody's name belongs in a report."""
    return urlsplit(url or "").path.startswith("/@")


class Report:
    """Sections of blocks, plain data: the page, the Markdown and report.json are written from the same ones."""

    def __init__(self):
        self.sections = []

    def section(self, title):
        self.sections.append({"title": title, "blocks": []})

    def add(self, kind, **what):
        self.sections[-1]["blocks"].append({"kind": kind, **what})

    def text(self, text):
        self.add("text", text=text)

    def missing(self, got, name):
        """Why a part is empty, in place of an empty table."""
        reason = say("nothing was found", "没查到") if got and got.get("code") in ("ok", "not_found") else (got or {}).get(dx.say("message", "message_zh")) or say("not fetched this time; run the same command again", "这次没取到，用同一条命令再跑一次")
        self.text(f"{name}: {reason}{say('.', '。')}")


def link(text, url):
    return {"text": text, "url": url}


def items(got):
    return (got or {}).get("items") or []


def traffic(report, got, site):
    report.section(say("1. How much traffic, and from where", "一、有多少流量，从哪来"))
    item = (got["traffic"] or {}).get("item") or {}
    if item.get("monthly_visits"):
        history = sorted((m["month"], m["visits"]) for m in item.get("visits_history") or [] if m.get("visits") is not None)[-3:]
        change = f"{(history[-1][1] / history[0][1] - 1) * 100:+.0f}%" if len(history) == 3 and history[0][1] else ""
        tiles = [(say("Visits a month", "月访问量"), short(item["monthly_visits"]), (item.get("snapshot") or "")[:7]),
                 (say("Over three months", "三个月变化"), change or say("not known", "没查到"), f"{history[0][0]} → {history[-1][0]}" if history else ""),
                 (say("Sent by AI assistants", "AI 带来的"), share(item.get("gen_ai_share")) or say("not known", "没查到"),
                  say(f"about {short(item['monthly_visits'] * item['gen_ai_share'])} visits", f"约 {short(item['monthly_visits'] * item['gen_ai_share'])}次") if item.get("gen_ai_share") else "")]
        search = (got["overview"] or {}).get("item") or {}
        if search.get("organic_traffic") is not None:
            tiles.append((say(f"Google organic, {search.get('region')}", f"谷歌自然搜索（{country(search.get('region'))}）"), short(search["organic_traffic"]), say("visits a month, another method", "每月访问，另一种算法")))
        report.add("tiles", tiles=tiles)
        report.add("bars", title=say("Visits by month", "每月访问量"), rows=[(month, visits, short(visits)) for month, visits in history])
        channels = [(say("Organic search", "自然搜索"), item.get("organic_search_share")), (say("Direct", "直接访问"), item.get("direct_share")), (say("Referrals", "外链跳转"), item.get("referral_share")),
                    (say("Paid search", "付费搜索"), item.get("paid_search_share")), (say("Organic social", "社交（自然）"), item.get("organic_social_share")), (say("Paid social", "社交（付费）"), item.get("paid_social_share")),
                    (say("Display ads", "展示广告"), item.get("display_ads_share")), (say("Email", "邮件"), item.get("email_share")), (say("Affiliates", "联盟"), item.get("affiliate_share")), (say("AI assistants", "AI 助手"), item.get("gen_ai_share"))]
        report.add("bars", title=say("How visitors arrive", "访客怎么来的"), rows=[(name, value, share(value)) for name, value in sorted(((n, v) for n, v in channels if v is not None), key=lambda x: -x[1])])
        report.add("bars", title=say("Top countries", "主要国家和地区"), rows=[(country(c.get("code"), c.get("country")), c["share"], share(c["share"])) for c in (item.get("top_countries") or []) if c.get("share") is not None][:5])
        report.text(say("Visits, countries and channels are estimates for the whole site. The Google figure is an estimate of one part of it, by another method: do not subtract one from the other.",
                        "访问量、国家、渠道是对整站的估算。谷歌自然搜索是对其中一部分的估算，算法不同，不要拿来相减。"))
    else:
        report.missing(got["traffic"], say("Traffic", "流量"))
    close = [x for x in items(got["similar"]) if (x.get("similarity") or 0) >= CLOSE]
    if close:
        report.add("table", title=say("Sites its visitors also look at", "访客还会看的同类网站"), head=[say("Site", "网站"), say("Similarity", "相似度"), say("What it is", "是做什么的")],
                   rows=[[link(x["domain"], f"https://{x['domain']}"), f"{x['similarity'] * 100:.0f}%", lead(x.get("description"), 110)] for x in close[:8]], right=[1])
    elif items(got["similar"]):
        near = items(got["similar"])[0]
        report.text(say(f"No site shares its visitors closely: the nearest, {near['domain']}, is at {near['similarity'] * 100:.0f}%, so that list is left out.",
                        f"没有访客特别接近的网站：最像的 {near['domain']} 也只有 {near['similarity'] * 100:.0f}%，所以不列名单。"))


def words(report, got, brand, region, quick=False):
    report.section(say("2. Which words and pages bring search traffic", "二、靠哪些词和页面拿搜索流量"))
    where = say(f"Google, {region}", f"谷歌{country(region)}")
    if quick:
        first = [x for x in ((got["overview"] or {}).get("item") or {}).get("top_keywords") or [] if not own_profile(x.get("url"))]
        if not first:
            return report.missing(got["overview"], say("Words", "词"))
        report.add("table", title=say(f"The words that bring it most ({where})", f"带流量最多的几个词（{where}）"), head=[say("Word", "词"), say("Rank", "排名"), say("Searches a month", "月搜索量"), say("Difficulty", "难度"), say("Visits it brings", "带来的流量"), say("Page", "页面")],
                   rows=[[x["keyword"], x.get("position"), short(x.get("volume")), x.get("difficulty"), short(x.get("traffic")), link(urlsplit(x.get("url") or "").path or "/", x.get("url"))] for x in first], right=[1, 2, 3, 4])
        return report.text(say("The quick version shows these few. Run it without --quick for the pages that bring the most and twenty words without its own name.", "快查版只列这几个。不带 --quick 再跑，会有流量最多的页面，和去掉它自己名字以后的二十个词。"))
    pages = sorted(items(got["pages"]), key=lambda x: -(x.get("monthly_traffic") or 0))
    if pages:
        report.add("table", title=say(f"Pages with the most search traffic ({where})", f"搜索流量最多的页面（{where}）"), head=[say("Page", "页面"), say("Visits a month", "月流量"), say("Words it ranks for", "有排名的词"), say("In the top 3", "排前三的词")],
                   rows=[[link(re.sub(r"^https?://(www\.)?", "", x["url"]), x["url"]), short(x.get("monthly_traffic")), short(x.get("keywords")), short(x.get("keywords_top_3"))] for x in pages[:12]], right=[1, 2, 3])
    else:
        report.missing(got["pages"], say("Pages", "页面"))
    ranked = sorted(items(got["words"]), key=lambda x: -(x.get("traffic") or 0))
    if ranked:
        own = [x for x in ranked if flat(brand) in flat(x["keyword"])]
        others = [x for x in ranked if x not in own and not own_profile(x.get("url"))]
        total = sum(x.get("traffic") or 0 for x in ranked)
        if total:
            mine = sum(x.get("traffic") or 0 for x in own) / total
            report.text(say(f"Of the traffic of the {len(ranked)} words read, {share(mine)} comes from searches for its own name; the rest are words anyone could compete for.",
                            f"读到的 {len(ranked)} 个词带来的流量里，{share(mine)} 是搜它自己名字来的，其余是谁都能争的词。"))
        report.add("table", title=say(f"Words that bring traffic, its own name left out ({where})", f"带流量的词，去掉它自己的名字（{where}）"),
                   head=[say("Word", "词"), say("Rank", "排名"), say("Searches a month", "月搜索量"), say("Difficulty", "难度"), say("Visits it brings", "带来的流量"), say("Page", "页面")],
                   rows=[[x["keyword"], x.get("rank"), short(x.get("volume")), x.get("difficulty"), short(x.get("traffic")), link(urlsplit(x["url"]).path or "/", x["url"])] for x in others[:20]], right=[1, 2, 3, 4])
    else:
        report.missing(got["words"], say("Words", "词"))


def ads(report, got, names, site):
    """An ad that leads to the site is not always the site's own: a form builder's customers send people there too."""
    report.section(say("3. The ads it is running", "三、在投的广告"))
    by = lambda x: (x.get("advertiser") or {}).get("name") or "?"
    named = lambda x: any(flat(name) in flat(by(x)) for name in names)
    listed = lambda ads: say(", ", "、").join(say(f"{n} ({c})", f"{n}（{c} 条）") for n, c in Counter(by(x) for x in ads).most_common(5))

    def firms(ads):
        """Only those with three ads or more by name: the rest may be one person's."""
        count = Counter(by(x) for x in ads)
        many = [x for x in ads if count[by(x)] >= 3]
        rest = sum(c < 3 for c in count.values())
        return say(" and ", "，").join(x for x in (listed(many), say(f"{rest} other{'s' if rest > 1 else ''}", f"另有 {rest} 家") if rest else "") if x)
    google = items(got["google_ads"])
    own = [x for x in google if named(x)]
    rest = [x for x in google if not named(x)]
    if google:
        kinds = say(", ", "、").join(say(f"{c} {k}", f"{k} {c} 条") for k, c in Counter(form(x.get("format")) for x in own or google).most_common())
        report.text(say(f"Google: the first page of ads leading to this site holds {len(google)}, {len(own)} of them from advertisers with its name: {listed(own) or 'none'}. By format: {kinds}.",
                        f"谷歌：落到这个网站的广告，第一页有 {len(google)} 条，其中 {len(own)} 条的投放方带它的名字：{listed(own) or '没有'}。形式：{kinds}。"))
        if rest:
            report.text(say(f"The other {len(rest)} are from {firms(rest)}: its own company under another name, or customers and partners sending people there.",
                            f"另外 {len(rest)} 条的投放方是 {firms(rest)}：可能是它公司的别的名字，也可能是客户、伙伴把人引到这里。"))
        on = [x for x in own or google if running(x)]
        if not on:
            report.text(say("None of these was seen in the last seven days.", "这些广告最近 7 天都没再出现过。"))
        else:
            report.add("table", title=say("Google ads still running, the longest first (one kept on is usually one that pays)", "谷歌上还在投的，投得最久的在前（一直没停的，多半是划算的）"), head=[say("Ad", "广告"), say("Format", "形式"), say("Advertiser", "投放方"), say("First seen", "首次出现"), say("Last seen", "最近出现"), say("Days", "投了几天")],
                       rows=[[link(say("open", "打开"), x["url"]), form(x.get("format")), by(x), day(x.get("first_shown_at")), day(x.get("last_shown_at")), ran_for(x)] for x in sorted(on, key=lambda x: -(ran_for(x) or 0))[:8]], right=[5])
    else:
        report.missing(got["google_ads"], say("Google ads", "谷歌广告"))
    found = items(got["meta_ads"])
    if not found:
        return report.missing(got["meta_ads"], say("Meta ads (Facebook, Instagram)", "Meta 广告（Facebook、Instagram）"))
    leads = lambda x: host(x.get("landing_url")) == site or host(x.get("landing_url")).endswith("." + site)
    own = [x for x in found if any(flat(by(x)) == flat(name) for name in names) or (named(x) and leads(x))]
    report.text(say(f"Meta (Facebook, Instagram): {len(found)} ads found by its name, {len(own)} of them its own.", f"Meta（Facebook、Instagram）：按名字搜到 {len(found)} 条，其中 {len(own)} 条是它自己投的。"))
    same = {}
    for x in sorted((x for x in own if running(x)), key=lambda x: x.get("first_shown_at") or "9"):
        same.setdefault(flat(x.get("text") or x.get("title"))[:80] or x["id"], []).append(x)
    if same:
        report.add("table", title=say("Its Meta ads, by text", "它的 Meta 广告，按文案归好"), head=[say("Text", "文案"), say("Ads", "条数"), say("Format", "形式"), say("Leads to", "落到哪"), say("Running since", "开始投"), say("Ad", "广告")],
                   rows=[[lead(x[0].get("text") or x[0].get("title"), 200) or say("(no text)", "（没有文字）"), len(x), form(x[0].get("format")), host(x[0].get("landing_url")), day(x[0].get("first_shown_at")), link(say("open", "打开"), x[0]["url"])] for x in sorted(same.values(), key=lambda x: -len(x))[:8]], right=[1])
    alike, others = [x for x in found if x not in own and named(x)], [x for x in found if not named(x) and leads(x)]
    if alike:
        report.text(say(f"Meta pages with its name in theirs, a branch of it or another company: {firms(alike)}.", f"Meta 上名字里带它的主页，可能是它的分部，也可能是别家公司：{firms(alike)}。"))
    if others:
        report.text(say(f"Other Meta pages whose ads lead to it, usually customers: {firms(others)}.", f"还有别的 Meta 主页把人引到它这里，多半是它的客户：{firms(others)}。"))


def voices(report, got, brand, cn):
    report.section(say("4. What people say about it", "四、别人怎么说它"))
    count = lambda x, *names: next((x["metrics"][n] for n in names if (x.get("metrics") or {}).get(n) is not None), None)

    def posts(name, title, note, url=lambda x: x.get("url"), marks=(), most=8, needs=brand, like=None):
        got_it = [x for key in name.split("+") for x in items(got.get(key))]
        seen, kept = set(), []
        for x in got_it:
            words = f"{x.get('title') or ''} {x.get('text') or ''}"
            by = flat((x.get("author") or {}).get("username")) + " " + flat((x.get("author") or {}).get("name"))
            if x["id"] in seen or (needs and flat(needs) not in flat(words)) or (like and not re.search(like, words, re.I)) or flat(brand) in by or (days_since(x.get("published_at")) or 0) > 730:  # not about it, its own account, or old
                continue
            seen.add(x["id"])
            kept.append(x)
        if name == "youtube":
            kept.sort(key=lambda x: -(count(x, "views") or 0))
        if not kept:
            return report.missing(got.get(name.split("+")[0]), title)
        report.add("quotes", title=title, note=note, rows=[
            {"title": lead(x.get("title"), 140), "text": "" if lead(x.get("text"), 60) == lead(x.get("title"), 60) else lead(x.get("text")), "url": url(x), "date": day(x.get("published_at")),
             "marks": " · ".join(f"{short(value)} {what}" for value, what in ((count(x, metric), what) for metric, what in marks) if value is not None)} for x in kept[:most]])

    comments, likes = ("comments", say("comments", "评论")), ("likes", say("likes", "赞"))
    posts("reddit_review+reddit_versus", "Reddit", say(f"Searched “{brand} review” and “{brand} alternative”, the last year.", f"搜的是“{brand} review”和“{brand} alternative”，近一年。"), marks=(comments,), most=12)
    reviews = items(got["trustpilot"])
    if reviews:
        stars = Counter(round(x["rating"]) for x in reviews if x.get("rating"))
        report.add("bars", title=say(f"Trustpilot: the latest {len(reviews)} reviews by stars", f"Trustpilot：最近 {len(reviews)} 条评价的星级"), rows=[(f"{n}★", stars.get(n, 0), str(stars.get(n, 0))) for n in (5, 4, 3, 2, 1)])
        low = [x for x in reviews if (x.get("rating") or 5) <= 2]
        if low:
            report.add("quotes", title=say("Trustpilot: one and two stars", "Trustpilot：一星和两星"), note=say("Among those latest reviews only.", "只看这批最近的。"),
                       rows=[{"title": lead(x.get("title"), 140), "text": lead(x.get("text")), "url": x.get("url"), "date": day(x.get("published_at")), "marks": f"{x['rating']}★"} for x in low[:6]])
    else:
        report.missing(got["trustpilot"], "Trustpilot")
    posts("youtube", "YouTube", say(f"Searched “{brand} review”, the last year.", f"搜的是“{brand} review”，近一年。"), marks=(("views", say("views", "播放")),), most=6)
    posts("x", say("X: compared with others", "X：拿它和别家比的"), say(f"Searched “{brand}” with “vs”; its own account left out.", f"搜的是带“{brand}”和“vs”的帖子，去掉它自己的账号。"), marks=(likes, ("views", say("views", "浏览"))), most=6,
          like=rf"{re.escape(brand)}[^.!?\n]{{0,16}}\bvs\b(?! code)|\bvs\b[^!?\n]{{0,16}}{re.escape(brand)}")
    if cn:
        posts("xiaohongshu", say("Xiaohongshu (RedNote)", "小红书"), say(f"Searched “{cn} 避雷” (what to avoid), so it leans to complaints. Where the website will not open a note, search its title in the app.", f"搜的是“{cn} 避雷”，所以偏差评。网页版打不开哪篇，就在 App 里搜它的标题。"), url=lambda x: x.get("url") or f"https://www.xiaohongshu.com/explore/{x['id']}", marks=(likes, comments), most=8, needs=None)
        posts("douyin", say("Douyin", "抖音"), say(f"Searched “{cn} 值得买吗” (is it worth buying).", f"搜的是“{cn} 值得买吗”。"), marks=(likes, comments), most=6, needs=None)


def in_order(text, names):
    """Which of the names an answer holds, in the order they first come up. A name that is also an everyday word in the
    answer (remove, for remove.bg) counts only when written as the whole address."""
    plain, at = re.sub(r"\]\(https?://[^)]*\)|https?://\S+", " ", text), {}
    for label, name in names.items():
        word = re.escape(label.lower())
        everyday = name != label and (re.search(rf"(?<![\w.]){word}(?![\w.])", plain) or not re.search(rf"(?i:(?<!\w){word}(?!\w))(?! [a-z])", plain))
        found = re.search(rf"(?<!\w){re.escape(name if everyday else label)}(?!\w)", plain, re.I)
        if found:
            at[name] = found.start()
    return sorted(at, key=at.get)


def assistants(report, got, brand, site, questions, versus=()):
    report.section(say("5. Whether AI assistants recommend it", "五、AI 推不推荐它"))
    if not questions:
        return report.text(say("No questions were asked. Add two to five that its customers would ask, each as --ask \"…\", and run it again: only those are paid for.",
                               "这次没有问。加 2 到 5 个它的客户会问的问题，每个写成 --ask \"……\"，再跑一次，只为这几个问题付钱。"))
    others = {name: name for name in versus} or {x["domain"].split(".")[0]: x["domain"] for x in items(got["similar"]) if (x.get("similarity") or 0) >= CLOSE and len(x["domain"].split(".")[0]) >= 4}
    rows, answers = [], []
    for n, question in enumerate(questions):
        for endpoint, name in ASSISTANTS:
            answer = got.get(f"ai {n} {endpoint}") or {}
            item = answer.get("item") or {}
            text = re.sub(r"\n\s*\n\s*\n+", "\n\n", re.sub(r"[?&]utm_source=chatgpt\.com", "", item.get("text") or "")).strip()
            if item.get("status") != "answered":
                rows.append([question, name, say("no overview shown", "没有出现概览") if item.get("status") == "no_answer" else say("not answered this time", "这次没答"), "", ""])
                continue
            sources = item.get("sources") or []
            used = [s for s in sources if s.get("usage") == "cited"] or [s for s in sources if s.get("usage") != "found"]
            sites = [h for h, _ in Counter(host(s.get("url")) for s in used if s.get("url")).most_common()]
            named = say("named", "提到了") if flat(brand) in flat(text) else say("not named", "没提到")
            cited = any(h == site or h.endswith("." + site) for h in sites)
            rows.append([question, name, named + (say(", and its site is a source", "，它的网站也在来源里") if cited else ""), say(", ", "、").join(in_order(text, {brand: brand, **others})[:8]), say(", ", "、").join(sites[:6])])
            answers.append({"title": f"{name}: {question}", "text": text, "sources": [link(s.get("title") or host(s["url"]), s["url"]) for s in used if s.get("url")][:12]})
    report.add("table", title=say("Asked once each", "每个问题各问一次"), head=[say("Question", "问题"), say("Assistant", "AI"), brand, say("Names in the answer, first to last", "答案里先后提到"), say("Sites it lists as sources", "列出的来源网站")], rows=rows, right=[])
    report.text(say("One answer is one draw: asked again, an assistant names and cites others. Ask more questions before drawing a conclusion.", "答案每次都会变，问一次只算抽了一次签。要下结论，多问几个问题。"))
    for answer in answers:
        report.add("answer", **answer)


# ---------- the same blocks as Markdown and as a page ----------

def as_markdown(data, findings):
    def cell(value):
        return f"[{value['text']}]({value['url']})" if isinstance(value, dict) else value

    out = [f"# {data['title']}", data["about"]]
    if findings:
        out += [say("## Findings", "## 结论"), findings]
    for section in data["sections"]:
        out.append(f"## {section['title']}")
        for b in section["blocks"]:
            if b["kind"] == "text":
                out.append(b["text"])
            elif b["kind"] == "tiles":
                out.append(dx.table([[t[0] for t in b["tiles"]], [f"{t[1]}" + (f" ({t[2]})" if t[2] else "") for t in b["tiles"]]]))
            elif b["kind"] == "bars" and b["rows"]:
                out += [f"### {b['title']}", "\n".join(f"- {name}: {text}" for name, _, text in b["rows"])]
            elif b["kind"] == "table":
                out += [f"### {b['title']}", dx.table([b["head"], *[[cell(c) for c in row] for row in b["rows"]]], right=b.get("right") or ())]
            elif b["kind"] == "quotes":
                out += [f"### {b['title']}", b["note"], "\n".join(f"- [{r['title'] or r['text']}]({r['url']})" + (f": {r['text']}" if r["title"] and r["text"] else "") + f" ({', '.join(x for x in (r['date'], r['marks']) if x)})" for r in b["rows"])]
            elif b["kind"] == "answer":
                out += [f"### {b['title']}", "\n".join("> " + line for line in b["text"].splitlines()), "\n".join(f"- [{s['text']}]({s['url']})" for s in b["sources"])]
    if data.get("footer"):
        out.append(f"---\n\n[Data via DataXAPI]({data['footer']['url']}) · {data['footer']['text']}")
    return "\n\n".join(x for x in out if x) + "\n"


STYLE = """:root{--bg:#fff;--card:#fafafa;--ink:#191919;--mut:#666;--line:#e7e7e7;--bar:#257de0;--link:#1a5fb4}
@media(prefers-color-scheme:dark){:root{--bg:#191919;--card:#222;--ink:#efefef;--mut:#9c9c9c;--line:#303030;--bar:#338ced;--link:#7db4f5}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
main{max-width:1000px;margin:0 auto;padding:40px 24px 80px}h1{margin:0;font-size:30px;line-height:1.25}h2{margin:56px 0 0;padding-top:20px;border-top:2px solid var(--ink);font-size:21px}
h3{margin:28px 0 8px;font-size:16px}p{margin:12px 0}a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}.mut{color:var(--mut);font-size:14px}
.find{margin-top:24px;padding:4px 22px 12px;border:1px solid var(--line);border-left:4px solid var(--bar);border-radius:6px;background:var(--card)}.find h2{margin:16px 0 0;padding:0;border:0}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-top:18px}.tile{padding:14px 16px;border:1px solid var(--line);border-radius:8px}.tile b{display:block;font-size:26px;font-weight:600;line-height:1.3}.tile span,.tile small{display:block;color:var(--mut);font-size:13.5px}
.bars{display:grid;grid-template-columns:minmax(90px,max-content) 1fr;gap:6px 14px;align-items:center;max-width:680px;font-size:14.5px}.bars i{display:flex;align-items:center;gap:8px;font-style:normal;font-variant-numeric:tabular-nums}.bars i:before{content:"";flex:none;width:calc(var(--w)*78%);min-width:2px;height:16px;border-radius:0 4px 4px 0;background:var(--bar)}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:14.5px}th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top;overflow-wrap:anywhere}th{color:var(--mut);font-weight:500;font-size:13.5px}td{min-width:64px}td:first-child{min-width:140px}td:last-child:not(.r){min-width:150px}.r{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
ul.q{margin:0;padding:0;list-style:none}ul.q li{padding:11px 0;border-bottom:1px solid var(--line)}ul.q p{margin:2px 0 0;font-size:15px}
details{margin-top:12px;border:1px solid var(--line);border-radius:8px;padding:10px 16px}summary{cursor:pointer;font-weight:500}footer{margin-top:48px;padding-top:14px;border-top:1px solid var(--line)}details div{white-space:pre-wrap;overflow-wrap:anywhere;font-size:15px}
@media(max-width:640px){main{padding:24px 16px 60px}h1{font-size:24px}}@media print{details>*{display:block}}"""


def as_page(data, findings):
    esc = lambda text: html.escape(str("" if text is None else text))

    def a(url, text):
        return f'<a href="{esc(url)}" target="_blank" rel="noopener nofollow">{esc(text)}</a>' if re.match(r"https?://", str(url or "")) else esc(text)

    def prose(text):
        """What findings.md may hold: headings, lists, bold, links and paragraphs."""
        out, inside = [], False
        for raw in text.splitlines():
            line = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", r'<a href="\2" target="_blank" rel="noopener nofollow">\1</a>', re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(raw.strip())))
            item = re.match(r"(?:[-*]|\d+[.)])\s+(.*)", line)
            if bool(item) != inside:
                out.append("<ul>" if item else "</ul>")
                inside = bool(item)
            if item:
                out.append(f"<li>{item[1]}</li>")
            elif line:
                heading = re.match(r"#+\s+(.*)", line)
                out.append(f"<h3>{heading[1]}</h3>" if heading else f"<p>{line}</p>")
        return "\n".join(out + (["</ul>"] if inside else []))

    out = [f"<h1>{esc(data['title'])}</h1><p class=mut>{esc(data['about'])}</p>"]
    if findings:
        out.append(f"<section class=find><h2>{say('Findings', '结论')}</h2>{prose(findings)}</section>")
    for section in data["sections"]:
        out.append(f"<h2>{esc(section['title'])}</h2>")
        for b in section["blocks"]:
            title = f"<h3>{esc(b['title'])}</h3>" if b.get("title") else ""
            if b["kind"] == "text":
                out.append(f"<p>{esc(b['text'])}</p>")
            elif b["kind"] == "tiles":
                out.append("<div class=tiles>" + "".join(f"<div class=tile><span>{esc(t[0])}</span><b>{esc(t[1])}</b><small>{esc(t[2])}</small></div>" for t in b["tiles"]) + "</div>")
            elif b["kind"] == "bars" and b["rows"]:
                top = max(value for _, value, _ in b["rows"]) or 1
                out.append(title + "<div class=bars>" + "".join(f'<span>{esc(name)}</span><i style="--w:{value / top:.4f}" title="{esc(name)}: {esc(text)}">{esc(text)}</i>' for name, value, text in b["rows"]) + "</div>")
            elif b["kind"] == "table":
                css = lambda n: " class=r" if n in (b.get("right") or []) else ""
                cell = lambda c: a(c["url"], c["text"]) if isinstance(c, dict) else esc(c)
                out.append(title + "<div class=scroll><table><thead><tr>" + "".join(f"<th{css(n)}>{esc(h)}</th>" for n, h in enumerate(b["head"])) + "</tr></thead><tbody>"
                           + "".join("<tr>" + "".join(f"<td{css(n)}>{cell(c)}</td>" for n, c in enumerate(row)) + "</tr>" for row in b["rows"]) + "</tbody></table></div>")
            elif b["kind"] == "quotes":
                out.append(title + f"<p class=mut>{esc(b['note'])}</p><ul class=q>" + "".join(
                    f"<li>{a(r['url'], r['title'] or r['text'])} <span class=mut>{esc(' · '.join(x for x in (r['date'], r['marks']) if x))}</span>" + (f"<p>{esc(r['text'])}</p>" if r["title"] and r["text"] else "") + "</li>" for r in b["rows"]) + "</ul>")
            elif b["kind"] == "answer":
                out.append(f"<details><summary>{esc(b['title'])}</summary><div>{esc(b['text'])}</div>" + "".join(f"<p class=mut>{a(s['url'], s['text'])}</p>" for s in b["sources"]) + "</details>")
    if data.get("footer"):
        out.append(f"<footer class=mut>{a(data['footer']['url'], 'Data via DataXAPI')} · {esc(data['footer']['text'])}</footer>")
    return (f'<!doctype html><html lang="{data["lang"]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(data["title"])}</title><style>{STYLE}</style></head><body><main>'
            + "\n".join(out) + "</main></body></html>\n")


def render(out):
    data = json.loads((out / "report.json").read_text("utf-8"))
    dx.speak(data["lang"])
    findings = (out / "findings.md").read_text("utf-8-sig").strip() if (out / "findings.md").exists() else ""
    dx.write(out / "report.md", as_markdown(data, findings))
    dx.write(out / "report.html", as_page(data, findings))
    return bool(findings)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("site", nargs="?", help="the website: a domain or any address on it")
    parser.add_argument("--brand", help="its name as people write it (the domain without its ending, when left out)")
    parser.add_argument("--ask", action="append", default=[], metavar="QUESTION", help="a question its customers would put to an AI assistant; up to five")
    parser.add_argument("--cn", metavar="NAME", help="the name Chinese buyers use: adds a page of Xiaohongshu and one of Douyin")
    parser.add_argument("--versus", default="", metavar="NAMES", help="competitors to look for in the AI answers, with commas: DJI,GoPro (its similar sites, when left out); free")
    parser.add_argument("--region", default="US", help="the country its search traffic and the AI answers are read for (US)")
    parser.add_argument("--quick", action="store_true", help="a cheaper first look: without its search pages and with only its first few words")
    parser.add_argument("--plan", action="store_true", help="say what it would cost at most, and stop")
    parser.add_argument("--max-spend", type=Decimal, default=Decimal("0.50"), help="the most this folder may cost in a day, in dollars (0.50)")
    parser.add_argument("--out", type=Path, help="where the report goes (teardown-<site>/)")
    parser.add_argument("--render", action="store_true", help="write the report again from what is there, with findings.md on top; free")
    parser.add_argument("--no-footer", action="store_true", help="leave out the last line of the report, which names where the data is from")
    parser.add_argument("--lang", choices=("en", "zh"), help="language of the report; this computer's by default")
    args = parser.parse_args()
    dx.speak(args.lang)
    site = dx.read_site(args.site or "")
    if args.render:
        out = args.out or Path(f"teardown-{site}")
        if not (out / "report.json").exists():
            parser.error(say(f"no report in {out}", f"{out} 里还没有报告"))
        found = render(out)
        print(say(f"Written again: {out}/report.html" + ("" if found else " (no findings.md there yet)"), f"重新写好了：{out}/report.html" + ("" if found else "（里面还没有 findings.md）")))
        return 0
    if not site:
        parser.error(say("give one website, such as photoroom.com", "给一个网址，比如 photoroom.com"))
    if len(args.ask) > 5 or not re.fullmatch(r"[A-Z]{2}", args.region) or not args.max_spend.is_finite() or args.max_spend <= 0:
        parser.error("--ask at most five times, --region two capital letters, --max-spend above 0")
    brand, out = args.brand or site.split(".")[0], args.out or Path(f"teardown-{site}")
    versus = [name.strip() for name in re.split("[,，]", args.versus) if name.strip()]
    calls = calls_for(site, brand, args.cn, args.ask, args.region, args.quick)
    key = dx.find_key(HERE)
    try:
        store = Store(out, args.max_spend) if key and (not args.plan or (out / ".progress.sqlite3").exists()) else None
        api = Api(key, store, SOURCE)
        if key:
            api.account()
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(api.price, dict.fromkeys(endpoint for endpoint, _ in calls.values())))
        got = {name: api.known(*call) for name, call in calls.items()}
    except Stop as error:
        print(error, file=sys.stderr)
        return 1
    parts = [(say("traffic and similar sites", "流量和同类站"), ("traffic", "similar", "overview")), (say("words and pages", "词和页面"), ("pages", "words")), (say("ads", "广告"), ("google_ads", "meta_ads")),
             (say("Reddit, X, YouTube, Trustpilot", "Reddit、X、YouTube、Trustpilot"), ("reddit_review", "reddit_versus", "x", "youtube", "trustpilot")), (say("Xiaohongshu and Douyin", "小红书和抖音"), ("xiaohongshu", "douyin")),
             (say(f"{len(args.ask)} question{'s' if len(args.ask) != 1 else ''} to ChatGPT and Google's AI Overview", f"{len(args.ask)} 个问题问 ChatGPT 和谷歌 AI 概览"), tuple(name for name in calls if name.startswith("ai ")))]
    cost = lambda names: sum((api.price(calls[n][0]) for n in names if n in calls and not got[n]), Decimal(0))
    most, already = cost(calls), store.total() if store else Decimal(0)
    print(say(f"{site} ({brand}): at most {usd(most)}", f"{site}（{brand}）：最多 {usd(most)}"))
    for name, names in parts:
        if any(n in calls for n in names):
            print(f"  {name}: {usd(cost(names))}")
    if not args.ask:
        print(say("  No --ask: whether AI assistants recommend it is left out.", "  没有写 --ask，AI 推不推荐它这一段会空着。"))
    if not args.cn:
        print(say(f"  Talked about in China too? --cn <its Chinese name> adds Xiaohongshu and Douyin.", "  国内也有人聊它？加 --cn 中文名，多查小红书和抖音各一页。"))
    if most + already > args.max_spend:
        print(say(f"That is over the limit of {usd(args.max_spend)}: --max-spend {dx.up(most + already)}", f"超过上限 {usd(args.max_spend)}，要跑就加 --max-spend {dx.up(most + already)}"))
        if not args.plan and key:
            return 1
    if key and api.balance is not None and api.balance < most:
        dear = cost(("pages", "words")) if not args.quick else Decimal(0)
        left = say(f"The balance is {usd(api.balance)}: not enough for this.", f"余额 {usd(api.balance)}，不够跑这一份。")
        if dear and api.balance >= most - dear:
            left = say(f"The balance is {usd(api.balance)}: not enough for the whole report, enough for the quick one (at most {usd(most - dear)}):\n  ", f"余额 {usd(api.balance)}，不够跑整份，够跑快查版（最多 {usd(most - dear)}）：\n  ") + shlex.join(["python3", *sys.argv, "--quick"])
        print(left + ("" if "\n" in left else say(" Fewer --ask questions cost less, or top up: ", "少问几个 --ask 会便宜些，或者充值：") + say("https://dataxapi.com/console/billing/", "https://dataxapi.com/zh/console/billing/")))
        if not args.plan:
            return 1
    if args.plan:
        print(say("Nothing was asked and nothing was spent. Run it without --plan to go ahead.", "这是报价，还没查，没花钱。去掉 --plan 再跑就开始。"))
        return 0
    if not key:
        dx.no_key(SOURCE)
        return 1

    halted, missed, began = [], [], time.time()

    def one(name):
        if halted or got[name]:
            return
        endpoint, params = calls[name]
        try:
            got[name] = (api.ask_job if name.startswith("ai ") else api.ask)(endpoint, params)
        except Missed as error:
            missed.append(f"{endpoint}: {error}")
        except Stop as error:
            halted.append(str(error))
        except Exception as error:  # one odd answer never stops the others
            missed.append(f"{endpoint}: {type(error).__name__}: {error}")

    pool = ThreadPoolExecutor(10)
    try:
        list(pool.map(one, sorted(calls, key=lambda name: not name.startswith("ai "))))  # the slow ones first
    except KeyboardInterrupt:
        halted.append(say("interrupted", "中途被停了"))
        pool.shutdown(wait=True, cancel_futures=True)
    if halted and not any(got.values()):
        print(say(f"Stopped: {halted[0]}", f"停下了：{halted[0]}"), file=sys.stderr)
        return 1
    report = Report()
    traffic(report, got, site)
    words(report, got, brand, args.region, args.quick)
    ads(report, got, [name for name in (brand, args.cn) if name], site)
    voices(report, got, brand, args.cn)
    assistants(report, got, brand, site, args.ask, versus)
    bill = store.cost(json.dumps([endpoint, params], sort_keys=True) for endpoint, params in calls.values())
    now = max((answer.get("fetched_at") or "" for answer in got.values() if answer), default="")[:16].replace("T", " ") + " UTC"
    data = {"title": say(f"Teardown of {site}", f"拆解 {site}"), "lang": say("en", "zh"), "site": site, "brand": brand, "charged_usd": str(bill),
            "about": say(f"Read {now} through DataXAPI, {len(calls)} calls, {usd(bill)}. Traffic and search figures are estimates; quotes are other people's words.",
                         f"{now} 经 DataXAPI 取数，{len(calls)} 次调用，{usd(bill)}。流量和搜索的数是估算；引用的是别人的原话。"), "sections": report.sections}
    if not args.no_footer:
        data["footer"] = {"url": say("https://dataxapi.com/?ref=report-competitor-teardown", "https://dataxapi.com/zh/?ref=report-competitor-teardown"), "text": say(f"this report cost {usd(bill)}", f"这份报告花了 {usd(bill)}")}
    dx.write(out / "report.json", json.dumps(data, ensure_ascii=False, indent=1))
    render(out)
    print(say(f"\nThis run was charged {usd(api.spent)} and took {time.time() - began:.0f} seconds. {out}/report.html is the report; report.md and report.json hold the same.",
              f"\n这次实际扣了 {usd(api.spent)}，用了 {time.time() - began:.0f} 秒。报告是 {out}/report.html，report.md 和 report.json 是同样的内容。"))
    for each in missed:
        print(say("  Not fetched: ", "  没取到：") + each)
    if halted:
        print(say(f"Stopped: {halted[0]}. Run the same command again to go on.", f"停下了：{halted[0]}。用同一条命令再跑，会接着来。"))
    elif missed:
        print(say("Run the same command again for those alone.", "用同一条命令再跑一次，只补这些。"))
    return 1 if halted or missed else 0


if __name__ == "__main__":
    dx.run(main)
