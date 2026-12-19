# -*- coding: utf-8 -*-
"""
课前报告生成器
==============
输入: 课表(课程+班级+星期节次) → 拉取该班作业/签到数据
输出: 课前报告 Markdown（未交名单 / 薄弱知识点归纳 / 签到概况）

AI归纳用本地日日新中转(127.0.0.1:8018)，不可用时降级为纯规则统计。
"""
import json, time, datetime, re

# ============ 课表配置（老师填这里） ============
# weekday: 1=周一 ... 7=周日; 节次按学校作息
TIMETABLE = [
    # 示例：周三上午1-2节 人工智能 1班
    {"weekday": 3, "lessons": "1-2", "course": "人工智能", "clazz": "1班", "remind_before": 10},
    # 示例：周三下午5-6节 人工智能 2班
    {"weekday": 3, "lessons": "5-6", "course": "人工智能", "clazz": "2班", "remind_before": 10},
]

SENSENOVA_URL = "http://127.0.0.1:8018/v1/chat/completions"
SENSENOVA_MODEL = "sensenova-6.8-flash"


def ai_summarize(prompt, system=None):
    """调本地日日新中转做归纳，失败返回None（调用方降级）"""
    import requests
    body = {
        "model": SENSENOVA_MODEL,
        "messages": ([{"role": "system", "content": system}] if system else []) +
                    [{"role": "user", "content": prompt}],
        "max_tokens": 2000, "temperature": 0.3,
    }
    try:
        r = requests.post(SENSENOVA_URL, json=body, timeout=90)
        r.raise_for_status()
        j = r.json()
        return j["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"  [AI] 日日新调用失败({e})，降级为规则统计")
        return None


def gather_class_report(cx, course_name, clazz_name):
    """实时拉取某课程某班的完整学情，返回数据包。

    数据新鲜度铁律：本函数每次调用都直接打学习通实时接口，不读任何本地缓存，
    因此"每次上课前跑一次"拿到的永远是当下最新数据（作业提交数、批改分、签到都在变）。
    fetch_time 记录本次抓取时刻，写进报告让老师一眼确认数据不是旧的。
    """
    from chaoxing import match_clazz
    fetch_time = datetime.datetime.now()
    courses = cx.get_courses()
    target = [c for c in courses if c["name"] == course_name]
    if not target:
        raise RuntimeError(f"找不到课程: {course_name}")
    tok = cx.enter_course(target[0]["courseId"], target[0]["enc"], target[0]["personId"])
    # 找班级id（兼容'2601'/'1班'/'人工智能2601'等多种写法）
    clazzes = cx.get_all_clazzes(tok)
    cl = match_clazz(clazzes, clazz_name)
    if not cl:
        raise RuntimeError(f"课程{course_name}下找不到班级: {clazz_name} (现有: {[c['name'] for c in clazzes]})")
    clazzid = cl["clazzid"]

    works = cx.get_work_stats(tok, clazzid)          # 按作业
    students = cx.get_student_works(tok, clazzid)    # 按学生
    signs = cx.get_sign_activities(tok, clazzid)     # 签到活动
    # 最近一次签到明细
    last_sign_detail = cx.get_sign_detail(tok, signs[0]["activeId"], clazzid) if signs else {}
    # 累计签到统计（按学生）
    sign_counts = {}
    for a in signs:
        d = cx.get_sign_detail(tok, a["activeId"], clazzid)
        for u in d.get("signedInList", []):
            sign_counts[u["name"]] = sign_counts.get(u["name"], 0) + 1
    return {"course": course_name, "clazz": clazz_name, "clazzid": clazzid,
            "works": works, "students": students, "signs": signs,
            "last_sign": last_sign_detail, "sign_counts": sign_counts,
            "total_signs": len(signs),
            "fetch_time": fetch_time.strftime("%Y-%m-%d %H:%M:%S")}


def build_report(data):
    """生成课前报告Markdown"""
    course, clazz = data["course"], data["clazz"]
    works, students = data["works"], data["students"]
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    fetch = data.get("fetch_time") or now
    lines = [f"# 📋 课前学情报告：{course} · {clazz}",
             f"*数据抓取时间: {fetch} · 数据源: 学习通实时接口（非缓存）*", ""]

    # ---- 1. 作业完成情况 ----
    lines.append("## 一、作业完成情况")
    missing_students = []
    for st in students:
        if st.get("workSubmited", 0) < st.get("completeNum", 0):
            missing_students.append(st)
    if students:
        total_works = max((s.get("completeNum", 0) for s in students), default=0)
        avg_submit = sum(s.get("workSubmited", 0) for s in students) / len(students)
        lines.append(f"- 共 **{total_works}** 次作业，全班人均提交 **{avg_submit:.1f}** 次，**{len(missing_students)}** 人存在漏交")
    # 未交名单（按缺交次数倒序）
    if missing_students:
        missing_students.sort(key=lambda x: x.get("completeNum", 0) - x.get("workSubmited", 0), reverse=True)
        lines.append("")
        lines.append("### ⚠️ 漏交作业学生名单（提醒他们补交）")
        lines.append("")
        lines.append("| 学生 | 学号 | 已交/应交 | 缺交次数 | 平均分 |")
        lines.append("|---|---|---|---|---|")
        for st in missing_students:
            gap = st.get("completeNum", 0) - st.get("workSubmited", 0)
            lines.append(f"| {st.get('userName','')} | {st.get('aliasName','')} | "
                         f"{st.get('workSubmited',0)}/{st.get('completeNum',0)} | "
                         f"**{gap}** | {st.get('avg','-')} |")

    # ---- 2. 薄弱知识点（AI归纳 or 规则） ----
    lines.append("")
    lines.append("## 二、薄弱知识点归纳")
    import datetime as _dt
    now = _dt.datetime.now()
    # 区分：已截止（有endTime且已过；或无截止时间但发布超3天视为已收）vs 进行中
    finished, ongoing = [], []
    for w in works:
        et = w.get("endTime") or ""
        st = w.get("startTime") or ""
        if et and et < now.strftime("%Y-%m-%d %H:%M"):
            finished.append(w)
        elif not et and st:
            try:
                st_dt = _dt.datetime.strptime(st, "%Y-%m-%d %H:%M")
                (finished if (now - st_dt).days >= 3 else ongoing).append(w)
            except ValueError:
                ongoing.append(w)
        else:
            ongoing.append(w)

    def _weak(w):
        """弱判定：提交率<90%，或均分在(0,85)之间（0=未批改不算弱）"""
        rate = w.get("workSubmit", 0) / max(w.get("totalPublish", 1), 1)
        try:
            score = float(w.get("avgScore") or 0)
        except (TypeError, ValueError):
            score = 0
        score_weak = 0 < score < 85
        return rate < 0.9 or score_weak

    def _stat_line(w, tag):
        rate = w.get("workSubmit", 0) / max(w.get("totalPublish", 1), 1) * 100
        return f"- **{w.get('workName','')}**（{tag}：提交率{rate:.0f}%，均分{w.get('avgScore','-')}）"

    prompt = ("以下是高职《%s》课程%s的作业统计（按时间正序），每行: 作业名|发布人数|提交人数|平均分|题目数|状态。\n%s\n\n"
              "状态为'进行中'的作业尚未截止，其低提交率不代表知识薄弱，不参与薄弱知识点归纳；"
              "仅依据'已截止'的作业分析。请站在任课教师角度："
              "1)指出提交率低或平均分低反映出的薄弱知识点(2-4个)；"
              "2)每个知识点一句话说明建议课上怎么再讲(重讲要点)；"
              "3)如有进行中作业且提交率低，在结尾单独提醒一句督促补交。"
              "直接输出Markdown列表，不要前后缀。" %
              (course, clazz,
               "\n".join(f"{w.get('workName','')}|{w.get('totalPublish',0)}|{w.get('workSubmit',0)}|{w.get('avgScore',0)}|{w.get('questionNum',0)}|{'进行中' if w in ongoing else '已截止'}"
                         for w in works)))
    ai = ai_summarize(prompt, system="你是高职教学数据分析助手，输出简洁、可执行。")
    if ai:
        lines.append(ai)
    else:
        lines.append("*AI归纳不可用，规则统计如下（仅计已截止作业）：*")
        weak_finished = [w for w in finished if _weak(w)]
        for w in weak_finished[:6]:
            lines.append(_stat_line(w, "已截止"))
        if not weak_finished:
            lines.append("-（已截止作业暂无薄弱项）")
        if ongoing:
            lines.append("")
            lines.append("**进行中作业（未截止，督促补交）：**")
            # 只列提交率<100%的，最多6条
            for w in [x for x in ongoing if x.get("workSubmit", 0) < x.get("totalPublish", 0)][:6]:
                lines.append(_stat_line(w, "进行中"))

    # ---- 3. 签到情况 ----
    lines.append("")
    lines.append("## 三、签到情况")
    ls = data["last_sign"]
    if ls:
        last_time = "-"
        if data.get("signs"):
            try:
                last_time = datetime.datetime.fromtimestamp(data["signs"][0]["createtime"] / 1000).strftime("%m-%d %H:%M")
            except Exception:
                pass
        lines.append(f"### 上次签到（{last_time}）")
        lines.append(f"- 签到率 **{ls.get('signRate', 0)}%**，已签 {len(ls.get('signedInList', []))} 人 / 未签 {len(ls.get('notSignedInList', []))} 人")
        unsig = [u["name"] for u in ls.get("notSignedInList", []) if u.get("name")]
        if unsig:
            lines.append(f"- 未签名单: {'、'.join(unsig)}")
    # 累计签到
    sc = data["sign_counts"]
    total = data["total_signs"]
    if sc and total:
        lines.append("")
        lines.append(f"### 累计签到（共 {total} 次）")
        full_att = [n for n, c in sc.items() if c >= total * 0.9]
        poor_att = sorted([(n, c) for n, c in sc.items() if c < total * 0.6], key=lambda x: x[1])
        lines.append(f"- 全勤(≥90%): **{len(full_att)}** 人")
        if poor_att:
            lines.append(f"- 出勤率低(<60%)需关注: " + "、".join(f"{n}({c}/{total})" for n, c in poor_att[:10]))

    lines.append("")
    lines.append("---")
    lines.append("*本报告由AI教学闭环系统自动生成 · 数据来自学习通接口*")
    return "\n".join(lines)


if __name__ == "__main__":
    import os, sys
    sys.path.insert(0, os.path.dirname(__file__))
    from chaoxing import ChaoxingClient
    cx = ChaoxingClient.password_login(os.environ["XX_PHONE"], os.environ["XX_PWD"])
    data = gather_class_report(cx, "人工智能", "1班")
    print(build_report(data))
