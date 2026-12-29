#!/usr/bin/env python3
"""reverse_engineer_dna.py — 任意期刊 PDF → 三型自动判型 → DNA 档案卡（v2.16）

逆向工程入口：把一本期刊 PDF 逆向成 journal_4k_check.PROFILES 同 schema 的档案卡，
使"未见过的刊"也能进四门验收闭环。度量与 journal_4k_check.py 完全同参（同一把尺）：
字体清洗 ^[A-Z]{6}\\+ / 栏数 30pt bin 聚类 / 覆盖率上限 1.6。

v2.16 全量逐页（不受 12 页采样约束）:
  --full（默认）逐页扫描全部 N 页，档案卡与判型证据用全量精确分位数；
  --sample N 仅在快速预览/大批量粗筛时显式启用，并在 meta 标记 sampling="sample"；
  全量模式另落盘 dna_pages.json（逐页型态/字符/覆盖/字体/边距），供数字孪生逐页建模复用。

三型判型（v2.15 核心升级）:
  vector  矢量型    视觉设计以矢量填充为主, 文本层真实字体, 多图或填充丰富
                    → 全参数可测（边距/栏数/色板/字体/DPI 直接进卡）
  baked   烘焙底图型 每页恒 1 张整页位图承载全部视觉设计 + 可见矢量文本层
                    (NG USA 数字版实证: 1031x1500px @150DPI, 矢量填充 0,
                     文本层可见 diff 89.4%)
                    → 设计参数取自文本层; 色板双源=文字色+像素采样;
                      cols 输出 None(J3 豁免); dpi=底图 DPI(J4 提示 superres 4x 前置)
  image   图片型    文本层不可见/Type3/字符极低(扫描版、纯图刊)
                    → 降级卡(sig_degraded), 验收转人工; 色板全靠像素采样

用法:
  python3 reverse_engineer_dna.py <magazine.pdf> --out <dir>                 # 默认全量逐页
  python3 reverse_engineer_dna.py <magazine.pdf> --out <dir> --full          # 显式全量
  python3 reverse_engineer_dna.py <magazine.pdf> --out <dir> --sample 12     # 快速预览(非交付口径)
  python3 reverse_engineer_dna.py <magazine.pdf> --out <dir> --name "My Mag"

输出:
  <out>/dna_card.json   判型报告 + PROFILES 同 schema 档案卡 + 可粘贴 python 片段
  <out>/dna_card.md     人类可读档案卡（判型证据 / 字体分桶 / 色板 / 版式 / 4K 管线）
  <out>/dna_pages.json  全量模式下的逐页实测明细（数字孪生建模输入；采样模式不产出）
"""
import argparse, json, math, re, statistics, sys
from collections import Counter
from pathlib import Path

try:
    import pymupdf as fitz  # PyMuPDF >= 1.24
except ImportError:
    try:
        import fitz  # 旧版回退
    except ImportError:
        print("FAIL: 需要 PyMuPDF (pip install pymupdf)", file=sys.stderr)
        sys.exit(2)

# 同一把尺：直接复用四门验收脚本的度量原语
sys.path.insert(0, str(Path(__file__).resolve().parent))
from journal_4k_check import clean_font, hx, rgb, color_dist, sample_pages  # noqa: E402

# 字体 serif/sans 分桶关键词（前缀/子串匹配，大小写不敏感）
SERIF_KW = ["serif", "grosvenor", "book", "text", "times", "garamond", "antiqua",
            "plantijn", "wulkan", "miller", "farnham", "saol", "chronicle", "caslon",
            "didot", "playfair", "tiempos", "farnham", "minion", "goudy"]
SANS_KW = ["sans", "grotesk", "gothic", "helvetica", "inter", "archivo", "franklin",
           "futura", "geograph", "walsheim", "haas", "benton", "akkurat", "barlow",
           "natgeo", "caption", "bumstead", "riddiford", "wedge", "regional", "jost",
           "saira", "apres", "prelo", "retina", "titling", "enzo", "mundo", "basis"]

def bucket_font(name: str):
    n = name.lower()
    if any(k in n for k in SANS_KW) and "serif" not in n:
        return "sans"
    if any(k in n for k in SERIF_KW):
        return "serif"
    return None

# 样式后缀剥离: J1 门是前缀匹配(f.startswith(p)), 卡内必须放家族名,
# 否则产物 GrosvenorBook-Semibold 不命中卡内 GrosvenorBook-Regular。
# 宽松式: 剥离结尾 "-Xxx" 段(样式词首字母大写, 2-11 字符), 实测覆盖
# -Regular/-MediumItal/-RegularIta/-RegularItalic/-SemiboldIt/-Heavy 等全部变体
STYLE_SUFFIX = re.compile(r"-[A-Z][A-Za-z]{1,14}$")

def family_of(name: str):
    return STYLE_SUFFIX.sub("", name)

# ---------------- 像素探针 ----------------
def pixel_palette(page, step=4, quant=24, top=12):
    """整页 1x 渲染 → //24 量化 → top 色板（返回 [('#RRGGBB', 占比%), ...]）"""
    pm = page.get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False)
    w, h, s = pm.width, pm.height, pm.samples
    cnt = Counter()
    total = 0
    for y in range(0, h, step):
        row = y * pm.stride
        for x in range(0, w, step):
            o = row + x * 3
            r, g, b = s[o] // quant, s[o+1] // quant, s[o+2] // quant
            cnt[(r, g, b)] += 1
            total += 1
    out = []
    for (r, g, b), c in cnt.most_common(top):
        out.append(("#%02X%02X%02X" % (r*quant + quant//2, g*quant + quant//2, b*quant + quant//2),
                    round(c / total * 100, 1)))
    return out

def aggregate_pixel_palette(doc, ids, max_pages=5, step=4, quant=24, top=12):
    """v2.16 全量口径：等距取 <=max_pages 页做像素板聚合投票，避免单页偏色。
    全量扫描时 ids 覆盖全书，等距 5 页可代表封面/篇章/正文/尾部；采样模式退化为单页。"""
    picks = ids if len(ids) <= max_pages else [
        ids[round(i * (len(ids) - 1) / (max_pages - 1))] for i in range(max_pages)]
    cnt = Counter()
    total = 0
    for pno in picks:
        pm = doc[pno].get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False)
        w, h, s = pm.width, pm.height, pm.samples
        for y in range(0, h, step):
            row = y * pm.stride
            for x in range(0, w, step):
                o = row + x * 3
                cnt[(s[o] // quant, s[o+1] // quant, s[o+2] // quant)] += 1
                total += 1
    if not total:
        return []
    return [("#%02X%02X%02X" % (r*quant + quant//2, g*quant + quant//2, b*quant + quant//2),
             round(c / total * 100, 1)) for (r, g, b), c in cnt.most_common(top)]

def text_visible_probe(doc, pnos):
    """烘焙型文本层可见性探针：整页渲染 vs 仅主图渲染 的差异像素占比。
    对多个候选页（字符最多的采样页）探针取 max——照片页少量小字 diff 天然偏低。
    返回 (diff_pct, pno) 或 None。>0.3% 即存在可见矢量文字层（扫描版 <0.3%）。"""
    best = None
    for pno in pnos:
        page = doc[pno]
        W, H = int(page.rect.width), int(page.rect.height)
        imgs = page.get_images(full=True)
        if not imgs:
            continue
        xref = imgs[0][0]
        try:
            raw = doc.extract_image(xref)["image"]
        except Exception:
            continue
        pm_page = page.get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False)
        tmp = fitz.open()
        tp = tmp.new_page(width=W, height=H)
        tp.insert_image(fitz.Rect(0, 0, W, H), stream=raw)
        pm_img = tp.get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False)
        tmp.close()
        if pm_page.width != pm_img.width or pm_page.height != pm_img.height:
            continue
        a, b = pm_page.samples, pm_img.samples
        diff = sum(1 for i in range(0, len(a), 3)
                   if abs(a[i]-b[i]) > 24 or abs(a[i+1]-b[i+1]) > 24 or abs(a[i+2]-b[i+2]) > 24)
        pct = round(diff / (len(a) // 3) * 100, 1)
        if best is None or pct > best[0]:
            best = (pct, pno)
    return best

# ---------------- 分型测量 ----------------
def scan_pages(doc, ids):
    """逐采样页统计: 字符/字体/字号/文字色/矢量填充/图 rect/整页图占比/边距样本"""
    fonts, sizes, tcolors, vfill = Counter(), Counter(), Counter(), Counter()
    x0s, x1s, pws = [], [], []
    per = []
    img_dpis = []
    for pno in ids:
        page = doc[pno]
        W, H = page.rect.width, page.rect.height
        pws.append(W)
        chars = 0
        d = page.get_text("dict")
        xs0, xs1 = [], []
        for blk in d.get("blocks", []):
            if blk.get("type") == 1:
                continue
            for ln in blk.get("lines", []):
                for sp in ln.get("spans", []):
                    t = sp.get("text", "").strip()
                    if not t:
                        continue
                    chars += len(t)
                    fonts[clean_font(sp["font"])] += len(t)
                    sizes[round(sp["size"], 1)] += len(t)
                    tcolors[hx(sp.get("color"))] += len(t)
                    xs0.append(sp["bbox"][0]); xs1.append(sp["bbox"][2])
        if xs0:
            x0s.append(statistics.median(xs0)); x1s.append(statistics.median(xs1))
        try:
            for dr in page.get_drawings()[:200]:
                if dr.get("fill"):
                    vfill[hx(dr["fill"])] += 1
        except Exception:
            pass
        rects, big = [], 0
        try:
            for img in page.get_images(full=True):
                for r in page.get_image_rects(img[0]):
                    rects.append(r)
                    if r.width * r.height >= 0.85 * W * H:
                        big += 1
                    if r.width >= W * 0.25 and img[2]:
                        eff = img[2] / (r.width / 72.0)
                        if eff < 10000:
                            img_dpis.append(round(eff))
        except Exception:
            pass
        area = sum(r.width * r.height for r in rects if r)
        cov = min(1.6, area / (W * H)) if W and H else 0
        # 页面型态（烘焙型配额复核用, 与 ng-digital-twin 手册口径一致）
        if big and chars < 50 and cov >= 0.95:
            morph = "photo_fullbleed"
        elif big and 50 <= chars < 600:
            morph = "photo_caption"
        elif not big and chars >= 800:
            morph = "text"
        elif big or rects:
            morph = "mix"
        else:
            morph = "light_text"
        per.append(dict(page=pno, chars=chars,
                        n_imgs=len(rects), big_imgs=big, cov=round(cov, 3), morph=morph))
    return dict(fonts=fonts, sizes=sizes, tcolors=tcolors, vfill=vfill,
                x0s=x0s, x1s=x1s, pws=pws, per=per, img_dpis=img_dpis)

def classify(doc, ids, scan):
    """三型判型 → (page_type, evidence dict)"""
    per = scan["per"]
    ipp = statistics.mean([p["n_imgs"] for p in per]) if per else 0
    chars_med = statistics.median([p["chars"] for p in per]) if per else 0
    fullbleed_ratio = sum(1 for p in per if p["big_imgs"] >= 1 and p["cov"] >= 0.85) / max(1, len(per))
    fills_total = sum(scan["vfill"].values())
    ftop = [f for f, _ in scan["fonts"].most_common(5)]
    ev = dict(imgs_per_page=round(ipp, 2), chars_median=chars_med,
              fullbleed_page_ratio=round(fullbleed_ratio, 2), fills_total=fills_total,
              fonts_top=ftop)
    # 判型顺序: image → baked → vector（宽松兜底在最后）
    if chars_med < 20:
        return "image", ev
    if 0.5 <= ipp <= 3 and fullbleed_ratio >= 0.6 and chars_med >= 20:
        # 每页恒 1 张整页位图 + 存在文本层候选 → 烘焙底图型（最终由探针裁决可见性;
        # chars 阈值不能设 100: 视觉主导刊(如 NG 08 期 photo_fullbleed 占半)12 页采样
        # 字符中位仅 42, 但文本层真实存在(全书逐页中位 349)）
        return "baked", ev
    if fills_total >= 30 or ipp > 3 or chars_med >= 100:
        return "vector", ev
    return "image", ev

def auto_density(ipp, cov, chars_med, page_type):
    if page_type == "baked":
        return "baked"
    if page_type == "image":
        return "fullbleed"
    if ipp >= 5:
        return "collage"
    if cov >= 0.90:
        return "fullbleed"
    if cov <= 0.60:
        return "text-led" if chars_med > 1500 else "restraint"
    if cov >= 0.60:
        return "photo"
    return "balance"

# ---------------- 档案卡构建 ----------------
def build_card(doc, scan, ids, page_type, name, min_long=3840):
    per = scan["per"]
    pw = statistics.median(scan["pws"]) if scan["pws"] else None
    ph = doc[0].rect.height
    # 字体分桶（按字符量加权 top; 规约到家族名以适配 J1 前缀匹配）
    serif = list(dict.fromkeys(family_of(f) for f, _ in scan["fonts"].most_common(14)
                               if bucket_font(f) == "serif"))[:4]
    sans = list(dict.fromkeys(family_of(f) for f, _ in scan["fonts"].most_common(20)
                              if bucket_font(f) == "sans"))[:6]
    # serif 栈兜底: 取最长家族名（出版刊 serif 常含 Book/Text 词, 兜底取 top1）
    if not serif:
        top = [family_of(f) for f, _ in scan["fonts"].most_common(1)]
        serif = top if top else []
    # 色板双源
    text_colors = [h for h, _ in scan["tcolors"].most_common(8)]
    fill_colors = [h for h, _ in scan["vfill"].most_common(12)]
    px = aggregate_pixel_palette(doc, ids) if doc.page_count else []
    if page_type == "vector" and fill_colors:
        sig = fill_colors[:6]
    else:
        # baked/image 型: 文字色优先(非黑白置顶), 像素板补充
        strong = [c for c in text_colors if c and c not in ("#000000", "#FFFFFF")]
        sig = (strong[:3] + [c for c, _ in px[:4]])[:6]
        sig = list(dict.fromkeys(sig))
    # 边距
    ml = round(statistics.median(scan["x0s"]) / pw * 100, 1) if scan["x0s"] and pw else None
    mr = round((pw - statistics.median(scan["x1s"])) / pw * 100, 1) if scan["x1s"] and pw else None
    # 栏数（30pt bin 聚类, 与四门同参）; baked 型聚类失效 → None
    cols = None
    if page_type != "baked" and scan["x0s"]:
        bins = Counter(int(x // 30) for x in scan["x0s"])
        cols = sum(1 for _, c in bins.most_common(8) if c >= max(1, len(scan["x0s"]) * 0.15))
    # dpi: 主图有效 DPI 中位数（baked 型即底图 DPI）
    dpi = round(statistics.median(scan["img_dpis"])) if scan["img_dpis"] else None
    if dpi is None:
        dpi = max(300, math.ceil(min_long / (max(pw or 600, 1) / 72.0)))  # 矢量-only 等效目标
    cov = round(statistics.mean([p["cov"] for p in per]), 3) if per else 0
    ipp = round(statistics.mean([p["n_imgs"] for p in per]), 2) if per else 0
    chars_med = statistics.median([p["chars"] for p in per]) if per else 0
    density = auto_density(ipp, cov, chars_med, page_type)
    morph_quota = {}
    for p in per:
        morph_quota[p["morph"]] = morph_quota.get(p["morph"], 0) + 1
    morph_quota = {k: round(v / len(per) * 100) for k, v in
                   sorted(morph_quota.items(), key=lambda kv: -kv[1])} if per else {}
    # 角色字号分桶: caption<=8 / body 9-12.5 / mid 13-19 / display>=20
    buckets = {"caption": Counter(), "body": Counter(), "mid": Counter(), "display": Counter()}
    for s, n in scan["sizes"].items():
        k = "caption" if s <= 8 else ("body" if s <= 12.5 else ("mid" if s <= 19 else "display"))
        buckets[k][s] += n
    roles = {k: sorted(v.items(), key=lambda kv: -kv[1])[:3] for k, v in buckets.items() if v}
    card = dict(
        name=name, page_pt=(round(pw or 0), round(ph)), dpi=dpi,
        fonts_serif=serif, fonts_sans=sans, sig_colors=sig,
        margin_l=ml, margin_r=mr, cols=cols, density=density, cov_ref=cov,
    )
    if page_type == "image":
        card["sig_degraded"] = True
        card["serif_degraded"] = True
        card["sans_degraded"] = True
    # v2.16 全量分位数: 交付口径必须来自全量逐页, 采样模式显式标注不可作档案卡定稿
    cs = sorted(p["chars"] for p in per)
    cvs = sorted(p["cov"] for p in per)
    def q(arr, p):
        if not arr:
            return None
        return arr[min(len(arr) - 1, round(p * (len(arr) - 1)))]
    meta = dict(page_type=page_type, n_pages=doc.page_count, sampled=len(per),
                sampling=("full" if len(per) >= doc.page_count else "sample"),
                imgs_per_page=ipp, chars_median=chars_med,
                chars_quantiles=dict(p05=q(cs, .05), p25=q(cs, .25), p50=q(cs, .50),
                                     p75=q(cs, .75), p95=q(cs, .95), max=cs[-1] if cs else 0),
                cov_quantiles=dict(p05=q(cvs, .05), p50=q(cvs, .50), p95=q(cvs, .95)),
                morph_quota=morph_quota,
                text_colors=text_colors, fill_colors=fill_colors,
                pixel_palette=px, size_roles=roles,
                img_dpis=sorted(set(scan["img_dpis"]))[:8],
                four_k_note=("baked 型: 原刊底图 DPI 即上限, superres.sh 4x 超分后再入 4K 版"
                             if page_type == "baked" else
                             "image 型: 无可用文本层, 建议整刊转像素复刻或人工重建" if page_type == "image" else
                             "vector 型: 全参数可测, 直接入四门验收"))
    return card, meta

def render_md(card, meta, path):
    pt = meta["page_type"]
    ev = meta.get("page_type_evidence", {})
    type_desc = {"vector": "矢量型（全参数可测）",
                 "baked": "烘焙底图型（视觉烘焙进整页位图 + 可见矢量文本层）",
                 "image": "图片型（无可用文本层, 降级卡）"}[pt]
    lines = [
        f"# DNA 档案卡 · {card['name']}",
        "",
        f"- **判型**: `{pt}` — {type_desc}",
        f"- **页数**: {meta['n_pages']}（{('全量逐页' if meta.get('sampling') == 'full' else '采样 ' + str(meta['sampled']) + ' 页——仅预览口径')}）· "
        f"画布 {card['page_pt'][0]}x{card['page_pt'][1]}pt",
        f"- **字符分位**: {meta.get('chars_quantiles')} · 覆盖率分位 {meta.get('cov_quantiles')}",
        f"- **判型证据**: 图/页 {ev.get('imgs_per_page')} · 字符中位 {ev.get('chars_median')} · "
        f"整页图页占比 {ev.get('fullbleed_page_ratio')} · 矢量填充总数 {ev.get('fills_total')}",
        f"- **版式**: 边距 L {card['margin_l']}% / R {card['margin_r']}% · 栏 {card['cols']} · "
        f"density=`{card['density']}` · cov_ref {card['cov_ref']}",
        f"- **serif 栈**: {', '.join(card['fonts_serif']) or '（降级）'}",
        f"- **sans 栈**: {', '.join(card['fonts_sans']) or '（降级）'}",
        f"- **签名色**: {' '.join(card['sig_colors'])}",
        f"- **色板双源**: 文字色 {meta['text_colors'][:5]} / 像素板 {[(c, p) for c, p in meta['pixel_palette'][:5]]}",
        f"- **主图 DPI**: {card['dpi']}（{meta['img_dpis']}）",
        f"- **页面型态配额**: {meta['morph_quota']}",
        f"- **角色字号**: " + " · ".join(f"{k}={v}" for k, v in meta["size_roles"].items()),
        "",
        f"**4K 管线**: {meta['four_k_note']}",
        "",
        "## 粘贴进 journal_4k_check.PROFILES",
        "",
        "```python",
        f'"{path}": {json.dumps(card, ensure_ascii=False, indent=2).replace("null", "None").replace("true", "True").replace("false", "False")},',
        "```",
        "",
    ]
    return "\n".join(lines)

def main():
    ap = argparse.ArgumentParser(description="期刊 PDF 逆向工程 → 三型判型 → DNA 档案卡 (v2.16 全量逐页)")
    ap.add_argument("pdf", help="期刊 PDF 路径")
    ap.add_argument("--out", default="dna_out", help="输出目录")
    ap.add_argument("--name", default=None, help="档案卡名（默认用文件名大写）")
    ap.add_argument("--json", dest="jsonout", help="覆盖 dna_card.json 路径")
    ap.add_argument("--full", action="store_true", help="全量逐页扫描（默认行为，显式声明）")
    ap.add_argument("--sample", type=int, default=None,
                    help="仅快速预览时显式采样 N 页（非交付口径；不落盘 dna_pages.json）")
    args = ap.parse_args()

    path = Path(args.pdf)
    if not path.exists():
        print(f"FAIL: 文件不存在 {path}", file=sys.stderr); sys.exit(2)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    key = (args.name or path.stem).upper().replace("-", "_")[:16]

    doc = fitz.open(str(path))
    # v2.16: 默认全量逐页（不受 12 页采样约束）；--sample N 仅作显式快速预览
    ids = (list(range(doc.page_count)) if args.sample is None
           else sample_pages(doc.page_count, max(2, min(args.sample, doc.page_count))))
    scan = scan_pages(doc, ids)
    page_type, ev = classify(doc, ids, scan)
    card, meta = build_card(doc, scan, ids, page_type, args.name or path.stem)
    meta["page_type_evidence"] = ev
    meta["page_pt"] = card["page_pt"]

    # 烘焙型补文本层可见性探针（判型证据闭环）：对字符最多的 3 页探针取 max,
    # 照片页少量小字 diff 天然偏低, 单页探针会误降级（10 期 p34 实证 0.8% vs 文字页 89%）
    if page_type == "baked":
        probe_pages = [p["page"] for p in sorted(scan["per"], key=lambda x: -x["chars"])[:3]]
        probe = text_visible_probe(doc, probe_pages)
        vis, vis_pno = probe if probe else (None, None)
        meta["text_visible_diff_pct"] = vis
        meta["text_visible_probe_page"] = vis_pno
        if vis is not None and vis < 0.3:
            # 探针确认无可见文本层 → 降级重判为图片型
            meta["page_type"] = page_type = "image"
            card, meta_old = build_card(doc, scan, ids, "image", card["name"])
            meta.update({k: v for k, v in meta_old.items() if k != "page_type_evidence"})
            meta["four_k_note"] = "image 型(降级重判): 文本层探针 <0.3%, 无可用文本层"
    doc.close()

    report = dict(source=str(path), profile_key=key, card=card, meta=meta)
    jout = Path(args.jsonout) if args.jsonout else out / "dna_card.json"
    jout.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "dna_card.md").write_text(render_md(card, meta, key), encoding="utf-8")
    if meta.get("sampling") == "full":
        (out / "dna_pages.json").write_text(
            json.dumps(dict(source=str(path), n_pages=meta["n_pages"],
                            sampling="full", pages=scan["per"]),
                       ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"== 逆向工程 · {path.name}  [口径: {meta['sampling']} · {len(ids)}/{meta['n_pages']} 页]")
    print(f"  判型: {page_type}  证据: 图/页={ev['imgs_per_page']} 字符中位={ev['chars_median']} "
          f"整页图占比={ev['fullbleed_page_ratio']} 填充数={ev['fills_total']}")
    print(f"  画布 {card['page_pt'][0]}x{card['page_pt'][1]}pt · 边距 L{card['margin_l']}%/R{card['margin_r']}% · "
          f"栏 {card['cols']} · density={card['density']} · dpi={card['dpi']}")
    print(f"  serif: {card['fonts_serif']}")
    print(f"  sans : {card['fonts_sans']}")
    print(f"  色板 : {card['sig_colors']}")
    print(f"  型态 : {meta['morph_quota']}")
    if meta.get("text_visible_diff_pct") is not None:
        print(f"  文本层探针: diff {meta['text_visible_diff_pct']}% (页 {meta.get('text_visible_probe_page')})")
    print(f"== 输出: {jout} + {out/'dna_card.md'}")
    print("  下一步: 将 card 粘入 journal_4k_check.PROFILES 后即可 --profile 验收")
    sys.exit(0)

if __name__ == "__main__":
    main()
