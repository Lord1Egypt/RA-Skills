# -*- coding: utf-8 -*-
"""build_book.py — 合并 markdown 源文件 → pandoc 生成带目录 docx（变式填空练习册管线·第 1 步）

用法：
    python build_book.py --manifest build.json

manifest 格式见 references/format-spec.md 第三节。要点：
- md 内的 \\newpage 会被转成 openxml 分页 raw block；
- YAML 头会被剥掉；
- pandoc 使用 --toc --toc-depth=2 生成带页码的目录域（页码由 export_pdf.py 的 Word COM 更新）；
- 目标 docx 被占用时自动改存「（新版）」文件名。
路径请按本机实际调整（pandoc 通常在 pypandoc-binary 包内）。
"""
import io, json, os, subprocess, sys, argparse

# pandoc.exe 定位：优先 manifest.pandoc → 环境变量 → 默认 pypandoc-binary 位置
DEFAULT_PANDOC = r"C:\Users\<用户名>\.workbuddy\binaries\python\envs\default\Lib\site-packages\pypandoc\files\pandoc.exe"

PAGEBREAK = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```'


def read(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def no_yaml(text):
    """剥掉 YAML 头（若存在）"""
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:].lstrip("\n")
    return text


def pagebreaks(text):
    return text.replace("\\newpage", PAGEBREAK)


def strip_total_lines(text):
    """剔除摘录用的 TOTAL 计数行等构建杂讯"""
    return "\n".join(l for l in text.split("\n") if not l.startswith("TOTAL:"))


def find_h1(text, keyword):
    """从 keyword 对应的 H1 起截取正文（用于跳过源文件里过时的使用说明）"""
    idx = text.find("# " + keyword)
    return text[idx:] if idx != -1 else text


def to_docx(md_path, docx_path, pandoc):
    tmp = os.path.join(os.path.dirname(docx_path), "_tmp_" + os.path.basename(docx_path))
    cmd = [pandoc, md_path, "-o", tmp,
           "--from", "markdown+tex_math_dollars+raw_attribute",
           "--toc", "--toc-depth=2", "--metadata", "toc-title=目录",
           "--standalone"]
    r = subprocess.run(cmd, capture_output=True)
    err = (r.stderr or b"").decode("utf-8", errors="ignore")[:300]
    print(os.path.basename(docx_path), "rc=", r.returncode, err, flush=True)
    if r.returncode == 0:
        try:
            os.replace(tmp, docx_path)
        except OSError:
            root, ext = os.path.splitext(docx_path)
            alt = root + "（新版）" + ext
            os.replace(tmp, alt)
            print("target locked ->", os.path.basename(alt), flush=True)
    return r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    args = ap.parse_args()
    mf = json.loads(read(args.manifest))
    pandoc = mf.get("pandoc") or os.environ.get("PANDOC_EXE") or DEFAULT_PANDOC
    out_dir = mf["out_dir"]
    os.makedirs(out_dir, exist_ok=True)

    rcs = []
    for out in mf["outputs"]:
        label = out["label"]
        parts = []
        for doc in mf["documents"]:
            if doc.get("label", "book") != label:
                continue
            text = pagebreaks(no_yaml(strip_total_lines(read(doc["md"]))))
            if doc.get("from_h1"):            # 可选：从指定 H1 起截取
                text = find_h1(text, doc["from_h1"])
            if doc.get("replacements"):       # 可选：字面替换（如改部分编号）
                for a, b in doc["replacements"].items():
                    text = text.replace(a, b)
            if parts:                          # 文档之间加分页
                parts.append(PAGEBREAK)
            parts.append(text)
        merged = "\n".join(parts) + "\n"
        md_path = os.path.join(out_dir, out["md"])
        with io.open(md_path, "w", encoding="utf-8") as f:
            f.write(merged)
        print("merged ->", md_path, flush=True)
        rcs.append(to_docx(md_path, os.path.join(out_dir, out["docx"]), pandoc))
    print("DONE", rcs)
    sys.exit(0 if all(r == 0 for r in rcs) else 1)


if __name__ == "__main__":
    main()
