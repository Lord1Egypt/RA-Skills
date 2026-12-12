#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
播客批量解析工具（面向 100 集规模）

核心思路：小宇宙等平台都基于 RSS。播客的原始 RSS feed 会列出全部单集 +
音频直链(enclosure)。拿到 feed 后一次枚举全部单集，再分批交给 Cue Omni
Reader 解析，最后汇总成合集。100 集规模靠的是这条自动化管线，而不是手动发链接。

用法：
  1) 按播客名反查 RSS feed（走 iTunes 目录，免费）:
     python3 podcast_rss_batch.py --find "硅谷101"
  2) 列出某 feed 的全部单集（只列不解析、不花钱）:
     python3 podcast_rss_batch.py --feed "<RSS_URL>" --list
  3) 批量解析（分批 + 断点续传，运行中断再跑同一命令会跳过已完成）:
     python3 podcast_rss_batch.py --feed "<RSS_URL>" --parse --limit 100 --batch 3
  4) 小宇宙主页兜底（只有最近约15集，无 feed 时用）:
     python3 podcast_rss_batch.py --xz <podcast_id> --list

鉴权：从 ~/.cue/config.json 读取 api_key（不回显）。
"""
import argparse, json, os, re, subprocess, time, hashlib, urllib.parse
import xml.etree.ElementTree as ET

CUE_CFG = os.path.expanduser('~/.cue/config.json')
MCP_EP = 'https://mcp.cuecue.cn/api/omni-reader/mcp/'
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'podcast_batch_results')
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
STOP = {'completed', 'failed', 'cancelled', 'canceled'}


def curl(url, timeout=40):
    p = subprocess.run(['curl', '-sSL', '--compressed', '--max-time', str(timeout), '-A', UA, url],
                       capture_output=True)
    return p.stdout.decode('utf-8', 'ignore')


# ---------- Apple lookup 全量枚举（关键：绕开小宇宙网页端 15 集限制） ----------
def find_apple_collection(name):
    """按名字找 Apple Podcasts 节目 ID（返回 collectionId / feedUrl / trackCount）。"""
    q = urllib.parse.quote(name)
    url = f'https://itunes.apple.com/search?term={q}&entity=podcast&limit=20&country=cn'
    try:
        d = json.loads(curl(url, 20))
    except Exception as e:
        raise SystemExit(f'iTunes 查询失败: {e}')
    out = []
    for r in d.get('results', []):
        if name.replace(' ', '')[:3] in r.get('collectionName', '').replace(' ', '')[:10]:
            out.append({'name': r.get('collectionName'), 'artist': r.get('artistName'),
                        'collectionId': r.get('collectionId'), 'feed': r.get('feedUrl'),
                        'trackCount': r.get('trackCount')})
    return out


def list_apple(collection_id, limit=0):
    """用 Apple lookup + entity=podcastEpisode 一次拿全量单集（含早期音频直链）。"""
    url = f'https://itunes.apple.com/lookup?id={collection_id}&entity=podcastEpisode&limit=200'
    try:
        d = json.loads(curl(url, 40))
    except Exception as e:
        raise SystemExit(f'Apple lookup 失败: {e}')
    eps = []
    for x in d.get('results', []):
        if x.get('wrapperType') != 'podcastEpisode' or not x.get('episodeUrl'):
            continue
        eps.append({'guid': str(x.get('trackId')), 'title': x.get('trackName', ''),
                    'audio': x['episodeUrl'], 'pubDate': x.get('releaseDate', '')[:10],
                    'duration_ms': x.get('trackTimeMillis', 0)})
    eps.sort(key=lambda e: e['pubDate'])
    if limit:
        eps = eps[:limit]
    return eps


# ---------- RSS 发现 ----------
def find_feeds(name):
    q = urllib.parse.quote(name)
    url = f'https://itunes.apple.com/search?term={q}&entity=podcast&limit=20&country=cn'
    try:
        d = json.loads(curl(url, 20))
    except Exception as e:
        raise SystemExit(f'iTunes 查询失败: {e}')
    out = []
    for r in d.get('results', []):
        if name.replace(' ', '')[:3] in r.get('collectionName', '').replace(' ', '')[:8]:
            out.append({'name': r.get('collectionName'), 'artist': r.get('artistName'),
                        'feed': r.get('feedUrl'), 'trackCount': r.get('trackCount'),
                        'id': r.get('collectionId')})
    return out


# ---------- RSS 解析 ----------
def list_feed(feed):
    raw = curl(feed, 45)
    if not raw:
        raise SystemExit('抓取 feed 失败（可能需鉴权或网络不通）')
    raw = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', raw)
    try:
        root = ET.fromstring(raw)
    except Exception as e:
        raise SystemExit(f'RSS 解析失败: {e}')
    ch = root.find('.//channel')
    nodes = ch.findall('item') if ch is not None else root.findall('.//item')
    out = []
    for item in nodes:
        enc = item.find('enclosure')
        if enc is None or not enc.get('url'):
            continue
        audio = enc.get('url')
        guid = (item.findtext('guid') or '').strip() or hashlib.md5(audio.encode()).hexdigest()
        title = (item.findtext('title') or '').strip()
        pub = (item.findtext('pubDate') or '')[:16]
        out.append({'guid': guid, 'title': title, 'audio': audio, 'pubDate': pub})
    return out


def list_xz(pid):
    h = curl(f'https://www.xiaoyuzhoufm.com/podcast/{pid}', 25)
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', h, re.S)
    if not m:
        raise SystemExit('未找到页面数据')
    p = json.loads(m.group(1))['props']['pageProps']['podcast']
    eps = [{'guid': e['eid'], 'title': e['title'],
            'audio': (e.get('enclosure') or {}).get('url'),
            'pubDate': str(e.get('pubDate', ''))[:16]}
           for e in p.get('episodes', []) if (e.get('enclosure') or {}).get('url')]
    return p.get('title'), p.get('episodeCount'), eps


# ---------- Cue 解析 ----------
def mcp_call(name, args, timeout=75):
    body = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                       'params': {'name': name, 'arguments': args}}, ensure_ascii=False).encode()
    key = json.load(open(CUE_CFG))['api_key']
    p = subprocess.run(['curl', '-sS', '--max-time', str(timeout), '-X', 'POST', MCP_EP,
        '-H', 'Authorization: Bearer ' + key, '-H', 'Content-Type: application/json',
        '-H', 'Accept: application/json, text/event-stream', '--data-binary', body],
        capture_output=True, text=True)
    for line in p.stdout.splitlines():
        line = line.strip()
        if line.startswith('data: '):
            line = line[6:]
        if line.startswith('{'):
            r = json.loads(line)
            if 'result' in r:
                txt = ''.join(c.get('text', '') for c in r['result'].get('content', []))
                try:
                    return json.loads(txt)
                except Exception:
                    return {'_raw': txt}
            if 'error' in r:
                return {'_error': r['error']}
    return {'_transport_error': (p.stderr[:200] or 'no response')}


def state_path(tag):
    return os.path.join(RESULTS_DIR, 'state_' + hashlib.md5(tag.encode()).hexdigest()[:12] + '.json')


def save_state(sp, st):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    tmp = sp + '.tmp'
    json.dump(st, open(tmp, 'w'), ensure_ascii=False, indent=1)
    os.replace(tmp, sp)


def parse_all(eps, tag, batch):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    sp = state_path(tag)
    st = json.load(open(sp)) if os.path.exists(sp) else {}
    for e in eps:
        st.setdefault(e['guid'], dict(e, status='pending'))
    left = [e['guid'] for e in eps if st[e['guid']]['status'] not in STOP]
    print(f'待解析 {len(left)} 集（总 {len(eps)}），每批 {batch}', flush=True)
    for i in range(0, len(left), batch):
        ops = {}
        for g in left[i:i + batch]:
            r = mcp_call('parse', {'source': st[g]['audio'], 'detail': 'text'})
            op = r.get('operation_id')
            if op:
                ops[g] = op
                st[g].update(status='submitted', op_id=op)
                print(f'  提交 {st[g]["title"][:34]} -> {op}', flush=True)
            else:
                st[g].update(status='failed', detail=str(r)[:300])
                print(f'  提交失败 {st[g]["title"][:34]}: {str(r)[:110]}', flush=True)
        save_state(sp, st)
        deadline = time.time() + 1200
        while ops and time.time() < deadline:
            for g, op in list(ops.items()):
                r = mcp_call('get_parse_status', {'operation_id': op, 'wait_ms': 20000})
                s = str(r.get('status', '')).lower()
                if s in STOP:
                    if s == 'completed':
                        res = r.get('result')
                        text = res if isinstance(res, str) else (res or {}).get('text') or r.get('text') or ''
                        fn = os.path.join(RESULTS_DIR, g + '.txt')
                        open(fn, 'w').write(text)
                        st[g].update(status='completed', file=fn, chars=len(text))
                    else:
                        st[g].update(status='failed', detail=str(r)[:300])
                    save_state(sp, st)
                    ops.pop(g)
                    print(f'  {st[g]["status"]:10} {st[g]["title"][:40]}', flush=True)
            if ops:
                time.sleep(6)
        time.sleep(2)
    ok = sum(1 for e in eps if st[e['guid']]['status'] == 'completed')
    print(f'完成 {ok}/{len(eps)}。状态文件: {sp}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--find', help='按播客名反查 RSS feed')
    ap.add_argument('--apple-find', help='按播客名查 Apple 节目 ID（全量入口）')
    ap.add_argument('--apple', help='Apple collectionId，一次拉全量单集(含音频直链)')
    ap.add_argument('--feed', help='RSS feed URL')
    ap.add_argument('--xz', help='小宇宙 podcast id（兜底，约15集）')
    ap.add_argument('--list', action='store_true', help='只列单集不解析')
    ap.add_argument('--parse', action='store_true', help='批量解析')
    ap.add_argument('--limit', type=int, default=0, help='只处理前 N 集（0=全部）')
    ap.add_argument('--batch', type=int, default=3, help='每批并发（≤7，建议3）')
    a = ap.parse_args()

    tag = None
    if a.find:
        rows = find_feeds(a.find)
        if not rows:
            print('未找到匹配播客（可能未上架 Apple 目录）')
        for r in rows:
            print(json.dumps(r, ensure_ascii=False))
        return
    if a.apple_find:
        rows = find_apple_collection(a.apple_find)
        if not rows:
            print('未找到匹配播客')
        for r in rows:
            print(json.dumps(r, ensure_ascii=False))
        return
    if a.apple:
        eps = list_apple(a.apple, a.limit)
        tag = 'apple:' + str(a.apple)
        print(f'Apple 全量单集: {len(eps)} 集')
    elif a.feed:
        eps = list_feed(a.feed)
        tag = 'feed:' + a.feed
        print(f'feed 共 {len(eps)} 集带音频')
    elif a.xz:
        title, count, eps = list_xz(a.xz)
        tag = 'xz:' + a.xz
        print(f'{title}｜标注共 {count} 集｜页面可得 {len(eps)} 集' + ('（网页端限制，其余需 feed）' if count and count > len(eps) else ''))
    else:
        ap.print_help()
        return

    if a.limit:
        eps = eps[:a.limit]
    if a.list or not a.parse:
        for i, e in enumerate(eps, 1):
            print(f'{i:3}. [{e["pubDate"]}] {e["title"][:66]}')
            print(f'      {e["audio"][:100]}')
        return
    parse_all(eps, tag, a.batch)


if __name__ == '__main__':
    main()
