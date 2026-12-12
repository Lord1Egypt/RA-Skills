#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_pdf_pages.py — PDF 出图版页清单：每页幅面、可提取文字、图号候选，并与 DWG 图幅比对。

为什么需要单独的 PDF 通道
--------------------------
出图版 PDF 与源 DWG 经常不同步：实测某基础分册 DWG 只有 10 张（目录也只到 T-3-10），
PDF 却有 11 页，多出 T-3-11 户外分接箱基础图——补图只补了 PDF，DWG 没回填。
只读 DWG 会漏图；只读 PDF 又拿不到几何。两边对一遍，缺的立刻现形。

文字层的现实
------------
施工图 PDF 常被「转曲」（文字变成矢量轮廓），此时任何文字提取都只能拿到图签栏的
少量字段。本脚本如实报告 `text_layer` 状态：`rich`（可提）/`sparse`（只提到零星）/
`none`（全转曲），并对 sparse/none 明确建议改走渲染 + OCR，不假装读到了。

后端可替换
----------
按 pymupdf(fitz) → pdf_inspector → pdfminer 顺序探测本机可用后端；都没有时给出
`pip install pymupdf --target <技能>/vendor` 的安装指引并退出码 3，不静默失败。

红线
----
- 只读，不改 PDF、不转 DXF、不出量。
- 图号是"文字层命中的候选"，转曲页面提不到就报提不到。
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

try:  # 脚本目录不在 sys.path 时（被当独立引导模块导入）退化为直接写 stderr
    from cad_common import swallow  # noqa: F401
except ImportError:  # pragma: no cover
    def swallow(where, exc):  # type: ignore[misc]
        import sys as _sys
        _sys.stderr.write(f"[降级] {where}：{type(exc).__name__}\n")


SKILL_DIR = Path(__file__).resolve().parent.parent
VENDOR = SKILL_DIR / "vendor"
for p in (str(VENDOR), str(SKILL_DIR / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

# 常见图幅（mm，未含加长）：用短边判定
SHEET_SIZES = [(1189, 841, "A0"), (841, 594, "A1"), (594, 420, "A2"),
               (420, 297, "A3"), (297, 210, "A4")]
SHEET_NO = re.compile(r"^[A-Za-z]{1,4}-\d{1,2}(?:-\d{1,3})?$")


def _pdf_paths() -> list[str]:
    """PDF 后端的候选搜索路径。

    pymupdf 本体几十兆，不进 vendor（技能包已经背着 ezdwg/numpy）。改为按序探测
    本机几处常见安装位置，允许用户用环境变量 CAD_PDF_LIB 指过去。

    **不接受 /tmp 下的任何目录**（曾把 `/tmp/pdflib` 列在这里）。这里的每个路径都会被
    追加进 `sys.path`，随后 `import pymupdf` 就等于执行该目录下的 `pymupdf.py`——而 /tmp
    是全局可写，任何本地进程都能预置一个同名模块，用户下次跑 PDF 识图时就被执行了。
    只允许三类来源：用户显式指定的 `CAD_PDF_LIB`、技能自带的 `vendor/`、用户私有缓存
    `~/.cache/cad-pdf-lib`（前者显式、后两者在用户 home 下）。
    """
    import os
    cands = [os.environ.get("CAD_PDF_LIB") or "",
             str(VENDOR),
             str(Path.home() / ".cache" / "cad-pdf-lib")]
    return [c for c in cands if c and Path(c).is_dir()]


def load_backend():
    """返回 (module, name)；优先 pymupdf，其次 pdf_inspector，再次 pdfminer。"""
    for p in _pdf_paths():
        if p not in sys.path:
            sys.path.append(p)
    for modname, kind in (("pymupdf", "pymupdf"), ("fitz", "pymupdf"),
                          ("pdf_inspector", "pdf_inspector"), ("pdfminer", "pdfminer")):
        try:
            return __import__(modname), kind
        except Exception:
            continue
    return None, None


def size_name(w_mm: float, h_mm: float) -> str:
    a, b = sorted((w_mm, h_mm))
    for sw, sh, name in SHEET_SIZES:
        if abs(a - sh) <= 6 and abs(b - sw) <= 6:
            return name
    return f"{a:.0f}×{b:.0f}"


def spans_of_page(page) -> list[dict]:
    """把一页拆成 span 列表（text / x / y / w / h）。不同后端统一成这个形状。"""
    out: list[dict] = []
    try:
        d = page.get_text("dict")
    except Exception:
        return out
    for blk in d.get("blocks") or []:
        if blk.get("type") != 0:
            continue
        for line in blk.get("lines") or []:
            for sp in line.get("spans") or []:
                txt = str(sp.get("text") or "").strip()
                if not txt:
                    continue
                x0, y0, x1, y1 = sp.get("bbox") or (0, 0, 0, 0)
                out.append({"text": txt, "x": round(x0, 2), "y": round(y0, 2),
                            "w": round(x1 - x0, 2), "h": round(y1 - y0, 2),
                            "block": blk.get("number")})
    return out


NAME_HINT = re.compile(r"图|表|平面|剖面|大样|详图|布置|基础|立面|系统|节点|做法|说明")
NAME_REJECT = re.compile(r"版权|所有|不得|用于本工程|施工前|请与|联系|注[：:]|^\d+[、.]|^\（|^\("
                         r"|图\s*纸\s*名\s*称|图\s*名|设\s*计|制\s*图|校\s*对|审\s*核|比\s*例|日\s*期"
                         r"|建设单位|工程名称|子项|专业|目\s*录")


def pick_sheet_info(spans: list[dict]) -> dict:
    """从一页的文字里找图号与图名。

    图号：整 span 匹配 `T-3-11` 这种格式。图名：优先图号所在 block 里像图名的短串，
    再退到页内含「图/表/平面/剖面…」的短串。

    为什么不能"取最长"：图签栏旁边通常有「本图纸版权归本公司所有，不得用于本工程以外
    范围」这类声明，它比图名长得多，取最长必然抓到它。另有「3、本图土建基础预埋件尺寸
    参照…」这类说明条目，带序号开头的一律不是图名。宁可报「—」也不塞一个错的。
    """
    nos = []
    blocks: dict[int, list[dict]] = {}
    for s in spans:
        blocks.setdefault(s.get("block", -1), []).append(s)
        if SHEET_NO.match(s["text"]):
            nos.append(s)

    def ok_name(t: str) -> bool:
        return (2 <= len(t) <= 24 and NAME_HINT.search(t) and not NAME_REJECT.search(t))

    name = ""
    for s in nos:
        cand = [b["text"] for b in blocks.get(s.get("block", -1), [])
                if b is not s and ok_name(b["text"])]
        if cand:
            name = max(cand, key=len)
            break
    if not name:
        kw = [s["text"] for s in spans if ok_name(s["text"])]
        if kw:
            name = max(kw, key=len)
    return {"sheet_nos": list(dict.fromkeys(s["text"] for s in nos)),
            "sheet_name": name[:30]}


def scan_pdf(path: Path, backend, kind: str, dpi: int, render: bool, out_dir: Path) -> dict:
    doc = backend.open(str(path))
    pages = []
    for i, page in enumerate(doc, start=1):
        w_pt, h_pt = float(page.rect.width), float(page.rect.height)
        w_mm, h_mm = w_pt * 25.4 / 72.0, h_pt * 25.4 / 72.0
        spans = spans_of_page(page)
        info = pick_sheet_info(spans)
        n_txt = len(spans)
        layer = "rich" if n_txt >= 60 else ("sparse" if n_txt >= 8 else "none")
        row = {
            "page": i,
            "width_mm": round(w_mm, 1),
            "height_mm": round(h_mm, 1),
            "sheet_size": size_name(w_mm, h_mm),
            "orientation": "landscape" if w_pt > h_pt else "portrait",
            "spans": n_txt,
            "text_layer": layer,
            **info,
            "sample": " | ".join(s["text"][:24] for s in spans[:6]),
        }
        if render:
            try:
                pix = page.get_pixmap(dpi=dpi)
                img = out_dir / f"{path.stem}_p{i:02d}.png"
                pix.save(str(img))
                row["render"] = str(img)
            except Exception as exc:
                row["render_error"] = f"{type(exc).__name__}: {exc}"
        pages.append(row)
    try:
        doc.close()
    except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
        swallow("scan_pdf", exc)
    return {"pdf": str(path), "pages": pages}


def load_dwg_sheets(ref: str) -> tuple[list[str], str]:
    """从 CSV（图号列）或详情 JSON 里取 DWG 侧图号集合。"""
    p = Path(ref)
    if not p.is_file():
        return [], f"找不到 {ref}"
    if p.suffix.lower() == ".csv":
        nos = []
        with open(p, encoding="utf-8-sig", newline="") as fh:
            rd = csv.DictReader(fh)
            key = None
            for name in (rd.fieldnames or []):
                if "图号" in name:
                    key = name
                    break
            for row in rd:
                v = str((row.get(key) or "")).strip() if key else ""
                if v and SHEET_NO.match(v):
                    nos.append(v)
        return list(dict.fromkeys(nos)), "csv"
    if p.suffix.lower() == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        nos = []
        for s in (data.get("sheets") or []):
            for k in ("sheet_no", "图号", "no"):
                v = str(s.get(k) or "").strip()
                if v and SHEET_NO.match(v):
                    nos.append(v)
                    break
        if not nos:
            for t in (data.get("text_records") or []):
                v = str(t.get("text") or "").strip()
                if SHEET_NO.match(v):
                    nos.append(v)
        return list(dict.fromkeys(nos)), "detail-json"
    return [], f"不支持的比对文件类型：{p.suffix}"


def sheet_prefix(no: str) -> str:
    """图号分册前缀：T-3-11 → T-3。用来把比对分到各分册，避免拿总图册的集合比基础册。"""
    parts = no.split("-")
    return "-".join(parts[:2]) if len(parts) >= 2 else no


def build_md(res: dict) -> str:
    L = ["# PDF 出图版页清单", ""]
    for f in res["files"]:
        L.append(f"## {Path(f['pdf']).name}")
        L.append("")
        L.append("| 页 | 幅面 | 尺寸(mm) | 方向 | 文字段 | 文字层 | 图号 | 图名 |")
        L.append("|---|---|---|---|---|---|---|---|")
        for p in f["pages"]:
            L.append(f"| {p['page']} | {p['sheet_size']} | {p['width_mm']:.0f}×{p['height_mm']:.0f} | "
                     f"{p['orientation']} | {p['spans']} | `{p['text_layer']}` | "
                     f"{'、'.join(p['sheet_nos']) or '—'} | {p['sheet_name'] or '—'} |")
        L.append("")
        n_none = sum(1 for p in f["pages"] if p["text_layer"] != "rich")
        if n_none:
            L.append(f"> {n_none}/{len(f['pages'])} 页文字层不足 `sparse`/`none`：施工图 PDF 常把图面"
                     f"文字转成矢量轮廓，图签栏字段通常仍可读（图号、图名就是从这里取的），"
                     f"但图面标注（尺寸、做法、编号）读不到——需要时用 `--render` 出图人工核对，"
                     f"或另走 OCR。不要把 sparse 理解成「这一页什么都没读到」。")
            L.append("")
    cmp_ = res.get("compare")
    if cmp_:
        L.append("## 与 DWG 图幅比对")
        L.append("")
        L.append(f"> DWG 侧来源：{cmp_['dwg_source']}（{len(cmp_['dwg_sheets'])} 个图号）")
        L.append("")
        only_pdf = cmp_["only_in_pdf"]
        only_dwg = cmp_["only_in_dwg"]
        if cmp_.get("index_pages"):
            idx = "；".join(f"{p['pdf']} 第 {p['page']} 页列了 {len(p['sheet_nos'])} 个图号"
                            for p in cmp_["index_pages"])
            L.append(f"- 已排除图纸目录页（{idx}）——目录会把全套图号列一遍，算进去比对永远相等")
            L.append("")
        L.append(f"- PDF 有而 DWG 没有：**{'、'.join(only_pdf) if only_pdf else '无'}**")
        L.append(f"- DWG 有而 PDF 没有：**{'、'.join(only_dwg) if only_dwg else '无'}**")
        if len(cmp_.get("by_sheet") or []) > 1:
            L.append("")
            L.append("按分册看：")
            L.append("")
            L.append("| 分册 | 仅 PDF 有 | 仅 DWG 有 |")
            L.append("|---|---|---|")
            for b in cmp_["by_sheet"]:
                L.append(f"| {b['prefix']} | {'、'.join(b['only_in_pdf']) or '无'} | "
                         f"{'、'.join(b['only_in_dwg']) or '无'} |")
        if only_pdf and not cmp_.get("invalid"):
            L.append("")
            L.append("> **这份 PDF 比 DWG 新**：多出来的图只在 PDF 里，说明补图只更新了出图版。"
                     "算量要按 PDF 的图目录补齐，或者向设计索要回填后的 DWG。")
        if only_dwg:
            L.append("")
            L.append("> **PDF 缺图**：DWG 里有而 PDF 没有的图，出图版不完整，交付前要补。")
        if cmp_.get("invalid"):
            L.extend(["", "> ⚠ 比对不成立，上面的「仅 PDF 有」不当作缺图结论。"])
        L.append("")
        if cmp_.get("note"):
            L.append(f"> {cmp_['note']}")
            L.append("")
    L.append(f"*本清单只描述 PDF 页与文字层状态，`final_quantity=false`；不替代 OCR 与设计确认。*")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description="PDF 出图版页清单与 DWG 图幅比对")
    ap.add_argument("pdfs", nargs="+", help="PDF 文件")
    ap.add_argument("--out-dir", default=".", help="输出目录")
    ap.add_argument("--prefix", default="", help="输出文件名前缀")
    ap.add_argument("--compare-sheets", help="DWG 侧图号来源：cad_sheet_frame 的 CSV 或 cad_scan 的详情 JSON")
    ap.add_argument("--render", action="store_true", help="每页渲染 PNG，供转曲页人工核对")
    ap.add_argument("--dpi", type=int, default=150, help="渲染 DPI，默认 150")
    args = ap.parse_args()

    backend, kind = load_backend()
    if backend is None:
        sys.stderr.write(
            "[cad_pdf_pages] 没有可用的 PDF 后端。任选其一：\n"
            f"  pip install pymupdf --target {VENDOR}\n"
            "  或安装 pdf-inspector 技能（提供 pdf_inspector）\n"
            "  或 pip install pdfminer.six\n")
        return 3

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for raw in args.pdfs:
        p = Path(raw).expanduser()
        if not p.is_file():
            sys.stderr.write(f"[cad_pdf_pages] 文件不存在：{p}\n")
            continue
        files.append(scan_pdf(p, backend, kind, args.dpi, args.render, out_dir))
    if not files:
        return 2

    res = {"contract": "cad-file-reader/v0", "kind": "pdf_pages",
           "backend": kind, "final_quantity": False, "files": files}

    if args.compare_sheets:
        dwg_sheets, src = load_dwg_sheets(args.compare_sheets)
        # 目录页会一次列出全套图号（实测某册第 2 页列了 T-3-1~T-3-11），
        # 把它算进"PDF 侧图号集合"会让比对永远相等，缺图永远发现不了。
        index_pages, sheet_pages = [], []
        for f in files:
            for p in f["pages"]:
                # 目录页判定两条：一页列出 ≥3 个图号；或列出 2 个且页内含「目录」字样
                # （分册只有两张图时目录页就只有两行，只看条数会把它当成一张图）。
                is_index = len(p["sheet_nos"]) >= 3 or (
                    len(p["sheet_nos"]) >= 2
                    and re.search(r"目录|数量|清单|图名|图纸名称",
                                  (p.get("sample") or "") + (p.get("sheet_name") or "")))
                if is_index:
                    index_pages.append({"pdf": Path(f["pdf"]).name, "page": p["page"],
                                        "sheet_nos": p["sheet_nos"]})
                elif p["sheet_nos"]:
                    sheet_pages.append(p["sheet_nos"][0])
        pdf_sheets = list(dict.fromkeys(sheet_pages))
        # 按分册前缀分组比对：多份 PDF 一起跑时，拿总图册的图号去比基础册的 DWG 集合
        # 会把 T-2-1/T-2-2 全报成"仅 PDF 有"，等于制造假缺图。
        groups = {}
        for no in set(pdf_sheets) | set(dwg_sheets):
            g = groups.setdefault(sheet_prefix(no), {"pdf": [], "dwg": []})
            g["pdf" if no in pdf_sheets else "dwg"].append(no)
        by_sheet = []
        for pref, g in sorted(groups.items()):
            by_sheet.append({
                "prefix": pref,
                "only_in_pdf": sorted(n for n in g["pdf"] if n not in dwg_sheets),
                "only_in_dwg": sorted(n for n in g["dwg"] if n not in pdf_sheets),
            })
        cmp_ = {
            "dwg_source": f"{args.compare_sheets}（{src}）",
            "dwg_sheets": dwg_sheets,
            "pdf_sheets": pdf_sheets,
            "index_pages": index_pages,
            "by_sheet": by_sheet,
            "only_in_pdf": sorted(n for n in pdf_sheets if n not in dwg_sheets),
            "only_in_dwg": sorted(n for n in dwg_sheets if n not in pdf_sheets),
            "note": "",
        }
        if len({b["prefix"] for b in by_sheet}) > 1:
            cmp_["note"] = ("比对按图号分册前缀分组进行；DWG 侧集合不在本分册内的图号，"
                            "其「仅 PDF 有」不代表缺图，只代表这一册的 DWG 没提供。")
        if index_pages:
            listed = list(dict.fromkeys(x for p in index_pages for x in p["sheet_nos"]))
            cmp_["index_only"] = [s for s in listed if s not in pdf_sheets and s not in dwg_sheets]
        if not pdf_sheets:
            cmp_["note"] = ("PDF 侧一个图号都没提到（文字已转曲）。比对做不了，"
                            "只能用 --render 出图后人工核对图签栏，或对 PDF 做 OCR。")
        elif not dwg_sheets:
            # DWG 侧 0 个图号（图框被打散）时，「仅 PDF 有」是假缺图：真正的原因是
            # 这边根本没读到图号，不是那边多画了图。这种比对不成立，要说清楚。
            cmp_["invalid"] = True
            cmp_["note"] = (f"DWG 侧 0 个图号，比对不成立：{src} 里没有可用的图号锚点"
                            f"（图框通常已被打散）。下面列的「仅 PDF 有」是假缺图，"
                            f"不能据此判断谁新谁旧。")
        res["compare"] = cmp_

    stem = (args.prefix or Path(files[0]["pdf"]).stem) + ".pages"
    (out_dir / f"{stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
    (out_dir / f"{stem}.md").write_text(build_md(res), encoding="utf-8")
    with open(out_dir / f"{stem}.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["pdf", "page", "幅面", "宽mm", "高mm", "方向", "文字段", "文字层",
                    "图号", "图名"])
        for f in files:
            for p in f["pages"]:
                w.writerow([Path(f["pdf"]).name, p["page"], p["sheet_size"], p["width_mm"],
                            p["height_mm"], p["orientation"], p["spans"], p["text_layer"],
                            "、".join(p["sheet_nos"]), p["sheet_name"]])
    print(build_md(res))
    print(f"\n已写出 {out_dir}/{stem}.md / .json / .csv（后端 {kind}）", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())