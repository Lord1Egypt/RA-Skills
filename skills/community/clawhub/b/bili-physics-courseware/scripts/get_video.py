# -*- coding: utf-8 -*-
"""Bilibili video metadata & direct MP4 download (login-free, 360P via html5 platform).

Usage:
  python get_video.py info BVxxxxxxxx <out.txt>          # write title / pages / cid / duration (UTF-8)
  python get_video.py download BVxxxx <page> <dest.mp4> [out.txt]

Always write results to a FILE (UTF-8), not stdout -- PowerShell in this
environment decodes stdout as GBK and garbles Chinese. Caller then Reads the file.
"""
import json
import sys
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
HEADERS = {"User-Agent": UA, "Referer": "https://www.bilibili.com"}


def emit(lines, out):
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        print(f"written: {out} ({len(lines)} lines)")
    else:
        print("\n".join(lines))


def api(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def info(bvid, out):
    d = api(f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}")
    if d.get("code") != 0:
        emit([f"API error: code={d.get('code')} msg={d.get('message')}"], out)
        return
    data = d["data"]
    lines = [f"TITLE: {data['title']}", f"UP: {data['owner']['name']}"]
    for p in data["pages"]:
        lines.append(f"p{p['page']}: {p['part']} | cid={p['cid']} | dur={p['duration']}s")
    emit(lines, out)


def download(bvid, page, dest, out=None):
    lines = []
    d = api(f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}")
    cid = None
    for p in d["data"]["pages"]:
        if p["page"] == int(page):
            cid = p["cid"]
            break
    if cid is None:
        lines.append(f"page {page} not found; pages: {[p['page'] for p in d['data']['pages']]}")
        emit(lines, out)
        return
    u = api(f"https://api.bilibili.com/x/player/playurl?bvid={bvid}&cid={cid}&qn=32&type=mp4&platform=html5")
    if u.get("code") != 0:
        lines.append(f"playurl error: code={u.get('code')} msg={u.get('message')}")
        emit(lines, out)
        return
    url = u["data"]["durl"][0]["url"]
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    import os
    lines.append(f"downloaded: {dest} size={os.path.getsize(dest)}")
    emit(lines, out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "info":
        info(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    elif cmd == "download":
        download(sys.argv[2], sys.argv[3], sys.argv[4],
                 sys.argv[5] if len(sys.argv) > 5 else None)
    else:
        print(__doc__)
