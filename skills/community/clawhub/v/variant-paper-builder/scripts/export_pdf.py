# -*- coding: utf-8 -*-
"""export_pdf.py — Word COM 更新目录页码 + 导出 PDF（变式填空练习册管线·第 3 步）

用法：
    <venv>/Scripts/python.exe export_pdf.py --dir OUT_DIR --docx 文件1.docx 文件2.docx

关键坑（实战验证）：
- 必须用 venv 的 Scripts\\python.exe 运行（base python 无法 import win32com）；
- WorkBuddy 预览面板会锁住旧交付物（~$ 锁文件是线索）：docx 被锁 → 复制临时副本操作、
  事后尽量替换回原名；PDF 被锁 → 改存「（新版）」名；
- ExportAsFixedFormat 的第二个参数 17 = wdExportFormatPDF，CreateBookmarks=1 保留书签。
"""
import argparse, os, shutil, time
import win32com.client


def writable(path):
    try:
        with open(path, "r+b"):
            pass
        return True
    except OSError:
        return False


def resolve(path):
    if writable(path):
        return path
    root, ext = os.path.splitext(path)
    return root + "（新版）" + ext


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--docx", nargs="+", required=True)
    args = ap.parse_args()
    base = args.dir

    results = []
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        for name in args.docx:
            src = resolve(os.path.join(base, name))
            docx_final, used_temp = src, False
            if not writable(src):                     # docx 被锁 → 临时副本
                docx_final = os.path.join(base, "_tmp_" + name)
                shutil.copyfile(src, docx_final)
                used_temp = True
                print("docx locked -> work on temp copy", flush=True)
            dst = os.path.join(base, os.path.basename(src).replace(".docx", ".pdf"))
            if not writable(dst):                     # PDF 被锁 → 改名
                root, ext = os.path.splitext(dst)
                dst = root + "（新版）" + ext
                print("pdf target locked ->", os.path.basename(dst), flush=True)
            print("opening:", os.path.basename(docx_final), flush=True)
            doc = word.Documents.Open(docx_final, ConfirmConversions=False, ReadOnly=False,
                                      AddToRecentFiles=False)
            for i in range(1, doc.TablesOfContents.Count + 1):
                doc.TablesOfContents(i).Update()
            doc.Fields.Update()
            doc.Save()
            doc.ExportAsFixedFormat(dst, 17, OpenAfterExport=False, OptimizeFor=0, CreateBookmarks=1)
            pages = doc.ComputeStatistics(2)
            doc.Close(False)
            print("PDF OK:", os.path.basename(dst), os.path.getsize(dst), "pages=", pages, flush=True)
            if used_temp:
                replaced = False
                for _ in range(3):
                    try:
                        os.replace(docx_final, src)
                        replaced = True
                        break
                    except OSError:
                        time.sleep(2)
                if replaced:
                    print("docx replaced back to original name", flush=True)
                else:
                    final = os.path.join(base, name.replace(".docx", "（新版）.docx"))
                    shutil.move(docx_final, final)
                    print("docx still locked, kept as:", os.path.basename(final), flush=True)
            results.append(os.path.basename(dst))
    finally:
        word.Quit()
    print("ALL DONE:", results)


if __name__ == "__main__":
    main()
