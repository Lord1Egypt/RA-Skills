#!/usr/bin/env python3
# amap_route.py — 高德路线计算（geocode + direction/driving）
# 安全等价 set -euo pipefail：严格错误处理、缺 Key 优雅降级、HTTPS-only、不硬编码 Key
# 用法:
#   export AMAP_KEY="你的高德Web服务Key"
#   python3 amap_route.py --city 杭州 "西湖" "灵隐寺" "宋城"
# 行为: 对相邻两点依次算驾车距离/用时, 输出路线条。路线点需 2-20 个（超出请分批）。无 AMAP_KEY 时优雅退出并提示降级。
import os
import sys
import json
import socket
import argparse
import urllib.parse
import urllib.request
import urllib.error

AMAP_HOST = "https://restapi.amap.com"  # 仅 HTTPS
TIMEOUT = 10
MAX_POINTS = 20
MIN_POINTS = 2
# 预期异常（AP-24: 只捕获明确列出的预期异常，不用裸捕获）
EXPECTED_ERRORS = (
    urllib.error.URLError,
    urllib.error.HTTPError,
    TimeoutError,
    socket.timeout,
    json.JSONDecodeError,
    UnicodeDecodeError,
)
# 字段解析异常 → 按段文字降级，不崩溃
PARSE_ERRORS = (KeyError, TypeError, ValueError)
# 同一运行内的 geocode/POI 结果缓存：{(名称, 城市): "经度,纬度"}
_GEO_CACHE = {}


def _get(path, params):
    """发起高德 GET 请求, 返回解析后的 dict; 失败抛 RuntimeError。"""
    url = f"{AMAP_HOST}{path}?{urllib.parse.urlencode(params)}"
    if not url.startswith("https://"):
        raise RuntimeError("拒绝非 HTTPS 请求")
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except EXPECTED_ERRORS as e:
        raise RuntimeError(f"请求失败: {e}")
    if str(data.get("status")) != "1" or str(data.get("infocode")) != "10000":
        raise RuntimeError(f"高德返回异常: status={data.get('status')} info={data.get('info')}")
    return data


def _poi_search(key, keywords, city=""):
    """POI 搜索 → '经度,纬度'。适合景区/POI 名（geocode 对景区支持差）。"""
    data = _get("/v3/place/text", {"key": key, "keywords": keywords, "city": city, "offset": "1"})
    pois = data.get("pois") or []
    if not pois:
        raise RuntimeError(f"POI 搜索无结果: {keywords}")
    try:
        location = pois[0].get("location")
    except PARSE_ERRORS:
        raise RuntimeError(f"POI 结果坐标缺失: {keywords}")
    if not location:
        raise RuntimeError(f"POI 结果坐标缺失: {keywords}")
    return location


def geocode(key, address, city=""):
    """地址/POI → '经度,纬度'（高德经度在前）。同一运行内相同（名称, 城市）直接命中缓存。
    策略: 先试 geocode（精确街道地址最准）; 失败再降级 POI 搜索（景区/地标更准）。
    """
    cache_key = (address, city)
    if cache_key in _GEO_CACHE:
        return _GEO_CACHE[cache_key]
    try:
        data = _get("/v3/geocode/geo", {"key": key, "address": address, "city": city})
        geos = data.get("geocodes") or []
        location = None
        try:
            location = geos[0].get("location")
        except PARSE_ERRORS:
            location = None
        if location:
            _GEO_CACHE[cache_key] = location
            return location
    except RuntimeError:
        pass
    # 降级: 景区/地标类用 POI 搜索
    location = _poi_search(key, address, city)
    _GEO_CACHE[cache_key] = location
    return location


def driving(key, origin, destination):
    """两点驾车: 返回 (距离米, 用时秒)。字段解析失败按段「路线不可用」降级，不崩溃。"""
    data = _get("/v3/direction/driving", {"key": key, "origin": origin, "destination": destination})
    paths = (data.get("route") or {}).get("paths") or []
    if not paths:
        raise RuntimeError("路线不可用")
    p = paths[0]
    try:
        return int(p["distance"]), int(p["duration"])
    except PARSE_ERRORS as e:
        raise RuntimeError(f"路线不可用: {e}")


def main():
    parser = argparse.ArgumentParser(description="高德相邻景点驾车距离/用时计算")
    parser.add_argument("--city", default="", help="城市名, 提升 geocode 精度")
    parser.add_argument("points", nargs="+", help="按顺序的地址/POI名, 至少2个")
    args = parser.parse_args()

    key = os.getenv("AMAP_KEY", "").strip()
    if not key:
        # 优雅降级: 无 Key 时退出并提示 Agent 改用文字路线描述
        print("[降级] 未检测到环境变量 AMAP_KEY。", file=sys.stderr)
        print("[降级] 请改用文字路线描述（联网搜索出发地→目的地自驾路线/车程），或参考 references/data-sources.md 配置 AMAP_KEY。", file=sys.stderr)
        sys.exit(2)

    if not (MIN_POINTS <= len(args.points) <= MAX_POINTS):
        print(f"[错误] 路线点需 {MIN_POINTS}-{MAX_POINTS} 个，请分批。", file=sys.stderr)
        sys.exit(2)

    # 先 geocode 所有点（相同地点名命中缓存，不重复调用）
    locs = []
    for name in args.points:
        try:
            locs.append((name, geocode(key, name, args.city)))
        except (RuntimeError, PARSE_ERRORS) as e:
            print(f"[警告] {name}: {e}（坐标缺失/该段建议文字降级）", file=sys.stderr)
            locs.append((name, None))

    # 相邻两点算路线
    total_dist = 0
    total_dur = 0
    print("路线条:")
    for i in range(len(locs) - 1):
        (na, la), (nb, lb) = locs[i], locs[i + 1]
        if not la or not lb:
            print(f"  {na} → {nb}：坐标缺失，请文字描述")
            continue
        try:
            dist, dur = driving(key, la, lb)
            total_dist += dist
            total_dur += dur
            print(f"  {na} → {nb}：约 {dist/1000:.1f} 公里 / 约 {dur//60} 分钟")
        except (RuntimeError, PARSE_ERRORS) as e:
            print(f"  {na} → {nb}：路线不可用（{e}），请文字描述")

    if total_dist:
        print(f"合计（已成功计算段）：约 {total_dist/1000:.1f} 公里 / 约 {total_dur//60} 分钟")


if __name__ == "__main__":
    main()
