#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""链接净化：去除不影响跳转的追踪/上下文参数，只保留有效部分（Hard Rule 3）。

用法：
  python link_clean.py "https://weixin.sogou.com/link?url=xxx&type=2&query=%E8%85%BE...&token=null"
  python link_clean.py URL1 URL2 ...          # 多条
  python link_clean.py --stdin < urls.txt     # 从stdin逐行读

规则（全部经 2026-08 实测验证）：
1. 搜狗微信链接：截断到 url=<签名串> 为止——type/query/token 不参与跳转
   （跳转由签名串服务端解析；query 还泄漏检索动作，属元信息）
   ⚠️ 注意：截断后的搜狗链仍是双层临时签名（微信 src=11 签名数小时过期），
   只可用于核验期内容读取，不得写入交付物（见 SKILL.md Hard Rule 4/6）
2. Only known UTM campaign keys are removed from generic URLs.
3. Other values, zeroes, empty parameters and bare flags remain unchanged.
4. Recheck that the proposed URL still addresses the same public article.
"""
import argparse
import json
import sys
import urllib.parse

CAMPAIGN_KEYS = {'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content'}


def clean(url: str) -> str:
    url = url.strip()
    if url.startswith('<') and url.endswith('>'):
        url = url[1:-1]
    p = urllib.parse.urlsplit(url)

    # 搜狗微信特例：只保留 url= 签名串
    if p.hostname in {'weixin.sogou.com', 'www.sogou.com'} and p.path == '/link':
        signed = [part for part in p.query.split('&') if part.startswith('url=')]
        if len(signed) == 1:
            return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, signed[0], p.fragment))
        return url

    if not p.query:
        return url

    kept = []
    for kv in p.query.split("&"):
        k, _, _ = kv.partition('=')
        if k.lower() not in CAMPAIGN_KEYS and kv:
            kept.append(kv)

    query = "&".join(kept)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, query, p.fragment))


def main() -> int:
    ap = argparse.ArgumentParser(description="Clean URLs: keep only jump-relevant parts")
    ap.add_argument("urls", nargs="*", help="待净化 URL")
    ap.add_argument("--stdin", action="store_true", help="从 stdin 逐行读取")
    a = ap.parse_args()

    urls = a.urls if a.urls else (sys.stdin.read().splitlines() if a.stdin else [])
    out = []
    for u in urls:
        u = u.strip()
        if not u or u.startswith("#"):
            continue
        c = clean(u)
        out.append({"original": u, "cleaned": c, "changed": u != c})

    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
