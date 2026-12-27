#!/usr/bin/env python3
"""geocode_capsules.py — 批量核验地点胶囊坐标（百度地理编码 + 逆编码校验行政区）。
用法: BAIDU_MAP_AK=xxx python geocode_capsules.py points.json
points.json: [{"name":"白草畔自然风景区","district":"房山","candidates":["北京市房山区白草畔自然风景区"]}]
输出: capsule_table.json / capsule_table.md
"""
import json
import os
import sys
import urllib.parse
import urllib.request

AK = os.environ.get("BAIDU_MAP_AK")
if not AK:
    sys.exit("缺少 BAIDU_MAP_AK 环境变量")


def get(url):
    with urllib.request.urlopen(url, timeout=25) as r:
        return json.loads(r.read().decode())


def geocode(addr):
    u = ("https://api.map.baidu.com/geocoding/v3/?address="
         + urllib.parse.quote(addr) + "&output=json&ak=" + AK)
    return get(u)


def reverse(lng, lat):
    u = ("https://api.map.baidu.com/reverse_geocoding/v3/?location="
         + str(lat) + "," + str(lng) + "&output=json&ak=" + AK)
    return get(u)


def main():
    items = json.load(open(sys.argv[1], encoding="utf-8"))
    rows = []
    for it in items:
        name = it["name"]
        expect = it.get("district", "")
        got = None
        for cand in it.get("candidates") or [name]:
            g = geocode(cand)
            if g.get("status") == 0:
                got = (cand, g["result"]["location"])
                break
        if not got:
            rows.append({"name": name, "ok": False, "reason": "geocode_fail"})
            continue
        used, loc = got
        r = reverse(loc["lng"], loc["lat"])
        comp = r.get("result", {}).get("addressComponent", {}) if r.get("status") == 0 else {}
        d = comp.get("district", "")
        rows.append({
            "name": name,
            "ok": bool(d) and (not expect or expect in d),
            "lng": round(loc["lng"], 6),
            "lat": round(loc["lat"], 6),
            "district": d,
            "query": used,
            "address": r.get("result", {}).get("formatted_address", ""),
        })
    json.dump(rows, open("capsule_table.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    with open("capsule_table.md", "w", encoding="utf-8") as f:
        f.write("| # | 胶囊 | 坐标(lng,lat) | 行政区 | 检索名 | 核验 |\n")
        f.write("|---|---|---|---|---|---|\n")
        for i, r in enumerate(rows, 1):
            if "lng" not in r:
                f.write("| %d | %s | — | — | — | ❌ %s |\n" % (i, r["name"], r.get("reason", "")))
                continue
            f.write("| %d | %s | %s,%s | %s | %s | %s |\n" % (
                i, r["name"], r["lng"], r["lat"], r.get("district", ""),
                r.get("query", ""), "✅" if r["ok"] else "⚠️ 待核"))
    bad = [r for r in rows if not r.get("ok")]
    print("共", len(rows), "点；失败/待核", len(bad))
    for r in bad:
        print("  -", r["name"], r.get("district") or r.get("reason"))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())