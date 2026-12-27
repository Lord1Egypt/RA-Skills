#!/usr/bin/env python3
"""
批量重命名115网盘"云下载"目录中的文件夹
115脏名 → 模糊匹配NAS干净名 → 重命名为NAS干净名
"""
import os, re, sys, subprocess
from difflib import SequenceMatcher

RENAMER_SCRIPT = "/home/skyone/.openclaw/scripts/115-renamer/115.js"
NAS_DIRS = ['/mnt/media/115', '/mnt/media/电影']
CLOUD_CID = "1870455255659183041"
MIN_SCORE = 0.50  # 低于此分数不执行

# 扫描NAS所有干净文件夹
NAS_CLEAN = []  # full name (带年份)
NAS_CORE  = []  # 仅核心名（去掉年份括号，用于匹配）
def strip_year(name):
    """去掉 (年份) 后缀，用于纯名匹配"""
    return re.sub(r'\s*\(?(19|20)\d{2}\)?\s*$', '', name).strip().lower()
for d in NAS_DIRS:
    if os.path.exists(d):
        for n in os.listdir(d):
            p = os.path.join(d, n)
            if os.path.isdir(p):
                NAS_CLEAN.append(n)
                NAS_CORE.append(strip_year(n))

print(f"NAS干净文件夹: {len(NAS_CLEAN)} 个")

# 加载115云下载目录
sys.path.insert(0, '/home/skyone/.openclaw/scripts/movie-monitor')
from client_115 import Client115
c = Client115()
c.load_cookie()
r = c.session.get(
    f"https://webapi.115.com/files?aid=1&cid={CLOUD_CID}&limit=500&offset=0&natsort=1",
    timeout=30
)
items_115 = r.json().get('data', [])
keywords = ['6v电影', '地址发布页', 'www.6v123', 'www.dygang', '收藏不迷路', '电影港']
dirty_items = [
    f for f in items_115
    if f.get('n') and f.get('fc') == 0 and any(k in f['n'] for k in keywords)
]
print(f"115脏名文件夹: {len(dirty_items)} 个")

def clean(name):
    base = name
    for k in keywords + ['dygang']:
        base = re.sub(re.escape(k), '', base, flags=re.IGNORECASE)
    # 移除域名后缀（直接替换，比\b更可靠）
    for tld in ['com', 'net', 'me', 'cc', 'org', 'cn']:
        base = re.sub(r'\b' + tld + r'\b', '', base, flags=re.IGNORECASE)
        base = base.replace('.' + tld, '')
    base = re.sub(r'[.\-—_·【】（）()《》<> /\\|?*!@#$%^&+=,，\[\]]+', ' ', base)
    base = re.sub(r'\s+', ' ', base).strip()
    return base.lower()

def best_match(query, candidates_cores):
    best, bs = None, 0
    for i, core in enumerate(candidates_cores):
        s = SequenceMatcher(None, query, core).ratio()
        if s > bs:
            best, bs = i, s
    return best, bs

def rename_115(fid, new_name, cid):
    result = subprocess.run(
        ['/usr/bin/node', RENAMER_SCRIPT, 'rename', str(fid), new_name, str(cid)],
        capture_output=True, text=True, timeout=30
    )
    return '重命名成功' in result.stdout, result.stdout[:200]

def find_file_in_folder(folder_cid):
    from client_115 import Client115
    c2 = Client115()
    c2.load_cookie()
    r2 = c2.session.get(
        f"https://webapi.115.com/files?aid=1&cid={folder_cid}&limit=100&offset=0",
        timeout=30
    )
    data = r2.json()
    if data.get('state') != True:
        return None, None
    for f in data.get('data', []):
        if f.get('fc') == 1:
            ext = os.path.splitext(f.get('n', ''))[1].lower()
            if ext in ['.mp4', '.mkv', '.avi', '.rmvb', '.mov', '.flv', '.wmv', '.mpeg', '.mpg', '.iso']:
                return f.get('fid'), f.get('n')
    return None, None

# 匹配
to_execute = []   # score >= MIN_SCORE
to_review  = []   # score < MIN_SCORE 但nas_name存在
no_match   = []

for item in dirty_items:
    old = item['n']
    cn = clean(old)
    if not cn:
        no_match.append((old, '无法提取干净名'))
        continue
    idx, score = best_match(cn, NAS_CORE)
    if idx is None:
        no_match.append((old, None, 0))
    elif score >= MIN_SCORE:
        to_execute.append((old, NAS_CLEAN[idx], score, item['cid']))
    else:
        to_review.append((old, NAS_CLEAN[idx], score))

print(f"\n{'='*60}")
print(f"可直接执行 (≥{MIN_SCORE}): {len(to_execute)} 个")
for old, nas_name, score, _ in to_execute:
    print(f"  ✅ {old}")
    print(f"     → {nas_name}  [{score:.2f}]")

if to_review:
    print(f"\n需人工确认 (<{MIN_SCORE}): {len(to_review)} 个")
    for old, nas_name, score in to_review:
        print(f"  ⚠️  {old}")
        print(f"     → {nas_name}  [{score:.2f}]")

print(f"\n无法匹配: {len(no_match)} 个")
for old, *rest in no_match[:5]:
    print(f"  ❌ {old}")

if not to_execute:
    print("无可执行项，退出")
    sys.exit(0)

# 执行
print(f"\n{'='*60}")
confirm = input(f"确认执行 {len(to_execute)} 个重命名？(y/n): ").strip().lower()
if confirm != 'y':
    print('已取消')
    sys.exit(0)

ok_count, fail_count = 0, 0
for old, nas_name, score, folder_cid in to_execute:
    print(f"\n📁 {old} → {nas_name}")
    ok, msg = rename_115(folder_cid, nas_name, CLOUD_CID)
    if not ok:
        print(f"  ❌ {msg[:100]}")
        fail_count += 1
        continue
    print(f"  ✅ 文件夹已重命名")
    # 重命名内部视频文件
    file_fid, file_old_name = find_file_in_folder(folder_cid)
    if file_fid and file_old_name:
        ext = os.path.splitext(file_old_name)[1]
        new_file = nas_name + ext
        ok2, msg2 = rename_115(file_fid, new_file, folder_cid)
        if ok2:
            print(f"  ✅ 文件: {file_old_name} → {new_file}")
        else:
            print(f"  ⚠ 文件: {msg2[:80]}")
    ok_count += 1

print(f"\n{'='*60}")
print(f"完成！成功 {ok_count}，失败 {fail_count}")
if to_review:
    print(f"另有 {len(to_review)} 个需人工确认")
