# -*- coding: utf-8 -*-
"""步骤 3：知识点掌握度 + 薄弱判定 + 风险名单 → knowledge.json

知识点名称来自 `modules.json`（由助手阅读 questions.json 真题后撰写，代码无法语义推断）：
{
  "modules": {"作业2": "人类智能与图灵测试", "作业3": "AI概述·研究方法与社会影响", ...},
  "last_kps": [{"name": "灰度直方图", "detail": "亮度分布、曝光判断"}],
  "common_traits": ["题量大、细节易混", "简答论述答不全"],
  "review_plan": [["0--2 min", "上次作业讲评", "通报未交名单，不展开讲题"], ...],
  "module_advice": {"深度学习·CNN/RNN/LSTM": "讲透1-2道典型题：CNN 提局部特征 vs RNN 处理序列"},
  "weak_line": 82
}
缺省时按作业名兜底并报警，不臆造知识点。
"""
import os
from collections import Counter

from common import dump, esc, load, pick_last_work, score_of

CONFIG_NAME = "modules.json"

DEFAULT_CFG = {
    "modules": {},
    "last_kps": [],
    "common_traits": [],
    "review_plan": [],
    "module_advice": {},
    "weak_line": 82,
}


def ensure_config(outdir):
    """生成可编辑的 modules.json 骨架，供助手读完真题后填写。"""
    path = os.path.join(outdir, CONFIG_NAME)
    if os.path.exists(path):
        return load(path), False
    D = load(os.path.join(outdir, "fulldata.json"), {})
    cfg = dict(DEFAULT_CFG)
    cfg["modules"] = {w["workName"]: "" for w in D.get("works", [])}
    dump(cfg, path)
    return cfg, True


def run(course, clazz, outdir, **kw):
    D = load(os.path.join(outdir, "fulldata.json"))
    A = load(os.path.join(outdir, "analysis.json"))
    DG = load(os.path.join(outdir, "diag.json")) or A
    Q = load(os.path.join(outdir, "questions.json"), {})
    cfg, fresh = ensure_config(outdir)
    if fresh:
        print("[knowledge] 已生成 modules.json 骨架 —— 请阅读 questions.json 真题后填写知识点名称，再重跑本步骤")

    works = D["works"]
    modules_map = {k: v for k, v in (cfg.get("modules") or {}).items() if v}
    weak_line = float(cfg.get("weak_line") or 82)

    graded = [w for w in works if score_of(w) > 0]
    for w in graded:
        w["_mod"] = modules_map.get(w["workName"], w["workName"])
        w["_avg"] = score_of(w)

    med = sorted(w["_avg"] for w in graded)[len(graded) // 2] if graded else 0.0
    weak = [w for w in graded if w["_avg"] < weak_line]

    # 共性特征：优先人工配置，否则按题量/题型做保守推断
    traits = list(cfg.get("common_traits") or [])
    if not traits:
        if any((w.get("questionNum") or 0) >= 30 for w in weak):
            traits.append("题量大、覆盖面广，细节概念易混淆")
        types = " ".join(
            str(item)
            for w in weak
            for item in ((Q.get(w["workName"], {}) or {}).get("types", []) or [])
        )
        if any(k in types for k in ("简答", "论述", "名词解释")):
            traits.append("简答论述题，失分在答不全、组织不成段")
        traits.append("以概念理解与辨析为主")

    lw = pick_last_work(works) or {}
    last_name = lw.get("workName", "")
    last_module = modules_map.get(last_name, last_name)
    last_kps = cfg.get("last_kps") or []
    if not last_kps:
        print("[warn] modules.json 未填 last_kps：上次作业知识点表将为空")

    # 风险名单：类型权重 + 低分 + 漏交 + 缺勤，降序
    wtype = {"态度型·重点": 30, "综合型": 28, "能力型": 20,
             "态度型·漏交": 12, "态度型·出勤": 12, "良好": 0}
    rows = []
    for a in DG.get("analysis", []):
        avg = float(a.get("avg") or 0)
        risk = (wtype.get(a.get("type"), 0)
                + max(0.0, 82 - avg) * 0.6
                + (a.get("complete", 0) - a.get("submit", 0)) * 4
                + (a.get("sign_total", 0) - a.get("sign", 0)) * 4)
        rows.append({
            "name": a["name"], "type": a.get("type", ""), "avg": avg,
            "submit": a.get("submit", 0), "complete": a.get("complete", 0),
            "sign": a.get("sign", 0), "sign_total": a.get("sign_total", 0),
            "diag": a.get("diag", ""), "advice": a.get("advice", []),
            "overall": a.get("overall", 0), "risk": round(risk, 1),
        })
    rows.sort(key=lambda x: -x["risk"])
    S = A["summary"]

    # 十分钟复习计划：优先人工配置，否则按时长自动分配薄弱模块
    plan = cfg.get("review_plan") or []
    if not plan:
        plan = [["0--2", "上次作业讲评",
                 f"通报提交与未交名单，点名未交学生；上次作业未批改则不展开讲题"]]
        slots = [["2--7", "7--9", "9--10"][i] for i in range(min(3, len(weak)))]
        for slot, w in zip(slots, weak):
            adv = (cfg.get("module_advice") or {}).get(w["_mod"]) or \
                  f"讲透 1--2 道典型题，拆解思路，不逐题讲评（该模块均分 {w['_avg']:.1f}）"
            plan.append([slot, w["_mod"], adv])

    out = {
        "last_work": last_name,
        "last_module": last_module,
        "last_kps": last_kps,
        "last_graded": score_of(lw) > 0,
        "modules": [{"name": w["_mod"], "work": w["workName"], "avg": round(w["_avg"], 2),
                     "questionNum": w.get("questionNum") or 0,
                     "weak": w["_avg"] < weak_line} for w in graded],
        "weak_modules": [{"name": w["_mod"], "work": w["workName"],
                          "avg": round(w["_avg"], 2)} for w in weak],
        "common_traits": traits,
        "review_plan": plan,
        "med": round(med, 2),
        "weak_line": weak_line,
        "risk_list": [r for r in rows if r["type"] != "良好"],
        "n_risk": sum(1 for r in rows if r["type"] != "良好"),
        "n_students": len(rows),
        "cum_submit_rate": S["cum_submit_rate"],
        "cum_sign_rate": S["cum_sign_rate"],
    }
    dump(out, os.path.join(outdir, "knowledge.json"))

    print("[knowledge] 已批改 %d 次，薄弱线 %.0f，薄弱模块 %d 个，风险名单 %d 人"
          % (len(graded), weak_line, len(weak), out["n_risk"]))
    for m in out["weak_modules"]:
        print("   · %s（%s）%.2f" % (m["name"], m["work"], m["avg"]))
    print("   上次作业：%s（%s，%s）" % (last_name, last_module,
                                        "已批改" if out["last_graded"] else "未批改"))
    return out
