#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 kept.json 生成 Word 版试卷：先出 markdown，再用 pypandoc 转 docx（公式转 Word 原生 OMML）。

用法: python gen_word.py [工作目录]
依赖 pypandoc-binary（若 import 失败，脚本会尝试 BASE/tools/pypandoc，仍失败则打印安装命令）。
"""
import json, os, re, sys

BASE = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()

_cfg_path = os.path.join(BASE, "paper_config.json")
_cfg = json.load(open(_cfg_path, encoding="utf-8")) if os.path.exists(_cfg_path) else {}
TOPIC = _cfg.get("topic", "数学专题")
KB_LABEL = _cfg.get("kb_label", "知识库")
TITLE_SUFFIX = _cfg.get("title_suffix", "专项练习")

kept = json.load(open(os.path.join(BASE, "kept.json"), encoding="utf-8"))

def md_escape(s):
    """转义 markdown 结构字符（不动 $...$ 内部的 LaTeX）。"""
    parts = re.split(r"(\$[^$]*\$)", s)
    out = []
    for i, p in enumerate(parts):
        if i % 2 == 1:  # 数学段
            out.append(p)
        else:
            p = p.replace("\\", "\\\\")
            p = re.sub(r"^(\s*)([#>|+-])", r"\1\\\2", p)
            p = re.sub(r"^(\s*)(\d+)\.", r"\1\2\\.", p)
            for ch in "*_~`":
                p = p.replace(ch, "\\" + ch)
            p = p.replace("|", "\\|")
            p = p.replace("[", "\\[").replace("]", "\\]")
            p = re.sub(r"\\\[|\\\]", "", p)  # 恢复被双重转义的括号
            p = p.replace("\\\\", "\\")      # 数学段以外的反斜杠还原（LaTeX 命令多在数学段内）
            out.append(p)
    return "".join(out)

def bal(s):
    return s if s.count("$") % 2 == 0 else s.replace("$", "")

def build(with_answer):
    lines = []
    n = len(kept)
    title = "%s　%s（%s）" % (TOPIC, TITLE_SUFFIX, "解析卷" if with_answer else "原卷")
    lines.append("# %s" % title)
    lines.append("")
    lines.append("**共 %d 题　·　整理自知识库《%s》**" % (n, KB_LABEL))
    lines.append("")
    cur_ch = None
    for rec in kept:
        if rec["chapter"] != cur_ch:
            cur_ch = rec["chapter"]
            lines.append("## %s" % cur_ch)
            lines.append("")
        lines.append("**%d.** 〔%s〕" % (rec["no"], rec["source"]))
        lines.append("")
        stem = bal(rec["stem"])
        lines.append(md_escape(stem))
        lines.append("")
        if rec["opts"]:
            lines.append(md_escape(bal(rec["opts"])))
            lines.append("")
        if with_answer:
            lines.append("**【答案】** " + md_escape(bal(rec["answer"])))
            lines.append("")
            sol = bal(rec["solution"]) or "（资料未提供解析）"
            lines.append("**【解析】** " + md_escape(sol))
            lines.append("")
        else:
            lines.append("")
    return "\n".join(lines)

def main():
    # 解析 pypandoc：优先已安装的包，其次 BASE/tools/pypandoc（pip --target 安装位置）
    try:
        import pypandoc  # noqa
    except ImportError:
        _pp = os.path.join(BASE, "tools", "pypandoc")
        if os.path.isdir(_pp):
            sys.path.insert(0, _pp)
            import pypandoc  # noqa
        else:
            print("未找到 pypandoc，请先执行：")
            print('python -m pip install pypandoc-binary -i https://pypi.tuna.tsinghua.edu.cn/simple --target "%s\\tools\\pypandoc"' % BASE)
            sys.exit(1)
    title = "%s　%s（%%s）" % (TOPIC, TITLE_SUFFIX)
    for name, wa in (("原卷", False), ("解析卷", True)):
        md = build(wa)
        md_path = os.path.join(BASE, "_tmp_%s.md" % name)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md)
        out = os.path.join(BASE, "%s_%s.docx" % (TOPIC, name))
        import pypandoc
        pypandoc.convert_file(md_path, "docx", outputfile=out,
                              extra_args=["--from", "markdown+tex_math_dollars-raw_tex"])
        print("OK", out, os.path.getsize(out) // 1024, "KB")
        try:
            os.remove(md_path)
        except OSError:
            pass

if __name__ == "__main__":
    main()
