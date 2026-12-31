# -*- coding: utf-8 -*-
"""verify_pdf.py — 语文组卷 PDF 核验（pymupdf）

用法: python3 verify_pdf.py 原卷.pdf 解析卷.pdf [更多pdf...]

检查项:
  1) 每页可提取文本（不是空白/纯图片PDF）
  2) 乱码字符（U+FFFD）计数 = 0
  3) 页眉页脚齐全（含"页 / 共"页脚；页眉按 --header 关键字匹配）
  4) 无文本越界（A4 宽 595pt，右界>596 或 左界<5 视为越界）
  5) 分值闭环：用 --total 92 或自动从文本匹配 "总分 XX 分" 与各篇 "总　分：XX分" 求和比对
退出码: 0=全部通过, 1=有失败项（明细打印）
"""
import sys, re, argparse

def check(path, header_keyword=None):
    import pymupdf
    doc = pymupdf.open(path)
    fails = []
    full = "".join(doc[i].get_text() for i in range(doc.page_count))
    norm = re.sub(r"\s+", "", full)

    # 1) 非空
    if len(norm) < 200:
        fails.append(f"文本量过少({len(norm)}字符)，可能是空PDF或未渲染文本")

    # 2) 乱码
    bad = full.count("\ufffd")
    if bad: fails.append(f"乱码字符 {bad} 个")

    # 3) 页眉页脚
    if header_keyword:
        miss = [i+1 for i in range(doc.page_count) if header_keyword not in doc[i].get_text()]
        if miss: fails.append(f"页眉缺页眉关键字[{header_keyword}]: 第{miss}页")
    miss_f = [i+1 for i in range(doc.page_count) if "页 / 共" not in doc[i].get_text()]
    if miss_f: fails.append(f"缺页脚页码: 第{miss_f}页")

    # 4) 越界
    over = []
    for i in range(doc.page_count):
        for b in doc[i].get_text("blocks"):
            if b[2] > 596 or b[0] < 5: over.append(i+1); break
    if over: fails.append(f"文本越界页: {sorted(set(over))}")

    # 5) 分值闭环：卷头"总分92分"(无冒号) vs 各篇"总分：20分"(有冒号)
    head_m = re.search(r"总分(\d+)分", norm)      # 第一个无冒号匹配即卷头
    pieces = [int(x) for x in re.findall(r"总分[：:](\d+)分", norm)]
    if head_m and pieces:
        head_v = int(head_m.group(1))
        if sum(pieces) != head_v:
            fails.append(f"分值不闭环: 各篇之和{sum(pieces)}{pieces} != 卷头{head_v}")
    elif pieces and not head_m:
        print(f"  ℹ 未找到卷头总分，各篇分值和={sum(pieces)}{pieces}（请人工确认）")

    print(f"=== {path}: {doc.page_count}页 ===")
    for f in fails: print("  ✗", f)
    if not fails: print("  ✓ 全部通过")
    return len(fails) == 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="+")
    ap.add_argument("--header", default=None, help="页眉必须包含的关键字")
    a = ap.parse_args()
    ok = all(check(p, a.header) for p in a.pdfs)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
