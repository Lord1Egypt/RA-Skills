#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_br.py —— 贝莱德风格 BII 简报的交付前体检（7 门）。

为什么必须跑：
  「风格重定向」最容易出的两类事故是——
   (a) **内容被悄悄改动**：正则注入误伤了正文/图表脚本。本脚本用「可见文本词元多重集」
       比对源件与产物，只允许产物多出「本次明确注入的那几句」，其余必须逐字一致。
   (b) **版式被装饰挤爆**：某页溢出成两页。本脚本核对 PDF 页数 == section 数，
       并单独核对 MediaBox（A4 横向 841.92×594.96pt）。

用法：
  python3 check_br.py OUT.html --src SRC.html --pdf OUT.pdf [--pptx OUT.pptx] \
      [--pages 22] [--layout a4|169] [--strict-2027] [--json report.json]
退出码：0 全过；1 有门不过。

  --layout 169     页数与 MediaBox 按 tokens.geometry_169（960×540pt，2027 演示版式）核对；
                   缺省 a4 维持既有行为。
  --strict-2027    追加 4 门 2027 opt-in 体检（门8–门11）：眉色不混页 / 黑白表禁彩色 /
                   sage 绿仅限链路终端 / 估计线族 ≥3 层。不传则保持经典 7 门。
"""
import argparse
import collections
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOKENS_PATH = os.path.normpath(os.path.join(HERE, '..', 'assets', 'br_tokens.json'))

SCRIPT_RE = re.compile(r'<script[\s\S]*?</script>', re.I)
STYLE_RE = re.compile(r'<style[\s\S]*?</style>', re.I)
TAG_RE = re.compile(r'<[^>]+>')
CJK = re.compile(r'[\u4e00-\u9fff]')
WORD = re.compile(r'[\u4e00-\u9fff]|[A-Za-z0-9][A-Za-z0-9.,%+\-]*')


def visible_tokens(html):
    """去掉 script/style/标签，压空白，按「汉字单字 + 拉丁数字串」切词元。"""
    h = SCRIPT_RE.sub(' ', html)
    h = STYLE_RE.sub(' ', h)
    h = TAG_RE.sub(' ', h)
    h = h.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    return collections.Counter(WORD.findall(h))


class Checker:
    def __init__(self):
        self.rows = []
        self.ok = True

    def gate(self, no, name, passed, detail):
        self.rows.append({'gate': no, 'name': name, 'pass': bool(passed), 'detail': detail})
        if not passed:
            self.ok = False
        print('%s 门%-2s %-22s %s' % ('✅' if passed else '❌', no, name, detail))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('html')
    ap.add_argument('--src', required=True)
    ap.add_argument('--pdf', default=None)
    ap.add_argument('--pptx', default=None)
    ap.add_argument('--pages', type=int, default=None)
    ap.add_argument('--layout', choices=['a4', '169'], default='a4',
                    help='a4=A4 横向（默认）；169=960×540pt 16:9（2027 演示版式）')
    ap.add_argument('--strict-2027', action='store_true',
                    help='追加门8–门11（2027 opt-in 体检）')
    ap.add_argument('--json', default=None)
    a = ap.parse_args()

    tokens = json.load(io.open(TOKENS_PATH, encoding='utf-8'))
    geo = tokens['geometry_169'] if a.layout == '169' else tokens['geometry']
    expected = a.pages or geo['expected_pages']
    C = Checker()
    n_gates_total = 11 if a.strict_2027 else 7

    out = io.open(a.html, encoding='utf-8').read()
    src = io.open(a.src, encoding='utf-8').read()

    # ── 门 1 · 结构：section 数 + 装饰件齐备 ────────────────────────────────
    n_sec = len(re.findall(r'<section\b[^>]*class="(?:cover|page)"', out))
    n_tab = len(re.findall(r'data-br-tab="', out))
    n_code = len(re.findall(r'class="br-code"', out))
    C.gate(1, '结构完整性',
           n_sec == expected and n_tab == expected and n_code == expected,
           'section %d / 书签 %d / 页脚编号 %d（期望各 %d）' % (n_sec, n_tab, n_code, expected))

    # ── 门 2 · 品牌令牌与必备装饰结构 ──────────────────────────────────────
    missing = [k for k in tokens['required_structures'] if k not in out]
    C.gate(2, '品牌令牌/装饰结构', not missing,
           '全部到位' if not missing else '缺：%s' % missing)

    # ── 门 3 · 源色无残留（色板确实被重定向了） ─────────────────────────────
    residual = {}
    for bad in tokens['forbidden_after_inject']:
        n = len(re.findall(re.escape(bad), out, re.I))
        if n:
            residual[bad] = n
    C.gate(3, '源色板无残留', not residual,
           '已清空' if not residual else '残留：%s' % residual)

    # ── 门 4 · 分类色相未塌缩（7 槽仍在） ──────────────────────────────────
    ramp = tokens['categorical_ramp']
    hits = {k: len(re.findall(re.escape(v), out, re.I)) for k, v in ramp.items() if not k.startswith('_')}
    gone = [k for k, n in hits.items() if n == 0]
    C.gate(4, '分类色相可区分', not gone,
           '7 槽齐备 %s' % hits if not gone else '丢失色相：%s' % gone)

    # ── 门 5 · 内容零改动（可见文本词元比对） ──────────────────────────────
    # 白名单不写死，而是「从 DOM 里反推本次真正注入了什么」——
    # 写死白名单只会掩盖真正的注入事故（v1.0.0 就是这么误报的）。
    ts, to = visible_tokens(src), visible_tokens(out)

    def cv_brand(h):
        m = re.search(r'<div class="cv-brand">([^<]*)<span>(.*?)</span>', h, re.S)
        return (m.group(1).strip(), m.group(2).strip()) if m else ('', '')

    s_line, s_sub = cv_brand(src)
    o_line, o_sub = cv_brand(out)
    note = re.search(r'<span class="br-style-note">(.*?)</span>', out, re.S)
    note = note.group(1) if note else ''
    code = re.search(r'<span class="br-code">(.*?)</span>', out, re.S)
    code = code.group(1) if code else ''
    n_codes = len(re.findall(r'class="br-code"', out))
    prefix = o_sub[:-len(s_sub)] if (s_sub and o_sub.endswith(s_sub)) else ''

    allowed_extra = visible_tokens(o_line) + visible_tokens(prefix) + visible_tokens(note)
    for _ in range(n_codes):
        allowed_extra += visible_tokens(code)
    # 允许消失的：仅限被替换掉的原品牌行
    allowed_gone = visible_tokens(s_line) - visible_tokens(o_line)

    only_out = to - ts
    only_src = ts - to
    bad_extra = {k: v for k, v in only_out.items() if v > allowed_extra.get(k, 0)}
    bad_gone = {k: v for k, v in only_src.items() if v > allowed_gone.get(k, 0)}
    C.gate(5, '内容零改动',
           not bad_gone and not bad_extra,
           ('可见文本与源件逐字一致（产物多出的 %d 个词元全部来自注入文案：品牌行/风格声明/页脚编号）'
            % sum(only_out.values())) if not (bad_gone or bad_extra)
           else '疑似丢失：%s ｜ 疑似误注入：%s'
                % (dict(list(bad_gone.items())[:8]), dict(list(bad_extra.items())[:8])))

    # ── 门 6 · PDF 页数与页面尺寸 ─────────────────────────────────────────
    if a.pdf and os.path.exists(a.pdf):
        info = subprocess.run(['pdfinfo', a.pdf], capture_output=True, text=True).stdout
        npg = int(re.search(r'^Pages:\s+(\d+)', info, re.M).group(1))
        m = re.search(r'^Page size:\s+([\d.]+)\s+x\s+([\d.]+)', info, re.M)
        w, h = float(m.group(1)), float(m.group(2))
        ew, eh = geo['media_box_pt'][2], geo['media_box_pt'][3]
        size_ok = abs(w - ew) < 0.6 and abs(h - eh) < 0.6
        C.gate(6, 'PDF 页数/尺寸',
               npg == expected and size_ok,
               '%d 页（期望 %d）· %.2f×%.2f pt%s'
               % (npg, expected, w, h, '' if size_ok else ' —— 尺寸不符，检查 @page'))
    else:
        C.gate(6, 'PDF 页数/尺寸', False, '未提供 --pdf 或文件不存在')

    # ── 门 7 · PPTX 结构 ─────────────────────────────────────────────────
    if a.pptx and os.path.exists(a.pptx):
        try:
            from pptx import Presentation
            prs = Presentation(a.pptx)
            ns = len(prs.slides)
            w_in = prs.slide_width / 914400.0
            h_in = prs.slide_height / 914400.0
            ew_in, eh_in = geo['media_box_pt'][2] / 72, geo['media_box_pt'][3] / 72
            pics = [sum(1 for sh in s.shapes if sh.shape_type == 13) for s in prs.slides]
            notes = [len((s.notes_slide.notes_text_frame.text or '').strip()) for s in prs.slides]
            ok = (ns == expected and all(p == 1 for p in pics) and min(notes) > 0
                  and abs(w_in - ew_in) < 0.02 and abs(h_in - eh_in) < 0.02)
            C.gate(7, 'PPTX 结构', ok,
                   '%d 页 · %.2f×%.2f in · 每页图 %s · 备注最少 %d 字'
                   % (ns, w_in, h_in, '1 张' if all(p == 1 for p in pics) else pics, min(notes)))
        except Exception as e:
            C.gate(7, 'PPTX 结构', False, '读取失败：%s' % e)
    else:
        C.gate(7, 'PPTX 结构', False, '未提供 --pptx 或文件不存在')

    # ── 门 8–11 · 2027 opt-in 体检（--strict-2027 时启用）───────────────────
    # 依据 docs/br2027outlook_design_study.md 实测纪律：
    #   眉色同页不混主题段；黑白 conviction 表页禁品牌彩；鼠尾草绿仅限链路终端；
    #   估计渐隐线族 ≥3 层 tint。
    if a.strict_2027:
        sections = re.findall(r'<section\b[^>]*>.*?</section>', out, re.S)
        page_secs = [s for s in sections if re.search(r'class="(?:[^"]*\b)?(page|cover)\b', s)]

        # 门 8 · 章节眉标签三色：同一 <section> 内红/黄/粉眉色至多出现一种（p16 起转黑不限制）
        # 判据只检视眉标签元素自身（开标签内的类名/内联样式）；数据区黑眉页的正文配色不受限
        # （2027 实测：p18 资产地图黑眉 + 红/黄/粉正文峰值属合规形态，不应误报）
        mixed = []
        for i, s in enumerate(page_secs, 1):
            kinds = set()
            for tag in re.findall(r'<[^>]*br-eyebrow[^>]*>', s):
                for k, hexv in (('red', '#FF4713'), ('yellow', '#FFCE00'), ('pink', '#FC9BB3')):
                    if re.search(r'br-eyebrow(?:-%s)\b' % k, tag) or hexv.lower() in tag.lower():
                        kinds.add(k)
            if len(kinds) > 1:
                mixed.append({'section': i, 'colors': sorted(kinds)})
        C.gate(8, '眉色不混页（2027）', not mixed,
               '全部单色' if not mixed else '混色页：%s' % mixed[:4])

        # 门 9 · 全黑白 conviction 表：.br-bw-table 所在 section 内禁品牌彩
        BRAND27 = ['#FF4713', '#FFCE00', '#FC9BB3', '#FF9171', '#FFE67F',
                   '#FFB5A1', '#59B394', '#A5D6C5', '#FFDF59']
        dirty = []
        for i, s in enumerate(page_secs, 1):
            if '.br-bw-table' not in s and 'br-bw-table' not in s:
                continue
            found = sorted({c for c in BRAND27 if c.lower() in s.lower()})
            if found:
                dirty.append({'section': i, 'colors': found})
        C.gate(9, '黑白表禁彩（2027）', not dirty,
               '无彩色渗入' if not dirty else '违例页：%s' % dirty[:4])

        # 门 10 · 鼠尾草绿仅限链路终端：出现 sage 色的 section 必须同时使用 .br-flow 体系
        SAGE = ('#59B394', '#A5D6C5')
        stray = []
        for i, s in enumerate(page_secs, 1):
            has_sage = any(c.lower() in s.lower() for c in SAGE)
            if has_sage and 'br-flow' not in s:
                stray.append(i)
        C.gate(10, 'sage 绿仅链路终端（2027）', not stray,
               '全部在 .br-flow 语境' if not stray else '脱离链路语境的页：%s' % stray[:6])

        # 门 11 · 估计线族 ≥3 层 tint：.br-fade 存在时，s1..s5 至少出现 3 层
        if '.br-fade' in out or 'class="br-fade' in out:
            lv = sum(1 for k in ('s1', 's2', 's3', 's4', 's5')
                     if re.search(r'br-fade[\s\S]{0,4000}?\.%s\b' % k, out)
                     or re.search(r'class="[^"]*\b%s\b' % k, out))
            C.gate(11, '估计线族层数（2027）', lv >= 3,
                   '检测到 %d 层（≥3 合规）' % lv)
        else:
            C.gate(11, '估计线族层数（2027）', True, '未使用 .br-fade（跳过，合规）')

    print('\n%s  体检：%d/%d 通过'
          % ('🎉 全部通过' if C.ok else '⚠️  有门未过',
             sum(1 for r in C.rows if r['pass']), n_gates_total))
    if a.json:
        io.open(a.json, 'w', encoding='utf-8').write(
            json.dumps({'ok': C.ok, 'gates': C.rows}, ensure_ascii=False, indent=2))
    return 0 if C.ok else 1


if __name__ == '__main__':
    sys.exit(main())
