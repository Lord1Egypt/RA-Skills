#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# spec_from_ocr.py — v6.4 OCR全文MD → deck_spec.json 规则引擎(自动内容策划, 来源可追溯)
# 用法: python3 spec_from_ocr.py 全文识别.md --out deck_spec.json [--title 标题] [--max-pages 10]
# 规则: 金句候选(8-16字含中文标点) / 数据锚点(数字+单位) / 骨架短语(跨页≥3次) / 乱码行过滤
# 每页 spec 附 src(来源P页号), foot 自动标注「演讲 P0NN」——人工可回查校对
import json, re, argparse, sys, os
from collections import Counter

CJK_PUNCT = re.compile(r'[，。？！：、]')
NUM_UNIT = re.compile(r'(\d+(?:\.\d+)?)\s*(%|升/年|升|亿\+?|万|年|秒|马力|公里)')
JUNK_PAT = re.compile(r'(米源|米酒|米额|资料米|数据米|●|&|♪|\/{2,})')

def load_corrections():
    # v6.7: 载入OCR校对词典(高置信字形/噪点修正), 规划时自动应用; uncertain项不自动改
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     'templates', 'ocr_corrections.json')
    try:
        return json.load(open(p, encoding='utf-8')).get('corrections', {})
    except Exception:
        return {}

CORR = load_corrections()

def apply_corr(t):
    for old, new in CORR.items():
        if old in t:
            t = t.replace(old, new)
    return t

def parse_md(path):
    pages = []
    cur_no, cur = None, []
    for ln in open(path, encoding='utf-8'):
        m = re.match(r'##\s*P(\d+)', ln)
        if m:
            if cur_no is not None:
                pages.append((cur_no, cur))
            cur_no, cur = int(m.group(1)), []
        elif cur_no is not None:
            t = ln.strip()
            if t:
                cur.append(t)
    if cur_no is not None:
        pages.append((cur_no, cur))
    return pages

def clean_line(t):
    if len(t) > 18 or len(t) < 2:
        return None
    if JUNK_PAT.search(t):
        return None
    letters = [c for c in t if ord(c) < 128 and not c.isdigit() and c not in './%+ -']
    if letters and len(letters) / len(t) > 0.5:  # 字母占比高=乱码行(数字/单位不算)
        return None
    return t

def quote_size(n):
    if n <= 12: return 40
    if n <= 14: return 34
    if n <= 16: return 30
    return None  # 超长丢弃

def plan(md_path, out_path, title=None, max_pages=10, scheme="stage-evolution", img_dir=None, fullbleed=True):
    # img_dir: 原版 pdfimages 抽出的全幅图目录(img-000.jpg=P01); fullbleed: 是否把封面/正文升级为照片页
    pages = parse_md(md_path)
    cleaned = []  # (pno, [clean_lines])
    drop = Counter()
    for pno, lines in pages:
        cl = []
        for t in lines:
            c = clean_line(t)
            if c is None:
                drop['长行/乱码/来源行'] += 1
            else:
                c2 = apply_corr(c)
                if c2 != c:
                    drop['OCR校正'] = drop.get('OCR校正', 0) + 1
                cl.append(c2)
        cleaned.append((pno, cl))

    # 骨架短语: 词级切分(空格/标点/项目符), 2-4字词跨页≥3次
    cnt = Counter()
    for pno, lines in cleaned:
        words = set()
        for t in lines:
            for w in re.split(r'[\s，。：；、•·！？/（）()]+', t):
                if 2 <= len(w) <= 4 and not re.search(r'\d', w):
                    words.add(w)
        for w in words:
            cnt[w] += 1
    skeleton = [t for t, n in cnt.most_common(8) if n >= 3]

    # 候选提取(骨架先算好, 供金句过滤)
    quotes, anchors = [], []
    skel_set = set(skeleton)
    for pno, lines in cleaned:
        for t in lines:
            if re.search(r'[，。？]', t) and 8 <= len(t) <= 16:  # 须含句读(排除「标签：值」行)
                if re.search(r'[〉〈""''""]', t):
                    drop['证书/乱引号行'] += 1
                    continue
                words = [w for w in re.split(r'[\s，。：；、•·！？/（）()]+', t) if w]
                if words and all(w in skel_set for w in words):
                    drop['骨架结构行'] += 1  # 纯骨架词构成(如「环境•情绪，行为」), 非金句
                else:
                    quotes.append((pno, t))
            m = NUM_UNIT.search(t)
            if m and len(m.group(1)) >= 2 and not re.match(r'第\d', t):  # 只排「第N代」类碎片
                anchors.append((pno, t, m.group(1), m.group(2)))
    # 金句去重保序
    seen, qs = set(), []
    for pno, t in quotes:
        if t not in seen:
            seen.add(t); qs.append((pno, t))

    # 收尾金句: 含主角/谢谢/进化的优先; 缺则退化用 body 末条
    closing = [(p, t) for p, t in qs if re.search(r'主角|谢谢|进化|年轮|花开', t)]
    body = [(p, t) for p, t in qs if (p, t) not in closing]
    if not closing and body:
        closing = [body.pop()]

    spec_pages = []
    # P1 封面
    cover_t = title or (cleaned[0][1][0] if cleaned and cleaned[0][1] else "年度演讲")
    spec_pages.append({"type": "cover", "slogan": cover_t[:16],
                       "eyebrow_t": "年度演讲 · 舞台版", "foot": "",
                       "src": [cleaned[0][0]]})
    # P2 目录(骨架≥4条时)
    if len(skeleton) >= 4:
        spec_pages.append({"type": "toc", "eyebrow_t": "章节骨架",
                           "items": [["%02d" % (i + 1), s] for i, s in enumerate(skeleton[:4])],
                           "src": "skeleton"})
    # 正文: quote 为主, 每3条插1条 anchor(≤3) — v6.6按DNA字号阶梯分层(二级大字80-150pt占比高)
    n_anchor, ai = 0, 0
    def hero_pt(s):  # 巨数字号: 位数少→更大(贴合原版hero档150-250pt)
        n = len(s.replace('.',''))
        return 210 if n <= 2 else (170 if n <= 3 else 130)
    for pno, t in body:
        if len(spec_pages) >= max_pages - 1:
            break
        sz = quote_size(len(t))
        if sz is None:
            drop['金句超长'] += 1; continue
        # 短金句(≤9字)升级大字号, 贴合原版二级大字档
        if len(t) <= 9: sz = max(sz, 48)
        spec_pages.append({"type": "quote", "text": t, "size": sz, "src": [pno]})
        if n_anchor < 3 and len(spec_pages) % 4 == 0 and ai < len(anchors):
            apno, at, anum, aunit = anchors[ai]; ai += 1
            spec_pages.append({"type": "anchor", "eyebrow_t": "数据锚点", "num": anum,
                               "unit": " " + aunit, "desc": at, "foot": "",
                               "num_pt": hero_pt(anum), "src": [apno]})
            n_anchor += 1
    # 收尾
    if closing:
        pno, t = closing[0]
        sz = quote_size(len(t)) or 30
        spec_pages.append({"type": "quote", "text": t, "size": sz,
                           "eyebrow_t": cover_t[:12], "foot": "", "src": [pno]})
    # foot 溯源(保留 src 供照片页挂图)
    srcs = []
    for pg in spec_pages:
        src = pg.pop("src", None)
        srcs.append(src)
        if isinstance(src, list) and src and not pg.get("foot"):
            pg["foot"] = "（演讲 P%03d）" % src[0]
        elif src == "skeleton":
            pg["foot"] = "跨页高频短语自动聚类"

    # v6.5: 有原版全幅图时, 封面 + 每隔3页的quote升级为photo页(铺满原画面, 贴近原版)
    photo_pages = []
    if fullbleed and img_dir:
        def find_img(pno):
            if not pno: return None
            for ext in ('.jpg', '.png'):
                p = os.path.join(img_dir, "img-%03d%s" % (pno - 1, ext))
                if os.path.exists(p): return p
            return None
        # 封面挂图
        cover_src = srcs[0][0] if isinstance(srcs[0], list) and srcs[0] else 1
        ci = find_img(cover_src)
        if ci:
            spec_pages[0]["img"] = ci; photo_pages.append(1)
        # v6.6: 正文quote尽量挂原图(原版绝大多数页有全幅画面), 上限5张
        upgraded = 0
        for i in range(2, len(spec_pages)):
            if spec_pages[i]["type"] == "quote" and upgraded < 5:
                pno = srcs[i][0] if isinstance(srcs[i], list) and srcs[i] else None
                ii = find_img(pno)
                if ii:
                    q = spec_pages[i]
                    q["type"] = "photo"; q["img"] = ii
                    q["eyebrow_t"] = q.get("foot", "")[:10]
                    q["line"] = q.pop("text", "")
                    q.pop("size", None)
                    photo_pages.append(i + 1); upgraded += 1

    spec = {"out": out_path.replace('.json', '.pptx'), "scheme": scheme, "mode": "extend",
            "pages": spec_pages,
            "verify": {"keywords": {str(i + 1): [k for k in [p.get("slogan") or p.get("line") or p.get("text") or p.get("num") or (p.get("items") or [("", "")])[0][1]] if k] for i, p in enumerate(spec_pages)},
                        "photo_pages": photo_pages}}
    json.dump(spec, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print("SPEC OK ->", out_path, "pages:", len(spec_pages))
    print("骨架短语:", skeleton)
    print("金句候选 %d 条, 数据候选 %d 条, 丢弃 %s" % (len(qs), len(anchors), dict(drop)))
    for i, p in enumerate(spec_pages):
        print("  p%02d %-7s %s" % (i + 1, p["type"], (p.get("text") or p.get("slogan") or p.get("desc") or str(p.get("items")))[:22]))
    return spec

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default=None)
    ap.add_argument("--max-pages", type=int, default=10)
    ap.add_argument("--scheme", default="stage-evolution")
    ap.add_argument("--img-dir", default=None, help="原版全幅图目录(img-000.jpg=P01)")
    ap.add_argument("--no-fullbleed", action="store_true", help="禁用照片页升级")
    a = ap.parse_args()
    plan(a.md, a.out, a.title, a.max_pages, a.scheme, a.img_dir, not a.no_fullbleed)
