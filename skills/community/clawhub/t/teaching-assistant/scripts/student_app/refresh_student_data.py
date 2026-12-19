# -*- coding: utf-8 -*-
"""学生端刷题应用 · 数据刷新（每次上课前现抓学习通最新数据）

痛点：题库 bank.json 和云库 students 表是发布那天的静态快照。
学习通一直在上课、数据天天变（新作业/新提交/新签到/新分数），
学生端不刷新就永远停在发布那一刻 —— 这就是"每次数据都是旧的"。

本脚本一条命令重做整条数据链（全部现抓，不读缓存）：
  1) bank.py    现抓教师端真题库 → questions_bank.json
  2) plan.py    现抓学情 → plan_students.json + 新的 bank.json
  3) make_app.py 用新题库重建单文件 index.html（SDK/配置沿用）
  4) seed_students.py 生成灌库 SQL（students 表 upsert）

跑完后按提示做两件事（脚本不替你做，涉及外部动作）：
  A) 把 seed.sql 里每条 INSERT 用 cloud-service db_exec_sql(mode=write) 执行（upsert 覆盖旧档案）
  B) 用 cloud-service / 发布为应用 重新发布 index.html（链接/sharecode 不变则学生无感）

用法：
  python refresh_student_data.py <课程> <班级> <应用目录> [--config <app_config.json>]
  # 例：
  python refresh_student_data.py 人工智能通识 人工智能2602 G:/.../student-plan

安全设计：默认生成到**暂存目录** `<应用目录父级>/<应用目录名>_refresh_<日期>/`，
不直接覆盖线上 index.html；确认数据/焦点无误后用 --inplace 覆盖，或手动把暂存目录发布。
--inplace 才会写回原应用目录。

前置：会话有效（run_report.py --qr 扫码）；app_config.json 已配置。
知识点焦点要精确，需先让助手跑 build.py knowledge 填好 modules.json；
否则本次焦点退化为"题量优先"，虽然能出题但不针对班级薄弱模块。
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)                  # scripts/
PDF_DIR = os.path.join(SCRIPTS, "pdf")
PY = sys.executable


def run(cmd, desc):
    print(f"\n=== {desc} ===")
    print("  $ " + " ".join(cmd))
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=600, env=env, cwd=SCRIPTS)
    out = (r.stdout or "") + (r.stderr or "")
    print("\n".join("  " + ln for ln in out.splitlines()[-25:]))
    if r.returncode != 0 or "SESSION_EXPIRED" in out:
        raise SystemExit(f"[{desc}] 失败（会话失效？先跑 run_report.py --qr 扫码）:\n{out[-600:]}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("course")
    ap.add_argument("clazz")
    ap.add_argument("app_dir", help="学生端应用目录（含 index.html 的位置）")
    ap.add_argument("--config", default=os.path.join(HERE, "app_config.json"))
    ap.add_argument("--out", default=None, help="学情数据输出根（默认 skill/pdf/out）")
    ap.add_argument("--max-age-hours", type=float, default=24,
                    help="题库/档案超过该小时数才刷新；0=总是刷新")
    ap.add_argument("--inplace", action="store_true",
                    help="直接覆盖原应用目录；默认写到同级 *_refresh 新目录，安全可回退")
    a = ap.parse_args()

    app_dir = os.path.abspath(a.app_dir)
    bank_json = os.path.join(app_dir, "bank.json")
    age = None
    if os.path.exists(bank_json):
        age = (datetime.datetime.now().timestamp() - os.path.getmtime(bank_json)) / 3600
    if age is not None and a.max_age_hours and age < a.max_age_hours:
        print(f"[skip] bank.json 距今 {age:.1f}h，未超过阈值 {a.max_age_hours}h。"
              f"要强制刷新加 --max-age-hours 0")
        return 0

    if not os.path.exists(a.config):
        raise SystemExit(f"缺配置 {a.config}（复制 app_config.example.json 填写）")

    # 默认写暂存目录，绝不悄悄覆盖线上 index.html
    if a.inplace:
        target_dir = app_dir
    else:
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
        target_dir = os.path.join(os.path.dirname(app_dir),
                                  os.path.basename(app_dir) + "_refresh_" + stamp)
        os.makedirs(target_dir, exist_ok=True)
        print(f"[safe] 刷新产物写入暂存目录：{target_dir}（确认无误后再发布；--inplace 可直接覆盖）")

    # 输出目录：class_dir(clazz, course=...)
    sys.path.insert(0, PDF_DIR)
    from common import class_dir
    outdir = class_dir(a.clazz, a.out, course=a.course)

    # 1+2. 现抓题库 + 学情档案（全部实时打学习通接口，不读缓存）
    # bank.py / plan.py 的 CLI 固定写默认 pdf/out/<课程>/<班级>/，不接 --out，
    # 因此这里统一用默认目录；--out 仅透传给支持它的 build.py。
    run([PY, os.path.join(PDF_DIR, "build.py"), "data", a.course, a.clazz] +
        (["--out", a.out] if a.out else []), "步骤1 现抓学情数据(build data)")
    run([PY, os.path.join(PDF_DIR, "bank.py"), a.course, a.clazz],
        "步骤2 现抓真题库(bank)")
    # knowledge：plan 需要 modules.json 的模块均分；若已存在直接用，缺失则提示
    if not os.path.exists(os.path.join(outdir, "knowledge.json")):
        print("[warn] 缺 knowledge.json，plan 的模块焦点会退化为题量优先；"
              "如需精确焦点先跑 build.py knowledge")
    run([PY, os.path.join(PDF_DIR, "plan.py"), a.course, a.clazz, "--app", target_dir],
        "步骤3 现算学生档案+前端题库(plan)")

    # plan 把 bank.json 写到了 target_dir，后续从那里读
    bank_json = os.path.join(target_dir, "bank.json")

    # 4. 用新题库重建单文件 index.html
    run([PY, os.path.join(HERE, "make_app.py"), bank_json, a.config, target_dir],
        "步骤4 重建 index.html（题库内联）")

    # 5. 生成灌库 SQL（students upsert）
    seed_sql = os.path.join(target_dir, "seed.sql")
    run([PY, os.path.join(HERE, "seed_students.py"),
         os.path.join(outdir, "plan_students.json"), "--upsert", "--out", seed_sql],
        "步骤5 生成灌库 SQL")

    fb = json.load(open(bank_json, encoding="utf-8"))
    print("\n" + "=" * 60)
    print(f"✅ 数据已现抓并重建：{a.course} {a.clazz} · {fb.get('count')} 题 · "
          f"抓取时间 {fb.get('fetch_time', '-')}")
    print("接下来（脚本不代做，均为外部动作）：")
    print(f"  A) 把 {seed_sql} 里每条 SQL 用 cloud-service db_exec_sql(mode=write) 执行（覆盖旧档案）")
    print(f"  B) 用 发布为应用 重新发布 {target_dir}/index.html（sharecode 不变则学生无感）")
    if not a.inplace:
        print(f"  C) 确认无误后，把 {target_dir}/index.html 与 bank.json 同步回 {app_dir}，或直接发布暂存目录")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
