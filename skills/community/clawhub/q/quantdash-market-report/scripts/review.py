"""Read-only A-share closing review. Optional local snapshot, no credential discovery."""

import argparse
import collections
import datetime as dt
from decimal import Decimal, ROUND_HALF_UP
import json
import os
from pathlib import Path
import re
import sys
import time

from rest_client import MarketDataError, rest_client

CN = dt.timezone(dt.timedelta(hours=8))
INDEX = {"000001.SH": "上证指数", "399001.SZ": "深证成指", "399006.SZ": "创业板指"}
WIDE = {
    **INDEX,
    "000300.SH": "沪深300",
    "000905.SH": "中证500",
    "000852.SH": "中证1000",
    "000688.SH": "科创50",
}
INDUSTRY = {
    f"{i:06}.SH": "上证" + label
    for i, label in enumerate(
        "能源 材料 工业 可选 消费 医药 金融 信息 电信 公用".split(), 32
    )
}
SYMBOL = re.compile(r"[0-9]{6}\.(SH|SZ|BJ)")
D = Decimal


def clock(ms):
    return dt.datetime.fromtimestamp(int(ms) / 1000, CN)


def number(value):
    try:
        x = D(str(value))
        return x if x.is_finite() else None
    except ArithmeticError:
        return None


def clean(value):
    return (
        re.sub(
            r"[^a-zA-Z0-9\u3400-\u9fff+·＊（）() /-]",
            " ",
            str(value or "").replace("*", "＊"),
        ).strip()[:50]
        or "待核"
    )


def add_source_option(parser):
    parser.add_argument(
        "--source", choices=("rest", "sdk"), default="rest",
        help="在线取数默认使用 REST 标准库，sdk 模式要求已有 quantdash==0.1.0。离线快照不联网。",
    )


def live(expected, minutes=False, broad=False, *, source="rest"):
    key = os.environ.get("QUANTDASH_API_KEY", "").strip()
    if not key:
        raise MarketDataError("请在宿主环境配置 QUANTDASH_API_KEY，或使用同日快照。")
    if source == "rest":
        with rest_client(key) as client:
            return collect(client, expected, minutes, broad)
    if source != "sdk":
        raise ValueError("未知行情来源")
    try:
        import quantdash
    except ImportError:
        raise MarketDataError("无法加载 QuantDash SDK。可使用默认 REST 模式。") from None
    if quantdash.__version__ != "0.1.0":
        raise MarketDataError("SDK 模式要求 quantdash==0.1.0，可使用默认 REST 模式。")
    with quantdash.QuantDash(
        api_key=key, base_url="https://api.quantdash.net", timeout=25, max_retries=0
    ) as client:
        return collect(client, expected, minutes, broad)


def unique(rows):
    counts = collections.Counter(r["symbol"] for r in rows)
    return {r["symbol"]: r for r in rows if counts[r["symbol"]] == 1}


def active(row, day):
    t = clock(row.get("timestamp") or 0)
    return (
        t.date().isoformat() == day
        and t.hour >= 15
        and all(
            (number(row.get(k)) or 0) > 0
            for k in ("last_price", "prev_close", "volume")
        )
    )


def limits(ext):
    up, down = number(ext.get("limit_up")), number(ext.get("limit_down"))
    return (up, down) if up and down and up > down > 0 else (None, None)


def collect(client, expected=None, minutes=False, broad=False):
    quotes = client.quotes.get(universes="CN_Stock")
    day = max(
        clock(q["timestamp"]).date() for q in quotes if q.get("timestamp")
    ).isoformat()
    if expected and expected != day:
        raise ValueError("快照日期与请求不一致，请提供同日归档。")
    stocks = [r for r in quotes if SYMBOL.fullmatch(r["symbol"])]
    valid = [s for s, r in unique(stocks).items() if active(r, day)]
    if (
        not valid
        or len(valid) > 8000
        or dt.date.fromisoformat(day).weekday() >= 5
        or (
            dt.date.fromisoformat(day) == dt.datetime.now(CN).date()
            and dt.datetime.now(CN).hour < 15
        )
    ):
        raise ValueError("无有效收盘快照或超出请求预算。")
    meta = []
    for i in range(0, len(valid), 200):
        time.sleep(0.35)
        meta.extend(client.instruments.get(valid[i : i + 200]))
    prices = unique(meta)
    up = [
        s
        for s, r in unique(stocks).items()
        if s in prices
        and (u := limits(prices[s].get("ext") or {})[0])
        and u in (number(r["last_price"]), number(r.get("high")))
    ]
    history, errors, intraday = {}, [], {}
    try:
        codes = (list(WIDE) + list(INDUSTRY) if broad else list(INDEX)) + up
        for i in range(0, len(codes), 100):
            time.sleep(0.35)
            history.update(
                client.klines.batch(
                    codes[i : i + 100],
                    max_workers=1,
                    period="1d",
                    adjust="none",
                    count=31,
                )
            )
        if minutes:
            start = dt.datetime.fromisoformat(day).replace(hour=9, tzinfo=CN)
            tracked = (list(WIDE) if broad else []) + up
            for i in range(0, len(tracked), 100):
                time.sleep(0.35)
                intraday.update(
                    client.klines.batch(
                        tracked[i : i + 100],
                        max_workers=1,
                        period="1m",
                        adjust="none",
                        count=300,
                        start_time=int(start.timestamp() * 1000),
                        end_time=int(
                            (start + dt.timedelta(hours=7)).timestamp() * 1000
                        ),
                    )
                )
        if broad:
            others = sorted(set(valid) - set(codes))
            for i in range(0, len(others), 100):
                time.sleep(0.65)
                history.update(
                    client.klines.batch(
                        others[i : i + 100],
                        max_workers=1,
                        period="1d",
                        adjust="none",
                        count=8,
                    )
                )
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        errors.append(
            f"历史批量接口异常 {status if status in (401, 403, 429) else ''}，缺失梯队待核。"
        )
    return dict(
        day=day,
        quotes=quotes,
        instruments=meta,
        history=history,
        minutes=intraday,
        broad=broad,
        errors=errors,
        asof=dt.datetime.now(CN).isoformat(timespec="seconds"),
    )


def closes(data, day):
    if len(data.get("timestamp", [])) != len(data.get("close", [])):
        return {}
    rows = {}
    for t, p in zip(data.get("timestamp", []), data.get("close", [])):
        date = clock(t).date().isoformat()
        if date in rows:
            return {}
        if date <= day:
            rows[date] = number(p)
    return rows


def streak(symbol, row, ext, calendar, hist, archive):
    if (
        not calendar
        or calendar[0] not in hist
        or hist[calendar[0]] != number(row["last_price"])
    ):
        return None, "待核"
    n, inferred = 1, False
    for i, day in enumerate(calendar[1:], 1):
        price = hist.get(day)
        if not price or price <= 0:
            break
        upper = number(archive.get(day, {}).get(symbol))
        if upper is not None and upper <= 0:
            break
        if upper is None:
            if i + 1 >= len(calendar) or not hist.get(calendar[i + 1]):
                break
            if symbol.endswith(".BJ") or re.search(
                "ST|^N|^C|^XD|^XR|^DR|退",
                str((row.get("ext") or {}).get("name", "")).upper(),
            ):
                break
            listing = ext.get("listing_date")
            if (
                not listing
                or (dt.date.fromisoformat(day) - dt.date.fromisoformat(listing)).days
                < 30
            ):
                break
            rate = D("1.20") if symbol.startswith(("30", "68")) else D("1.10")
            upper = (hist[calendar[i + 1]] * rate).quantize(
                D(".01"), rounding=ROUND_HALF_UP
            )
            inferred = True
        if price > upper or upper <= 0:
            break
        if price != upper:
            return n, "估算" if inferred else "核验"
        n += 1
    return n, "至少·估算" if inferred else "至少"


def timing(bars, day, u, last):
    t = [clock(v) for v in bars.get("timestamp", [])]
    h = list(map(number, bars.get("high", [])))
    c = list(map(number, bars.get("close", [])))
    start = dt.datetime.fromisoformat(day).replace(hour=9, minute=30, tzinfo=CN)
    expected = [
        start + dt.timedelta(minutes=i) for i in [*range(121), *range(211, 331)]
    ]
    if (
        t not in (expected, expected[1:])
        or not len(t) == len(h) == len(c)
        or c[-1] != last
        or any(not a or not b or not 0 < b <= a <= u for a, b in zip(h, c))
        or u not in h
    ):
        return "待核", "待核"
    first = t[h.index(u)].strftime("%H:%M")
    if last != u:
        return first, "未封"
    i = len(t) - 1
    while i and c[i - 1] == u:
        i -= 1
    return first, t[i].strftime("%H:%M")


def report(data, extra, *, facts=None):
    day = data["day"]
    dt.date.fromisoformat(day)
    if dt.date.fromisoformat(day).weekday() >= 5:
        raise ValueError("非交易日")
    if extra and extra["day"] != day:
        raise ValueError("题材与复盘日期不一致。")
    raw = data["quotes"]
    rows = {
        s: q for s, q in unique(raw).items() if SYMBOL.fullmatch(s) and active(q, day)
    }
    if not rows:
        raise ValueError("没有当日收盘记录。")
    meta = unique(data["instruments"])
    history = {s: closes(b, day) for s, b in data.get("history", {}).items()}
    calendar = sorted(history.get("000001.SH", {}), reverse=True)
    if not calendar or calendar[0] != day:
        calendar = []
    groups = collections.defaultdict(list)
    themes = collections.defaultdict(lambda: collections.Counter())
    sources, tags, levels = {}, {}, {}
    events = collections.defaultdict(list)
    for s, q in rows.items():
        price = number(q["last_price"])
        ext = meta.get(s, {}).get("ext") or {}
        u, d = limits(ext)
        highprice = number(q.get("high"))
        lowprice = number(q.get("low"))
        if (
            not u
            or not d
            or not d <= price <= u
            or (highprice and not price <= highprice <= u)
            or (lowprice and not d <= lowprice <= price)
        ):
            groups["缺限价"].append(s)
            continue
        if price == u:
            status = "涨停"
            levels[s] = streak(
                s, q, ext, calendar, history.get(s, {}), extra.get("upper", {})
            )
        elif price == d:
            status = "跌停"
        elif number(q.get("high")) == u:
            status = "炸板"
        else:
            status = "其他"
        groups[status].append(s)
        if number(q.get("high")) == u and price != u:
            events["炸板"].append(s)
        if number(q.get("low")) == d and price != d:
            events["撬板"].append(s)
        for topic in extra.get("themes", {}).get(s, []):
            label, source = clean(topic["name"]), topic["source"]
            if not re.fullmatch(r"https://[a-zA-Z0-9._~:/?&=%+#-]+", source):
                continue
            if label in tags.get(s, {}):
                continue
            sources.setdefault(source, len(sources) + 1)
            tags.setdefault(s, {})[label] = sources[source]
            themes[label][status] += 1
            if s in levels:
                height, _ = levels[s]
                if height and not levels[s][1].startswith("至少"):
                    themes[label]["高度"] = max(themes[label]["高度"], height)
                    themes[label]["连板"] += int(height >= 2)

    def name(s):
        return (
            clean((rows[s].get("ext") or {}).get("name") or meta.get(s, {}).get("name"))
            + " "
            + s
        )

    def topic(s):
        return "、".join(f"{k}〔{v}〕" for k, v in tags.get(s, {}).items()) or "待核"

    up, down = groups["涨停"], groups["跌停"]
    broken = events["炸板"]
    heights = collections.defaultdict(list)
    for s in up:
        n, flag = levels[s]
        heights[None if flag.startswith("至少") else n].append(s)
    known = sorted((i for i in heights if i), reverse=True)
    uncertain = any(flag != "核验" for _, flag in levels.values())
    changes = [number(q["last_price"]) - number(q["prev_close"]) for q in rows.values()]
    ratio = f"{len(broken) / (len(up) + len(broken)):.1%}" if up or broken else "无样本"
    eligible = len(rows) - len(groups["缺限价"])
    high = f"{known[0]} 板" if known else "待核"
    amount = sum(number(r.get("amount")) or 0 for r in rows.values())
    missing_amount = sum(number(r.get("amount")) is None for r in rows.values())
    tier = (
        " · ".join(f"{i} 板 {len(heights[i])} 家" for i in range(known[0], 0, -1))
        if known
        else "缺少连续交易日数据"
    )
    if None in heights:
        tier += f" · 板数待核 {len(heights[None])} 家"

    flag = "（含推算或缺失）" if uncertain else ""
    upnum = sum(v > 0 for v in changes)
    downnum = sum(v < 0 for v in changes)
    lines = [
        f"# A 股收盘复盘 · {day}",
        "",
        f"**已识别涨停 {len(up)} 家，跌停 {len(down)} 家，最高可识别 {high}{flag}。**",
        "",
        f"快照 {len(raw)} 行，收盘有效 {len(rows)} 家，停牌、缺值、重复或异日等剔除 {len(raw) - len(rows)} 行。可核限价 {eligible} 家，限价缺失或冲突 {len(groups['缺限价'])} 家。",
        f"上涨 {sum(v > 0 for v in changes)} · 下跌 {sum(v < 0 for v in changes)} · 平盘 {changes.count(0)}。炸板 {len(broken)} 家，炸板率 {ratio}，触及跌停后收回 {len(events['撬板'])} 家。",
        "",
        "## 指数与市场宽度",
        "",
    ]
    if changes:
        lines.append(
            f"- 上涨占比 {upnum / len(changes):.1%}，下跌占比 {downnum / len(changes):.1%}。"
        )
    if up or broken:
        lines.append(
            f"- 触及涨停 {len(up) + len(broken)} 家，收盘封住 {len(up)} 家，封板率 {len(up) / (len(up) + len(broken)):.1%}。"
        )
    if amount:
        lines.append(
            f"- 有效样本成交额 {amount / 100000000:.2f} 亿元，缺额 {missing_amount} 家。"
        )
    for code, title in INDEX.items():
        bars = history.get(code, {})
        last = bars.get(day)
        prev = bars.get(calendar[1]) if len(calendar) > 1 else None
        lines.append(
            f"- {title} "
            + (f"{last:.2f}（{last / prev - 1:+.2%}）" if last and prev else "缺数据")
        )
    if (
        downnum > upnum
        and history.get("000001.SH", {}).get(day)
        and len(calendar) > 1
        and history["000001.SH"].get(calendar[1])
        and history["000001.SH"][day] > history["000001.SH"][calendar[1]]
    ):
        lines += [
            "",
            "上证指数收涨，但下跌家数多于上涨家数，指数强度未扩散至多数个股。",
        ]
    lines += ["", "## 题材与梯队", "", tier + flag, ""]
    ranked = sorted(themes, key=lambda k: (-themes[k]["涨停"], -themes[k]["高度"], k))
    attempts = dict(levels)
    for s in broken:
        attempts[s] = streak(
            s,
            rows[s],
            meta[s]["ext"],
            calendar,
            history.get(s, {}),
            extra.get("upper", {}),
        )

    def tier_of(s):
        n, kind = attempts[s]
        return None if kind.startswith("至少") else n

    def names(seq):
        return "、".join(name(s) for s in sorted(seq)) or "—"

    times = {
        s: timing(
            data.get("minutes", {}).get(s, {}),
            day,
            limits(meta[s]["ext"])[0],
            number(rows[s]["last_price"]),
        )
        for s in attempts
    }
    peak_attempt = max((tier_of(s) or 0 for s in attempts), default=0)
    if attempts:
        if peak_attempt:
            lines[2] += (
                f" 盘中最高可识别冲 {peak_attempt} 板（含历史推算时以逐股口径为准）。"
            )
        lines += [
            "### 盘中冲板与收盘封板",
            "",
            "按前一日连续收盘涨停数加一计算冲板高度。历史含推算，缺失单列。空档也列出，触板未封不计入连板。",
            "",
            "| 目标 | 触板 | 收盘封住 | 触板未封 |",
            "|---|---:|---|---|",
        ]
        for n in [*range(peak_attempt, 0, -1), None]:
            hit = [s for s in attempts if tier_of(s) == n]
            if not n and not hit:
                continue
            label = f"{n - 1} 进 {n}" if n and n > 1 else ("首板" if n else "待核")
            lines.append(
                f"| {label} | {len(hit)} | {names(s for s in hit if s in levels)} | {names(s for s in hit if s in broken)} |"
            )
        lines.append("")
        for s in sorted(attempts, key=lambda s: -(tier_of(s) or 0)):
            n = tier_of(s)
            if not n or n < 3:
                continue
            path = " → ".join(
                f"{d[5:]} 收 {history[s][d]}" for d in reversed(calendar[: n + 1])
            )
            lines.append(
                f"- {name(s)} · 冲 {n} 板（{attempts[s][1]}） · {path}。当日最高 {rows[s].get('high') or '待核'}，"
                + ("收盘封住。" if s in levels else "冲板失败，连板中断。")
            )
        lines.append("")
    cohorts = collections.defaultdict(list)
    checked = 0
    if data.get("broad"):
        for s, q in rows.items():
            if (
                s in groups["缺限价"]
                or len(calendar) < 3
                or history.get(s, {}).get(calendar[1]) != number(q["prev_close"])
            ):
                continue
            n, kind = streak(
                s,
                q,
                meta[s]["ext"],
                calendar,
                history.get(s, {}),
                extra.get("upper", {}),
            )
            if not n or kind.startswith("至少"):
                continue
            checked += 1
            if n > 1:
                cohorts[n - 1].append(s)
        lines += [
            "### 昨日封板股今日去向",
            "",
            f"以今日有效、有前收可比数据且能推断昨日板数的 {checked}/{len(rows)} 家为样本。含估算，排除停牌及历史不足等情形。",
            "",
            "| 昨日 | 晋级 | 封住 | 炸板 | 未触板 | 最高价缺失 |",
            "|---|---:|---|---|---|---|",
        ]
        for n, g in sorted(cohorts.items(), reverse=True):
            won = set(g) & set(up)
            missed = set(g) - set(attempts)
            unknown = {s for s in missed if not number(rows[s].get("high"))}
            lines.append(
                f"| {n} 板 | {len(won)}/{len(g)} ({len(won) / len(g):.1%}) | {names(won)} | {names(set(g) & set(broken))} | {names(missed - unknown)} | {names(unknown)} |"
            )
        lines.append("")
    lines += ["### 题材对照", ""]
    lines.append("题材为资料中的概念归属，不据此推断当日涨跌原因。")
    lines.append(
        f"涨跌停题材覆盖 {sum(s in tags for s in up + down)}/{len(up) + len(down)}。一股多题材，各行不可相加。"
    )
    if ranked:
        lines += [
            "",
            "| 题材或业务标签 | 涨停 | 跌停 | 首板 | 连板 | 最高板 |",
            "|---|---:|---:|---:|---:|---|",
        ]
    for k in ranked:
        t = themes[k]
        if not t["涨停"] and not t["跌停"]:
            continue
        leaders = [
            name(s)
            for s in up
            if k in tags.get(s, {})
            and levels[s][0] == t["高度"]
            and not levels[s][1].startswith("至少")
        ]
        first = sum(
            k in tags.get(s, {}) and levels[s][0] == 1 and "至少" not in levels[s][1]
            for s in up
        )
        peak = f"{t['高度']} 板 · {len(leaders)} 家" if leaders else "—"
        lines.append(
            f"| {k} | {t['涨停']} | {t['跌停']} | {first} | {t['连板']} | {peak} |"
        )
    details = []
    if ranked:
        details += [
            "",
            "## 题材逐股清单",
            "",
            f"触板股分钟数据可核 {sum(v[0] != '待核' for v in times.values())}/{len(times)}。首触取首次分钟最高达到涨停价的时间，持续起点取尾盘连续分钟收在涨停价的起始时间。均为北京时间，不能证明期间逐笔封死。",
            "",
        ]
        for k in ranked:
            g = [s for s in attempts if k in tags.get(s, {})]
            losses = [s for s in down if k in tags.get(s, {})]
            details += [
                f"### {k} · 涨停 {sum(s in levels for s in g)} 家 · 炸板 {sum(s in broken for s in g)} 家 · 跌停 {len(losses)} 家",
                "",
            ]
            if g:
                details += [
                    "| 证券 | 结果 | 首触 | 持续起点 | 成交额（亿元） |",
                    "|---|---|---|---|---:|",
                ]
                for s in sorted(
                    g, key=lambda s: (s in broken, -(tier_of(s) or 0), times[s][0], s)
                ):
                    n = tier_of(s)
                    result = (
                        (f"{n} 板" if n else "板数待核")
                        if s in levels
                        else (f"冲 {n} 板未封" if n else "炸板待核")
                    )
                    value = number(rows[s].get("amount"))
                    turnover = f"{value / 100000000:.2f}" if value is not None else "—"
                    details.append(
                        f"| {name(s)} | {result} · {attempts[s][1]} | {times[s][0]} | {times[s][1]} | {turnover} |"
                    )
                details.append("")
            if losses:
                details += [f"跌停 · {names(losses)}", ""]
    if known and ranked and themes[ranked[0]]["涨停"] > 1:
        k = ranked[0]
        top_match = [s for s in heights[known[0]] if k in tags.get(s, {})]
        if all(s in tags for s in heights[known[0]]):
            lines += [
                "",
                f"已标注样本中，{k}有 {themes[k]['涨停']} 家涨停，最高可识别梯队中有 {len(top_match)}/{len(heights[known[0]])} 家带此标签。"
                + (
                    "次日分开验证该方向的低位晋级和高位组的延续。"
                    if not top_match
                    else "次日对照高位延续和低位晋级。"
                ),
            ]
    if not any(s in tags for s in up + down):
        lines.append("缺少带来源的当日题材归属，不能判断主线。")
    lines += ["", "## 涨停完整名单 · 从高到低", ""]
    for height in known + ([None] if None in heights else []):
        members = sorted(heights[height])
        title = f"{height} 板" if height else "板数待核"
        lines += [
            f"### {title} · {len(members)} 家",
            "",
            "| 证券 | 收盘 | 板数口径 | 题材 |",
            "|---|---:|---|---|",
        ]
        for s in members:
            n, kind = levels[s]
            kind = f"{kind} {n} 板" if kind.startswith("至少") else kind
            lines.append(
                f"| {name(s)} | {rows[s]['last_price']} | {kind} | {topic(s)} |"
            )
        lines.append("")
    lines += [f"## 跌停完整名单 · {len(down)} 家", ""]
    for s in sorted(down):
        lines.append(f"- {name(s)} · {rows[s]['last_price']} · {topic(s)}")
    if broken:
        lines += ["", "## 触板未封", "", "、".join(name(s) for s in sorted(broken))]
    if groups["缺限价"]:
        lines += [
            "",
            "限价缺失或冲突（未计涨跌停）："
            + "、".join(name(s) for s in groups["缺限价"]),
        ]
    lines += ["", "## 下一交易日观察", ""]
    failed = [s for s in broken if (tier_of(s) or 0) >= 3]
    for s in failed:
        lines.append(
            f"- {name(s)} 冲 {tier_of(s)} 板未封。次日开盘半小时对照前高 {rows[s]['high']} 与收盘 {rows[s]['last_price']}，收盘仍低于前收则修复未确认。再涨停按新首板统计。"
        )
    if len(known) > 1:
        second = heights[known[1]]
        lines.append(
            f"- 竞价先列出 {known[1]} 板组 {len(second)} 家（{'、'.join(name(s) for s in sorted(second))}），收盘核算晋级至 {known[1] + 1} 板的数量。若最高组断板，检查此组能否接续。"
        )
    if known:
        top = heights[known[0]]
        lines.append(
            f"- 竞价至开盘后 30 分钟，记录高位组（{'、'.join(map(name, top))}）高低开、开板及回封。高位未回封且次高梯队同步转弱，降低对高度延续的判断。"
        )
    for k in [k for k in ranked if themes[k]["涨停"] >= 2][:3]:
        cohort = sorted(
            [s for s in up if k in tags.get(s, {})], key=lambda s: -(levels[s][0] or 0)
        )
        first = [
            name(s) for s in cohort if levels[s][0] == 1 and "至少" not in levels[s][1]
        ]
        leaders = [
            name(s)
            for s in cohort
            if levels[s][0] == themes[k]["高度"] and not levels[s][1].startswith("至少")
        ]
        if not leaders:
            continue
        lines.append(
            f"- {k} · 观察 {'、'.join(leaders)} 和同题材晋级数 / 今日 {len(cohort)} 家。"
            + (
                "跟踪首板候选 "
                + "、".join(first)
                + f"，收盘计算晋级二板数 / {len(first)}。"
                if first
                else "跟踪是否新增首板。"
            )
            + "只有高位延续而低位无新增，按分化观察。"
        )
    weak = [k for k in ranked if themes[k]["跌停"] >= 2]
    if weak:
        weakest = max(weak, key=lambda k: themes[k]["跌停"])
        lines.append(
            f"- 风险端关注{weakest}的 {themes[weakest]['跌停']} 家跌停股（{'、'.join(name(s) for s in down if weakest in tags.get(s, {}))}），记录开盘后脱离跌停、收盘仍跌停及新增跌停数。"
        )
    lines.append(
        f"- 尾盘按相同口径对比炸板率（本日 {ratio}）及跌停家数（本日 {len(down)}）。若两者同时上升，检查高位股是否出现负反馈。"
    )
    lines += [
        "",
        "## 数据口径与来源",
        "",
        f"QuantDash · CN_Stock 快照、标的限价、未复权日线。上海时间，数据采集 {data.get('asof', '归档未注明')}，生成 {dt.datetime.now(CN).isoformat(timespec='seconds')}。",
        "限价按当次标的元数据匹配，未附生效日期时须复核。收盘等于限价才计入。炸板率 = 触板未封 /（涨停 + 触板未封）。",
        "连板按上证指数交易日倒推，优先用逐日限价。仅有普通历史收盘时按 10% 或 20% 逐分四舍五入估算，不能排除除权和风险警示变更。至少表示回溯中断，不等于确定高度。",
    ]
    lines.extend(clean(message) for message in data.get("errors", []))
    lines.extend(details)
    if sources:
        lines += ["", "### 标签资料", ""]
    for url, i in sources.items():
        lines.append(f"- 〔{i}〕 {url}")
    if facts is not None:
        facts.update(
            rows=rows,
            meta=meta,
            cohorts=cohorts,
            checked=checked,
            up=up,
            down=down,
            broken=broken,
            levels=levels,
            attempts=attempts,
            ranked=ranked,
            tags=tags,
            sources=sources,
            times=times,
            missing=groups["缺限价"],
            recovered=events["撬板"],
            calendar=calendar,
        )
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--snapshot", type=Path)
    add_source_option(parser)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--minutes", action="store_true")
    parser.add_argument("--broad", action="store_true")
    parser.add_argument("--date", type=dt.date.fromisoformat)
    parser.add_argument("--save-snapshot", type=Path)
    args = parser.parse_args()
    try:
        extra = (
            json.loads(args.evidence.read_text(encoding="utf8"))
            if args.evidence
            else {}
        )
        expected = args.date.isoformat() if args.date else None
        data = (
            live(expected, args.minutes, args.broad, source=args.source)
            if args.live
            else json.loads(args.snapshot.read_text(encoding="utf8"))
        )
        if expected and data["day"] != expected:
            raise ValueError("日期不匹配")
        output = report(data, extra)
        if args.save_snapshot:
            with open(
                args.save_snapshot,
                "x",
                encoding="utf8",
                opener=lambda path, flags: os.open(path, flags, 0o600),
            ) as f:
                json.dump(data, f, ensure_ascii=False)
        print(output)
    except MarketDataError as exc:
        sys.exit(str(exc))
    except Exception as exc:
        status = getattr(exc, "status_code", None)
        if status in (401, 403, 429):
            sys.exit(f"QuantDash HTTP {status}，停止请求。请检查认证、套餐或限频。")
        sys.exit("未生成复盘。检查行情授权、Key 环境变量、日期、收盘时间、网络或输入格式。")
