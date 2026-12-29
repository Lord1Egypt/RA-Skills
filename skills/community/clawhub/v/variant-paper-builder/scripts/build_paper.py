# -*- coding: utf-8 -*-
"""
build_paper.py —— 变式试卷生成器（通用版）
用法: python build_paper.py <工作目录> [题库文件名] [配置文件名]   （默认 questions.json / config.json）
题库字段: no/source/qtype/stem[]/answer[]/solution[]/kaodian
  可选: part（"真题"/"变式"，用于出处行标注）、change_note（变式说明——说明改变了什么、考查什么，
        存在时解析卷输出【变式说明】）、purpose（出题目的——设计意图/训练能力/考查考点详解，
        存在时解析卷输出【出题目的】）、variant（旧版变式对照，存在时输出【变式对照】）
  可选: images=[{file, width_cm, after_line}, ...] —— 题目配图（file 相对工作目录；after_line=在题干
        第 N 行之后插图，缺省插在题干末尾。原卷与解析卷均渲染）
配置字段: {out_dir, yuan_name, jie_name, title:[...], sub_yuan, sub_jie, meta,
           ref_line, usage_yuan, usage_jie, year_groups:[[标题,索引行,[题号...]],...],
           answer_table:{title, headers, err_hint} 或 null}
  可选: kd_note_in_yuan=true —— 原卷中每道变式题题干之后输出"考点说明：<kaodian>"（供练习时
        明确考查点；真题部分不加，保持原题原貌）
产出: 原卷 docx + 解析卷 docx（并回写统计信息到 build_report.txt）
"""
import json, os, sys
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn


def set_cn(run, size=10.5, bold=False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def add_para(doc, text, size=10.5, bold=False, center=False, space_after=4):
    p = doc.add_paragraph()
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    set_cn(run, size, bold)
    p.paragraph_format.space_after = Pt(space_after)
    return p


def add_images(doc, q, base, lines_done):
    """按 after_line 在题干行间插图；返回是否全部渲染成功"""
    for img in q.get("images", []):
        fp = img["file"] if os.path.isabs(img["file"]) else os.path.join(base, img["file"])
        if not os.path.exists(fp):
            raise FileNotFoundError(f"第{q['no']}题配图缺失: {fp}")
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(fp, width=Cm(img.get("width_cm", 9)))
        p.paragraph_format.space_after = Pt(3)


def stem_with_images(doc, q, base):
    """输出题干行，并在 after_line 指定行后插入配图（缺省题干末尾）"""
    imgs = {it.get("after_line", len(q["stem"])): it for it in q.get("images", [])}
    for i, line in enumerate(q["stem"], start=1):
        add_para(doc, line, 10.5, space_after=2)
        if i in imgs:
            add_images(doc, q, base, i)


def q_header(q):
    part = q.get("part")
    src = q["source"]
    if part and not src.startswith(part):
        src = f"{part} · {src}"
    return f"第 {q['no']} 题　（{src} · {q['qtype']}）"


def build_yuan(cfg, Q, path, base):
    doc = Document()
    for t, size, bold in cfg["title"]:
        add_para(doc, t, size, bold, center=True, space_after=2)
    add_para(doc, cfg["sub_yuan"], 12, True, center=True, space_after=2)
    add_para(doc, cfg["meta"], 10.5, center=True, space_after=2)
    add_para(doc, cfg["ref_line"], 9, center=True, space_after=8)
    add_para(doc, cfg["usage_yuan"], 9.5)
    add_para(doc, "一、试题", 12, True, space_after=6)
    kd_note = cfg.get("kd_note_in_yuan", False)
    for year_title, idx_line, nums in cfg["year_groups"]:
        add_para(doc, year_title, 11, True, space_after=2)
        if idx_line:
            add_para(doc, idx_line, 9.5, space_after=4)
        for n in nums:
            q = Q[n - 1]
            add_para(doc, q_header(q), 10.5, True, space_after=2)
            stem_with_images(doc, q, base)
            if kd_note and q.get("part") == "变式" and q.get("kaodian"):
                add_para(doc, "考点说明：" + q["kaodian"], 9, space_after=2)
            add_para(doc, "", 6, space_after=2)
    at = cfg.get("answer_table")
    if at:
        add_para(doc, at["title"], 12, True, space_after=4)
        table = doc.add_table(rows=len(Q) + 1, cols=len(at["headers"]))
        table.style = "Table Grid"
        for j, h in enumerate(at["headers"]):
            run = table.rows[0].cells[j].paragraphs[0].add_run(h)
            set_cn(run, 9.5, True)
        for i, q in enumerate(Q, start=1):
            cells = table.rows[i].cells
            vals = [str(q["no"]), q["source"], q["qtype"], "", ""]
            for j, v in enumerate(vals[: len(at["headers"])]):
                run = cells[j].paragraphs[0].add_run(v)
                set_cn(run, 9)
        if at.get("err_hint"):
            add_para(doc, at["err_hint"], 9, space_after=0)
    doc.save(path)


def build_jie(cfg, Q, path, base):
    doc = Document()
    for t, size, bold in cfg["title"]:
        add_para(doc, t, size, bold, center=True, space_after=2)
    add_para(doc, cfg["sub_jie"], 12, True, center=True, space_after=2)
    add_para(doc, cfg.get("jie_meta", "原卷配套 · 逐空详解与变式对照"), 10.5, center=True, space_after=2)
    add_para(doc, cfg["ref_line"], 9, center=True, space_after=8)
    add_para(doc, cfg["usage_jie"], 9.5)
    add_para(doc, "一、试题详解", 12, True, space_after=6)
    for year_title, _idx, nums in cfg["year_groups"]:
        add_para(doc, year_title, 11, True, space_after=2)
        for n in nums:
            q = Q[n - 1]
            add_para(doc, q_header(q), 10.5, True, space_after=2)
            for line in q["stem"]:
                add_para(doc, line, 9.5, space_after=1)
            if q.get("images"):
                add_images(doc, q, base, len(q["stem"]))
            add_para(doc, "【答案】" + "；".join(q["answer"]), 10.5, True, space_after=2)
            add_para(doc, "【解析】", 10.5, True, space_after=1)
            for line in q["solution"]:
                add_para(doc, line, 10.5, space_after=1)
            if q.get("change_note"):
                add_para(doc, "【变式说明】" + q["change_note"], 9.5, space_after=2)
            elif q.get("variant"):
                add_para(doc, "【变式对照】" + q["variant"], 9.5, space_after=2)
            if q.get("purpose"):
                add_para(doc, "【出题目的】" + q["purpose"], 9.5, space_after=2)
            add_para(doc, "【考点】" + q["kaodian"], 9.5, space_after=6)
    doc.save(path)


def main():
    base = sys.argv[1]
    qfile = sys.argv[2] if len(sys.argv) > 2 else "questions.json"
    cfile = sys.argv[3] if len(sys.argv) > 3 else "config.json"
    with open(os.path.join(base, qfile), encoding="utf-8") as f:
        Q = json.load(f)
    with open(os.path.join(base, cfile), encoding="utf-8") as f:
        cfg = json.load(f)
    os.makedirs(cfg["out_dir"], exist_ok=True)
    yuan = os.path.join(cfg["out_dir"], cfg["yuan_name"])
    jie = os.path.join(cfg["out_dir"], cfg["jie_name"])
    build_yuan(cfg, Q, yuan, base)
    build_jie(cfg, Q, jie, base)
    blanks = sum(sum(line.count("______") for line in q["stem"]) for q in Q)
    report = [f"OK 原卷: {yuan}", f"OK 解析卷: {jie}", f"题目数: {len(Q)}  挖空总数: {blanks}"]
    with open(os.path.join(base, "build_report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(report))
    print("\n".join(report))


if __name__ == "__main__":
    main()
