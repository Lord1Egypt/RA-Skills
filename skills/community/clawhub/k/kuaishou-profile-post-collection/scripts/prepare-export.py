#!/usr/bin/env python3
"""Normalize saved MCP responses and recover traceable Kuaishou page links."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse, parse_qs


def page_url(value):
    if not isinstance(value, str):
        return None
    p = urlparse(value)
    if p.username is None and p.password is None and p.scheme in ('http', 'https') and p.hostname in ('www.kuaishou.com', 'kuaishou.com') and re.fullmatch(r'/short-video/[A-Za-z0-9_-]+/?', p.path):
        return 'https://www.kuaishou.com' + p.path.rstrip('/')
    return None


def resolve(item):
    direct = page_url(item.get('post_url'))
    if direct:
        return direct, 'mcp_post_url', '接口原链，未打开核验', None
    found = set()
    evidence = []
    urls = (item.get('video_urls') or []) + ([item['cover_url']] if item.get('cover_url') else [])
    for url in urls:
        if not isinstance(url, str):
            continue
        p = urlparse(url)
        host = p.hostname or ''
        if p.username is not None or p.password is not None or p.scheme not in ('http', 'https') or not any(host == domain or host.endswith('.' + domain) for domain in ('kwaicdn.com', 'kwimgs.com', 'yximgs.com')):
            continue
        for key in parse_qs(p.query).get('clientCacheKey', []):
            match = re.fullmatch(r'(3x[a-z0-9]+)_[A-Za-z0-9_-]+\.[A-Za-z0-9]+', key)
            if match:
                found.add(match.group(1))
                evidence.append(key)
    if len(found) == 1:
        return 'https://www.kuaishou.com/short-video/' + next(iter(found)), 'media_clientCacheKey', '按分享标识补全，未逐条核验', sorted(set(evidence))
    return None, 'unresolved', '标识冲突' if found else '缺少可用作品链接', sorted(set(evidence))


def unwrap(raw):
    r = raw.get('result', raw)
    if raw.get('error') or r.get('isError'):
        raise ValueError('MCP error response')
    if 'structuredContent' in r:
        r = r['structuredContent']
    elif 'content' in r:
        r = json.loads(next(x['text'] for x in r['content'] if x.get('type') == 'text'))
    if r.get('success') is not True or r.get('code') != 200 or not isinstance(r.get('data', {}).get('items'), list):
        raise ValueError('Expected successful MCP response with data.items')
    return r['data']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('inputs', nargs='+', type=Path)
    ap.add_argument('--out', required=True, type=Path)
    args = ap.parse_args()
    rows = {}
    for i, source in enumerate(args.inputs, 1):
        data = unwrap(json.loads(source.read_text(encoding='utf-8')))
        for item in data['items']:
            if not isinstance(item.get('post_id'), str) or not isinstance(item.get('user_id'), str):
                raise ValueError('Expected string post_id and user_id')
            row = dict(item)
            url, origin, status, evidence = resolve(item)
            row.update(resolved_post_url=url, link_source=origin, link_status=status,
                       link_evidence=evidence, source_page=i, collected_at=data.get('collected_at'))
            rows[(row['user_id'], row['post_id'])] = row
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.out.suffix.lower() != '.json': raise ValueError('请选择 JSON 文件')
    with args.out.open('x', encoding='utf-8') as stream:
        json.dump(list(rows.values()),stream,ensure_ascii=False,indent=2)
    print(json.dumps({'rows': len(rows), 'links': sum(bool(r['resolved_post_url']) for r in rows.values())}))


if __name__ == '__main__':
    main()
