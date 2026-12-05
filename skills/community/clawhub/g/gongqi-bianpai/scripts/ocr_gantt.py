#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""横道图图片 → 标准任务表（xlsx）+ 时标网络图（svg）。

适用：纸质横道图拍照或扫描件，表格有可见格线、横道条是深色实线画在格内。
实测样本：`计划样本/图片11.jpg`
（某栋楼 ±0.000 节点计划，4032×3024 手机照片，8 条任务 15 个日期列）。

思路——先把表格当图看，再把文字贴上去：
  1. 灰度缩略后扫深色像素，找横线（行边界）与分带竖线（列边界）；
     分带是因为照片有透视，整列统计会把斜线打散。
  2. 在日期列的每个单元格里找"一整行都被深色覆盖"的位置，即横道条。
     同一行内按 y 位置聚类，把右下角阴影之类的假命中滤掉。
  3. 文字用 macOS Vision OCR（系统自带，中文准），只取任务名与日期表头；
     日期不靠 OCR 切分（连续日期常被并成一段），靠列序号与表头文字互校。
  4. 紧前关系图上没有，按同组日期顺序补 FS，全部标 `推断-同日期序`，
     并在核对表里逐条列出，不假装是图里读出来的。

用法：
    python3 ocr_gantt.py 图片.jpg --year 2017 -o 交付目录
    python3 ocr_gantt.py 图片.jpg --year 2017 -o 交付 --format xlsx,svg
    python3 ocr_gantt.py 图片.jpg --year 2017 --dry-run     # 只看识别结果不写文件

依赖：PIL（读图与像素统计）、swift（OCR）。缺 PIL 时直接报错退出，
不做"只出半张表"的降级——半张表比没有更危险。

做不到的，写在输出里，不藏着：
  · 图里没有紧前关系，推断的必须人工确认；
  · 横道条起点落在格内时按整格判定，起止可能差半格；
  · 手写签字、说明文字、涂改不参与计算。
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, timedelta

try:
    from PIL import Image
    import numpy as np
except ImportError:                                   # pragma: no cover
    sys.stderr.write("✗ 需要 Pillow 与 numpy 读图：python3 -m pip install --user Pillow numpy\n")
    sys.exit(3)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

DARK = 120            # 灰度低于此值算深色（格线与横道条）
BAR_FRAC = 0.70       # 单元格内某一行被深色覆盖超过此比例，判为横道条
LINE_FRAC = 0.45      # 整行深色占比超过此值，判为横线（手机照片受光照影响，实测 0.45 才不漏）
Y_TOL = 0.08          # 同一横道条的 y 相对位置容差（占行高比例）
MERGE_Y = 0.045       # 任务名跨行合并的 y 容差（归一化）

SWIFT_OCR = r'''
import Foundation
import Vision
import AppKit
let path = CommandLine.arguments[1]
guard let img = NSImage(contentsOfFile: path),
      let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    FileHandle.standardError.write("无法读取图片\n".data(using: .utf8)!); exit(2)
}
let req = VNRecognizeTextRequest { r, _ in
    guard let obs = r.results as? [VNRecognizedTextObservation] else { return }
    for o in obs {
        guard let t = o.topCandidates(1).first else { continue }
        let b = o.boundingBox
        print(String(format: "%.4f\t%.4f\t%.4f\t%.4f\t%@", b.minX, b.minY, b.width, b.height, t.string))
    }
}
req.recognitionLanguages = ["zh-Hans", "en-US"]
req.recognitionLevel = .accurate
req.usesLanguageCorrection = false
let h = VNImageRequestHandler(cgImage: cg, options: [:])
do { try h.perform([req]) } catch { exit(3) }
'''


# ---------------------------------------------------------------- 图像网格
class Grid:
    """一张横道图照片拆出来的行边界、列边界与横道条。"""

    def __init__(self, path, target_w=1008):
        im = Image.open(path)
        self.src_size = im.size
        self.scale = target_w / float(im.size[0])
        g = im.convert("L")
        g = g.resize((target_w, max(1, int(im.size[1] * self.scale))))
        self.a = np.asarray(g).astype(int)
        self.dark = self.a < DARK
        self.h, self.w = self.a.shape
        self.hl = []          # 横线 y
        self.vl = {}          # 带号 → 竖线 x 列表
        self.bands = []       # [(y0, y1), ...] 行带

    # ---- 横线
    def find_hlines(self, min_frac=LINE_FRAC):
        rs = self.dark.sum(axis=1) / float(self.w)
        idx = np.where(rs > min_frac)[0]
        out, cur = [], []
        for i in idx:
            if cur and i - cur[-1] <= 2:
                cur.append(i)
            else:
                if cur:
                    out.append(int(round(float(np.mean(cur)))))
                cur = [i]
        if cur:
            out.append(int(round(float(np.mean(cur)))))
        self.hl = out
        self.bands = [(out[i], out[i + 1]) for i in range(len(out) - 1)
                      if out[i + 1] - out[i] >= 8]      # 太窄的不是行，是双线
        return self.hl

    # ---- 分带竖线
    def find_vlines(self, min_frac=0.55):
        self.vl = {}
        for bi, (y0, y1) in enumerate(self.bands):
            band = self.dark[y0 + 3:y1 - 3, :]
            if band.size == 0:
                continue
            frac = band.mean(axis=0)
            idx = np.where(frac > min_frac)[0]
            out, cur = [], []
            for i in idx:
                if cur and i - cur[-1] <= 2:
                    cur.append(i)
                else:
                    if cur:
                        out.append(int(round(float(np.mean(cur)))))
                    cur = [i]
            if cur:
                out.append(int(round(float(np.mean(cur)))))
            self.vl[bi] = out
        return self.vl

    def columns(self):
        """取出现次数最多的竖线序列，作为全表列边界。

        透视会让每条带的竖线略微整体平移（本机样张左边缘从 28 漂到 18），
        所以选条数最多的那一带，再把偏差当整体平移量用。

        两个坑：标题行（带 0）的文字笔画会被当成竖线，条数反而最多；
        照片右缘的阴影会紧贴着边框多出几条。所以跳过带 0，
        并把与前一列间距过小的并掉。
        """
        if not self.vl:
            return []
        cand = [(bi, x) for bi, x in self.vl.items() if bi > 0 and len(x) >= 8]
        if not cand:
            return []
        # 条数最多的带；并列取编号小的（表头下第一行最规整）
        best = sorted(cand, key=lambda kv: (-len(kv[1]), kv[0]))[0][1]
        out = list(best)
        # 间距清洗：日期列宽约 50-60px，明显小于中位数的是阴影或双线，
        # 逐轮剔除后再看中位数，避免一刀切误删首列（首列宽 87px）
        while len(out) > 4:
            gaps = [out[i + 1] - out[i] for i in range(len(out) - 1)]
            med = float(np.median(gaps))
            drop = [i for i, g in enumerate(gaps) if g < 0.65 * med]
            if not drop:
                break
            del out[drop[0] + 1]
        return out

    # ---- 单格横道条
    def cell_bar(self, y0, y1, x0, x1):
        """返回 (是否有横道条, 相对y位置, 覆盖率)。相对y 用于同条聚类。"""
        cell = self.dark[y0 + 5:y1 - 5, x0 + 3:x1 - 3]
        if cell.size == 0:
            return False, 0.0, 0.0
        rowfrac = cell.mean(axis=1)
        if rowfrac.size == 0:
            return False, 0.0, 0.0
        idx = np.where(rowfrac > BAR_FRAC)[0]
        if idx.size == 0:
            return False, 0.0, float(rowfrac.max())
        rel = float(np.mean(idx)) / max(1, (y1 - y0))
        return True, rel, float(rowfrac.max())


# ---------------------------------------------------------------- OCR
def ocr_texts(path):
    """调 macOS Vision 取文字框。返回 [{x,y,w,h,t}]，y 已转成"从上往下"的归一化坐标。"""
    tmp = tempfile.mkdtemp(prefix="ocrgantt_")
    sw = os.path.join(tmp, "ocr.swift")
    with open(sw, "w", encoding="utf-8") as f:
        f.write(SWIFT_OCR)
    try:
        r = subprocess.run(["swift", sw, path], capture_output=True,
                           text=True, timeout=180)
    except FileNotFoundError:
        raise RuntimeError("找不到 swift，OCR 必须用 macOS 自带 Vision；"
                           "Windows/Linux 请改用扫描件 + import_plan.py")
    except subprocess.TimeoutExpired:
        raise RuntimeError("OCR 超时（180 秒）。图片过大时可先缩到 2000px 宽再试")
    if r.returncode != 0:
        raise RuntimeError("OCR 失败：%s" % (r.stderr.strip()[:200] or "未知原因"))
    out = []
    for ln in r.stdout.splitlines():
        p = ln.split("\t")
        if len(p) < 5:
            continue
        try:
            x, y, w, h = map(float, p[:4])
        except ValueError:
            continue
        # Vision 的 boundingBox 以左下角为原点、高度是框高。
        # 转成"从上往下"的框中心：1 - 底边 - 半个框高。
        # 用中心不用底边——底边会让跨行文字落到下一行带里，拼出"板安装地下二层…"这种串行。
        out.append({"x": x, "y": 1.0 - y - h / 2.0, "w": w, "h": h,
                    "t": "\t".join(p[4:]).strip()})
    return out


def left_texts(texts, x_left=0.16):
    """取左侧任务列的文字碎片，按"从上到下、从左到右"排好序。

    不在这里合并成任务名——合并要靠行带边界，否则相邻两行会被 y 距离粘在一起。
    行带归属在 build_tasks 里做。
    """
    out = [t for t in texts if t["x"] < x_left and t["t"].strip()]
    out.sort(key=lambda t: (t["y"], t["x"]))
    return out


MONTH_RE = re.compile(r"(\d{1,2})\s*[.．月]\s*(\d{1,2})")


def header_dates(texts, grid, cols):
    """从表头带读日期。返回 {列号: (月, 日)}，读不到的留空由序号推断。"""
    if len(grid.bands) < 3 or len(cols) < 2:
        return {}
    y0, y1 = grid.bands[1]          # bands[0] 是标题行，bands[1] 才是表头（分项名称/日期/备注）
    lo, hi = y0 / float(grid.h), y1 / float(grid.h)
    got = {}
    for t in texts:
        if not (lo - 0.02 <= t["y"] <= hi + 0.02):
            continue
        for m in MONTH_RE.finditer(t["t"]):
            mm, dd = int(m.group(1)), int(m.group(2))
            if not (1 <= mm <= 12 and 1 <= dd <= 31):
                continue
            # 用文字框左边界配列：落在哪两条竖线之间就属于哪一列
            cx = (t["x"] + t["w"] * 0.15) * grid.w
            for c in range(len(cols) - 1):
                if cols[c] <= cx < cols[c + 1]:
                    if c not in got:
                        got[c] = (mm, dd)
                    break
    return got


# ---------------------------------------------------------------- 组装
# 部位前缀：任务名都以它开头。一段文字里出现两次，说明两行文字被粘到了一起
PREFIX_RE = re.compile(
    r"(地下[一二三四五六七八九十\d]+层|地上?[一二三四五六七八九十\d]+层|首层|"
    r"屋面|基础|主体|标准层|机房|裙房|塔楼|地下室)")


def _row_texts(grid, names, bands):
    """把文字碎片归到行带。返回 [(带号, 文字)]，带 0 跳过。

    归属按"离哪个行带中心最近"，不按硬边界：样张第四行三行文字（地下二层混/
    凝土浇筑，/养护）挤进 54px 的格子，"养护"的框中心掉到了下一带，
    用硬边界会把下一行的首段拼上来。
    """
    centers = [((y0 + y1) / 2.0) / float(grid.h) for y0, y1 in bands]
    bucket = {}
    for g in names:
        bi = min(range(len(bands)), key=lambda k: abs(centers[k] - g["y"]))
        bucket.setdefault(bi, []).append(g)
    out = []
    for bi in sorted(bucket):
        if bi == 0:
            continue
        gs = sorted(bucket[bi], key=lambda g: (round(g["y"], 3), g["x"]))
        out.append((bi, _fix_ocr("".join(g["t"] for g in gs)).strip()))
    return out


def _unstick(pairs):
    """把跨行粘连的文字切开：一行里出现两次部位前缀，从第二处断开。

    "地下二层梁板钢筋绑扎地下二层混" → 本行取前半，后半顺延到下一行开头。
    同时把"养护"这类落在下一行开头的尾部残字还给上一行。
    """
    texts = [t for _, t in pairs]
    carry = ""
    fixed = []
    for txt in texts:
        t = carry + txt
        carry = ""
        hits = [m.start() for m in PREFIX_RE.finditer(t)]
        if len(hits) >= 2 and hits[1] > 0:
            fixed.append(t[:hits[1]])
            carry = t[hits[1]:]
        else:
            fixed.append(t)
    if carry:
        fixed.append(carry)
    # 尾部残字回填：开头 1-4 字、且不含部位前缀，多半是上一行的尾巴
    for k in range(1, len(fixed)):
        t = fixed[k]
        m = PREFIX_RE.search(t)
        if m and 0 < m.start() <= 4 and len(t) > m.start() + 2:
            fixed[k - 1] = fixed[k - 1] + t[:m.start()]
            fixed[k] = t[m.start():]
    return [(pairs[k][0] if k < len(pairs) else pairs[-1][0] + k, fixed[k])
            for k in range(len(fixed))]


def build_tasks(grid, texts, year, month=None, min_cols=4):
    """把网格与文字合成任务列表。返回 (tasks, meta)。"""
    names = left_texts(texts)
    cols = grid.columns()
    if len(cols) < min_cols + 2:
        raise RuntimeError(
            "只找到 %d 条竖线，不足以判定日期列。\n"
            "  这张图可能没有格线（手绘无框）、格线太淡，或照片倾斜过大。\n"
            "  这类图请改用 Excel 原表导入（import_plan.py），不要硬识别。"
            % len(cols))

    hdates = header_dates(texts, grid, cols)
    if month is None:
        months = [v[0] for v in hdates.values()]
        month = max(set(months), key=months.count) if months else None
    if month is None:
        raise RuntimeError("读不出月份。请加 --month 11 指定表头月份")

    # 日期列按列序号定：第 k 个日期列 = 当月第 k 天。
    # 不按表头文字配列——连续日期被 OCR 并成 "11.4 11.5111.6 11.711.8" 一段，
    # 段首 x 落到哪列纯属偶然，配错一列整张表的日期全移。
    # 表头只用来取月份，并做一致性校验。
    col_date, mismatch = {}, []
    for c in range(1, len(cols) - 2):
        try:
            col_date[c] = date(year, month, c)
        except ValueError:
            continue
        if c in hdates and hdates[c][0] == month and hdates[c][1] != c:
            mismatch.append((c, hdates[c]))
    if not col_date:
        raise RuntimeError("日期列估算失败：竖线 %d 条，减掉分项名称与备注列后无可用的日期列"
                           % len(cols))

    pairs = _unstick(_row_texts(grid, names, grid.bands))
    by_band = {bi: txt for bi, txt in pairs}

    tasks, warns, rows = [], [], []
    if mismatch:
        warns.append("表头文字与列序号不一致 %d 处（列 %s），已按列序号定日期；"
                     "若表头确实跳号请手工改表"
                     % (len(mismatch),
                        "、".join("第%d列读作%d日" % (c, d[1]) for c, d in mismatch[:4])))

    for bi, (y0, y1) in enumerate(grid.bands):
        if bi == 0:
            continue
        label = by_band.get(bi, "").strip()
        if not label:
            continue                             # 空行（图上留白的行）
        hits = []
        for c in range(1, len(cols) - 2):
            ok, rel, frac = grid.cell_bar(y0, y1, cols[c], cols[c + 1])
            if ok:
                hits.append((c, rel, frac))
        if not hits:
            rows.append({"band": bi, "label": label, "cols": [], "note": "该行未见横道条"})
            continue
        ys = [x[1] for x in hits]
        med = float(np.median(ys))
        keep = [x for x in hits if abs(x[1] - med) <= Y_TOL]
        drop = [x for x in hits if abs(x[1] - med) > Y_TOL]
        if drop:
            warns.append("「%s」有 %d 个格子检出横道但高度不一致，判为阴影已忽略（列 %s）"
                         % (label[:14], len(drop), ",".join(str(d[0]) for d in drop)))
        keep.sort()
        c0, c1 = keep[0][0], keep[-1][0]
        gap = [c for c in range(c0, c1 + 1) if c not in {k[0] for k in keep}]
        if gap:
            warns.append("「%s」横道在列 %s 处中断，按连续计；若实际是两段请拆成两条任务"
                         % (label[:14], ",".join(str(g) for g in gap)))
        d0, d1 = col_date.get(c0), col_date.get(c1)
        if not (d0 and d1):
            rows.append({"band": bi, "label": label,
                         "cols": [c0, c1], "note": "列 %d~%d 无日期" % (c0, c1)})
            continue
        tasks.append({"name": label, "start": d0, "end": d1, "cols": [c0, c1]})
        rows.append({"band": bi, "label": label, "cols": [c0, c1],
                     "note": "%s ~ %s" % (d0, d1)})

    meta = {"image_cols": len(cols), "date_cols": len(col_date),
            "month": month, "year": year,
            "header_read": len(hdates), "warns": warns, "rows": rows}
    return tasks, meta


BLDG_RE = re.compile(
    r"(\d{1,2}\s*#\s*楼|[A-Za-z]\d+\s*地块|[A-Za-z]\d+\s*#|"
    r"车库|裙房|塔楼|主楼|会议中心|会展中心|酒店|厂房)")


def building_of(name):
    """从任务名里认楼栋。认不出返回空串，归"单栋"一组。"""
    m = BLDG_RE.search(name or "")
    return re.sub(r"\s+", "", m.group(1)) if m else ""


def link_tasks(tasks):
    """图上没有紧前关系，按日期顺序补 FS。

    只在"同组"内连：组按任务名里的楼层/部位关键词切（代码层、地下层等），
    切不出来就整串按日期连。每条都标 `推断-同日期序`，输出里逐条列出。
    """
    # 分组只按"楼栋"，不按楼层——楼层是先后顺序，按楼层分组会把
    # 地下二层与地下一层的依赖切断，工期凭空变短。
    # 单栋图识别不到楼栋时全部归一组，整串按日期连起来。
    groups = {}
    groups = {}
    for t in tasks:
        groups.setdefault(building_of(t["name"]) or "_", []).append(t)
    n = 0
    for _, ts in groups.items():
        ts.sort(key=lambda x: (x["start"], x["end"]))
        prev = None
        for t in ts:
            if prev is not None:
                # 搭接天数 = 本任务开始 - 上一条结束。图上两条横道常重叠一两格，
                # 硬按 FS+0 连会把并行的活串成一串，工期凭空长出来。
                # -1 是把"结束日当天"折算成"结束日的次日"，与 CPM 的 ef 口径对齐。
                lag = (t["start"] - prev["end"]).days - 1
                t["preds"] = [{"id": prev["id"], "type": "FS", "lag": lag,
                               "src": "推断-同日期序(含搭接)"}]
                n += 1
            prev = t
    return n


# OCR 常见错字：只改确定无疑的字形混淆，不做语义替换
OCR_FIX = [
    ("混凝士", "混凝土"), ("钢筋混疑土", "钢筋混凝土"), ("疑土", "凝土"),
    ("浇注", "浇筑"), ("支摸", "支模"), ("摸板", "模板"),
    ("士0.000", "±0.000"), ("砌休", "砌体"), ("墙休", "墙体"),
]


def _fix_ocr(s):
    for a, b in OCR_FIX:
        s = s.replace(a, b)
    return s


BAD = (r"说明", r"签约", r"日期", r"签字", r"盖章", r"以上", r"合计")


def _is_junk(name):
    return any(re.search(p, name) for p in BAD) and len(name) > 12


# ---------------------------------------------------------------- 输出
def write_xlsx(tasks, meta, path, project=""):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="9E9E9E")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    wb = Workbook()

    ws = wb.active
    ws.title = "识别任务表"
    ws["A1"] = "%s横道图识别结果（从图片还原，须人工核对）" % project
    ws["A1"].font = Font(name="黑体", size=13, bold=True)
    ws.merge_cells("A1:H1")

    hdr = ["序号", "任务名称", "开始", "结束", "工期(日历天)",
           "来源列", "紧前", "核对"]
    for j, v in enumerate(hdr, 1):
        c = ws.cell(3, j, v)
        c.font = Font(name="黑体", size=10, bold=True)
        c.fill = PatternFill("solid", fgColor="D9E2F3")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = bd

    for i, t in enumerate(tasks, 1):
        r = 3 + i
        pred = "、".join(p["id"] for p in t.get("preds") or []) or "无（起点）"
        days = (t["end"] - t["start"]).days + 1
        vals = [i, t["name"], t["start"].isoformat(), t["end"].isoformat(), days,
                "第%d~%d列" % (t["cols"][0], t["cols"][1]), pred, ""]
        for j, v in enumerate(vals, 1):
            c = ws.cell(r, j, v)
            c.font = Font(name="宋体", size=10)
            c.border = bd
            c.alignment = Alignment(horizontal="left" if j in (2, 7, 8) else "center",
                                    vertical="center", wrap_text=(j in (2, 7, 8)))
        ws.row_dimensions[r].height = 26

    for j, w in enumerate([6, 34, 12, 12, 11, 12, 14, 20], 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "C4"

    # 核对页：把识别过程与不确定项全列出来，让人有地方下判断
    ws2 = wb.create_sheet("核对与说明")
    lines = [
        ("图片来源列数", meta["image_cols"]),
        ("识别出日期列数", meta["date_cols"]),
        ("表头日期读到个数", meta["header_read"]),
        ("推定年份", meta["year"]),
        ("识别任务数", len(tasks)),
        ("", ""),
        ("必看：图里没有紧前关系", "表内紧前全部为「按同日期序推断」，"
                              "只能作为初稿，须由项目总工逐条确认。"),
        ("必看：按格判定", "横道条起点落在格内时按整格计，起止可能差半格。"),
        ("必看：空行与文字", "图上留白的行、说明文字、签字区未计入任务。"),
        ("必看：日期推断", "表头日期读不全时按列序号推断为当月第 N 日，"
                        "列头若跨月须手工改。"),
    ]
    for i, (k, v) in enumerate(lines, 1):
        ws2.cell(i, 1, k).font = Font(name="宋体", size=10, bold=bool(k))
        ws2.cell(i, 2, v).font = Font(name="宋体", size=10)
        ws2.cell(i, 2).alignment = Alignment(wrap_text=True, vertical="top")
    ws2.column_dimensions["A"].width = 26
    ws2.column_dimensions["B"].width = 78

    ws3 = wb.create_sheet("逐行识别记录")
    for j, v in enumerate(["行带", "图上文字", "命中列", "说明"], 1):
        c = ws3.cell(1, j, v)
        c.font = Font(name="黑体", size=10, bold=True)
        c.fill = PatternFill("solid", fgColor="D9E2F3")
        c.border = bd
    for i, r in enumerate(meta["rows"], 2):
        for j, v in enumerate([r["band"], r["label"],
                               ",".join(str(x) for x in r["cols"]) or "—",
                               r["note"]], 1):
            c = ws3.cell(i, j, v)
            c.font = Font(name="宋体", size=9)
            c.border = bd
            c.alignment = Alignment(wrap_text=(j == 2), vertical="center")
    for j, w in enumerate([8, 34, 14, 30], 1):
        ws3.column_dimensions[get_column_letter(j)].width = w

    import plan_engine as pe
    for _ws in wb.worksheets:
        pe.print_setup(_ws, title_row=True, paper="A3", orient="landscape", margin=0.6)
    wb.save(path)


def write_network(tasks, path, project=""):
    """出时标网络图。用 plan_engine 的 CPM + aoa 双代号转换 + zebra_net 渲染。"""
    import plan_engine as pe
    import aoa

    calc = []
    for i, t in enumerate(tasks, 1):
        # 紧前与搭接沿用 link_tasks 算好的，不再按顺序硬连 FS+0——
        # 硬连会把图上并行的活串成一串，工期凭空多出一截。
        preds = [(p["id"], p["type"], p.get("lag", 0))
                 for p in (t.get("preds") or [])]
        calc.append({"id": t["id"], "name": t["name"], "wbs": "1",
                     "dur": float((t["end"] - t["start"]).days + 1),
                     "preds": preds, "qty": None, "unit": "", "crew": None})

    tc, tp, issues = pe.cpm(calc, None)
    if tp is None:
        tp = tc
    # 转日期：起点取最早任务开始日
    d0 = min(t["start"] for t in tasks)
    # 横道图上的日期是日历日期，不扣周末——这里也不扣，
    # 否则工期一长就把竣工日推到图外的周末去了。
    cal = pe.Cal(d0, [], [])
    for t in calc:
        t["s"] = cal.date(t["es"])
        t["e"] = cal.date(max(t["ef"] - 1e-9, t["es"]))

    order = sorted(calc, key=lambda t: (t["es"], -t["dur"]))
    for k, t in enumerate(order):
        t["row"] = k
    nodes, arrows, ainfo = aoa.build(order, tc)
    txt, stat = __import__("zebra_net").render(
        order, tc, {}, d0, groups=False, legend=True, nodes=nodes, arrows=arrows,
        ainfo=ainfo, sheet_note="由横道图图片识别，紧前关系为推断值，须人工确认")
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)
    return stat


def main():
    ap = argparse.ArgumentParser(
        description="横道图图片 → 标准任务表 + 时标网络图（本机 macOS Vision OCR）")
    ap.add_argument("image", help="横道图图片路径（jpg/png）")
    ap.add_argument("--year", type=int, required=True,
                    help="图中日期的年份，如 2017。图上通常只有月.日，年份猜不出")
    ap.add_argument("--month", type=int, default=None,
                    help="表头月份，如 11。不给则从表头文字推断；推不出会报错要求指定")
    ap.add_argument("-o", "--output", "--outdir", dest="outdir", default=".", help="输出目录")
    ap.add_argument("--format", default="xlsx,svg",
                    help="输出格式，逗号分隔：xlsx（任务表）,svg（网络图）,json")
    ap.add_argument("--project", default="", help="项目名，写进表头")
    ap.add_argument("--dry-run", action="store_true", help="只打印识别结果，不写文件")
    args = ap.parse_args()

    if not os.path.exists(args.image):
        print("✗ 找不到图片：%s" % args.image, file=sys.stderr)
        return 2

    print("① 扫格线")
    grid = Grid(args.image)
    hl = grid.find_hlines()
    grid.find_vlines()
    print("   横线 %d 条 → %d 行带；竖线取 %d 列（原图 %dx%d）"
          % (len(hl), len(grid.bands), len(grid.columns()),
             grid.src_size[0], grid.src_size[1]))
    if len(grid.bands) < 3:
        print("✗ 只找到 %d 条横线，表格没识别出来。换更清楚的照片或改用 Excel 原表。"
              % len(hl), file=sys.stderr)
        return 2

    print("② 识文字")
    texts = ocr_texts(args.image)
    print("   文字块 %d 个" % len(texts))

    print("③ 对行对列")
    try:
        tasks, meta = build_tasks(grid, texts, args.year, args.month)
    except RuntimeError as e:
        print("✗ %s" % e, file=sys.stderr)
        return 2

    # 过滤掉说明/签字这类误入的长行
    junk = [t for t in tasks if _is_junk(t["name"])]
    if junk:
        tasks = [t for t in tasks if not _is_junk(t["name"])]
        print("   已剔除 %d 条说明/签字行" % len(junk))

    for i, t in enumerate(tasks, 1):
        t["id"] = "T%02d" % i
    n_link = link_tasks(tasks)

    print("   任务 %d 条，推断紧前 %d 条；表头读到 %d 个日期"
          % (len(tasks), n_link, meta["header_read"]))
    print()
    print("   序号  开始        结束        工期  任务")
    for i, t in enumerate(tasks, 1):
        print("   %-4d  %s  %s  %2d天  %s"
              % (i, t["start"], t["end"],
                 (t["end"] - t["start"]).days + 1, t["name"][:30]))

    if meta["warns"]:
        print()
        print("   需要人工确认：")
        for w in meta["warns"]:
            print("     · %s" % w)
    print()
    print("   ⚠ 图里没有紧前关系，表内紧前全部按「同日期序」推断，须逐条确认。")

    if args.dry_run:
        return 0

    os.makedirs(args.outdir, exist_ok=True)
    fmts = {x.strip().lower() for x in args.format.split(",") if x.strip()}
    base = os.path.splitext(os.path.basename(args.image))[0]
    made = []

    if "xlsx" in fmts:
        p = os.path.join(args.outdir, "%s-识别任务表.xlsx" % base)
        write_xlsx(tasks, meta, p, args.project)
        made.append(p)
    if "json" in fmts:
        p = os.path.join(args.outdir, "%s-识别任务.json" % base)
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"meta": {k: v for k, v in meta.items() if k != "rows"},
                       "tasks": [{k: (v.isoformat() if isinstance(v, date) else v)
                                  for k, v in t.items()} for t in tasks]},
                      f, ensure_ascii=False, indent=2, default=str)
        made.append(p)
    if "svg" in fmts:
        p = os.path.join(args.outdir, "%s-网络图.svg" % base)
        try:
            st = write_network(tasks, p, args.project)
            made.append(p)
            print("   网络图：%s（%s 行、宽 %s）"
                  % (p, st.get("rows", "—"), st.get("w", "—")))
        except Exception as e:                        # 出图失败不挡住任务表
            print("   · 网络图未生成：%s" % str(e)[:120])

    print()
    for p in made:
        print("✓ %s" % p)
    print()
    print("交出去之前必须做的三件事：")
    print("  1. 对着原图核一遍任务名与起止日期（表里「核对」列留白给这个用）；")
    print("  2. 把推断的紧前关系改成图里真实的工序逻辑；")
    print("  3. 表头日期若跨月，改掉按序号推断出来的日。")
    return 0


if __name__ == "__main__":
    import cli
    sys.exit(cli.run(main))
