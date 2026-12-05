#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""p1_l3_smoke.py — P1#1 L3 登录源真实凭证端到端冒烟

沙箱：mock 自测断言逻辑（不触网、不涉凭证，见 tests/test_p1_l3_smoke.py）。
目标机：export 真实 key 后对 ≥1 个需登录的源真跑，断言 extraction_level==3 且正文非空。

用法:
  python3 scripts/p1_l3_smoke.py --url https://<login-source>/page --expect-level 3 --min-chars 100 --out smoke.json
退出码: 0=通过 1=不通过
"""
import argparse
import json
import sys


def run_smoke(url, expect_level=3, min_chars=100, fetcher=None, args_extra=None):
    """执行一次抓取冒烟并返回脱敏结果。

    fetcher 可注入（沙箱 mock 自测）；缺省延迟 import tool_fetch_content（目标机真跑）。
    """
    if fetcher is None:
        from mcp_tools_search import tool_fetch_content as fetcher  # 延迟导入，避免沙箱 mock 触重依赖
    args = {'url': url, 'extraction_level': expect_level}
    if args_extra:
        args.update(args_extra)
    res = fetcher(args) or {}
    text = res.get('content') or res.get('text') or ''
    n = len(str(text).strip())
    level = res.get('extraction_level')
    ok = (level == expect_level and n >= min_chars)
    return {
        'ok': ok,
        'url': url,
        'extraction_level': level,
        'expected_level': expect_level,
        'chars': n,
        'min_chars': min_chars,
        'fetch_error': res.get('fetch_error'),
        # 脱敏摘要：仅取正文前 200 字，绝不回显 args/凭证
        'summary': str(text).strip()[:200],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description='P1#1 L3 登录源真实凭证冒烟')
    ap.add_argument('--url', required=True)
    ap.add_argument('--expect-level', type=int, default=3)
    ap.add_argument('--min-chars', type=int, default=100)
    ap.add_argument('--out', default='')
    a = ap.parse_args(argv)
    r = run_smoke(a.url, a.expect_level, a.min_chars)
    s = json.dumps(r, ensure_ascii=False, indent=2)
    print(s)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(s)
    return 0 if r['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
