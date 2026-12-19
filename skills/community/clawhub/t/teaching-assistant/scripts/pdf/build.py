# -*- coding: utf-8 -*-
"""两版学情报告 PDF 一键流水线

用法：
  python build.py all      <课程> <班级> [--logo 校徽.jpg]   # 全流程（数据→真题→知识点→图表→tex→PDF）
  python build.py data     <课程> <班级>                     # 1 拉数据 + 预警分级 + 务实分类
  python build.py questions<课程> <班级>                     # 2 抓真实题干（知识点来源）
  python build.py knowledge<课程> <班级>                     # 3 知识点掌握度 + 风险名单（需先填 modules.json）
  python build.py tutorial <课程> <班级> [--force]           # 3.5 AI 生成课前十分钟复习讲义（逐字稿）
  python build.py charts   <课程> <班级>                     # 4 指标卡 + 掌握度图
  python build.py tex      <课程> <班级> [--logo ...]        # 5 生成 brief.tex / detail.tex
  python build.py compile  <课程> <班级>                     # 6 xelatex 编译两版并校验页数、报错

输出目录：scripts/pdf/out/<课程>/<班级>/（fulldata/analysis/diag/questions/knowledge/modules.json + charts/ + tex + pdf）
注意：必须带课程维度。同一教师常带多门课，且不同课程可能有同名班级（如"人工智能2601"），
若只按班级名建目录会互相覆盖，导致数据串课。class_dir(clazz, course=...) 已强制按课程分目录。
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

from common import class_dir, find_exe, load

STEPS = ["data", "questions", "knowledge", "tutorial", "charts", "tex", "compile"]
MODULE_OF = {"data": "export", "questions": "questions", "knowledge": "knowledge",
             "tutorial": "tutorial", "charts": "charts", "tex": "tex"}


def _compile_one(outdir, name):
    xelatex = find_exe("xelatex")
    if not xelatex:
        raise SystemExit("找不到 xelatex，请安装 TeX Live / MiKTeX（需 ctex 宏包）")
    tex = name + ".tex"
    log = os.path.join(outdir, name + ".log")
    for i in range(2):                      # 两遍：交叉引用/页码稳定
        r = subprocess.run([xelatex, "-interaction=nonstopmode", tex],
                           cwd=outdir, capture_output=True, text=True, errors="ignore")
    errs = 0
    pages = "?"
    if os.path.exists(log):
        with open(log, encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        errs = len(re.findall(r"(?m)^!", txt))
        m = re.search(r"Output written on .*?\((\d+) pages?", txt)
        if m:
            pages = m.group(1)
        if errs:
            first = re.search(r"(?m)^!.*(?:\n.*){0,3}", txt)
            print("  [error] " + (first.group(0) if first else "见 " + log))
    pdf = os.path.join(outdir, name + ".pdf")
    ok = os.path.exists(pdf)
    print("  %-9s 错误 %d | %s 页 | %s" % (name, errs, pages, "OK" if ok else "未生成"))
    return ok and errs == 0, pdf


def cmd_compile(outdir):
    results = [_compile_one(outdir, "brief"), _compile_one(outdir, "detail")]
    if not all(ok for ok, _ in results):
        print("[compile] 有错误，请按上面的 ! 行修正后重跑")
        return 1
    return 0


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("step", choices=STEPS + ["all"])
    ap.add_argument("course")
    ap.add_argument("clazz")
    ap.add_argument("--logo", default=None, help="学校校徽图片路径（jpg/png）")
    ap.add_argument("--out", default=None, help="输出根目录，默认 scripts/pdf/out")
    ap.add_argument("--force", action="store_true", help="tutorial 步骤：忽略已有讲稿，强制重新生成")
    a = ap.parse_args()

    outdir = class_dir(a.clazz, a.out, course=a.course)
    logo_name = None
    if a.logo:
        if not os.path.exists(a.logo):
            raise SystemExit("校徽文件不存在：" + a.logo)
        ext = os.path.splitext(a.logo)[1].lower() or ".jpg"
        logo_name = "logo" + ext
        shutil.copy(a.logo, os.path.join(outdir, "charts", logo_name))
        print("[logo] 已复制到 charts/" + logo_name)
    else:
        for ext in (".jpg", ".jpeg", ".png"):
            if os.path.exists(os.path.join(outdir, "charts", "logo" + ext)):
                logo_name = "logo" + ext
                break
        if logo_name:
            print("[logo] 复用 charts/" + logo_name)

    order = STEPS if a.step == "all" else [a.step]
    if "knowledge" in order and not os.path.exists(os.path.join(outdir, "modules.json")):
        print("[hint] 首次跑到 knowledge 步骤会生成 modules.json 骨架，"
              "请读 questions.json 真题后填写知识点名称再重跑")
    for step in order:
        print("=== %s · %s %s ===" % (step, a.course, a.clazz))
        if step == "compile":
            rc = cmd_compile(outdir)
            if rc:
                return rc
            continue
        mod = __import__(MODULE_OF[step])
        kw = {"logo": logo_name} if step == "tex" else ({"force": a.force} if step == "tutorial" else {})
        mod.run(a.course, a.clazz, outdir, **kw)

    if a.step in ("all", "compile"):
        print("\n输出目录：" + outdir)
        for n in ("brief.pdf", "detail.pdf"):
            p = os.path.join(outdir, n)
            if os.path.exists(p):
                print("  %s  %.0f KB" % (p, os.path.getsize(p) / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
