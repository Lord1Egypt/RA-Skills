#!/usr/bin/env python3
"""一条龙：已填内容的方案 HTML -> docx（html_to_docx）-> PDF（Edge headless）-> 基础核验。

用法：
    python build.py <方案.html> -o <输出.docx>

约定：
  - html_to_docx 转换器位于 tencent-docx 插件
    `plugins/cache/workbuddy-builtin/tencent-docx/<版本>/skills/html-to-docx/scripts`，
    通过环境变量 HTD_SCRIPTS 或 --htd 指定。
  - Edge 路径默认 C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe，可用 --edge 覆盖。
  - 目标 docx/PDF 被占用时自动落到 *_new.docx / *_new.pdf 并在报告中提示。
核验项：无 {{ 残留占位符、目录超链接数、图片数（应为3）、破折号数（应<=2）、PDF页数。
"""
import argparse
import glob
import os
import subprocess
import sys

EDGE_DEFAULT = r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"


def find_htd_scripts(explicit: str | None) -> str:
    if explicit:
        return explicit
    env = os.environ.get("HTD_SCRIPTS")
    if env and os.path.isdir(env):
        return env
    # 在插件缓存里搜最新版本
    pattern = os.path.expanduser(
        r"~/.workbuddy/plugins/cache/workbuddy-builtin/tencent-docx/*/skills/html-to-docx/scripts"
    )
    hits = sorted(glob.glob(pattern))
    if not hits:
        sys.exit("[build] 未找到 html_to_docx 转换器，请用 --htd 或环境变量 HTD_SCRIPTS 指定")
    return hits[-1]


def run(cmd: list[str], env_extra: dict | None = None) -> None:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0:
        sys.exit(f"[build] 命令失败({r.returncode}): {' '.join(cmd)}\n{out[-800:]}")
    print(out.strip()[-400:])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("-o", "--output", required=True, help="输出 docx 路径")
    ap.add_argument("--htd", default=None, help="html_to_docx scripts 目录")
    ap.add_argument("--edge", default=EDGE_DEFAULT)
    ap.add_argument("--python", default=sys.executable, help="执行转换器用的 python")
    args = ap.parse_args()

    html = os.path.abspath(args.html)
    outdir = os.path.dirname(os.path.abspath(args.output)) or "."
    base = os.path.splitext(os.path.basename(args.output))[0]
    docx_path = os.path.join(outdir, base + ".docx")
    pdf_path = os.path.join(outdir, base + ".pdf")

    htd = find_htd_scripts(args.htd)

    # 1) docx：先输出到 _new 避开被占用的目标文件
    tmp_docx = os.path.join(outdir, base + "_new.docx")
    run([args.python, "-m", "html_to_docx", "convert", html, "-o", tmp_docx, "--page-size", "A4"],
        env_extra={"PYTHONPATH": htd})

    # 2) PDF：打印到 _tmp 再替换（Edge 对中文目标名 + 占用文件都不稳）
    tmp_pdf = os.path.join(outdir, "_tmp.pdf")
    run([args.edge, "--headless", "--disable-gpu", "--no-pdf-header-footer",
         "--print-to-pdf=" + os.path.abspath(tmp_pdf), "file:///" + html.replace("\\", "/")])

    # 3) 带 8 秒重试替换
    import time
    for label, src, tgt in (("docx", tmp_docx, docx_path), ("pdf", tmp_pdf, pdf_path)):
        for i in range(6):
            try:
                os.replace(src, tgt)
                print(f"[build] {label} 替换成功: {tgt}")
                break
            except (PermissionError, FileNotFoundError):
                time.sleep(8)
        else:
            print(f"[build] {label} 目标被占用，新版暂存: {src}")

    # 4) 核验
    import docx as docxlib
    import pymupdf
    from docx.oxml.ns import qn
    tgt_docx = docx_path if os.path.exists(docx_path) else tmp_docx
    tgt_pdf = pdf_path if os.path.exists(pdf_path) else tmp_pdf
    d = docxlib.Document(tgt_docx)
    paras = [p.text for p in d.paragraphs if p.text.strip()]
    full = " ".join(paras) + " " + " ".join(c.text for t in d.tables for r in t.rows for c in r.cells)
    hl = len(d.element.body.findall(".//" + qn("w:hyperlink")))
    checks = {
        "残留占位符": "{{" in full,
        "图片数(应3)": len(d.inline_shapes),
        "目录超链接数": hl,
        "破折号数(应<=2)": full.count("——"),
        "表格数": len(d.tables),
    }
    for k, v in checks.items():
        print(f"[核验] {k}: {v}")
    pdf = pymupdf.open(tgt_pdf)
    print(f"[核验] PDF页数: {len(pdf)}")
    pdf.close()


if __name__ == "__main__":
    main()
