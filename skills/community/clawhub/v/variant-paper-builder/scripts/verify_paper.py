# -*- coding: utf-8 -*-
"""
verify_paper.py —— 变式试卷机械交叉校验（通用版）
用法: python verify_paper.py <工作目录> [数值验证脚本名] [题库文件名] [配置文件名]
工作目录需包含: 题库 json + 配置 json（与 build_paper.py 相同，默认 questions.json / config.json）
可选项: 第 2 个参数为数值验证脚本文件名（相对工作目录），存在则先执行之。
校验项: 题号完整性 / 挖空总数 / 解析卷要素计数（答案·解析·考点，变式题另计变式说明） /
        关键答案串命中 / 挖空-答案配对（选择题·多选题·解答题豁免）/ 原卷无答案泄漏 / 答题表行数
"""
import json, os, re, subprocess, sys
from docx import Document

BASE = sys.argv[1]
QFILE = sys.argv[3] if len(sys.argv) > 3 else "questions.json"
CFILE = sys.argv[4] if len(sys.argv) > 4 else "config.json"
OUT = None
MUST = {}  # 由 questions.json 推导：每题取 answer 第一条的前 12 字符作关键串

results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(('PASS' if cond else 'FAIL'), name, detail)

def doc_text(path):
    doc = Document(path)
    return "\n".join(p.text for p in doc.paragraphs)

def main():
    global OUT
    with open(os.path.join(BASE, QFILE), encoding="utf-8") as f:
        Q = json.load(f)
    with open(os.path.join(BASE, CFILE), encoding="utf-8") as f:
        cfg = json.load(f)
    OUT = cfg["out_dir"]
    yuan_path = os.path.join(OUT, cfg["yuan_name"])
    jie_path = os.path.join(OUT, cfg["jie_name"])

    # 0. 可选数值验证
    if len(sys.argv) > 2:
        vf = os.path.join(BASE, sys.argv[2])
        if os.path.exists(vf):
            r = subprocess.run([sys.executable, vf], capture_output=True, text=True, encoding="utf-8", errors="replace")
            tail = (r.stdout or "").strip().splitlines()[-1:] or ["(no output)"]
            check(f'数值验证脚本 {sys.argv[2]} 全通过', 'FAIL 0' in tail[0] and r.returncode == 0, tail[0])
        else:
            check(f'数值验证脚本 {sys.argv[2]} 存在', False, '文件不存在，跳过')

    yuan = doc_text(yuan_path)
    jie = doc_text(jie_path)

    # 1. 题号完整性
    for n in range(1, len(Q) + 1):
        check(f'原卷含第{n}题', f'第 {n} 题' in yuan)
        check(f'解析卷含第{n}题', f'第 {n} 题' in jie)

    # 2. 挖空总数（只统计"一、试题"之后、答题记录表之前的正文；使用说明中的字样引用不计）
    body = yuan.split('一、试题')[1]
    body = re.split(r'[二三四五六]、\s*\S*答题', body)[0]
    blanks = body.count('______')
    want = sum(sum(line.count('______') for line in q['stem']) for q in Q)
    check(f'原卷正文挖空总数={want}', blanks == want, f'实际 {blanks}')

    # 3. 解析卷要素齐全（只统计"一、试题详解"之后）
    jbody = jie.split('一、试题详解')[1]
    for tag in ['【答案】', '【解析】', '【考点】']:
        cnt = jbody.count(tag)
        check(f'解析卷正文 {tag} ×{len(Q)}', cnt == len(Q), f'实际 {cnt}')
    n_change = sum(1 for q in Q if q.get('change_note'))
    n_variant = sum(1 for q in Q if q.get('variant'))
    if n_change:
        cnt = jbody.count('【变式说明】')
        check(f'解析卷【变式说明】×{n_change}', cnt == n_change, f'实际 {cnt}')
    n_purpose = sum(1 for q in Q if q.get('purpose'))
    if n_purpose:
        cnt = jbody.count('【出题目的】')
        check(f'解析卷【出题目的】×{n_purpose}', cnt == n_purpose, f'实际 {cnt}')
        short = [q['no'] for q in Q if q.get('purpose') and len(q['purpose']) < 60]
        check('出题目的内容详实（≥60字）', not short, str(short))
    if n_variant:
        cnt = jbody.count('【变式对照】')
        check(f'解析卷【变式对照】×{n_variant}', cnt == n_variant, f'实际 {cnt}')

    # 4. 关键答案串命中（按题切分；出处行格式需避免出现"第 N 题"字样）
    for i, q in enumerate(Q, start=1):
        key = re.sub(r'\s+', '', q['answer'][0])[:12]
        segs = jbody.split(f'第 {i} 题')
        seg = segs[1].split(f'第 {i+1} 题')[0] if i < len(Q) else segs[1]
        check(f'第{i}题答案段含关键串', re.sub(r'\s+', '', seg).find(key) >= 0, key)
        # 题干保真：原卷中该题题干首行必须出现
        stem0 = re.sub(r'\s+', '', q['stem'][0])[:18]
        ysegs = body.split(f'第 {i} 题')
        yseg = ysegs[1].split(f'第 {i+1} 题')[0] if i < len(Q) else ysegs[1]
        check(f'第{i}题原卷题干命中', re.sub(r'\s+', '', yseg).find(stem0) >= 0, stem0)

    # 5. 挖空-答案配对（选择题/多选题/解答题豁免）
    mismatch = []
    for q in Q:
        if any(t in q['qtype'] for t in ('选择', '多选', '解答')):
            continue
        nb = sum(line.count('______') for line in q['stem'])
        na = len(q['answer'])
        if not (nb == na or (nb == 2 and na == 1 and '或' in q['answer'][0])):
            mismatch.append((q['no'], nb, na))
    check('挖空数与答案条目匹配', not mismatch, str(mismatch))

    # 6. 原卷无答案泄漏
    leak = [kw for kw in ['【答案】', '【解析】', '【变式对照】', '【变式说明】'] if kw in body]
    check('原卷无答案泄漏', not leak, str(leak))

    # 7. 变式题答案不得与对应真题答案完全相同（防背答案；同部分内自检）
    if Q and all('part' in q for q in Q):
        parts = {}
        for q in Q:
            parts.setdefault(q['part'], {})[q['no']] = q['answer']
        if '真题' in parts and '变式' in parts:
            same = []
            for i in range(1, 20):
                a1 = re.sub(r'\s+', '', '；'.join(parts['真题'].get(i, ['∅'])))
                a2 = re.sub(r'\s+', '', '；'.join(parts['变式'].get(i, ['∅²'])))
                if a1 == a2:
                    same.append(i)
            check('同考点变式答案与真题不同', not same, str(same))

    # 7. 答题记录表
    doc = Document(yuan_path)
    if cfg.get('answer_table'):
        check('答题记录表存在', len(doc.tables) >= 1)

    # 8. 配图渲染：原卷与解析卷内嵌图片数 = 题库 images 总数（配置 kd_note_in_yuan 时）
    n_imgs = sum(len(q.get('images', [])) for q in Q)
    if n_imgs:
        check(f'原卷配图数={n_imgs}', len(doc.inline_shapes) == n_imgs, f'实际 {len(doc.inline_shapes)}')
        doc_j = Document(jie_path)
        check(f'解析卷配图数={n_imgs}', len(doc_j.inline_shapes) == n_imgs, f'实际 {len(doc_j.inline_shapes)}')
        # 配图文件存在且为有效图片
        missing = []
        for q in Q:
            for it in q.get('images', []):
                fp = it['file'] if os.path.isabs(it['file']) else os.path.join(BASE, it['file'])
                if not os.path.exists(fp) or os.path.getsize(fp) < 5000:
                    missing.append((q['no'], it['file']))
        check('配图文件全部存在且有效', not missing, str(missing))

    # 9. 原卷变式题考点说明（kd_note_in_yuan 时，正文"一、试题"之后每道变式题 1 条）
    if cfg.get('kd_note_in_yuan') and Q and all('part' in q for q in Q):
        n_var = sum(1 for q in Q if q['part'] == '变式')
        cnt = body.count('考点说明：')
        check(f'原卷变式题考点说明×{n_var}', cnt == n_var, f'实际 {cnt}')
        # 考点说明内容与题库一致（抽全量：每条变式的 kaodian 前缀命中）
        ysegs_all = re.split(r'第 \d+ 题', body)
        miss_kd = []
        for q in Q:
            if q['part'] != '变式':
                continue
            kd0 = re.sub(r'\s+', '', q['kaodian'])[:10]
            if not any(kd0 in re.sub(r'\s+', '', s) for s in ysegs_all):
                miss_kd.append(q['no'])
        check('变式考点说明内容命中题库', not miss_kd, str(miss_kd))
    print()
    fails = [r for r in results if not r[1]]
    print(f'TOTAL {len(results)}, FAIL {len(fails)}')
    for n, _, d in fails:
        print('FAIL:', n, d)
    sys.exit(1 if fails else 0)

if __name__ == '__main__':
    main()
