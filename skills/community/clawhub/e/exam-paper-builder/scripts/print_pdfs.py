# -*- coding: utf-8 -*-
"""Print exam HTML files to PDF via Edge headless, with retry + polling.

用法：
  python print_pdfs.py <file1.html> [file2.html ...] [--out-dir <目录>]

说明：
  - Edge 无头打印有竞态：必须用独立 --user-data-dir、启动后轮询 PDF 出现且 >50KB 才算成功，失败自动重试 3 次。
  - --virtual-time-budget=30000 给 KaTeX 本地渲染留足时间。
  - HTML 里必须已正确配置 KaTeX auto-render，且 delimiters 含 {left:"$",right:"$",display:false}，否则公式以裸 $ 原文印出。
"""
import subprocess, time, os, sys, argparse

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

def find_edge():
    for p in EDGE_CANDIDATES:
        if os.path.exists(p):
            return p
    raise FileNotFoundError("Edge not found")

def print_one(edge, src, dst):
    if os.path.exists(dst):
        try:
            os.remove(dst)
        except OSError:
            # 旧 PDF 被占用（如正在 Acrobat 中打开）：改用带时间戳的新文件名，不崩溃
            base, ext = os.path.splitext(dst)
            dst = base + "_v" + str(int(time.time())) + ext
    url = "file:///" + src.replace("\\", "/")
    ud = os.path.join(os.environ.get("TEMP", os.path.dirname(dst)),
                      f"edge_prof_{int(time.time() * 1000)}")
    for attempt in range(3):
        subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-first-run",
                        f"--user-data-dir={ud}", "--no-pdf-header-footer",
                        "--virtual-time-budget=30000", f"--print-to-pdf={dst}", url],
                       capture_output=True, timeout=180)
        for _ in range(20):
            if os.path.exists(dst) and os.path.getsize(dst) > 50000:
                break
            time.sleep(1.5)
        if os.path.exists(dst) and os.path.getsize(dst) > 50000:
            return os.path.getsize(dst)
        time.sleep(2)
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("htmls", nargs="+")
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args()
    edge = find_edge()
    for src in a.htmls:
        src = os.path.abspath(src)
        base = os.path.splitext(os.path.basename(src))[0]
        dst = os.path.join(a.out_dir or os.path.dirname(src), base + ".pdf")
        size = print_one(edge, src, dst)
        print(("OK " if size else "FAIL "), dst, size)

if __name__ == "__main__":
    main()
