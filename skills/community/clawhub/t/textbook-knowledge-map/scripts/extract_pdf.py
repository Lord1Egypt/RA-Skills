# -*- coding: utf-8 -*-
"""从教材 PDF 提取全文文本（带页码标记），供编制知识图谱数据使用。

用法:
    python extract_pdf.py <教材.pdf> <输出.txt>
依赖:
    pip install pypdf  （或使用 WorkBuddy 管理的 Python venv）
"""
import sys, io

def main():
    if len(sys.argv) != 3:
        print("usage: python extract_pdf.py <pdf> <out.txt>")
        sys.exit(1)
    pdf_path, out_path = sys.argv[1], sys.argv[2]
    try:
        from pypdf import PdfReader
    except ImportError:
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            print("NO_PDF_LIB: 请先安装 pypdf")
            sys.exit(2)
    r = PdfReader(pdf_path)
    with open(out_path, "w", encoding="utf-8") as f:
        for i, p in enumerate(r.pages):
            try:
                t = p.extract_text() or ""
            except Exception as e:
                t = "[ERROR %s]" % e
            f.write("\n===== PAGE %d =====\n" % (i + 1))
            f.write(t)
    print("pages=%d done -> %s" % (len(r.pages), out_path))

if __name__ == "__main__":
    main()
