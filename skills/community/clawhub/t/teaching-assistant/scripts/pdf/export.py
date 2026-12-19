# -*- coding: utf-8 -*-
"""步骤 1：导出班级明细数据，并算出 analysis.json（预警分级/综合分）与 diag.json（务实分类/建议）。

数据口径（硬规则）：
- 只统计「累计总体」与「上一次」两组，不逐次罗列；
- 上次作业未批改（均分 0）时，不臆造掌握度，只标"待批改"。
"""
import os
import statistics

from common import dump, load, pick_last_work, score_of


def build_analysis(outdir):
    """analysis.json：summary + 每生 dims/overall/level/tips（综合分越低越需关注）。"""
    D = load(os.path.join(outdir, "fulldata.json"))
    works, students = D["works"], D["students"]
    signs_total = D["total_signs"]
    sc = D["sign_counts"]

    def sign_cnt(name):
        return min(sc.get(name, 0), signs_total)   # 兼容个别脏数据 > 总次数

    avgs = [float(s["avg"]) for s in students if s.get("avg")]
    med_avg = round(statistics.median(avgs), 2) if avgs else 0.0

    tot_publish = sum(w["totalPublish"] for w in works)
    tot_submit = sum(w["workSubmit"] for w in works)
    cum_submit_rate = tot_submit / max(tot_publish, 1) * 100
    graded = [score_of(w) for w in works if score_of(w) > 0]
    cum_avg = sum(graded) / len(graded) if graded else 0.0

    lw = pick_last_work(works) or {}
    last_rate = lw.get("workSubmit", 0) / max(lw.get("totalPublish", 1), 1) * 100
    last_avg = score_of(lw)

    last = D.get("last_sign", {})
    nsigned = len(last.get("signedInList", []))
    nnot = len(last.get("notSignedInList", []))
    last_sign_rate = nsigned / max(nsigned + nnot, 1) * 100
    cum_sign_rate = sum(sign_cnt(s["userName"]) for s in students) / max(len(students) * signs_total, 1) * 100

    analysis = []
    for st in students:
        name = st["userName"]
        sub, comp = st.get("workSubmited", 0), st.get("completeNum", 0)
        gap = comp - sub
        avg = float(st["avg"]) if st.get("avg") else 0.0
        mn = float(st.get("min") or 0)
        sg = sign_cnt(name)
        submit_rate = sub / max(comp, 1) * 100
        sign_rate = sg / max(signs_total, 1) * 100
        overall = 0.30 * submit_rate + 0.40 * min(avg, 100) + 0.30 * sign_rate

        if gap >= 2 or sign_rate < 60 or (avg and avg < 70):
            level = "高危预警"
        elif gap == 1 or (avg and avg < med_avg - 3) or sign_rate < 87.5:
            level = "关注"
        elif submit_rate >= 99.9 and sign_rate >= 99 and avg >= 88:
            level = "优秀"
        else:
            level = "正常"

        tips = []
        if gap > 0:
            tips.append(f"补交 {gap} 次缺交作业（当前 {sub}/{comp}），本周内登录学习通逐项补齐。")
        if avg and avg < med_avg - 3:
            tips.append(f"均分 {avg:.1f} 低于班级中位 {med_avg}，建议针对综合性/应用性题型查漏补缺，重做对应错题。")
        elif avg >= 88:
            tips.append(f"均分 {avg:.1f} 位列班级前列，可尝试拓展题保持优势。")
        elif avg:
            tips.append(f"均分 {avg:.1f} 处于中游，建议针对薄弱题目查漏补缺，争取进入上游。")
        if sign_rate < 87.5:
            tips.append(f"出勤 {sg}/{signs_total}，签到率偏低，务必按时参加下次课并签到。")
        elif sign_rate >= 99:
            tips.append("出勤全勤，保持良好学习习惯。")
        if mn and mn < 60:
            tips.append(f"最低分仅 {mn:.1f}，存在明显短板，建议从该次作业知识点重新梳理。")
        if not tips:
            tips.append("各项指标均衡，继续保持。")

        analysis.append({
            "name": name, "sid": st.get("aliasName", ""),
            "submit": sub, "complete": comp, "gap": gap,
            "avg": st.get("avg") or 0, "min": st.get("min") or 0, "max": st.get("max") or 0,
            "sign": sg, "sign_total": signs_total,
            "dims": {"作业提交率": round(submit_rate, 1), "作业均分": round(min(avg, 100), 1),
                     "出勤签到率": round(sign_rate, 1), "学习稳定度": max(0, 100 - gap * 18)},
            "overall": round(overall, 1), "level": level, "tips": tips,
        })

    analysis.sort(key=lambda a: a["overall"])
    summary = {
        "n_works": len(works), "n_signs": signs_total,
        "cum_submit_rate": round(cum_submit_rate, 1), "cum_avg": round(cum_avg, 2),
        "last_work_name": lw.get("workName", ""),
        "last_submit_rate": round(last_rate, 1), "last_graded": last_avg > 0,
        "last_avg": round(last_avg, 2),
        "cum_sign_rate": round(cum_sign_rate, 2), "last_sign_rate": round(last_sign_rate, 2),
        "nsigned": nsigned, "nnot": nnot,
        "last_absent": [u.get("name") for u in last.get("notSignedInList", []) if u.get("name")],
    }
    dump({"analysis": analysis, "med_avg": med_avg, "summary": summary},
         os.path.join(outdir, "analysis.json"))
    print("[analysis] 中位均分 %.2f | 需关注 %d/%d 人 | 上次作业 %s 提交率 %.1f%%（%s）"
          % (med_avg, sum(1 for a in analysis if a["level"] in ("高危预警", "关注")), len(analysis),
             summary["last_work_name"], summary["last_submit_rate"],
             "已批改" if summary["last_graded"] else "未批改"))
    return summary


def build_diag(outdir):
    """diag.json：把"态度问题"和"能力问题"分开——这是务实建议的核心。"""
    A = load(os.path.join(outdir, "analysis.json"))
    ana, med, S = A["analysis"], A["med_avg"], A["summary"]

    for a in ana:
        gap = a["gap"]
        avg = float(a["avg"] or 0)
        sign, total = a["sign"], a["sign_total"]
        low_att = sign < total * 0.75
        low_score = bool(avg) and avg < med - 3
        missing = gap > 0
        parts = []
        if missing:
            parts.append(f"缺交{gap}次")
        if low_att:
            parts.append(f"出勤{sign}/{total}")

        if (missing and low_att) or gap >= 2:
            if low_score:
                typ, diag = "综合型", f"{'、'.join(parts)}，且均分 {avg:.1f} 偏低"
                advice = [f"先解决态度问题：{'、'.join(parts)}，明确补交/到课要求",
                          "再安排基础辅导，重做低分错题"]
            else:
                typ, diag = "态度型·重点", f"成绩尚可（{avg:.1f}），但{'、'.join(parts)}"
                advice = [f"态度问题突出：{'、'.join(parts)}，课前单独点名并限期整改",
                          "成绩基础不差，无需知识辅导，重点在督促"]
        elif low_score and not missing and not low_att:
            typ, diag = "能力型", f"全勤全交，但均分 {avg:.1f} 偏低"
            advice = ["学习态度端正但基础薄弱，课后针对性辅导，重做低分错题"]
        elif low_score:
            typ, diag = "综合型", f"{'、'.join(parts)}，且均分 {avg:.1f} 偏低"
            advice = [f"督促{'、'.join(parts)}", "同步安排基础辅导，重做低分错题"]
        elif missing:
            typ, diag = "态度型·漏交", f"成绩尚可（{avg:.1f}），但缺交 {gap} 次"
            advice = [f"单独提醒补交 {gap} 次作业，明确截止时间；无需知识辅导"]
        elif low_att:
            typ, diag = "态度型·出勤", f"成绩尚可（{avg:.1f}），但出勤 {sign}/{total}"
            advice = ["核实缺勤原因，强调出勤与平时分挂钩；按时参加下次课"]
        else:
            typ, diag = "良好", "各项指标正常"
            advice = ["保持现状，可作为班级正向激励对象"]
        a["type"], a["diag"], a["advice"] = typ, diag, advice

    priority = {"态度型·重点": 0, "综合型": 1, "能力型": 2,
                "态度型·漏交": 3, "态度型·出勤": 4, "良好": 5}
    ana.sort(key=lambda x: (priority.get(x["type"], 9), x["overall"]))
    dump({"analysis": ana, "med_avg": med, "summary": S}, os.path.join(outdir, "diag.json"))

    from collections import Counter
    print("[diag] 分类：" + "、".join(f"{k}{v}人" for k, v in Counter(a["type"] for a in ana).items()))
    return ana


def run(course, clazz, outdir, **kw):
    from schedule import load_session
    from report import gather_class_report

    cx = load_session()
    if cx is None:
        raise SystemExit("SESSION_EXPIRED: 学习通会话失效，先运行 "
                         "python scripts/run_report.py --qr 扫码登录")
    data = gather_class_report(cx, course, clazz)
    dump(data, os.path.join(outdir, "fulldata.json"))
    print("[data] 作业 %d 次 / 学生 %d 人 / 签到 %d 次"
          % (len(data["works"]), len(data["students"]), data["total_signs"]))
    build_analysis(outdir)
    build_diag(outdir)
