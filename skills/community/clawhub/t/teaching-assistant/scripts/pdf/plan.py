# -*- coding: utf-8 -*-
"""步骤 7：生成学生端数据 —— 学生档案（含个性化练习焦点）+ 静态题库

为什么焦点是"模块级"：学习通只给到"个人总均分/最低分 + 班级各模块均分"，
逐生逐次的分数接口没摸到（试过 5 个 stat2 路径全 404）。所以：
  焦点 = 班级最弱模块（按均分升序） × 个人水平（低于中位越多，补得越靠前）+ 上次作业模块
学生做题后，错题会反写 attempts，下一组就按真实错题走了 —— 精度会随使用自我修正。

用法：
  python plan.py <课程> <班级> [--app <学生端目录>]
输出：
  out/<班级>/plan_students.json    学生档案（用于写入云库）
  <app>/bank.json                  题库（前端静态加载，不含任何学生数据）
"""
import json
import os
import sys

from common import class_dir, dump, load

TYPE_MIX = {"单选": 4, "判断": 3, "填空": 3}     # 一组 10 题的类型配比


def _focus(avg, med, mods, last_module, n_weak=3):
    """按个人水平决定练习焦点的权重分配。"""
    ranked = sorted([m for m in mods if m.get("avg")], key=lambda m: m["avg"])
    weak = ranked[:n_weak]
    # 缺 knowledge.json（模块均分）时 weak 为空，构造占位避免 weak[0] 越界；
    # run() 里"题库覆盖最多"的兜底会据此改用真实题量决定焦点。
    if not weak:
        weak = [{"name": last_module or "综合", "avg": 0}]
    if avg >= med:
        picks = [(weak[0], 0.50, "班级最弱，你也不熟")]
        if last_module:
            picks.append(({"name": last_module, "avg": 0}, 0.30, "上次作业刚考过"))
        if len(weak) > 1:
            picks.append((weak[1], 0.20, "次弱模块"))
    elif avg >= med - 8:
        picks = [(weak[0], 0.40, "班级最弱")]
        if len(weak) > 1:
            picks.append((weak[1], 0.30, "次弱模块"))
        if last_module:
            picks.append(({"name": last_module, "avg": 0}, 0.20, "上次作业刚考过"))
        if len(weak) > 2:
            picks.append((weak[2], 0.10, "次弱模块"))
    else:
        picks = [(weak[0], 0.35, "班级最弱，你分数偏低")]
        if len(weak) > 1:
            picks.append((weak[1], 0.30, "次弱模块"))
        if len(weak) > 2:
            picks.append((weak[2], 0.20, "第三弱"))
        if last_module:
            picks.append(({"name": last_module, "avg": 0}, 0.15, "上次作业刚考过"))
    out, seen = [], set()
    for m, w, why in picks:
        nm = m.get("name") or ""
        if not nm or nm in seen:
            continue
        seen.add(nm)
        out.append({"module": nm, "avg": round(float(m.get("avg") or 0), 1), "w": w, "why": why})
    if not out:
        out = [{"module": last_module or "综合", "avg": 0, "w": 1.0, "why": "默认"}]
    s = sum(x["w"] for x in out) or 1
    for x in out:
        x["w"] = round(x["w"] / s, 3)
    return out


def run(course, clazz, outdir, app_dir=None, **kw):
    D = load(os.path.join(outdir, "fulldata.json")) or {}
    A = load(os.path.join(outdir, "analysis.json")) or {}
    K = load(os.path.join(outdir, "knowledge.json")) or {}
    B = load(os.path.join(outdir, "questions_bank.json")) or {}
    ana = {s["name"]: s for s in (A.get("analysis") or [])}
    med = float(A.get("med_avg") or K.get("med") or 0)
    mods = K.get("modules") or []
    last = K.get("last_work") or ""
    last_module = K.get("last_module") or ""

    # 题库：只留可判分的客观题，按模块索引
    qs = [q for q in (B.get("questions") or []) if q.get("objective") and q.get("answer")]
    by_mod = {}
    for q in qs:
        by_mod.setdefault(q.get("module") or "未分组", []).append(q)

    rows, dup = [], {}
    for st in D.get("students") or []:
        name = st.get("userName") or ""
        sid = str(st.get("aliasName") or "")
        if not name or len(sid) < 6:
            continue
        sid6 = sid[-6:]
        dup[sid6] = dup.get(sid6, 0) + 1
        a = ana.get(name, {})
        try:
            avg = float(st.get("avg") or 0)
        except Exception:
            avg = 0.0
        missing = []
        if int(st.get("workSubmited") or 0) < int(st.get("completeNum") or 0):
            missing.append("有 %d 次作业未交" % (int(st["completeNum"]) - int(st["workSubmited"])))
        foc = _focus(avg, med, mods, last_module)
        for f in foc:
            f["full"] = f["module"]
            f["module"] = f["module"].split("·")[0]
        # 只保留题库里真有题的模块；一个都没有就退到题量最多的两个模块
        foc = [f for f in foc if any(k.split("·")[0] == f["module"] for k in by_mod)]
        if not foc:
            top = sorted(by_mod, key=lambda k: -len(by_mod[k]))[:2]
            foc = [{"module": m.split("·")[0], "full": m, "avg": 0,
                    "w": 0.5 if i == 0 else 0.5 / max(len(top) - 1, 1),
                    "why": "题库覆盖最多"} for i, m in enumerate(top)]
            foc[0]["w"] = 0.6
            for f in foc[1:]:
                f["w"] = 0.4 / max(len(foc) - 1, 1)
        tot = sum(f["w"] for f in foc) or 1
        for f in foc:
            f["w"] = round(f["w"] / tot, 3)
        rows.append({
            "sid6": sid6, "name": name, "avg": round(avg, 2),
            "min_score": float(st.get("min") or 0), "max_score": float(st.get("max") or 0),
            "submit": int(st.get("workSubmited") or 0), "complete": int(st.get("completeNum") or 0),
            "sign": None, "sign_total": None,
            "level": a.get("level", ""), "overall": a.get("overall"),
            "focus": foc,
            "missing": missing,
        })

    # 签到：analysis 里有 sign / sign_total
    for r in rows:
        a = ana.get(r["name"], {})
        r["sign"] = a.get("sign")
        r["sign_total"] = a.get("sign_total")

    bad = [k for k, v in dup.items() if v > 1]
    if bad:
        print("[warn] 学号后 6 位重复：%s（这些学生将无法登录，需要换校验位）" % bad)

    import datetime as _dt
    fetch_time = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    dump({"course": course, "clazz": clazz, "med": med, "fetch_time": fetch_time,
          "questions": len(qs), "by_module": {k: len(v) for k, v in by_mod.items()},
          "students": rows}, os.path.join(outdir, "plan_students.json"))

    # 前端题库：不带学生数据
    if app_dir:
        pub = [{"id": q["id"], "work": q["work"], "module": q["module"], "type": q["type"],
                "stem": q["stem"], "options": q["options"], "answer": q["answer"],
                "analysis": q.get("analysis") or ""} for q in qs]
        os.makedirs(app_dir, exist_ok=True)
        with open(os.path.join(app_dir, "bank.json"), "w", encoding="utf-8") as f:
            json.dump({"clazz": clazz, "count": len(pub), "fetch_time": fetch_time,
                       "questions": pub}, f, ensure_ascii=False)
        print("[app] bank.json → %s（%d 题）" % (app_dir, len(pub)))

    print("[plan] 学生 %d 人；模块题量：%s" % (len(rows), by_mod and
          ", ".join("%s %d" % (k, len(v)) for k, v in by_mod.items())))
    print("[plan] 示例：%s(%s) 焦点 %s" % (rows[0]["name"], rows[0]["sid6"],
          " / ".join("%s %.0f%%" % (f["module"][:12], f["w"] * 100) for f in rows[0]["focus"])))
    return rows


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    app = None
    if "--app" in sys.argv:
        app = sys.argv[sys.argv.index("--app") + 1]
    run(sys.argv[1], sys.argv[2], class_dir(sys.argv[2], course=sys.argv[1]), app_dir=app)
