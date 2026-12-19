# -*- coding: utf-8 -*-
"""步骤 5：生成两版 LaTeX 源文件
  brief.tex  —— 2 页：课前只看"上一次"（指标卡 + 知识点吸收 + 薄弱模块 + 十分钟复习计划 + 风险名单）
  detail.tex —— 6 页：承接全部历史（总览、薄弱知识点、学生分层、累计与逐次明细）

版式硬规则（踩过的坑）：
  · booktabs 必须加载，否则 \\toprule 未定义
  · \\toprule / \\midrule 后必须留一个空格再接中文，否则命令名吞掉汉字
  · p 列 tabular 里不能塞普通段落 + \\bottomrule（Misplaced \\noalign），改用 \\hrule + 段落
  · 正文里的 % 一律 esc() 成 \\%，否则 LaTeX 当注释吞掉后半段
"""
import datetime
import os
import re

from common import esc, load, pick_last_work, score_of

TITLE_BRIEF = "课前速览"
TITLE_DETAIL = "课前学情详细报告"

_TYPE_ABBR = {"单选题": "单选", "多选题": "多选", "填空题": "填空",
              "判断题": "判断", "简答题": "简答", "论述题": "论述"}


def _short_types(types):
    """'一.单选题（共15题）' → '单选'；用于指标卡下方一行说明。"""
    out = []
    for t in types or []:
        t = re.sub(r"^[一二三四五六七八九十]+\s*[、.．]\s*", "", str(t))
        t = t.split("（")[0].split("(")[0].strip()
        t = _TYPE_ABBR.get(t, t)
        if t and t not in out:
            out.append(t)
    return "/".join(out)


def _date_only(s):
    s = str(s or "").strip()
    return s[:10] if len(s) >= 10 and s[4] == "-" else s


def _sec(title):
    """带色条的章节标题（替代 \\section，避免多出 "1 一、" 这种编号）。"""
    return (r"\par\vspace{6pt}\noindent{\Large\bfseries\color{headbg}" + title +
            r"}\par\vspace{1.5pt}\noindent{\color{headbg}\rule{\linewidth}{0.9pt}}\par\vspace{3pt}" + "\n")


def _sub(title):
    return r"\par\vspace{6pt}\noindent{\large\bfseries " + title + r"}\par\vspace{2pt}" + "\n"


PREAMBLE = r"""\documentclass[UTF8,a4paper,10pt]{ctexart}
\usepackage{geometry}\geometry{left=1.45cm,right=1.45cm,top=1.25cm,bottom=1.05cm}
\usepackage[table]{xcolor}
\usepackage{graphicx}\graphicspath{{charts/}}
\usepackage{array}\usepackage{booktabs}\usepackage{float}\usepackage{needspace}
\usepackage{fancyhdr}
\definecolor{headbg}{HTML}{2E5A9C}
\definecolor{weakred}{HTML}{C0392B}
\definecolor{amber}{HTML}{B9770E}
\definecolor{lite}{HTML}{EAF0F8}
\newenvironment{notebox}[1]{\par\smallskip\noindent{\bfseries\color{headbg}#1}\par\smallskip}{\par\smallskip\noindent\textcolor{headbg}{\rule{\linewidth}{0.6pt}}\par\smallskip}
"""


def _logo_row(course, stamp, logo):
    if logo:
        head = r"\noindent\includegraphics[height=0.85cm]{" + logo + r"}\hfill"
    else:
        head = r"\noindent\hfill"
    return head + r"{\footnotesize\color{gray} " + esc(course) + r" \quad|\quad " + esc(stamp) + r"}\par\vspace{3pt}" + "\n"


def _banner(title, subtitle=None):
    s = (r"{\color{headbg}\rule{\linewidth}{2pt}\par\vspace{3pt}" + "\n"
         r"{\LARGE\bfseries " + esc(title) + r"}\par" + "\n")
    if subtitle:
        s += r"{\small " + subtitle + r"}\par" + "\n"
    return s + r"}\vspace{2pt}\noindent{\color{headbg}\rule{\linewidth}{0.8pt}}\par\vspace{5pt}" + "\n"


# --------------------------------------------------------------------------- brief
def _script_pages(T, meta, stamp):
    """把 tutorial.json（AI 生成的逐字稿）渲染成可照念的讲义页。

    版式要点：黑体段落 = 可直接念的话；notebox 里放板书/提问/易错（可跨页，不裁切）。
    """
    if not T or not T.get("blocks"):
        return []
    logo = meta.get("logo")
    n_words = sum(len(x) for b in T["blocks"] for x in b.get("script") or []) + len(T.get("opening", ""))
    mins = " / ".join(b.get("min", "").replace("--", "–") for b in T["blocks"])

    P = [r"\newpage" + "\n", _logo_row(meta["course"], stamp, logo)]
    P.append(_banner("附 · 课前 10 分钟复习讲义（可直接照讲）",
                     ("主线：" + esc(meta.get("last_module") or T.get("meta", {}).get("last_module", ""))
                      + r" \quad|\quad 分段：" + esc(mins)
                      + r" \quad|\quad 逐字稿约 " + str(n_words) + " 字")))
    P.append(r"{\footnotesize\color{gray} 正文段落为可直接念的讲稿；灰框内为板书、提问答案、易错纠正，"
             r"是给自己看的，不用念。}\par\vspace{5pt}" + "\n")

    if T.get("opening"):
        P.append(r"\noindent{\bfseries 开场（照念）}\par\vspace{1pt}" + "\n")
        P.append(r"\noindent " + esc(T["opening"]) + r"\par\vspace{4pt}" + "\n")

    for b in T["blocks"]:
        P.append(r"\needspace{6\baselineskip}" + "\n")
        P.append(r"\par\vspace{7pt}\noindent{\large\bfseries\color{headbg}"
                 + esc(b.get("min", "").replace("--", "–")) + r"\quad " + esc(b.get("title", ""))
                 + r"}\par" + "\n")
        if b.get("goal"):
            P.append(r"{\footnotesize\color{gray} 目标：" + esc(b["goal"]) + r"}\par" + "\n")
        P.append(r"\noindent{\color{headbg}\rule{\linewidth}{0.5pt}}\par\vspace{2pt}" + "\n")

        P.append(r"{\linespread{1.12}\selectfont" + "\n")
        for seg in b.get("script") or []:
            P.append(r"\noindent\hspace{2em}" + esc(seg) + r"\par\vspace{2.5pt}" + "\n")
        P.append(r"}\par" + "\n")

        box = []
        if b.get("board"):
            box.append(r"\noindent{\color{headbg}板书}：" +
                       "；".join("{\\textbullet}~" + esc(x) for x in b["board"]) + r"\par")
        ask = b.get("ask") or {}
        if ask.get("q"):
            box.append(r"\noindent{\color{headbg}问}：" + esc(ask["q"]) +
                       (r"\quad{\color{headbg}答}：" + esc(ask["a"]) if ask.get("a") else "") + r"\par")
        pit = b.get("pitfall") or {}
        if pit.get("wrong"):
            box.append(r"\noindent{\color{weakred}易错}：" + esc(pit["wrong"]) +
                       (r"~$\rightarrow$~" + esc(pit["right"]) if pit.get("right") else "") + r"\par")
        if box:
            P.append(r"\begin{notebox}{}\footnotesize" + "\n" + "".join(box) + r"\end{notebox}" + "\n")

        if b.get("sum"):
            P.append(r"\noindent{\footnotesize\color{weakred}\textbf{收束（照念）}："
                     + esc(b["sum"]) + r"}\par\vspace{2pt}" + "\n")

    # 收尾：随堂小测 + 过渡 + 提示
    P.append(r"\needspace{9\baselineskip}\par\vspace{7pt}\noindent{\large\bfseries\color{headbg}收尾：随堂小测与过渡}\par"
             r"\noindent{\color{headbg}\rule{\linewidth}{0.5pt}}\par\vspace{2pt}" + "\n")
    q = T.get("quiz") or {}
    if q.get("q"):
        P.append(r"\noindent{\bfseries 测（30 秒）：}" + esc(q["q"]) + r"\par\vspace{2pt}" + "\n")
        if q.get("a"):
            P.append(r"{\footnotesize\color{gray} 参考答：" + esc(q["a"]) + r"}\par\vspace{3pt}" + "\n")
    if T.get("bridge"):
        P.append(r"\noindent{\bfseries 过渡（照念）：}" + esc(T["bridge"]) + r"\par\vspace{4pt}" + "\n")
    if T.get("tips"):
        P.append(r"\begin{notebox}{}\footnotesize" + "\n" +
                 "".join(r"\noindent{\color{weakred}提示}：" + esc(t) + r"\par" for t in T["tips"]) +
                 r"\end{notebox}" + "\n")
    qa = T.get("short_answers") or []
    if qa:
        P.append(r"\par\vspace{6pt}\noindent{\bfseries 简答题速答卡（上次作业原题，照这个骨架说）}\par\vspace{2pt}" + "\n")
        P.append(r"{\footnotesize\setlength{\tabcolsep}{3pt}" + "\n" +
                 r"\begin{tabular}{@{}p{0.34\linewidth}p{0.62\linewidth}@{}}\toprule " + "\n" +
                 r"\textbf{原题} & \textbf{三句话答法} \\\midrule " + "\n")
        for it in qa:
            P.append(esc(it.get("q", "")) + " & " + esc(it.get("a", "")) + r" \\" + "\n")
        P.append(r"\bottomrule\end{tabular}\par}" + "\n")

    src = T.get("source", "")
    if src and src != "AI":
        P.append(r"{\scriptsize\color{gray} 本讲稿由规则兜底生成（AI 中转不可用），建议恢复后重跑 tutorial 步骤。}" + "\n")

    # 页尾留白改为可手写的课堂记录区（不打字也能用）
    P.append(r"\par\vspace{8pt}\noindent{\footnotesize\color{gray} 课堂记录（学生反应 / 哪句没讲完 / 下节课接着补）：}\par\vspace{3pt}" + "\n")
    for _ in range(4):
        P.append(r"\noindent{\color{gray}\makebox[0.97\linewidth]{\dotfill}}\par\vspace{11pt}" + "\n")
    return P


def build_brief(outdir, meta):
    D = load(os.path.join(outdir, "fulldata.json"))
    A = load(os.path.join(outdir, "analysis.json"))
    K = load(os.path.join(outdir, "knowledge.json"))
    S = A["summary"]
    lw = pick_last_work(D["works"]) or {}
    sub, total = lw.get("workSubmit", 0), max(lw.get("totalPublish", 1), 1)
    unsub = max(total - sub, 0)
    absent = S.get("last_absent") or []
    last_name = lw.get("workName", "")
    stamp = datetime.datetime.now().strftime("%m-%d %H:%M")
    logo = meta.get("logo")

    last_label = esc(last_name) if last_name.startswith("作业") else "作业 " + esc(last_name)
    if S.get("last_graded"):
        sub_line = "上次" + last_label + "已批改（均分 %.2f），按真实失分补讲" % S.get("last_avg", 0)
    else:
        sub_line = "上次" + last_label + "尚未批改，重点讲已批改暴露的薄弱知识点"

    P = [PREAMBLE, r"\pagestyle{empty}" + "\n", r"\begin{document}" + "\n"]

    # ---- 第 1 页
    P.append(_logo_row(meta["course"], stamp, logo))
    P.append(_banner(f"{meta['clazz']} · {TITLE_BRIEF}", sub_line))

    P.append(_sec("一、上次作业与签到（具体情况）"))
    P.append(r"\noindent\includegraphics[width=0.90\linewidth]{brief_kpi.png}\par\vspace{3pt}" + "\n")
    types = _short_types((load(os.path.join(outdir, "questions.json"), {}).get(last_name, {}) or {}).get("types"))
    note = (r"{\footnotesize 上次\textbf{" + last_label + "}"
            + (f"（{esc(_date_only(lw.get('endTime')))} 截止" if lw.get("endTime") else "（")
            + f"，{lw.get('questionNum', 0)} 题" + (f"：{esc(types)}" if types else "") + "）"
            + f"，提交 \\textbf{{{sub}/{total}}}" + (f"；未交 \\textbf{{{unsub} 人}}，学习通后台可查名单" if unsub else "，全员已交")
            + "。上次签到未到：" + (r"\textbf{" + esc("、".join(absent)) + "}" if absent else "无") + "。}\n")
    P.append(note + r"\vspace{3pt}" + "\n")

    P.append(_sec("二、上次作业知识点吸收情况"))
    P.append(r"{\footnotesize 上次 " + last_label + r" 知识点（据真题）：\textbf{" +
             esc(K.get("last_module", "")) + "}。" +
             ("尚未批改、无分数衡量吸收度，下表为题目覆盖要点，供课前判断。" if not S.get("last_graded")
              else "已批改，下表为知识点与题目覆盖要点。") + r"}\par\vspace{2pt}" + "\n")
    kps = K.get("last_kps") or []
    if kps:
        P.append(r"{\footnotesize" + "\n" +
                 r"\begin{tabular}{p{0.22\linewidth}p{0.74\linewidth}}\toprule " + "\n" +
                 r"\textbf{知识点} & \textbf{题目覆盖要点} \\\midrule" + "\n")
        for kp in kps:
            P.append(esc(kp.get("name", "")) + " & " + esc(kp.get("detail", "")) + r" \\" + "\n")
        P.append(r"\bottomrule\end{tabular}\par}" + "\n")
    else:
        P.append(r"{\footnotesize\textcolor{weakred}{知识点映射待补齐（填写 out/<班级>/modules.json 的 last\_kps 后重跑）}}\par" + "\n")

    P.append(_sec("三、薄弱知识点与共性特征"))
    P.append(r"\noindent\includegraphics[width=0.90\linewidth]{brief_modules.png}\par\vspace{1pt}" + "\n")
    weak = K.get("weak_modules") or []
    weak_txt = ""
    if weak:
        lo, hi = min(w["avg"] for w in weak), max(w["avg"] for w in weak)
        worst = min(weak, key=lambda w: w["avg"])
        weak_txt = (r"{\footnotesize \textbf{共性特征：}" + esc("；".join(K.get("common_traits") or [])) +
                    f"。{len(weak)} 个薄弱模块均分 {lo:.1f}--{hi:.1f}，低于中位 {K.get('med', 0)}" +
                    r"；其中\textcolor{weakred}{\textbf{" + esc(worst["name"]) + "}}（" +
                    f"{worst['avg']:.1f}" + r"）最该补讲。}" + "\n")
    else:
        weak_txt = r"{\footnotesize 本次无明显低于薄弱线的知识模块。}" + "\n"
    P.append(weak_txt + r"\vspace{4pt}" + "\n")

    T = load(os.path.join(outdir, "tutorial.json"), None)
    use_t = bool(T and T.get("blocks"))
    P.append(_sec("四、课前十分钟复习计划（后附讲义，可直接照讲）"))
    if use_t:
        plan = [[b.get("min", "").replace("--", "–"), b.get("title", ""), b.get("goal", "")] for b in T["blocks"]]
        heads = ["时长(min)", "环节", "这一段的落点"]
    else:
        plan = K.get("review_plan") or []
        heads = ["时长(min)", "知识点", "讲法（务实）"]
    P.append(r"{\footnotesize\setlength{\tabcolsep}{3pt}" + "\n" +
             r"\begin{tabular}{@{}p{0.09\linewidth}p{0.20\linewidth}p{0.71\linewidth}@{}}\toprule " + "\n" +
             r"\textbf{" + heads[0] + r"} & \textbf{" + heads[1] + r"} & \textbf{" + heads[2] + r"} \\\midrule " + "\n")
    for row in plan:
        cells = [esc(str(c)) for c in (list(row) + ["", "", ""])[:3]]
        P.append(" & ".join(cells) + r" \\" + "\n")
    P.append(r"\bottomrule\end{tabular}\par}" + "\n")
    P.append(r"{\scriptsize\color{gray} " +
             ("逐句讲稿见第 3 页起的讲义：4 个加粗小标题对应上表 4 行，照念即可；"
              "时间紧就砍第一段讲评，Canny 四步与“锐化 vs 边缘检测”别砍。" if use_t else
              "优先讲薄弱模块；上次作业未批改时，待批改后按其真实失分点微调。") + r"}" + "\n")

    # ---- 第 2 页：风险名单
    P.append(r"\newpage" + "\n")
    P.append(_logo_row(meta["course"], stamp, logo))
    P.append(_banner(f"{meta['clazz']} · 风险学生名单（按风险从高到低）",
                     f"依据全部 {S['n_works']} 次作业 + {S['n_signs']} 次签到综合评定 "
                     f"\\quad|\\quad 累计提交率 {K.get('cum_submit_rate')}\\% "
                     f"\\quad|\\quad 累计签到率 {K.get('cum_sign_rate')}\\%"))
    risk = K.get("risk_list") or []
    P.append(r"{\footnotesize 共 \textbf{" + str(K.get("n_risk", 0)) + r"} 人需关注（全班 " +
             str(K.get("n_students", 0)) + r" 人），下列为风险最高的 " + str(len(risk)) +
             r" 人。风险分综合了低均分、漏交次数、缺勤次数与问题类型。}\par\vspace{4pt}" + "\n")
    P.append(r"\begin{tabular}{clccccp{0.34\linewidth}}\toprule " + "\n" +
             r"\textbf{序} & \textbf{姓名} & \textbf{均分} & \textbf{作业} & \textbf{签到} & \textbf{类型} & \textbf{诊断与处置} \\\midrule" + "\n")
    for i, s in enumerate(risk):
        typ = s.get("type", "")
        color = "weakred" if typ in ("态度型·重点", "综合型") else ("amber" if typ.startswith("态度型") or typ == "能力型" else "black")
        diag = s.get("diag") or ""
        short = diag[:26] + "…" if len(diag) > 26 else diag
        P.append(f"{i + 1} & {esc(s['name'])} & {s['avg']:.1f} & "
                 f"{s['submit']}/{s['complete']} & {s['sign']}/{s['sign_total']} & "
                 + r"\textcolor{" + color + "}{" + esc(typ) + r"} & " + esc(short) + r" \\" + "\n")
    P.append(r"\bottomrule\end{tabular}" + "\n")
    P.append(r"\vspace{6pt}\noindent{\color{headbg}\rule{0.95\linewidth}{0.6pt}}\par\vspace{2pt}" + "\n")
    P.append(r"{\footnotesize\textbf{处置原则（务实）：}\textcolor{weakred}{\textbf{态度型}}"
             r"（成绩不差、只是漏交/缺勤）——限期补交 + 点名即可，不必辅导知识；"
             r"\textcolor{amber}{\textbf{能力型/综合型}}（真薄弱）——课后集中做错题精讲。}\par\vspace{4pt}" + "\n")
    P.append(r"\noindent{\color{headbg}\rule{\linewidth}{0.8pt}}\par\vspace{2pt}" + "\n")
    P.append(r"{\footnotesize\color{gray} 全部学生分层画像、逐次作业/签到明细见详细版（detail.pdf）；"
             r"课后可直接照讲的十分钟复习讲义见后附页。}" + "\n")

    # ---- 第 3 页起：AI 生成的课前复习讲义（逐字稿，可照念）
    P.extend(_script_pages(T, meta, stamp))

    P.append(r"\end{document}" + "\n")

    path = os.path.join(outdir, "brief.tex")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(P))
    return path


# -------------------------------------------------------------------------- detail
def build_detail(outdir, meta):
    D = load(os.path.join(outdir, "fulldata.json"))
    A = load(os.path.join(outdir, "diag.json")) or load(os.path.join(outdir, "analysis.json"))
    K = load(os.path.join(outdir, "knowledge.json"))
    ana, S = A["analysis"], A["summary"]
    works = D["works"]
    med = A.get("med_avg", 0)
    logo = meta.get("logo")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    graded = sorted([w for w in works if score_of(w) > 0], key=lambda w: score_of(w))
    weak = graded[:3]
    attn = [a for a in ana if a.get("type") != "良好"]
    good = [a for a in ana if a.get("type") == "良好"]
    from collections import Counter
    tc = Counter(a.get("type") for a in ana)
    focus = [a for a in ana if a.get("type") == "态度型·重点"]
    ability = [a for a in ana if a.get("type") == "能力型"]

    P = [PREAMBLE]
    P.append(r"\pagestyle{fancy}\setlength{\headheight}{22pt}" + "\n")
    if logo:
        P.append(r"\fancyhf{}\fancyhead[L]{\raisebox{-6pt}{\includegraphics[height=0.52cm]{" + logo +
                 r"}}\hspace{9pt}\small " + esc(meta["clazz"]) + r" · " + TITLE_DETAIL + r"}" + "\n")
    else:
        P.append(r"\fancyhf{}\fancyhead[L]{\small " + esc(meta["clazz"]) + r" · " + TITLE_DETAIL + r"}" + "\n")
    P.append(r"\fancyhead[R]{\small 问题优先}\fancyfoot[C]{\thepage}" + "\n" + r"\begin{document}" + "\n")

    # 封面
    P.append(r"\thispagestyle{empty}" + "\n" + r"\begin{center}\vspace*{0.7cm}" + "\n")
    if logo:
        P.append(r"\includegraphics[width=0.62\linewidth]{" + logo + r"}\\[18pt]" + "\n")
    else:
        P.append(r"\vspace*{0.6cm}" + "\n")
    P.append(r"{\Huge\bfseries " + TITLE_DETAIL + r"}\\[6pt]" + "\n")
    P.append(r"{\LARGE " + esc(meta["course"]) + r" \quad|\quad " + esc(meta["clazz"]) + r"}\\[10pt]" + "\n")
    P.append(r"\color{gray}\rule{0.5\linewidth}{1pt}\\[8pt]" + "\n")
    P.append(r"{\large 生成时间：" + esc(stamp) + r"}\\[3pt]" + "\n")
    P.append(r"{\large " + str(len(ana)) + r" 名学生 $\cdot$ " + str(S["n_works"]) + r" 次作业 $\cdot$ "
             + str(S["n_signs"]) + r" 次签到}\\[3pt]" + "\n")
    P.append(r"\vspace{0.8cm}" + "\n")
    P.append(r"{\color{weakred}\bfseries 阅读指引：}问题学生与薄弱知识点排在前面，"
             r"\textcolor{weakred}{红色}为需重点干预项。\\[4pt]" + "\n")
    P.append(r"{\small 本版含全部历史累计与逐次明细；另有 2 页速览版（brief.pdf）课前只看“上一次”。}" + "\n")
    P.append(r"\vfill" + "\n")
    P.append(r"{\color{gray}\footnotesize AI教学闭环系统生成 $\cdot$ 数据来自学习通}" + "\n")
    P.append(r"\end{center}\newpage" + "\n")

    # 一、总览与行动清单
    P.append(_sec("一、总览与行动清单"))
    P.append(r"\begin{notebox}{整体研判}" + "\n")
    P.append(r"累计作业提交率 \textbf{" + str(S["cum_submit_rate"]) + r"\%}、均分中位 \textbf{" +
             str(med) + r"}；累计签到率 \textbf{" + str(S["cum_sign_rate"]) + r"\%}，上次签到 \textbf{" +
             str(S["last_sign_rate"]) + r"\%}。" + "\n")
    P.append(r"全班 \textbf{" + str(len(attn)) + r"} 人需不同程度关注，" + str(len(good)) +
             r" 人状态良好。按问题性质分为：态度型重点 \textcolor{weakred}{\textbf{" +
             str(tc.get("态度型·重点", 0)) + r" 人}}、综合型 \textcolor{weakred}{\textbf{" +
             str(tc.get("综合型", 0)) + r" 人}}、能力型 \textbf{" + str(tc.get("能力型", 0)) +
             r" 人}、态度型漏交 \textbf{" + str(tc.get("态度型·漏交", 0)) + r" 人}。" + "\n")
    P.append(r"\end{notebox}" + "\n")

    P.append(r"\paragraph{课前最该做的 3 件事（务实版）}" + "\n" + r"\begin{enumerate}\itemsep 3pt" + "\n")
    if focus:
        names = "、".join(esc(a["name"]) for a in focus[:4])
        P.append(r"\item \textcolor{weakred}{\textbf{点名 " + str(len(focus)) + r" 名态度型重点学生}}："
                 + names + r"——他们成绩不差，纯粹是没交作业/缺勤，\textbf{只需限期补交、无需辅导知识}，投入产出最高；" + "\n")
    else:
        P.append(r"\item \textbf{点名前排学生}：把漏交与缺勤名单过一遍，限期补交即可；" + "\n")
    if ability:
        sample = "、".join(f"{esc(a['name'])} {float(a['avg']):.1f}" for a in ability[:2])
        P.append(r"\item \textbf{给 " + str(len(ability)) + r" 名能力型学生安排针对性辅导}：全勤全交但均分低（"
                 + sample + r"），是真薄弱，重点是重做低分错题（见第三节名单）；" + "\n")
    else:
        P.append(r"\item \textbf{对均分偏低学生做错题精讲}：全勤全交却分低才是真薄弱（见第三节名单）；" + "\n")
    if weak:
        P.append(r"\item \textbf{课上花 10 分钟补讲薄弱知识点}：集中在 \textcolor{weakred}{\textbf{" +
                 esc("、".join(w["workName"] for w in weak[:2])) + r"}} 反映的知识点（见第二节）。" + "\n")
    P.append(r"\end{enumerate}" + "\n")

    # 二、薄弱知识点
    P.append(_sec("二、薄弱知识点与补讲建议"))
    P.append(r"依据已批改作业均分排序，下列作业反映的知识点掌握较弱（\textcolor{weakred}{红色}为最需补讲项）："
             + "\n\n")
    P.append(r"\begin{tabular}{clccp{0.42\linewidth}}\toprule " + "\n" +
             r"排序 & 作业（知识单元） & 均分 & 提交率 & 务实补讲建议 \\\midrule" + "\n")
    mod_of = {m["work"]: m["name"] for m in K.get("modules", [])}
    advice_map = (load(os.path.join(outdir, "modules.json"), {}) or {}).get("module_advice") or {}
    for i, w in enumerate(weak):
        rate = w["workSubmit"] / max(w["totalPublish"], 1) * 100
        tag = (r"\textcolor{weakred}{\textbf{" + esc(w["workName"]) + r"}}") if i < 2 else esc(w["workName"])
        mod = mod_of.get(w["workName"], w["workName"])
        sug = advice_map.get(mod)
        if not sug:
            sug = ["均分最低，建议课上重点重讲典型例题，拆解解题思路，讲透 1--2 道即可",
                   "题量大、失分集中，建议挑高频错题讲评，不宜逐题讲",
                   "均分偏低，建议课后安排对应练习，课上简要提示要点"][min(i, 2)]
        P.append(f"{i + 1} & {tag} & {score_of(w):.2f} & {rate:.0f}\\% & {esc(sug)} \\\\" + "\n")
    P.append(r"\bottomrule\end{tabular}" + "\n")

    P.append(r"\vspace{10pt}\begin{notebox}{为什么这样建议（务实说明）}" + "\n" + r"\begin{itemize}\itemsep 3pt" + "\n")
    if focus:
        P.append(r"\item \textbf{先抓态度型学生}：" + "、".join(esc(a["name"]) for a in focus[:4]) +
                 r" 成绩并不差，问题在漏交与缺勤——\textbf{一条补交通知 + 一次点名}即可解决，无需投入辅导时间；" + "\n")
    if ability:
        P.append(r"\item \textbf{能力型单独辅导}：" + str(len(ability)) + r" 名全勤全交但均分偏低的学生，才是真正需要讲题的对象，建议课后集中 20 分钟做错题精讲；" + "\n")
    if weak:
        P.append(r"\item \textbf{课上只讲薄弱点}：" + esc("、".join(w["workName"] for w in weak[:2])) +
                 r" 均分明显低于其他，说明对应知识点是共性短板，用 10 分钟讲透 1--2 道典型题，比逐题讲评更有效。" + "\n")
    P.append(r"\end{itemize}\end{notebox}" + "\n")

    # 三、学生分层名单
    P.append(r"\newpage" + "\n" + _sec("三、学生分层名单与建议"))
    order = ["态度型·重点", "综合型", "能力型", "态度型·漏交", "态度型·出勤", "良好"]
    titles = {"态度型·重点": "A. 态度型·重点（限期整改，无需辅导知识）",
              "综合型": "B. 综合型（态度+基础双管齐下）",
              "能力型": "C. 能力型（全勤全交但基础薄弱，需辅导）",
              "态度型·漏交": "D. 态度型·漏交（提醒补交即可）",
              "态度型·出勤": "E. 态度型·出勤（核实原因）",
              "良好": "F. 状态良好（正向激励对象）"}
    for typ in order:
        grp = [a for a in ana if a.get("type") == typ]
        if not grp:
            continue
        color = "weakred" if typ in ("态度型·重点", "综合型") else ("amber" if typ != "良好" else "black")
        if typ == "良好":
            # 人数最多的"良好"组用紧凑名单，不占整页表格
            P.append(r"\par\noindent\begin{minipage}{\linewidth}\vspace{2pt}\noindent{\large\bfseries\textcolor{" + color + "}{" +
                     esc(titles[typ]) + r"}}\par\vspace{2pt}" + "\n")
            P.append(r"{\footnotesize\color{darkgray} " +
                     "、".join(f"{esc(a['name'])}({float(a['avg']):.1f})" for a in grp) +
                     r"}\par\end{minipage}\par" + "\n")
            continue
        P.append(r"\par\noindent\begin{minipage}{\linewidth}\vspace{2pt}\noindent{\large\bfseries\textcolor{" + color + "}{" +
                 esc(titles[typ]) + r"}}\par\vspace{2pt}" + "\n")
        P.append(r"{\footnotesize\begin{tabular}{@{}lcccc p{0.20\linewidth} p{0.38\linewidth}@{}}\toprule " + "\n" +
                 r"姓名 & 作业 & 均分 & 签到 & 诊断 & 建议（务实） \\\midrule" + "\n")
        for a in grp:
            adv = "；".join(a.get("advice") or [])
            P.append(esc(a["name"]) + f" & {a['submit']}/{a['complete']} & {float(a['avg']):.1f} & "
                     f"{a['sign']}/{a['sign_total']} & " + esc(a.get("diag", "")) + " & " + esc(adv) + r" \\" + "\n")
        P.append(r"\bottomrule\end{tabular}}\end{minipage}\par" + "\n")

    # 四、历史全量数据
    P.append(_sec("四、历史全量数据（累计与逐次明细）"))
    P.append("本节汇总 \\textbf{%d} 次作业、\\textbf{%d} 次签到的完整历史，供课后深入查阅；"
             "课前速览只看“上一次”，不在此处展开。\n\n" % (S["n_works"], S["n_signs"]))
    P.append(_sub("累计概览"))
    P.append(r"\begin{tabular}{cccc}\toprule " + "\n" +
             r"累计作业提交率 & 累计均分 & 累计签到率 & 上次签到率 \\\midrule " + "\n" +
             str(S["cum_submit_rate"]) + r"\% & " + str(S["cum_avg"]) + r" & " +
             str(S["cum_sign_rate"]) + r"\% & " + str(S["last_sign_rate"]) + r"\% \\" + "\n" +
             r"\bottomrule\end{tabular}" + "\n\n")

    P.append(_sub(f"{len(works)} 次作业逐次明细"))
    P.append(r"\begin{tabular}{lcccp{0.34\linewidth}}\toprule " + "\n" +
             r"作业 & 提交 & 提交率 & 均分 & 说明 \\\midrule" + "\n")
    for w in works:
        rate = w["workSubmit"] / max(w["totalPublish"], 1) * 100
        sc = score_of(w)
        if sc > 0:
            sc_txt = f"{sc:.2f}"
            note = r"\textcolor{weakred}{均分偏低}" if sc < 83 else ""
        else:
            sc_txt = "未批改"
            note = r"\textcolor{weakred}{均分未出}"
        P.append(esc(w["workName"]) + f" & {w['workSubmit']}/{w['totalPublish']} & {rate:.1f}\\% & "
                 + sc_txt + " & " + note + r" \\" + "\n")
    P.append(r"\bottomrule\end{tabular}" + "\n\n")

    P.append(r"\filbreak" + "\n" + _sub(f"{S['n_signs']} 次签到累计"))
    low = sorted([a for a in ana if a["sign"] < S["n_signs"]], key=lambda x: x["sign"])
    P.append(r"累计签到率 \textbf{" + str(S["cum_sign_rate"]) + r"\%}。全勤（" +
             str(S["n_signs"]) + "/" + str(S["n_signs"]) + r"）" + str(len(ana) - len(low)) +
             " 人；有缺勤记录 " + str(len(low)) + " 人。" + "\n\n")
    if low:
        # 用紧凑名单代替表格：人数不多，一页内更省空间，也更易读
        P.append(r"{\footnotesize\textbf{缺勤名单（按缺勤次数）：}" +
                 "、".join(f"{esc(a['name'])} {a['sign']}/{a['sign_total']}" for a in low) +
                 r"。其中 2 次以上缺勤：" +
                 "、".join(f"{esc(a['name'])}" for a in low if a["sign"] <= S["n_signs"] - 2) +
                 r"，需直接核实原因。}\par" + "\n")
    else:
        P.append(r"无缺勤记录。" + "\n")
    P.append(r"\end{document}" + "\n")

    path = os.path.join(outdir, "detail.tex")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(P))
    return path


def run(course, clazz, outdir, **kw):
    meta = {"course": course, "clazz": clazz, "logo": kw.get("logo")}
    b = build_brief(outdir, meta)
    d = build_detail(outdir, meta)
    print("[tex] %s / %s" % (os.path.basename(b), os.path.basename(d)))
    return b, d
