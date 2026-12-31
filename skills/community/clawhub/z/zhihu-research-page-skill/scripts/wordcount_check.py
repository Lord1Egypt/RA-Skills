# -*- coding: utf-8 -*-
"""字数核验 + <code> 标签完整性自检脚本
用法: python scripts/wordcount_check.py <文件路径>  # 给定文件
      python scripts/wordcount_check.py               # 自动扫 ./other/_draft_*.html
在 Phase 5.2 每个写作 agent 写完草稿后运行，两种检查全部通过才算完成。
"""
import re, sys, glob, os, argparse
from scan_html import check_code_balance, check_block_in_code, check_suspicious_close, check_code_strong_cross

BLOCK_TAGS = {'p','table','div','h3','h4','h5','blockquote','ul','ol'}

def valid_chars(text):
    t = re.sub(r'<script.*?</script>', '', text, flags=re.S)
    t = re.sub(r'<style.*?</style>', '', t, flags=re.S)
    t = re.sub(r'<[^>]+>', '', t)
    cn = len(re.findall(r'[\u4e00-\u9fff]', t))
    pn = len(re.findall(r'[\u3000-\u303f\uff00-\uffef]', t))
    return cn + pn

def check_code_tags(html, filepath):
    return [item[2] for check in (check_code_balance, check_block_in_code,
                                  check_suspicious_close, check_code_strong_cross)
            for item in check(html, filepath)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-chars", type=int, default=11000)
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    if args.min_chars < 0:
        parser.error("--min-chars must be nonnegative")
    targets = args.files or glob.glob("./other/_draft_*.html") or glob.glob("_draft_*.html")
    targets = sorted(set(targets))
    if not targets:
        print("[FAIL] 未找到草稿文件")
        return 1
    all_ok = True
    for fp in targets:
        if not os.path.isfile(fp):
            print(f"[FAIL] 文件不存在: {fp}")
            all_ok = False
            continue
        try:
            with open(fp, encoding="utf-8") as f:
                html = f.read()
        except (OSError, UnicodeError) as e:
            print(f"[FAIL] {fp}: {e}")
            all_ok = False
            continue
        vc = valid_chars(html)
        print(f"[{fp}] 有效中文字数: {vc}")
        if vc < args.min_chars:
            print(f"[FAIL] 不足 {args.min_chars:,} 字 (差 {args.min_chars-vc})")
            all_ok = False
        errors = check_code_tags(html, fp)
        for error in errors:
            print(f"[FAIL] {error}")
        if errors:
            all_ok = False
        else:
            print("[PASS] code 标签检查通过")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
