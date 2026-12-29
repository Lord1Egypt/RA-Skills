#!/usr/bin/env python3
"""A list of websites in, one row a site out: visits, trend, countries, channels, the share AI sends.

    python3 site_traffic.py --plan notion.so figma.com        the most it can cost; free, no key needed
    python3 site_traffic.py --file sites.csv                  1 to 100 sites, one a line, order kept
    python3 site_traffic.py --file sites.csv --with authority,us-search
    python3 site_traffic.py --lang zh --file sites.csv        中文表头和说明

Visits, countries and channels are estimates for the whole site. --with adds, per site, its domain rating (DR,
authority) and an estimate of its US organic search traffic by another method (us-search). Stopped halfway, the same command
goes on from there and pays for nothing twice.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dataxapi_client as dx  # noqa: E402
from dataxapi_client import Api, Missed, Stop, Store, say, share, short, usd  # noqa: E402

SOURCE = "skill.bulk-website-traffic"
MOST = 100
TRAFFIC, AUTHORITY, SEARCH = "similarweb.sites.metrics", "ahrefs.domains.metrics", "semrush.domains.metrics"
EXTRAS = {"authority": AUTHORITY, "us-search": SEARCH}


def sites_in(text):
    """One row a line, as given and as its domain (None: not a website). In a CSV, the first cell of a line that is a site.
    Empty lines and # comments are passed over; so is a head line."""
    rows = []
    for cells in csv.reader(io.StringIO(text)):
        cells = [cell.strip() for cell in cells if cell.strip()]
        if not cells or cells[0].startswith("#"):
            continue
        words = cells if len(cells) > 1 else cells[0].split()
        given = next((word for word in words if dx.read_site(word)), None)
        rows.append((given or cells[0], dx.read_site(given) if given else None))
    if len(rows) > 1 and rows[0][1] is None and all(domain for _, domain in rows[1:2]):
        rows = rows[1:]
    return rows


def months(item):
    seen = sorted((m["month"], m["visits"]) for m in item.get("visits_history") or [] if m.get("month") and m.get("visits") is not None)
    return seen[-3:]


def why(answer, tool):
    if answer.get("code") == "not_found":
        return say(f"no {tool} for this site: very few visits, very new, or a typo", f"没有这个网站的{tool}：访问很少、刚上线，或网址写错了")
    return dx.say(answer.get("message"), answer.get("message_zh")) or answer.get("code")


HEAD = [("given", "site_as_given", "你给的"), ("domain", "domain", "网站"), ("visits", "monthly_visits", "月访问量"), ("month", "data_month", "数据月份"),
        ("m1", "visits_2_months_before", "前两个月"), ("m2", "visits_1_month_before", "前一个月"), ("change", "change_over_3_months", "三个月变化"),
        ("c1", "country_1", "第一国家"), ("s1", "country_1_share", "占比1"), ("c2", "country_2", "第二国家"), ("s2", "country_2_share", "占比2"),
        ("c3", "country_3", "第三国家"), ("s3", "country_3_share", "占比3"),
        ("direct", "direct", "直接访问"), ("search", "organic_search", "自然搜索"), ("paid", "paid_search", "付费搜索"), ("referral", "referrals", "外链跳转"),
        ("social", "social", "社交"), ("email", "email", "邮件"), ("display", "display_ads", "展示广告"), ("affiliate", "affiliates", "联盟"),
        ("ai", "ai_assistants", "AI 带来的")]
HEAD_AUTHORITY = [("dr", "domain_rating", "域名权重（DR）"), ("domains", "referring_domains", "引用域名数")]
HEAD_SEARCH = [("us", "us_organic_search_visits", "美国自然搜索流量"), ("words", "us_ranked_keywords", "美国有排名的词")]
HEAD_END = [("fetched", "fetched_at_utc", "取数时间 UTC"), ("note", "missing_because", "没查到的原因")]


def row_of(given, domain, answers):
    """One site's row. What is not known stays empty and the last column says why; it is never written as 0."""
    row, notes = {"given": given, "domain": domain or ""}, []
    if domain is None:
        return {**row, "note": say("not a website address", "不是网址")}
    got = answers.get((TRAFFIC, domain)) or {}
    item = got.get("item") or {}
    if item.get("monthly_visits"):
        history, countries = months(item), item.get("top_countries") or []
        social = [item.get("organic_social_share"), item.get("paid_social_share")]
        row.update(visits=round(item["monthly_visits"]), month=(item.get("snapshot") or "")[:7])
        if len(history) == 3:
            row.update(m1=round(history[0][1]), m2=round(history[1][1]))
            if history[0][1] > 0:
                row["change"] = f"{(history[2][1] / history[0][1] - 1) * 100:+.0f}%"
        for n, country in enumerate(countries[:3], 1):
            row[f"c{n}"], row[f"s{n}"] = country.get("code") or country.get("country"), share(country.get("share"))
        row.update(direct=share(item.get("direct_share")), search=share(item.get("organic_search_share")), paid=share(item.get("paid_search_share")),
                   referral=share(item.get("referral_share")), social="" if social == [None, None] else share(sum(x or 0 for x in social)), email=share(item.get("email_share")),
                   display=share(item.get("display_ads_share")), affiliate=share(item.get("affiliate_share")), ai=share(item.get("gen_ai_share")))
    elif got:
        notes.append(why(got if got.get("code") != "ok" else {"code": "not_found"}, say("traffic figures", "流量数据")))
    extra = answers.get((AUTHORITY, domain)) or {}
    if (extra.get("item") or {}).get("domain_rating") or (extra.get("item") or {}).get("referring_domains"):
        row.update(dr=extra["item"].get("domain_rating"), domains=extra["item"].get("referring_domains"))
    elif extra.get("item"):  # a rating of 0 with no site linking here is how an unknown site is given
        notes.append(why({"code": "not_found"}, say("domain rating", "域名权重")))
    elif extra:
        notes.append(why(extra, say("domain rating", "域名权重")))
    extra = answers.get((SEARCH, domain)) or {}
    if extra.get("item"):
        row.update(us=extra["item"].get("organic_traffic"), words=extra["item"].get("organic_keywords"))
        if row["us"] is None:
            notes.append(say("search traffic is known for a main domain only", "搜索流量只有主域名的，子域名没有"))
    elif extra:
        notes.append(why(extra, say("search traffic", "搜索流量")))
    row["fetched"] = (got.get("fetched_at") or "")[:16].replace("T", " ")
    row["note"] = say("; ", "；").join(notes)
    return row


def head_of(extras):
    return HEAD + (HEAD_AUTHORITY if "authority" in extras else []) + (HEAD_SEARCH if "us-search" in extras else []) + HEAD_END


def shown(rows, extras):
    """The table a person reads: the columns that decide something, with numbers cut short."""
    head = [say("Site", "网站"), say("Visits a month", "月访问量"), say("3 months", "三个月"), say("Top countries", "主要国家和地区"), say("Search", "自然搜索"), say("Direct", "直接访问"), say("From AI", "AI 带来的")]
    head += ([say("DR", "权重（DR）")] if "authority" in extras else []) + ([say("US organic", "美国自然搜索")] if "us-search" in extras else []) + [say("Missing because", "没查到的原因")]
    out = [head]
    for r in rows:
        line = [r["domain"] or r["given"], short(r.get("visits")), r.get("change", ""), say(", ", "、").join(f"{r[f'c{n}']} {r[f's{n}']}" for n in (1, 2, 3) if r.get(f"c{n}")), r.get("search", ""), r.get("direct", ""), r.get("ai", "")]
        line += ([r.get("dr")] if "authority" in extras else []) + ([short(r.get("us"))] if "us-search" in extras else []) + [r.get("note", "")]
        out.append(line)
    return out


def save(rows, extras, out, bill):
    head = head_of(extras)
    dx.write_csv(out / "sites.csv", [[say(en, zh) for _, en, zh in head], *[[r.get(key) for key, _, _ in head] for r in rows]])
    month = max((r.get("month") or "" for r in rows), default="")
    lines = [say("# Website traffic", "# 网站流量"), dx.table(shown(rows, extras), right=(1, 2, 4, 5, 6)),
             say(f"Visits, countries and channels: an estimate of every visit to the whole site, {month or 'latest month'}. ", f"访问量、国家和渠道：对整个网站所有访问的估算，数据月份 {month or '最近一个月'}。")
             + (say("US organic: an estimate of visits from Google's free results in the US; it is a part of the first figure, by another method, so do not subtract one from the other. ", "美国自然搜索：估算的美国谷歌免费结果带来的访问，和前一个数不是同一种算法，别拿来相减。") if "us-search" in extras else "")
             + say("For your own site, trust your own analytics.", "自己的网站，以自己的统计后台为准。"), bill]
    dx.write(out / "sites.md", "\n\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sites", nargs="*", help="websites: domains or any address on them")
    parser.add_argument("--file", type=Path, help="a text or CSV file, one site a line; - reads what is piped in")
    parser.add_argument("--with", dest="extras", default="", metavar="authority,us-search", help="also the domain rating (DR), and US organic search traffic")
    parser.add_argument("--plan", action="store_true", help="say what it would cost at most, and stop")
    parser.add_argument("--max-spend", type=Decimal, default=Decimal("0.50"), help="the most this folder may cost in a day, in dollars (0.50)")
    parser.add_argument("--out", type=Path, default=Path("site-traffic"), help="where the table goes (site-traffic/)")
    parser.add_argument("--parallel", type=int, default=8, help="requests under way at a time (8)")
    parser.add_argument("--lang", choices=("en", "zh"), help="language of the table and messages; this computer's by default")
    args = parser.parse_args()
    dx.speak(args.lang)
    extras = [x.strip() for x in args.extras.split(",") if x.strip()]
    if set(extras) - set(EXTRAS):
        parser.error("--with takes authority, us-search or both: authority,us-search")
    if not args.max_spend.is_finite() or args.max_spend <= 0 or not 1 <= args.parallel <= 12:
        parser.error("--max-spend is above 0, --parallel is 1 to 12")
    text = "\n".join(args.sites)
    if args.file:
        text += "\n" + (sys.stdin.read() if str(args.file) == "-" else args.file.read_text("utf-8-sig"))
    rows = sites_in(text)
    if not rows:
        parser.error(say("give some websites, or --file with one a line", "给几个网址，或用 --file 给一个文件，一行一个"))
    if len(rows) > MOST:
        parser.error(say(f"{len(rows)} sites: at most {MOST} at a time, so split the list and give each part its own --out", f"有 {len(rows)} 个，一次最多 {MOST} 个：把名单分开，每份用自己的 --out"))

    domains = list(dict.fromkeys(domain for _, domain in rows if domain))
    endpoints = [TRAFFIC, *(EXTRAS[x] for x in EXTRAS if x in extras)]
    key = dx.find_key(HERE)
    try:
        store = Store(args.out, args.max_spend) if key and (not args.plan or (args.out / ".progress.sqlite3").exists()) else None
        api = Api(key, store, SOURCE)
        asks = [(endpoint, domain) for endpoint in endpoints for domain in domains]
        todo = [ask for ask in asks if not api.known(ask[0], {"domain": ask[1]})]
        if key:
            api.account()
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(api.price, endpoints))
        most = sum((api.price(endpoint) for endpoint, _ in todo), Decimal(0))
    except Stop as error:
        print(error, file=sys.stderr)
        return 1
    unread = sum(domain is None for _, domain in rows)
    print(say(f"{len(rows)} rows, {len(domains)} different sites" + (f", {unread} not a website address" if unread else "") + f". At most {usd(most)}: ",
              f"{len(rows)} 行，{len(domains)} 个不同的网站" + (f"，{unread} 行不是网址" if unread else "") + f"。最多 {usd(most)}：")
          + say(", ", "，").join(say(f"{usd(api.price(e))} a site for {n}", f"{n}每站 {usd(api.price(e))}") for e, n in ((TRAFFIC, say("traffic", "流量")), (AUTHORITY, say("authority", "权重")), (SEARCH, say("US search", "美国自然搜索"))) if e in endpoints)
          + (say(f"; {len(asks) - len(todo)} of {len(asks)} already here", f"；{len(asks)} 次里有 {len(asks) - len(todo)} 次已经取过") if len(todo) < len(asks) else "") + say(".", "。"))
    already = store.total() if store else Decimal(0)
    if most + already > args.max_spend:
        print(say(f"That is over the limit of {usd(args.max_spend)}. To do them all: --max-spend {dx.up(most + already)}", f"超过上限 {usd(args.max_spend)}。要全部查完，加 --max-spend {dx.up(most + already)}"))
        if not args.plan and key:
            return 1
    if key and api.balance is not None and api.balance < most:
        each = sum((api.price(endpoint) for endpoint in endpoints), Decimal(0))
        fit = int(api.balance / each)
        print(say(f"The balance is {usd(api.balance)}: enough for {fit} site{'s' if fit != 1 else ''} at {usd(each)} each. Give a shorter list or top up: https://dataxapi.com/console/billing/",
                  f"余额 {usd(api.balance)}，每站 {usd(each)}，够查 {fit} 个。把名单缩短，或者充值：https://dataxapi.com/zh/console/billing/"))
        if not args.plan:
            return 1
    if args.plan:
        print(say("Nothing was asked and nothing was spent. Run it without --plan to go ahead.", "这是报价，还没查，没花钱。去掉 --plan 再跑就开始。"))
        return 0
    if not key:
        dx.no_key(SOURCE)
        return 1

    answers = {ask: known for ask in asks if (known := api.known(ask[0], {"domain": ask[1]}))}
    halted, missed, began, said = [], {}, time.time(), [0]

    def one(ask):
        if halted:
            return
        try:
            answers[ask] = api.ask(ask[0], {"domain": ask[1]})
        except Missed as error:
            missed[ask] = str(error)
        except Stop as error:
            halted.append(str(error))
        except Exception as error:  # one odd answer never stops the others
            missed[ask] = f"{type(error).__name__}: {error}"
        said[0] += 1
        if said[0] % 10 == 0:
            print(say(f"  {said[0]} of {len(todo)}", f"  {said[0]}/{len(todo)}"), flush=True)

    pool = ThreadPoolExecutor(min(args.parallel, api.lanes))
    try:
        list(pool.map(one, todo))
    except KeyboardInterrupt:
        halted.append(say("interrupted", "中途被停了"))
        pool.shutdown(wait=True, cancel_futures=True)
    for ask, reason in missed.items():
        answers[ask] = {"code": "missed", "message": reason, "message_zh": reason}
    table = [row_of(given, domain, answers) for given, domain in rows]
    left = sum(ask not in answers or ask in missed for ask in asks)
    for row in table:
        if row["domain"] and not row.get("visits") and not row.get("note"):
            row["note"] = say("not asked yet", "还没查")
    bill = say(f"This run was charged {usd(api.spent)} and took {time.time() - began:.0f} seconds.", f"这次实际扣了 {usd(api.spent)}，用了 {time.time() - began:.0f} 秒。")
    cost = store.cost(json.dumps([endpoint, {"domain": domain}], sort_keys=True) for endpoint, domain in asks)
    save(table, extras, args.out, say(f"Data via DataXAPI: these figures cost {usd(cost)}.", f"数据来自 DataXAPI：查这些一共 {usd(cost)}。"))
    print("\n" + dx.table(shown(table, extras), right=(1, 2, 4, 5, 6)))
    print("\n" + bill + say(f" Table: {args.out}/sites.csv", f"表在 {args.out}/sites.csv"))
    if halted:
        print(say(f"Stopped: {halted[0]}. Run the same command again to go on.", f"停下了：{halted[0]}。用同一条命令再跑，会接着来。"))
    elif left:
        print(say(f"{left} did not come back. Run the same command again for those alone.", f"有 {left} 次没取到。用同一条命令再跑一次，只补这些。"))
    return 1 if halted or left else 0


if __name__ == "__main__":
    dx.run(main)
