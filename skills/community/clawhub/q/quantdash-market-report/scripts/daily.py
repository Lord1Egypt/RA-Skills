"""V5 closing note. The host researches news and supplies dated editorial evidence."""

import argparse
import datetime as dt
import json
import os
import re
import sys
from html import escape
from pathlib import Path
from statistics import mean, median
from urllib.parse import urlsplit
from rest_client import MarketDataError
from review import add_source_option, CN, WIDE, INDUSTRY, clock, number, report, live, clean
from layout import CSS, JS

FIELDS = "headline overview stance focus_review intraday weekly technical breadth style industry theme emotion leader catalyst levels sentiment positive neutral defensive".split()
STAGES = ["竞价至 10:00", "午间", "14:30 至收盘", "收盘后"]
NA = "待核"
# Identify the renderer even in a standalone skill ZIP without a plugin manifest.
GENERATOR = "market-report v0.2.5"


def template(day):
    return dict(
        day=day,
        cutoff=min(
            day + "T21:00:00+08:00", dt.datetime.now(CN).isoformat(timespec="seconds")
        ),
        next_session="",
        theme_asof="",
        themes={},
        focus="",
        theme_gap="",
        news_gap="",
        references=[],
        upper={},
        news=[],
        analysis=dict.fromkeys(FIELDS, ""),
        signals=dict.fromkeys(STAGES, ""),
        watch=dict.fromkeys(STAGES, ""),
    )


def text(value):
    return (
        " ".join(str(value or "").split())
        .replace("|", "｜")
        .replace("[", "［")
        .replace("]", "］")
        .replace("*", "＊")
        .replace("<", "＜")
        .replace(">", "＞")
    )


def url(value):
    u = urlsplit(value)
    if (
        u.scheme != "https"
        or not u.hostname
        or "@" in u.netloc
        or u.password
        or re.search(
            r"[\s<>\\()`\[\]\"']|(?:token|api_key|signature|password)=", value, re.I
        )
    ):
        raise ValueError("来源须为无凭据的公开 HTTPS 链接")
    return value


def pct(x):
    return f"{x:+.2f}%" if x is not None else NA


def rate(x, y):
    return 100 * (x / y - 1) if y else None


def fmt(x):
    return f"{x:,.2f}" if x is not None else NA


def size(x):
    return fmt(float(x) / 1e8) if x is not None else NA


def stamp(t):
    return clock(t).date().isoformat()


class Note:
    """Build both files from the same typed blocks. No raw HTML from evidence."""

    def __init__(self, day):
        self.day = day
        self.week = "一二三四五六日"[dt.date.fromisoformat(day).weekday()]
        self.md = [f"# A 股收盘笔记｜{day}　星期{self.week}", GENERATOR]
        self.sections = [("", [])]
        self.metrics = []

    def add(self, md, html):
        if md:
            self.md.append(md.rstrip())
        self.sections[-1][1].append(html)

    def section(self, t):
        self.md.append("## " + t)
        self.sections.append((t, []))

    def sub(self, t):
        self.add("### " + t, "<h3>" + escape(t) + "</h3>")

    def paragraph(self, v, label=""):
        self.add(
            (f"**{label}** " if label else "") + v,
            "<p>"
            + (f"<strong>{escape(label)}</strong> " if label else "")
            + escape(v)
            + "</p>",
        )

    def table(self, header, rows):
        head = header.split()
        cells = [head] + [[str(c).replace("|", "｜") for c in row] for row in rows]
        if len(cells) == 1:
            self.paragraph("本组无可列记录。")
            return
        md = []
        html = ['<div class="wrap" tabindex="0"><table><thead>']
        for i, row in enumerate(cells):
            if len(row) != len(head):
                raise ValueError("表格字段缺失")
            md.append("| " + " | ".join(row) + " |")
            tag = "td" if i else "th"
            html.append(
                "<tr>" + "".join(f"<{tag}>{escape(v)}</{tag}>" for v in row) + "</tr>"
            )
            if i == 0:
                html.append("</thead><tbody>")
                md.append("|" + "---|" * len(row))
        self.add("\n".join(md), "".join(html) + "</tbody></table></div>")

    def link(self, label, source):
        source = url(source)
        self.add(
            f"[{label}]({source})",
            f'<a target="_blank" rel="noopener noreferrer" href="{escape(source)}">{escape(label)} ↗</a>',
        )

    def export(self):
        title = "A 股收盘笔记 · " + self.day
        nav = '<a href="#top">市场概览</a>'
        main = (
            '<section class="hero"><em>沪深北　 /　 周'
            + self.week
            + '收盘</em><h1>A 股收盘笔记</h1>'
            + f'<em>{GENERATOR}</em><div class="metrics">'
        )
        main += (
            "".join(f"<div>{k}<b>{v}</b></div>" for k, v in self.metrics)
            + "</div>"
            + "".join(self.sections[0][1])
            + "</section>"
        )
        for i, (label, blocks) in enumerate(self.sections[1:], 1):
            t = escape(label)
            if i == 8:
                main += '<section id="lookup"><label for="query">附录检索</label><input id="query" type="search" placeholder="股票名、代码或题材" autocomplete="off"><output id="matches"></output></section>'
                nav += '<hr><a href="#lookup">查股与附录</a>'
            short = (
                t.split("　")[-1].split("｜")[0] if i <= 7 else t.replace("附录 ", "")
            )
            nav += f'<a href="#sec{i}">{short}</a>'
            if i <= 7:
                main += (
                    f'<section id="sec{i}"><h2><small>{i:02}</small>{t.split("　")[-1]}</h2>'
                    + "".join(blocks)
                    + "</section>"
                )
            else:
                main += (
                    f'<details id="sec{i}"><summary>{t}</summary>'
                    + "".join(blocks)
                    + "</details>"
                )
        menu = "".join(
            f'<a href="#{k}">{v}</a>'
            for k, v in zip(
                ["top", "sec1", "sec5", "sec6", "sec7", "lookup"],
                "概览 走势 消息 情绪 策略 查股".split(),
            )
        )
        page = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{CSS}</style>
<header id="top">QUANTDASH <span>{self.day}　星期{self.week}</span></header><main><aside><b>收盘笔记</b>{nav}</aside><article>{main}</article></main><nav>{menu}</nav><script>{JS}</script></html>"""
        return "\n\n".join(self.md) + "\n", page


def news(note, e, issues):
    day = note.day
    cutoff = dt.datetime.fromisoformat(e["cutoff"])
    if (
        cutoff.utcoffset() != dt.timedelta(hours=8)
        or cutoff.date().isoformat() != day
        or cutoff.hour < 15
        or cutoff > dt.datetime.now(CN)
    ):
        raise ValueError("消息截止须为复盘日收盘后已到达的北京时间")
    note.paragraph(
        f"消息截止 {day} {cutoff:%H:%M}（北京时间）。按原文发布时间分组，事件发生和首次披露可能更早。"
    )
    batches = [[], []]
    seen = set()
    for item in e.get("news", []):
        ts = dt.datetime.fromisoformat(item["published"])
        if (
            ts.utcoffset() != dt.timedelta(hours=8)
            or ts > cutoff
            or ts.date() != cutoff.date()
        ):
            raise ValueError("存在跨日、无时区或晚于截止的新闻")
        source = url(item["url"])
        if source in seen:
            raise ValueError("重复新闻链接")
        seen.add(source)
        title, publisher, summary, view = [
            text(item.get(k)) for k in ("title", "publisher", "summary", "view")
        ]
        if not all([title, publisher, summary, view]) or summary == view:
            raise ValueError("新闻缺标题、来源、摘要或独立研判")
        batches[ts.time() > dt.time(15)].append(
            (ts, title, publisher, summary, view, source, item.get("related", []))
        )
    for title, group in zip(["当日报刊与盘中信息", "收盘后信息"], batches):
        note.sub(title)
        if not group:
            note.paragraph("截至所列时间未获得可核验材料。")
            if not text(e.get("news_gap")):
                issues.append(title)
        for ts, title, publisher, summary, view, source, related in sorted(group):
            label = (
                ("当日见报" if ts.time() == dt.time() else ts.strftime("%H:%M"))
                + " · "
                + title
            )
            note.add("", '<div class="news">')
            note.paragraph("", label)
            note.link(publisher, source)
            for ref in related:
                note.link(text(ref["label"]), ref["url"])
            note.paragraph(summary)
            note.paragraph(view, "研判。")
            note.add("", "</div>")
    if not seen:
        issues.append("无当日新闻原文")
    if len(seen) < 5 and not text(e.get("news_gap")):
        issues.append("新闻不足五项，需复核检索范围")

    if e.get("news_gap"):
        note.paragraph(text(e["news_gap"]))


def series(data, keys, calendar, issues):
    result = {}
    for k in keys:
        raw = data["history"].get(k, {})
        dates = [stamp(t) for t in raw.get("timestamp", [])]
        if (
            len(set(dates)) != len(dates)
            or any(
                len(raw.get(f, [])) != len(dates)
                for f in ("open", "close", "high", "low", "amount")
            )
            or not set(calendar) <= set(dates)
            or not calendar
        ):
            issues.append(keys[k] + "日线")
            continue
        bars = [
            {
                f: raw[f][dates.index(t)]
                for f in ("open", "close", "high", "low", "amount")
            }
            for t in calendar
        ]
        if any((number(x) or 0) <= 0 for b in bars for x in b.values()):
            issues.append(keys[k] + "日线字段")
            continue
        result[k] = bars
    return result


def chart(note, data, bars, issues):
    values = {}
    for k in WIDE:
        m = data.get("minutes", {}).get(k, {})
        times = [clock(t) for t in m.get("timestamp", [])]
        start = dt.datetime.fromisoformat(note.day).replace(
            hour=9, minute=30, tzinfo=CN
        )
        expect = [
            start + dt.timedelta(minutes=i) for i in [*range(121), *range(211, 331)]
        ]
        c = m.get("close", [])
        if (
            k not in bars
            or times not in (expect, expect[1:])
            or len(c) != len(times)
            or any((number(x) or 0) <= 0 for x in c)
            or abs(c[-1] - bars[k][0]["close"]) > 0.011
        ):
            issues.append(WIDE[k] + "分钟线")
            continue
        values[k] = [
            rate(x, bars[k][1]["close"]) for x in [bars[k][0]["open"], *c[-240:]]
        ]
    chartkeys = ["000001.SH", "399006.SZ", "000852.SH"]
    if all(k in values for k in chartkeys):
        bound = max(
            1.5, int(max(abs(x) for k in chartkeys for x in values[k]) * 2 + 1) / 2
        )
        a = '<figure style="margin:16px 0"><figcaption>分时涨跌幅 · 相对前收</figcaption><svg viewBox="0 0 680 342" role="img" aria-label="三指数日内走势" style="width:100%;font-size:16px">'
        for j in range(-3, 4):
            y = 165 - 40 * j
            a += f'<path d="M62 {y}H654" stroke="{("#8495a6" if j == 0 else "#e2eaef")}"/><text x="3" y="{y + 5}">{j * bound / 3:.1f}%</text>'
        for i, lab in [
            (0, "09:30"),
            (60, "10:30"),
            (120, "11:30 / 13:00"),
            (180, "14:30"),
            (240, "15:00"),
        ]:
            if i == 180:
                i = 210
            a += f'<text text-anchor="middle" x="{62 + i * 592 / 240}" y="318">{lab}</text>'
        for j, (k, color) in enumerate(
            zip(chartkeys, ["#08776a", "#b75217", "#405cca"])
        ):
            pts = " ".join(
                f"{62 + i * 592 / 240:.1f},{165 - 120 * v / bound:.1f}"
                for i, v in enumerate(values[k])
            )
            a += f'<text x="{70 + j * 200}" y="22" fill="{color}">━ {WIDE[k]}</text><polyline points="{pts}" stroke="{color}" stroke-width="2.3" fill="none"/>'
        note.add("", a + "</svg></figure>")
    note.table(
        "相对昨收 开盘 10:00 11:30 14:30 收盘",
        [
            [WIDE[k], *[pct(v[i]) for i in (0, 30, 120, 210, 240)]]
            for k, v in values.items()
        ],
    )


def market(n, data, f, issues, write):
    rows = f["rows"]
    cal = f["calendar"][:11]
    if len(cal) < 11:
        issues.append("指数交易日历不足 11 日")
        cal = []
    b = series(data, WIDE, cal, issues)
    ind = series(data, INDUSTRY, cal, issues)
    wk = dt.date.fromisoformat(n.day)
    monday = wk - dt.timedelta(days=wk.weekday())
    days = sum(dt.date.fromisoformat(t) >= monday for t in cal)

    def change(v, i=1):
        return rate(v[0]["close"], v[i]["close"])

    def flow(i):
        if all(k in b for k in ("000001.SH", "399001.SZ")):
            return sum(b[k][i]["amount"] for k in ("000001.SH", "399001.SZ"))

    def move(k, field="last_price", base="prev_close"):
        r = rows[k]
        return round(rate(r[field], r[base]), 8)

    if any(
        any((number(r.get(k)) or 0) <= 0 for k in ("open", "amount", "high", "low"))
        for r in rows.values()
    ):
        raise ValueError("快照缺开高低或成交额，请补齐原始字段")
    changes = [move(k) for k in rows]
    rise = sum(v > 0 for v in changes)
    fall = sum(v < 0 for v in changes)
    n.metrics = [
        ("上证指数", pct(change(b["000001.SH"])) if "000001.SH" in b else NA),
        ("创业板指", pct(change(b["399006.SZ"])) if "399006.SZ" in b else NA),
        ("沪深成交 · 亿元", f"{flow(0) / 1e8:,.0f}" if flow(0) else NA),
        ("上涨占比", f"{rise / len(rows):.1%}"),
    ]
    write("headline", hero=True)
    n.paragraph(
        f"沪深两市成交 {size(flow(0))} 亿元。沪深北 {len(rows):,} 只有效股票中，{sum(move(k, 'open') > 0 for k in rows):,} 只高开，{sum(move(k, 'open') > 0 and move(k) < 0 for k in rows):,} 只高开后收跌。个股涨跌幅中位数为 {pct(median(changes))}。"
    )
    write("overview")
    write("stance", quote=True)
    n.section("一　指数与日内走势")
    n.table(
        "指数 收盘点位 当日 本周 开盘至收盘",
        [
            [
                WIDE[k],
                fmt(v[0]["close"]),
                pct(change(v)),
                pct(change(v, days)),
                pct(rate(v[0]["close"], v[0]["open"])),
            ]
            for k, v in b.items()
        ],
    )
    chart(n, data, b, issues)
    write("intraday")
    write("weekly")
    n.sub("技术面｜均线与周内区间")
    n.table(
        "指数 收盘 5日均线 10日均线 本周最低 本周最高",
        [
            [
                WIDE[k],
                fmt(v[0]["close"]),
                *[fmt(mean(x["close"] for x in v[:i])) for i in (5, 10)],
                fmt(min(x["low"] for x in v[:days])),
                fmt(max(x["high"] for x in v[:days])),
            ]
            for k, v in b.items()
        ],
    )
    write("technical")
    n.section("二　成交与市场广度")
    if flow(0):
        week = sum(flow(i) for i in range(days))
        prev = [
            i
            for i, t in enumerate(cal)
            if monday - dt.timedelta(days=7) <= dt.date.fromisoformat(t) < monday
        ]
        n.paragraph(
            f"本周截至当日成交 {size(week)} 亿元。上个自然周交易日合计 {size(sum(flow(i) for i in prev)) if prev else NA} 亿元。今日较前五个交易日日均成交 {pct(rate(flow(0), mean(flow(i) for i in range(1, 6))))}。最近五个交易日日均成交 {size(mean(flow(i) for i in range(5)))} 亿元。"
        )
        n.table(
            "日期 沪市/亿元 深市/亿元 合计/亿元 较前日",
            [
                [
                    cal[i],
                    size(b["000001.SH"][i]["amount"]),
                    size(b["399001.SZ"][i]["amount"]),
                    size(flow(i)),
                    pct(rate(flow(i), flow(i + 1))),
                ]
                for i in range(4, -1, -1)
            ],
        )
    n.sub("个股涨跌分布")
    n.paragraph(
        f"上涨 {rise} 家，平盘 {len(rows) - rise - fall} 家，下跌 {fall} 家。{sum(move(k, base='open') < 0 for k in rows)} 家收盘低于开盘，{sum(move(k, 'open') < 0 and move(k) > 0 for k in rows)} 家低开后收涨。"
    )
    n.table(
        "涨跌幅区间 上涨家数 下跌家数",
        [
            [
                label,
                sum(lo <= v < hi for v in changes),
                sum(lo <= -v < hi for v in changes),
            ]
            for label, lo, hi in [
                ("不足 3%（剔除平盘）", 1e-8, 3),
                ("3% 至不足 5%", 3, 5),
                ("5% 至不足 7%", 5, 7),
                ("7% 及以上", 7, float("inf")),
            ]
        ],
    )
    write("breadth")
    n.section("三　市值风格与成交集中度")
    caps = {
        k: float(sh) * r["prev_close"] / 1e8
        for k, r in rows.items()
        if (sh := number((f["meta"].get(k, {}).get("ext") or {}).get("float_shares")))
        and sh > 0
    }
    n.paragraph(f"流通市值覆盖 {len(caps)}/{len(rows)} 家。")
    if not caps:
        issues.append("流通股本")
    styles = []
    for lo, hi, label in [
        (0, 50, "不足 50"),
        (50, 100, "50 至不足 100"),
        (100, 500, "100 至不足 500"),
        (500, 1000, "500 至不足 1,000"),
        (1000, float("inf"), "1,000 及以上"),
    ]:
        group = [k for k, c in caps.items() if lo <= c < hi]
        if not group:
            continue
        v = [move(k) for k in group]
        styles.append(
            [
                label,
                len(group),
                size(sum(rows[k]["amount"] for k in group)),
                pct(mean(v)),
                pct(median(v)),
                f"{sum(x > 0 for x in v) / len(v):.1%}",
            ]
        )
    n.table("流通市值/亿元 家数 成交额/亿元 平均涨跌幅 中位数 上涨占比", styles)
    n.sub("成交额前十")
    top = sorted(rows, key=lambda k: -rows[k]["amount"])[:100]
    n.table(
        "股票 成交额/亿元 开盘涨幅 收盘涨幅 开盘至收盘",
        [
            [
                f["name"](k),
                size(rows[k]["amount"]),
                pct(move(k, "open")),
                pct(move(k)),
                pct(move(k, base="open")),
            ]
            for k in top[:10]
        ],
    )
    amt = sum(rows[k]["amount"] for k in top)
    n.paragraph(
        f"成交额前 {len(top)} 家合计成交 {size(amt)} 亿元，占有效样本的 {amt / sum(r['amount'] for r in rows.values()):.1%}，平均涨跌幅 {pct(mean(move(k) for k in top))}，中位数 {pct(median(move(k) for k in top))}。"
    )
    write("style")
    n.section("四　行业与题材")
    n.sub("沪市行业指数")
    n.table(
        "行业指数 代码 当日 本周 成交额/亿元 成交变化",
        [
            [
                INDUSTRY[k],
                k,
                pct(change(v)),
                pct(change(v, days)),
                size(v[0]["amount"]),
                pct(rate(v[0]["amount"], v[1]["amount"])),
            ]
            for k, v in sorted(ind.items(), key=lambda item: -change(item[1]))
        ],
    )
    write("industry")


def generate(data, e, draft=False):
    f = {}
    if not e.get("day") or e["day"] != data["day"]:
        raise ValueError("证据日期错误")
    report(data, e, facts=f)
    day = data["day"]
    n = Note(day)
    issues = list(data.get("errors", []))
    if not data.get("broad"):
        issues.append("昨日全样本")
    if data.get("broad") and not f["checked"]:
        issues.append("无昨日可比样本")
    rows = f["rows"]
    up = f["up"]
    down = f["down"]
    broken = f["broken"]
    tags = f["tags"]
    levels = f["levels"]
    times = f["times"]
    co = f["cohorts"]
    hist = data["history"]

    def name(k):
        return (
            clean(
                (rows[k].get("ext") or {}).get("name")
                or f["meta"].get(k, {}).get("name")
            )
            + " "
            + k
        )

    f["name"] = name

    def write(key, label="", hero=False, quote=False):
        v = text(e.get("analysis", {}).get(key))
        if not v or v in ("待核", "待补充", "暂无"):
            issues.append(key)
            v = "待补充 " + key
        if hero:
            n.paragraph("", v)
        elif quote:
            n.add("> " + v, "<blockquote>" + escape(v) + "</blockquote>")
        else:
            n.paragraph(v, label)

    market(n, data, f, issues, write)

    def height(k):
        h, t = levels.get(k, (None, ""))
        return 0 if t.startswith("至少") else h or 0

    def result(k):
        a = height(k)
        return (
            ("首板" if a == 1 else "二板" if a == 2 else f"{a} 板" if a else "板数待核")
            if k in up
            else "触板未封"
        )

    def members(group, label):
        return [k for k in group if label in tags.get(k, {})]

    def topic(k):
        return "、".join(f"{key}〔{i}〕" for key, i in tags.get(k, {}).items()) or NA

    ranked = [label for label in f["ranked"] if members(up + down + broken, label)]
    lead = e.get("focus") or next((l for l in ranked if members(up, l)), None)
    if not lead or lead not in ranked:
        issues.append("重点题材")
        lead = None
    if not e.get("theme_asof"):
        issues.append("题材资料日期")
    elif dt.date.fromisoformat(e["theme_asof"]) > dt.datetime.now(CN).date():
        raise ValueError("题材核对日期在未来")
    if not f["sources"]:
        issues.append("无题材来源")
    covered = sum(k in tags for k in up + down)
    if covered < len(up + down) and not text(e.get("theme_gap")):
        issues.append("未标注股票的题材核查说明")

    def topic_stats(label):
        pool = members(up, label)
        return [
            label,
            len(pool),
            len(members(down, label)),
            len(members(broken, label)),
            sum(height(k) == 1 for k in pool),
            sum(height(k) >= 2 for k in pool),
            sum(not height(k) for k in pool),
            max(map(height, pool), default=0) or "—",
        ]

    head = "题材 涨停 跌停 炸板 首板 连板 待核 最高板"
    n.sub("题材内部差异")
    n.table(head, [topic_stats(x) for x in ranked[:5]])
    write("theme")
    n.section("五　消息面｜当日要闻与市场影响")
    news(n, e, issues)
    n.section("六　短线情绪")
    prev = sum(co.values(), [])
    n.paragraph(
        f"触及涨停 {len(times)} 家，收盘封住 {len(up)} 家，炸板 {len(broken)} 家，炸板率 "
        + (f"{len(broken) / len(times):.1%}" if times else "无样本")
        + f"。跌停 {len(down)} 家，触及跌停后收回 {len(f['recovered'])} 家。"
    )

    def change(k, price="last_price", base="prev_close"):
        return rate(rows[k][price], rows[k][base])

    if prev:
        n.paragraph(
            f"昨日可比涨停组 {len(prev)} 家，平均开盘涨幅 {pct(mean(change(k, 'open') for k in prev))}，平均收盘涨幅 {pct(mean(change(k) for k in prev))}，开盘至收盘平均 {pct(mean(change(k, base='open') for k in prev))}。{sum(change(k, 'open') > 0 and change(k) < 0 for k in prev)} 家高开后收跌。"
        )
    write("emotion", "情绪判断。")
    write("leader", "分歧观察。")
    nxt = e.get("next_session")
    if not nxt:
        issues.append("下个交易日")
    elif nxt <= day or dt.date.fromisoformat(nxt).weekday() >= 5:
        raise ValueError("下个交易日无效")
    n.section("七　下个交易日观察｜" + (nxt or NA))
    watch = e.get("watch", {})
    if not all(text(watch.get(k)) for k in STAGES):
        issues.append("分时策略")
    n.table(
        "时段 重点观察 判断依据",
        [
            [k, text(watch.get(k)), text(e.get("signals", {}).get(k)) or NA]
            for k in STAGES
        ],
    )
    if not all(text(e.get("signals", {}).get(k)) for k in STAGES):
        issues.append("分时判断依据")
    n.sub("三条观察线")
    for k, label in zip(
        ["catalyst", "levels", "sentiment"], ["消息面", "技术面", "情绪面"]
    ):
        write(k, label)
    n.sub("应对情景")
    for k, label in zip(
        ["positive", "neutral", "defensive"],
        ["转为积极的条件。", "保持中性的条件。", "进一步防守的条件。"],
    ):
        write(k, label)
    n.paragraph("以上为条件推演，未经回测，仅供研究。")

    def detail(label):
        pool = members(up + broken, label)
        loss = members(down, label)
        n.sub(
            f"{label} · 涨停 {len(members(up, label))} 家 · 炸板 {len(members(broken, label))} 家 · 跌停 {len(loss)} 家"
        )
        if pool:
            n.table(
                "证券 结果 首触 持续起点 成交额/亿元",
                [
                    [name(k), result(k), *times[k], size(rows[k]["amount"])]
                    for k in sorted(
                        pool, key=lambda k: (k in broken, -height(k), times[k][0], k)
                    )
                ],
            )
        if loss:
            n.paragraph("跌停 · " + "、".join(map(name, loss)))

    n.section("附录 A　" + (lead or "重点题材") + "逐股记录")
    if lead:
        detail(lead)
    else:
        n.paragraph("缺少带来源的概念归属。")
    write("focus_review")

    def path(k):
        b = hist.get(k, {})
        bars = dict(zip(map(stamp, b.get("timestamp", [])), b.get("close", [])))
        return " → ".join(
            t[5:] + " " + str(bars.get(t, NA))
            for t in reversed(
                f["calendar"][: min(31, (f["attempts"].get(k, (None, ""))[0] or 1) + 1)]
            )
        )

    if lead:
        for k in members(up, lead):
            if height(k) >= 2:
                n.paragraph(name(k) + " · " + path(k))
    n.paragraph(
        "首触取首次分钟最高触及板价的时间。持续起点取连续收在板价至尾盘的分钟序列起点。无法还原逐笔封单。历史板数优先用逐日限价，缺失时按常规规则推算，详见附录 F。"
    )
    n.section("附录 B　短线梯队与晋级")
    n.paragraph(f"昨日可比样本 {f['checked']}/{len(rows)}。昨日各组完整名单见附录 C。")

    def stats(i, pool):
        won = sum(k in up for k in pool)
        failed = sum(k in broken for k in pool)
        return [
            i,
            len(pool),
            won + failed,
            won,
            failed,
            len(pool) - won - failed,
            f"{won / len(pool):.1%}",
        ]

    n.table(
        "昨日起点 家数 今日触板 晋级 炸板 未触板 晋级率",
        [stats(f"{i}进{i + 1}", pool) for i, pool in sorted(co.items(), reverse=True)]
        + ([stats("合计", prev)] if prev else []),
    )
    for k in sorted(times, key=lambda x: -(f["attempts"][x][0] or 0)):
        h, t = f["attempts"][k]
        if h and h >= 3:
            n.paragraph(
                f"{name(k)} · 冲 {h} 板（{t}） · {path(k)}，最高 {rows[k]['high']}，{result(k)}。"
            )
    n.sub("二板的节奏")

    def count(k):
        if times[k][0] == NA:
            return NA
        return data["minutes"][k]["close"].count(rows[k]["last_price"])

    n.table(
        "股票 收盘 首触 持续起点 板价收盘分钟数 成交额/亿",
        [
            [
                name(k),
                rows[k]["last_price"],
                *times[k],
                count(k),
                size(rows[k]["amount"]),
            ]
            for k in sorted(up, key=lambda k: times[k][0])
            if height(k) == 2
        ],
    )
    n.section(f"附录 C　昨日涨停的 {len(prev)} 家逐股去向")
    for i, pool in sorted(co.items(), reverse=True):
        n.sub(f"昨日 {i} 板 · {len(pool)} 家")
        n.table(
            "股票 今日结果 开盘涨幅 收盘涨幅 开盘至收盘",
            [
                [
                    name(k),
                    "晋级" if k in up else "触板未封" if k in broken else "未触板",
                    pct(change(k, "open")),
                    pct(change(k)),
                    pct(change(k, base="open")),
                ]
                for k in sorted(pool, key=lambda k: (k not in up, k not in broken, k))
            ],
        )
    if not prev:
        n.paragraph("无可识别的昨日涨停股。")
    n.section(f"附录 D　触板未封的 {len(broken)} 家")
    n.table(
        "股票 首触 最高 收盘 较昨收 板价回落",
        [
            [
                name(k),
                times[k][0],
                rows[k]["high"],
                rows[k]["last_price"],
                pct(change(k)),
                pct(change(k, base="high")),
            ]
            for k in sorted(broken, key=lambda k: times[k][0])
        ],
    )
    n.section("附录 E　题材统计")
    n.paragraph(
        f"涨跌停股票题材覆盖 {covered}/{len(up) + len(down)}，炸板覆盖 {sum(k in tags for k in broken)}/{len(broken)}。标签交叉，不可相加。"
        + text(e.get("theme_gap"))
    )
    n.table(head, [topic_stats(x) for x in ranked])
    n.section(f"附录 F　涨停完整名单 · {len(up)} 家")
    for i in range(max(map(height, up), default=0), -1, -1):
        pool = [k for k in up if height(k) == i]
        if not i and not pool:
            continue
        n.sub((f"{i} 板" if i else "板数待核") + f" · {len(pool)} 家")
        if pool:
            n.table(
                "证券 收盘 板数口径 题材",
                [
                    [
                        name(k),
                        rows[k]["last_price"],
                        levels[k][1]
                        + (
                            f" {levels[k][0]} 板"
                            if levels[k][1].startswith("至少")
                            else ""
                        ),
                        topic(k),
                    ]
                    for k in sorted(pool)
                ],
            )
    n.section(f"附录 G　跌停完整名单 · {len(down)} 家")
    for k in sorted(down):
        n.paragraph(f"{name(k)} · {rows[k]['last_price']} · {topic(k)}")
    n.section("数据来源及口径")
    n.paragraph(
        f"QuantDash · CN_Stock、标的限价、未复权日线及分钟线。北京时间。数据采样 {text(data.get('asof')) or NA}。快照 {len(data['quotes'])} 行，有效 {len(rows)} 家，限价缺失或冲突 {len(f['missing'])} 家。题材核对日 {text(e.get('theme_asof')) or NA}。"
    )
    if f["missing"]:
        n.paragraph("限价缺失或冲突 · " + "、".join(map(name, f["missing"])))
    n.paragraph(
        "沪深成交按上证指数和深证成指行情相加，沪深北个股合计 "
        + size(sum(r["amount"] for r in rows.values()))
        + " 亿元。流通市值按流通股本乘前收。收益等权，未扣费用。周涨跌幅相对上周最后一个交易日。行业采用上证行业指数。"
    )
    n.paragraph(
        "当日以快照及标的限价核对。历史板数无归档时按前收的 10% 或 20% 规则四舍五入到分。除权、停牌及风险警示等可能影响推算。概念归属不直接证明涨停原因。"
    )
    for item in e.get("references", []):
        n.link(text(item["label"]), item["url"])
    n.section("题材逐股清单")
    n.paragraph(
        f"重点题材见附录 A。触板股可核分钟线 {sum(t[0] != NA for t in times.values())}/{len(times)}。"
    )
    if any(t[0] == NA for t in times.values()):
        issues.append("触板分钟线不足")
    for label in ranked:
        if label != lead:
            detail(label)
    n.section("标签资料")
    for source, i in f["sources"].items():
        codes = [k for k, v in tags.items() if i in v.values()]
        n.link(f"〔{i}〕{'、'.join(codes)} 所属板块", source)
    if not f["sources"]:
        n.paragraph("待补充题材资料。")
    if issues or draft:
        msg = "缺项 · " + "、".join(dict.fromkeys(issues)) if issues else "待复核"
        if not draft:
            raise ValueError(msg)
        n.md.insert(1, "**草稿** " + msg)
        n.sections[0][1].insert(0, "<p>草稿 · " + escape(msg) + "</p>")
    return n.export()


def save(path, body):
    with open(
        path, "x", encoding="utf8", opener=lambda p, flags: os.open(p, flags, 0o600)
    ) as out:
        out.write(body)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--live", action="store_true")
    modes.add_argument("--snapshot", type=Path)
    add_source_option(parser)
    parser.add_argument("--date", required=True, type=dt.date.fromisoformat)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args()
    day = args.date.isoformat()
    if not args.evidence and not args.draft:
        parser.error("正式版需要 --evidence")
    args.out.mkdir(exist_ok=True, parents=True, mode=0o700)
    base = args.out / (
        "QuantDash-market-report-" + day + ("-draft" if args.draft else "")
    )
    files = [base.with_suffix(ext) for ext in (".md", ".html")]
    if any(p.exists() for p in files):
        raise FileExistsError()
    e = json.loads(args.evidence.read_text("utf8")) if args.evidence else template(day)
    if e["day"] != day:
        raise ValueError("证据日期错误")
    if not args.evidence and (args.out / (day + "-editor.json")).exists():
        raise FileExistsError()
    if args.live:
        snap = args.out / (day + "-snapshot.json")
        if snap.exists():
            raise FileExistsError()
        data = live(day, True, True, source=args.source)
        save(snap, json.dumps(data, ensure_ascii=False))
    else:
        data = json.loads(args.snapshot.read_text("utf8"))
    if data["day"] != day:
        raise ValueError("行情日期错误")
    if not args.evidence:
        save(
            args.out / (day + "-editor.json"),
            json.dumps(e, ensure_ascii=False, indent=2),
        )
    for p, body in zip(files, generate(data, e, args.draft)):
        save(p, body)
        print(p)


if __name__ == "__main__":
    try:
        main()
    except MarketDataError as exc:
        sys.exit(str(exc))
    except FileExistsError:
        sys.exit("文件已存在，请使用新的输出目录或复用已有快照。")
    except Exception as exc:
        if type(exc) is ValueError and str(exc).startswith(
            (
                "缺项",
                "新闻",
                "题材",
                "消息",
                "证据",
                "行情",
                "来源",
                "存在",
                "重复",
                "下个交易",
                "快照",
            )
        ):
            sys.exit(str(exc))
        sys.exit(
            "生成失败，检查行情授权、额度、网络及输入字段。HTTP "
            + str(getattr(exc, "status_code", "未知"))
        )
