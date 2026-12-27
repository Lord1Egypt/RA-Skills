#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.8.0 F88：DOAJ 白名单本地快照构建（开放获取期刊目录官方 API）。

拉取 DOAJ 的 ISSN 元数据生成本地白名单 JSON（{issn: title}），供下游把
「期刊是否在 DOAJ 开放获取白名单」作为 advisory 注记的离线查询面。
不联网判定的既有架构不变：本工具只是把官方目录落到本地（--retraction-cache
同款离线快照模式）。诚实边界：DOAJ 是开放获取白名单，不是「合法期刊」
全集——不在 DOAJ ≠ 掠夺性，仅表示非 OA 或未收录。

用法：python3 tools/build_doaj_cache.py --out data/doaj_cache.json [--limit 0]
数据源：DOAJ 官方 API（https://doaj.org/api/search/journals/*）。"""
import argparse
import json
import os
import sys
import time
import urllib.request

UA = "cite-holmes-doaj-cache (mailto=netcheck@docsor.cn)"


def main() -> int:
    ap = argparse.ArgumentParser(description="DOAJ 白名单本地快照构建（F88）")
    ap.add_argument("--out", default="data/doaj_cache.json", help="输出 JSON 路径")
    ap.add_argument("--limit", type=int, default=0, help="只拉前 N 条（0=全部，测试用）")
    args = ap.parse_args()
    cache, page, n = {}, 1, 0
    page_size = 100
    while True:
        url = (f"https://doaj.org/api/search/journals/*"
               f"?pageSize={page_size}&page={page}")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = json.loads(r.read().decode("utf-8", "ignore"))
        except Exception as e:
            print(f"DOAJ 拉取失败（page {page}）：{type(e).__name__}——"
                  f"已得 {n} 条，落盘部分快照", file=sys.stderr)
            break
        got = 0
        for hit in body.get("results") or []:
            bib = hit.get("bibjson") or {}
            title = str(bib.get("title") or "")[:200]
            for ids in bib.get("pissn"), bib.get("eissn"):
                ids = str(ids or "").strip()
                if ids and ids not in cache:
                    cache[ids] = title
                    got += 1
        n += got
        total = body.get("total")
        if got == 0 or (total and n >= int(total)):
            break
        if args.limit and n >= args.limit:
            break
        page += 1
        time.sleep(0.5)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"source": "DOAJ", "fetched": time.strftime("%Y-%m-%d"),
                   "count": len(cache), "issns": cache},
                  f, ensure_ascii=False, indent=1)
    print(f"DOAJ 快照：{len(cache)} ISSN → {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
