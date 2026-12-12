#!/usr/bin/env python3
"""校验行程 JSON 并渲染为 Markdown（唯一产物）。

用法:
    python render_itinerary.py <itinerary.json> [--check-only] [--out-dir DIR] [--check-photos]
    python render_itinerary.py <itinerary.json> --personal-map-payload

输出: stdout 打印一段 JSON
    {"ok": bool, "errors": [...], "warnings": [...], "markdown": "<路径>",
     "tolls": {"total_yuan": int, "legs": int, "unknown_legs": int}}

产物: <out-dir>/<行程标题>.md
    - 每段路程带「高德导航」链接（上一站 → 下一站，按出行方式打开高德 App 路线规划）
    - 驾车/打车段的高速费逐段列出并汇总，自动计入预算
    - 景点带配图（远程图片链接，不下载到本地），高德图床的图片统一缩成 640x400
仅依赖 Python 标准库。默认不联网；只有 --check-photos 会请求图片地址，确认能打开。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

PACE_LIMITS = {
    # 景点数上限, 当日跨度上限(分钟), 单段路程上限(分钟)
    "relaxed": {"max_pois": 3, "max_span": 8 * 60 + 30, "max_leg": 40},
    "normal": {"max_pois": 4, "max_span": 12 * 60 + 30, "max_leg": 60},
    "packed": {"max_pois": 6, "max_span": 14 * 60 + 30, "max_leg": 90},
}
PACE_LABEL = {"relaxed": "轻松", "normal": "常规", "packed": "紧凑"}
MODE_LABEL = {
    "walking": ("🚶", "步行"),
    "bicycling": ("🚲", "骑行"),
    "transit": ("🚇", "公共交通"),
    "driving": ("🚗", "自驾"),
    "taxi": ("🚕", "打车"),
}
# 高德 URI API mode 参数: car / bus / walk / ride
NAV_MODE = {"walking": "walk", "bicycling": "ride", "transit": "bus", "driving": "car", "taxi": "car"}
TOLL_MODES = ("driving", "taxi")
TAXI_TOLL_CHECK_M = 20000  # 打车超过 20 km 才要求查过路费
TYPE_LABEL = {"poi": "景点", "meal": "餐饮", "hotel": "住宿"}
WEEKDAY = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
RANGE_RE = re.compile(r"(\d{1,2}):(\d{2})\s*[-–~至]\s*(\d{1,2}):(\d{2})")
CN_WEEKDAY = {"一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6}
CLOSED_DAY_RE = re.compile(r"周([一二三四五六日天])\s*(?:全天)?\s*(?:不开放|关闭|闭馆|休馆|休息|不营业)")


# ---------------------------------------------------------------- utils

def to_min(t: str) -> int:
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def parse_date(s):
    try:
        return dt.date.fromisoformat(str(s))
    except (TypeError, ValueError):
        return None


def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def has_coord(p) -> bool:
    return isinstance(p, dict) and is_num(p.get("lon")) and is_num(p.get("lat"))


def fmt_dur(seconds) -> str:
    if not is_num(seconds):
        return ""
    mins = max(1, round(seconds / 60))
    if mins < 60:
        return f"{mins} 分钟"
    h, m = divmod(mins, 60)
    return f"{h} 小时 {m} 分" if m else f"{h} 小时"


def fmt_dist(meters) -> str:
    if not is_num(meters):
        return ""
    return f"{meters / 1000:.1f} km" if meters >= 1000 else f"{int(meters)} m"


def md_text(v) -> str:
    """转义会破坏表格/链接的字符。"""
    return str("" if v is None else v).replace("|", "｜").replace("\n", " ")


def link_label(v) -> str:
    return md_text(v).replace("[", "【").replace("]", "】")


def marker_url(p) -> str:
    return (
        "https://uri.amap.com/marker?position="
        f"{p['lon']},{p['lat']}&name={quote(str(p.get('name', '')))}"
        "&coordinate=gaode&callnative=1&src=travel-agent"
    )


def nav_url(a, b, mode: str, policy=None) -> str:
    """高德 URI API 路径规划: 移动端装了高德会直接唤起 App，否则打开网页版。"""
    url = (
        "https://uri.amap.com/navigation?"
        f"from={a['lon']},{a['lat']},{quote(str(a.get('name', '起点')))}"
        f"&to={b['lon']},{b['lat']},{quote(str(b.get('name', '终点')))}"
        f"&mode={NAV_MODE.get(mode, 'car')}"
    )
    if policy is not None:
        url += f"&policy={policy}"
    return url + "&coordinate=gaode&callnative=1&src=travel-agent"


PHOTO_W, PHOTO_H = 640, 400  # 配图统一裁成 16:10，避免原图过大（原图常见 0.5–1 MB）


def photo_url(raw) -> str | None:
    """规范化高德 POI 图片地址。

    - 统一改成 https（高德图片域名都支持 https，http 图片在很多阅读器里会被拦截）。
    - 高德自有图床 store.is.autonavi.com 支持服务端缩放，统一裁成 640x400，约 30 KB。
    - 其他地址（如用户评论图 aos-comment.amap.com）原样保留，只改协议。
    """
    if not isinstance(raw, str) or not raw.strip():
        return None
    url = raw.strip()
    if url.startswith("//"):
        url = "https:" + url
    elif url.startswith("http://"):
        url = "https://" + url[len("http://"):]
    if not url.startswith("https://"):
        return None
    m = re.match(r"^https://store\.is\.autonavi\.com/showpic/([0-9a-zA-Z]+)", url)
    if m:
        return f"https://store.is.autonavi.com/showpic/{m.group(1)}?operate=merge&w={PHOTO_W}&h={PHOTO_H}&position=5"
    return url


def check_photo(url: str, timeout: float = 8.0) -> bool:
    """请求图片地址，确认返回的是图片（仅 --check-photos 时调用）。"""
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={"Range": "bytes=0-1023", "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status in (200, 206) and str(r.headers.get("Content-Type", "")).startswith("image/")
    except Exception:
        return False


def safe_filename(s: str) -> str:
    s = re.sub(r'[\\/:*?"<>|\s]+', "-", s.strip())
    return s.strip("-") or "itinerary"


def open_ranges(text: str):
    """取出 open_time 里全部营业区间(分钟)，支持 "11:00-14:00 16:00-21:00" 多段。"""
    out = []
    for m in RANGE_RE.finditer(text or ""):
        o = int(m.group(1)) * 60 + int(m.group(2))
        c = int(m.group(3)) * 60 + int(m.group(4))
        if c <= o:
            c += 24 * 60
        out.append((o, c))
    return out


def closed_weekdays(text: str):
    days = {CN_WEEKDAY[m.group(1)] for m in CLOSED_DAY_RE.finditer(text or "")}
    if re.search(r"周二\s*[至到\-–~]\s*周日", text or "") and not re.search(r"周一(?!\s*[至到\-–~])", text or ""):
        days.add(0)
    return days


def day_bases(data):
    """每天的 (起点住宿, 终点住宿)。

    当晚住宿 = days[i].base，没写就用顶层 base；当天起点 = 前一晚的住宿（Day1 用当晚住宿）。
    整趟只住一家时两者都等于顶层 base；多城市行程每天写自己的 base。
    """
    top = data.get("base")
    nights = [(d.get("base") or top) for d in data.get("days") or []]
    return [((nights[i - 1] if i > 0 else nights[0]), nights[i]) for i in range(len(nights))]


def per_day_lodging(data) -> bool:
    return any(d.get("base") for d in data.get("days") or [])


def lodging_nights(data):
    """住宿清单 [(第几天下标, base)]。按天模式下最后一天没写 base 视为返程日，不算一晚。"""
    days = data.get("days") or []
    top = data.get("base")
    out = []
    for i, d in enumerate(days):
        b = d.get("base") or (top if i < len(days) - 1 else None)
        if b:
            out.append((i, b))
    return out


def leg_endpoints(items, idx, start_base, end_base=None):
    """leg 的起终点: 前后最近的有坐标条目；前面没有用当天起点住宿，后面没有用当晚住宿。"""
    if end_base is None:
        end_base = start_base
    prev = next((items[j] for j in range(idx - 1, -1, -1) if items[j].get("type") != "leg" and has_coord(items[j])), None)
    nxt = next((items[j] for j in range(idx + 1, len(items)) if items[j].get("type") != "leg" and has_coord(items[j])), None)
    if prev is None and has_coord(start_base):
        prev = start_base
    if nxt is None and has_coord(end_base):
        nxt = end_base
    return prev, nxt


def needs_toll(leg) -> bool:
    if leg.get("mode") == "driving":
        return True
    return leg.get("mode") == "taxi" and is_num(leg.get("distance_m")) and leg["distance_m"] >= TAXI_TOLL_CHECK_M


def toll_rows(data):
    """收集所有涉及过路费的段: (label, from, to, leg)。"""
    rows = []
    for t in data.get("transport") or []:
        if t.get("mode") in TOLL_MODES:
            rows.append((t.get("direction", "大交通"), t.get("from"), t.get("to"), t, True))
    bases = day_bases(data)
    for di, day in enumerate(data.get("days") or []):
        items = day.get("items") or []
        for ii, it in enumerate(items):
            if it.get("type") == "leg" and it.get("mode") in TOLL_MODES:
                a, b = leg_endpoints(items, ii, *bases[di])
                rows.append((f"Day {di + 1}", a, b, it, needs_toll(it)))
    return rows


def trip_endpoints(data):
    """出发地与返程目的地: 优先顶层 origin / return_to，否则取去程 from、返程 to。"""
    tr = data.get("transport") or []
    origin = data.get("origin")
    if not has_coord(origin):
        go = next((t for t in tr if t.get("direction") == "去程"), tr[0] if tr else None)
        origin = (go or {}).get("from")
    ret = data.get("return_to")
    if not has_coord(ret):
        back = next((t for t in tr if t.get("direction") == "返程"), tr[-1] if len(tr) > 1 else None)
        ret = (back or {}).get("to")
    return (origin if has_coord(origin) else None), (ret if has_coord(ret) else None)


def build_personal_map(data):
    """生成 maps_schema_personal_map 的入参。

    每天一条线: Day1 以出发地开头，之后各天以「前一晚住过的酒店」开头（前一天没有 hotel 条目时用前一晚的 base），
    最后一天以返程目的地结尾；中间按时间顺序放有坐标的景点/餐厅/酒店，同一天内同一点只保留第一次。
    返回 (payload, skipped)，skipped 是因缺 poi_id 被跳过的点名。
    """
    origin, ret = trip_endpoints(data)
    bases = day_bases(data)
    days = data.get("days") or []
    line_list, skipped = [], []

    def point(p):
        return {"name": str(p.get("name", "")), "lon": float(p["lon"]), "lat": float(p["lat"]), "poiId": str(p.get("poi_id", ""))}

    prev_hotel = None
    for di, day in enumerate(days):
        pts = []
        if di == 0 and origin:
            pts.append(origin)
        elif di > 0:
            # 每天从「前一晚住的酒店」出发：优先前一天的 hotel 条目，否则用前一晚的 base
            start = prev_hotel if has_coord(prev_hotel) else bases[di][0]
            if has_coord(start):
                pts.append(start)
        items = day.get("items") or []
        pts += [it for it in items if it.get("type") in ("poi", "meal", "hotel") and has_coord(it)]
        day_hotels = [it for it in items if it.get("type") == "hotel" and has_coord(it)]
        # 当天写了 base 时以它为准（多城市行程）；否则沿用当天最后一个 hotel 条目
        prev_hotel = day.get("base") if has_coord(day.get("base")) else (day_hotels[-1] if day_hotels else None)
        night = day.get("base") if has_coord(day.get("base")) else None
        if night:
            # 多城市行程：当天以当晚入住的酒店结束
            pts.append(night)
        if di == len(days) - 1 and ret:
            pts.append(ret)
        def key_of(p):
            return p.get("poi_id") or f"{p.get('name')}@{p['lon']},{p['lat']}"

        seen, out = set(), []
        for p in pts:
            key = key_of(p)
            if key in seen:
                continue
            seen.add(key)
            if not p.get("poi_id"):
                skipped.append(f"Day{di + 1} {p.get('name', '')}")
                continue
            out.append(point(p))
        # 当天以回酒店结束时，终点保留酒店（中间重复出现的酒店已去重）
        last = pts[-1] if pts else None
        if last and (last.get("type") == "hotel" or last is night) and last.get("poi_id") and out and out[-1]["poiId"] != last["poi_id"]:
            out.append(point(last))
        title = f"Day{di + 1}" + (f" · {day['theme']}" if day.get("theme") else "")
        line_list.append({"title": title, "pointInfoList": out})
    return {"orgName": str(data.get("title", "")), "lineList": line_list}, skipped


FARE_MODES = ("taxi", "transit")  # 这两种路段要有 fare_yuan
PLACEHOLDER_RE = re.compile(r"待定|待选|待查|待确认|未知|不详|暂无|以.{0,8}为准|自行查询")
FREE_RE = re.compile(r"免费|免票|免门票|不收费|0\s*元|¥\s*0(?!\d)")


def price_problem(value) -> str | None:
    """价格字段是否算"查到了"：数字、带数字的文本、或明确写免费才算。返回问题描述或 None。"""
    if is_num(value):
        return None
    if value is None or (isinstance(value, str) and not value.strip()):
        return "缺价格"
    text = str(value)
    if FREE_RE.search(text):
        return None
    if re.search(r"\d", text) and not PLACEHOLDER_RE.fullmatch(text.strip()):
        return None
    if "已查" in text:  # 例如 "未公开（已查：同程、高德、官网）"：已尽力查过，降级为提示
        return CHECKED_NOTE
    return f"价格是占位文字「{text}」"


CHECKED_NOTE = "未查到公开价（已注明查询范围）"


def price_warning(where: str, problem: str, hint: str) -> str:
    if problem == CHECKED_NOTE:
        return f"提示 · {where}: {problem}"
    return f"缺价格 · {where}: {problem}，{hint}"


def headcount(data) -> int:
    tr = data.get("travelers") or {}
    n = sum(int(tr.get(k) or 0) for k in ("adults", "children", "elderly"))
    return n or 0


# ---------------------------------------------------------------- validate

def validate(data: dict, base_dir: Path):
    errors, warnings = [], []

    for key in ("title", "city", "start_date", "days"):
        if not data.get(key):
            errors.append(f"缺少顶层字段 `{key}`")
    if errors:
        return errors, warnings

    start = parse_date(data["start_date"])
    if not start:
        errors.append("`start_date` 不是 YYYY-MM-DD 格式")
    pace = data.get("pace", "normal")
    if pace not in PACE_LIMITS:
        warnings.append(f"未知节奏 `{pace}`，按 normal 校验")
        pace = "normal"
    limits = PACE_LIMITS[pace]

    if not isinstance(data["days"], list):
        errors.append("`days` 必须是数组")
        return errors, warnings

    for ti, t in enumerate(data.get("transport") or []):
        tag = f"transport[{ti}] {t.get('label', '')}"
        if t.get("mode") in TOLL_MODES:
            if not (has_coord(t.get("from")) and has_coord(t.get("to"))):
                errors.append(f"{tag}: 自驾大交通需要 `from`/`to`（含 name、lon、lat）")
            if not is_num(t.get("toll_yuan")):
                warnings.append(f"{tag}: 自驾段未查询过路费，运行 route_cost.py 后填 `toll_yuan`")
        else:
            p = price_problem(t.get("price"))
            if p:
                warnings.append(price_warning(tag, p, "按 references/pricing.md「大交通」查询顺序补上 `price`"))

    # 住宿：顶层 base 和每天的 base 都要有价格和坐标（坐标是每天首末段导航链接的起终点）
    checked = set()
    for where, b in [("住宿", data.get("base"))] + [(f"Day{i + 1} 住宿", d.get("base")) for i, d in enumerate(data["days"]) if isinstance(d, dict)]:
        if not b or id(b) in checked:
            continue
        checked.add(id(b))
        if not isinstance(b, dict):
            errors.append(f"{where}: `base` 必须是对象 {{name, lon, lat, poi_id, price, ...}}")
            continue
        p = price_problem(b.get("price"))
        if p:
            warnings.append(price_warning(f"{where}「{b.get('name', '')}」", p, "按 references/pricing.md「酒店」查询顺序补上 `price`"))
        if not has_coord(b):
            warnings.append(f"{where}「{b.get('name', '')}」缺坐标：当天首末段导航链接没有起终点，用 maps_text_search + maps_search_detail 补 lon/lat")
    if per_day_lodging(data):
        days_all = data["days"]
        missing = [f"Day{i + 1}" for i, d in enumerate(days_all[:-1]) if isinstance(d, dict) and not (d.get("base") or data.get("base"))]
        if missing:
            warnings.append(f"{'、'.join(missing)} 没有住宿：多城市行程给每晚写 `days[].base`（最后一天返程可不写）")
    bases = day_bases(data)

    for bi, b in enumerate((data.get("budget") or {}).get("items") or []):
        if not is_num(b.get("amount")):
            p = CHECKED_NOTE if "已查" in str(b.get("note", "")) else "金额为空"
            warnings.append(price_warning(f"预算「{b.get('item', bi)}」", p, "查到对应价格后填数字 `amount`；确实查不到时在 note 里写明「已查：…」"))

    for di, day in enumerate(data["days"]):
        tag = f"Day{di + 1}"
        d = parse_date(day.get("date"))
        if not d:
            errors.append(f"{tag}: `date` 缺失或格式错误")
        elif start and d != start + dt.timedelta(days=di):
            warnings.append(f"{tag}: 日期 {d} 与 start_date 推算的 {start + dt.timedelta(days=di)} 不一致")

        items = day.get("items") or []
        if not items:
            errors.append(f"{tag}: `items` 为空")
            continue

        prev_timed = None
        pending_leg = None
        poi_count = 0
        first_start = last_end = None

        for ii, it in enumerate(items):
            t = it.get("type")
            name = it.get("name") or it.get("text") or f"第 {ii + 1} 项"
            where = f"{tag} · {name}"

            if t not in ("poi", "meal", "hotel", "leg", "note"):
                errors.append(f"{where}: 未知类型 `{t}`")
                continue

            if t == "leg":
                lw = f"{tag} 第 {ii + 1} 项 leg"
                if it.get("mode") not in MODE_LABEL:
                    errors.append(f"{lw}: mode 必须是 {'/'.join(MODE_LABEL)}")
                if not is_num(it.get("duration_s")):
                    errors.append(f"{lw}: 缺少数字 `duration_s`")
                elif it["duration_s"] / 60 > limits["max_leg"]:
                    warnings.append(f"{lw}: 单段 {fmt_dur(it['duration_s'])}，超过{PACE_LABEL[pace]}节奏上限 {limits['max_leg']} 分钟")
                a, b = leg_endpoints(items, ii, *bases[di])
                if not (a and b):
                    warnings.append(f"{lw}: 找不到前后坐标点，无法生成导航链接（检查 base 或前后条目坐标）")
                if needs_toll(it) and not is_num(it.get("toll_yuan")):
                    warnings.append(f"{lw}: {MODE_LABEL[it['mode']][1]}段未查询过路费，运行 route_cost.py 后填 `toll_yuan`")
                if it.get("mode") in FARE_MODES and not is_num(it.get("fare_yuan")):
                    how = "route_cost.py 驾车模式的 taxi_cost_yuan" if it["mode"] == "taxi" else "route_cost.py --mode transit 的 fare_yuan"
                    warnings.append(f"缺价格 · {lw}: {MODE_LABEL[it['mode']][1]}段缺费用，用 {how} 填 `fare_yuan`")
                pending_leg = it
                continue

            s, e = it.get("start"), it.get("end")
            if t in ("poi", "meal") and not (s and e):
                errors.append(f"{where}: 需要 `start` 和 `end`")
            for label, v in (("start", s), ("end", e)):
                if v and not TIME_RE.match(str(v)):
                    errors.append(f"{where}: `{label}`={v} 不是 HH:MM")
            if s and e and TIME_RE.match(s) and TIME_RE.match(e) and to_min(e) <= to_min(s):
                errors.append(f"{where}: end {e} 不晚于 start {s}")

            if t in ("poi", "meal"):
                if not has_coord(it):
                    errors.append(f"{where}: 缺少数字坐标 `lon`/`lat`")
                if not it.get("poi_id"):
                    warnings.append(f"{where}: 缺 `poi_id`，生成高德行程卡时会被跳过")
            if t == "poi":
                poi_count += 1
                if "photo" not in it:
                    warnings.append(f"{where}: 缺配图 `photo`：用 maps_search_detail 的 photo 字段补上；高德确实没有图时写 \"photo\": \"\" 表示已查过")
                elif it["photo"] and not photo_url(it["photo"]):
                    warnings.append(f"{where}: `photo` 不是 http(s) 图片地址，渲染时会跳过")
            if t in ("poi", "meal"):
                p = price_problem(it.get("cost"))
                if p:
                    kind = "门票" if t == "poi" else "人均"
                    sec = "景点门票" if t == "poi" else "餐饮"
                    warnings.append(price_warning(where, f"{kind}{p}" if p != CHECKED_NOTE else p, f"按 references/pricing.md「{sec}」查询顺序补上 `cost`"))

            ranges = open_ranges(str(it.get("open_time") or ""))
            if s and e and TIME_RE.match(s) and TIME_RE.match(e) and ranges:
                fit = next((r for r in ranges if r[0] <= to_min(s) and to_min(e) <= r[1]), None)
                if fit is None:
                    warnings.append(f"{where}: {s}-{e} 不在营业时间 {it['open_time']} 的任一时段内")
                elif t == "poi" and to_min(e) > fit[1] - 30:
                    warnings.append(f"{where}: 离开 {e} 晚于关门前 30 分钟（{it['open_time']}）")
            if d and t in ("poi", "meal"):
                text = f"{it.get('opentime2', '')} {it.get('open_time', '')}"
                if d.weekday() in closed_weekdays(text):
                    errors.append(f"{where}: 当天是{WEEKDAY[d.weekday()]}，营业信息显示闭馆（{text.strip()}）")

            if s and TIME_RE.match(s):
                if first_start is None:
                    first_start = to_min(s)
                if prev_timed is not None:
                    p_end = prev_timed.get("end") or prev_timed.get("start")
                    if p_end and TIME_RE.match(p_end):
                        gap = to_min(s) - to_min(p_end)
                        if gap < 0:
                            errors.append(f"{where}: 开始 {s} 早于上一项「{prev_timed.get('name') or prev_timed.get('text')}」结束 {p_end}")
                        elif pending_leg and is_num(pending_leg.get("duration_s")) and pending_leg["duration_s"] / 60 > gap:
                            warnings.append(f"{where}: 路程需 {fmt_dur(pending_leg['duration_s'])}，但与上一项间隔只有 {gap} 分钟")
                        if pending_leg is None and t in ("poi", "meal", "hotel") and prev_timed.get("type") in ("poi", "meal", "hotel"):
                            warnings.append(f"{where}: 与上一项「{prev_timed.get('name')}」之间缺少 `leg`")
                prev_timed = it
                pending_leg = None
            end_v = e or s
            if end_v and TIME_RE.match(end_v):
                last_end = to_min(end_v)

        if poi_count > limits["max_pois"]:
            warnings.append(f"{tag}: {poi_count} 个景点，超过{PACE_LABEL[pace]}节奏上限 {limits['max_pois']} 个")
        if first_start is not None and last_end is not None and last_end - first_start > limits["max_span"]:
            span = last_end - first_start
            warnings.append(f"{tag}: 全天跨度 {span // 60} 小时 {span % 60} 分，超过{PACE_LABEL[pace]}节奏建议")

    uri = (data.get("amap") or {}).get("personal_map_uri")
    if uri and not str(uri).startswith("amapuri://"):
        warnings.append("amap.personal_map_uri 不是 amapuri:// 开头，可能不是 maps_schema_personal_map 的返回值")

    # 行程卡起终点：出发地、返程目的地必须有坐标和 poi_id，否则行程卡里会缺这两个点
    origin, ret = trip_endpoints(data)
    if data.get("transport") or data.get("origin"):
        if not origin:
            warnings.append("缺少出发地坐标：在顶层 `origin` 或去程 transport 的 `from` 里写 {name, lon, lat, poi_id}，否则行程卡没有出发点")
        elif not origin.get("poi_id"):
            warnings.append(f"出发地「{origin.get('name')}」缺 `poi_id`，行程卡会漏掉出发点：用 maps_text_search 查到该地点后补上")
        if ret and not ret.get("poi_id"):
            warnings.append(f"返程目的地「{ret.get('name')}」缺 `poi_id`，行程卡会漏掉终点：用 maps_text_search 查到该地点后补上")

    for f in data.get("chengxin_md") or []:
        if not (base_dir / f).is_file():
            warnings.append(f"chengxin_md 文件不存在: {f}")

    return errors, warnings


# ---------------------------------------------------------------- render

def leg_line(leg, a, b) -> str:
    icon, label = MODE_LABEL.get(leg.get("mode"), ("➡️", leg.get("mode", "")))
    parts = [x for x in (fmt_dist(leg.get("distance_m")), fmt_dur(leg.get("duration_s"))) if x]
    line = f"  - {icon} {label} {' · '.join(parts)}"
    if leg.get("mode") in TOLL_MODES and is_num(leg.get("toll_yuan")):
        if leg["toll_yuan"] > 0:
            roads = "、".join(leg.get("toll_roads") or [])
            line += f" · 🛣 高速费 ¥{leg['toll_yuan']:g}" + (f"（{roads}）" if roads else "")
        elif leg.get("mode") == "driving":
            line += " · 无高速费"
    if is_num(leg.get("fare_yuan")):
        if leg.get("mode") == "taxi":
            line += f" · 💴 打车约 ¥{leg['fare_yuan']:g}"
        elif leg.get("mode") == "transit":
            line += f" · 💴 票价 ¥{leg['fare_yuan']:g}/人"
    if leg.get("note"):
        line += f"，{md_text(leg['note'])}"
    if a and b:
        line += f" ｜ [🧭 导航：{link_label(a.get('name'))} → {link_label(b.get('name'))}]({nav_url(a, b, leg.get('mode'), leg.get('policy'))})"
    return line


def lodging_text(b) -> str:
    extra = "，".join(md_text(x) for x in (b.get("address"), b.get("price"), b.get("note")) if x)
    name = md_text(b.get("name", ""))
    if has_coord(b):
        name = f"[{link_label(b.get('name'))}]({marker_url(b)})"
    if b.get("booking_url"):
        name += f" [同程预订]({b['booking_url']})"
    return name + (f"（{extra}）" if extra else "")


def render_md(data: dict, base_dir: Path, bad_photos=frozenset()):
    L = []
    pace = data.get("pace", "normal")
    base = data.get("base")
    days = data["days"]
    bases = day_bases(data)
    per_day = per_day_lodging(data)
    L.append(f"# {md_text(data['title'])}")
    meta = [f"📍 {md_text(data['city'])}", f"📅 {data['start_date']} 起 {len(days)} 天", f"🧭 {PACE_LABEL.get(pace, pace)}节奏"]
    tr = data.get("travelers") or {}
    who = [f"{tr[k]} {lab}" for k, lab in (("adults", "成人"), ("children", "儿童"), ("elderly", "长者")) if tr.get(k)]
    if who:
        meta.append("👥 " + " · ".join(who))
    total_leg = sum(it.get("duration_s", 0) for d in days for it in d.get("items") or [] if it.get("type") == "leg" and is_num(it.get("duration_s")))
    if total_leg:
        meta.append(f"⏱ 市内路程合计 {fmt_dur(total_leg)}")
    L.append(" ｜ ".join(meta))
    L.append("")

    uri = (data.get("amap") or {}).get("personal_map_uri")
    if uri:
        # amapuri:// 不是 http(s) 链接，多数 Markdown 阅读器和聊天客户端会拦截点击，所以不做成 Markdown 链接。
        # 也不放代码块：复制时会把 ``` 和 text 一起带走。单独成段的纯文本，选中复制最干净。
        L.append("### 📲 整条行程导入手机高德")
        L.append("")
        L.append("1. 复制下面这一整行（不要直接点）：")
        L.append("")
        L.append(str(uri).strip())
        L.append("")
        L.append("2. 在手机上打开系统浏览器（Safari、Chrome 等，不要用微信、QQ 内置浏览器），粘贴到地址栏后前往。")
        L.append("3. 浏览器提示「在高德地图中打开」时选允许，进入后点「保存到我的行程」。")
        L.append("")
        payload, _ = build_personal_map(data)
        L.append("行程卡包含的站点：")
        for line in payload["lineList"]:
            L.append(f"- {md_text(line['title'])}：{' → '.join(md_text(p['name']) for p in line['pointInfoList'])}")
        L.append("")
    L.append("> 🧭 每段路程后面的「导航」链接会直接打开高德 App 的路线规划（未安装则打开网页版）；微信、QQ 内置浏览器可能拦截，请用系统浏览器打开。")
    L.append("")

    for a in data.get("alerts") or []:
        L.append(f"> {'⚠️' if a.get('level') == 'warn' else 'ℹ️'} {md_text(a.get('text', ''))}")
        L.append("")  # 每条提醒单独成段，避免相邻引用合并成一段

    if data.get("transport") or base or per_day:
        L.append("## 交通与住宿")
        for t in data.get("transport") or []:
            line = f"- **{md_text(t.get('direction', ''))}**：{md_text(t.get('label', ''))}"
            if t.get("depart") or t.get("arrive"):
                line += f"（{t.get('depart', '')} → {t.get('arrive', '')}）"
            facts = [x for x in (fmt_dist(t.get("distance_m")), fmt_dur(t.get("duration_s"))) if x]
            if facts:
                line += " " + " · ".join(facts)
            if t.get("mode") in TOLL_MODES and is_num(t.get("toll_yuan")):
                roads = "、".join(t.get("toll_roads") or [])
                line += f" · 🛣 高速费 ¥{t['toll_yuan']:g}" + (f"（{roads}）" if roads else "")
            if t.get("price"):
                line += f" {md_text(t['price'])}"
            if t.get("mode") in NAV_MODE and has_coord(t.get("from")) and has_coord(t.get("to")):
                line += f" ｜ [🧭 导航]({nav_url(t['from'], t['to'], t['mode'], t.get('policy'))})"
            L.append(line)
        if per_day:
            # 多城市行程：按晚列出，连续几晚住同一家合并成一行
            groups = []
            for i, b in lodging_nights(data):
                same = groups and (groups[-1][1].get("poi_id") or groups[-1][1].get("name")) == (b.get("poi_id") or b.get("name"))
                if same and groups[-1][0][-1] == i - 1:
                    groups[-1][0].append(i)
                else:
                    groups.append(([i], b))
            for idxs, b in groups:
                nights = f"第 {idxs[0] + 1} 晚" if len(idxs) == 1 else f"第 {idxs[0] + 1}–{idxs[-1] + 1} 晚"
                dates = [days[i].get("date", "") for i in idxs]
                when = dates[0] if len(dates) == 1 else f"{dates[0]} 起 {len(dates)} 晚"
                L.append(f"- **住宿 · {nights}**（{md_text(when)}）：{lodging_text(b)}")
        elif base:
            L.append(f"- **住宿**：{lodging_text(base)}")
        L.append("")

    weather = {w.get("date"): w for w in data.get("weather") or []}
    for di, day in enumerate(days):
        d = parse_date(day.get("date"))
        wk = WEEKDAY[d.weekday()] if d else ""
        head = f"## Day {di + 1} · {day.get('date', '')} {wk}"
        if day.get("theme"):
            head += f" · {md_text(day['theme'])}"
        L.append(head)
        w = weather.get(day.get("date"))
        if w:
            L.append(f"🌤 {md_text(w.get('day', ''))}{' / ' + md_text(w['night']) if w.get('night') else ''} {md_text(w.get('temp', ''))}")
            L.append("")
        if per_day and day.get("base"):
            L.append(f"🏨 今晚住：{lodging_text(day['base'])}")
            L.append("")
        items = day.get("items") or []
        for ii, it in enumerate(items):
            t = it.get("type")
            if t == "leg":
                a, b = leg_endpoints(items, ii, *bases[di])
                L.append(leg_line(it, a, b))
                continue
            if t == "note":
                L.append(f"- {it.get('start', '') + ' ' if it.get('start') else ''}📝 {md_text(it.get('text', ''))}")
                continue
            tm = it.get("start", "") + (f"–{it['end']}" if it.get("end") else "")
            name = md_text(it.get("name", ""))
            if has_coord(it):
                name = f"[{link_label(it.get('name'))}]({marker_url(it)})"
            facts = [x for x in (
                f"★{it['rating']}" if it.get("rating") else "",
                md_text(it.get("open_time", "")),
                (f"{'门票' if t == 'poi' else '人均' if t == 'meal' else '房价'} {md_text(it['cost'])}") if it.get("cost") not in (None, "") else "",
                " ".join(md_text(x) for x in it.get("tags") or []),
            ) if x]
            line = f"- **{tm}** {TYPE_LABEL.get(t, '')}｜{name}"
            if facts:
                line += f"（{' · '.join(facts)}）"
            L.append(line)
            pic = photo_url(it.get("photo")) if t == "poi" else None
            if pic and pic not in bad_photos:
                L.append("")
                L.append(f"  ![{link_label(it.get('name'))}]({pic})")
                L.append("")
            if it.get("desc"):
                L.append(f"  {md_text(it['desc'])}")
            if it.get("alt"):
                L.append(f"  备选：{md_text(it['alt'])}")
            if it.get("booking_url"):
                L.append(f"  [同程预订]({it['booking_url']})")
        L.append("")

    # 高速费
    rows = toll_rows(data)
    known = [r[:4] for r in rows if is_num(r[3].get("toll_yuan"))]
    unknown = [r[:4] for r in rows if not is_num(r[3].get("toll_yuan")) and r[4]]
    toll_total = sum(r[3]["toll_yuan"] for r in known)
    paid = [r for r in known if r[3]["toll_yuan"] > 0]
    if paid or unknown:
        L.append("## 高速费用")
        L.append("| 日期 | 路段 | 收费道路 | 收费里程 | 费用 |")
        L.append("| --- | --- | --- | --- | --- |")
        for lab, a, b, lg in paid:
            seg = f"{md_text((a or {}).get('name', '?'))} → {md_text((b or {}).get('name', '?'))}"
            L.append(f"| {md_text(lab)} | {seg} | {md_text('、'.join(lg.get('toll_roads') or []))} | {fmt_dist(lg.get('toll_distance_m'))} | ¥{lg['toll_yuan']:g} |")
        for lab, a, b, lg in unknown:
            seg = f"{md_text((a or {}).get('name', '?'))} → {md_text((b or {}).get('name', '?'))}"
            L.append(f"| {md_text(lab)} | {seg} |  |  | 未查询 |")
        free = len(known) - len(paid)
        L.append(f"| **合计** | {'另有 ' + str(free) + ' 段无高速费' if free else ''} |  |  | **¥{toll_total:g}**{'（不含未查询段）' if unknown else ''} |")
        L.append("")
        L.append("<sub>按 7 座及以下小客车计费，来自高德驾车路线规划；节假日免费通行、ETC 折扣未计入。打车段的高速费由乘客承担。</sub>")
        L.append("")

    budget = data.get("budget") or {}
    b_items = list(budget.get("items") or [])
    if toll_total > 0:
        n = headcount(data)
        if budget.get("per_person") and n > 1:
            b_items.append({"item": "高速费", "amount": round(toll_total / n, 1), "note": f"整车 ¥{toll_total:g}，按 {n} 人分摊", "source": "高德驾车路线"})
        else:
            b_items.append({"item": "高速费", "amount": toll_total, "note": "整车", "source": "高德驾车路线"})

    # 市内打车（整车计价）与公共交通（每人票价）：从各段 fare_yuan 自动汇总
    legs = [it for d in days for it in d.get("items") or [] if it.get("type") == "leg"]
    taxi = [lg["fare_yuan"] for lg in legs if lg.get("mode") == "taxi" and is_num(lg.get("fare_yuan"))]
    transit = [lg["fare_yuan"] for lg in legs if lg.get("mode") == "transit" and is_num(lg.get("fare_yuan"))]
    n = headcount(data) or 1
    if taxi:
        t_sum = sum(taxi)
        if budget.get("per_person") and n > 1:
            b_items.append({"item": "市内打车", "amount": round(t_sum / n, 1), "note": f"{len(taxi)} 段，整车 ¥{t_sum:g}，按 {n} 人分摊（一车坐得下时）", "source": "高德打车估价"})
        else:
            b_items.append({"item": "市内打车", "amount": t_sum, "note": f"{len(taxi)} 段，整车", "source": "高德打车估价"})
    if transit:
        p_sum = sum(transit)
        if budget.get("per_person"):
            b_items.append({"item": "公共交通", "amount": p_sum, "note": f"{len(transit)} 段", "source": "高德公交票价"})
        else:
            b_items.append({"item": "公共交通", "amount": p_sum * n, "note": f"{len(transit)} 段 × {n} 人", "source": "高德公交票价"})
    if b_items:
        cur = budget.get("currency", "CNY")
        L.append("## 预算" + ("（人均）" if budget.get("per_person") else ""))
        L.append("| 项目 | 金额 | 说明 |")
        L.append("| --- | --- | --- |")
        total, pending = 0.0, False
        for b in b_items:
            amt = b.get("amount")
            if is_num(amt):
                total += amt
                amt_s = f"{amt:,.0f} {cur}" if float(amt).is_integer() else f"{amt:,.1f} {cur}"
            else:
                pending = True
                amt_s = "未查到公开价" if "已查" in str(b.get("note", "")) else "缺价格"
            note = "；".join(md_text(x) for x in (b.get("note"), b.get("source")) if x)
            L.append(f"| {md_text(b.get('item', ''))} | {amt_s} | {note} |")
        L.append(f"| **合计** | **{total:,.0f} {cur}** | {'不含未查到价格的项' if pending else ''} |")
        L.append("")

    for key, title in (("packing", "行李清单"), ("tips", "实用提示"), ("assumptions", "规划假设")):
        if data.get(key):
            L.append(f"## {title}")
            L.extend(f"- {md_text(x)}" for x in data[key])
            L.append("")

    for f in data.get("chengxin_md") or []:
        p = base_dir / f
        if p.is_file():
            L.append("---")
            L.append("")
            L.append(p.read_text(encoding="utf-8").rstrip())
            L.append("")

    src = data.get("sources") or {}
    tools = "、".join(src.get("tools") or []) or "高德地图 / 同程旅行"
    notes = src.get("notes", "")
    if isinstance(notes, list):
        notes = "；".join(str(n).rstrip("。") for n in notes if n)
    L.append(f"<sub>数据来源：{md_text(tools)}；抓取时间 {md_text(src.get('fetched_at', ''))}。价格、余票与营业时间以官方实时信息为准。{md_text(notes)}</sub>")
    md = "\n".join(L).rstrip() + "\n"
    return md, {"total_yuan": toll_total, "legs": len(paid), "unknown_legs": len(unknown)}


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description="校验行程 JSON 并渲染为 Markdown")
    ap.add_argument("input", help="itinerary.json 路径")
    ap.add_argument("--check-only", action="store_true", help="只校验，不生成文件")
    ap.add_argument("--out-dir", help="输出目录，默认与输入文件同目录")
    ap.add_argument("--personal-map-payload", action="store_true",
                    help="只输出 maps_schema_personal_map 的入参 JSON（含出发地、返程目的地），不渲染")
    ap.add_argument("--check-photos", action="store_true",
                    help="联网检查每张景点配图能否打开，打不开的从 Markdown 中省略（默认不联网）")
    args = ap.parse_args()

    src = Path(args.input)
    result = {"ok": False, "errors": [], "warnings": [], "markdown": None, "tolls": None}
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        result["errors"].append(f"读取 JSON 失败: {e}")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    if args.personal_map_payload:
        payload, skipped = build_personal_map(data)
        print(json.dumps({"ok": not skipped, "skipped_no_poi_id": skipped, "payload": payload}, ensure_ascii=False, indent=2))
        return 0 if not skipped else 1

    errors, warnings = validate(data, src.parent)
    bad_photos = set()
    if args.check_photos:
        for di, day in enumerate(data.get("days") or []):
            for it in day.get("items") or []:
                pic = photo_url(it.get("photo")) if it.get("type") == "poi" else None
                if pic and pic not in bad_photos and not check_photo(pic):
                    bad_photos.add(pic)
                    warnings.append(f"Day{di + 1} · {it.get('name')}: 配图打不开，已从 Markdown 中省略：{pic}")
    result["errors"], result["warnings"] = errors, warnings
    if errors or args.check_only:
        result["ok"] = not errors
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if errors else 0

    md, tolls = render_md(data, src.parent, bad_photos)
    out_dir = Path(args.out_dir) if args.out_dir else src.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / f"{safe_filename(data['title'])}.md"
    md_path.write_text(md, encoding="utf-8")

    result.update(ok=True, markdown=str(md_path.resolve()), tolls=tolls)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
