#!/usr/bin/env python3
"""rail.py - 12306 unified CLI.

Native commands (no login, requests only):
  stations  station / city lookup, city -> all stations
  search    remaining tickets with every seat column, 复兴号/智能动车组 flags,
            time/type/seat/model filters
  route     stop list by train code (no from/to needed)

Delegated commands (need an installed workbuddyskills 12306-train-assistant):
  book, transfer, transfer-book, waitlist, waitlist-cancel, waitlist-pay,
  orders, passengers, login, qr-login, status, pay

Nothing in this file forbids using other tools or sources; it exists so the
capabilities the three upstream skills implement can be used from one place.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

try:
    import requests
except ModuleNotFoundError:  # pragma: no cover - environment guard
    sys.stderr.write(
        "缺少 Python 依赖 requests。安装：python3 -m pip install requests\n"
    )
    raise SystemExit(2)

BASE = "https://kyfw.12306.cn"
TZ = ZoneInfo("Asia/Shanghai")
HOME_URL = "https://www.12306.cn/index/"
STATION_JS_FALLBACK = "https://kyfw.12306.cn/otn/resources/js/framework/station_name.js"

DATA_DIR = Path(
    os.environ.get("RAIL12306_HOME") or Path.home() / ".local" / "share" / "12306-skill"
).expanduser()
CACHE_DIR = Path(
    os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
).expanduser() / "12306-rail"
CONFIG_FILE = Path(
    os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
).expanduser() / "rail12306" / "config.json"

STATION_TTL = 7 * 24 * 3600
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

# 12306 leftTicket row layout, taken from the official frontend mapping
# (queryLeftTicket_end_js.js assigns queryLeftNewDTO.* = da[i]).
SEAT_COLUMNS = [
    ("swz", "商务", 32),
    ("tz", "特等", 25),
    ("gg", "优选", 20),
    ("zy", "一等", 31),
    ("ze", "二等", 30),
    ("gr", "高卧", 21),
    ("dw", "动卧", 33),
    ("rw", "软卧", 23),
    ("yw", "硬卧", 28),
    ("rz", "软座", 24),
    ("yz", "硬座", 29),
    ("wz", "无座", 26),
]

SEAT_ALIASES = {
    "swz": "swz", "商务": "swz", "商务座": "swz", "9": "swz",
    "tz": "tz", "特等": "tz", "特等座": "tz", "p": "tz",
    "gg": "gg", "优选": "gg", "优选一等": "gg", "优选一等座": "gg", "d": "gg",
    "zy": "zy", "一等": "zy", "一等座": "zy", "m": "zy",
    "ze": "ze", "二等": "ze", "二等座": "ze", "o": "ze",
    "gr": "gr", "高软": "gr", "高卧": "gr", "高级软卧": "gr", "高级动卧": "gr", "6": "gr", "a": "gr",
    "dw": "dw", "动卧": "dw", "f": "dw",
    "rw": "rw", "软卧": "rw", "一等卧": "rw", "4": "rw", "i": "rw",
    "yw": "yw", "硬卧": "yw", "二等卧": "yw", "3": "yw", "j": "yw",
    "rz": "rz", "软座": "rz", "2": "rz",
    "yz": "yz", "硬座": "yz", "1": "yz",
    "wz": "wz", "无座": "wz", "w": "wz",
}

MODEL_ALIASES = {
    "f": "复兴号", "复兴": "复兴号", "复兴号": "复兴号",
    "s": "智能动车组", "智能": "智能动车组", "智能动车": "智能动车组",
    "智能动车组": "智能动车组",
    "q": "静音车厢", "静音": "静音车厢", "静音车厢": "静音车厢",
    "r": "温馨动卧", "温卧": "温馨动卧", "温馨动卧": "温馨动卧",
    "d": "动感号", "动感": "动感号", "动感号": "动感号",
    "p": "支持选铺", "选铺": "支持选铺", "支持选铺": "支持选铺",
    "l": "老年优惠", "老年": "老年优惠", "老年优惠": "老年优惠",
}

MODEL_SHORT = {
    "智能动车组": "智动",
    "复兴号": "复兴",
    "静音车厢": "静音",
    "温馨动卧": "温卧",
    "动感号": "动感",
    "支持选铺": "选铺",
    "老年优惠": "老年",
}

PRICE_LABELS = {
    "9": "商务座", "A9": "商务座/特等座", "P": "特等座", "D": "优选一等座",
    "M": "一等座", "O": "二等座", "S": "二等包座", "6": "高级软卧",
    "A": "高级动卧", "4": "软卧", "F": "动卧", "I": "一等卧",
    "3": "硬卧", "J": "二等卧", "2": "软座", "1": "硬座",
    "W": "无座", "WZ": "无座",
}

SEAT_TYPE_NAMES = {
    "9": "商务座", "P": "特等座", "D": "优选一等座", "M": "一等座",
    "O": "二等座", "S": "二等包座", "6": "高级软卧", "A": "高级动卧",
    "4": "软卧", "I": "一等卧", "F": "动卧", "3": "硬卧", "J": "二等卧",
    "2": "软座", "1": "硬座", "W": "无座", "H": "其他",
}

ENDPOINTS = ["queryG", "queryZ", "queryA", "queryO"]


class RailError(RuntimeError):
    pass


# ---------------------------------------------------------------- utilities

def today() -> dt.date:
    return dt.datetime.now(TZ).date()


def normalize_date(value: str | None) -> str:
    if not value:
        return today().isoformat()
    text = value.strip()
    offsets = {
        "今天": 0, "今日": 0, "tomorrow": 1, "明天": 1, "后天": 2,
        "大后天": 3, "昨天": -1, "t": 0,
    }
    if text in offsets:
        return (today() + dt.timedelta(days=offsets[text])).isoformat()
    m = re.fullmatch(r"\+(\d+)", text)
    if m:
        return (today() + dt.timedelta(days=int(m.group(1)))).isoformat()
    canonical = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if canonical:
        text = f"{int(canonical.group(1)):04d}-{int(canonical.group(2)):02d}-{int(canonical.group(3)):02d}"
    try:
        parsed = dt.date.fromisoformat(text)
    except ValueError:
        raise RailError(f"日期格式无效: {value!r}，需要 YYYY-MM-DD 或 今天/明天/后天/+N")
    if parsed < today():
        raise RailError(f"日期 {parsed} 早于今天 {today()}，12306 余票接口只查今天及以后")
    return parsed.isoformat()


def display_width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def pad(text: str, width: int, align: str = "left") -> str:
    gap = max(0, width - display_width(text))
    if align == "right":
        return " " * gap + text
    return text + " " * gap


def clip_display(text: str, width: int) -> str:
    if display_width(text) <= width:
        return text
    out: list[str] = []
    used = 0
    for ch in text:
        w = 2 if unicodedata.east_asian_width(ch) in "WF" else 1
        if used + w > width - 1:
            break
        out.append(ch)
        used += w
    return "".join(out) + "…"


def new_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "zh-CN,zh-Hans;q=0.9",
        "X-Requested-With": "XMLHttpRequest",
    })
    return session


def minutes_of(hhmm: str) -> int | None:
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", (hhmm or "").strip())
    if not m:
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


def parse_duration(text: str) -> int:
    """'2h' / '90m' / '1h30m' -> minutes."""
    raw = text.strip().lower()
    m = re.fullmatch(r"(?:(\d+(?:\.\d+)?)h)?(?:(\d+)m)?", raw)
    if not m or not raw:
        raise RailError(f"时长格式无效: {text!r}，示例 2h / 90m / 1h30m")
    hours = float(m.group(1) or 0)
    mins = int(m.group(2) or 0)
    if hours == 0 and mins == 0:
        raise RailError(f"时长格式无效: {text!r}")
    return int(hours * 60) + mins


def parse_time_range(text: str | None) -> tuple[int, int] | None:
    if not text:
        return None
    raw = text.strip().replace("：", ":")
    if "-" not in raw:
        point = minutes_of(raw)
        if point is None:
            raise RailError(f"时间格式无效: {text!r}，示例 06:00-12:00 / 18:00- / -18:00")
        return point, point
    left, right = raw.split("-", 1)
    lo = minutes_of(left) if left.strip() else 0
    hi = minutes_of(right) if right.strip() else 24 * 60
    if lo is None or hi is None or lo > hi:
        raise RailError(f"时间范围无效: {text!r}")
    return lo, hi


# ---------------------------------------------------------------- stations

def load_station_cache(force: bool = False) -> dict[str, Any]:
    path = CACHE_DIR / "stations.json"
    if not force and path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if time.time() - payload.get("ts", 0) < STATION_TTL and payload.get("stations"):
                return payload
        except Exception:
            pass
    payload = build_station_cache()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return payload


def fetch_station_script(session: requests.Session) -> str:
    try:
        html = session.get(HOME_URL, timeout=20).text
    except Exception:
        html = ""
    candidates: list[str] = []
    for pattern in (
        r"\./script/core/common/station_name[^\"']*\.js",
        r"station_name\.js\?station_version=[\d.]+",
        r"/otn/resources/js/framework/station_name\.js",
    ):
        m = re.search(pattern, html)
        if m:
            candidates.append(m.group(0))
    candidates.append(STATION_JS_FALLBACK)
    last: Exception | None = None
    for candidate in candidates:
        url = candidate if candidate.startswith("http") else urljoin("https://www.12306.cn/index/", candidate.lstrip("./"))
        try:
            resp = session.get(url, timeout=30)
            resp.raise_for_status()
            if "station_names" in resp.text:
                return resp.text
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise RailError(f"获取 12306 车站数据失败: {last}")


def build_station_cache() -> dict[str, Any]:
    session = new_session()
    text = fetch_station_script(session)
    m = re.search(r"station_names\s*=\s*'([^']+)'", text)
    if not m:
        raise RailError("解析 12306 车站数据失败（找不到 station_names）")
    stations: list[dict[str, str]] = []
    for entry in m.group(1).split("@"):
        if not entry:
            continue
        parts = entry.split("|")
        if len(parts) < 8:
            continue
        name, code = parts[1].strip(), parts[2].strip()
        if not name or not code:
            continue
        stations.append({
            "name": name,
            "code": code,
            "pinyin": parts[3].strip(),
            "short": parts[4].strip(),
            "city": (parts[7] or name).strip(),
        })
    return {"ts": time.time(), "stations": stations}


class StationIndex:
    def __init__(self, payload: dict[str, Any]) -> None:
        self.items: list[dict[str, str]] = payload["stations"]
        self.by_code: dict[str, dict[str, str]] = {}
        self.by_name: dict[str, dict[str, str]] = {}
        self.by_pinyin: dict[str, dict[str, str]] = {}
        self.by_short: dict[str, dict[str, str]] = {}
        self.by_city: dict[str, list[dict[str, str]]] = {}
        self.city_main: dict[str, dict[str, str]] = {}
        for item in self.items:
            self.by_code[item["code"]] = item
            self.by_name.setdefault(item["name"], item)
            if item["pinyin"]:
                self.by_pinyin.setdefault(item["pinyin"].lower(), item)
            if item["short"]:
                self.by_short.setdefault(item["short"].lower(), item)
            self.by_city.setdefault(item["city"], []).append(item)
            if item["name"] == item["city"]:
                self.city_main[item["city"]] = item

    def _result(self, raw: str, item: dict[str, str]) -> dict[str, Any]:
        """A station that is also a city's main station resolves to the whole city,
        because 12306 itself expands the city code to every station in that city."""
        city = item["city"]
        main = self.city_main.get(city)
        siblings = self.by_city.get(city, [])
        if main and main["code"] == item["code"] and len(siblings) > 1:
            return {"query": raw, "code": item["code"], "name": city, "is_city": True, "stations": siblings}
        return {"query": raw, "code": item["code"], "name": item["name"], "is_city": False, "stations": [item]}

    def resolve(self, query: str) -> dict[str, Any]:
        raw = (query or "").strip()
        if not raw:
            raise RailError("站名不能为空")
        text = raw
        if text.upper() in self.by_code:
            return self._result(raw, self.by_code[text.upper()])
        stripped = re.sub(r"[市站]$", "", text)
        for candidate in dict.fromkeys([text, stripped]):
            if candidate in self.by_name:
                return self._result(raw, self.by_name[candidate])
            lowered = candidate.lower()
            if lowered in self.by_pinyin:
                return self._result(raw, self.by_pinyin[lowered])
            if lowered in self.by_short:
                return self._result(raw, self.by_short[lowered])
            if candidate in self.by_city:
                stations = self.by_city[candidate]
                main = self.city_main.get(candidate, stations[0])
                return {"query": raw, "code": main["code"], "name": candidate, "is_city": True, "stations": stations}
        raise RailError(f"无法识别车站/城市: {raw!r}。用 `rail.py stations {raw}` 查候选站名")


# ---------------------------------------------------------------- query

def has_ticket(value: str) -> bool:
    return bool(value) and value not in {"--", "无", "*"}


def decode_dw_flag(raw: str) -> list[str]:
    parts = (raw or "").split("#")
    flags: list[str] = []
    if parts and parts[0] == "5":
        flags.append("智能动车组")
    if len(parts) > 1 and parts[1] == "1":
        flags.append("复兴号")
    if len(parts) > 2:
        if parts[2].startswith("Q"):
            flags.append("静音车厢")
        elif parts[2].startswith("R"):
            flags.append("温馨动卧")
    if len(parts) > 5 and parts[5] == "D":
        flags.append("动感号")
    if len(parts) > 6 and parts[6].strip() and parts[6] != "z":
        flags.append("支持选铺")
    if len(parts) > 7 and parts[7].strip() and parts[7] != "z":
        flags.append("老年优惠")
    return flags


def parse_prices(yp_info: str) -> dict[str, str]:
    """Seat code + 9 digits (5 price + 4 flag) repeating, e.g. 9199500020M092900021."""
    text = (yp_info or "").strip()
    if not text:
        return {}
    codes = sorted((c for c in PRICE_LABELS if c != "OT"), key=len, reverse=True)
    prices: dict[str, str] = {}
    idx = 0
    while idx < len(text):
        matched = False
        for code in codes:
            if not text.startswith(code, idx):
                continue
            start = idx + len(code)
            end = start + 9
            segment = text[start:end]
            if end > len(text) or not segment.isdigit():
                continue
            amount = f"¥{int(segment[:5]) / 10:.1f}"
            key = "A9" if code == "9" else code
            prices.setdefault(key, amount)
            if code == "W":
                prices.setdefault("WZ", amount)
            if segment[5:].startswith("3") and code in {"O", "1"}:
                prices.setdefault("WZ", amount)
            idx = end
            matched = True
            break
        if not matched:
            idx += 1
    return prices


def parse_train(raw: str, code_map: dict[str, str]) -> dict[str, Any] | None:
    f = raw.split("|")
    if len(f) < 47:
        return None
    seats: dict[str, str] = {}
    for key, _label, idx in SEAT_COLUMNS:
        value = f[idx].strip() if idx < len(f) else ""
        seats[key] = value or "--"
    seat_types = f[34].strip() if len(f) > 34 else ""
    return {
        "train_no": f[2],
        "train_code": f[3],
        "from_station": code_map.get(f[6], f[6]),
        "to_station": code_map.get(f[7], f[7]),
        "start_time": f[8],
        "arrive_time": f[9],
        "duration": f[10],
        "can_web_buy": f[11] == "Y",
        "houbu": (f[37].strip() == "1") if len(f) > 37 else False,
        "seats": seats,
        "models": decode_dw_flag(f[46] if len(f) > 46 else ""),
        "seat_types": [SEAT_TYPE_NAMES[c] for c in seat_types if c in SEAT_TYPE_NAMES],
        "prices": parse_prices(f[39] if len(f) > 39 and f[39] else f[12]),
    }


def fetch_trains(
    date: str,
    from_code: str,
    to_code: str,
    endpoint: str = "queryG",
) -> tuple[list[dict[str, Any]], str]:
    session = new_session()
    order = [endpoint] + [ep for ep in ENDPOINTS if ep != endpoint]
    errors: list[str] = []
    for attempt, ep in enumerate(order):
        try:
            if attempt:
                time.sleep(1.2)
            session.get(f"{BASE}/otn/leftTicket/init", timeout=20)
            resp = session.get(
                f"{BASE}/otn/leftTicket/{ep}",
                params={
                    "leftTicketDTO.train_date": date,
                    "leftTicketDTO.from_station": from_code,
                    "leftTicketDTO.to_station": to_code,
                    "purpose_codes": "ADULT",
                },
                headers={"Referer": f"{BASE}/otn/leftTicket/init"},
                timeout=25,
            )
            if "error.html" in str(resp.url):
                raise RailError("被 12306 风控重定向到 error.html")
            payload = resp.json()
            if payload.get("status") is False:
                raise RailError(str(payload.get("messages") or payload.get("c_url") or "接口返回失败"))
            data = payload.get("data") or {}
            rows = data.get("result") or []
            code_map = data.get("map") or {}
            trains = [t for t in (parse_train(row, code_map) for row in rows) if t]
            if rows and not trains:
                raise RailError(f"接口返回 {len(rows)} 行但解析失败，12306 字段可能已变化")
            return trains, ep
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{ep}: {exc}")
    hint = (
        "12306 查询失败。可能触发风控或网络受限；请降低频率后重试，"
        "或改用浏览器/12306 App/其他已安装的 12306 工具。"
    )
    raise RailError(hint + "\n尝试记录:\n" + "\n".join(errors))


def normalize_seats(values: list[str] | None) -> set[str]:
    if not values:
        return set()
    wanted: set[str] = set()
    for chunk in values:
        for token in re.split(r"[,，/、\s]+", chunk):
            if not token:
                continue
            key = SEAT_ALIASES.get(token.lower()) or SEAT_ALIASES.get(token)
            if not key:
                raise RailError(f"未知席别: {token!r}。可用: " + " ".join(sorted(SEAT_ALIASES)))
            wanted.add(key)
    return wanted


def normalize_models(values: list[str] | None) -> set[str]:
    if not values:
        return set()
    wanted: set[str] = set()
    for chunk in values:
        for token in re.split(r"[,，/、\s]+", chunk):
            if not token:
                continue
            key = MODEL_ALIASES.get(token.lower()) or MODEL_ALIASES.get(token)
            if not key:
                raise RailError(f"未知车型标记: {token!r}。可用: 复兴号 智能动车组 静音车厢 温馨动卧 动感号 支持选铺 老年优惠")
            wanted.add(key)
    return wanted


def apply_filters(
    trains: list[dict[str, Any]],
    types: str,
    seats: set[str],
    models: set[str],
    depart: tuple[int, int] | None,
    arrive: tuple[int, int] | None,
    max_duration: int | None,
    available_only: bool,
) -> list[dict[str, Any]]:
    result = trains
    if types:
        allowed = set(types.upper())
        def type_ok(t: dict[str, Any]) -> bool:
            code = t["train_code"][:1].upper()
            if "O" in allowed and code not in {"G", "D", "C", "Z", "T", "K"}:
                return True
            return code in allowed
        result = [t for t in result if type_ok(t)]
    if seats:
        result = [t for t in result if all(has_ticket(t["seats"].get(s, "--")) for s in seats)]
    if models:
        result = [t for t in result if models.issubset(set(t["models"]))]
    if depart:
        result = [t for t in result if (m := minutes_of(t["start_time"])) is not None and depart[0] <= m <= depart[1]]
    if arrive:
        result = [t for t in result if (m := minutes_of(t["arrive_time"])) is not None and arrive[0] <= m <= arrive[1]]
    if max_duration is not None:
        def dur(t: dict[str, Any]) -> int:
            m = minutes_of(t["duration"].replace(":", ":")[:5])
            return m if m is not None else 10 ** 6
        result = [t for t in result if dur(t) <= max_duration]
    if available_only:
        result = [t for t in result if any(has_ticket(v) for v in t["seats"].values())]
    return result


def sort_trains(trains: list[dict[str, Any]], key: str, reverse: bool) -> list[dict[str, Any]]:
    if key == "start":
        return sorted(trains, key=lambda t: t["start_time"], reverse=reverse)
    if key == "arrive":
        return sorted(trains, key=lambda t: t["arrive_time"], reverse=reverse)
    if key == "duration":
        return sorted(
            trains,
            key=lambda t: minutes_of(t["duration"][:5]) or 10 ** 6,
            reverse=reverse,
        )
    return trains


# ---------------------------------------------------------------- output

def station_scope(resolved: dict[str, Any], trains: list[dict[str, Any]] | None = None, side: str = "from") -> str:
    if not resolved["is_city"]:
        return resolved["name"]
    if trains:
        key = "from_station" if side == "from" else "to_station"
        used = sorted({t[key] for t in trains})
        return f"{resolved['name']}(全市; 涉及 {'/'.join(used)})"
    return f"{resolved['name']}(全市)"


def render_search_text(
    trains: list[dict[str, Any]],
    date: str,
    from_resolved: dict[str, Any],
    to_resolved: dict[str, Any],
    endpoint: str,
    limit: int,
    show_prices: bool,
) -> str:
    total = len(trains)
    shown = trains if limit <= 0 else trains[:limit]
    unique = len({(t["train_code"], t["start_time"]) for t in trains})
    dup_note = f"（去重后 {unique} 班，同车不同到达站会重复）" if unique < total else ""
    lines = [
        f"查询 {date} {station_scope(from_resolved, trains, 'from')} -> {station_scope(to_resolved, trains, 'to')} | {endpoint} | 共 {total} 条{dup_note}"
    ]
    if total == 0:
        lines.append("未找到符合条件的车次。可放宽席别/时间/车型条件，或换用相邻大站/同城中转站。")
        return "\n".join(lines)

    show_stations = from_resolved["is_city"] or to_resolved["is_city"]
    headers = ["车次"]
    if show_stations:
        headers += ["出发站", "到达站"]
    headers += ["出发", "到达", "历时"]
    headers += [label for _key, label, _idx in SEAT_COLUMNS]
    headers.append("车型")
    widths = [max(6, display_width(h)) for h in headers]
    widths[0] = max(widths[0], max(display_width(t["train_code"]) for t in shown))
    if show_stations:
        widths[1] = max(widths[1], max(display_width(t["from_station"]) for t in shown))
        widths[2] = max(widths[2], max(display_width(t["to_station"]) for t in shown))
    model_width = 22
    widths[-1] = max(4, min(model_width, max(
        (display_width("/".join(MODEL_SHORT.get(m, m) for m in t["models"])) for t in shown),
        default=4,
    )))
    time_start = 1 + (2 if show_stations else 0)
    seat_start = time_start + 3
    seat_end = seat_start + len(SEAT_COLUMNS) - 1

    def row(cells: list[str]) -> str:
        out = []
        for i, cell in enumerate(cells):
            align = "right" if time_start <= i <= seat_end else "left"
            out.append(pad(cell, widths[i], align))
        return "  ".join(out).rstrip()

    lines.append(row(headers))
    lines.append("  ".join("-" * w for w in widths))
    for t in shown:
        models = clip_display("/".join(MODEL_SHORT.get(m, m) for m in t["models"]), widths[-1]) if t["models"] else "-"
        cells = [t["train_code"]]
        if show_stations:
            cells += [t["from_station"], t["to_station"]]
        cells += [t["start_time"], t["arrive_time"], t["duration"][:5]]
        cells += [t["seats"][key] for key, _label, _idx in SEAT_COLUMNS]
        cells.append(models)
        lines.append(row(cells))
        if show_prices and t["prices"]:
            pairs = []
            for code, value in t["prices"].items():
                if code == "OT":
                    continue
                pairs.append(f"{PRICE_LABELS.get(code, code)}={value}")
            if pairs:
                lines.append("    票价: " + ", ".join(pairs))
    if limit > 0 and total > limit:
        lines.append(f"... 另有 {total - limit} 条未显示（--limit 0 看全部）")
    lines.append("")
    lines.append("余票: 数字=剩余张数(12306 对 >=20 张显示“有”), 有=可售, 无=售罄, --=无此席别")
    lines.append("车型: 智动=智能动车组 复兴=复兴号 静音=静音车厢 温卧=温馨动卧 动感=动感号 选铺=支持选铺 老年=老年优惠")
    lines.append("卧铺: D/G 动卧列车常用“软卧”列放一等卧(I)、“硬卧”列放二等卧(J)；“动卧”列对应 F 型动卧")
    return "\n".join(lines)


# ---------------------------------------------------------------- route

def query_route(train_code: str, date: str) -> dict[str, Any]:
    code = train_code.strip().upper()
    if not re.fullmatch(r"[A-Z]{1,2}\d+", code):
        raise RailError(f"车次号格式可疑: {train_code!r}，示例 G1 / D17 / V599")
    session = new_session()
    search = session.get(
        "https://search.12306.cn/search/v1/train/search",
        params={"keyword": code, "date": date.replace("-", "")},
        headers={"Referer": "https://www.12306.cn/index/"},
        timeout=25,
    )
    try:
        payload = search.json()
    except Exception:
        raise RailError("车次检索接口返回非 JSON，可能被风控")
    candidates = payload.get("data") or []
    match = next((c for c in candidates if c.get("station_train_code", "").upper() == code), None)
    if not match:
        match = candidates[0] if candidates else None
    if not match:
        raise RailError(f"{date} 未查询到车次 {code}（可能当天不开行或已过开行日期）")
    session.get(f"{BASE}/otn/leftTicket/init", timeout=20)
    resp = session.get(
        f"{BASE}/otn/queryTrainInfo/query",
        params={
            "leftTicketDTO.train_no": match["train_no"],
            "leftTicketDTO.train_date": date,
            "rand_code": "",
        },
        headers={"Referer": f"{BASE}/otn/leftTicket/init"},
        timeout=25,
    )
    try:
        data = resp.json()
    except Exception:
        raise RailError("经停站接口返回非 JSON，可能被风控")
    rows = ((data.get("data") or {}).get("data")) or []
    if not rows:
        raise RailError(f"未取到 {code} 的经停站数据")
    stops: list[dict[str, Any]] = []
    previous_start: int | None = None
    for row in rows:
        arrive = row.get("arrive_time", "----")
        start = row.get("start_time", "----")
        stay = None
        a, s = minutes_of(arrive), minutes_of(start)
        if a is not None and s is not None and s >= a:
            stay = s - a
        stops.append({
            "station_no": row.get("station_no"),
            "station": row.get("station_name"),
            "arrive": arrive,
            "start": start,
            "stay_minutes": stay,
            "day_diff": row.get("arrive_day_diff", "0"),
            "is_start": row.get("is_start") == "Y",
        })
        previous_start = s
    return {
        "train_code": match.get("station_train_code", code),
        "train_no": match.get("train_no"),
        "date": date,
        "from": match.get("from_station"),
        "to": match.get("to_station"),
        "stops": stops,
    }


def render_route_text(route: dict[str, Any]) -> str:
    stops = route["stops"]
    lines = [
        f"{route['train_code']} {route['date']} {route['from']} -> {route['to']} | 共 {len(stops)} 站"
    ]
    headers = ["序号", "站名", "到达", "开车", "停留"]
    widths = [4, max(8, max(display_width(s["station"]) for s in stops)), 6, 6, 6]
    lines.append("  ".join(pad(h, w) for h, w in zip(headers, widths)))
    lines.append("  ".join("-" * w for w in widths))
    for stop in stops:
        stay = "--" if not stop["stay_minutes"] else f"{stop['stay_minutes']}分"
        cells = [str(stop["station_no"]).lstrip("0") or "0", stop["station"], stop["arrive"], stop["start"], stay]
        lines.append("  ".join(pad(c, w, "right" if i in (0, 4) else "left") for i, (c, w) in enumerate(zip(cells, widths))).rstrip())
    return "\n".join(lines)


# ---------------------------------------------------------------- delegation

DELEGATES = {
    "transfer": "transfer-ticket",
    "transfer-book": "transfer-book",
    "book": "book",
    "waitlist": "candidate-submit",
    "waitlist-status": "candidate-orders",
    "waitlist-queue": "candidate-queue",
    "waitlist-cancel": "candidate-cancel",
    "waitlist-pay": "candidate-pay",
    "orders": "orders",
    "order-no-complete": "order-no-complete",
    "passengers": "passengers",
    "login": "login",
    "qr-login": "qr-login-create",
    "status": "status",
    "pay": "order-pay",
}

CLIENT_RELATIVE = "skills/12306-train-assistant/client.py"

REPOS = {
    "workbuddyskills": {
        "url": "https://github.com/infometa/workbuddyskills.git",
        "sparse": ["skills/12306-train-assistant"],
        "check": CLIENT_RELATIVE,
    },
    "kirorab-12306-skill": {
        "url": "https://github.com/kirorab/12306-skill.git",
        "check": "scripts/query.mjs",
    },
    "joooook-12306-skill": {
        "url": "https://github.com/Joooook/12306-skill.git",
        "check": "scripts/12306_apis.py",
    },
}


def read_config() -> dict[str, Any]:
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def find_client() -> Path | None:
    env = os.environ.get("RAIL12306_INFOMETA_CLIENT")
    config = read_config()
    candidates: list[Path] = []
    if env:
        candidates.append(Path(env).expanduser())
    if config.get("infometa_client"):
        candidates.append(Path(config["infometa_client"]).expanduser())
    candidates.extend([
        DATA_DIR / "backends" / "workbuddyskills" / CLIENT_RELATIVE,
        DATA_DIR / "backends" / "infometa" / "client.py",
        DATA_DIR / "workbuddyskills" / CLIENT_RELATIVE,
        Path.home() / ".agents" / "skills" / "12306-train-assistant" / "client.py",
        Path.home() / ".omp" / "agent" / "skills" / "12306-train-assistant" / "client.py",
    ])
    for path in candidates:
        if path.is_dir() and (path / "client.py").exists():
            path = path / "client.py"
        if path.is_file():
            return path
    return None


def run_delegate(command: str, argv: list[str]) -> int:
    client = find_client()
    if not client:
        print(
            "未找到 workbuddyskills 的 12306 client.py。\n"
            f"运行 `{sys.executable} {Path(__file__)} setup` 安装，或把已有 client.py 的路径写入\n"
            f"{CONFIG_FILE} 的 infometa_client 字段 / 设置 RAIL12306_INFOMETA_CLIENT。\n"
            "也可以直接用其他已安装的 12306 工具完成该步骤。",
            file=sys.stderr,
        )
        return 2
    target = DELEGATES[command]
    return subprocess.call([sys.executable, str(client), target, *argv])


def _run_git(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True)


def _git_error(proc: subprocess.CompletedProcess[str]) -> str:
    lines = [ln for ln in (proc.stderr or "").splitlines() if ln.strip()]
    return lines[-1] if lines else f"exit {proc.returncode}"


def _healthy_checkout(target: Path, check: str) -> bool:
    if not (target / ".git").exists() or not (target / check).exists():
        return False
    proc = _run_git(["git", "-C", str(target), "ls-files"])
    return proc.returncode == 0 and bool(proc.stdout.strip())


def _clone_backend(name: str, spec: dict[str, Any], target: Path) -> str:
    if target.exists():
        if _healthy_checkout(target, spec["check"]):
            return "present"
        shutil.rmtree(target, ignore_errors=True)
    cmd = ["git", "clone", "--depth", "1"]
    if spec.get("sparse"):
        cmd += ["--filter=blob:none", "--sparse"]
    cmd += [spec["url"], str(target)]
    proc = _run_git(cmd)
    if proc.returncode != 0:
        return f"clone failed: {_git_error(proc)}"
    if spec.get("sparse"):
        proc = _run_git(["git", "-C", str(target), "sparse-checkout", "set", *spec["sparse"]])
        if proc.returncode != 0:
            return f"sparse checkout failed: {_git_error(proc)}"
    return "cloned"


def _update_backend(target: Path) -> str:
    fetch = _run_git(["git", "-C", str(target), "fetch", "--depth", "1", "origin"])
    if fetch.returncode != 0:
        return f"fetch failed: {_git_error(fetch)}"
    reset = _run_git(["git", "-C", str(target), "reset", "--hard", "FETCH_HEAD"])
    if reset.returncode != 0:
        return f"reset failed: {_git_error(reset)}"
    return "updated"


def command_setup(update: bool) -> int:
    base = DATA_DIR / "backends"
    base.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, str]] = []
    for name, spec in REPOS.items():
        target = base / name
        if target.exists() and update:
            status = _update_backend(target)
        else:
            status = _clone_backend(name, spec, target)
        results.append((name, status))
    client = base / "workbuddyskills" / CLIENT_RELATIVE
    print(f"backends: {base}")
    for name, status in results:
        print(f"  {name}: {status}")
    print(f"infometa client: {client} ({'ok' if client.exists() else 'missing'})")
    print("原生命令 search/stations/route 不依赖这些后端；clone 失败时仍可使用。")
    return 0


def command_doctor() -> int:
    payload = None
    cache_path = CACHE_DIR / "stations.json"
    if cache_path.exists():
        try:
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            payload = None
    print(f"python: {sys.version.split()[0]}")
    print(f"requests: {requests.__version__}")
    print(f"data dir: {DATA_DIR}")
    print(f"station cache: {cache_path} ({'ok' if payload else 'missing'})")
    if payload:
        age_hours = (time.time() - payload.get("ts", 0)) / 3600
        print(f"  stations: {len(payload.get('stations', []))}, age: {age_hours:.1f}h")
    client = find_client()
    print(f"delegate client: {client or 'missing'}")
    print(f"config: {CONFIG_FILE} ({'ok' if CONFIG_FILE.exists() else 'missing'})")
    return 0


# ---------------------------------------------------------------- CLI

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rail.py",
        description="12306 统一查询工具：余票(全席别+复兴号/智能动车组)、车站、经停；下单类命令委托给已安装的后端。",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("doctor", help="检查缓存与后端安装情况")
    p_status.set_defaults(func=lambda a: command_doctor())

    p_setup = sub.add_parser("setup", help="克隆三个开源 12306 后端到数据目录")
    p_setup.add_argument("--update", action="store_true", help="已存在时执行 git pull --ff-only")
    p_setup.set_defaults(func=lambda a: command_setup(a.update))

    p_station = sub.add_parser("stations", aliases=["station"], help="查询车站/城市下的全部车站")
    p_station.add_argument("name", help="站名、城市、拼音或电报码，如 北京 / 上海虹桥 / bjn / VNP")
    p_station.add_argument("--json", action="store_true")
    p_station.add_argument("--all", action="store_true", help="城市下列出全部车站（默认只列常见站）")
    p_station.add_argument("--refresh", action="store_true", help="强制刷新车站缓存")
    p_station.set_defaults(func=cmd_stations)

    p_search = sub.add_parser("search", aliases=["query", "tickets", "left-ticket"], help="查询余票")
    p_search.add_argument("-d", "--date", help="乘车日期 YYYY-MM-DD / 今天 / 明天 / +N（默认今天）")
    p_search.add_argument("--from", dest="from_station", required=True, help="出发城市或车站")
    p_search.add_argument("--to", dest="to_station", required=True, help="到达城市或车站")
    p_search.add_argument("-t", "--type", default="", help="车次类型组合: G/D/C/Z/T/K/O（O=其他，含 V/Y/S/L 等非常规前缀）")
    p_search.add_argument("--model", action="append", help="车型/车厢标记: 复兴号/智能动车组/静音车厢/温馨动卧/动感号/支持选铺/老年优惠，可多次或逗号分隔")
    p_search.add_argument("--seat", action="append", help="只保留这些席别有票的车次: 商务/特等/优选/一等/二等/高卧/动卧/软卧/硬卧/软座/硬座/无座")
    p_search.add_argument("--depart", help="出发时间窗: 06:00-12:00 / 18:00- / -18:00")
    p_search.add_argument("--arrive", help="到达时间窗: 06:00-12:00")
    p_search.add_argument("--max-duration", help="最长历时: 2h / 90m / 1h30m")
    p_search.add_argument("--available", action="store_true", help="只显示有任一席别余票的车次")
    p_search.add_argument("--sort", choices=["start", "arrive", "duration"], default="start")
    p_search.add_argument("--reverse", action="store_true")
    p_search.add_argument("--limit", type=int, default=30, help="显示条数，0=全部（默认 30）")
    p_search.add_argument("--endpoint", default="queryG", choices=ENDPOINTS, help="余票接口，失败会自动换其他接口")
    p_search.add_argument("--prices", action="store_true", help="文本输出中附带票价")
    p_search.add_argument("--json", action="store_true")
    p_search.add_argument("--md", action="store_true", help="输出 Markdown 表格（聊天场景）")
    p_search.add_argument("--refresh-stations", action="store_true")
    p_search.set_defaults(func=cmd_search)

    p_route = sub.add_parser("route", aliases=["stops"], help="按车次号查经停站（不需要 from/to）")
    p_route.add_argument("--train-code", "--train", dest="train_code", required=True, help="车次号，如 G1")
    p_route.add_argument("-d", "--date", help="运行日期，默认今天")
    p_route.add_argument("--json", action="store_true")
    p_route.set_defaults(func=cmd_route)

    for name, target in DELEGATES.items():
        p = sub.add_parser(name, help=f"委托后端执行 {target}（参数原样透传）")
        p.add_argument("args", nargs=argparse.REMAINDER)
        p.set_defaults(func=cmd_delegate, delegate=name)

    return parser


def cmd_stations(args: argparse.Namespace) -> int:
    index = StationIndex(load_station_cache(args.refresh))
    resolved = index.resolve(args.name)
    if args.json:
        print(json.dumps(resolved, ensure_ascii=False, indent=2))
        return 0
    if resolved["is_city"]:
        stations = resolved["stations"]
        total = len(stations)
        if not args.all:
            city = resolved["name"]
            preferred = [s for s in stations if s["name"].startswith(city)]
            stations = (preferred or stations)[:12]
        print(f"{resolved['name']}: {total} 个车站（城市查询会覆盖同城所有站；精确车站请直接写站名）")
        for station in stations:
            print(f"  {station['name']} ({station['code']})")
        if len(stations) < total:
            print(f"  ... 另 {total - len(stations)} 个站（--all 查看）")
    else:
        station = resolved["stations"][0]
        print(f"{station['name']} ({station['code']}) 城市={station['city']} 拼音={station['pinyin']}")
    return 0


def resolved_summary(resolved: dict[str, Any]) -> dict[str, Any]:
    return {
        "query": resolved["query"],
        "code": resolved["code"],
        "name": resolved["name"],
        "is_city": resolved["is_city"],
        "stations": [s["name"] for s in resolved["stations"]],
    }


def cmd_search(args: argparse.Namespace) -> int:
    date = normalize_date(args.date)
    index = StationIndex(load_station_cache(args.refresh_stations))
    from_resolved = index.resolve(args.from_station)
    to_resolved = index.resolve(args.to_station)
    if from_resolved["code"] == to_resolved["code"]:
        raise RailError("出发站和到达站相同")
    trains, endpoint = fetch_trains(date, from_resolved["code"], to_resolved["code"], args.endpoint)
    seats = normalize_seats(args.seat)
    models = normalize_models(args.model)
    trains = apply_filters(
        trains,
        args.type,
        seats,
        models,
        parse_time_range(args.depart),
        parse_time_range(args.arrive),
        parse_duration(args.max_duration) if args.max_duration else None,
        args.available,
    )
    trains = sort_trains(trains, args.sort, args.reverse)
    if args.json:
        print(json.dumps({
            "query": {
                "date": date,
                "from": resolved_summary(from_resolved),
                "to": resolved_summary(to_resolved),
                "endpoint": endpoint,
            },
            "count": len(trains),
            "trains": trains,
        }, ensure_ascii=False, indent=2))
        return 0
    if args.md:
        print(render_search_md(trains, date, from_resolved, to_resolved, endpoint, args.limit, args.prices))
        return 0
    print(render_search_text(trains, date, from_resolved, to_resolved, endpoint, args.limit, args.prices))
    return 0


def render_search_md(
    trains: list[dict[str, Any]],
    date: str,
    from_resolved: dict[str, Any],
    to_resolved: dict[str, Any],
    endpoint: str,
    limit: int,
    show_prices: bool,
) -> str:
    shown = trains if limit <= 0 else trains[:limit]
    show_stations = from_resolved["is_city"] or to_resolved["is_city"]
    header = ["车次"]
    if show_stations:
        header += ["出发站", "到达站"]
    header += ["出发", "到达", "历时"]
    header += [label for _k, label, _i in SEAT_COLUMNS]
    header.append("车型")
    lines = [
        f"**{date} {station_scope(from_resolved, trains, 'from')} -> {station_scope(to_resolved, trains, 'to')}** · {endpoint} · {len(trains)} 条",
        "",
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
    ]
    for t in shown:
        models = "/".join(MODEL_SHORT.get(m, m) for m in t["models"]) or "-"
        cells = [t["train_code"]]
        if show_stations:
            cells += [t["from_station"], t["to_station"]]
        cells += [t["start_time"], t["arrive_time"], t["duration"][:5]]
        cells += [t["seats"][key] for key, _label, _idx in SEAT_COLUMNS]
        cells.append(models)
        lines.append("| " + " | ".join(cells) + " |")
        if show_prices and t["prices"]:
            pairs = [f"{PRICE_LABELS.get(code, code)}={value}" for code, value in t["prices"].items() if code != "OT"]
            if pairs:
                lines.append("| 票价 | " + " | ".join(pairs) + " |" + " |" * (len(header) - 2))
    lines.append("")
    lines.append("余票: 数字=剩余张数（>=20 显示“有”），无=售罄，--=无此席别。卧铺列: 软卧可能为一等卧(I)，硬卧可能为二等卧(J)。")
    return "\n".join(lines)


def cmd_route(args: argparse.Namespace) -> int:
    date = normalize_date(args.date)
    route = query_route(args.train_code, date)
    if args.json:
        print(json.dumps(route, ensure_ascii=False, indent=2))
        return 0
    print(render_route_text(route))
    return 0


def cmd_delegate(args: argparse.Namespace) -> int:
    return run_delegate(args.delegate, args.args)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except RailError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    except requests.RequestException as exc:
        print(f"网络错误: {exc}\n可稍后重试，或改用浏览器/12306 App/其他工具。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
