#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_mask.py — 执行脱敏（打码或角色替换，含图片敏感区域处置）

用法：
    python apply_mask.py <文档1> <detection1.json> [<文档2> <detection2.json> ...]
                       [--mode mask|replace] [--include U1,U3|all]
                       [--replace-config config.json] [--output-dir 目录]
                       [--keep-detection]

说明：
- high_confidence 项一律处理；uncertain 项只处理 --include 列出的（默认不处理任何存疑项）
- --mode replace 时，姓名/机构名/地址/其他敏感走角色替换；手机号、身份证等强格式
  信息仍按打码处理（替换会破坏位数特征）
- 角色替换映射表保存在本进程内存中：同一次运行内同一实体始终替换为同一名称，
  多文档一起传入时映射跨文件共享。映射表不落盘，进程结束即销毁。
- 图片层命中项：PDF 用 redact 后完整重写文件；PPT/Word 直接替换源图片像素，
  不使用可移动的视觉覆盖层。Office 图片当前采用整图黑化，安全优先于保留局部画面。
- detection.json 与临时图片目录含敏感内容，处理成功后默认删除，--keep-detection 可保留
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import zlib


def _force_utf8_stdio():
    """Windows 控制台默认 GBK，强制 UTF-8 输出，避免 Agent 工具捕获时乱码。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


MASK = "*"

# 角色替换默认名称池；用尽后自动追加序号（甲某2、机构A2 ...）
DEFAULT_POOLS = {
    "姓名": ["甲某", "乙某", "丙某", "丁某", "戊某", "己某", "庚某", "辛某", "壬某", "癸某"],
    "机构名": ["机构A", "机构B", "机构C", "机构D", "机构E", "机构F"],
    "地址": ["地点A", "地点B", "地点C", "地点D", "地点E", "地点F"],
    "其他敏感": ["实体A", "实体B", "实体C", "实体D", "实体E", "实体F"],
}
REPLACEABLE = ("姓名", "机构名", "地址", "其他敏感")


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_detection_source(doc_path, detection):
    """Prevent applying a stale or unrelated detection file to a document."""
    expected = detection.get("source_sha256")
    if expected and file_sha256(doc_path) != expected:
        raise ValueError("检测结果与源文档 SHA-256 不一致，请重新运行检测")
    declared = detection.get("source")
    if declared and os.path.basename(declared) != os.path.basename(doc_path):
        raise ValueError("检测结果记录的源文件名与当前文档不一致")


def mask_value(category, value):
    """按类别生成打码样式。"""
    n = len(value)
    if n == 0:
        return value
    if category == "姓名":
        return value[0] + MASK * (n - 1) if n >= 2 else MASK
    if category == "手机号":
        return value[:3] + MASK * 4 + value[7:] if n == 11 else MASK * n
    if category == "身份证号":
        return value[:6] + MASK * (n - 10) + value[-4:] if n >= 10 else MASK * n
    if category == "银行卡号":
        return MASK * (n - 4) + value[-4:] if n > 4 else MASK * n
    if category == "邮箱" and "@" in value:
        local, dom = value.split("@", 1)
        return local[0] + MASK * 3 + "@" + dom
    if category == "车牌号":
        return value[:2] + MASK * 3 + value[-2:] if n >= 5 else MASK * n
    if category == "固定电话":
        return MASK * max(0, n - 4) + value[-4:]
    # 默认：保留首字符，其余打码
    return value[0] + MASK * (n - 1) if n >= 2 else MASK


class ReplacementMapper:
    """内存映射表：保证同一实体在同一运行内获得同一替换名。不落盘。"""

    def __init__(self, config=None):
        self.config = config or {}
        self.map = {}
        self.counters = {}

    def replacement(self, category, value):
        key = (category, value)
        if key in self.map:
            return self.map[key]
        pool = self.config.get(category) or DEFAULT_POOLS.get(category) \
            or DEFAULT_POOLS["其他敏感"]
        i = self.counters.get(category, 0)
        repl = pool[i % len(pool)]
        if i >= len(pool):
            repl += str(i // len(pool) + 1)
        self.counters[category] = i + 1
        self.map[key] = repl
        return repl


def build_replacements(detection, mode, mapper, include_ids):
    """汇总待处理项，返回 [(原文, 替换后, 类别, id), ...]，按原文长度降序。

    仅收集文本层项（无 image 字段）；图片层命中项由 apply_images 单独处置。
    """
    repls = {}

    def add(item):
        v = item["value"]
        if v in repls:
            return
        if mode == "replace" and item["category"] in REPLACEABLE:
            r = mapper.replacement(item["category"], v)
        else:
            r = mask_value(item["category"], v)
        repls[v] = (v, r, item["category"], item["id"])

    for item in detection.get("high_confidence", []):
        if "image" not in item:
            add(item)
    for item in detection.get("uncertain", []):
        if "image" not in item and ("all" in include_ids or item["id"] in include_ids):
            add(item)
    return sorted(repls.values(), key=lambda x: len(x[0]), reverse=True)


def collect_image_items(detection, include_ids):
    """收集需处置的图片层项（高置信全收；存疑仅收 --include 列出的）。"""
    items = []
    for item in detection.get("high_confidence", []):
        if "image" in item:
            items.append(item)
    for item in detection.get("uncertain", []):
        if "image" in item and ("all" in include_ids or item["id"] in include_ids):
            items.append(item)
    return items


# ---------- 各格式应用（文本层） ----------

def apply_txt(doc_path, repls, encoding, out_path):
    try:
        text = open(doc_path, "rb").read().decode(encoding)
    except (UnicodeDecodeError, LookupError):
        text = open(doc_path, "r", encoding="utf-8", errors="replace").read()
    for v, r, _, _ in repls:
        text = text.replace(v, r)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)


def apply_docx(doc_path, repls, out_path):
    try:
        import docx
    except ImportError:
        sys.exit("缺少依赖 python-docx，请先执行: pip install -r requirements.txt")
    d = docx.Document(doc_path)

    def process_paragraph(p):
        full = p.text
        new = full
        for v, r, _, _ in repls:
            new = new.replace(v, r)
        if new == full:
            return
        # 重建 run：保留首个 run 的样式；该段内局部样式（加粗片段等）会丢失
        if p.runs:
            p.runs[0].text = new
            for run in p.runs[1:]:
                run.text = ""
        else:
            p.add_run(new)

    def walk(container):
        for p in container.paragraphs:
            process_paragraph(p)
        for t in container.tables:
            for row in t.rows:
                for cell in row.cells:
                    walk(cell)

    walk(d)
    for section in d.sections:
        for hf in (section.header, section.footer):
            for p in hf.paragraphs:
                process_paragraph(p)
    d.save(out_path)


def apply_pptx(doc_path, repls, out_path):
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
    except ImportError:
        sys.exit("缺少依赖 python-pptx，请先执行: pip install -r requirements.txt")
    prs = Presentation(doc_path)

    def process_paragraph(p):
        full = p.text
        new = full
        for v, r, _, _ in repls:
            new = new.replace(v, r)
        if new == full:
            return
        # 与 docx 同策略：保留首个 run 样式，其余清空
        if p.runs:
            p.runs[0].text = new
            for run in p.runs[1:]:
                run.text = ""
        else:
            run = p.add_run()
            run.text = new

    def walk_shape(shape):
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            for sub in shape.shapes:
                walk_shape(sub)
            return
        if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
            for p in shape.text_frame.paragraphs:
                process_paragraph(p)
        if getattr(shape, "has_table", False) and shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    for p in cell.text_frame.paragraphs:
                        process_paragraph(p)

    for slide in prs.slides:
        for shape in slide.shapes:
            walk_shape(shape)
        if slide.has_notes_slide:
            for p in slide.notes_slide.notes_text_frame.paragraphs:
                process_paragraph(p)
    prs.save(out_path)


def apply_pdf(doc_path, repls, out_path):
    try:
        try:
            import pymupdf as fitz  # PyMuPDF >= 1.25 推荐入口
        except ImportError:
            import fitz  # 旧版兼容
    except ImportError:
        sys.exit("缺少依赖 PyMuPDF，请先执行: pip install -r requirements.txt")
    doc = fitz.open(doc_path)
    removed = []  # (page, rect, 替换文本)
    try:
        for page in doc:
            for v, r, _, _ in repls:
                for rect in page.search_for(v):
                    # 白底覆盖 + 真删除字层，随后重绘替换文本（敏感原文不可恢复）
                    page.add_redact_annot(rect, fill=(1, 1, 1))
                    removed.append((page, rect, r))
        for page in doc:
            page.apply_redactions()
        for page, rect, r in removed:
            fontsize = max(6.0, rect.height * 0.85)
            page.insert_text(
                fitz.Point(rect.x0, rect.y0 + fontsize),
                r, fontname="china-s", fontsize=fontsize)
        # Full rewrite + garbage collection avoids retaining obsolete content
        # streams or incremental revisions containing the original value.
        doc.save(out_path, garbage=4, clean=True, deflate=True)
    finally:
        doc.close()


# ---------- 图片层处置 ----------

def make_black_png(w=16, h=16):
    """纯标准库生成黑色 PNG（Word 整图替换用）。"""
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x00\x00\x00" * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def make_black_like(blob, content_type=""):
    """Create a black image using the source image's dimensions and format."""
    try:
        from PIL import Image
        with Image.open(io.BytesIO(blob)) as source:
            image_format = source.format or "PNG"
            black = Image.new("RGB", source.size, (0, 0, 0))
            output = io.BytesIO()
            black.save(output, format=image_format)
            return output.getvalue()
    except Exception as exc:
        if content_type == "image/png":
            return make_black_png()
        raise RuntimeError("无法安全替换图片格式 %s: %s" % (content_type, exc))


def apply_images(fmt, out_path, detection, img_items):
    """对图片层命中项执行遮盖处置，返回处置说明列表。"""
    if not img_items:
        return []
    img_by_id = {m["img_id"]: m for m in detection.get("images", [])}
    by_img = {}
    for it in img_items:
        iid = (it.get("image") or {}).get("img_id")
        if iid and iid in img_by_id:
            by_img.setdefault(iid, []).append(it)
    if fmt == "pdf":
        return _apply_images_pdf(out_path, img_by_id, by_img)
    if fmt == "pptx":
        return _apply_images_pptx(out_path, img_by_id, by_img)
    if fmt == "docx":
        return _apply_images_docx(out_path, img_by_id, by_img)
    return []


def _apply_images_pdf(out_path, img_by_id, by_img):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    notes = []
    doc = fitz.open(out_path)
    pages_touched = set()
    try:
        for iid, items in by_img.items():
            meta = img_by_id[iid]
            n_rects = 0
            for pl in meta.get("placements", []):
                page = doc[pl["page"]]
                rx0, ry0, rx1, ry1 = pl["rect"]
                iw = meta.get("w") or (rx1 - rx0)
                ih = meta.get("h") or (ry1 - ry0)
                sx = (rx1 - rx0) / iw if iw else 1.0
                sy = (ry1 - ry0) / ih if ih else 1.0
                for it in items:
                    box = (it.get("image") or {}).get("box_px")
                    if box and len(box) == 4:
                        x0 = rx0 + box[0] * sx
                        y0 = ry0 + box[1] * sy
                        x1 = rx0 + box[2] * sx
                        y1 = ry0 + box[3] * sy
                    else:
                        x0, y0, x1, y1 = rx0, ry0, rx1, ry1  # 无定位框 → 整图涂黑
                    # 黑色覆盖 + redact 真删除图片底层像素（不可恢复）
                    page.add_redact_annot(fitz.Rect(x0, y0, x1, y1), fill=(0, 0, 0))
                    pages_touched.add(pl["page"])
                    n_rects += 1
            notes.append("图片 %s：涂黑 %d 处敏感区域（像素真删除）" % (iid, n_rects))
        for pno in sorted(pages_touched):
            # 显式按像素删除涂黑区域下的图片内容（旧版无该参数时退回默认行为）
            try:
                doc[pno].apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS)
            except (TypeError, AttributeError):
                doc[pno].apply_redactions()
        # Never use incremental save for redaction: old image objects may remain
        # recoverable in previous revisions. Rewrite to a new file, then replace.
        fd, temp_path = tempfile.mkstemp(
            prefix=".local-doc-desensitize-", suffix=".pdf",
            dir=os.path.dirname(os.path.abspath(out_path)),
        )
        os.close(fd)
        try:
            doc.save(temp_path, garbage=4, clean=True, deflate=True)
            doc.close()
            doc = None
            os.replace(temp_path, out_path)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    finally:
        if doc is not None:
            doc.close()
    return notes


def _apply_images_pptx(out_path, img_by_id, by_img):
    from pptx import Presentation
    prs = Presentation(out_path)
    sha_to_ids = {}
    for iid in by_img:
        meta = img_by_id.get(iid)
        if meta and meta.get("sha1"):
            sha_to_ids.setdefault(meta["sha1"], []).append(iid)
    replaced = set()
    for part in prs.part.package.iter_parts():
        if not part.content_type.startswith("image/"):
            continue
        try:
            sha = hashlib.sha1(part.blob).hexdigest()
        except Exception:
            continue
        if sha in sha_to_ids:
            # Replacing source pixels is deliberately more conservative than an
            # editable black rectangle. It remains secure even if shapes move.
            part._blob = make_black_like(part.blob, part.content_type)
            replaced.update(sha_to_ids[sha])
    if replaced:
        prs.save(out_path)
    return [
        "图片 %s：整图像素替换为黑色（原图不再保留）" % iid
        for iid in sorted(replaced)
    ]


def _apply_images_docx(out_path, img_by_id, by_img):
    import docx
    d = docx.Document(out_path)
    sha_to_ids = {}
    for iid in by_img:
        meta = img_by_id.get(iid)
        if meta and meta.get("sha1"):
            sha_to_ids.setdefault(meta["sha1"], []).append(iid)
    replaced = set()
    for part in d.part.package.iter_parts():
        if not part.content_type.startswith("image/"):
            continue
        try:
            sha = hashlib.sha1(part.blob).hexdigest()
        except Exception:
            continue
        if sha in sha_to_ids:
            part._blob = make_black_like(part.blob, part.content_type)
            replaced.update(sha_to_ids[sha])
    if replaced:
        d.save(out_path)
    return ["图片 %s：整图替换为黑色占位图" % iid for iid in sorted(replaced)]


# ---------- 报告 ----------

def write_report(report_path, doc_path, out_path, mode, repls, uncertain_total,
                 included_ids, image_notes, verification=None):
    counts = {}
    for _, _, category, _ in repls:
        counts[category] = counts.get(category, 0) + 1
    lines = [
        "# 脱敏报告",
        "",
        "- 源文档: `%s`" % os.path.basename(doc_path),
        "- 脱敏方式: %s" % ("角色替换（手机号/证件号等仍打码）" if mode == "replace" else "打码"),
        "- 输出文档: `%s`" % os.path.basename(out_path),
        "",
        "## 处理统计",
        "",
    ]
    if counts:
        lines += ["| 类别 | 唯一敏感值数量 |", "|------|----------------|"]
        for category, c in sorted(counts.items()):
            lines.append("| %s | %d |" % (category, c))
        lines.append("")
    lines += [
        ("合计处理文本层 %d 个唯一敏感值（同值多次出现会全部替换）。" % len(repls)) if repls
        else "本次无文本层处理项（敏感信息均在图片中，见下方图片处置）。",
        "",
        "## 存疑项处理情况",
        "",
        "存疑项共 %d 项，其中 %d 项经用户确认后处理%s。" % (
            uncertain_total, len(included_ids),
            "" if included_ids else "（未确认，均保持原样）"),
        "",
    ]
    if image_notes:
        lines += ["## 图片敏感处置", ""]
        lines += ["- " + n for n in image_notes]
        lines += [
            "",
            "> 图片采用 PDF 完整重写或源图片像素替换，不使用可移动的视觉覆盖层。",
            "",
        ]
    if verification:
        status = verification.get("status", "unknown")
        lines += [
            "## 自动复检",
            "",
            "- 状态: `%s`" % status,
            "- 文本残留: %d" % len(verification.get("text_residuals", [])),
            "- 图片残留: %d" % len(verification.get("image_residuals", [])),
            "- OCR 后端: `%s`" % (
                (verification.get("ocr_engine") or {}).get("backend", "none")),
            "",
        ]
        for warning in verification.get("warnings", []):
            lines.append("- 警告: %s" % warning)
        if verification.get("warnings"):
            lines.append("")
    lines += ["## 脱敏后样式示例", ""]
    if not repls:
        lines += ["（无——本次仅图片层处置，图片为遮盖/替换，无打码样式）", ""]
    shown = set()
    for _, r, category, _ in repls:
        if category in shown:
            continue
        shown.add(category)
        lines.append("- %s → `%s`" % (category, r))
    lines += [
        "",
        "> 本报告不复述任何敏感原文。",
        "",
    ]
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ---------- 主流程 ----------

def main():
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="执行文档脱敏")
    ap.add_argument("pairs", nargs="+", help="文档与 detection.json 成对出现")
    ap.add_argument("--mode", choices=["mask", "replace"], default="mask",
                    help="mask=打码（默认）; replace=角色替换")
    ap.add_argument("--include", default="",
                    help="确认处理的存疑项 id，逗号分隔；all=全部（默认不处理存疑项）")
    ap.add_argument(
        "--include-map",
        help="多文档逐文件确认映射 JSON；键为绝对路径或文件名，值为 ID 数组/all",
    )
    ap.add_argument("--replace-config", help="自定义替换名称 JSON（可选）")
    ap.add_argument("--output-dir", help="输出目录（默认与原文档同目录）")
    ap.add_argument("--overwrite", action="store_true", help="允许覆盖已有脱敏输出")
    ap.add_argument("--keep-detection", action="store_true",
                    help="保留 detection 中间文件与临时图片（默认成功后删除）")
    ap.add_argument("--skip-verify", action="store_true", help="跳过输出自动复检（不推荐）")
    ap.add_argument("--ocr-url", default=os.environ.get("DESENSITIZE_OCR_URL", ""))
    ap.add_argument(
        "--ocr-backend", choices=["auto", "openvino", "onnx", "none"],
        default=os.environ.get("DESENSITIZE_OCR_BACKEND", "auto"),
    )
    ap.add_argument(
        "--device", choices=["auto", "cpu", "gpu", "npu"],
        default=os.environ.get("DESENSITIZE_OCR_DEVICE", "auto"),
        help="OpenVINO 推理设备（auto=AUTO 优先 NPU/GPU）；复检阶段使用",
    )
    ap.add_argument(
        "--ocr-min-score", type=float,
        default=float(os.environ.get("DESENSITIZE_OCR_MIN_SCORE", "0.70")),
    )
    ap.add_argument("--allow-remote", action="store_true")
    args = ap.parse_args()

    if len(args.pairs) % 2 != 0:
        sys.exit("参数需成对出现: <文档> <detection.json> ...")
    include_ids = set(x.strip() for x in args.include.split(",") if x.strip())
    include_map = {}
    if args.include_map:
        with open(args.include_map, "r", encoding="utf-8") as file_obj:
            include_map = json.load(file_obj)
        if not isinstance(include_map, dict):
            sys.exit("--include-map 必须是 JSON 对象")
    if len(args.pairs) > 2 and include_ids and "all" not in include_ids and not include_map:
        sys.exit("多文档中的 U1/U2 会重复；请用 --include-map，或明确 --include all")

    config = None
    if args.replace_config:
        with open(args.replace_config, "r", encoding="utf-8") as f:
            config = json.load(f)
    mapper = ReplacementMapper(config)

    detection_files = []
    images_dirs = []  # [(det_path, images_dir)]
    cleanup_allowed = True
    final_exit = 0
    for i in range(0, len(args.pairs), 2):
        doc_path, det_path = args.pairs[i], args.pairs[i + 1]
        if not os.path.isfile(doc_path):
            sys.exit("文件不存在: %s" % doc_path)
        if not os.path.isfile(det_path):
            sys.exit("检测结果不存在: %s" % det_path)
        with open(det_path, "r", encoding="utf-8") as f:
            detection = json.load(f)

        try:
            validate_detection_source(doc_path, detection)
        except ValueError as exc:
            sys.exit(str(exc))

        doc_include = include_ids
        if include_map:
            raw_ids = include_map.get(
                os.path.abspath(doc_path), include_map.get(os.path.basename(doc_path), []))
            if raw_ids == "all":
                doc_include = {"all"}
            elif isinstance(raw_ids, list):
                doc_include = {str(value) for value in raw_ids}
            else:
                sys.exit("--include-map 中 %s 的值必须是数组或 all" % doc_path)

        repls = build_replacements(detection, args.mode, mapper, doc_include)
        img_items = collect_image_items(detection, doc_include)
        fmt = detection.get("format") or os.path.splitext(doc_path)[1].lstrip(".").lower()
        out_dir = args.output_dir or os.path.dirname(os.path.abspath(doc_path))
        os.makedirs(out_dir, exist_ok=True)
        stem = os.path.splitext(os.path.basename(doc_path))[0]
        ext = os.path.splitext(doc_path)[1]
        out_path = os.path.join(out_dir, stem + "_脱敏" + ext)
        report_path = os.path.join(out_dir, stem + "_脱敏报告.md")
        if os.path.exists(out_path) and not args.overwrite:
            sys.exit("输出已存在，拒绝覆盖: %s（确认后传 --overwrite）" % out_path)

        if fmt == "txt":
            apply_txt(doc_path, repls, detection.get("encoding", "utf-8"), out_path)
        elif fmt == "docx":
            apply_docx(doc_path, repls, out_path)
        elif fmt == "pptx":
            apply_pptx(doc_path, repls, out_path)
        elif fmt == "pdf":
            apply_pdf(doc_path, repls, out_path)
        else:
            sys.exit("不支持的文件类型: %s" % fmt)

        # 图片层处置（文本层之后、对输出文件二次加工）
        image_notes = []
        if fmt in ("docx", "pptx", "pdf") and img_items:
            try:
                image_notes = apply_images(fmt, out_path, detection, img_items)
            except Exception as e:
                print("[警告] 图片层处置失败（%s）：文本层已脱敏，但图片内敏感信息可能仍可见，"
                      "请人工复核。" % e, file=sys.stderr)

        uncertain_ids = {u["id"] for u in detection.get("uncertain", [])}
        included_here = (
            sorted(uncertain_ids) if "all" in doc_include
            else sorted(uid for uid in doc_include if uid in uncertain_ids)
        )

        verification = {
            "status": "skipped",
            "warnings": ["用户显式跳过自动复检"],
            "text_residuals": [], "image_residuals": [],
            "ocr_engine": {"backend": "none"},
        }
        if not args.skip_verify:
            try:
                from verify_output import verify_document
                verification = verify_document(
                    out_path,
                    detection,
                    applied_text_values=[value for value, _, _, _ in repls],
                    applied_image_values=[item["value"] for item in img_items],
                    ocr_url=args.ocr_url,
                    ocr_backend=args.ocr_backend,
                    ocr_min_score=args.ocr_min_score,
                    allow_remote=args.allow_remote,
                    device=args.device,
                )
            except Exception as exc:
                verification = {
                    "status": "incomplete",
                    "warnings": ["自动复检异常: %s" % exc],
                    "text_residuals": [], "image_residuals": [],
                    "ocr_engine": {"backend": "none"},
                }
        if verification.get("status") not in ("pass", "skipped"):
            cleanup_allowed = False
            final_exit = max(
                final_exit, 1 if verification.get("status") == "fail" else 2)
        write_report(report_path, doc_path, out_path, args.mode, repls,
                     len(detection.get("uncertain", [])), included_here,
                     image_notes, verification=verification)
        detection_files.append(det_path)
        if detection.get("images_dir"):
            images_dirs.append((det_path, detection["images_dir"]))
        print("已脱敏: %s -> %s (文本 %d 项, 图片处置 %d 张)"
              % (doc_path, out_path, len(repls), len(image_notes)))
        print("报告:   %s" % report_path)
        print("复检:   %s" % verification.get("status", "unknown"))

    if not args.keep_detection and cleanup_allowed:
        for p in detection_files:
            try:
                os.remove(p)
            except OSError:
                print("[警告] 中间文件删除失败，请手动删除（含敏感原文）: %s" % p,
                      file=sys.stderr)
        for det_path, d in images_dirs:
            expected = os.path.splitext(os.path.abspath(det_path))[0] + "_images"
            if os.path.realpath(d) != os.path.realpath(expected):
                print("[警告] 拒绝删除非预期临时目录: %s" % d, file=sys.stderr)
                continue
            try:
                shutil.rmtree(d)
            except OSError:
                print("[警告] 临时图片目录删除失败，请手动删除: %s" % d, file=sys.stderr)
    elif not args.keep_detection and not cleanup_allowed:
        print("[警告] 复检未通过或不完整，已保留 detection 与临时图片供排查。",
              file=sys.stderr)
    if final_exit:
        raise SystemExit(final_exit)


if __name__ == "__main__":
    main()
