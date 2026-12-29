#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch a WeChat Official Account article and download its body images.

Many mp.weixin.qq.com articles put all event details inside images; plain HTML
text extraction returns only the byline. This script downloads the body images
so they can be read visually with ViewImage.

Usage:
    python wechat_images.py <article_url> <output_dir>

Prints the article title and a JSON manifest of downloaded image paths.
"""
import html
import json
import os
import re
import ssl
import sys
import urllib.request

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')


def fetch(url, referer='https://mp.weixin.qq.com/'):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Referer': referer})
    with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
        return r.read()


def ext_from_magic(data):
    if data.startswith(b'\x89PNG'):
        return '.png'
    if data.startswith(b'\xff\xd8'):
        return '.jpg'
    if data.startswith(b'GIF8'):
        return '.gif'
    if data.startswith(b'RIFF') and b'WEBP' in data[:16]:
        return '.webp'
    return '.img'


def main():
    if len(sys.argv) != 3:
        print('Usage: python wechat_images.py <article_url> <output_dir>')
        sys.exit(1)
    url, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    raw = fetch(url).decode('utf-8', errors='replace')

    m = re.search(r'<h1[^>]*class="rich_media_title"[^>]*>(.*?)</h1>', raw, re.S)
    title = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else ''

    m = re.search(r'id="js_content"[^>]*>(.*)', raw, re.S)
    body = m.group(1)[:300000] if m else ''
    urls = re.findall(r'data-src="(.*?)"', body)

    items = []
    for i, u in enumerate(urls):
        try:
            data = fetch(html.unescape(u))
            ext = ext_from_magic(data)
            path = os.path.join(outdir, f'img_{i}{ext}')
            with open(path, 'wb') as f:
                f.write(data)
            items.append({'index': i, 'path': path, 'bytes': len(data), 'url': u})
        except Exception as e:
            items.append({'index': i, 'error': str(e), 'url': u})

    manifest = {'title': title, 'source_url': url, 'images': items}
    with open(os.path.join(outdir, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print('TITLE:', title)
    print(json.dumps(items, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
