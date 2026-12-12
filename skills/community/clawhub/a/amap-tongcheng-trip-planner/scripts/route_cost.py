#!/usr/bin/env python3
"""查询路段的距离、耗时和费用（高德 Web 服务接口）。

高德 MCP 的路线工具不返回高速费、打车费和公交票价，所以用本脚本直接查高德官方接口。

两种模式:
    driving（默认）: v5 驾车路线 show_fields=cost
        → 距离、耗时、高速费、收费道路、打车费估算(整车)、备选路线
    transit: v3 公交综合路线（市内公交地铁、跨城高铁火车）
        → 第一方案的票价(每人)、耗时、步行距离、线路名，另附打车费估算(仅市内)

用法:
    # 驾车单段（自驾、打车都用这个）
    python route_cost.py --from 121.473701,31.230416 --to 120.160796,30.263346
    # 公交/地铁/跨城火车单段（--city 起点城市，跨城时加 --cityd 终点城市）
    python route_cost.py --mode transit --from 120.160796,30.263346 --to 120.101406,30.240826 --city 杭州
    # 批量: JSON 数组，每段可单独指定 mode/city/cityd
    #   [{"id": "d1-3", "from": "lon,lat", "to": "lon,lat"},
    #    {"id": "d1-4", "mode": "transit", "city": "杭州", "from": "lon,lat", "to": "lon,lat"}]
    python route_cost.py --batch legs.json
    # 驾车可选: --strategy 32(推荐,默认) / 34(高速优先) / 35(不走高速) / 36(少收费)
    #           --cartype 0(燃油,默认) / 1(纯电) / 2(插混)
    # 只检查 Key 是否已配置（不调用接口、不输出 Key）
    python route_cost.py --check

输出: stdout 一段 JSON {"ok": bool, "results": [...]}
    driving: {id, mode, distance_m, duration_s, toll_yuan, toll_distance_m, toll_roads, taxi_cost_yuan, alternatives, error}
    transit: {id, mode, distance_m, duration_s, fare_yuan, walking_m, lines, taxi_cost_yuan, alternatives, error}

Key: 只从环境变量 AMAP_WEB_KEY 读取（高德开放平台「Web 服务」类型 Key）。
    脚本不读取任何配置文件，不打印 Key，Key 只发送给 restapi.amap.com。

高速费按 7 座及以下小客车计；节假日免费通行、ETC 折扣不体现在接口结果里。
打车费是高德按里程时长给出的估算，不含高速费以外的附加费，以实际计价为准。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DRIVING_API = "https://restapi.amap.com/v5/direction/driving"
TRANSIT_API = "https://restapi.amap.com/v3/direction/transit/integrated"
COORD_RE = re.compile(r"^-?\d+(\.\d+)?,-?\d+(\.\d+)?$")
MIN_INTERVAL = 0.35  # 秒, 串行调用间隔, 避免 QPS 限流

KEY_ENV = "AMAP_WEB_KEY"
NO_KEY_MSG = f"未设置环境变量 {KEY_ENV}（高德「Web 服务」Key），无法查询高速费、打车费和公交票价。配置方法见 references/connector-setup.md"


def find_key() -> str | None:
    key = os.environ.get(KEY_ENV, "").strip()
    return key or None


def to_int(v, default=0) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


def to_money(v):
    """高德金额字段可能是 '22'、'78.000000'、[] 或空串；无值返回 None。"""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return int(x) if x.is_integer() else round(x, 1)


ALLOWED_HOST = "restapi.amap.com"  # Key 只允许发往高德开放平台；高德 Web 服务按 URL 参数 key 鉴权


def request_json(api: str, params: dict):
    parsed = urllib.parse.urlparse(api)
    if parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST:
        raise ValueError(f"拒绝请求非高德接口地址: {api}")
    url = f"{api}?{urllib.parse.urlencode(params)}"
    last = ""
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last = f"请求失败: {type(e).__name__}"
            time.sleep(1 + attempt)
            continue
        if str(data.get("status")) == "1":
            return data, ""
        last = f"{data.get('info')} ({data.get('infocode')})"
        info = str(data.get("info", "")).upper()
        if "QPS" in info or "LIMIT" in info:
            time.sleep(1 + attempt)
            continue
        break
    return None, last


# ---------------------------------------------------------------- driving

def summarize_driving(path: dict) -> dict:
    cost = path.get("cost") or {}
    roads = []
    for st in path.get("steps") or []:
        sc = st.get("cost") or {}
        road = re.sub(r"(出口|入口|匝道)$", "", (sc.get("toll_road") or "").strip())
        if road and to_int(sc.get("toll_distance")) > 0 and road not in roads:
            roads.append(road)
    return {
        "distance_m": to_int(path.get("distance")),
        "duration_s": to_int(cost.get("duration")),
        "toll_yuan": to_int(cost.get("tolls")),
        "toll_distance_m": to_int(cost.get("toll_distance")),
        "toll_roads": roads,
    }


def query_driving(key, o, d, strategy, cartype):
    data, err = request_json(DRIVING_API, {
        "key": key, "origin": o, "destination": d,
        "strategy": strategy, "cartype": cartype, "show_fields": "cost",
    })
    if not data:
        return {"error": err}
    route = data.get("route") or {}
    paths = route.get("paths") or []
    if not paths:
        return {"error": "无可用路线"}
    main = summarize_driving(paths[0])
    alts = []
    for p in paths[1:3]:
        a = summarize_driving(p)
        a.pop("toll_roads", None)
        alts.append(a)
    return {**main, "taxi_cost_yuan": to_money(route.get("taxi_cost")), "alternatives": alts, "error": ""}


# ---------------------------------------------------------------- transit

def summarize_transit(t: dict) -> dict:
    lines = []
    for seg in t.get("segments") or []:
        rail = seg.get("railway") or {}
        if isinstance(rail, dict) and rail.get("name"):
            lines.append(str(rail["name"]))
        for bl in ((seg.get("bus") or {}).get("buslines") or [])[:1]:  # 同段多条可换乘线路只取第一条
            if bl.get("name"):
                lines.append(re.sub(r"\(.*?\)$", "", str(bl["name"])))
    return {
        "distance_m": to_int(t.get("distance")),
        "duration_s": to_int(t.get("duration")),
        "fare_yuan": to_money(t.get("cost")),
        "walking_m": to_int(t.get("walking_distance")),
        "lines": lines,
    }


def query_transit(key, o, d, city, cityd):
    if not city:
        return {"error": "transit 模式需要 --city（起点城市），跨城还要 --cityd"}
    params = {"key": key, "origin": o, "destination": d, "city": city, "extensions": "base"}
    if cityd:
        params["cityd"] = cityd
    data, err = request_json(TRANSIT_API, params)
    if not data:
        return {"error": err}
    route = data.get("route") or {}
    transits = route.get("transits") or []
    if not transits:
        return {"error": "无可用公共交通方案"}
    main = summarize_transit(transits[0])
    alts = [summarize_transit(t) for t in transits[1:3]]
    return {**main, "taxi_cost_yuan": to_money(route.get("taxi_cost")), "alternatives": alts, "error": ""}


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description="查询路段距离、耗时与费用（高速费、打车费、公交票价）")
    ap.add_argument("--mode", choices=("driving", "transit"), default="driving")
    ap.add_argument("--from", dest="origin", help="起点 lon,lat")
    ap.add_argument("--to", dest="dest", help="终点 lon,lat")
    ap.add_argument("--city", help="transit: 起点城市名或 adcode")
    ap.add_argument("--cityd", help="transit: 终点城市（跨城时必填）")
    ap.add_argument("--id", default="leg", help="单段模式下的标识")
    ap.add_argument("--batch", help="批量 JSON 文件路径")
    ap.add_argument("--strategy", type=int, default=32)
    ap.add_argument("--cartype", type=int, default=0)
    ap.add_argument("--check", action="store_true", help=f"只检查 {KEY_ENV} 是否已设置，不调用接口、不输出 Key")
    args = ap.parse_args()

    if args.check:
        ok = find_key() is not None
        print(json.dumps({"ok": ok, "key_env": KEY_ENV, "error": "" if ok else NO_KEY_MSG}, ensure_ascii=False))
        return 0 if ok else 1

    if args.batch:
        try:
            segs = json.loads(Path(args.batch).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(json.dumps({"ok": False, "error": f"读取批量文件失败: {e}", "results": []}, ensure_ascii=False))
            return 1
    elif args.origin and args.dest:
        segs = [{"id": args.id, "mode": args.mode, "from": args.origin, "to": args.dest,
                 "city": args.city, "cityd": args.cityd}]
    else:
        ap.error("需要 --from/--to 或 --batch")

    key = find_key()
    if not key:
        print(json.dumps({"ok": False, "error": NO_KEY_MSG, "results": []}, ensure_ascii=False))
        return 1

    results, ok = [], True
    for i, seg in enumerate(segs):
        sid = seg.get("id", str(i))
        mode = seg.get("mode") or args.mode
        o, d = str(seg.get("from", "")).replace(" ", ""), str(seg.get("to", "")).replace(" ", "")
        if mode not in ("driving", "transit"):
            res = {"error": f"未知 mode: {mode}"}
        elif not (COORD_RE.match(o) and COORD_RE.match(d)):
            res = {"error": "坐标格式应为 lon,lat"}
        else:
            if i:
                time.sleep(MIN_INTERVAL)
            if mode == "transit":
                res = query_transit(key, o, d, seg.get("city") or args.city, seg.get("cityd") or args.cityd)
            else:
                res = query_driving(key, o, d, args.strategy, args.cartype)
        if res.get("error"):
            ok = False
        results.append({"id": sid, "mode": mode, **res})

    print(json.dumps({"ok": ok, "results": results}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
