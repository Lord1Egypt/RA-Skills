# -*- coding: utf-8 -*-
"""数据新鲜度自检（防止"每次数据都是旧的"）

背景：学习通数据一直在变（持续上课：作业提交数、批改分、签到天天更新）。
文本报告每次跑都实时抓；但两处会产生旧快照：
  1) PDF 链路中间文件 fulldata.json —— 只跑 tex/compile 后续步骤会复用旧的；
  2) 学生端题库 bank.json / 云库 students —— 发布后是静态快照，不刷新就停在发布那天。

本脚本扫描这些产物的 mtime，超过阈值就告警"数据已过期，需现抓"。

用法：
  python fresh_check.py [--max-age-hours 24] [--out <skill脚本目录>]
  python fresh_check.py --json     # 机器可读，供 doctor/心跳调用

退出码：0 全新鲜；1 有过期待刷新项。
"""
import os, sys, json, datetime, argparse

BASE = os.path.dirname(os.path.abspath(__file__))
PDF_OUT = os.path.join(BASE, "pdf", "out")          # fulldata/analysis/diag
STUDENT_DIRS = [os.path.join(os.path.expanduser("~"), "..", "..")]  # 兜底，实际用 --out 指定


def _age_hours(path):
    if not os.path.exists(path):
        return None
    return (datetime.datetime.now().timestamp() - os.path.getmtime(path)) / 3600


def scan(out_root, max_age_hours):
    """返回 [(级别, 对象, ago小时或None, 建议)]。"""
    items = []
    # PDF 链路：同时扫默认 skill/pdf/out 和 --out/pdf/out（换机两种布局都覆盖）
    pdf_roots = [PDF_OUT]
    if out_root:
        alt = os.path.join(out_root, "pdf", "out")
        if os.path.abspath(alt) != os.path.abspath(PDF_OUT):
            pdf_roots.append(alt)
    seen = set()
    for pdf_root in pdf_roots:
        if not os.path.isdir(pdf_root):
            continue
        for course in os.listdir(pdf_root):
            cdir = os.path.join(pdf_root, course)
            if not os.path.isdir(cdir):
                continue
            for clazz in os.listdir(cdir):
                fd = os.path.join(cdir, clazz, "fulldata.json")
                if fd in seen or not os.path.exists(fd):
                    continue
                seen.add(fd)
                age = _age_hours(fd)
                lv = "STALE" if age > max_age_hours else "FRESH"
                items.append((lv, f"PDF数据 {course}/{clazz}/fulldata.json", round(age, 1),
                              "重跑 build.py data <课程> <班级> 现抓"))
    # 学生端：out_root/student-plan 或 workspace/student-plan
    for base in ([out_root] if out_root else []) + [os.path.join(BASE, "..", "..", "..", "student-plan")]:
        sp = os.path.join(base, "student-plan") if base else None
        if not sp or not os.path.isdir(sp):
            continue
        for name in ("index.html", "bank.json"):
            p = os.path.join(sp, name)
            age = _age_hours(p)
            if age is None:
                continue
            lv = "STALE" if age > max_age_hours else "FRESH"
            items.append((lv, f"学生端 {name}", round(age, 1),
                          "跑 student_app/refresh_student_data.py 现抓题库+档案并重新发布"))
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-age-hours", type=float, default=24)
    ap.add_argument("--out", default=None, help="workspace 根（含 pdf/out 与 student-plan）")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    items = scan(a.out, a.max_age_hours)
    if a.json:
        print(json.dumps([{"level": l, "target": t, "age_h": g, "fix": f} for l, t, g, f in items],
                         ensure_ascii=False))
    else:
        print(f"=== 数据新鲜度自检（阈值 {a.max_age_hours}h）===")
        if not items:
            print("  未找到可检查的 PDF/学生端产物（文本报告本就实时抓，无需检查）")
        for l, t, g, f in items:
            print(f"  [{l:5}] {t} · {g}h 前 · {f if l == 'STALE' else 'OK'}")
    stale = sum(1 for l, *_ in items if l == "STALE")
    if not a.json:
        print(f"\n结论：{'全新鲜' if not stale else f'{stale} 项已过期，需现抓刷新'}")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
