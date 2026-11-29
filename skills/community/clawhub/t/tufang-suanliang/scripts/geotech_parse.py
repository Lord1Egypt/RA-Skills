#!/usr/bin/env python3
"""地勘报告 → 钻孔结构化数据（geotech-boreholes/v1）。

为什么要单独一个入口
--------------------
土方算量只有三样外部依据：**原地面、设计面、土层**。设计面来自图纸，原地面和
土层都来自地勘报告——而报告是给人看的，不是给程序看的：勘探点一览表在附录、
柱状表在另一章、水位散落在文字里。造价员实际拿到的是 PDF 或 Word，手抄一遍
就必然出错，抄的人自己也不知道抄错了。

本脚本只做一件事：把报告里的**表**读成 `boreholes[]`，让 `site`、`stratum_split`
能直接吃。不做文字推理，不猜设计意图。

支持格式与可靠性（重要，别指望它什么都认）
  .xlsx  纯 stdlib 读（zip + XML），最可靠，勘察单位给的原表就是这个
  .docx  纯 stdlib 读正文段落与表格，可靠（合并单元格已处理）
  .csv/.txt/.md  按分隔符分组成表，可靠（PDF 里复制粘贴出来的通常走这条）
  .doc/.rtf 调系统 textutil 转文本，表格结构会丢，只剩行
  .pdf   自带文本层提取（FlateDecode + ObjStm + ToUnicode CMap）。文本层不足
         40 字符时判为扫描件，转走 OCR
  图片（.png .jpg .tif…）/ 扫描 PDF  走本机离线 OCR（scripts/ocr_bridge.py 调
         image-ocr 技能）。结果一律带 `ocr_degraded=true`：OCR 出来的标高与实测
         标高在数值上无法区分，只有这个标记能区分

退出码
  0   解析成功
  21  文件不可读 / 无可识别数据行 / PDF 文本层不可用且 OCR 也不可用
  22  参数或列映射有误（多表冲突、--cols 下标越界、OCR 列数不一致）
  23  只读到孔口高程，无平面坐标（不能建面，只能做高程校核）
  24  连孔口高程都没有（层底标高无法锚定，不出量）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ocr_bridge  # noqa: E402  同目录，纯 stdlib，不会被环境卡住

SPEC = "geotech-boreholes/v1"

EXIT_OK = 0
EXIT_NO_DATA = 21
EXIT_BAD_INPUT = 22
EXIT_NO_COORD = 23
EXIT_INSUFFICIENT = 24

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

# 字段识别优先级：越靠前越「专用」，先认掉的列不会被后面的通用词抢走。
# 例：`层底标高` 必须判给层底，不能被通用词 `标高` 判成孔口；`稳定水位`
# 必须排在 `初见水位` 前面，因为算量用水位取稳定水位。
FIELDS: list[tuple[str, list[str]]] = [
    ("water_z", ["水位标高", "水位高程", "稳定水位标高", "静止水位标高"]),
    ("water_depth", ["稳定水位", "静止水位", "水位埋深", "地下水位埋深",
                     "初见水位", "地下水位", "水位深度", "水位"]),
    ("layer_bottom_z", ["层底标高", "层底高程", "分层底标高", "层底高"]),
    ("layer_bottom_depth", ["层底深度", "层底埋深", "分层深度", "层底深", "底深"]),
    ("thickness", ["层厚", "分层厚度", "厚度"]),
    ("collar_z", ["孔口高程", "孔口标高", "地面高程", "地面标高", "孔口地面高程",
                  "孔口高", "高程", "标高"]),
    ("depth_m", ["终孔深度", "终孔深", "钻探深度", "设计孔深", "孔深"]),
    ("soil", ["土层名称", "岩土名称", "地层名称", "岩土描述", "地层岩性",
              "岩性", "土名", "土类", "名称"]),
    ("x", ["x坐标", "e坐标", "东坐标", "坐标x", "横坐标", "x", "e"]),
    ("y", ["y坐标", "n坐标", "北坐标", "坐标y", "纵坐标", "y", "n"]),
    ("layer_no", ["层号", "层序", "地层编号", "土层编号", "层编号"]),
    ("spt", ["标贯", "实测击数", "击数"]),
    ("id", ["孔号", "钻孔编号", "钻孔号", "孔口编号", "探孔编号", "点号", "钻孔", "编号"]),
]

# 表头里出现这些词，说明这一列是「层」级而不是「孔」级
STRATA_HINT = ("土层名称", "岩土名称", "地层名称", "岩性", "层底", "层厚", "土名")

SKIP_IDS = {"合计", "小计", "平均", "平均值", "最大值", "最小值", "统计", "备注",
            "总数", "孔数", "—", "-", "/", "－"}

# 国内常用投影坐标与高程的值域（与 survey_ingest.py 同一套判据）。
# 用途：没认出表头时按惯例列序取数，取完必须拿值域反查一遍——列序猜错时，
# 数字本身依然「像样」，只有值域能戳穿（例如把孔深当成了孔口高程）。
EAST_MIN, EAST_MAX = 100_000, 1_000_000
EAST_ZONE_MIN, EAST_ZONE_MAX = 10_000_000, 99_000_000
NORTH_MIN, NORTH_MAX = 1_500_000, 6_500_000
Z_MIN, Z_MAX = -500, 9000


# ---------------------------------------------------------------- 文本工具


def norm(s) -> str:
    """表头归一化：全角转半角、去空白、去单位括号、小写。

    中文表头里单位写法千奇百怪——`孔口高程(m)`、`孔口高程（米）`、`孔口高程
    /m`——这些都必须落到同一个键上，否则同一个字段在两张表里会被认成两列。
    """
    t = unicodedata.normalize("NFKC", "" if s is None else str(s))
    t = t.replace("\u3000", " ")
    t = re.sub(r"[（(][^）)]*[）)]", "", t)
    t = re.sub(r"[\s\u00a0]+", "", t)
    t = t.replace("／", "/").replace("：", ":")
    return t.lower()


def to_num(v) -> float | None:
    """单元格取数。允许 `49.65`、`49.65m`、`1,234.5`、`+0.30`、`12.0*`。

    只取一个数：勘察表里 `层底深度` 常写成 `12.00` 或 `12.00(未穿)`，取首个
    数字是对的；出现两个数（如 `12.0~13.5`）则放弃，因为取哪一个都是猜。
    """
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "").replace("，", "")
    if not s or s in SKIP_IDS:
        return None
    nums = re.findall(r"[-+]?\d+(?:\.\d+)?", s)
    if len(nums) != 1:
        return None
    try:
        return float(nums[0])
    except ValueError:
        return None


def clean_id(v) -> str:
    s = unicodedata.normalize("NFKC", "" if v is None else str(v))
    s = re.sub(r"[\s\u00a0]+", "", s)
    s = s.strip("*＊·、,，:：")
    return s


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text_any(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), "utf-8(replace)"


# ---------------------------------------------------------------- xlsx（纯 stdlib）


def _col_index(ref: str) -> tuple[int, int]:
    m = re.match(r"([A-Za-z]+)(\d+)", ref or "")
    if not m:
        return 0, 0
    n = 0
    for ch in m.group(1).upper():
        n = n * 26 + (ord(ch) - 64)
    return n - 1, int(m.group(2)) - 1


def _xlsx_sheet_names(zf: zipfile.ZipFile) -> dict[str, str]:
    """sheet 名 → 包内路径。`--sheet` 按用户看到的名字选，不能按 sheet1.xml 猜。"""
    try:
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    except (KeyError, ET.ParseError):
        return {}
    rid2target = {}
    for r in rels:
        rid2target[r.get("Id")] = r.get("Target", "")
    out = {}
    for sh in wb.iter(f"{S}sheet"):
        rid = sh.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        tgt = rid2target.get(rid, "")
        if not tgt:
            continue
        if not tgt.startswith("/"):
            tgt = "xl/" + tgt.lstrip("/")
        out[sh.get("name", "")] = tgt.lstrip("/")
    return out


def read_xlsx(path: Path, sheet: str | None = None) -> dict:
    zf = zipfile.ZipFile(path)
    shared: list[str] = []
    if "xl/sharedStrings.xml" in zf.namelist():
        root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
        for si in root.iter(f"{S}si"):
            shared.append("".join(t.text or "" for t in si.iter(f"{S}t")))

    names = _xlsx_sheet_names(zf)
    targets = [names[sheet]] if sheet and sheet in names else \
        [n for n in zf.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)]
    if sheet and sheet not in names and names:
        raise KeyError(f"工作簿无名为「{sheet}」的表，可选：{'/'.join(names)}")

    tables = []
    for tgt in sorted(targets, key=lambda s: (len(s), s)):
        try:
            root = ET.fromstring(zf.read(tgt))
        except (KeyError, ET.ParseError):
            continue
        rows: list[list] = []
        for r in root.iter(f"{S}row"):
            cells: dict[int, str] = {}
            for c in r.iter(f"{S}c"):
                ci, _ = _col_index(c.get("r", ""))
                t = c.get("t")
                if t == "s":
                    v = c.find(f"{S}v")
                    val = shared[int(v.text)] if v is not None and v.text else ""
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(f"{S}t"))
                else:
                    v = c.find(f"{S}v")
                    val = v.text if v is not None and v.text else ""
                if val not in ("", None):
                    cells[ci] = str(val).strip()
            if not cells:
                continue
            width = max(cells) + 1
            row = [cells.get(i, "") for i in range(width)]
            rows.append(row)
        if rows:
            label = next((k for k, v in names.items() if v == tgt), Path(tgt).stem)
            tables.append({"rows": rows, "name": f"{path.name}:{label}", "kind": "xlsx"})
    return {"tables": tables, "lines": [], "kind": "xlsx", "sheets": list(names)}


# ---------------------------------------------------------------- docx（纯 stdlib）


def _cell_text(tc) -> str:
    parts = []
    for p in tc.iter(f"{W}p"):
        seg = "".join(t.text or "" for t in p.iter(f"{W}t"))
        if seg.strip():
            parts.append(seg.strip())
    return " ".join(parts)


def read_docx(path: Path) -> dict:
    """正文段落 + 表格。

    只读 `word/document.xml`，不跟 header/footer：勘探点表不会放在页眉里。
    合并单元格：横向 gridSpan 复制到每一列（否则表头「高程」跨两列时，
    后一列会变成空表头，水位那一列就丢了）；纵向 vMerge 续格沿用上一行。
    """
    zf = zipfile.ZipFile(path)
    try:
        xml = zf.read("word/document.xml")
    except KeyError:
        raise KeyError("docx 内找不到 word/document.xml（可能是 .doc 改后缀）")
    root = ET.fromstring(xml)
    body = root.find(f"{W}body")
    tables, lines = [], []
    if body is None:
        return {"tables": [], "lines": [], "kind": "docx"}

    for el in body:
        if el.tag == f"{W}p":
            seg = "".join(t.text or "" for t in el.iter(f"{W}t")).strip()
            if seg:
                lines.append(seg)
        elif el.tag == f"{W}tbl":
            rows = []
            for tr in el.findall(f"{W}tr"):
                row: list[str] = []
                for tc in tr.findall(f"{W}tc"):
                    txt = _cell_text(tc)
                    span = 1
                    pr = tc.find(f"{W}tcPr")
                    if pr is not None:
                        gs = pr.find(f"{W}gridSpan")
                        if gs is not None:
                            try:
                                span = max(1, int(gs.get(f"{W}val")))
                            except (TypeError, ValueError):
                                span = 1
                    row.append(txt)
                    row.extend([txt] * (span - 1))
                if any(c.strip() for c in row):
                    rows.append(row)
            if len(rows) >= 2:
                tables.append({"rows": rows, "name": f"{path.name}:表{len(tables)+1}",
                               "kind": "docx"})
    return {"tables": tables, "lines": lines, "kind": "docx"}


# ---------------------------------------------------------------- 纯文本 / csv


def sniff_delim(lines: list[str]) -> str | None:
    """先判全文分隔符，再逐行切。

    不能逐行猜：`松散，含建筑垃圾` 里也有逗号，逐行判会把描述列切碎。按整份
    文件看「每行都有 N 个分隔符」的一致性，才是表格而不是散文。
    """
    best = None
    for d in ("\t", ",", ";", "|", "，"):
        counts = [ln.count(d) for ln in lines if ln.strip()]
        if not counts:
            continue
        good = [c for c in counts if c >= 2]
        coverage = len(good) / len(counts)
        if coverage < 0.6 or not good:
            continue
        mode = max(set(good), key=good.count)
        share = sum(1 for c in good if c == mode) / len(good)
        score = (coverage * share, mode)
        if best is None or score > best[1]:
            best = (d, score)
    return best[0] if best else None


def _split_row(line: str, delim: str | None = None) -> list[str] | None:
    s = line.rstrip("\n\r")
    if not s.strip():
        return None
    if delim:
        parts = [p.strip() for p in s.split(delim)]
        return parts if len(parts) >= 2 else None
    if "\t" in s:
        return [p.strip() for p in s.split("\t")]
    parts = [p.strip() for p in re.split(r" {2,}|\u3000{2,}", s) if p.strip()]
    if len(parts) >= 2:
        return parts
    toks = s.split()
    if len(toks) >= 3:
        head = toks[0]
        rest_numeric = all(to_num(t) is not None for t in toks[1:])
        # 表头行（含关键词）没有数字，靠关键词放行
        headerish = any(kw in norm(s) for _, kws in FIELDS for kw in kws)
        if rest_numeric or headerish or re.fullmatch(r"[A-Za-z]{1,4}[-－—]?\d{1,5}", head):
            return toks
    return None


def tables_from_lines(lines: list[str], name: str, delim: str | None = None) -> list[dict]:
    """把连续等列数的行并成一张表。

    纯文本没有单元格概念，只能靠「行→列数」的突变来断表。勘察报告导出成 txt
    后，表格之间夹着标题行（列数不同），正好当分界。
    """
    tables: list[dict] = []
    buf: list[list[str]] = []
    width = -1
    for ln in lines:
        row = _split_row(ln, delim)
        if row is None:
            if len(buf) >= 2:
                tables.append({"rows": buf, "name": name, "kind": "text"})
            buf, width = [], -1
            continue
        if width == -1:
            width = len(row)
        if len(row) != width:
            if len(buf) >= 2:
                tables.append({"rows": buf, "name": name, "kind": "text"})
            buf, width = [row], len(row)
            continue
        buf.append(row)
    if len(buf) >= 2:
        tables.append({"rows": buf, "name": name, "kind": "text"})
    return tables


def read_text_table(path: Path) -> dict:
    text, enc = read_text_any(path)
    lines = [ln for ln in text.splitlines()]
    delim = sniff_delim(lines)
    return {"tables": tables_from_lines(lines, f"{path.name}:文本表", delim),
            "lines": [ln for ln in lines if ln.strip()],
            "kind": path.suffix.lower().lstrip("."), "encoding": enc,
            "delimiter": delim}


# ---------------------------------------------------------------- pdf（自建文本层）


OBJ_RE = re.compile(rb"(\d+)\s+(\d+)\s+obj\b(.*?)\bendobj", re.S)


def _inflate(data: bytes) -> bytes:
    for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
        try:
            return zlib.decompress(data, wbits)
        except zlib.error:
            continue
    return b""


def _stream_bytes(body: bytes) -> bytes:
    m = re.search(rb"stream\r?\n", body)
    if not m:
        return b""
    start = m.end()
    end = body.find(b"endstream", start)
    if end < 0:
        end = len(body)
    raw = body[start:end].rstrip(b"\r\n")
    if b"/FlateDecode" in body[:m.start()]:
        return _inflate(raw)
    return raw


def _png_from_raw(w: int, h: int, channels: int, data: bytes) -> bytes:
    """把手写的像素数组包成 PNG。

    扫描件 PDF 里的位图常常是 FlateDecode 的裸像素，没有容器格式，tesseract 读不了；
    而 PDF 的 Image XObject 本身已经交代了宽高与通道数，加个 PNG 头就能直接用，
    不需要任何图像库，也不需要渲染引擎。
    """
    stride = w * channels
    rows = b"".join(b"\x00" + data[y * stride:(y + 1) * stride] for y in range(h))

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))

    color = 0 if channels == 1 else 2
    ihdr = struct.pack(">IIBBBBB", w, h, 8, color, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def extract_pdf_images(path: Path, outdir: Path) -> tuple[list[Path], list[str]]:
    """从 PDF 里直接抽出页面位图，供 OCR 用。

    这是扫描件的正解：扫描 PDF 本质就是「一张或多张图 + 一层空壳」，抽原图能
    保住扫描分辨率。走系统渲染（sips）会先降采样到 72dpi 再交出去，中文表格
    基本认不出来——实测整页变成乱码。
    """
    notes: list[str] = []
    try:
        raw = path.read_bytes()
    except OSError as e:
        return [], [f"读不到文件：{e}"]
    objs = _pdf_objects(raw)
    picked: list[tuple[int, bytes, str, int, int]] = []
    for num, body in objs.items():
        head = body[:body.find(b"stream")] if b"stream" in body else body
        if b"/Image" not in head or b"/Width" not in head:
            continue
        wm = re.search(rb"/Width\s+(\d+)", head)
        hm = re.search(rb"/Height\s+(\d+)", head)
        if not wm or not hm:
            continue
        w, h = int(wm.group(1)), int(hm.group(1))
        if w * h < 200 * 200:      # 小图标、印章、条形码，不是正文
            continue
        m = re.search(rb"stream\r?\n", body)
        if not m:
            continue
        start = m.end()
        end = body.find(b"endstream", start)
        data = body[start:(end if end > 0 else len(body))]
        if not data:
            continue
        if b"/DCTDecode" in head:
            picked.append((w * h, data, "jpg", w, h))
        elif b"/JPXDecode" in head:
            picked.append((w * h, data, "jp2", w, h))
        elif b"/FlateDecode" in head:
            bpc = re.search(rb"/BitsPerComponent\s+(\d+)", head)
            if bpc and int(bpc.group(1)) != 8:
                notes.append(f"位图 {w}×{h} 为 {bpc.group(1)} bit/通道，暂不支持")
                continue
            channels = 1
            if b"/DeviceRGB" in head:
                channels = 3
            elif b"/DeviceCMYK" in head or b"/Indexed" in head:
                notes.append(f"位图 {w}×{h} 为 CMYK/Indexed，暂不支持")
                continue
            try:
                px = zlib.decompressobj().decompress(bytes(data))
            except zlib.error:
                notes.append(f"位图 {w}×{h} 解压失败")
                continue
            if len(px) < w * h * channels:
                notes.append(f"位图 {w}×{h} 数据不足（{len(px)}/{w*h*channels} 字节）")
                continue
            picked.append((w * h, _png_from_raw(w, h, channels, px), "png", w, h))
        elif b"/CCITTFaxDecode" in head:
            notes.append(f"位图 {w}×{h} 为 CCITT 传真编码（黑白扫描），暂不支持；"
                         f"可用预览导出 PNG 后重跑")
    if not picked:
        notes.append("PDF 里没有可用的位图（可能是矢量绘制的表格或纯文本件）")
        return [], notes
    picked.sort(key=lambda x: -x[0])
    outdir.mkdir(parents=True, exist_ok=True)
    out: list[Path] = []
    for i, (_, data, ext, w, h) in enumerate(picked):
        p = outdir / f"{path.stem}_p{i + 1}.{ext}"
        p.write_bytes(data)
        out.append(p)
    if len(out) > 1:
        notes.append(f"抽出 {len(out)} 张位图（{', '.join(f'{p.name}' for p in out[:3])}"
                     f"{' …' if len(out) > 3 else ''}）")
    return out, notes


def _pdf_objects(raw: bytes) -> dict[int, bytes]:
    objs: dict[int, bytes] = {}
    for m in OBJ_RE.finditer(raw):
        objs[int(m.group(1))] = m.group(3)
    # 对象流：现代 PDF 把大量对象压进 /ObjStm，不展开就找不到 /ToUnicode
    for body in list(objs.values()):
        if b"/ObjStm" not in body:
            continue
        data = _stream_bytes(body)
        if not data:
            continue
        nm = re.search(rb"/N\s+(\d+)", body)
        fm = re.search(rb"/First\s+(\d+)", body)
        if not nm or not fm:
            continue
        n, first = int(nm.group(1)), int(fm.group(1))
        head = data[:first].split()
        for i in range(min(n, len(head) // 2)):
            try:
                num = int(head[i * 2])
                off = int(head[i * 2 + 1])
            except (ValueError, IndexError):
                break
            nxt = int(head[i * 2 + 3]) if i * 2 + 3 < len(head) else len(data) - first
            objs.setdefault(num, data[first + off: first + nxt])
    return objs


def _parse_cmap(data: bytes) -> dict[int, str]:
    """解析 ToUnicode CMap：bfchar 与 bfrange（含连续区间）。"""
    out: dict[int, str] = {}
    txt = data.decode("latin-1", errors="replace")

    def uni(h: str) -> str:
        h = h.strip()
        try:
            b = bytes.fromhex(h)
        except ValueError:
            return ""
        try:
            return b.decode("utf-16-be")
        except UnicodeDecodeError:
            return ""

    for block in re.findall(r"beginbfchar(.*?)endbfchar", txt, re.S):
        for src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block):
            try:
                out[int(src, 16)] = uni(dst)
            except ValueError:
                continue
    for block in re.findall(r"beginbfrange(.*?)endbfrange", txt, re.S):
        for lo, hi, dst in re.findall(
                r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<[0-9A-Fa-f]+>|\[[^\]]*\])", block):
            try:
                a, b = int(lo, 16), int(hi, 16)
            except ValueError:
                continue
            if b < a or b - a > 65535:
                continue
            if dst.startswith("["):
                items = re.findall(r"<([0-9A-Fa-f]+)>", dst)
                for k, it in enumerate(items):
                    if a + k <= b:
                        out[a + k] = uni(it)
            else:
                base = dst.strip("<>")
                try:
                    raw = bytes.fromhex(base)
                except ValueError:
                    continue
                for k in range(b - a + 1):
                    v = int.from_bytes(raw, "big") + k
                    try:
                        out[a + k] = v.to_bytes(max(2, len(raw)), "big").decode("utf-16-be")
                    except (UnicodeDecodeError, OverflowError):
                        break
    return out


def _pdf_font_cmaps(objs: dict[int, bytes]) -> dict[str, dict[int, str]]:
    """字体资源名（/F1）→ Unicode 映射。

    优先按 `/Font << /F1 5 0 R >>` 精确配对；找不到资源字典时，如果整份文件
    只有一个 ToUnicode，就把它当全局映射——单字体表格 PDF 的常见形态。
    """
    cache: dict[int, dict[int, str]] = {}

    def cmap_of(objnum: int) -> dict[int, str]:
        if objnum not in cache:
            body = objs.get(objnum, b"")
            data = _stream_bytes(body)
            cache[objnum] = _parse_cmap(data) if data else {}
        return cache[objnum]

    fonts: dict[str, dict[int, str]] = {}
    for body in objs.values():
        for fm in re.finditer(rb"/Font\s*<<(.*?)>>", body, re.S):
            for name, num in re.findall(rb"/([A-Za-z0-9_.+-]+)\s+(\d+)\s+0\s+R", fm.group(1)):
                fbody = objs.get(int(num), b"")
                tu = re.search(rb"/ToUnicode\s+(\d+)\s+0\s+R", fbody)
                if tu:
                    fonts[name.decode()] = cmap_of(int(tu.group(1)))

    all_tu = [int(m.group(1)) for body in objs.values()
              for m in re.finditer(rb"/ToUnicode\s+(\d+)\s+0\s+R", body)]
    if not fonts and all_tu:
        uniq = sorted(set(all_tu))
        if len(uniq) == 1:
            fonts["*"] = cmap_of(uniq[0])
    return fonts


def _read_literal(content: bytes, i: int) -> tuple[bytes, int]:
    """读 PDF 字面量字符串 `( ... )`，处理转义与嵌套括号。"""
    out = bytearray()
    depth = 0
    i += 1
    n = len(content)
    while i < n:
        ch = content[i:i + 1]
        if ch == b"\\":
            nxt = content[i + 1:i + 2]
            esc = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b",
                   b"f": b"\f", b"(": b"(", b")": b")", b"\\": b"\\"}
            if nxt in esc:
                out += esc[nxt]
                i += 2
                continue
            m = re.match(rb"[0-7]{1,3}", content[i + 1:i + 4])
            if m:
                out.append(int(m.group(0), 8) & 0xFF)
                i += 1 + len(m.group(0))
                continue
            i += 1
            continue
        if ch == b"(":
            depth += 1
            out += ch
            i += 1
            continue
        if ch == b")":
            if depth == 0:
                return bytes(out), i + 1
            depth -= 1
            out += ch
            i += 1
            continue
        out += ch
        i += 1
    return bytes(out), i


def _decode_pdf_string(raw: bytes, cmap: dict[int, str] | None) -> str:
    if cmap:
        txt = "".join(cmap.get((raw[k] << 8) | raw[k + 1], "") for k in range(0, len(raw) - 1, 2))
        if txt and sum(1 for c in txt if c.strip()) >= 0.5 * max(1, len(raw) // 2):
            return txt
    if len(raw) >= 2 and len(raw) % 2 == 0 and raw[:1] == b"\x00":
        try:
            return raw.decode("utf-16-be")
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1", errors="replace")


def _pdf_tokens(content: bytes):
    """内容流分词：字符串、数字、名字、算子。

    逐字符扫描再判断「后面是不是 Tj」的做法会漏掉 `Tm` 定位的换行——生成器
    常用 `1 0 0 1 x y Tm` 换行而不是 `Td`，结果整页挤成一行，表格就没了。
    """
    i, n = 0, len(content)
    while i < n:
        c = content[i:i + 1]
        if c in b" \t\r\n\f\x00":
            i += 1
            continue
        if c == b"(":
            raw, i = _read_literal(content, i)
            yield ("str", raw)
            continue
        if c == b"<" and content[i + 1:i + 2] != b"<":
            end = content.find(b">", i)
            if end < 0:
                return
            hexs = re.sub(rb"[^0-9A-Fa-f]", b"", content[i + 1:end])
            if len(hexs) % 2:
                hexs += b"0"
            try:
                yield ("str", bytes.fromhex(hexs.decode()))
            except ValueError:
                pass
            i = end + 1
            continue
        if c in (b"[", b"]"):
            yield ("arr", c)
            i += 1
            continue
        if c == b"/":
            m = re.match(rb"/([A-Za-z0-9_.+#-]*)", content[i:])
            yield ("name", m.group(1).decode())
            i += m.end()
            continue
        m = re.match(rb"[-+]?\d*\.?\d+", content[i:])
        if m:
            try:
                yield ("num", float(m.group(0)))
            except ValueError:
                yield ("num", 0.0)
            i += m.end()
            continue
        m = re.match(rb"[A-Za-z'\"*]+", content[i:])
        if m:
            yield ("op", m.group(0).decode())
            i += m.end()
            continue
        i += 1


def _content_text(content: bytes, fonts: dict[str, dict[int, str]]) -> str:
    out: list[str] = []
    cur = fonts.get("*")
    nums: list[float] = []
    arr: list[bytes] | None = None
    cur_y: float | None = None
    last_name = ""

    def newline():
        # 不能因为「上一段以空格结尾」就跳过换行：PDF 生成器习惯把整行补空格到
        # 固定宽度，末段一定以空格收尾，按空格判断会导致整页挤成一行。
        if out and not out[-1].endswith("\n"):
            out.append("\n")

    for kind, val in _pdf_tokens(content):
        if kind == "num":
            nums.append(val)  # type: ignore[arg-type]
            continue
        if kind == "name":
            last_name = val  # type: ignore[assignment]
            continue
        if kind == "arr":
            if val == b"[":
                arr = []
            elif arr is not None:
                out.append("".join(_decode_pdf_string(s, cur) for s in arr))
                arr = None
            nums = []
            continue
        if kind == "str":
            if arr is not None:
                arr.append(val)  # type: ignore[arg-type]
            else:
                out.append(_decode_pdf_string(val, cur))  # type: ignore[arg-type]
            nums = []
            continue

        op = val
        if op == "Tf":
            cur = fonts.get(last_name, cur)
        elif op == "Tm":
            if len(nums) >= 6:
                y = nums[5]
                if cur_y is not None and abs(y - cur_y) > 0.5:
                    newline()
                cur_y = y
        elif op in ("Td", "TD"):
            if len(nums) >= 2 and abs(nums[-1]) > 0.5:
                newline()
            elif out and not "".join(out[-1:]).endswith((" ", "\n")):
                out.append(" ")
        elif op in ("T*", "'", '"'):
            newline()
        nums = []

    text = "".join(out)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def read_pdf(path: Path) -> tuple[str, dict]:
    """返回（文本, 质量信息）。提不出来就如实说提不出来，不返回半截乱码。"""
    raw = path.read_bytes()
    if not raw.startswith(b"%PDF"):
        return "", {"ok": False, "reason": "文件头不是 %PDF"}
    if b"/Encrypt" in raw[:4000]:
        return "", {"ok": False, "reason": "PDF 已加密（/Encrypt），需先解除保护"}

    objs = _pdf_objects(raw)
    fonts = _pdf_font_cmaps(objs)
    chunks: list[str] = []
    for body in objs.values():
        if b"/ObjStm" in body:
            continue
        data = _stream_bytes(body)
        if not data or (b"Tj" not in data and b"TJ" not in data):
            continue
        chunks.append(_content_text(data, fonts))

    text = "\n".join(chunks)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    good = sum(1 for c in text
               if ("\u4e00" <= c <= "\u9fff") or (c.isascii() and (c.isalnum() or c in " .-_/:()")))
    ratio = good / len(text) if text else 0.0
    digits = sum(1 for c in text if c.isdigit())
    info = {"ok": bool(text) and ratio >= 0.55 and len(text) >= 80,
            "chars": len(text), "printable_ratio": round(ratio, 3),
            "digits": digits, "fonts": len(fonts), "objects": len(objs)}
    if not info["ok"]:
        info["reason"] = ("未提取到可用文本层（扫描件，或 CID 字体缺 ToUnicode 映射）"
                          if text else "无可解析的内容流")
    return text, info


# ---------------------------------------------------------------- 读文件分发


def read_ocr(path: Path, dpi: int = 300) -> dict:
    """走本机离线 OCR，把图片（或扫描版 PDF）还原成表。

    整条链路必须携带 `ocr=True`：OCR 出来的标高与实测标高在数值上无法区分，
    唯一能区分的就是这个标记，丢了标记等于把估算值混进正式量。
    """
    notes: list[str] = []
    sources: list[Path] = []
    if path.suffix.lower() == ".pdf":
        tmpdir = Path(tempfile.mkdtemp(prefix="tufang_ocr_"))
        imgs, ext_notes = extract_pdf_images(path, tmpdir)
        notes.extend(ext_notes)
        sources = imgs
    else:
        sources = [path]
    if not sources:
        return {"tables": [], "lines": [], "kind": "ocr", "ocr": True,
                "ocr_error": "；".join(notes) or "没有可识别的图像"}

    rows: list[list[str]] = []
    header = None
    dropped = 0
    backend = None
    for img in sources:
        r = ocr_bridge.text_table(img)
        if not r.get("ok"):
            notes.append(r.get("error") or f"{img.name} 识别失败")
            continue
        backend = backend or r.get("backend")
        dropped += r.get("dropped", 0)
        if r.get("header") and header is None:
            header = list(r["header"])
        rows.extend(r["rows"])

    if not rows:
        return {"tables": [], "lines": [], "kind": "ocr", "ocr": True,
                "ocr_error": "；".join(notes) or "识别不到表格行",
                "ocr_backend": backend}

    # 多页合并后列数可能不一致，仍按众数留一组，避免跨页错位
    width = max((len(r) for r in rows), default=0)
    counts = {}
    for r in rows:
        counts[len(r)] = counts.get(len(r), 0) + 1
    target = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
    kept = [r for r in rows if len(r) == target]
    dropped += len(rows) - len(kept)
    if header is not None and len(header) != target:
        notes.append(f"表头 {len(header)} 列与表体 {target} 列不一致，按惯例列序取数")
        header = None

    table_rows = ([header] if header else []) + kept
    tables = []
    if len(table_rows) >= 2:
        tables.append({"rows": table_rows, "name": f"{path.name}:OCR表", "kind": "ocr"})
    return {"tables": tables, "lines": ["  ".join(x) for x in table_rows],
            "kind": "ocr", "ocr": True, "ocr_dropped_rows": dropped,
            "ocr_backend": backend,
            "ocr_pages": len(sources),
            "note": "；".join(notes) if notes else None}


def read_document(path: Path, sheet: str | None = None, ocr: str = "auto",
                  dpi: int = 300) -> dict:
    """ocr: auto 仅在没有文本可用时才走识别；on 强制走；off 不走。"""
    suf = path.suffix.lower()
    if suf == ".xlsx":
        return read_xlsx(path, sheet)
    if suf == ".docx":
        return read_docx(path)
    if suf == ".pdf":
        text, info = read_pdf(path)
        lines = [ln for ln in text.splitlines() if ln.strip()]
        if ocr == "on" or (len("".join(lines)) < 40 and ocr != "off"):
            got = read_ocr(path, dpi)
            if got.get("tables"):
                got["pdf"] = info
                got["note"] = (f"PDF 文本层不足 40 字符，判定为扫描件，已从页面位图 "
                               f"{got.get('ocr_pages', 1)} 张走 OCR")
                return got
            # 文字版 PDF 强行 OCR 会失败（页面是矢量文字，抽不出位图）。
            # 这时回退文本层而不是交白卷——用户要的是数据，不是「我已执行 OCR」。
            if lines:
                got.update({"tables": tables_from_lines(lines, f"{path.name}:PDF表"),
                            "lines": lines, "kind": "pdf", "pdf": info,
                            "ocr": False,
                            "note": (got.get("note") or "OCR 未取到表") +
                                    "；文本层可用，已回退用文本层（无需 --ocr on）"})
                return got
            got["pdf"] = info
            return got
        return {"tables": tables_from_lines(lines, f"{path.name}:PDF表"),
                "lines": lines, "kind": "pdf", "pdf": info}
    if suf in ocr_bridge.IMAGE_EXTS:
        if ocr == "off":
            raise KeyError(f"{suf} 是图片，必须走 OCR；当前 --ocr off，无法读取")
        return read_ocr(path, dpi)
    if suf in (".txt", ".csv", ".md", ".tsv", ".dat"):
        return read_text_table(path)
    if suf in (".doc", ".rtf", ".html", ".htm"):
        if not shutil.which("textutil"):
            raise KeyError(f"{suf} 需要系统 textutil，本机没有；请另存为 .docx 或 .xlsx")
        res = subprocess.run(["textutil", "-convert", "txt", "-stdout", str(path)],
                             capture_output=True)
        if res.returncode != 0:
            raise KeyError(f"textutil 转换失败：{res.stderr.decode('utf-8', 'replace')[:200]}")
        text = res.stdout.decode("utf-8", "replace")
        lines = [ln for ln in text.splitlines() if ln.strip()]
        return {"tables": tables_from_lines(lines, f"{path.name}:文本表"),
                "lines": lines, "kind": "textutil"}
    raise KeyError(f"不支持的格式 {suf}；支持 .xlsx .docx .pdf .csv .txt .md .doc .rtf "
                   f"与图片（.png .jpg .tif 等，走 OCR）")


# ---------------------------------------------------------------- 表头识别


def _header_variants(row1: list[str], row2: list[str] | None, width: int) -> list[list[str]]:
    """一列可能有三种写法：单行、上下拼接、只有下行。三种都拿去匹配。"""
    out = []
    for i in range(width):
        a = norm(row1[i]) if i < len(row1) else ""
        b = norm(row2[i]) if row2 is not None and i < len(row2) else ""
        variants = [v for v in (a, a + b, b) if v]
        out.append(variants)
    return out


def _pick(headers: list[list[str]], kws: list[str], used: set[int]) -> int | None:
    """按关键词优先级找列：同一关键词命中多列时取最左，避免把「孔深」认到备注列。"""
    for kw in kws:
        for i, vs in enumerate(headers):
            if i in used:
                continue
            for v in vs:
                if len(kw) == 1 and kw.isascii():
                    if v == kw:
                        return i
                elif kw in v:
                    return i
    return None


def _headerish(row: list) -> bool:
    """这一行像不像表头：非数字单元格占多数，且不是孔号开头的记录行。"""
    vals = [str(c).strip() for c in row if str(c).strip()]
    if not vals:
        return False
    nonzero = sum(1 for v in vals if to_num(v) is None)
    return nonzero / len(vals) >= 0.6


def map_header(rows: list[list]) -> dict | None:
    """识别表头并给出字段→列号。

    三种表头形态都要认：
      单行          `孔号 | 坐标X | 孔口高程(m) | 孔深(m)`
      双行合并      `孔号 | 坐标 | 高程` + `| X | Y | 孔口 | 水位`
      上带标题行    `表3 勘探点主要数据一览表` 单独占一行，只有 1 个单元格
    双行只在第二行「确实不像数据行」时才启用——否则会把第一个钻孔当表头吃掉。
    """
    lead = 0
    while lead < min(3, len(rows) - 1) and \
            sum(1 for c in rows[lead] if str(c).strip()) < 2:
        lead += 1
    probe = rows[lead:lead + 3]
    if not probe:
        return None
    width = max(len(r) for r in probe)

    cands = [(1, probe[0], None)]
    if len(probe) > 1 and _headerish(probe[1]):
        cands.append((2, probe[0], probe[1]))

    best = None
    for span, r1, r2 in cands:
        hs = _header_variants([str(c) for c in r1],
                              [str(c) for c in r2] if r2 is not None else None, width)
        used: set[int] = set()
        fields: dict[str, int] = {}
        for key, kws in FIELDS:
            idx = _pick(hs, kws, used)
            if idx is not None:
                fields[key] = idx
                used.add(idx)
        if "id" not in fields:
            continue
        score = len(fields)
        if best is None or score > best["score"]:
            best = {"fields": fields, "header_rows": lead + span, "score": score,
                    "lead_rows": lead, "header_span": span}
    if best is None or best["score"] < 3:
        return None
    return best


def is_strata_table(fields: dict, rows: list[list]) -> bool:
    if any(k in fields for k in ("soil", "layer_bottom_depth", "layer_bottom_z")):
        return True
    # 表头没认出来时，用「同一孔号重复出现」判定分层表：孔口表一孔一行
    ids = [clean_id(r[fields["id"]]) for r in rows
           if fields["id"] < len(r) and clean_id(r[fields["id"]])]
    return len(ids) != len(set(ids)) and len(ids) >= 4


# ---------------------------------------------------------------- 记录抽取


def rows_to_records(table: dict, mapping: dict) -> list[dict]:
    fields = mapping["fields"]
    start = mapping["header_rows"]
    recs = []
    for offset, row in enumerate(table["rows"][start:]):
        idx = fields["id"]
        if idx >= len(row):
            continue
        hid = clean_id(row[idx])
        if not hid or hid in SKIP_IDS or len(hid) > 24:
            continue
        rec = {"id": hid, "_row": start + offset + 1}
        for key, col in fields.items():
            if key == "id" or col >= len(row):
                continue
            val = row[col]
            if key in ("soil",):
                s = re.sub(r"\s+", " ", str(val)).strip()
                if s and s not in SKIP_IDS:
                    rec[key] = s
            elif key == "layer_no":
                rec[key] = clean_id(val) or None
            else:
                n = to_num(val)
                if n is not None:
                    rec[key] = n
        if len(rec) > 2:
            recs.append(rec)
    return recs


def convention_records(table: dict, cols: dict | None) -> list[dict]:
    """无表头时按下标取列。默认顺序是国内勘探点一览表惯例，且必须标记为未确认。"""
    order = cols or {"id": 0, "x": 1, "y": 2, "collar_z": 3, "depth_m": 4, "water_depth": 5}
    recs = []
    for offset, row in enumerate(table["rows"]):
        if order["id"] >= len(row):
            continue
        hid = clean_id(row[order["id"]])
        if not hid or hid in SKIP_IDS or len(hid) > 24:
            continue
        rec = {"id": hid, "_row": offset + 1, "_convention": True}
        for key, col in order.items():
            if key == "id" or col is None or col >= len(row):
                continue
            n = to_num(row[col])
            if n is not None:
                rec[key] = n
        if sum(1 for k in rec if not k.startswith("_")) >= 2:
            recs.append(rec)
    return recs


# ---------------------------------------------------------------- 组装


def attach_strata(hole: dict, rows: list[dict], issues: list[dict]) -> None:
    """把某孔的分层行按层序接起来，层顶取上一层层底，首层取孔口高程。

    z 与埋深谁先谁后不该由程序决定：两个都给了就互相校核，只给一个就用那个。

    层底缺失分三遍补，**补法必须区分「推得出来」和「猜出来的」**：

    1. 正向：z / 埋深 / 上层层底减层厚；
    2. 反向：某层缺层底，但**下一层给了层底和层厚** → 下一层层顶就是这层层底，
       这是精确反推，不是估算；末层缺失时用孔深（终孔位置）兜底，同样精确；
    3. 均摊：整段连续缺层底、下方又只有「层底已知但没给层厚」的层，只能把这段
       总厚按层数平分，标 `estimated=true`、`thickness_source="even_split"`，
       并且**不计入土类的平均层厚**——均摊出来的厚度进了换填量估算就是假精度。

    三条都不成立时仍然跳过该层并提示，不硬编一个数。
    """
    collar = hole.get("collar_z")
    depth = hole.get("depth_m")

    # ---- 第 1 遍：正向解析
    items: list[dict] = []
    for r in rows:
        bot, src = None, None
        if r.get("layer_bottom_z") is not None:
            bot, src = r["layer_bottom_z"], "z"
        elif r.get("layer_bottom_depth") is not None and collar is not None:
            bot, src = collar - r["layer_bottom_depth"], "depth"
        items.append({"r": r, "bot": bot, "src": src})

    prev = collar
    for it in items:
        if it["bot"] is None and it["r"].get("thickness") is not None and prev is not None:
            it["bot"] = prev - it["r"]["thickness"]
            it["src"] = "thickness"
        prev = it["bot"]

    # ---- 第 2 遍：由下一层层底+层厚反推本层层底（精确，不改任何已知值）
    #      只认「下一层的层底」和「下一层的层厚」两个已知量：层顶不是独立数据，
    #      它就是上一层的层底，拿它当依据会绕回自己。
    for i in range(len(items) - 2, -1, -1):
        it, nxt = items[i], items[i + 1]
        if it["bot"] is None and nxt["bot"] is not None \
                and nxt["r"].get("thickness") is not None:
            it["bot"] = nxt["bot"] + nxt["r"]["thickness"]
            it["src"] = "bounded_below"

    # ---- 第 3 遍：末段（贴孔底）缺失，用孔深定总厚后均摊
    #      这是唯一自洽的均摊场景：下界是孔底这个物理事实，不牵涉任何层顶。
    #      中间段若下方层没给层厚，就没有任何可用下界——宁可报缺，不把「下方层
    #      的层底」硬当成这层的层底，那样会把已知值一起算错。
    bore_bottom = collar - depth if (collar is not None and depth is not None) else None
    if bore_bottom is not None and items and items[-1]["bot"] is None:
        j = len(items) - 1
        while j - 1 >= 0 and items[j - 1]["bot"] is None:
            j -= 1
        top = items[j - 1]["bot"] if j > 0 else collar
        seg = items[j:]
        total = (top - bore_bottom) if top is not None else None
        if total is not None and total > 0:
            each = total / len(seg)
            for k, it in enumerate(seg):
                it["bot"] = top - each * (k + 1)
                it["src"] = "borehole_bottom" if len(seg) == 1 else "even_split"
            if len(seg) > 1:
                nos = "、".join(str(seg[k]["r"].get("layer_no") or j + k + 1)
                                for k in range(len(seg)))
                issues.append({
                    "level": "soft", "code": "E_LAYER_EVEN_SPLIT", "hole": hole["id"],
                    "msg": f"末段第 {nos} 层均缺层底深度，按孔深 {depth:.2f} m 定总厚 "
                           f"{total:.2f} m 后 {len(seg)} 层均摊（每层 {each:.2f} m），"
                           f"须回柱状图核对"})

    # ---- 组装 + 校验
    strata: list[dict] = []
    prev = collar
    for it in items:
        r = it["r"]
        bot = it["bot"]
        if bot is None:
            issues.append({"level": "soft", "code": "E_LAYER_INCOMPLETE", "hole": hole["id"],
                           "msg": f"第 {r.get('layer_no') or len(strata)+1} 层缺层底深度/标高，"
                                  f"上下都无依据可推，已跳过"})
            continue
        top = prev
        if r.get("layer_bottom_depth") is not None and collar is not None:
            z_from_depth = collar - r["layer_bottom_depth"]
            if abs(z_from_depth - bot) > 0.05 and r.get("layer_bottom_z") is not None:
                issues.append({"level": "soft", "code": "E_Z_DEPTH_MISMATCH", "hole": hole["id"],
                               "msg": f"层底标高 {bot:.2f} 与「孔口 {collar:.2f} − 埋深 "
                                      f"{r['layer_bottom_depth']:.2f}」算得 {z_from_depth:.2f} 不符"})
        if top is not None and bot >= top:
            issues.append({"level": "hard", "code": "E_LAYER_NONMONO", "hole": hole["id"],
                           "msg": f"层底 {bot:.2f} 不低于层顶 {top:.2f}，层序或标高有误"})
        th = r.get("thickness")
        if th is not None and top is not None and abs((top - bot) - th) > 0.05 \
                and it["src"] != "thickness":
            issues.append({"level": "soft", "code": "E_THICKNESS_MISMATCH", "hole": hole["id"],
                           "msg": f"层厚 {th:.2f} 与层顶−层底 {(top-bot):.2f} 不符"})
        strata.append({
            "no": r.get("layer_no") or len(strata) + 1,
            "soil_class": r.get("soil") or "未分类",
            "top_z": None if top is None else round(top, 3),
            "bottom_z": round(bot, 3),
            "thickness_m": None if top is None else round(top - bot, 3),
            "thickness_source": it["src"],
            "estimated": it["src"] == "even_split",
        })
        prev = bot

    hole["strata"] = strata
    hole["strata_estimated_layers"] = sum(1 for s in strata if s["estimated"])
    if strata and strata[-1]["bottom_z"] is not None:
        hole["strata_bottom_z"] = strata[-1]["bottom_z"]
        if hole.get("depth_m") and collar is not None:
            drilled = collar - strata[-1]["bottom_z"]
            if abs(drilled - hole["depth_m"]) > 0.1:
                issues.append({"level": "soft", "code": "E_STRATA_VS_DEPTH", "hole": hole["id"],
                               "msg": f"分层累计 {drilled:.2f} m 与孔深 {hole['depth_m']:.2f} m 差 "
                                      f"{abs(drilled-hole['depth_m']):.2f} m"})


def convention_plausible(recs: list[dict]) -> list[dict]:
    """没表头时按惯例取数列，事后必须用值域反查。

    这一步不能省：列序猜错时数字仍然「像样」——若把孔深当孔口高程，得到的是
    9.50 而不是 49.65，人眼一眼看不出错，但整场挖填会差出好几米。值域能戳穿它。
    """
    out = []
    xs = [r["x"] for r in recs if r.get("x") is not None]
    ys = [r["y"] for r in recs if r.get("y") is not None]
    zs = [r["collar_z"] for r in recs if r.get("collar_z") is not None]

    if xs and not all(EAST_MIN <= v <= EAST_ZONE_MAX for v in xs):
        hint = ""
        # 第 2 列全是 1~30 的整数，几乎一定是「层号」而不是坐标：扫描件的分层表
        # 常常提不出表头，按惯例列序一取就把层号当 X 坐标，后面全错。
        if all(1 <= v <= 30 and float(v).is_integer() for v in xs):
            hint = ("；第 2 列全是 1~30 的整数，更像「层号」——这大概是分层表，"
                    "分层表必须带表头（含「土层名称」「层底深度」），或与孔口表一起给")
        out.append({"level": "hard", "code": "E_COL_ORDER", "hole": None,
                    "msg": f"被当作 X 坐标的列取值 {min(xs):.1f}~{max(xs):.1f}，"
                           f"不像东坐标；列序可能不对，请用 --cols 明确指定{hint}"})
    if ys and not all(NORTH_MIN <= v <= NORTH_MAX for v in ys):
        out.append({"level": "hard", "code": "E_COL_ORDER", "hole": None,
                    "msg": f"被当作 Y 坐标的列取值 {min(ys):.1f}~{max(ys):.1f}，"
                           f"不像北坐标；列序可能不对，请用 --cols 明确指定"})
    if zs and not all(Z_MIN <= v <= Z_MAX for v in zs):
        out.append({"level": "hard", "code": "E_COL_ORDER", "hole": None,
                    "msg": f"被当作孔口高程的列取值 {min(zs):.1f}~{max(zs):.1f}，超出合理范围"})
    elif len(zs) >= 3 and xs:
        # 高程与孔深对调时，最明显的特征是「高程」全都小于「孔深」——钻孔极限
        # 也就几十米，而场地高程从几米到上千米都正常，但极少出现全场高程都
        # 小于本孔最深孔深的情形。用「全场」比用绝对阈值（如 <100m）稳：
        # 沿海场地高程 3~5m 很常见，按绝对阈值会天天误报。
        dps = [r["depth_m"] for r in recs if r.get("depth_m") is not None]
        if dps and max(zs) <= max(dps):
            out.append({"level": "soft", "code": "E_COL_SUSPECT", "hole": None,
                        "msg": f"孔口高程最大 {max(zs):.1f} m 不大于孔深最大 "
                               f"{max(dps):.1f} m，怀疑两列对调，须核对"})
    return out


def run(paths: list[str], sheet: str | None = None, cols: dict | None = None,
        ocr: str = "auto", dpi: int = 300) -> dict:
    issues: list[dict] = []
    holes: dict[str, dict] = {}
    strata_by_hole: dict[str, list[dict]] = {}
    file_meta = []
    table_log = []

    for p in paths:
        path = Path(p)
        if not path.exists():
            raise FileNotFoundError(p)
        doc = read_document(path, sheet, ocr=ocr, dpi=dpi)
        if doc.get("pdf") and not doc["pdf"].get("ok") and not doc.get("tables"):
            issues.append({"level": "hard", "code": "E_PDF_TEXT", "hole": None,
                           "msg": f"{path.name}：{doc['pdf'].get('reason')}。"
                                  f"请在 PDF 里「导出为 Word/Excel」，或用 Acrobat 复制表格存成 CSV"})
        if doc.get("ocr"):
            if doc.get("ocr_error"):
                issues.append({"level": "hard", "code": "E_OCR_FAILED", "hole": None,
                               "msg": f"{path.name}：{doc['ocr_error']}。"
                                      f"扫描件可先导出图片，或设 TUFANG_OCR_CMD 指定识别命令"})
            else:
                msg = (f"{path.name} 走 OCR 识别（{doc.get('ocr_backend')}），"
                       f"数值须与原件逐项核对")
                if doc.get("ocr_dropped_rows"):
                    msg += f"；另有 {doc['ocr_dropped_rows']} 行列数与表体不一致已丢弃"
                if doc.get("note"):
                    msg += f"；{doc['note']}"
                issues.append({"level": "soft", "code": "E_OCR_SOURCE", "hole": None,
                               "msg": msg})
        file_meta.append({
            "path": str(path), "sha256": sha256_file(path), "kind": doc["kind"],
            "tables": len(doc["tables"]), "text_lines": len(doc["lines"]),
            "encoding": doc.get("encoding"), "pdf": doc.get("pdf"),
            "ocr": bool(doc.get("ocr")), "ocr_backend": doc.get("ocr_backend"),
            "ocr_dropped_rows": doc.get("ocr_dropped_rows"),
        })

        parsed_any = False
        for tbl in doc["tables"]:
            mapping = map_header(tbl["rows"])
            if mapping is None:
                recs = convention_records(tbl, cols)
                if not recs:
                    table_log.append({"table": tbl["name"],
                                      "status": "跳过（无表头且无法按下标取数）"})
                    continue
                issues.append({"level": "soft", "code": "E_NO_HEADER", "hole": None,
                               "msg": f"{tbl['name']} 未识别到表头，按"
                                      f"{'指定' if cols else '国内惯例'}列序取数，须逐列核对"})
                if not cols:
                    issues.extend(convention_plausible(recs))
                fields = {"id": 0}
                strata_like = False
                header_rows = 0
            else:
                recs = rows_to_records(tbl, mapping)
                fields = mapping["fields"]
                strata_like = is_strata_table(fields, tbl["rows"][mapping["header_rows"]:])
                header_rows = mapping["header_rows"]

            if not recs:
                table_log.append({"table": tbl["name"], "status": "无有效数据行"})
                continue
            parsed_any = True
            table_log.append({
                "table": tbl["name"], "status": "分层表" if strata_like else "孔口表",
                "rows": len(recs), "columns": {k: v for k, v in sorted(fields.items())},
                "header_rows": header_rows,
            })

            for r in recs:
                hid = r["id"]
                hole = holes.setdefault(hid, {"id": hid, "x": None, "y": None,
                                              "collar_z": None, "depth_m": None,
                                              "water_depth_m": None, "_sources": [],
                                              "_ocr": False})
                if doc.get("ocr"):
                    hole["_ocr"] = True
                if str(tbl["name"]) not in hole["_sources"]:
                    hole["_sources"].append(str(tbl["name"]))
                for key in ("x", "y", "collar_z", "depth_m", "water_depth", "water_z"):
                    if key not in r:
                        continue
                    tgt = "water_depth_m" if key == "water_depth" else key
                    if hole.get(tgt) is None:
                        hole[tgt] = r[key]
                    elif abs((hole[tgt] or 0) - r[key]) > 1e-6 and key in ("collar_z", "x", "y"):
                        issues.append({"level": "soft", "code": "E_CONFLICT", "hole": hid,
                                       "msg": f"{key} 在两处表里不一致：{hole[tgt]} vs {r[key]}，"
                                              f"取先出现的"})
                if strata_like and "soil" in r:
                    srow = {"layer_no": r.get("layer_no"), "soil": r.get("soil"),
                            "layer_bottom_z": r.get("layer_bottom_z"),
                            "layer_bottom_depth": r.get("layer_bottom_depth"),
                            "thickness": r.get("thickness")}
                    if any(v is not None for v in srow.values() if v is not None):
                        # 层底/层厚都空的行也要留下：柱状图的末层常只写土名不写层底，
                        # 由 attach_strata 用孔深兜底；在这里提前丢掉就再没机会补。
                        if not strata_by_hole.get(hid):
                            strata_by_hole[hid] = []
                        if srow["soil"] or srow.get("layer_bottom_depth") is not None:
                            strata_by_hole[hid].append(srow)

        if not parsed_any:
            issues.append({"level": "soft", "code": "E_NO_TABLE", "hole": None,
                           "msg": f"{path.name} 里没有解析出可用的表"})

    # ---- 分层挂接 + 校验
    for hid, hole in holes.items():
        rows = strata_by_hole.get(hid) or []
        if rows:
            attach_strata(hole, rows, issues)
        else:
            hole["strata"] = []
        if hole.get("water_z") is None and hole.get("water_depth_m") is not None \
                and hole.get("collar_z") is not None:
            hole["water_z"] = round(hole["collar_z"] - hole["water_depth_m"], 3)
        if hole.get("collar_z") is None:
            issues.append({"level": "hard", "code": "E_NO_COLLAR", "hole": hid,
                           "msg": "缺孔口高程，层底标高无法锚定，本孔不能用于算量"})
        if hole.get("x") is None or hole.get("y") is None:
            issues.append({"level": "soft", "code": "E_NO_COORD", "hole": hid,
                           "msg": "缺平面坐标，只能做高程校核，不能建面"})
        if hole.get("water_depth_m") is not None and hole.get("depth_m") is not None \
                and hole["water_depth_m"] > hole["depth_m"] + 0.05:
            issues.append({"level": "soft", "code": "E_WATER_TOO_DEEP", "hole": hid,
                           "msg": f"水位埋深 {hole['water_depth_m']:.2f} 大于孔深 {hole['depth_m']:.2f}"})
        hole["has_coords"] = hole.get("x") is not None and hole.get("y") is not None

    result = sorted(holes.values(), key=lambda h: (_hole_sort_key(h["id"])))
    return {"boreholes": result, "issues": issues, "files": file_meta,
            "tables": table_log}


def _hole_sort_key(hid: str):
    m = re.match(r"([A-Za-z\u4e00-\u9fff]*)[-－—]?(\d+)", hid)
    if m:
        return (m.group(1), int(m.group(2)), hid)
    return (hid, 0, hid)


# ---------------------------------------------------------------- 汇总与输出


def classify_soil(name: str) -> str:
    """归并土类。算量分账只需要「填土/淤泥/黏性土/砂土/碎石土/岩石」这几档，
    勘察的细分命名（粉质黏土、中砂、强风化泥岩）保留原名也保留归并名。"""
    n = norm(name)
    rules = [
        ("杂填土", ["杂填土", "素填土", "填土", "人工填土", "冲填土"]),
        ("淤泥类", ["淤泥", "泥炭", "软土"]),
        ("黏性土", ["黏性土", "粘性土", "黏土", "粘土", "粉质黏", "粉质粘", "粉土", "粉质土"]),
        ("砂土", ["砂土", "砾砂", "细砂", "中砂", "粗砂", "粉砂", "砂"]),
        ("碎石土", ["碎石", "卵石", "圆砾", "角砾", "砾石", "砾类土"]),
        ("岩石", ["岩", "软石", "次坚石", "坚石", "风化", "石"]),
    ]
    for label, kws in rules:
        if any(k in n for k in kws):
            return label
    return "其他"


def summarize(boreholes: list[dict]) -> dict:
    with_collar = [h for h in boreholes if h.get("collar_z") is not None]
    with_coord = [h for h in with_collar if h["has_coords"]]
    layers = [s for h in boreholes for s in h.get("strata") or []]
    classes: dict[str, dict] = {}
    for h in boreholes:
        for s in h.get("strata") or []:
            k = classify_soil(s.get("soil_class") or "")
            d = classes.setdefault(k, {"name": k, "holes": set(), "thickness": [],
                                       "bottom_z": [], "estimated": 0})
            d["holes"].add(h["id"])
            # 均摊出来的层厚不进平均值：这个数会被拿去估换填量与土方比例，
            # 掺进估算值等于给假精度盖了个「实测」的章
            if s.get("estimated"):
                d["estimated"] += 1
            elif s.get("thickness_m") is not None:
                d["thickness"].append(s["thickness_m"])
            if s.get("bottom_z") is not None and not s.get("estimated"):
                d["bottom_z"].append(s["bottom_z"])
    soil = []
    for k, d in sorted(classes.items(), key=lambda kv: -len(kv[1]["holes"])):
        soil.append({
            "name": k, "holes": len(d["holes"]),
            "mean_thickness_m": round(sum(d["thickness"]) / len(d["thickness"]), 2) if d["thickness"] else None,
            "bottom_z_range": ([round(min(d["bottom_z"]), 2), round(max(d["bottom_z"]), 2)]
                               if d["bottom_z"] else None),
            "estimated_layers": d["estimated"],
        })
    zs = [h["collar_z"] for h in with_collar]
    ws = [h["water_z"] for h in boreholes if h.get("water_z") is not None]
    groundwater = {
        "level_z": round(max(ws), 3) if ws else None,
        "observed_date": None,
        "type": "未说明",
        "note": (f"逐孔稳定水位 {len(ws)} 孔，标高 {min(ws):.2f}~{max(ws):.2f} m；"
                 f"此处取最高值作分档基准（偏保守），逐孔值见 boreholes[].water_z"
                 if ws else "报告中未取到稳定水位"),
    }
    return {
        "holes": len(boreholes),
        "holes_with_collar": len(with_collar),
        "holes_with_coords": len(with_coord),
        "holes_with_water": len(ws),
        "layers": len(layers),
        "collar_z_range": [round(min(zs), 2), round(max(zs), 2)] if zs else None,
        "collar_z_spread_m": round(max(zs) - min(zs), 2) if zs else None,
        "water_z_range": [round(min(ws), 2), round(max(ws), 2)] if ws else None,
        "max_depth_m": max([h["depth_m"] for h in boreholes if h.get("depth_m")], default=None),
        "soil_classes": soil,
        "groundwater": groundwater,
    }


def build_output(res: dict, paths: list[str]) -> dict:
    bh = res["boreholes"]
    issues = res["issues"]
    summary = summarize(bh)
    hard = [i for i in issues if i["level"] == "hard"]
    soft = [i for i in issues if i["level"] == "soft"]
    usable = summary["holes_with_coords"]
    ocr_used = any(f.get("ocr") for f in res["files"])
    summary["ocr_degraded"] = ocr_used
    summary["holes_from_ocr"] = sum(1 for h in bh if h.get("_ocr"))
    summary["layers_estimated"] = sum(s.get("estimated") for h in bh
                                      for s in (h.get("strata") or []))

    if usable >= 3:
        hint = (f"{usable} 个带坐标孔可建 TIN 或拟合趋势面；"
                f"孔距远大于地形起伏尺度时只能作趋势面（D 档）")
    elif usable >= 1:
        hint = f"仅 {usable} 个带坐标孔，不能建 TIN，只能校核高程"
    else:
        hint = "无带坐标孔，只能做高程校核，不能出量"

    return {
        "spec": SPEC,
        "source": {
            "files": res["files"],
            "tables": res["tables"],
            "parser": "geotech_parse.py",
        },
        "summary": summary,
        "boreholes": [
            {k: v for k, v in h.items() if not k.startswith("_")}
            | {"sources": h.get("_sources"), "from_ocr": bool(h.get("_ocr"))}
            for h in bh
        ],
        "checks": issues,
        "warnings": [i["msg"] for i in soft],
        "blockers": [i["msg"] for i in hard],
        "hint": hint,
        "ok": not hard and bool(bh) and not ocr_used,
    }


def points_of(boreholes: list[dict]) -> list[dict]:
    return [{"id": h["id"], "x": h["x"], "y": h["y"], "z": h["collar_z"]}
            for h in boreholes
            if h["has_coords"] and h.get("collar_z") is not None]


# ---------------------------------------------------------------- CLI


def parse_cols(spec: str) -> dict:
    out = {}
    for part in spec.split(","):
        if not part.strip():
            continue
        if "=" not in part:
            raise ValueError(f"--cols 片段「{part}」缺等号，写法 id=0,x=1,y=2")
        k, v = part.split("=", 1)
        out[k.strip()] = int(v)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="地勘报告表格 → 钻孔结构化数据（孔口标高/分层/水位）")
    ap.add_argument("--report", action="append", required=True,
                    help="地勘报告，可重复给多个（xlsx/docx/pdf/csv/txt/doc/图片）")
    ap.add_argument("--sheet", default=None, help="xlsx 指定工作表名")
    ap.add_argument("--ocr", choices=["auto", "on", "off"], default="auto",
                    help="OCR 开关：auto=图片必走、PDF 文本层不足时走（默认）；on=强制；off=禁用")
    ap.add_argument("--dpi", type=int, default=300, help="扫描 PDF 渲染 DPI，默认 300")
    ap.add_argument("--cols", default=None,
                    help="无表头时按下标取列，如 id=0,x=1,y=2,collar_z=3,depth_m=4,water_depth=5")
    ap.add_argument("--out", required=True, help="输出 boreholes JSON")
    ap.add_argument("--points", default=None, help="另存一份点文件，供 site --points / --existing-trend 用")
    ap.add_argument("--contract", default=None, help="另存契约片段（含 geotech.boreholes）")
    ap.add_argument("--text", default=None, help="把提取到的纯文本另存，便于核对 PDF 是否提取正确")
    args = ap.parse_args(argv)

    try:
        cols = parse_cols(args.cols) if args.cols else None
        res = run(args.report, args.sheet, cols, ocr=args.ocr, dpi=args.dpi)
    except FileNotFoundError as e:
        print(f"输入文件不存在：{e}", file=sys.stderr)
        return EXIT_BAD_INPUT
    except KeyError as e:
        print(str(e).strip("'\""), file=sys.stderr)
        return EXIT_BAD_INPUT
    except (zipfile.BadZipFile, ET.ParseError) as e:
        print(f"文件结构损坏或不是真正的 Office 文件：{e}", file=sys.stderr)
        return EXIT_NO_DATA
    except ValueError as e:
        print(f"--cols 解析失败：{e}", file=sys.stderr)
        return EXIT_BAD_INPUT

    out = build_output(res, args.report)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")

    if args.points:
        Path(args.points).write_text(
            json.dumps({"spec": "survey-points/v1", "points": points_of(res["boreholes"])},
                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.contract:
        frag = {"geotech": {"source": {"files": res["files"], "spec": SPEC},
                            "groundwater": out["summary"]["groundwater"],
                            "boreholes": out["boreholes"]}}
        Path(args.contract).write_text(json.dumps(frag, ensure_ascii=False, indent=2) + "\n",
                                       encoding="utf-8")
    if args.text:
        chunks = []
        for p in args.report:
            try:
                doc = read_document(Path(p), args.sheet)
            except Exception:  # noqa: BLE001 - 只为核对，失败不影响主流程
                continue
            chunks.append(f"===== {p} =====\n" + "\n".join(doc["lines"]))
        Path(args.text).write_text("\n\n".join(chunks) + "\n", encoding="utf-8")

    s = out["summary"]
    print(f"结果：{args.out}")
    print(f"钻孔 {s['holes']} 个（带孔口高程 {s['holes_with_collar']}，"
          f"带坐标 {s['holes_with_coords']}，带水位 {s['holes_with_water']}），"
          f"分层 {s['layers']} 层")
    if s["collar_z_range"]:
        print(f"孔口高程 {s['collar_z_range'][0]}~{s['collar_z_range'][1]} m"
              f"（高差 {s['collar_z_spread_m']} m）")
    print(f"提示：{out['hint']}")
    if out["blockers"]:
        print("\n阻断项（须先修数据）：")
        for b in out["blockers"][:8]:
            print(f"  · {b}")
        if len(out["blockers"]) > 8:
            print(f"  · … 其余 {len(out['blockers'])-8} 条见 checks")

    if not res["boreholes"]:
        print("没有解析出任何钻孔记录。若源文件是 PDF，先 --text 导出看一眼："
              "扫描件和缺 ToUnicode 的 PDF 提不出文字，需导出 Word/Excel 或复制表格存 CSV。",
              file=sys.stderr)
        return EXIT_NO_DATA
    if s["holes_with_collar"] == 0:
        return EXIT_INSUFFICIENT
    if s["holes_with_coords"] == 0:
        return EXIT_NO_COORD
    if out["blockers"]:
        print("有阻断项，结果不能直接用于算量；修数据后重跑，或先用 --cols 明确列序。",
              file=sys.stderr)
        return EXIT_BAD_INPUT
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
