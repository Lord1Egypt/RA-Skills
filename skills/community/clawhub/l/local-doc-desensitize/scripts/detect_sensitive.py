#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""detect_sensitive.py — 文档敏感信息检测

三级识别：
1. 规则层（始终启用，零依赖）：正则识别手机号、身份证号、银行卡号、邮箱、车牌号、固定电话
2. LLM 层（可选）：调用 OpenAI 兼容端点（默认本地 Ollama），识别姓名、地址、机构名等上下文敏感项
3. 图片层（docx/pptx/pdf，可选）：提取嵌入图片 → 本地 OCR → 文字并入规则/LLM 检测

用法：
    python detect_sensitive.py <文档路径> [-o detection.json] [--no-llm]
                             [--base-url URL] [--model 名称] [--api-key KEY]
                             [--ocr-url URL]

LLM 端点配置优先级：命令行参数 > 环境变量(DESENSITIZE_BASE_URL / DESENSITIZE_MODEL /
DESENSITIZE_API_KEY) > 默认值(本地 Ollama)。端点不可达时自动降级为纯规则检测。

OCR 配置：--ocr-url > 环境变量 DESENSITIZE_OCR_URL > 本地引擎降级链
(rapidocr_openvino → rapidocr_onnxruntime)。均不可用时跳过图片层并警告，文本层照常。

输出 JSON 结构见 references/sensitive-rules.md。
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ocr_engine  # noqa: E402  同目录模块


def _force_utf8_stdio():
    """Windows 控制台默认 GBK，强制 UTF-8 输出，避免 Agent 工具捕获时乱码。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


DEFAULT_BASE_URL = os.environ.get("DESENSITIZE_BASE_URL", "http://localhost:11434/v1")
DEFAULT_MODEL = os.environ.get("DESENSITIZE_MODEL", "qwen2.5:7b")
DEFAULT_API_KEY = os.environ.get("DESENSITIZE_API_KEY", "ollama")
DEFAULT_OCR_URL = ocr_engine.DEFAULT_OCR_URL
DEFAULT_OCR_BACKEND = ocr_engine.DEFAULT_OCR_BACKEND
DEFAULT_OCR_DEVICE = ocr_engine.DEFAULT_OCR_DEVICE
DEFAULT_OCR_MIN_SCORE = float(os.environ.get("DESENSITIZE_OCR_MIN_SCORE", "0.70"))


def _valid_cn_id(value):
    """Validate date and checksum of an 18-digit Chinese resident ID."""
    if not re.fullmatch(r"\d{17}[\dXx]", value):
        return False
    try:
        datetime.strptime(value[6:14], "%Y%m%d")
    except ValueError:
        return False
    weights = (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2)
    check_map = "10X98765432"
    expected = check_map[sum(int(n) * w for n, w in zip(value[:17], weights)) % 11]
    return value[-1].upper() == expected


def _valid_luhn(value):
    """Use Luhn validation to keep random long numbers out of auto-redaction."""
    digits = [int(char) for char in value]
    checksum = 0
    parity = len(digits) % 2
    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0

# 顺序即优先级：重叠区间按先声明者为准（身份证号优先于银行卡号）
RULES = [
    ("身份证号", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"), _valid_cn_id),
    ("手机号", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"), None),
    ("银行卡号", re.compile(r"(?<!\d)\d{16,19}(?!\d)"), _valid_luhn),
    ("邮箱", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"), None),
    ("车牌号", re.compile(
        r"[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼]"
        r"[A-HJ-NP-Z][A-HJ-NP-Z0-9]{4,6}"), None),
    ("固定电话", re.compile(r"(?<!\d)0\d{2,3}-?\d{7,8}(?!\d)"), None),
]

ALLOWED_LLM_CATEGORIES = {"姓名", "地址", "机构名", "其他敏感"}

LLM_SYSTEM_PROMPT = (
    "你是敏感信息识别助手。请从用户给出的文本中找出可能涉及隐私的实体，"
    "仅限以下类别：姓名、地址、机构名、其他敏感（如项目代号、内部编号）。"
    "不要输出手机号、身份证号、银行卡号、邮箱、车牌号（这些已由规则处理）。"
    "只输出 JSON 数组，元素为 {\"category\", \"value\", \"reason\"}，"
    "不要输出任何其他内容。如果没有发现，输出 []。"
)


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_text(path):
    """返回 (全文文本, 编码, 格式)。"""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".txt":
        raw = open(path, "rb").read()
        for enc in ("utf-8-sig", "utf-8", "gbk", "utf-16"):
            try:
                return raw.decode(enc), enc, "txt"
            except (UnicodeDecodeError, UnicodeError):
                continue
        return raw.decode("utf-8", errors="replace"), "utf-8", "txt"
    if ext == ".docx":
        return extract_docx(path)
    if ext == ".pptx":
        return extract_pptx(path)
    if ext == ".pdf":
        return extract_pdf(path)
    raise ValueError("不支持的文件类型: %s（支持 .docx/.pptx/.pdf/.txt）" % ext)


def extract_docx(path):
    try:
        import docx
    except ImportError:
        sys.exit("缺少依赖 python-docx，请先执行: pip install -r requirements.txt")
    d = docx.Document(path)
    parts = []

    def walk(container):
        for p in container.paragraphs:
            if p.text.strip():
                parts.append(p.text)
        for t in container.tables:
            for row in t.rows:
                for cell in row.cells:
                    walk(cell)

    walk(d)
    for section in d.sections:
        for hf in (section.header, section.footer):
            for p in hf.paragraphs:
                if p.text.strip():
                    parts.append(p.text)
    return "\n".join(parts), "utf-8", "docx"


def extract_pptx(path):
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
    except ImportError:
        sys.exit("缺少依赖 python-pptx，请先执行: pip install -r requirements.txt")
    prs = Presentation(path)
    parts = []

    def walk_text_frame(tf):
        for p in tf.paragraphs:
            if p.text.strip():
                parts.append(p.text)

    def walk_shape(shape):
        # 组合形状递归展开
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            for sub in shape.shapes:
                walk_shape(sub)
            return
        if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
            walk_text_frame(shape.text_frame)
        if getattr(shape, "has_table", False) and shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    walk_text_frame(cell.text_frame)

    for slide in prs.slides:
        for shape in slide.shapes:
            walk_shape(shape)
        # 备注页常含讲稿敏感信息，一并扫描
        if slide.has_notes_slide:
            walk_text_frame(slide.notes_slide.notes_text_frame)
    return "\n".join(parts), "utf-8", "pptx"


def extract_pdf(path):
    try:
        try:
            import pymupdf as fitz  # PyMuPDF >= 1.25 推荐入口
        except ImportError:
            import fitz  # 旧版兼容
    except ImportError:
        sys.exit("缺少依赖 PyMuPDF，请先执行: pip install -r requirements.txt")
    doc = fitz.open(path)
    try:
        text = "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()
    return text, "utf-8", "pdf"


def rule_scan(text):
    """正则扫描，区间去重（先声明者为准）。"""
    found = []
    taken = []
    for category, pattern, validator in RULES:
        for m in pattern.finditer(text):
            s, e = m.span()
            if validator is not None and not validator(m.group()):
                continue
            if any(s < te and e > ts for ts, te in taken):
                continue
            taken.append((s, e))
            found.append({"category": category, "value": m.group()})
    return found


def snippet(text, value, width=15):
    i = text.find(value)
    if i < 0:
        return value
    s = max(0, i - width)
    e = min(len(text), i + len(value) + width)
    return text[s:e].replace("\n", " ")


def llm_scan(text, base_url, model, api_key, timeout=120):
    """调用 OpenAI 兼容 chat/completions，仅用标准库。"""
    # 保留少量重叠，避免姓名/地址正好跨分块边界而漏检。
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start:start + 3000])
        start += 2800
    results = []
    seen = set()
    errors = []
    succeeded = 0
    for chunk in chunks:
        payload = {
            "model": model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": LLM_SYSTEM_PROMPT},
                {"role": "user", "content": chunk},
            ],
        }
        req = urllib.request.Request(
            base_url.rstrip("/") + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer %s" % api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"].strip()
            if content.startswith("```"):
                content = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", content)
            items = json.loads(content)
            if not isinstance(items, list):
                raise ValueError("模型返回值不是 JSON 数组")
            succeeded += 1
        except Exception as exc:
            errors.append("%s: %s" % (type(exc).__name__, exc))
            continue
        for it in items:
            if not isinstance(it, dict):
                continue
            value = str(it.get("value", "")).strip()
            category = str(it.get("category", "其他敏感")).strip()
            # 防止模型幻觉与文档内提示注入造成不存在的实体进入报告。
            if not value or value not in chunk or category not in ALLOWED_LLM_CATEGORIES:
                continue
            key = (category, value)
            if key in seen:
                continue
            seen.add(key)
            results.append({
                "category": category,
                "value": value,
                "reason": it.get("reason", ""),
            })
    if chunks and succeeded == 0:
        raise RuntimeError("所有模型分块均失败: %s" % "; ".join(errors[:3]))
    if errors:
        print("[警告] %d 个模型分块失败，其余分块继续使用。" % len(errors), file=sys.stderr)
    return results


# ---------- 图片层：提取 + OCR ----------

def _image_size(blob):
    """读取图片像素尺寸；PIL 不可用或解析失败时返回 (None, None)。"""
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(blob))
        return im.size
    except Exception:
        return None, None


def collect_images_pdf(path, img_dir):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(path)
    xref_map = {}
    try:
        for pno, page in enumerate(doc):
            for info in page.get_images(full=True):
                xref = info[0]
                try:
                    rects = page.get_image_rects(xref)
                except Exception:
                    rects = []
                if not rects:
                    continue
                entry = xref_map.get(xref)
                if entry is None:
                    try:
                        pix = fitz.Pixmap(doc, xref)
                        if pix.n - pix.alpha > 3:
                            pix = fitz.Pixmap(fitz.csRGB, pix)
                    except Exception:
                        continue
                    img_path = os.path.join(img_dir, "x%d.png" % xref)
                    pix.save(img_path)
                    blob = open(img_path, "rb").read()
                    entry = {
                        "file": img_path,
                        "w": pix.width, "h": pix.height,
                        "sha1": hashlib.sha1(blob).hexdigest(),
                        "placements": [],
                    }
                    xref_map[xref] = entry
                for r in rects:
                    entry["placements"].append(
                        {"page": pno, "rect": [r.x0, r.y0, r.x1, r.y1]})
    finally:
        doc.close()
    images = []
    for i, entry in enumerate(xref_map.values(), 1):
        entry["img_id"] = "I%d" % i
        images.append(entry)
    # 文件名对齐 img_id，便于排查
    for entry in images:
        new_path = os.path.join(img_dir, entry["img_id"] + ".png")
        if entry["file"] != new_path:
            try:
                os.replace(entry["file"], new_path)
                entry["file"] = new_path
            except OSError:
                pass
    return images


def collect_images_pptx(path, img_dir):
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    prs = Presentation(path)
    images = []
    idx = 0

    def walk(shapes, slide_idx):
        nonlocal idx
        for shape in shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                walk(shape.shapes, slide_idx)
                continue
            if shape.shape_type != MSO_SHAPE_TYPE.PICTURE:
                continue
            try:
                blob = shape.image.blob
            except Exception:
                continue
            idx += 1
            ext = os.path.splitext(shape.image.filename or "")[1] or ".png"
            img_path = os.path.join(img_dir, "I%d%s" % (idx, ext))
            with open(img_path, "wb") as f:
                f.write(blob)
            w, h = _image_size(blob)
            images.append({
                "img_id": "I%d" % idx,
                "file": img_path,
                "w": w, "h": h,
                "sha1": hashlib.sha1(blob).hexdigest(),
                "slide": slide_idx,
                "shape_id": shape.shape_id,
                "left": shape.left, "top": shape.top,
                "width": shape.width, "height": shape.height,
            })

    for si, slide in enumerate(prs.slides):
        walk(slide.shapes, si)
    return images


def collect_images_docx(path, img_dir):
    import docx
    d = docx.Document(path)
    images = []
    idx = 0
    # 遍历包内全部图片部件（含正文、页眉页脚中的图片；跳过缩略图等文档属性图）
    for part in d.part.package.iter_parts():
        if not part.content_type.startswith("image/"):
            continue
        if str(part.partname).startswith("/docProps/"):
            continue
        try:
            blob = part.blob
        except Exception:
            continue
        idx += 1
        ext = os.path.splitext(str(part.partname))[1] or ".png"
        img_path = os.path.join(img_dir, "I%d%s" % (idx, ext))
        with open(img_path, "wb") as f:
            f.write(blob)
        w, h = _image_size(blob)
        images.append({
            "img_id": "I%d" % idx,
            "file": img_path,
            "w": w, "h": h,
            "sha1": hashlib.sha1(blob).hexdigest(),
            "partname": str(part.partname),
        })
    return images


def scan_images(images, ocr_url, ocr_backend="auto", min_score=0.70,
                allow_remote=False, device=DEFAULT_OCR_DEVICE):
    """OCR 每张图片并对行文本跑规则层。

    返回 (img_hits, img_uncertain, ocr_lines, ocr_used)：
    - img_hits：规则命中项，带 source/image 字段（无 id，由主流程编号）
    - ocr_lines：[{"text","img_id","box"}]，供 LLM 存疑项回查定位
    - ocr_used：是否成功调用了 OCR 引擎（False = 引擎不可用，图片层被跳过）
    """
    img_hits = []
    img_uncertain = []
    ocr_lines = []
    ocr_used = False
    for im in images:
        try:
            blob = open(im["file"], "rb").read()
        except OSError:
            continue
        lines = ocr_engine.ocr_image(
            blob, ocr_url, backend=ocr_backend, allow_remote=allow_remote,
            device=device)
        if lines is None:
            continue
        backend_info = ocr_engine.get_backend_info()
        ocr_used = True
        for ln in lines:
            score = float(ln.get("score") or 0)
            ocr_lines.append({
                "text": ln["text"], "img_id": im["img_id"],
                "box": ln["box"], "score": score,
                "backend": backend_info.get("backend", "unknown"),
            })
            for it in rule_scan(ln["text"]):
                it["source"] = "图片" + im["img_id"]
                it["image"] = {"img_id": im["img_id"], "box_px": ln["box"]}
                it["context"] = ln["text"]
                it["confidence"] = score
                if score >= min_score:
                    img_hits.append(it)
                else:
                    it["reason"] = (
                        "OCR 置信度 %.3f 低于自动处理阈值 %.3f，需人工确认"
                        % (score, min_score))
                    img_uncertain.append(it)
    return img_hits, img_uncertain, ocr_lines, ocr_used


def locate_in_ocr(value, ocr_lines):
    """在 OCR 行中查找 LLM 存疑值，返回 (image定位dict, 所在行文本) 或 (None, None)。"""
    for ln in ocr_lines:
        if value in ln["text"]:
            return {"img_id": ln["img_id"], "box_px": ln["box"]}, ln["text"]
    return None, None


# ---------- 主流程 ----------

def main():
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="文档敏感信息检测")
    ap.add_argument("input", help="目标文档路径（.docx/.pptx/.pdf/.txt）")
    ap.add_argument("-o", "--output", help="检测结果 JSON 输出路径（默认 <文档名>_detection.json）")
    ap.add_argument("--no-llm", action="store_true", help="仅用规则检测，不调用模型")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help="OpenAI 兼容端点（默认本地 Ollama）")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="模型名")
    ap.add_argument("--api-key", default=DEFAULT_API_KEY, help="API Key（本地部署通常任意值即可）")
    ap.add_argument("--ocr-url", default=DEFAULT_OCR_URL,
                    help="OCR 服务端点（Client/Server 模式，如 http://localhost:8300）；"
                         "缺省时用本地引擎降级链")
    ap.add_argument(
        "--ocr-backend", choices=["auto", "openvino", "onnx", "none"],
        default=DEFAULT_OCR_BACKEND,
        help="本地 OCR 后端：auto/openvino 优先 OpenVINO 并自动回退；"
             "onnx 优先通用 CPU；none 禁用图片 OCR",
    )
    ap.add_argument(
        "--device", choices=list(ocr_engine.DEVICE_CHOICES),
        default=DEFAULT_OCR_DEVICE,
        help="OpenVINO 推理设备：auto=AUTO（优先 NPU/GPU 再回退 CPU），"
             "cpu/gpu/npu 指定设备；仅 OpenVINO 后端生效，失败自动回退默认设备",
    )
    ap.add_argument(
        "--ocr-min-score", type=float, default=DEFAULT_OCR_MIN_SCORE,
        help="OCR 规则命中自动处理阈值；低于阈值的命中进入存疑项",
    )
    ap.add_argument(
        "--allow-remote", action="store_true",
        help="显式允许非 localhost 的 LLM/OCR 端点；可能上传敏感内容",
    )
    args = ap.parse_args()

    if not os.path.isfile(args.input):
        sys.exit("文件不存在: %s" % args.input)
    if (not args.no_llm and not args.allow_remote
            and not ocr_engine._is_loopback_url(args.base_url)):
        sys.exit("模型端点不是 localhost。为避免文档外传，默认拒绝调用；"
                 "确认风险后可显式传 --allow-remote。")
    if args.input.lower().endswith(".doc"):
        sys.exit("不支持旧版 .doc 格式，请先另存为 .docx")
    if args.input.lower().endswith(".ppt"):
        sys.exit("不支持旧版 .ppt 格式，请先另存为 .pptx")

    try:
        text, encoding, fmt = read_text(args.input)
    except ValueError as e:
        sys.exit(str(e))

    out = args.output or os.path.splitext(args.input)[0] + "_detection.json"

    # ---- 图片层：提取嵌入图片并 OCR（txt 无图片层）----
    images = []
    img_hits = []
    img_uncertain = []
    ocr_lines = []
    ocr_used = False
    img_dir = os.path.splitext(os.path.abspath(out))[0] + "_images"
    if fmt in ("docx", "pptx", "pdf"):
        os.makedirs(img_dir, exist_ok=True)
        try:
            if fmt == "pdf":
                images = collect_images_pdf(args.input, img_dir)
            elif fmt == "pptx":
                images = collect_images_pptx(args.input, img_dir)
            else:
                images = collect_images_docx(args.input, img_dir)
        except Exception as e:
            print("[警告] 嵌入图片提取失败（%s），跳过图片层。" % e, file=sys.stderr)
            images = []
        if images:
            img_hits, img_uncertain, ocr_lines, ocr_used = scan_images(
                images,
                args.ocr_url,
                ocr_backend=args.ocr_backend,
                min_score=args.ocr_min_score,
                allow_remote=args.allow_remote,
                device=args.device,
            )
            if not ocr_used:
                print("[警告] OCR 引擎不可用，已跳过图片层敏感检测（文本层不受影响）。"
                      "安装本地引擎: pip install rapidocr_openvino 或 rapidocr_onnxruntime；"
                      "或启动 OCR 服务后设置 DESENSITIZE_OCR_URL。", file=sys.stderr)
    if fmt == "pdf" and not text.strip() and not ocr_lines:
        sys.exit("PDF 未提取到文本且未从图片 OCR 到内容，可能为纯扫描版。"
                 "请确认已安装 OCR 引擎（rapidocr_openvino / rapidocr_onnxruntime）。")

    # ---- 规则层（文本）----
    high = []
    for i, item in enumerate(rule_scan(text), 1):
        item["id"] = "H%d" % i
        item["context"] = snippet(text, item["value"])
        high.append(item)

    # ---- 图片层规则命中并入，继续编号 ----
    n = len(high)
    for it in img_hits:
        n += 1
        it["id"] = "H%d" % n
        high.append(it)

    # ---- LLM 层（文本 + OCR 文字）----
    uncertain = []
    for item in img_uncertain:
        item["id"] = "U%d" % (len(uncertain) + 1)
        uncertain.append(item)
    llm_used = False
    if not args.no_llm:
        llm_text = text + ("\n" + "\n".join(ln["text"] for ln in ocr_lines) if ocr_lines else "")
        try:
            raw = llm_scan(llm_text, args.base_url, args.model, args.api_key)
            llm_used = True
        except Exception as e:  # 端点不可达/超时/返回异常 → 降级
            print("[警告] 模型端点不可用（%s），已降级为纯规则检测。" % e, file=sys.stderr)
        else:
            existing = set(h["value"] for h in high)
            for it in raw:
                if it["value"] in existing:
                    continue
                existing.add(it["value"])
                it["id"] = "U%d" % (len(uncertain) + 1)
                img_loc, ocr_line = locate_in_ocr(it["value"], ocr_lines)
                if img_loc:
                    it["source"] = "图片" + img_loc["img_id"]
                    it["image"] = img_loc
                    it["context"] = ocr_line
                else:
                    it["context"] = snippet(text, it["value"])
                uncertain.append(it)

    # 图片引用写入结果（apply 阶段据此定位与处置，并在结束后清理临时图）
    images_meta = []
    for im in images:
        meta = {"img_id": im["img_id"], "w": im.get("w"), "h": im.get("h"),
                "sha1": im.get("sha1")}
        for key in ("placements", "slide", "shape_id", "left", "top",
                    "width", "height", "partname"):
            if key in im:
                meta[key] = im[key]
        images_meta.append(meta)

    result = {
        "schema_version": 2,
        "created_by": "local-doc-desensitize",
        "source": os.path.abspath(args.input),
        "source_sha256": file_sha256(args.input),
        "format": fmt,
        "encoding": encoding,
        "llm_used": llm_used,
        "ocr_used": ocr_used,
        "ocr_engine": ocr_engine.get_backend_info(),
        "ocr_backends_used": sorted(
            {line.get("backend", "unknown") for line in ocr_lines}
            | ({ocr_engine.get_backend_info().get("backend", "unknown")} if ocr_used else set())
        ),
        "ocr_min_score": args.ocr_min_score,
        "coverage_complete": not images or ocr_used,
        "images": images_meta,
        "images_dir": img_dir if images else None,
        "high_confidence": high,
        "uncertain": uncertain,
    }
    # 中间文件含敏感原文；新建时使用仅当前用户可读写的权限。
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    img_info = ", 图片 %d 张(OCR %s)" % (len(images), "已用" if ocr_used else "未用") \
        if fmt != "txt" else ""
    print("检测完成: 高置信 %d 项, 存疑 %d 项 (LLM %s)%s"
          % (len(high), len(uncertain), "已使用" if llm_used else "未使用", img_info))
    print("结果文件: %s" % out)
    print("OCR 后端: %s" % result["ocr_engine"].get("backend", "none"))
    if not result["coverage_complete"]:
        print("[警告] 文档含图片但没有可用 OCR，图片层覆盖不完整。", file=sys.stderr)


if __name__ == "__main__":
    main()
