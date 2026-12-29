#!/usr/bin/env python3
"""cad_convert.py — CAD 图纸与文档格式转换

命令:
  dxf2pdf     DXF(CAD) → PDF      核心命令，白底黑线渲染，支持中文
  office2pdf  Word/Excel/PPT → PDF (MS Office COM 优先，LibreOffice 兜底)
  pdf2word    PDF → Word(.docx)
  pdf2txt     PDF → 纯文本
  pdf2img     PDF → 图片(每页一张)
  pdf2ppt     PDF → PPT(逐页嵌入)
  img2pdf     图片列表 → 单个 PDF
  txt2pdf     文本 → PDF(中文字体自动注册)
  pdf2xlsx    PDF 表格 → Excel(仅原生矢量表格，扫描件不支持)
  pdfmerge    多个 PDF 合并
  pdfsplit    PDF 拆分
  pdfextract  PDF 抽取指定页

用法:
  python cad_convert.py dxf2pdf 图纸.dxf [-o 输出.pdf] [--monochrome] [--dpi 300]
  python cad_convert.py office2pdf 报告.docx
  python cad_convert.py pdfmerge 图纸目录 -o 合并.pdf
  python cad_convert.py pdfsplit 文件.pdf --pages-per-file 2
  python cad_convert.py pdfextract 文件.pdf --pages 1 3 5

依赖(按需安装，用到哪个装哪个):
  pip install ezdxf matplotlib pymupdf pdf2docx python-pptx reportlab
  pip install pypdf pdfplumber openpyxl Pillow
  office2pdf 另需本机装有 MS Office 或 LibreOffice
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from collections import Counter
from pathlib import Path

# Windows GBK 控制台中文输出兜底（与 finance 系列同款）：中文/箭头等字符经重定向
# 或被 Agent 捕获时Writer 编码与读取方不一致会炸读取线程，统一以 UTF-8 输出。
if sys.stdout and hasattr(sys.stdout, "buffer"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "buffer"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

_DEBUG = False


def _require(pkg: str, install: str | None = None):
    try:
        __import__(pkg.replace("-", "_"))
    except ImportError:
        hint = install or pkg
        print(f"  缺少依赖，请先安装: pip install {hint}")
        print(f"  (国内镜像: pip install {hint} -i https://mirrors.aliyun.com/pypi/simple/)")
        sys.exit(1)


def _check_src(src: str) -> Path:
    p = Path(src)
    if not p.is_file():
        print(f"  文件不存在: {src}")
        sys.exit(1)
    return p


def _auth_reader(reader, password: str | None) -> None:
    """已打开的 pypdf Reader 若加密：给密码则就地解密，不给/给错都报人话。"""
    if not reader.is_encrypted:
        return
    from pypdf import PasswordType
    rc = reader.decrypt(password or "")
    if rc == PasswordType.NOT_DECRYPTED:
        raise ValueError(
            "PDF 是加密的且密码不对/未提供——用 --password 传打开密码"
            "（注意：--user-pw/--owner-pw 是 pdfencrypt 设新密码用的，别混淆）")


def _pymupdf_auth(doc, password: str | None) -> None:
    """已打开的 pymupdf 文档若加密：给密码则就地授权，不给/给错报人话。"""
    if not doc.needs_pass:
        return
    rc = doc.authenticate(password or "")
    if rc == 0:
        raise ValueError(
            "PDF 是加密的且密码不对/未提供——用 --password 传打开密码")


def _out(src: str, suffix: str, output: str | None) -> str:
    if output:
        return output
    return str(Path(src).with_suffix(suffix))


def _ensure_parent(out_path: str) -> str:
    """输出路径的父目录不存在则自动创建；父目录是文件则报错。"""
    parent = Path(out_path).parent
    if parent.exists() and not parent.is_dir():
        print(f"  输出路径的父级是文件，无法写入: {parent}")
        sys.exit(1)
    parent.mkdir(parents=True, exist_ok=True)
    return out_path


def _run_quietly(fn, *args, **kwargs):
    """转换命令统一异常壳：捕获库级异常转成人话，退出码 1。

    命令分发处包裹所有转换函数，杜绝裸 traceback 漏到用户面前。
    """
    try:
        return fn(*args, **kwargs)
    except SystemExit:
        raise
    except KeyboardInterrupt:
        print("\n  已中断")
        sys.exit(130)
    except ValueError as e:
        # 本脚本自带的人话级错误（密码不对/参数矛盾等）：原样透传，
        # 不落进下面的"不是有效 PDF"通用话术（密码错 ≠ 文件坏，解释完全不同）
        print(f"  {str(e).strip()}")
        print("  详细堆栈(排查用): 重跑时加 --debug")
        sys.exit(1)
    except Exception as e:
        if _DEBUG:
            raise
        name = type(e).__name__
        msg = str(e).strip().splitlines()
        brief = msg[0] if msg else ""
        print(f"  转换失败 [{name}]: {brief}")
        if name in ("DXFStructureError", "DXFVersionError"):
            print("  文件不是有效的 DXF，或版本不受支持。")
            print("  自检: 用文本编辑器打开，开头应为 '999' 或 '  0' + 'SECTION' 分组结构。")
        elif name == "FileDataError" or "pdf" in brief.lower():
            print("  文件不是有效的 PDF（可能是假后缀或损坏文件）。")
        print("  详细堆栈(排查用): 重跑时加 --debug")
        sys.exit(1)


# ──────────────────────────── dxf → pdf (核心) ────────────────────────────

_CJK_FONT_CANDIDATES = ["simsun.ttc", "simhei.ttf", "msyh.ttc", "simfang.ttf"]
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_CJK_FONT_CACHE: dict[str, Path | None] = {}


def _cjk_font_candidates() -> list[Path]:
    """跨平台中文字体候选路径（按优先级排序）。

    优先级：环境变量 CAD_CJK_FONT 指定文件 > Windows 系统字体目录（跟随 WINDIR）>
    Linux 常见 CJK 字体固定路径 > macOS 字体 > Linux 字体目录有界扫描。
    """
    cands: list[Path] = []
    env_font = (os.environ.get("CAD_CJK_FONT") or "").strip()
    if env_font:
        cands.append(Path(env_font).expanduser())

    windir = Path(os.environ.get("WINDIR") or r"C:\Windows")
    for n in _CJK_FONT_CANDIDATES:
        cands.append(windir / "Fonts" / n)

    cands.extend([
        Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf"),
        Path("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"),
        Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
        Path("/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"),
        Path("/System/Library/Fonts/PingFang.ttc"),
        Path("/System/Library/Fonts/STHeiti Medium.ttc"),
        Path("/System/Library/Fonts/Hiragino Sans GB.ttc"),
        Path("/Library/Fonts/Arial Unicode.ttf"),
    ])
    return cands


def _find_cjk_font() -> Path | None:
    """返回本机第一个存在的 CJK 字体文件；找不到返回 None（不绑定单一 OS 目录）。"""
    key = (os.environ.get("CAD_CJK_FONT") or "").strip()
    if key in _CJK_FONT_CACHE:
        p = _CJK_FONT_CACHE[key]
        if p is not None and p.is_file():
            return p
    for p in _cjk_font_candidates():
        if p.is_file():
            _CJK_FONT_CACHE[key] = p
            return p
    # 固定路径都没命中（常见于最小化 Linux 容器），做一次有界目录扫描兜底
    for base in (Path("/usr/share/fonts"), Path("/usr/local/share/fonts")):
        if not base.is_dir():
            continue
        try:
            for root, _dirs, files in os.walk(base):
                for fn in sorted(files):
                    low = fn.lower()
                    if low.endswith((".ttc", ".ttf", ".otf")) and any(
                            k in low for k in ("cjk", "wqy", "droidsansfallback", "sourcehan")):
                        fp = Path(root) / fn
                        _CJK_FONT_CACHE[key] = fp
                        return fp
        except OSError:
            continue
    _CJK_FONT_CACHE[key] = None
    return None


def _fix_cjk_fonts(doc) -> None:
    """文字样式缺中文字体时自动映射本机 CJK 字体，防止中文渲染成方块。

    仅当样式 font/bigfont 都为空或纯西文、且图纸中存在中文文字时生效，
    不覆盖用户已显式配置的中文字体样式。
    """
    try:
        texts = list(doc.modelspace().query("TEXT MTEXT ATTRIB ATTDEF"))
    except Exception:
        return
    has_cjk = any(_CJK_RE.search(e.dxf.get("text", "") or "") for e in texts)
    if not has_cjk:
        return

    font_path = _find_cjk_font()
    if font_path is None:
        print("  [WARN] 未找到本机中文字体，中文可能显示为方块（可用环境变量 CAD_CJK_FONT 指定字体文件）")
        return

    patched = 0
    # Windows 系统字体目录内 ezdxf 按文件名解析；非 Windows 字体目录给绝对路径更稳
    ref = font_path.name if os.name == "nt" else str(font_path)
    for style in doc.styles:
        font = (style.dxf.font or "").lower()
        big = (style.dxf.get("bigfont", "") or "").lower()
        # 已有中文字体(常见中文字体名/大字体)则跳过
        if any(k in font for k in ("sim", "msyh", "simsun", "hei", "kai", "song", "fang", "gbcbig")):
            continue
        if big and "gbcbig" in big:
            continue
        style.dxf.font = ref
        patched += 1
    if patched:
        print(f"  [INFO] {patched} 个文字样式缺中文字体，已映射为 {font_path.name}")


def dxf_to_pdf(src: str, output: str | None = None, dpi: int = 300,
               monochrome: bool = False, layout: str | None = None,
               paper: str | None = None, pad_inches: float = 0.1,
               watermark: str | None = None, only_layer: list[str] | None = None,
               hide_layer: list[str] | None = None) -> str:
    """DXF → PDF，白底黑线渲染。

    修复记录: 旧版用 ezdxf 默认深色主题(白线)+白底覆盖，产出全白 PDF。
    现通过 LayoutProperties.set_colors 强制白底，线条取图层色(深色)。

    layout: 指定布局名（如 "Layout1"）；默认模型空间；"all" 导出全部布局
    paper:  "A4"/"A3" 等，省略时按布局图纸尺寸自适应
    pad_inches: 页边距英寸；0=贴图框零白边（打印），默认 0.1
    watermark: 水印文字（半透明斜角，防扩散）
    only_layer/hide_layer: 图层过滤（互斥，only 优先）
    """
    _require("ezdxf")
    _require("matplotlib")

    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.properties import LayoutProperties
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = _out(src, ".pdf", output)
    print(f"  DXF → PDF: {src}")
    doc, _ = _load_doc_checked(src)

    _fix_cjk_fonts(doc)
    if only_layer or hide_layer:
        _filter_layers(doc, only_layer, hide_layer)

    # ── 布局选择 ──
    targets = _resolve_layouts(doc, layout)

    outputs = []
    for lay_name in targets:
        lay = doc.layout(lay_name)
        msp = lay
        entity_count = len(msp)
        if entity_count == 0:
            print(f"  [WARN] 布局 {lay_name} 没有实体，跳过")
            continue

        lay_out = out if len(targets) == 1 else str(
            Path(out).with_name(f"{Path(out).stem}_{lay_name}{Path(out).suffix}"))

        # ── 白底渲染（关键修复点）──
        layout_props = LayoutProperties.from_layout(msp)
        layout_props.set_colors(bg="#FFFFFF")
        if monochrome:
            layout_props.set_colors(bg="#FFFFFF", fg="#000000")

        # ── 纸张尺寸 ──
        page_w, page_h = _paper_size(paper, lay)
        fig = plt.figure(figsize=(page_w, page_h))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_facecolor("#FFFFFF")

        ctx = RenderContext(doc)
        backend = MatplotlibBackend(ax)
        Frontend(ctx, backend).draw_layout(
            msp, finalize=True, layout_properties=layout_props)

        # 校验渲染结果非空（防"全白 PDF"回归）
        xlim, ylim = ax.get_xlim(), ax.get_ylim()
        span_x, span_y = xlim[1] - xlim[0], ylim[1] - ylim[0]
        if span_x <= 0 or span_y <= 0 or span_x > 1e15 or span_y > 1e15:
            print(f"  [WARN] 布局 {lay_name} 图形范围异常，可能渲染为空")
        elif paper is None and span_y / span_x > page_w / page_h:
            # 图形纵向更长则换竖版（--paper 显式指定时不擅自转）
            fig.set_size_inches(page_h, page_w)

        if watermark:
            _add_watermark(fig, watermark)

        # pad_inches: 0 = 贴图框裁边（打印零白边）；默认 0.1 留安全边
        fig.savefig(_ensure_parent(lay_out), dpi=dpi, bbox_inches="tight",
                    pad_inches=pad_inches,
                    facecolor="#FFFFFF", format="pdf")
        plt.close(fig)
        size_kb = Path(lay_out).stat().st_size / 1024
        suffix_desc = f" [{lay_name}]" if len(targets) > 1 else ""
        print(f"  完成{suffix_desc}: {lay_out}  ({entity_count} 个实体, {size_kb:.0f} KB)")
        if size_kb < 3:
            print("  [WARN] 输出文件过小，建议人工打开确认内容非空")
        outputs.append(lay_out)

    if not outputs:
        print("  没有可导出的布局")
        sys.exit(1)
    return outputs[0]


_PAPER_SIZES = {  # 英寸 (横向)
    "A4": (11.69, 8.27),
    "A3": (16.54, 11.69),
    "A2": (23.39, 16.54),
    "A1": (33.11, 23.39),
    "A0": (46.81, 33.11),
}


def _paper_size(paper: str | None, lay) -> tuple[float, float]:
    """根据 --paper 返回 figsize(英寸)。auto=A3；无布局尺寸信息时同 A3。"""
    if paper and paper.upper() in _PAPER_SIZES:
        return _PAPER_SIZES[paper.upper()]
    try:
        # 布局自带图纸尺寸（mm → 英寸），DXF 里画了图框的图纸会命中
        w = lay.dxf.get("paper_width", 0) or 0
        h = lay.dxf.get("paper_height", 0) or 0
        if w > 0 and h > 0:
            return (max(w, h) / 25.4, min(w, h) / 25.4)
    except Exception:
        pass
    return _PAPER_SIZES["A3"]


ODA_GUIDE = (
    "  DWG 自动转换需要免费的 ODA File Converter（约 60MB）：\n"
    "  下载: https://www.opendesign.com/guestfiles/oda_file_converter\n"
    "  安装到默认路径后重跑即可，本工具会自动检测并调用。"
)


def _oda_installed() -> bool:
    try:
        from ezdxf.addons import odafc
        return odafc.is_installed()
    except Exception:
        return False


def _dwg_to_dxf(src: str) -> str:
    """DWG → DXF（调用 ODA），返回**唯一临时** DXF 路径。

    安全约束：绝不删除、覆写或复用源目录里已存在的同名 DXF；也不信任与 DWG
    同名的其他 DXF 文件。每次转换写到唯一命名的临时文件，读完后由调用方清理。
    """
    from ezdxf.addons import odafc
    srcp = Path(src)
    outp = srcp.with_name(
        "%s.cad-convert.%s.tmp.dxf" % (srcp.stem, uuid.uuid4().hex[:8]))
    print("  检测到 DWG，调用 ODA File Converter 转临时 DXF（不改动已有 DXF）...")
    try:
        result = odafc.convert(str(src), str(outp))
        if result and not outp.is_file():
            raise RuntimeError("ODA 转换未产出文件")
    except Exception as e:
        if _DEBUG:
            raise
        print(f"  ODA 转换失败: {e}")
        print("  常见原因: DWG 版本过老/文件损坏/ODA 版本不匹配。可用 AutoCAD 打开另存后重试。")
        sys.exit(1)
    print(f"  DWG → DXF 完成（临时）: {outp}")
    return str(outp)


def _load_doc_checked(src: str, keep_dwg: bool = False):
    """DXF 读取统一入口：DWG 自动 ODA 转换 + 格式拦截 + recover 容错。

    keep_dwg=True 时 DWG 先转出同目录 DXF 再读（批量场景复用），
    False 时用临时文件不落盘。
    """
    from ezdxf import recover
    p = _check_src(src)

    tmp_dxf = None
    if p.suffix.lower() == ".dwg":
        if not _oda_installed():
            print("  本工具支持 DWG，但需要免费的 ODA File Converter 做底层转换（未检测到）。")
            print(ODA_GUIDE)
            sys.exit(1)
        tmp_dxf = _dwg_to_dxf(src)
        src = tmp_dxf

    try:
        doc, auditor = recover.readfile(src)
    except Exception as e:
        print(f"  转换失败 [{type(e).__name__}]: 文件不是有效的 DXF（损坏、假后缀或版本过老）")
        print("  自检: 用文本编辑器打开，开头应为 '999' 或 '  0' + 'SECTION' 分组结构。")
        sys.exit(1)
    finally:
        if tmp_dxf:
            try:
                os.remove(tmp_dxf)
            except OSError:
                pass
    if auditor.has_errors:
        print(f"  [WARN] DXF 有 {len(auditor.errors)} 处结构问题，已尽力恢复")
    return doc, auditor


def _resolve_layouts(doc, layout: str | None) -> list[str]:
    """布局选择统一入口。返回目标布局名列表。"""
    names = doc.layout_names()
    others = [n for n in names if n != "Model"]
    if layout == "all" and others:
        return others + ["Model"]
    if layout and layout != "all":
        if layout not in names:
            print(f"  布局不存在: {layout}。可用布局: {names}")
            sys.exit(1)
        return [layout]
    return ["Model"]


def _render_layout_to_ax(doc, msp, monochrome: bool):
    """白底渲染一个布局，返回 (fig, ax)。调用方负责 savefig + close。"""
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.properties import LayoutProperties
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    layout_props = LayoutProperties.from_layout(msp)
    layout_props.set_colors(bg="#FFFFFF")
    if monochrome:
        layout_props.set_colors(bg="#FFFFFF", fg="#000000")

    fig = plt.figure(figsize=(16.54, 11.69))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor("#FFFFFF")
    ctx = RenderContext(doc)
    backend = MatplotlibBackend(ax)
    Frontend(ctx, backend).draw_layout(
        msp, finalize=True, layout_properties=layout_props)
    return fig, ax


def _svg_plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _filter_layers(doc, only: list[str] | None, hide: list[str] | None) -> None:
    """图层过滤：只保留 only 列表（转前设 off），或关掉 hide 列表。

    用实体级删除而非图层 off——ezdxf 渲染对 off 图层的处理受布局设置影响，
    直接删实体行为确定。hide 的图层若不存在则忽略；only 指定后其余全删。
    """
    names = {ly.dxf.name for ly in doc.layers}
    if only:
        missing = [n for n in only if n not in names]
        if missing:
            print(f"  [WARN] --only-layer 里不存在于图纸的图层: {missing}")
        keep = {n for n in only if n in names}
        removed = 0
        for lay_name in doc.layout_names():
            lay = doc.layout(lay_name)
            for e in list(lay):
                if e.dxf.layer not in keep:
                    lay.delete_entity(e)
                    removed += 1
        print(f"  [INFO] 图层过滤: 仅保留 {sorted(keep)}，删除 {removed} 个实体")
    elif hide:
        present = [n for n in hide if n in names]
        if not present:
            print(f"  [WARN] --hide-layer 里没有任何存在的图层")
        removed = 0
        for lay_name in doc.layout_names():
            lay = doc.layout(lay_name)
            for e in list(lay):
                if e.dxf.layer in hide:
                    lay.delete_entity(e)
                    removed += 1
        print(f"  [INFO] 图层过滤: 隐藏 {present}，删除 {removed} 个实体")


def _add_watermark(fig, text: str) -> None:
    """在渲染好的图上叠半透明斜角水印（45°，居中，重复平铺由字数决定）。

    matplotlib 默认 DejaVu Sans 没有中文字形——中文水印实测会渲染成豆腐块 + Glyph missing
    告警嘈杂（SKILL 示例水印"仅供XX项目使用"就是全中文）。这里优先注册本机中文字体，
    找不到再回退默认（西文水印不受影响）。"""
    import matplotlib
    matplotlib.use("Agg")
    font_kwargs: dict = {}
    try:
        from matplotlib import font_manager
        font_path = _find_cjk_font()
        if font_path:
            font_manager.fontManager.addfont(str(font_path))
            family = font_manager.FontProperties(fname=str(font_path)).get_name()
            font_kwargs = {"fontfamily": family}
    except Exception:
        font_kwargs = {}  # 找不到中文字体就走默认（西文水印不受影响），不因字体炸渲染
    fig.text(0.5, 0.5, text, fontsize=42, color="#000000",
             alpha=0.12, ha="center", va="center",
             rotation=45, zorder=1000, weight="bold", **font_kwargs)
    # 四角小水印增强覆盖
    fig.text(0.08, 0.92, text, fontsize=16, color="#000000",
             alpha=0.10, ha="left", va="center", rotation=45, zorder=1000, **font_kwargs)
    fig.text(0.92, 0.08, text, fontsize=16, color="#000000",
             alpha=0.10, ha="right", va="center", rotation=45, zorder=1000, **font_kwargs)


def dxf_to_svg(src: str, output: str | None = None, monochrome: bool = False,
               layout: str | None = None, watermark: str | None = None,
               only_layer: list[str] | None = None,
               hide_layer: list[str] | None = None) -> list[str]:
    """DXF → SVG 矢量图。无限缩放不失真，网页/文档内嵌首选；wpscli 只能给位图。"""
    _require("ezdxf")
    _require("matplotlib")
    plt = _svg_plt()

    doc, _ = _load_doc_checked(src)
    _fix_cjk_fonts(doc)
    if only_layer or hide_layer:
        _filter_layers(doc, only_layer, hide_layer)
    out_base = _out(src, ".svg", output)
    print(f"  DXF → SVG: {src}")

    outputs = []
    for lay_name in _resolve_layouts(doc, layout):
        lay = doc.layout(lay_name)
        if len(lay) == 0:
            print(f"  [WARN] 布局 {lay_name} 没有实体，跳过")
            continue
        out = out_base if lay_name == "Model" and not layout == "all" else str(
            Path(out_base).with_name(f"{Path(out_base).stem}_{lay_name}{Path(out_base).suffix}"))
        fig, ax = _render_layout_to_ax(doc, lay, monochrome)
        if watermark:
            _add_watermark(fig, watermark)
        fig.savefig(_ensure_parent(out), format="svg", facecolor="#FFFFFF",
                    bbox_inches="tight")
        plt.close(fig)
        size_kb = Path(out).stat().st_size / 1024
        tag = f" [{lay_name}]" if layout == "all" else ""
        print(f"  完成{tag}: {out}  ({size_kb:.0f} KB)")
        outputs.append(out)
    if not outputs:
        print("  没有可导出的布局"); sys.exit(1)
    return outputs


def dxf_to_png(src: str, output: str | None = None, dpi: int = 300,
               monochrome: bool = False, layout: str | None = None,
               watermark: str | None = None, only_layer: list[str] | None = None,
               hide_layer: list[str] | None = None) -> list[str]:
    """DXF → PNG 图片。"""
    _require("ezdxf")
    _require("matplotlib")
    plt = _svg_plt()

    doc, _ = _load_doc_checked(src)
    _fix_cjk_fonts(doc)
    if only_layer or hide_layer:
        _filter_layers(doc, only_layer, hide_layer)
    out_base = _out(src, ".png", output)
    print(f"  DXF → PNG: {src}")

    outputs = []
    for lay_name in _resolve_layouts(doc, layout):
        lay = doc.layout(lay_name)
        if len(lay) == 0:
            print(f"  [WARN] 布局 {lay_name} 没有实体，跳过")
            continue
        out = out_base if lay_name == "Model" and not layout == "all" else str(
            Path(out_base).with_name(f"{Path(out_base).stem}_{lay_name}{Path(out_base).suffix}"))
        fig, ax = _render_layout_to_ax(doc, lay, monochrome)
        if watermark:
            _add_watermark(fig, watermark)
        fig.savefig(_ensure_parent(out), format="png", dpi=dpi,
                    facecolor="#FFFFFF", bbox_inches="tight")
        plt.close(fig)
        size_kb = Path(out).stat().st_size / 1024
        tag = f" [{lay_name}]" if layout == "all" else ""
        print(f"  完成{tag}: {out}  ({size_kb:.0f} KB)")
        outputs.append(out)
    if not outputs:
        print("  没有可导出的布局"); sys.exit(1)
    return outputs


def _aci_hex(aci: int) -> str:
    """ACI 1-9 → 标准近似 hex（yellow 免冲突用 slightly darker），0/超界 → 灰。"""
    table = {0: "#808080", 1: "#FF0000", 2: "#FFFF00", 3: "#00C853", 4: "#00B0FF",
             5: "#0000FF", 6: "#FF00FF", 7: "#333333", 8: "#90A4AE", 9: "#8BC34A"}
    return table.get(aci, "#808080")


def _dxf_info_html(info: dict, out: str) -> str:
    """体检结果转一页自包含 HTML（无外链、无脚本，邮件/工单可直接粘）。"""
    ltypes = info.get("entity_types", {})
    rows_layers = "".join(
        f"<tr><td><span style='display:inline-block;width:14px;height:14px;"
        f"background:{_aci_hex(m['color'])};border:1px solid #bbb;margin-right:6px;"
        f"vertical-align:middle'></span>{name}</td><td>{m['color']}</td>"
        f"<td>{m['entities']}</td></tr>"
        for name, m in sorted(info.get("layers", {}).items(),
                              key=lambda x: -x[1]["entities"]))
    rows_types = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>"
                         for k, v in list(ltypes.items())[:10])
    cjk = info.get("cjk_styles_need_mapping") or []
    cjk_html = (f"<p style='color:#B26A00'>含中文文字，以下样式缺中文字体（转换时会自动映射）：<b>"
                f"{'、'.join(cjk[:8])}</b> 等 {len(cjk)} 个样式</p>") if cjk \
        else "<p style='color:#2E7D32'>未检测到中文缺字体风险。</p>"
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<title>DXF 体检 · {info.get('file', '')}</title>
<style>
body {{ font-family: "Microsoft YaHei", sans-serif; margin: 24px; color: #24303c }}
table {{ border-collapse: collapse; margin: 8px 0 }}
td, th {{ border: 1px solid #cbd5df; padding: 4px 10px; text-align: left }}
th {{ background: #eef3f8 }}
h2 {{ font-size: 17px; margin: 18px 0 4px }}
.k {{ color: #6b7a89; font-size: 12px }}
</style></head><body>
<h1>DXF 体检报告</h1>
<p class="k">由 cad-drawing-convert dxfinfo 生成 · 数据口径以当次解析为准</p>
<table><tr><th>版本</th><td>{info.get('version', '?')}</td></tr>
<tr><th>布局</th><td>{'、'.join(info.get('layouts', []))}（{len(info.get('layouts', []))} 个）</td></tr>
<tr><th>实体总数</th><td>{info.get('total_entities', 0)}</td></tr>
<tr><th>文件</th><td>{info.get('file', '')}</td></tr></table>
<h2>实体类型 Top10</h2><table>{rows_types}</table>
<h2>图层（按实体数排序）</h2>
<table><tr><th>图层</th><th>ACI 色</th><th>实体数</th></tr>{rows_layers}</table>
<h2>中文字体风险</h2>{cjk_html}
</body></html>"""
    _ensure_parent(out)
    Path(out).write_text(html, encoding="utf-8")
    print(f"  HTML 报告: {out}")
    return out


def dxf_info(src: str, as_json: bool = False, html_out: str | None = None) -> dict:
    """DXF 体检：版本/布局/图层/实体统计。转换前决策用。--json 供脚本消费。"""
    _require("ezdxf")
    doc, _ = _load_doc_checked(src)
    if not as_json:
        print(f"  体检: {src}")

    from collections import Counter
    info = {"file": src}
    try:
        info["version"] = doc.dxfversion
    except Exception:
        info["version"] = "?"
    info["layouts"] = doc.layout_names()

    layer_entities = Counter()
    type_counter = Counter()
    total = 0
    for lay_name in doc.layout_names():
        lay = doc.layout(lay_name)
        for e in lay:
            total += 1
            type_counter[e.dxftype()] += 1
            layer_entities[e.dxf.layer] += 1

    layers = {ly.dxf.name: {"color": ly.color, "entities": layer_entities.get(ly.dxf.name, 0)}
              for ly in doc.layers}
    info["total_entities"] = total
    info["entity_types"] = dict(type_counter.most_common(10))
    info["layers"] = layers

    # 中文字体风险
    cjk_risk = []
    try:
        texts = list(doc.modelspace().query("TEXT MTEXT ATTRIB ATTDEF"))
        if any(_CJK_RE.search(e.dxf.get("text", "") or "") for e in texts):
            cjk_risk = [s.dxf.name for s in doc.styles
                        if not any(k in (s.dxf.font or "").lower()
                                   for k in ("sim", "msyh", "gbcbig", "hei", "kai", "song", "fang"))]
    except Exception:
        pass
    info["cjk_styles_need_mapping"] = cjk_risk

    if as_json:
        print(json.dumps(info, ensure_ascii=False, indent=2))
        if html_out:
            _dxf_info_html(info, html_out)
            print(f"  HTML 报告: {html_out}")
        return info

    print(f"  版本: {info['version']}  布局: {len(info['layouts'])}  实体总数: {total}")
    print(f"  实体类型Top10: {info['entity_types']}")
    print(f"  图层 {len(layers)} 个:")
    for name, meta in sorted(layers.items(), key=lambda x: -x[1]['entities'])[:15]:
        print(f"    {name}: 色{meta['color']}, {meta['entities']} 实体")
    if len(layers) > 15:
        print(f"    ... 其余 {len(layers)-15} 个")
    if cjk_risk:
        print(f"  [INFO] 含中文文字，以下样式缺中文字体（转 PDF 时会自动映射）: {cjk_risk[:5]}")
    if html_out:
        _dxf_info_html(info, html_out)
    return info


def _entity_signature(e) -> str | None:
    """实体几何签名：类型 + 关键坐标取整（容差 1e-4）。

    用于两版图纸 diff。文字实体带内容，圆/弧带圆心半径。
    返回 None = 无法稳定签名（跳过对比，如 DIMENSION 子类型复杂）。
    """
    t = e.dxftype()
    try:
        if t == "LINE":
            s, en = e.dxf.start, e.dxf.end
            key = (round(s.x, 3), round(s.y, 3), round(en.x, 3), round(en.y, 3))
            return f"{t}:{key}"
        elif t == "CIRCLE":
            c = e.dxf.center
            key = (round(c.x, 3), round(c.y, 3), round(e.dxf.radius, 3))
            return f"{t}:{key}"
        elif t == "ARC":
            c = e.dxf.center
            key = (round(c.x, 3), round(c.y, 3), round(e.dxf.radius, 3),
                   round(e.dxf.start_angle, 2), round(e.dxf.end_angle, 2))
            return f"{t}:{key}"
        elif t == "LWPOLYLINE":
            pts = tuple((round(p[0], 3), round(p[1], 3)) for p in e.get_points("xy"))
            key = pts
            return f"{t}:{key}"
        elif t == "POINT":
            loc = e.dxf.location
            key = (round(loc.x, 3), round(loc.y, 3))
            return f"{t}:{key}"
        elif t in ("TEXT", "MTEXT"):
            raw = (e.dxf.get("text", "") or e.text or "").strip()
            if hasattr(e, "dxf") and "insert" in e.dxf.all_existing_dxf_attribs():
                ins = e.dxf.insert
                key = (raw, round(ins.x, 3), round(ins.y, 3))
            else:
                key = (raw,)
            return f"{t}:{key}"
        elif t == "DIMENSION":
            # 1.1.0 前直接跳过（子类型复杂）。现改为：几何锚点坐标 + 实测值记账，
            # 改位置/改测量值都能检出；文字标注内容本身在 text 变更摘要里对账。
            d = e.dxf
            vals = []
            for key in ("defpoint", "defpoint2", "defpoint3",
                        "defpoint4", "defpoint5", "text_midpoint"):
                v = d.get(key)
                if v is not None:
                    vals.append((round(v.x, 3), round(v.y, 3)))
            try:
                m = e.get_measurement()
                if m is not None:
                    vals.append(("m", round(m, 2)))
            except Exception:
                pass
            if not vals:
                return None
            return f"{t}:{tuple(vals)}"
        else:
            return None
    except Exception:
        return None


def dxf_diff(old_src: str, new_src: str, output: str | None = None,
             dpi: int = 200, csv_out: str | None = None) -> dict:
    """两版 DXF 对比：旧版蓝/新版红/共有灰，叠加渲染出对比 PDF + 差异摘要。"""
    _require("ezdxf")
    _require("matplotlib")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf import recover
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.properties import LayoutProperties

    out = _out(old_src, "_对比.pdf", output) if output is None else output
    print(f"  DXF 对比: {old_src}  vs  {new_src}")
    old_doc, _ = _load_doc_checked(old_src)
    new_doc, _ = _load_doc_checked(new_src)

    # 实体签名集
    old_sigs, new_sigs = {}, {}
    for e in old_doc.modelspace():
        s = _entity_signature(e)
        if s:
            old_sigs.setdefault(s, e)
    for e in new_doc.modelspace():
        s = _entity_signature(e)
        if s:
            new_sigs.setdefault(s, e)

    added = sorted(set(new_sigs) - set(old_sigs))     # 新版多出来的
    removed = sorted(set(old_sigs) - set(new_sigs))   # 旧版有新版没了
    common = sorted(set(old_sigs) & set(new_sigs))    # 两边都有
    skipped_old = len(list(old_doc.modelspace())) - len(old_sigs)
    skipped_new = len(list(new_doc.modelspace())) - len(new_sigs)

    summary = {
        "old": old_src, "new": new_src,
        "added": len(added), "removed": len(removed), "unchanged": len(common),
        "added_types": dict(Counter(s.split(":")[0] for s in added)),
        "removed_types": dict(Counter(s.split(":")[0] for s in removed)),
        "skipped_uncomparable": {"old": skipped_old, "new": skipped_new},
    }

    # ── 文字变更单独对账：同一位置（insert 微差容忍）不同内容 = 改字 ──
    def _texts_of(doc):
        pos_raw = {}
        for e in doc.modelspace():
            t = e.dxftype()
            if t not in ("TEXT", "MTEXT"):
                continue
            raw = (e.dxf.get("text", "") or (e.text() if callable(e.text) else e.text) or "").strip()
            ins = e.dxf.get("insert", None) or e.dxf.get("position", None)
            if ins is None or not raw:
                continue
            k = (round(ins.x, 1), round(ins.y, 1))  # 0.1 容差：微动不算改位
            pos_raw[k] = raw
        return pos_raw

    text_changes, text_only_new, text_only_gone = [], [], []
    try:
        old_text, new_text = _texts_of(old_doc), _texts_of(new_doc)
        for k in sorted(set(old_text) & set(new_text)):
            if old_text[k] != new_text[k]:
                text_changes.append((k, old_text[k], new_text[k]))
        for k in sorted(set(new_text) - set(old_text)):
            text_only_new.append((k, new_text[k]))
        for k in sorted(set(old_text) - set(new_text)):
            text_only_gone.append((k, old_text[k]))
    except Exception:
        pass
    summary["text_changes"] = [p[1] for p in text_changes]

    # ── 叠加渲染：直接用 matplotlib 画几何（颜色完全可控）──
    fig = plt.figure(figsize=(16.54, 11.69))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor("#FFFFFF")

    def plot_entity(e, color, lw=1.2, alpha=1.0):
        """单实体画到 ax。支持 LINE/CIRCLE/ARC/LWPOLYLINE/POINT/TEXT。"""
        t = e.dxftype()
        try:
            if t == "LINE":
                s, en = e.dxf.start, e.dxf.end
                ax.plot([s.x, en.x], [s.y, en.y], color=color, lw=lw, alpha=alpha)
            elif t == "CIRCLE":
                import matplotlib.patches as mpatches
                c = e.dxf.center
                ax.add_patch(mpatches.Circle((c.x, c.y), e.dxf.radius, fill=False,
                                             edgecolor=color, lw=lw, alpha=alpha))
            elif t == "ARC":
                import matplotlib.patches as mpatches
                c = e.dxf.center
                ax.add_patch(mpatches.Arc((c.x, c.y), 2 * e.dxf.radius, 2 * e.dxf.radius,
                                          theta1=e.dxf.start_angle, theta2=e.dxf.end_angle,
                                          edgecolor=color, lw=lw, alpha=alpha))
            elif t == "LWPOLYLINE":
                pts = list(e.get_points("xy"))
                if len(pts) >= 2:
                    xs = [p[0] for p in pts]
                    ys = [p[1] for p in pts]
                    if e.closed:
                        xs.append(xs[0]); ys.append(ys[0])
                    ax.plot(xs, ys, color=color, lw=lw, alpha=alpha)
            elif t == "POINT":
                loc = e.dxf.location
                ax.plot([loc.x], [loc.y], ".", color=color, markersize=3, alpha=alpha)
            elif t == "MTEXT":
                ins = e.dxf.insert
                ax.text(ins.x, ins.y, e.plain_text() if hasattr(e, "plain_text") else e.text,
                        fontsize=8, color=color, alpha=alpha)
            elif t == "SOLID":
                pts = [e.dxf.get(k) for k in ("vtx0", "vtx1", "vtx2", "vtx3") if e.dxf.get(k)]
                if len(pts) >= 3:
                    import matplotlib.patches as mpatches
                    xy = [(p.x, p.y) for p in pts]
                    ax.add_patch(mpatches.Polygon(xy, closed=True, fill=False,
                                                  edgecolor=color, lw=lw, alpha=alpha))
            elif t == "DIMENSION":
                # 炸开成基元按同色画（标注的几何即变更本体）；匿名块缺失时退化为锚点标记
                try:
                    ve_list = list(e.virtual_entities())
                except Exception:
                    ve_list = None
                if ve_list:
                    for ve in ve_list:
                        if ve.dxftype() == "MTEXT":
                            continue  # 标注文字内容在文字摘要里对账，避免红蓝叠字
                        plot_entity(ve, color, lw=lw * 0.8, alpha=alpha)
                else:
                    dp = e.dxf.get("defpoint")
                    if dp is not None:
                        ax.plot([dp.x], [dp.y], "x", color=color, markersize=6, alpha=alpha)
            elif t == "TEXT":
                ins = e.dxf.insert
                ax.text(ins.x, ins.y, e.dxf.text, fontsize=8, color=color, alpha=alpha)
        except Exception:
            pass

    def plot_by_sigs(doc, sigs, color, lw=1.2, alpha=1.0):
        for e in doc.modelspace():
            s = _entity_signature(e)
            if s is not None and s in sigs:
                plot_entity(e, color, lw, alpha)

    # 顺序: 灰(共有,弱化) -> 蓝(删除) -> 红(新增)
    plot_by_sigs(old_doc, set(common), "#999999", lw=1.0, alpha=0.7)
    plot_by_sigs(old_doc, set(removed), "#1565C0", lw=1.6)
    plot_by_sigs(new_doc, set(added), "#D32F2F", lw=1.6)

    ax.autoscale()
    ax.set_aspect("equal")
    out = _ensure_parent(out)
    fig.savefig(out, dpi=dpi, bbox_inches="tight", facecolor="#FFFFFF", format="pdf")
    plt.close(fig)

    size_kb = Path(out).stat().st_size / 1024
    print(f"  差异摘要:")
    print(f"    新增(红): {len(added)}  {summary['added_types']}")
    print(f"    删除(蓝): {len(removed)}  {summary['removed_types']}")
    print(f"    未变(灰): {len(common)}")
    if text_changes:
        print(f"    文字变更(同位置改内容): {len(text_changes)} 处，前 10 处:")
        for k, o, n in text_changes[:10]:
            print(f"      ({k[0]:.0f},{k[1]:.0f}) 「{o[:24]}」→「{n[:24]}」")
    if text_only_new:
        print(f"    新增文字: {len(text_only_new)} 处  新删文字: {len(text_only_gone)} 处"
              + (f"（清单见 --csv 导出）" if csv_out else ""))
    if skipped_old or skipped_new:
        print(f"    [INFO] 无法对比的实体: 旧{skipped_old} 新{skipped_new}")
    if csv_out:
        import csv as _csv
        _ensure_parent(csv_out)
        with open(csv_out, "w", newline="", encoding="utf-8-sig") as f:
            w = _csv.writer(f)
            w.writerow(["变更类型", "位置x", "位置y", "旧内容", "新内容"])
            for k, o, n in text_changes:
                w.writerow(["文字变更", f"{k[0]:.0f}", f"{k[1]:.0f}", o, n])
            for k, v in text_only_new:
                w.writerow(["新增文字", f"{k[0]:.0f}", f"{k[1]:.0f}", "", v])
            for k, v in text_only_gone:
                w.writerow(["删除文字", f"{k[0]:.0f}", f"{k[1]:.0f}", v, ""])
            for s in added:
                w.writerow(["新增实体(几何)", "", "", "", s.split(":")[0]])
            for s in removed:
                w.writerow(["删除实体(几何)", "", "", "", s.split(":")[0]])
        print(f"  变更清单 CSV: {csv_out}")
    print(f"  完成: {out}  ({size_kb:.0f} KB)")
    summary["output"] = out
    return summary


def dxf_batch_pdf(input_dir: str, output_dir: str | None = None,
                  dpi: int = 300, monochrome: bool = False,
                  layout: str | None = None, paper: str | None = None,
                  watermark: str | None = None,
                  only_layer: list[str] | None = None,
                  hide_layer: list[str] | None = None) -> list[str]:
    """目录下所有 DXF/DWG 批量转 PDF。跳过已转换（输出存在且比源新）的文件。

    watermark/图层过滤与其余选项逐张透传——SKILL 承诺"批量+水印直接组合用"，
    旧版本参数在这里被丢弃（1.2.0 修）。注意：增量跳过不感知选项变化，
    同目录换水印重跑时请改输出目录或先清 pdf_out。"""
    src_dir = Path(input_dir)
    if not src_dir.is_dir():
        print(f"  目录不存在: {input_dir}")
        sys.exit(1)
    dxf_files = sorted(list(src_dir.glob("*.dxf")) + list(src_dir.glob("*.dwg")))
    if not dxf_files:
        print(f"  目录下没有 DXF/DWG 文件: {input_dir}")
        sys.exit(1)

    out_dir = Path(output_dir) if output_dir else src_dir / "pdf_out"
    out_dir.mkdir(parents=True, exist_ok=True)

    outputs, failed, skipped = [], [], 0
    for f in dxf_files:
        out_path = str(out_dir / (f.stem + ".pdf"))
        if Path(out_path).exists() and Path(out_path).stat().st_mtime >= f.stat().st_mtime:
            print(f"  [SKIP] {f.name} (已转换)")
            skipped += 1
            continue
        try:
            r = dxf_to_pdf(str(f), out_path, dpi=dpi,
                           monochrome=monochrome, layout=layout, paper=paper,
                           watermark=watermark, only_layer=only_layer,
                           hide_layer=hide_layer)
            outputs.append(r)
        except KeyboardInterrupt:
            print("\n  已中断")
            sys.exit(130)
        except SystemExit:
            # 单个文件的硬错误（如 DWG 无 ODA）记为失败，继续跑其余文件
            print(f"  [FAIL] {f.name} (见上方原因)")
            failed.append(f.name)
        except Exception as e:
            print(f"  [FAIL] {f.name}: {e}")
            failed.append(f.name)

    print(f"  批量完成: 成功 {len(outputs)} / 跳过 {skipped} / 失败 {len(failed)}")
    if failed:
        print(f"  失败清单: {failed}")
    return outputs


# ──────────────────────────── 图纸交付包（一键流） ────────────────────────────

def _convert_dir_sheets(input_dir: str, tmp_dir: str, dpi: int = 300,
                        monochrome: bool = False, paper: str | None = None,
                        watermark: str | None = None) -> tuple[list[str], list[str]]:
    """目录下 DXF/DWG 全部转 PDF 到 tmp_dir（不跳过、无增量语义）。返回 (成功清单, 失败名清单)。"""
    src_dir = Path(input_dir)
    dxf_files = sorted(list(src_dir.glob("*.dxf")) + list(src_dir.glob("*.dwg")))
    sheets: list[str] = []
    failed: list[str] = []
    for f in dxf_files:
        out_pdf = str(Path(tmp_dir) / (f.stem + ".pdf"))
        try:
            sheets.append(dxf_to_pdf(str(f), out_pdf, dpi=dpi, monochrome=monochrome,
                                     paper=paper, watermark=watermark))
        except SystemExit:
            print(f"  [FAIL] {f.name} (见上方原因)")
            failed.append(f.name)
        except Exception as e:
            print(f"  [FAIL] {f.name}: {e}")
            failed.append(f.name)
    return sheets, failed


def _stamp_footer(src_pdf: str, out_pdf: str, footer_map: list[str]) -> None:
    """每页左下角盖「图名 · 第 i 页 / 共 n 页」。pymupdf 内置中文（china-s）免字体安装。"""
    _require("pymupdf")
    import pymupdf
    doc = pymupdf.open(src_pdf)
    n = len(doc)
    for i, page in enumerate(doc):
        text = f"{footer_map[i]} · 第 {i + 1} 页 / 共 {n} 页"
        page.insert_text((18, page.rect.height - 10), text,
                         fontname="china-s", fontsize=8,
                         color=(0.35, 0.35, 0.35))
    doc.save(out_pdf, garbage=3, deflate=True)
    doc.close()


def pack_deliverable(input_dir: str, output: str | None = None,
                     dpi: int = 300, monochrome: bool = False,
                     paper: str | None = None, watermark: str | None = None,
                     footer: bool = True) -> str:
    """图纸交付包一键流：目录 DXF/DWG → 批量转 PDF（黑白/纸张/水印可选）
    → 按文件名排序合并为单 PDF（自动书签）→ 每页盖「图名 · 页码」页脚。

    产物即交付：一张 PDF 发出去，接图的人不用再翻目录；转不出图的文件如实列 [FAIL]，
    不静默吞。注意：DWG 走 ODA 的机器限制与单张转换一致；只吃 DXF/DWG，PDF 混在目录里会被忽略。
    """
    src_dir = Path(input_dir)
    if not src_dir.is_dir():
        print(f"  目录不存在: {input_dir}")
        sys.exit(1)
    if not list(src_dir.glob("*.dxf")) and not list(src_dir.glob("*.dwg")):
        print(f"  目录下没有 DXF/DWG 文件: {input_dir}")
        sys.exit(1)
    if output is None:
        output = str(src_dir / f"{src_dir.name}_交付包.pdf")
    _ensure_parent(output)

    tmp_dir = Path(tempfile.mkdtemp(prefix="cadpack_"))
    try:
        print(f"  交付包 (1/2) 逐张转 PDF → {tmp_dir.name}/")
        sheets, failed = _convert_dir_sheets(input_dir, str(tmp_dir), dpi=dpi,
                                             monochrome=monochrome, paper=paper,
                                             watermark=watermark)
        if not sheets:
            print("  没有成功转换出任何图纸，交付包中止")
            sys.exit(1)

        print(f"  交付包 (2/2) 合并 + 页脚: {len(sheets)} 张")
        tmp_merged = str(tmp_dir / "_merged.pdf")
        pdf_merge(sheets, tmp_merged, bookmarks=True)
        if footer:
            # 页 -> 图名映射（按转换产物逐份页数展开；单布局一张，--多页也安全）
            footer_map: list[str] = []
            _require("pymupdf")
            import pymupdf
            for p in sheets:
                doc = pymupdf.open(p)
                footer_map += [Path(p).stem] * len(doc)
                doc.close()
            _stamp_footer(tmp_merged, output, footer_map)
        else:
            Path(tmp_merged).replace(output)
        print(f"  交付包完成: {output} ({len(sheets)} 张图"
              + (f"，失败 {len(failed)} 份: {failed}" if failed else "") + ")")
        return output
    finally:
        # 任何路径（含中断/异常）都清临时架，中途产物不遗留在 %TEMP%
        try:
            for p in (sheets or []) + [str(tmp_dir / "_merged.pdf")]:
                Path(p).unlink(missing_ok=True)
            tmp_dir.rmdir()
        except OSError:
            pass


# ──────────────────────────── 拼版打印（pdf_impose） ────────────────────────────

_PAPER_MM = {  # 纠正习惯口径：宽 W ≥ 高 H，设计取"宽×高"
    "A1": (841, 594), "A2": (594, 420), "A3": (420, 297), "A4": (297, 210),
}


def _shelf_pack(cells: list[dict], usable_w: float, usable_h: float,
                gutter: float) -> list[tuple[dict, float, float, float, int]]:
    """货架排样：同比例缩放一页，行内并排放，行按最高件计高。
    返回 [(cell, x_pt, y_pt, scale, sheet_page_no)]；cell 含 page 宽高(pt)。"""
    pages = sorted(cells, key=lambda c: (-c["h"], -c["w"]))  # 高的先排，减少行空隙
    placements = []
    sheet = 1
    row_y, x = 0.0, 0.0
    row_h = 0.0
    for pg in pages:
        scale = min(1.0, usable_h / pg["h"], usable_w / pg["w"])
        w, h = pg["w"] * scale, pg["h"] * scale
        if x > 0 and x + w > usable_w + 0.1:  # 该行放不下 → 换行
            row_y += row_h + gutter
            x, row_h = 0.0, 0.0
        if h > usable_h + 0.1 and row_h > 0:
            sheet += 1  # 单件超过整页（不死人：cap 在 usable_h）
            row_y, x, row_h = 0.0, 0.0, 0.0
        row_h = max(row_h, h)
        placements.append((pg, gutter + x, row_y, scale, sheet))
        x += w + gutter
        if x + gutter > usable_w:  # 换行预备
            row_y += row_h + gutter
            x, row_h = 0.0, 0.0
        if row_y + row_h > usable_h + 0.1:  # 该页装满 → 开新页
            sheet += 1
            row_y, x, row_h = 0.0, 0.0, 0.0
            row_h = max(row_h, h)
    return placements


def pdf_impose(input_dir: str, output: str | None = None, paper: str = "A1",
               margin_mm: float = 10, gutter_mm: float = 5,
               dpi: int = 300, monochrome: bool = False,
               watermark: str | None = None) -> str:
    """多图拼版打印：目录内 DXF/DWG/PDF 拼到大纸张（A1/A2），
    按货架排样省纸，格上标注小字图名，产出多页 PDF。

    DXF/DWG 自动先转 PDF（复用 pack 的转换链，黑白/水印参数照传）；
    目录内现成 PDF 直接吃。打印前建议先用 dxfinfo/肉眼确认单图方向，
    拼版不做逐页旋转（横竖混排会留缝但不会重叠）。"""
    src_dir = Path(input_dir)
    if not src_dir.is_dir():
        print(f"  目录不存在: {input_dir}")
        sys.exit(1)
    paper = paper or "A1"  # dxf2pdf 的 paper=None 表示"按布局尺寸"，拼版必须有确定纸张
    if paper not in _PAPER_MM:
        print(f"  不支持的纸张: {paper}（可选 {'/'.join(_PAPER_MM)}）")
        sys.exit(1)
    W_mm, H_mm = _PAPER_MM[paper]
    W, H = W_mm * 72 / 25.4, H_mm * 72 / 25.4  # mm → pt
    margin, gutter = margin_mm * 72 / 25.4, gutter_mm * 72 / 25.4
    usable_w, usable_h = W - 2 * margin, H - 2 * margin

    if output is None:
        output = str(src_dir / f"{src_dir.name}_拼版_{paper}.pdf")
    _ensure_parent(output)

    tmp_dir = Path(tempfile.mkdtemp(prefix="cadimp_"))
    pdfs: list[str] = []
    opened: dict[str, object] = {}
    sheet_docs: dict[int, object] = {}
    out_doc_ref = None
    try:
        sheets, failed = _convert_dir_sheets(input_dir, str(tmp_dir), dpi=dpi,
                                             monochrome=monochrome, paper=paper,
                                             watermark=watermark)
        pdfs.extend(sheets)
        # 目录里现成的 PDF 直接并入
        pdfs.extend(sorted(str(p) for p in src_dir.glob("*.pdf")))
        pdfs = [s for s in pdfs if Path(s).is_file()]
        if not pdfs:
            print("  目录下没有可拼的 DXF/DWG/PDF 文件")
            sys.exit(1)
        if failed:
            print(f"  [FAIL] 转换失败清单: {failed}")

        # 收集页格
        _require("pymupdf")
        import pymupdf
        cells: list[dict] = []
        for p in pdfs:
            _d = opened.get(p) or pymupdf.open(p)
            opened[p] = _d
            for pno in range(len(_d)):
                rect = _d[pno].rect
                cells.append({"src": p, "pno": pno, "w": rect.width,
                              "h": rect.height,
                              "name": f"{Path(p).stem}" + (f"({pno+1})" if len(_d) > 1 else "")})
        if not cells:
            print("  目录下的 PDF 全是空文档")
            sys.exit(1)
        print(f"  拼版: {len(cells)} 页 → {paper}（边距 {margin_mm}mm / 拼缝 {gutter_mm}mm）")

        placements = _shelf_pack(cells, usable_w, usable_h, gutter)
        book_map: list[tuple[str, int]] = []  # (图名, 0-based 页)
        max_sheet = max((pl[4] for pl in placements), default=1)
        for i in range(1, max_sheet + 1):
            sheet_docs[i] = pymupdf.open()
        for pg, x, y, scale, sheet in placements:
            _d = opened[pg["src"]]
            w, h = pg["w"] * scale, pg["h"] * scale
            doc_s = sheet_docs[sheet]
            page = doc_s.new_page(width=W, height=H)
            rect = pymupdf.Rect(margin + x, H - margin - y - h,
                                margin + x + w, H - margin - y)
            page.show_pdf_page(rect, _d, pg["pno"])
            page.insert_text((rect.x0, rect.y1 + 9 if rect.y1 + 10 < H else rect.y1 - 4),
                             pg["name"], fontsize=6.5, color=(0.4, 0.4, 0.4))
            book_map.append((pg["name"], sheet - 1))

        out_doc = pymupdf.open()
        for i in sorted(sheet_docs):
            out_doc.insert_pdf(sheet_docs[i])
        out_doc_ref = out_doc
        out_doc.set_toc([[1, name, pno + 1] for name, pno in book_map])
        out_doc.save(output, garbage=3, deflate=True)
        print(f"  拼版完成: {output}  "
              f"({len(cells)} 页 → {max_sheet} 张 {paper}）"
              + (f"，失败 {len(failed)} 份" if failed else ""))
        return output
    finally:
        # 句柄全部关闭再清临时架（Windows 下开着句柄删文件会失败）
        for d in list(opened.values()) + list(sheet_docs.values()):
            try:
                d.close()
            except Exception:
                pass
        if out_doc_ref is not None:
            try:
                out_doc_ref.close()
            except Exception:
                pass
        try:
            import shutil
            shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception:
            pass


# ──────────────────────────── office → pdf ────────────────────────────

def _libreoffice_convert(src: str, out_dir: str) -> bool:
    candidates = [
        "soffice",
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/usr/bin/soffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ]
    for cmd in candidates:
        if cmd != "soffice" and not Path(cmd).exists():
            continue
        try:
            result = subprocess.run(
                [cmd, "--headless", "--convert-to", "pdf",
                 "--outdir", out_dir, src],
                capture_output=True, text=True, timeout=120,
                encoding="utf-8", errors="replace",
            )
            if result.returncode == 0:
                return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
    return False


def _docx2pdf_convert(src: str, out_path: str) -> bool:
    try:
        from docx2pdf import convert
        convert(src, out_path)
        return True
    except Exception:
        return False


def office_to_pdf(src: str, output: str | None = None) -> str:
    """Word/Excel/PPT → PDF。优先 MS Office COM，次选 LibreOffice。"""
    _check_src(src)
    out = _out(src, ".pdf", output)
    out_dir = str(Path(out).parent)
    src_abs = str(Path(src).resolve())

    print(f"  转换: {src} → {out}")

    if _docx2pdf_convert(src_abs, out):
        print(f"  完成(MS Office): {out}")
        return out

    if _libreoffice_convert(src_abs, out_dir):
        auto_out = Path(out_dir) / (Path(src).stem + ".pdf")
        if auto_out != Path(out) and auto_out.exists():
            if Path(out).exists():
                Path(out).unlink()
            auto_out.rename(out)
        print(f"  完成(LibreOffice): {out}")
        return out

    print("  转换失败: office2pdf 需要本机安装 MS Office 或 LibreOffice")
    print("  LibreOffice 免费下载: https://www.libreoffice.org/download/")
    sys.exit(1)


# ──────────────────────────── pdf 系列 ────────────────────────────

def pdf_to_word(src: str, output: str | None = None, password: str | None = None) -> str:
    _check_src(src)
    _require("pdf2docx")
    from pdf2docx import Converter
    out = _out(src, ".docx", output)
    print(f"  转换中: {src} → {out}")
    cv = Converter(src, password=password)
    try:
        cv.convert(out, start=0, end=None)
    except Exception as e:
        msg = str(e)
        if "password" in msg.lower() or "encrypt" in msg.lower():
            raise ValueError("PDF 是加密的且密码不对/未提供——用 --password 传打开密码") from e
        raise
    cv.close()
    print(f"  完成: {out}")
    return out


def pdf_to_txt(src: str, output: str | None = None, password: str | None = None) -> str:
    _check_src(src)
    _require("pymupdf")
    import pymupdf
    out = _out(src, ".txt", output)
    doc = pymupdf.open(src)
    _pymupdf_auth(doc, password)
    lines = []
    for i, page in enumerate(doc):
        text = page.get_text()
        if text.strip():
            lines.append(f"=== 第 {i+1} 页 ===\n{text}")
    n = len(doc)
    doc.close()
    Path(out).write_text("\n\n".join(lines), encoding="utf-8")
    print(f"  共提取 {n} 页，输出: {out}")
    return out


def pdf_to_images(src: str, output_dir: str | None = None,
                  dpi: int = 150, fmt: str = "png",
                  password: str | None = None) -> list[str]:
    _check_src(src)
    _require("pymupdf")
    import pymupdf
    out_dir = Path(output_dir) if output_dir else Path(src).parent / (Path(src).stem + "_images")
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(src)
    _pymupdf_auth(doc, password)
    paths = []
    mat = pymupdf.Matrix(dpi / 72, dpi / 72)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=mat)
        img_path = out_dir / f"page_{i+1:03d}.{fmt}"
        pix.save(str(img_path))
        paths.append(str(img_path))
        print(f"  第 {i+1}/{len(doc)} 页 → {img_path.name}")
    doc.close()
    print(f"  完成，共 {len(paths)} 张图片保存到: {out_dir}")
    return paths


def pdf_to_ppt(src: str, output: str | None = None, dpi: int = 150,
               password: str | None = None) -> str:
    _check_src(src)
    _require("pymupdf")
    _require("pptx", "python-pptx")
    import pymupdf
    from pptx import Presentation
    from pptx.util import Inches
    from io import BytesIO

    out = _out(src, ".pptx", output)
    doc = pymupdf.open(src)
    _pymupdf_auth(doc, password)
    prs = Presentation()
    prs.slide_width = Inches(11.69)
    prs.slide_height = Inches(8.27)
    blank_layout = prs.slide_layouts[6]
    mat = pymupdf.Matrix(dpi / 72, dpi / 72)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=mat)
        img_bytes = BytesIO(pix.tobytes("png"))
        slide = prs.slides.add_slide(blank_layout)
        slide.shapes.add_picture(img_bytes, 0, 0,
                                 width=prs.slide_width, height=prs.slide_height)
        print(f"  第 {i+1}/{len(doc)} 页")
    doc.close()
    prs.save(out)
    print(f"  完成: {out}")
    return out


def pdf_to_xlsx(src: str, output: str | None = None, password: str | None = None) -> str:
    """PDF 原生表格 → Excel。仅矢量 PDF 有效；扫描件请用 AI 多模态读图。"""
    _check_src(src)
    _require("pdfplumber")
    _require("openpyxl")
    import pdfplumber
    from openpyxl import Workbook

    out = _out(src, ".xlsx", output)
    tables_found = 0
    wb = Workbook()
    wb.remove(wb.active)

    with pdfplumber.open(src, password=password) as pdf:
        for page_num, page in enumerate(pdf.pages):
            for t_idx, table in enumerate(page.extract_tables()):
                if len(table) < 2:  # 至少 2 行才算表格
                    continue
                tables_found += 1
                base = f"第{page_num+1}页_表{t_idx+1}"
                sheet_name = base
                n = 2
                while sheet_name in wb.sheetnames:  # sheet 名去重(31字符上限内)
                    suffix = f"_{n}"
                    sheet_name = base[:31 - len(suffix)] + suffix
                    n += 1
                ws = wb.create_sheet(sheet_name)
                for row in table:
                    ws.append([str(c) if c is not None else "" for c in row])

    if tables_found == 0:
        print("  未检测到原生表格。若为扫描件，请让 AI 直接读图提取。")
        sys.exit(1)

    wb.save(out)
    print(f"  完成: {out}  ({tables_found} 个表格)")
    return out


def images_to_pdf(srcs: list[str], output: str | None = None) -> str:
    _require("PIL", "Pillow")
    from PIL import Image, ImageOps
    if not srcs:
        raise ValueError("未提供图片文件")
    valid = []
    for p in srcs:
        if Path(p).is_file():
            valid.append(p)
        else:
            print(f"  [WARN] 文件不存在，已跳过: {p}")
    if not valid:
        print("  没有有效的图片文件")
        sys.exit(1)
    srcs = valid
    imgs = []
    for p in srcs:
        try:
            img = Image.open(p)
            # EXIF 方向标记（手机竖拍）先转正再合成，避免成品里横躺
            img = ImageOps.exif_transpose(img).convert("RGB")
        except Exception as e:
            print(f"  [WARN] 跳过无法读取的图片 {Path(p).name}: {e}")
            continue
        imgs.append(img)
        print(f"  添加: {Path(p).name}")
    if not imgs:
        print("  剩余可用图片为 0 张，中止")
        sys.exit(1)
    out = output or "合并图片.pdf"
    print(f"  合并 {len(imgs)} 张图片 → {out}")
    first = imgs[0]
    rest = imgs[1:] if len(imgs) > 1 else []
    first.save(out, save_all=True, append_images=rest)
    print(f"  完成: {out}")
    return out


def txt_to_pdf(src: str, output: str | None = None,
               font_size: int = 12, margin: int = 50) -> str:
    _check_src(src)
    _require("reportlab")
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    out = _out(src, ".pdf", output)
    text = Path(src).read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    font_name = "Helvetica"
    font_candidates = _cjk_font_candidates() + [_find_cjk_font()]
    seen_fp = set()
    for fp in font_candidates:
        if not fp or str(fp) in seen_fp or not Path(fp).is_file():
            continue
        seen_fp.add(str(fp))
        for ttf_kwargs in ({}, {"subfontIndex": 0}):
            try:
                pdfmetrics.registerFont(TTFont("CJK", str(fp), **ttf_kwargs))
                font_name = "CJK"
                break
            except Exception:
                continue
        if font_name == "CJK":
            break
    if font_name == "Helvetica":
        # 无字体文件的极简 Linux 环境兜底：reportlab 内置 CJK CID 字体（无需外部字体文件）
        try:
            from reportlab.pdfbase.cidfonts import UnicodeCIDFont
            pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
            font_name = "STSong-Light"
        except Exception:
            font_name = "Helvetica"
    if font_name == "Helvetica":
        print("  [WARN] 未找到中文字体且 CID 兜底失败，中文可能显示为方块（可设 CAD_CJK_FONT 指定字体文件）")

    page_w, page_h = A4
    line_height = font_size * 1.5
    usable_h = page_h - 2 * margin
    usable_w = page_w - 2 * margin
    lines_per_page = int(usable_h / line_height)

    c = canvas.Canvas(out, pagesize=A4)
    c.setFont(font_name, font_size)

    def _wrap(line: str):
        """按字面宽度折行（stringWidth 对 CJK 按全宽算），不做静默截断。"""
        if c.stringWidth(line, font_name, font_size) <= usable_w:
            return [line]
        parts, cur = [], ""
        for ch in line:
            if c.stringWidth(cur + ch, font_name, font_size) > usable_w:
                parts.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            parts.append(cur)
        return parts or [""]

    y = page_h - margin
    npages, done = 1, 0
    for line in lines:
        segs = _wrap(line)
        for seg in segs:
            if done and done % lines_per_page == 0:
                c.showPage()
                c.setFont(font_name, font_size)
                y = page_h - margin
                npages += 1
            c.drawString(margin, y, seg)
            y -= line_height
            done += 1
    c.save()
    print(f"  完成: {out}  ({len(lines)} 行 → {npages} 页)")
    return out


# ──────────────────────────── pdf 合并/拆分/提取 ────────────────────────────

def pdf_merge(pdf_paths: list[str], output: str, bookmarks: bool = True,
              password: str | None = None) -> str:
    """合并 PDF。bookmarks=True 时按源文件名生成书签（大纲），长文档导航用。
    password: 全部输入同一打开密码（如均为 pdfencrypt 产物）；个别加密会先统一解密。"""
    _require("pypdf")
    from pypdf import PdfReader, PdfWriter
    valid = [p for p in pdf_paths if Path(p).is_file()]
    skipped = len(pdf_paths) - len(valid)
    if skipped:
        print(f"  [WARN] 跳过 {skipped} 个不存在的文件")
    if not valid:
        raise FileNotFoundError("没有有效的 PDF 文件可合并")
    _ensure_parent(output)
    writer = PdfWriter()
    merged, bad = [], []
    for p in valid:
        try:
            reader = PdfReader(p)
            _auth_reader(reader, password)
            # 惰性解析陷阱: PdfReader 构造可成功但 append 时才炸（StopIteration）。
            # 预读页数强制完整解析，坏文件在此暴露并被具名跳过
            npages = len(reader.pages)
            if npages == 0:
                # 0 页 PDF 会让 pypdf append 抛 StopIteration，同样具名跳过
                print(f"  [WARN] 跳过 0 页的空 PDF: {Path(p).name}")
                bad.append(Path(p).name)
                continue
        except SystemExit:
            raise
        except Exception as e:
            # 单个坏文件不拖垮整个合并任务：具名上报、继续合其余
            print(f"  [WARN] 跳过损坏/无法读取的 {Path(p).name}: {e}")
            bad.append(Path(p).name)
            continue
        if bookmarks:
            writer.append(reader, outline_item=Path(p).stem)
        else:
            writer.append(reader)
        merged.append(p)
        print(f"  + {Path(p).name}")
    with open(output, "wb") as f:
        writer.write(f)
    bm = " (含书签)" if bookmarks else ""
    print(f"  合并完成{bm}: {output} ({len(merged)} 个文件"
          + (f"，跳过损坏 {len(bad)} 个: {bad}" if bad else "") + ")")
    return output


def pdf_merge_dir(input_dir: str, output: str | None = None,
                  bookmarks: bool = True, password: str | None = None) -> str:
    input_dir = Path(input_dir)
    if not input_dir.is_dir():
        raise NotADirectoryError(f"不是有效目录: {input_dir}")
    if output is None:
        output = str(input_dir / f"合并_{input_dir.name}.pdf")
    # 排除当前输出文件与本目录默认产物名（合并_<目录名>.pdf），避免换输出名重跑时混入历史合并产物
    default_out = (input_dir / f"合并_{input_dir.name}.pdf").resolve()
    excluded = {default_out, Path(output).resolve()}
    files = sorted(p for p in input_dir.glob("*.pdf") if p.resolve() not in excluded)
    if not files:
        raise FileNotFoundError(f"目录下没有可合并的源 PDF 文件（已排除合并产物）: {input_dir}")
    return pdf_merge([str(f) for f in files], output, bookmarks=bookmarks,
                     password=password)


def _copy_outline(reader, writer, page_offset: int, max_page: int) -> int:
    """把 reader 的书签（大纲）拷进 writer，页码平移 page_offset，越界跳过。返回拷贝条数。

    page_offset: 源页码 -> 目标页码的偏移（split 分片为 -start，extract 用 page_map，encrypt 为 0）
    max_page: 目标文档页数上限
    """
    try:
        outline = reader.outline
    except Exception:
        return 0
    count = 0

    def walk(items, parent=None):
        nonlocal count
        for it in items:
            if isinstance(it, list):
                walk(it, last_added[0])
                continue
            try:
                pno = reader.get_destination_page_number(it)
            except Exception:
                continue
            target = pno + page_offset
            if 0 <= target < max_page:
                ref = writer.add_outline_item(it.title, target, parent=parent)
                last_added[0] = ref
                count += 1

    last_added = [None]
    if isinstance(outline, list):
        walk(outline)
    return count


def pdf_split(src: str, output_dir: str | None = None,
              pages_per_file: int = 1, password: str | None = None) -> list[str]:
    _check_src(src)
    _require("pypdf")
    from pypdf import PdfReader, PdfWriter
    reader = PdfReader(src)
    _auth_reader(reader, password)
    total = len(reader.pages)
    if output_dir is None:
        output_dir = str(Path(src).parent)
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    stem = Path(src).stem
    outputs = []
    for start in range(0, total, pages_per_file):
        end = min(start + pages_per_file, total)
        writer = PdfWriter()
        for i in range(start, end):
            writer.add_page(reader.pages[i])
        # 平移书签到本分片
        _copy_outline(reader, writer, -start, end - start)
        part = start // pages_per_file + 1
        parts = (total + pages_per_file - 1) // pages_per_file
        op = str(Path(output_dir) / f"{stem}_part{part:02d}of{parts:02d}.pdf")
        with open(op, "wb") as f:
            writer.write(f)
        outputs.append(op)
        print(f"  + {Path(op).name} (第 {start+1}-{end} 页)")
    print(f"  拆分完成: {total} 页 → {len(outputs)} 个文件")
    return outputs


def pdf_extract(src: str, pages: list[int], output: str | None = None,
                password: str | None = None) -> str:
    """pages 从 1 开始。源文件书签指向被提取页的会保留。"""
    _check_src(src)
    _require("pypdf")
    from pypdf import PdfReader, PdfWriter
    reader = PdfReader(src)
    _auth_reader(reader, password)
    valid_pages = [p for p in pages if 1 <= p <= len(reader.pages)]
    if not valid_pages:
        print(f"  页码全部越界（共 {len(reader.pages)} 页），未生成文件")
        sys.exit(1)
    if output is None:
        output = str(Path(src).with_name(Path(src).stem + "_提取页.pdf"))
    writer = PdfWriter()
    for p in valid_pages:
        writer.add_page(reader.pages[p - 1])
    # 新文档里的页码 = 原页码 - 1 (valid_pages 升序且从1计)
    page_map = {p: idx for idx, p in enumerate(sorted(valid_pages))}
    try:
        outline = reader.outline
    except Exception:
        outline = []

    def walk(items, parent=None):
        for it in items:
            if isinstance(it, list):
                walk(it, last[0])
                continue
            try:
                pno = reader.get_destination_page_number(it)
            except Exception:
                continue
            orig = pno + 1
            if orig in page_map:
                ref = writer.add_outline_item(it.title, page_map[orig], parent=parent)
                last[0] = ref

    last = [None]
    if isinstance(outline, list):
        walk(outline)
    with open(output, "wb") as f:
        writer.write(f)
    skipped = [p for p in pages if p not in valid_pages]
    if skipped:
        print(f"  [WARN] 页码 {skipped} 超出范围(共 {len(reader.pages)} 页)，已跳过")
    print(f"  已提取第 {','.join(map(str, valid_pages))} 页 → {output}")
    return output


def pdf_encrypt(src: str, output: str | None = None,
                user_pw: str | None = None, owner_pw: str | None = None) -> str:
    """PDF 密码保护。user_pw=打开密码；owner_pw=权限密码（写权限位限制修改/打印）。

    说明：owner 密码的权限位（不可修改、不可打印等）由 PDF 阅读器遵守，属于合规
    约束，不是防破解加密；需要强抗篡改请配合文件加密/签名。
    """
    _check_src(src)
    _require("pypdf")
    from pypdf import PdfReader, PdfWriter
    if not user_pw and not owner_pw:
        print("  需要 --user-pw（打开密码）或 --owner-pw（权限密码）至少一个")
        sys.exit(1)
    # AES-256 需要 pypdf 的可选 cryptography 依赖；缺了回退默认算法并如实提示
    algo = "AES-256"
    try:
        import cryptography  # noqa: F401
    except Exception:
        algo = None
        print("  [WARN] 未安装 cryptography（pip install cryptography），"
              "本次回退为默认加密算法（非 AES-256）")
    reader = PdfReader(src)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    _copy_outline(reader, writer, 0, len(reader.pages))

    def _do_encrypt(perms_kw: dict) -> None:
        if user_pw and owner_pw:
            writer.encrypt(user_password=user_pw, owner_password=owner_pw,
                           algorithm=algo, **perms_kw)
        elif user_pw:
            writer.encrypt(user_password=user_pw, algorithm=algo, **perms_kw)
        else:
            # 只给 owner 密码：pypdf 要求 user_password 位置参数必填，
            # 语义上 owner-only 加密的打开密码应留空（任何人可读、权限受限）
            writer.encrypt(user_password="", owner_password=owner_pw,
                           algorithm=algo, **perms_kw)

    # owner 密码生效时写权限位 0：禁止修改/注释/填表/拼页/内容提取/打印
    perms_kw = {"permissions_flag": 0} if owner_pw else {}
    try:
        _do_encrypt(perms_kw)
    except TypeError:
        if perms_kw:
            print("  [WARN] 当前 pypdf 不支持 permissions_flag，"
                  "已退回仅设密码，未写入权限位限制")
            _do_encrypt({})
        else:
            raise
    out = output or str(Path(src).with_name(Path(src).stem + "_加密.pdf"))
    with open(_ensure_parent(out), "wb") as f:
        writer.write(f)
    kind = "打开+权限" if (user_pw and owner_pw) else ("打开" if user_pw else "权限")
    print(f"  已加密({kind}): {out}")
    return out


# ──────────────────────────── CLI ────────────────────────────

COMMANDS = {
    "dxf2pdf":    "DXF(CAD) → PDF (核心；--batch 批量目录；--layout 布局；--paper 纸张)",
    "dxf2svg":    "DXF → SVG 矢量图（无限缩放，网页/文档内嵌）",
    "dxf2png":    "DXF → PNG 图片",
    "dxfinfo":    "DXF 体检：版本/布局/图层/实体统计",
    "dxfdiff":    "两版 DXF 对比：旧蓝/新红/共有灰 叠加渲染 + 差异摘要",
    "office2pdf": "Word/Excel/PPT → PDF",
    "pdf2word":   "PDF → Word(.docx)",
    "pdf2txt":    "PDF → 纯文本",
    "pdf2img":    "PDF → 图片(每页一张)",
    "pdf2ppt":    "PDF → PPT(逐页嵌入)",
    "pdf2xlsx":   "PDF 原生表格 → Excel",
    "img2pdf":    "图片列表 → PDF",
    "txt2pdf":    "文本 → PDF",
    "pdfmerge":   "多个 PDF 合并 (目录路径 或 -i 文件... 或 --directory 目录)",
    "pdfsplit":   "PDF 拆分 (--pages-per-file N，保留书签)",
    "pdfextract": "PDF 抽取指定页 (--pages 1 3 5，书签随页保留)",
    "pdfencrypt": "PDF 密码保护 (--user-pw 打开密码 / --owner-pw 权限密码)",
    "pack":       "图纸交付包一键流: 目录 DXF/DWG → 转单 PDF(书签/页脚/水印，--no-footer 关页脚)",
    "impose":     "多图拼版打印: 目录 DXF/DWG/PDF → A1/A2 拼版 (省纸，格上标图名，自动书签)",
    "doctor":     "工具链就绪体检：逐项列已就绪项与未就绪项（含下一步动作），只读不写文件",
}


def _doctor_readiness() -> dict:
    """A13 工具链就绪体检：readyItems 逐项列证据，notReady 每项给可直接执行的 nextStep。"""
    import importlib.util
    import shutil

    ready_items = []
    not_ready = []

    def check_item(key, label, ok, evidence, next_step):
        if ok:
            ready_items.append({"item": key, "label": label, "evidence": evidence})
        else:
            not_ready.append({"item": key, "label": label, "evidence": evidence, "nextStep": next_step})

    py_ok = sys.version_info >= (3, 10)
    check_item("python", "Python 运行时 (>=3.10)", py_ok,
               "Python %s (%s)" % (sys.version.split()[0], sys.executable),
               "安装 Python 3.10 或更高版本后重跑 python scripts/cad_convert.py doctor")

    deps_plan = [
        ("ezdxf", "DXF 读取与图层解析（dxf2pdf/dxf2svg/dxfinfo）", "pip install -i https://pypi.org/simple ezdxf"),
        ("matplotlib", "DXF 渲染后端（dxf2pdf/dxf2png/dxfdiff）", "pip install -i https://pypi.org/simple matplotlib"),
        ("pypdf", "PDF 合并/拆分/抽页/加密（pdfmerge/pdfsplit 等）", "pip install -i https://pypi.org/simple pypdf"),
        ("fitz", "PDF 渲染与文本层处理（PyMuPDF）", "pip install -i https://pypi.org/simple pymupdf"),
        ("reportlab", "文本转 PDF 与页脚绘制（txt2pdf 等）", "pip install -i https://pypi.org/simple reportlab"),
        ("PIL", "图片读写与转 PDF（Pillow：img2pdf 等）", "pip install -i https://pypi.org/simple Pillow"),
        ("pdf2docx", "PDF 转 Word（pdf2word）", "pip install -i https://pypi.org/simple pdf2docx"),
        ("pptx", "PPT 生成与读写（python-pptx）", "pip install -i https://pypi.org/simple python-pptx"),
    ]
    for mod, purpose, cmd in deps_plan:
        ok = importlib.util.find_spec(mod) is not None
        check_item("py:" + mod, purpose, ok, "importlib.util.find_spec(%r)=%s" % (mod, "found" if ok else "None"), cmd)

    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    check_item("office:soffice", "LibreOffice 命令行兜底（office2pdf）", bool(soffice),
               soffice or "PATH 中未找到 soffice/libreoffice（若装有 MS Office，其 COM 路径需实际运行 office2pdf 验证）",
               "安装 LibreOffice 并加入 PATH，或在已装 MS Office 的桌面会话下实测 office2pdf")

    oda_ok = _oda_installed()
    check_item("oda", "DWG 支持（ODA File Converter）", oda_ok,
               "_oda_installed()=%s" % oda_ok,
               "下载安装免费 ODA File Converter（https://www.opendesign.com/guestfiles/oda_file_converter），或先将 DWG 另存为 DXF")

    fp = _find_cjk_font()
    check_item("cjk_font", "中文字体（PDF 中文不乱码）", bool(fp and fp.is_file()),
               str(fp) if fp else "未找到候选中文字体",
               "安装任一常用中文字体（如 Noto Sans CJK / 微软雅黑），或设环境变量 CAD_CJK_FONT 指向 .ttf/.ttc/.otf 字体文件")

    return {
        "mode": "doctor",
        "riskLabel": "Read-Only / Headless",
        "readyItems": ready_items,
        "notReady": not_ready,
        "readyCount": len(ready_items),
        "notReadyCount": len(not_ready),
        "note": "只读体检结果，不代表已执行转换；各命令就绪后再跑转换，输出页数/文件大小须实测核对。",
    }


def _run_selftest() -> int:
    """纯标准库自检：不依赖 ezdxf/pypdf 等第三方包，验证命令表、字体解析与合并参数逻辑。"""
    import importlib.util
    checks = []
    assert sys.version_info >= (3, 10), "需要 Python 3.10+"
    checks.append("python>=3.10")
    # 确认 COMMANDS 中的每个命令都在 main 分发源码里出现
    import inspect
    src = inspect.getsource(main)
    missing = [c for c in COMMANDS if f'cmd == "{c}"' not in src]
    assert not missing, f"命令未在 main 中分发: {missing}"
    checks.append("all %d commands dispatched" % len(COMMANDS))
    fp = _find_cjk_font()
    assert fp is None or fp.is_file(), "字体解析返回了不存在的路径"
    checks.append("cjk font resolution safe (found=%s)" % (fp.name if fp else "none"))
    deps = {}
    for mod in ("ezdxf", "matplotlib", "pypdf", "fitz", "reportlab", "PIL", "pdf2docx", "pptx"):
        deps[mod] = importlib.util.find_spec(mod) is not None
    print(json.dumps({"selftest": "ok", "checks_passed": len(checks), "checks": checks,
                      "cjk_font": str(fp) if fp else None, "optional_deps": deps},
                     ensure_ascii=False, indent=2))
    return 0


def main():
    global _DEBUG
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("\n  CAD 图纸与文档格式转换")
        print("  " + "─" * 44)
        for cmd, desc in COMMANDS.items():
            print(f"  {cmd:<12} {desc}")
        print("\n  用法: python cad_convert.py <命令> <文件> [选项]")
        print("  自检: python cad_convert.py --selftest                  # 无需第三方依赖")
        print("  示例: python cad_convert.py dxf2pdf 图纸.dxf")
        print("        python cad_convert.py dxf2pdf 图纸目录 --batch          # 批量")
        print("        python cad_convert.py pdfmerge 图纸目录 -o 合并.pdf\n")
        sys.exit(0)

    _DEBUG = "--debug" in sys.argv
    argv = [a for a in sys.argv if a != "--debug"]

    if "--selftest" in argv[1:] and (argv[1] == "--selftest" or argv[1] not in COMMANDS):
        sys.exit(_run_selftest())

    cmd = argv[1]
    if cmd not in COMMANDS:
        print(f"  未知命令: {cmd}")
        print(f"  可用命令: {', '.join(COMMANDS)}")
        sys.exit(1)

    # pdfmerge 兼容早期文档误写的 `-d 目录`：-d 是 --dpi 短选项，后接非整数时按目录处理并提示
    if cmd == "pdfmerge" and "-d" in argv:
        i = argv.index("-d")
        if i + 1 < len(argv):
            try:
                int(argv[i + 1])
            except ValueError:
                dir_val = argv[i + 1]
                argv[i] = "--directory"
                print(f"  [INFO] -d 为 --dpi 短选项；本次将 '-d {dir_val}' 按目录处理，"
                      f"后续建议写: pdfmerge {dir_val}")

    sys.argv = argv
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("command")
    parser.add_argument("--selftest", action="store_true", help="纯标准库自检（不依赖第三方包）")
    parser.add_argument("files", nargs="*")
    parser.add_argument("-o", "--output", default=None)
    parser.add_argument("-i", "--input", nargs="*", default=None)
    parser.add_argument("-d", "--dpi", type=int, default=300)
    parser.add_argument("-f", "--fmt", default="png", choices=["png", "jpg"])
    parser.add_argument("-dir", "--directory", default=None)
    parser.add_argument("--monochrome", action="store_true", help="DXF 强制黑白")
    parser.add_argument("--watermark", default=None,
                        help="DXF 输出水印文字（半透明斜角，防扩散）")
    parser.add_argument("--only-layer", nargs="+", default=None,
                        help="只保留指定图层（可多个）")
    parser.add_argument("--hide-layer", nargs="+", default=None,
                        help="隐藏指定图层（可多个）")
    parser.add_argument("--layout", default=None,
                        help="DXF 布局名；all=全部布局；默认模型空间")
    parser.add_argument("--paper", default=None,
                        help="纸张 A0-A4；默认按布局图纸尺寸，无则 A3 横向")
    parser.add_argument("--batch", action="store_true",
                        help="dxf2pdf 批量模式：输入为目录")
    parser.add_argument("--pad", type=float, default=0.1,
                        help="DXF 页边距英寸；--pad 0 贴图框零白边（打印）")
    parser.add_argument("--json", action="store_true",
                        help="dxfinfo 输出 JSON（供脚本/AI 消费）")
    parser.add_argument("--html", default=None,
                        help="dxfinfo 另存一份可视化 HTML 体检报告")
    parser.add_argument("--no-bookmarks", action="store_true",
                        help="pdfmerge 不生成书签")
    parser.add_argument("--user-pw", default=None,
                        help="pdfencrypt 打开密码")
    parser.add_argument("--owner-pw", default=None,
                        help="pdfencrypt 权限密码（防改防印）")
    parser.add_argument("--pages-per-file", type=int, default=1)
    parser.add_argument("--pages", nargs="+", type=int, default=None)
    parser.add_argument("--password", default=None,
                        help="读取加密 PDF 源的打开密码（pdf2x/pdfmerge/pdfsplit/pdfextract 用；"
                             "设新密码是 pdfencrypt 的 --user-pw/--owner-pw，别混淆）")
    parser.add_argument("--no-footer", action="store_true",
                        help="pack 交付包不盖页脚（默认每页盖图名+页码）")
    parser.add_argument("--csv", default=None,
                        help="dxfdiff 导出变更清单 CSV（新增/删除/文字变更）")
    parser.add_argument("--margin", type=float, default=10,
                        help="impose 页边距 mm（默认 10）")
    parser.add_argument("--gutter", type=float, default=5,
                        help="impose 格间缝 mm（默认 5）")
    args = parser.parse_args()

    files = args.files or args.input or []

    if cmd == "doctor":
        print(json.dumps(_doctor_readiness(), ensure_ascii=False, indent=2))
        return

    def _need_file():
        if not files:
            print(f"  {cmd} 需要指定输入文件"); sys.exit(1)
        return files[0]

    if cmd == "dxf2pdf":
        if args.batch or (files and Path(files[0]).is_dir()):
            _run_quietly(dxf_batch_pdf, files[0] if files else ".", args.output,
                         dpi=args.dpi, monochrome=args.monochrome,
                         layout=args.layout, paper=args.paper,
                         watermark=args.watermark, only_layer=args.only_layer,
                         hide_layer=args.hide_layer)
        else:
            if not files:
                print("  未指定 DXF 文件或目录"); sys.exit(1)
            _run_quietly(dxf_to_pdf, files[0], args.output, dpi=args.dpi,
                         monochrome=args.monochrome, layout=args.layout,
                         paper=args.paper, pad_inches=args.pad,
                         watermark=args.watermark, only_layer=args.only_layer,
                         hide_layer=args.hide_layer)
    elif cmd == "dxf2svg":
        _run_quietly(dxf_to_svg, _need_file(), args.output,
                     monochrome=args.monochrome, layout=args.layout,
                     watermark=args.watermark, only_layer=args.only_layer,
                     hide_layer=args.hide_layer)
    elif cmd == "dxf2png":
        _run_quietly(dxf_to_png, _need_file(), args.output, dpi=args.dpi,
                     monochrome=args.monochrome, layout=args.layout,
                     watermark=args.watermark, only_layer=args.only_layer,
                     hide_layer=args.hide_layer)
    elif cmd == "dxfinfo":
        _run_quietly(dxf_info, _need_file(), as_json=args.json, html_out=args.html)
    elif cmd == "dxfdiff":
        if len(files) < 2:
            print("  dxfdiff 需要两个输入: 旧版.dxf 新版.dxf"); sys.exit(1)
        _run_quietly(dxf_diff, files[0], files[1], args.output, dpi=args.dpi,
                     csv_out=args.csv)
    elif cmd == "office2pdf":
        _run_quietly(office_to_pdf, _need_file(), args.output)
    elif cmd == "pdf2word":
        _run_quietly(pdf_to_word, _need_file(), args.output, password=args.password)
    elif cmd == "pdf2txt":
        _run_quietly(pdf_to_txt, _need_file(), args.output, password=args.password)
    elif cmd == "pdf2img":
        _run_quietly(pdf_to_images, _need_file(), args.output, dpi=args.dpi, fmt=args.fmt,
                     password=args.password)
    elif cmd == "pdf2ppt":
        _run_quietly(pdf_to_ppt, _need_file(), args.output, dpi=args.dpi,
                     password=args.password)
    elif cmd == "pdf2xlsx":
        _run_quietly(pdf_to_xlsx, _need_file(), args.output, password=args.password)
    elif cmd == "img2pdf":
        _run_quietly(images_to_pdf, files, args.output)
    elif cmd == "txt2pdf":
        _run_quietly(txt_to_pdf, _need_file(), args.output)
    elif cmd == "pdfmerge":
        dir_arg = args.directory
        if not dir_arg and len(files) == 1 and Path(files[0]).is_dir():
            dir_arg = files[0]
        if dir_arg:
            _run_quietly(pdf_merge_dir, dir_arg, args.output,
                         bookmarks=not args.no_bookmarks, password=args.password)
        elif len(files) >= 2:
            _run_quietly(pdf_merge, files, args.output or "合并.pdf",
                         bookmarks=not args.no_bookmarks, password=args.password)
        elif len(files) == 1 and Path(files[0]).is_file():
            print("  只给了 1 个 PDF 文件：合并多个文件请至少给 2 个（或用 -i 指定），合并整个目录请直接传目录路径")
            sys.exit(1)
        else:
            print("  合并需要输入目录路径（如 pdfmerge 图纸目录 或 --directory 图纸目录）或至少 2 个 PDF 文件 (-i)")
            sys.exit(1)
    elif cmd == "pdfsplit":
        _run_quietly(pdf_split, _need_file(), args.output, args.pages_per_file,
                     password=args.password)
    elif cmd == "pdfextract":
        if not args.pages:
            print("  需要指定 --pages 页码列表"); sys.exit(1)
        _run_quietly(pdf_extract, _need_file(), args.pages, args.output,
                     password=args.password)
    elif cmd == "pdfencrypt":
        _run_quietly(pdf_encrypt, _need_file(), args.output,
                     user_pw=args.user_pw, owner_pw=args.owner_pw)
    elif cmd == "pack":
        if not files or not Path(files[0]).is_dir():
            print("  pack 需要输入目录（内含 DXF/DWG）"); sys.exit(1)
        _run_quietly(pack_deliverable, files[0], args.output,
                     dpi=args.dpi, monochrome=args.monochrome, paper=args.paper,
                     watermark=args.watermark, footer=not args.no_footer)
    elif cmd == "impose":
        if not files or not Path(files[0]).is_dir():
            print("  impose 需要输入目录（内含 DXF/DWG/PDF）"); sys.exit(1)
        _run_quietly(pdf_impose, files[0], args.output, paper=args.paper,
                     margin_mm=args.margin, gutter_mm=args.gutter,
                     dpi=args.dpi, monochrome=args.monochrome,
                     watermark=args.watermark)


if __name__ == "__main__":
    main()
