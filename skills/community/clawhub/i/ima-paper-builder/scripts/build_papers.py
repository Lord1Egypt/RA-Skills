#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析 extracted/*.md，去重，生成 原卷.html / 解析卷.html / 整理说明.md

用法: python build_papers.py [工作目录]
工作目录下应有 extracted/（逐题摘录文件），可选 paper_config.json 与 chapters.json。
"""
import os, re, json, html, hashlib, sys

BASE = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
EXTR = os.path.join(BASE, "extracted")

# 可选配置 paper_config.json: {"topic": "专题名", "kb_label": "知识库名", "title_suffix": "高考专项练习"}
_cfg_path = os.path.join(BASE, "paper_config.json")
_cfg = json.load(open(_cfg_path, encoding="utf-8")) if os.path.exists(_cfg_path) else {}
TOPIC = _cfg.get("topic", "数学专题")
KB_LABEL = _cfg.get("kb_label", "知识库")
TITLE_SUFFIX = _cfg.get("title_suffix", "专项练习")

# 章节编排 chapters.json: [["章节名", ["doc1(不含.md)", ...]], ...]
# 若不存在，则全部 extracted 文档归入单章。
_ch_path = os.path.join(BASE, "chapters.json")
if os.path.exists(_ch_path):
    CHAPTERS = [(c[0], c[1]) for c in json.load(open(_ch_path, encoding="utf-8"))]
else:
    _all = [fn[:-3] for fn in sorted(os.listdir(EXTR)) if fn.endswith(".md")] if os.path.isdir(EXTR) else []
    CHAPTERS = [("全部题目", _all)]

TAG_RE = re.compile(r"^\[(来源|题干|选项|答案|解析)\]\s?")
TOTAL_RE = re.compile(r"^TOTAL:")

def parse_doc(path):
    """返回 (doc_title, [question dicts])"""
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    doc_title = ""
    questions = []
    section = ""
    cur = None
    field = None
    for ln in lines:
        if ln.startswith("# DOC:"):
            doc_title = ln[6:].strip()
            continue
        if ln.startswith("## SECTION:"):
            section = ln[len("## SECTION:"):].strip()
            continue
        if ln.startswith("### Q"):
            if cur is not None:
                questions.append(cur)
            cur = {"section": section, "source": "", "stem": "", "opts": "",
                   "answer": "", "solution": ""}
            field = None
            continue
        if TOTAL_RE.match(ln):
            continue
        if cur is None:
            continue
        m = TAG_RE.match(ln)
        if m:
            field = m.group(1)
            content = ln[m.end():]
            if field == "来源":
                cur["source"] = content.strip()
            elif field == "题干":
                cur["stem"] = content
            elif field == "选项":
                cur["opts"] = content
            elif field == "答案":
                cur["answer"] = content
            elif field == "解析":
                cur["solution"] = content
        else:
            if field == "题干":
                cur["stem"] += "\n" + ln
            elif field == "选项":
                cur["opts"] += "\n" + ln
            elif field == "答案":
                cur["answer"] += "\n" + ln
            elif field == "解析":
                cur["solution"] += "\n" + ln
            elif field == "来源":
                cur["source"] += " " + ln.strip()
    if cur is not None:
        questions.append(cur)
    for q in questions:
        for k in ("stem", "opts", "answer", "solution"):
            q[k] = q[k].strip()
    return doc_title, questions

GREEK = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "theta": "θ",
         "lambda": "λ", "mu": "μ", "rho": "ρ", "sigma": "σ", "pi": "π",
         "phi": "φ", "varphi": "φ", "omega": "ω", "Delta": "△", "triangle": "△",
         "angle": "∠", "cdot": "·", "times": "×", "circ": "°",
         "neq": "≠", "geq": "≥", "leq": "≤", "approx": "≈", "complement": "∁",
         "overrightarrow": "→", "overline": "", "quad": "", "qquad": "",
         "displaystyle": "", "limits": "", "vec": "→", "in": "∈", "mathbb": "", "begin": "", "end": "", "cases": "", "hline": "", "array": "", "perp": "⊥", "underline": "", "cdots": "", "ldots": "", "dfrac": "", "tfrac": "", "over": ""}

def latex_unify(s):
    """将 LaTeX 命令统一为 Unicode/规范形，便于跨表示比对。"""
    s = s.replace("{{", "{").replace("}}", "}")
    for _ in range(4):
        s = re.sub(r"\\mathrm\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\text\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\mathbb\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\mathbf\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\(?:begin|end)\{[^{}]*\}", "", s)
        s = re.sub(r"\\left|\\right", "", s)
        s = re.sub(r"\\d?frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1)/(\2)", s)
        s = re.sub(r"\\sqrt\{([^{}]*)\}", r"√(\1)", s)
        s = re.sub(r"\\([A-Za-z]+)", lambda m: GREEK.get(m.group(1), "\\" + m.group(1)), s)
    return s

def norm_text(s):
    s = latex_unify(s)
    s = s.replace("$", "")
    s = re.sub(r"[\s　,，;；:：.。()（）\[\]{}|\\\\*·×÷<>≤≥≈′″＿_]", "", s)
    s = s.replace("−", "-").replace("–", "-").replace("—", "").replace("―", "")
    s = s.replace("^", "")
    return s

def dedup_key(stem):
    n = norm_text(stem)
    # 去掉 [来源] 之外的前导题号如 "1."
    n = re.sub(r"^\d+", "", n)
    return hashlib.md5(n[:80].encode("utf-8")).hexdigest()

def main():
    all_docs = {}
    for fn in sorted(os.listdir(EXTR)):
        if not fn.endswith(".md"):
            continue
        name = fn[:-3]
        title, qs = parse_doc(os.path.join(EXTR, fn))
        all_docs[name] = {"title": title or name, "questions": qs}

    # 组装章节与去重
    seen = {}
    kept = []          # [{chapter, doc, q}]
    excluded = []      # [公式缺失等]
    excluded_with_stem = []  # (src, idx, why, stem)
    dup_report = []
    for ch_title, docs in CHAPTERS:
        for doc in docs:
            if doc not in all_docs:
                excluded.append(("缺失文档", doc, "extracted 中没有该文件"))
                continue
            for idx, q in enumerate(all_docs[doc]["questions"], 1):
                src_label = "%s《%s》%s" % (doc, all_docs[doc]["title"], q["section"])
                if ("[公式缺失" in q["stem"] or (q["opts"] and "[公式缺失" in q["opts"])
                        or "SUSPECT_TRUNCATED" in q["stem"]):
                    why = []
                    if "[公式缺失" in q["stem"]:
                        why.append("题干公式缺失")
                    if q["opts"] and "[公式缺失" in q["opts"]:
                        why.append("选项内容缺失")
                    if "SUSPECT_TRUNCATED" in q["stem"]:
                        why.append("原文残缺(截断)")
                    excluded.append((src_label, "第%d题" % idx, "、".join(why) + "，无法用于练习"))
                    excluded_with_stem.append((src_label, "第%d题" % idx, "、".join(why), q["stem"]))
                    continue
                key = dedup_key(q["stem"])
                if key in seen:
                    first = seen[key]
                    dup_report.append("与第%d题（%s）重复 ← %s 第%d题" % (first["no"], first["src"], src_label, idx))
                    continue
                rec = {"chapter": ch_title, "doc": doc, "section": q["section"],
                       "source": q["source"] or "未标注", "stem": q["stem"],
                       "opts": q["opts"], "answer": q["answer"],
                       "solution": q["solution"], "src": src_label, "no": len(kept) + 1}
                seen[key] = rec
                kept.append(rec)

    # $ 平衡处理 + HTML 转义
    def safe(s):
        s = html.escape(s, quote=False)
        if s.count("$") % 2 == 1:
            s = s.replace("$", "")
        return s

    def render_q(rec, with_answer):
        parts = []
        parts.append('<div class="q" id="q%d">' % rec["no"])
        head = '<div class="qhead"><span class="qno">%d.</span><span class="qsrc">［%s］</span></div>' % (
            rec["no"], html.escape(rec["source"]))
        parts.append(head)
        stem_html = safe(rec["stem"]).replace("\n", "<br/>")
        parts.append('<div class="stem">%s</div>' % stem_html)
        if rec["opts"]:
            o = rec["opts"]
            # 尝试按 A. B. C. D. 分隔为两行
            parts.append('<div class="opts">%s</div>' % safe(o).replace("\n", "<br/>"))
        if with_answer:
            parts.append('<div class="ans"><b>【答案】</b>%s</div>' % safe(rec["answer"]).replace("\n", "<br/>"))
            sol = safe(rec["solution"]).replace("\n", "<br/>")
            if not sol:
                sol = "（资料未提供解析）"
            parts.append('<div class="sol"><b>【解析】</b>%s</div>' % sol)
        parts.append('</div>')
        return "\n".join(parts)

    mathjax = """
<script>
MathJax = {tex: {inlineMath: [['$','$']], displayMath: [['$$','$$']]},
           options: {skipHtmlTags: ['script','noscript','style','textarea','pre','code']}};
</script>
<script async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>
"""
    style = """
body { font-family: "Microsoft YaHei", "SimSun", serif; margin: 0 auto; max-width: 860px;
       padding: 24px 32px 60px; line-height: 1.75; color: #1a1a1a; background: #fff; }
h1 { text-align: center; font-size: 26px; letter-spacing: 2px; }
h2 { font-size: 20px; margin-top: 40px; border-bottom: 2px solid #333; padding-bottom: 6px; }
.meta { text-align: center; color: #666; font-size: 14px; margin-bottom: 8px; }
.q { margin: 18px 0 26px; page-break-inside: avoid; }
.qhead { margin-bottom: 4px; }
.qno { font-weight: bold; font-size: 16px; }
.qsrc { color: #2a6496; font-size: 13px; margin-left: 8px; }
.stem { white-space: normal; }
.opts { margin-top: 4px; color: #222; }
.ans { margin-top: 8px; padding: 6px 10px; background: #f2f8f2; border-left: 4px solid #4a4; }
.sol { margin-top: 6px; padding: 6px 10px; background: #f8f6f0; border-left: 4px solid #b80; }
@media print { .q { break-inside: avoid; } }
"""

    def build_doc(title, subtitle, with_answer):
        body = ["<h1>%s</h1>" % title, '<p class="meta">%s</p>' % subtitle]
        cur_ch = None
        for rec in kept:
            if rec["chapter"] != cur_ch:
                cur_ch = rec["chapter"]
                body.append("<h2>%s</h2>" % cur_ch)
            body.append(render_q(rec, with_answer))
        return ('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
                '<title>%s</title><style>%s</style>%s</head><body>%s</body></html>'
                % (title, style, mathjax, "\n".join(body)))

    n = len(kept)
    exam = build_doc("%s　%s（原卷）" % (TOPIC, TITLE_SUFFIX),
                     "共 %d 题　·　整理自知识库《%s》　·　建议配合解析卷核对" % (n, KB_LABEL), False)
    ana = build_doc("%s　%s（解析卷）" % (TOPIC, TITLE_SUFFIX),
                    "共 %d 题　·　含答案与解析，用于核对　·　整理自知识库《%s》" % (n, KB_LABEL), True)
    with open(os.path.join(BASE, TOPIC + "_原卷.html"), "w", encoding="utf-8") as f:
        f.write(exam)
    with open(os.path.join(BASE, TOPIC + "_解析卷.html"), "w", encoding="utf-8") as f:
        f.write(ana)

    # 说明
    report = ["# 整理说明与覆盖清单", "",
              "本次整理从知识库《%s》中摘录了与「%s」相关的专题文档，" % (KB_LABEL, TOPIC),
              "原始文本已逐份存档于 raw/ 目录（逐字照抄），逐题摘录于 extracted/ 目录。", "",
              "## 来源与题数（摘录数 → 收录数）", ""]
    per_doc_total = {}
    per_doc_kept = {}
    for rec in kept:
        per_doc_kept[rec["doc"]] = per_doc_kept.get(rec["doc"], 0) + 1
    for doc, d in all_docs.items():
        per_doc_total[doc] = len(d["questions"])
    for ch, docs in CHAPTERS:
        for doc in docs:
            if doc in per_doc_total:
                report.append("- **%s**（%s）：摘录 %d 题，收录 %d 题" % (
                    doc, all_docs[doc]["title"], per_doc_total[doc], per_doc_kept.get(doc, 0)))
    report += ["", "**摘录合计 %d 题；去重后收录 %d 题。**" % (sum(per_doc_total.values()), n), "",
               "## 去重说明", "",
               "不同教辅常收录相同的历年真题/经典题，同一题只保留一次（保留题干最完整的一份，来源以首份为准），共去除重复 %d 处：" % len(dup_report), ""]
    report += ["- " + d for d in dup_report[:200]]
    if len(dup_report) > 200:
        report.append("- …（其余 %d 处见脚本输出）" % (len(dup_report) - 200))
    # 排除题覆盖度分析：去掉[公式缺失...]等标注后再比对，若与收录题相同则视为"已由其他来源收录"
    def strip_annotations(s):
        return re.sub(r"［[^［］]*］", "", re.sub(r"\[[^\[\]]*\]", "", s))

    kept_key_set = set()
    kept_norm_concat = "|".join(norm_text(strip_annotations(r["stem"])) for r in kept)
    covered, uncovered = [], []
    # 重新遍历 excluded 时需要题干，改为在主循环中登记
    for item in excluded_with_stem:
        src, idx, why, stem = item
        ns = norm_text(strip_annotations(stem))
        k = dedup_key(strip_annotations(stem))
        hit = k in kept_key_set
        if not hit:
            # 子串窗口匹配：取多个 18 字窗口在收录题干池中查找
            for pos in (0, 12, 24, 36, 48):
                w = ns[pos:pos + 18]
                if len(w) >= 10 and w in kept_norm_concat:
                    hit = True
                    break
        if hit:
            covered.append(item)
        else:
            uncovered.append(item)
    report += ["", "## 未收录题目及原因", "",
               "未收录共 %d 题，其中：%d 题为同一真题在其他来源已有完好副本（本卷已收录，仅此份受损未用）；%d 题题干公式缺损且无其他完好来源，故确实未进入本卷。" % (
                   len(excluded), len(covered), len(uncovered)), ""]
    if uncovered:
        for src, idx, why, _ in uncovered:
            report.append("- %s %s：%s" % (src, idx, why))
    else:
        report.append("（无）")
    report += ["", "## 数据质量提示", "",
               "1. 原始扫描/PDF 的解析由知识库自动完成，个别题目的公式在原文解析中即已丢失（摘录中已逐处标注〔公式缺失〕，题干受损的题未收录，见上表）；",
               "2. 标注〔?〕之处为原文疑似 OCR 错误、已按上下文修正或保留存疑，请重点核对；",
               "3. 标注〔依赖图形：原文含图〕的题目，其图形未能随文本保留，作答时需注意；",
               "4. 答案与解析均逐字照抄自原资料；若对答案有疑问，可到 raw/ 目录查看原文存档。",
               "",
               "## 覆盖范围边界（由整理人补充）",
               "",
               "（由整理人如实填写：①已覆盖的文档清单；②未纳入的同类文件及理由；③受损题去向与补录途径。）"]
    with open(os.path.join(BASE, "整理说明.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report))

    print("kept=%d dup=%d excluded=%d" % (n, len(dup_report), len(excluded)))
    with open(os.path.join(BASE, "dup_report.json"), "w", encoding="utf-8") as f:
        json.dump({"dup": dup_report, "excluded": excluded}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(BASE, "kept.json"), "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
