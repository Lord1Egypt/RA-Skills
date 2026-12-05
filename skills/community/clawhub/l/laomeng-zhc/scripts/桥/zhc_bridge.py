# -*- coding: utf-8 -*-
"""ZHC JSON 桥后端 BRIDGE-1.0

形态：常驻进程，一行一报文。
  stdin  每行一个请求 JSON：{"版本":"1.0","模块":"表","方法":"导出csv","参数":{...}}
  stdout 每行一个响应 JSON：{"成功":true,"结果":...} 或 {"成功":false,"错误":{"码":"B003","信息":"..."}}

铁律：本进程只做「结构化 IR 落地」，不参与编译，不影响 .zc → exe 链路。
缺依赖不算崩溃，按 B003 回错，让 ZHC 侧走降级路径。
"""
import io
import json
import os
import sys
import traceback

版本 = "1.0"
协议版本 = "1.0"


# ---------------- 响应构造 ----------------
def ok(结果):
    return {"成功": True, "结果": 结果}


def err(码, 信息):
    return {"成功": False, "错误": {"码": 码, "信息": 信息}}


# ---------------- 表 IR 校验 ----------------
def _取表(参数):
    """从参数里取表 IR，并做白名单校验；不合格返回 (None, 错误响应)。"""
    表 = 参数.get("表")
    if not isinstance(表, dict):
        return None, err("B004", "参数校验失败：缺少 表")
    列 = 表.get("列")
    行 = 表.get("行")
    if not isinstance(列, list) or not isinstance(行, list):
        return None, err("B004", "参数校验失败：表 必须含 列 与 行 两个数组")
    列名 = []
    for c in 列:
        if not isinstance(c, dict) or "名" not in c or "类型" not in c:
            return None, err("B004", "参数校验失败：列元素必须含 名 与 类型")
        列名.append(str(c["名"]))
    for r in 行:
        if not isinstance(r, list):
            return None, err("B004", "参数校验失败：行元素必须是数组")
        if len(r) != len(列名):
            return None, err("B004", "参数校验失败：某行元素个数与列数不一致")
    return (列名, [c.get("类型") for c in 列], 行), None


def _取路径(参数, 默认后缀):
    路径 = 参数.get("路径")
    if not 路径:
        return None, err("B004", "参数校验失败：缺少 路径")
    路径 = os.path.abspath(str(路径))
    目录 = os.path.dirname(路径)
    if 目录 and not os.path.isdir(目录):
        try:
            os.makedirs(目录, exist_ok=True)
        except OSError as e:
            return None, err("B005", "写盘失败：目录不可创建（%s）" % e)
    if not os.path.splitext(路径)[1]:
        路径 += 默认后缀
    return 路径, None


def _查可写(路径):
    """目标不可写时提前报 B005，不让 open 抛到外层。"""
    目录 = os.path.dirname(路径) or "."
    if not os.access(目录, os.W_OK):
        return err("B005", "写盘失败：目录只读（%s）" % 目录)
    if os.path.exists(路径) and not os.access(路径, os.W_OK):
        return err("B005", "写盘失败：文件只读（%s）" % 路径)
    return None


def _单元文本(v):
    """产物里的单元格文本口径：空→""，布尔→true/false（与 JSON 一致，
    否则 csv 会被 python 写成 True/False，反向读取就比对不上）。"""
    if v is None:
        return ""
    if v is True:
        return "true"
    if v is False:
        return "false"
    return str(v)


# ---------------- 方法：表 ----------------
def 表_导出csv(参数):
    解, e = _取表(参数)
    if e:
        return e
    列名, 类型, 行 = 解
    路径, e = _取路径(参数, ".csv")
    if e:
        return e
    e = _查可写(路径)
    if e:
        return e
    import csv
    try:
        with io.open(路径, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(列名)
            for r in 行:
                w.writerow([_单元文本(v) for v in r])
    except OSError as ex:
        return err("B005", "写盘失败：%s" % ex)
    return ok({"路径": 路径, "行数": len(行), "列数": len(列名), "字节": os.path.getsize(路径)})


def 表_导出xlsx(参数):
    """xlsx 一律用标准库 zipfile 直写 OOXML 最小集，不依赖 openpyxl。
    理由：桥是可选能力，越少外部依赖，降级触发面越小；本机断网也能出产物。"""
    解, e = _取表(参数)
    if e:
        return e
    列名, 类型, 行 = 解
    路径, e = _取路径(参数, ".xlsx")
    if e:
        return e
    e = _查可写(路径)
    if e:
        return e
    try:
        _写xlsx(路径, 列名, 类型, 行, str(参数.get("工作表") or "数据"))
    except OSError as ex:
        return err("B005", "写盘失败：%s" % ex)
    return ok({"路径": 路径, "行数": len(行), "列数": len(列名), "字节": os.path.getsize(路径)})


def _列号(idx):
    """0 -> A, 25 -> Z, 26 -> AA"""
    s = ""
    idx += 1
    while idx:
        idx, r = divmod(idx - 1, 26)
        s = chr(65 + r) + s
    return s


def _xesc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _xlsx单元格(ref, v, 类型):
    if v is None or v == "":
        return ""
    t = str(类型 or "文本")
    if t == "逻辑":
        try:
            b = 1 if (v is True or str(v).lower() in ("真", "true", "1")) else 0
        except Exception:
            b = 0
        return '<c r="%s" t="b"><v>%d</v></c>' % (ref, b)
    if t in ("整数", "浮点"):
        try:
            num = float(v) if t == "浮点" else int(v)
        except (TypeError, ValueError):
            return '<c r="%s" t="inlineStr"><is><t>%s</t></is></c>' % (ref, _xesc(v))
        if t == "浮点":
            return '<c r="%s"><v>%s</v></c>' % (ref, repr(float(v)))
        return '<c r="%s"><v>%d</v></c>' % (ref, num)
    return '<c r="%s" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>' % (ref, _xesc(v))


def _写xlsx(路径, 列名, 类型, 行, 表名):
    import zipfile
    rows = []
    rows.append("<row r=\"1\">" + "".join(
        _xlsx单元格(_列号(i) + "1", n, "文本") for i, n in enumerate(列名)) + "</row>")
    for ri, r in enumerate(行, start=2):
        cells = []
        for ci, v in enumerate(r):
            cells.append(_xlsx单元格(_列号(ci) + str(ri), v, 类型[ci] if ci < len(类型) else "文本"))
        rows.append('<row r="%d">%s</row>' % (ri, "".join(cells)))
    sheet = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
             '<sheetData>%s</sheetData></worksheet>' % "".join(rows))
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
          '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>')
    wb = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
          '<sheets><sheet name="%s" sheetId="1" r:id="rId1"/></sheets></workbook>' % _xesc(表名[:31]))
    wbrels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
              '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
              '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
              '</Relationships>')
    with zipfile.ZipFile(路径, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", wb)
        z.writestr("xl/_rels/workbook.xml.rels", wbrels)
        z.writestr("xl/worksheets/sheet1.xml", sheet)


# ---------------- 方法：文档 ----------------
def 文档_导出docx(参数):
    """docx 同样零第三方依赖：zipfile 直写 OOXML 最小集（段落 + 表格）。"""
    解, e = _取表(参数)
    if e:
        return e
    列名, 类型, 行 = 解
    路径, e = _取路径(参数, ".docx")
    if e:
        return e
    e = _查可写(路径)
    if e:
        return e
    try:
        _写docx(路径, 参数.get("标题"), 参数.get("段落") or [], 列名, 行)
    except OSError as ex:
        return err("B005", "写盘失败：%s" % ex)
    return ok({"路径": 路径, "行数": len(行), "列数": len(列名), "字节": os.path.getsize(路径)})


def _wesc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _w段(text, 加粗=False, 字号半磅=None):
    rpr = ""
    if 加粗 or 字号半磅:
        rpr = "<w:rPr>" + ("<w:b/>" if 加粗 else "")
        if 字号半磅:
            rpr += '<w:sz w:val="%d"/>' % 字号半磅
        rpr += "</w:rPr>"
    return ('<w:p><w:r>%s<w:t xml:space="preserve">%s</w:t></w:r></w:p>' % (rpr, _wesc(text)))


def _w单元格(text, 加粗=False):
    return "<w:tc><w:p><w:r>%s<w:t xml:space=\"preserve\">%s</w:t></w:r></w:p></w:tc>" % (
        "<w:rPr><w:b/></w:rPr>" if 加粗 else "", _wesc(text))


def _写docx(路径, 标题, 段落, 列名, 行):
    import zipfile
    body = []
    if 标题:
        body.append(_w段(标题, 加粗=True, 字号半磅=32))
    for p in 段落:
        body.append(_w段(p))
    if 列名:
        borders = ('<w:tblPr><w:tblBorders>'
                   + "".join('<w:%s w:val="single" w:sz="4" w:space="0" w:color="auto"/>' % k
                             for k in ("top", "left", "bottom", "right", "insideH", "insideV"))
                   + '</w:tblBorders></w:tblPr>')
        trs = ["<w:tr>" + "".join(_w单元格(n, 加粗=True) for n in 列名) + "</w:tr>"]
        for r in 行:
            trs.append("<w:tr>" + "".join(_w单元格(_单元文本(v)) for v in r) + "</w:tr>")
        body.append("<w:tbl>" + borders + "".join(trs) + "</w:tbl>")
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           '<w:body>%s<w:sectPr/></w:body></w:document>' % "".join(body))
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>')
    with zipfile.ZipFile(路径, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", doc)


# ---------------- 方法：页面 ----------------
def 页面_导出html(参数):
    """响应式静态页：只用流体排版，不写像素断点，导出物不含 script。"""
    解, e = _取表(参数)
    if e:
        return e
    列名, 类型, 行 = 解
    路径, e = _取路径(参数, ".html")
    if e:
        return e
    e = _查可写(路径)
    if e:
        return e
    标题 = str(参数.get("标题") or "ZHC 数据页")
    esc = lambda s: (str(s).replace("&", "&amp;").replace("<", "&lt;")
                     .replace(">", "&gt;").replace('"', "&quot;"))
    头 = "".join("<th>%s</th>" % esc(n) for n in 列名)
    体 = []
    for r in 行:
        体.append("<tr>" + "".join("<td>%s</td>" % esc(_单元文本(v)) for v in r) + "</tr>")
    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<style>
:root{--fg:#1c1c1e;--bg:#fff;--line:#d8d8dc;--head:#f4f4f6}
*{box-sizing:border-box}
body{margin:0;padding:clamp(1rem,3vw,2.5rem);font:clamp(0.95rem,1.6vw,1.05rem)/1.6 system-ui,"Microsoft YaHei",sans-serif;color:var(--fg);background:var(--bg)}
h1{font-size:clamp(1.4rem,3.2vw,2.1rem);margin:0 0 1rem}
.wrap{overflow-x:auto}
table{border-collapse:collapse;width:100%%;min-width:min(100%%,32rem)}
th,td{border:1px solid var(--line);padding:clamp(.4rem,1vw,.7rem);text-align:left}
th{background:var(--head);font-weight:600;position:sticky;top:0}
tbody tr:nth-child(even){background:#fafafb}
</style>
</head>
<body>
<h1>%s</h1>
<div class="wrap">
<table>
<thead><tr>%s</tr></thead>
<tbody>%s</tbody>
</table>
</div>
</body>
</html>
""" % (esc(标题), esc(标题), 头, "".join(体))
    try:
        io.open(路径, "w", encoding="utf-8", newline="\n").write(html)
    except OSError as ex:
        return err("B005", "写盘失败：%s" % ex)
    return ok({"路径": 路径, "行数": len(行), "列数": len(列名), "字节": os.path.getsize(路径)})


def 桥_版本(参数):
    return ok({"协议": 协议版本, "实现": "python", "Python": sys.version.split()[0],
                   "第三方依赖": 0, "产物格式": sorted({m + "." + f for (m, f) in 方法表})})



# ================ 与工程主桥同源的扩展能力（BRIDGE-1.0 对齐段） ================
# 本段从工程主桥逐字抽取，仅覆盖 表.导出markdown / 表.导入csv / 表.导入xlsx /
# 文档.导出pdf / 页面.导出astro / 页面.导出astro站 及其私有辅助，不改动上方既有实现。

_共享缓存 = {}

页面组件白名单 = {
    "区块": {"类", "子"},
    "网格": {"最小列宽", "列间距", "子"},
    "标题": {"级别", "文本"},
    "文本": {"文本"},
    "表格": {"表", "标题"},
    "图片": {"地址", "替代", "宽高比"},
    "按钮": {"文本", "链接", "样式"},
    "列表": {"项", "有序"},
    "分隔": set(),
}

页面预设 = {
    # 宽=None 表示不限宽（桌面自适应）；宽=数字表示锁定视口宽（竖屏短视频/海报）
    # 幅/题 三元组口径：[最小 rem, 中间 cqi 系数, 最大 rem]；中间项用容器查询单位，
    # 字号才真正随容器宽度插值（写死 rem 的 clamp 中间值等于固定字号，不是弹性）。
    "横屏默认": {"宽": None, "幅": (0.95, 3.2, 1.15), "题": (1.50, 6.5, 2.40), "间距": "1.25rem"},
    "竖屏720x1280": {"宽": 720, "幅": (0.95, 4.6, 1.30), "题": (1.60, 9.0, 2.80), "间距": "1.5rem"},
}

_页样式 = """
:root{--fg:#1c1c1e;--bg:#fff;--muted:#6b6b70;--line:#d9d9de;--head:#f4f4f6;--accent:#2563eb;--gap:1.25rem;--vp:100%}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;padding:clamp(1rem,3cqi,2.5rem);max-inline-size:min(100%,var(--vp));margin-inline:auto;
     font-size:clamp(var(--fs-min),var(--fs-opt),var(--fs-max));line-height:1.65;
     color:var(--fg);background:var(--bg);font-family:system-ui,"Microsoft YaHei","PingFang SC",sans-serif}
h1,h2,h3,h4{margin:0 0 .75rem;line-height:1.25;font-weight:650}
h1{font-size:clamp(var(--h-min),var(--h-opt),var(--h-max))}
h2{font-size:clamp(calc(var(--h-min)*.82),calc(var(--h-opt)*.72),calc(var(--h-max)*.8))}
h3,h4{font-size:clamp(calc(var(--h-min)*.9),var(--fs-opt),var(--h-max))}
p{margin:0 0 .9rem}
.blk{container-type:inline-size;display:block;margin-block-end:var(--gap)}
.grid{display:grid;gap:var(--gap);container-type:inline-size;
      grid-template-columns:repeat(auto-fit,minmax(min(100%,var(--mincol,18rem)),1fr))}
.grid>*{min-width:0}
.scroll{overflow-x:auto;container-type:inline-size}
table{border-collapse:collapse;width:100%}
caption{text-align:left;color:var(--muted);padding-block-end:.4rem}
th,td{border:1px solid var(--line);padding:clamp(.35rem,1.2cqi,.65rem);text-align:left;word-break:break-word}
th{background:var(--head);font-weight:600;position:sticky;top:0}
tbody tr:nth-child(even){background:#fafafb}
img{display:block;border-radius:.5rem}
ul,ol{margin:0 0 .9rem;padding-inline-start:1.4rem}
li{margin-block-end:.35rem}
hr{border:0;border-top:1px solid var(--line);margin-block:var(--gap)}
.btn{display:inline-block;padding:.55rem 1.1rem;border-radius:.5rem;text-decoration:none;
     border:1px solid var(--accent);color:var(--accent);margin-inline-end:.6rem}
.btn.主{background:var(--accent);color:#fff}
"""

Astro锁版本 = "5.18.2"

_astro配置 = """import { defineConfig } from 'astro/config';

// 本文件由 ZHC 桥生成：静态输出、零 JS 注入，产物为纯 HTML + 内联样式。
// Astro 小版本已锁进契约，升级需走变更单，不要就地改这里。
export default defineConfig({
  output: 'static',
  build: { format: 'file' },
  compressHTML: true,
});
"""

def 表_导出markdown(参数):
    """markdown 表格文本：给 路径 就落地，不给只回文本（契约 3.1）。
    单元格里的竖线转义成 \\|，否则 markdown 表格会被撑破。"""
    解, e = _取表(参数)
    if e:
        return e
    列名, 类型, 行 = 解

    def 格(v):
        return _单元文本(v).replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", " ")

    行们 = ["| " + " | ".join(格(n) for n in 列名) + " |",
            "| " + " | ".join("---" for _ in 列名) + " |"]
    for r in 行:
        行们.append("| " + " | ".join(格(v) for v in r) + " |")
    文本 = "\n".join(行们) + "\n"
    路径 = 参数.get("路径")
    if not 路径:
        return ok({"markdown": 文本, "行数": len(行), "列数": len(列名), "字节": len(文本.encode("utf-8"))})
    路径, e = _取路径(参数, ".md")
    if e:
        return e
    e = _查可写(路径)
    if e:
        return e
    try:
        io.open(路径, "w", encoding="utf-8", newline="\n").write(文本)
    except OSError as ex:
        return err("B005", "写盘失败：%s" % ex)
    return ok({"路径": 路径, "行数": len(行), "列数": len(列名), "字节": os.path.getsize(路径)})

def _推类型(v):
    """单值类型推断，口径与 ZHC 的 整数/浮点/逻辑/文本 四型对齐。"""
    s = (v or "").strip()
    if s == "":
        return None
    if s in ("true", "false", "真", "假"):
        return "逻辑"
    try:
        int(s)
        return "整数"
    except ValueError:
        pass
    try:
        float(s)
        return "浮点"
    except ValueError:
        return "文本"

def _归列型(型们):
    """整列合并推断：全空按文本；整数+小数→浮点；与非数值混→文本。"""
    有效 = [t for t in 型们 if t]
    if not 有效:
        return "文本"
    if all(t == "整数" for t in 有效):
        return "整数"
    if all(t in ("整数", "浮点") for t in 有效):
        return "浮点"
    if all(t == "逻辑" for t in 有效):
        return "逻辑"
    return "文本"

def _按型转(s, 型):
    if s is None:
        return None
    s = str(s)
    if 型 == "整数":
        return int(s)
    if 型 == "浮点":
        return float(s)
    if 型 == "逻辑":
        return s.strip() in ("true", "真")
    return s

def _成表(表头, 数据行):
    """原料二维文本 → 合法表 IR（列型按整列归并，单元格按列型回转）。"""
    列数 = len(表头)
    行们 = []
    for r in 数据行:
        r = list(r) + [""] * (列数 - len(r))
        行们.append(r[:列数])
    类型 = []
    for i in range(列数):
        类型.append(_归列型([_推类型(r[i]) for r in 行们]))
    列 = [{"名": str(表头[i]), "类型": 类型[i]} for i in range(列数)]
    规范化 = []
    for r in 行们:
        行 = []
        for i in range(列数):
            行.append(None if str(r[i]).strip() == "" else _按型转(r[i], 类型[i]))
        规范化.append(行)
    return {"类型": "表", "列": 列, "行": 规范化}

def _读文本(路径, 编码=None):
    """编码候选序：显式指定 → utf-8-sig → gbk（Excel 中文另存的 CSV 多为 gbk）。"""
    候选 = [编码] if 编码 else []
    候选 += ["utf-8-sig", "gbk"]
    最后 = None
    for enc in 候选:
        if not enc:
            continue
        try:
            return io.open(路径, "r", encoding=enc, newline="").read(), enc, None
        except UnicodeDecodeError as ex:
            最后 = ex
        except OSError as ex:
            return None, None, err("B005", "读取失败：%s" % ex)
    return None, None, err("B004", "参数校验失败：编码无法识别（%s）" % 最后)

def _像markdown表格(文本):
    """CSV 读取不设防的后果是「成功返回一张单列表」——数据全错却无报错。
    这里只拦最典型的 markdown 表格（含 | 且次行是 --- 分隔行），不改正常 CSV 行为。"""
    行们 = [x for x in 文本.splitlines() if x.strip()][:2]
    if len(行们) < 2 or "|" not in 行们[0]:
        return False
    单元 = [c.strip() for c in 行们[1].strip().strip("|").split("|")]
    return bool(单元) and all(c and set(c) <= set("-: ") for c in 单元)

def 表_导入csv(参数):
    """CSV → 表 IR。首行当列名，列型按整列推断，空单元格回 空。"""
    路径 = 参数.get("路径")
    if not 路径:
        return err("B004", "参数校验失败：缺少 路径")
    路径 = os.path.abspath(str(路径))
    if not os.path.isfile(路径):
        return err("B005", "读取失败：文件不存在（%s）" % 路径)
    文本, 编码, e = _读文本(路径, 参数.get("编码"))
    if e:
        return e
    if _像markdown表格(文本):
        return err("B004", "参数校验失败（E405）：这是 markdown 表格，不是 CSV"
                          "（表.导入csv 只吃真 CSV；markdown 读回请先转成 CSV）")
    import csv
    行们 = list(csv.reader(io.StringIO(文本)))
    行们 = [r for r in 行们 if any(str(c).strip() for c in r)]
    if not 行们:
        return err("B004", "参数校验失败：CSV 无有效数据行")
    表 = _成表(行们[0], 行们[1:])
    return ok({"表": 表, "行数": len(表["行"]), "列数": len(表["列"]), "编码": 编码, "字节": os.path.getsize(路径)})

def _xlsx单元格文本(c):
    """取 <c> 的文本值：共享字符串 / 内联字符串 / 布尔 / 数值原样。"""
    t = c.get("t") or ""
    文本 = None
    for 子 in c:
        名 = 子.tag.split("}")[-1]
        if 名 == "v":
            文本 = 子.text if 子.text is not None else ""
        elif 名 == "is":
            文本 = "".join(x.text or "" for x in 子.iter() if x.tag.split("}")[-1] == "t")
    if 文本 is None:
        return ""
    if t == "s":
        try:
            return _共享表()[int(文本)]
        except (ValueError, IndexError):
            return ""
    if t == "b":
        return "true" if 文本.strip() == "1" else "false"
    return 文本

def _共享表():
    return _共享缓存.get("v") or []

def 表_导入xlsx(参数):
    """xlsx → 表 IR。只认 OOXML 最小集（共享字符串 + 数值 + 布尔），
    复杂格式（公式结果、富文本分片）按纯文本读，不追求样式还原。"""
    路径 = 参数.get("路径")
    if not 路径:
        return err("B004", "参数校验失败：缺少 路径")
    路径 = os.path.abspath(str(路径))
    if not os.path.isfile(路径):
        return err("B005", "读取失败：文件不存在（%s）" % 路径)
    import zipfile
    import re
    import xml.etree.ElementTree as ET
    try:
        z = zipfile.ZipFile(路径)
    except (zipfile.BadZipFile, OSError) as ex:
        return err("B004", "参数校验失败：不是合法 xlsx（%s）" % ex)
    名单 = z.namelist()
    if "xl/worksheets/sheet1.xml" not in 名单:
        return err("B004", "参数校验失败：xlsx 内无 sheet1")
    _共享缓存["v"] = []
    if "xl/sharedStrings.xml" in 名单:
        sst = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in sst:
            _共享缓存["v"].append("".join(x.text or "" for x in si.iter()
                                          if x.tag.split("}")[-1] == "t"))
    sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    行们 = []
    for row in sheet.iter():
        if row.tag.split("}")[-1] != "row":
            continue
        单元 = {}
        for c in row:
            if c.tag.split("}")[-1] != "c":
                continue
            ref = c.get("r") or ""
            m = re.match(r"([A-Z]+)", ref)
            if not m:
                continue
            号 = 0
            for ch in m.group(1):
                号 = 号 * 26 + (ord(ch) - 64)
            单元[号 - 1] = _xlsx单元格文本(c)
        行们.append([单元.get(i, "") for i in range(max(单元) + 1)] if 单元 else [])
    行们 = [r for r in 行们 if any(str(x).strip() for x in r)]
    if not 行们:
        return err("B004", "参数校验失败：xlsx 无有效数据行")
    表 = _成表(行们[0], 行们[1:])
    return ok({"表": 表, "行数": len(表["行"]), "列数": len(表["列"]), "字节": os.path.getsize(路径)})

def 文档_导出pdf(参数):
    """pdf 零第三方依赖：Type0/CID 字体引用（STSong-Light + UniGB-UCS2-H），
    不嵌入字体文件，故产物体积与行数成正比、与字形库无关；中文显示依赖阅读器
    内置亚洲字体集（Adobe Reader / WPS / Chrome 均具备），代价是跨阅读器像素
    级排版不完全一致——本模块只承诺「结构正确、文字可读、可打印」。"""
    解, e = _取表(参数)
    if e:
        return e
    列名, 类型, 行 = 解
    路径, e = _取路径(参数, ".pdf")
    if e:
        return e
    e = _查可写(路径)
    if e:
        return e
    try:
        数据, 页数 = _pdf构建(参数.get("标题"), 参数.get("段落") or [], 列名, 行,
                          str(参数.get("预设") or "A4"), 参数.get("字号"))
        io.open(路径, "wb").write(数据)
    except OSError as ex:
        return err("B005", "写盘失败：%s" % ex)
    return ok({"路径": 路径, "行数": len(行), "列数": len(列名), "页数": 页数,
               "字节": os.path.getsize(路径)})

def _pdf宽(ch):
    """STSong-Light 的 Adobe-GB1 宽度近似：ASCII 半角 500/1000 em，其余 1000。"""
    return 500.0 if ord(ch) < 128 else 1000.0

def _pdf串宽(s, 字号):
    return sum(_pdf宽(c) for c in s) * 字号 / 1000.0

def _pdfhex(s):
    """BMP 内走 UCS-2 直接映射；超出 BMP 的字符用 '?' 占位（GB1 无对应码位）。"""
    out = []
    for c in s:
        o = ord(c)
        out.append("?" if o > 0xFFFF else c)
    return "".join(out).encode("utf-16-be").hex().upper()

def _pdf折行(s, 最大宽, 字号):
    """按估算宽度贪心折行；空白作为断点，超长无空白串允许硬切。"""
    行们 = []
    当前 = ""
    for c in s:
        if _pdf串宽(当前 + c, 字号) > 最大宽 and 当前:
            cut = 当前.rfind(" ")
            if cut > 0 and _pdf串宽(当前[cut + 1:], 字号) > 0:
                行们.append(当前[:cut])
                当前 = 当前[cut + 1:] + c
            else:
                行们.append(当前)
                当前 = c
        else:
            当前 += c
    if 当前:
        行们.append(当前)
    return 行们 or [""]

def _pdf构建(标题, 段落, 列名, 行, 预设, 字号参数):
    横 = 预设 in ("A4横", "横屏", "横屏默认")
    宽, 高 = (841.89, 595.28) if 横 else (595.28, 841.89)
    边距 = 56.0
    版心 = 宽 - 边距 * 2
    基字号 = float(字号参数) if 字号参数 else 10.5
    行距 = 基字号 * 1.55
    y = 高 - 边距
    页们 = []
    缓冲 = []

    内容 = []

    def 落页():
        页们.append((宽, 高, "".join(内容)))
        内容.clear()

    def 确保(高度):
        nonlocal y
        if y - 高度 < 边距:
            落页()
            y = 高 - 边距

    def 写字(s, 号=基字号, dy=0.0):
        nonlocal y
        确保(号 * 1.6 + dy)
        y -= 号 * 1.6 + dy
        内容.append("BT /F1 %.2f Tf %.2f %.2f Td <%s> Tj ET\n"
                    % (号, 边距, y, _pdfhex(s)))

    def 写段(s, 号=基字号):
        nonlocal y
        for 行文本 in _pdf折行(str(s), 版心, 号):
            确保(号 * 1.6)
            y -= 行距
            内容.append("BT /F1 %.2f Tf %.2f %.2f Td <%s> Tj ET\n"
                        % (号, 边距, y, _pdfhex(行文本)))

    if 标题:
        写段(标题, 基字号 * 1.7)
        y -= 行距 * 0.4
    for p in 段落:
        写段(p)
        y -= 行距 * 0.3
    if 列名 and 行:
        列数 = len(列名)
        列宽 = 版心 / 列数
        表字号 = max(7.0, 基字号 * 0.85)
        for 行号, 单元行 in enumerate([列名] + 行):
            加粗行 = 行号 == 0
            # 每格先折行，行高按最多折行数走，避免文字压线
            格们 = [_pdf折行(_单元文本(v), 列宽 - 6, 表字号) for v in 单元行]
            行高 = max(len(g) for g in 格们) * (表字号 * 1.5) + 4
            确保(行高)
            顶 = y
            y -= 行高
            内容.append("q 0.6 w %.2f %.2f %.2f %.2f re S Q\n" % (边距, y, 版心, 行高))
            for 列号 in range(1, 列数):
                x = 边距 + 列宽 * 列号
                内容.append("q 0.6 w %.2f %.2f m %.2f %.2f l S Q\n" % (x, y, x, 顶))
            for 列号, g in enumerate(格们):
                x = 边距 + 列宽 * 列号 + 3
                基线 = 顶 - 表字号 * 1.15
                for 片 in g:
                    内容.append("BT /F1 %.2f Tf %.2f %.2f Td <%s> Tj ET\n"
                                % (表字号, x, 基线, _pdfhex(片)))
                    基线 -= 表字号 * 1.5
    落页() if 内容 else None
    if not 页们:
        页们.append((宽, 高, ""))
    return _pdf封包(页们), len(页们)

def _pdf封包(页们):
    对象 = {}
    对象[3] = (b"<< /Type /Font /Subtype /Type0 /BaseFont /STSong-Light "
               b"/Encoding /UniGB-UCS2-H /DescendantFonts [4 0 R] /ToUnicode 6 0 R >>")
    对象[4] = (b"<< /Type /Font /Subtype /CIDFontType0 /BaseFont /STSong-Light "
               b"/CIDSystemInfo << /Registry (Adobe) /Ordering (GB1) /Supplement 2 >> "
               b"/FontDescriptor 5 0 R /DW 1000 >>")
    对象[5] = (b"<< /Type /FontDescriptor /FontName /STSong-Light /Flags 6 "
               b"/FontBBox [-25 -254 1000 880] /ItalicAngle 0 /Ascent 880 /Descent -120 "
               b"/CapHeight 880 /StemV 93 >>")
    # ToUnicode：UniGB-UCS2-H 的 2 字节码与 Unicode BMP 同值，映射为恒等区间即可，
    # 让阅读器能复制/搜索中文，且不必嵌入字体文件。
    cmap = (b"/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
            b"/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
            b"/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
            b"1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n"
            b"1 beginbfrange\n<0000> <FFFF> <0000>\nendbfrange\n"
            b"endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n")
    对象[6] = (b"<< /Length " + str(len(cmap)).encode("latin-1") + b" >>\nstream\n"
               + cmap + b"endstream")
    对象[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    孩子 = []
    号 = 7
    for (宽, 高, 流) in 页们:
        数据 = 流.encode("latin-1")
        页号, 流号 = 号, 号 + 1
        对象[页号] = ("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] "
                      "/Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>"
                      % (宽, 高, 流号)).encode("latin-1")
        对象[流号] = (b"<< /Length " + str(len(数据)).encode("latin-1") + b" >>\nstream\n"
                      + 数据 + b"\nendstream")
        孩子.append(页号)
        号 += 2
    对象[2] = ("<< /Type /Pages /Kids [" + " ".join("%d 0 R" % k for k in 孩子)
               + "] /Count %d >>" % len(孩子)).encode("latin-1")
    输出 = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    偏移 = {}
    for n in sorted(对象):
        偏移[n] = len(输出)
        输出 += ("%d 0 obj\n" % n).encode("latin-1") + 对象[n] + b"\nendobj\n"
    xref位置 = len(输出)
    总数 = max(对象) + 1
    输出 += ("xref\n0 %d\n" % 总数).encode("latin-1")
    输出 += b"0000000000 65535 f \n"
    for n in range(1, 总数):
        if n in 偏移:
            输出 += ("%010d 00000 n \n" % 偏移[n]).encode("latin-1")
        else:
            输出 += b"0000000000 65535 f \n"
    输出 += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
             % (总数, xref位置)).encode("latin-1")
    return bytes(输出)

def _页查键(节点, 路径):
    """属性白名单：越界即拒，不做「忽略多余键」的宽容处理——
    宽容会让拼写错的属性静默失效，用户看到的产物与写的代码不一致。"""
    允许 = 页面组件白名单.get(节点.get("类型"), set())
    多余 = set(节点) - 允许 - {"类型"}
    return sorted(多余)

def _页校验(节点, 路径="页面", 深度=0):
    """白名单校验：类型必须在册、属性不得越界、深度不超过 12 层。
    返回 (节点, 错误响应)；错误码统一 E405（IR 白名单外）。"""
    e405 = []
    if 深度 > 12:
        return None, err("B004", "参数校验失败（E405）：组件嵌套超过 12 层（%s）" % 路径)
    if isinstance(节点, list):
        for i, 子 in enumerate(节点):
            查, e = _页校验(子, "%s[%d]" % (路径, i), 深度 + 1)
            if e:
                return None, e
        return 节点, None
    if not isinstance(节点, dict):
        return None, err("B004", "参数校验失败（E405）：组件必须是对象（%s）" % 路径)
    类型 = 节点.get("类型")
    if 类型 not in 页面组件白名单:
        return None, err("B004", "参数校验失败（E405）：未知组件类型 %s（%s）" % (类型, 路径))
    多余 = _页查键(节点, 路径)
    if 多余:
        return None, err("B004", "参数校验失败（E405）：%s 属性越界 %s"
                         % (路径, "、".join(多余)))
    if 类型 == "表格":
        解, e = _取表(节点)
        if e:
            return None, err("B004", "参数校验失败（表格组件 %s）：%s" % (路径, e["错误"]["信息"]))
    if 类型 in ("区块", "网格"):
        子们 = 节点.get("子")
        if 子们 is not None and not isinstance(子们, list):
            return None, err("B004", "参数校验失败（E405）：子 必须是数组（%s）" % 路径)
        if isinstance(子们, list):
            for i, 子 in enumerate(子们):
                查, e = _页校验(子, "%s.子[%d]" % (路径, i), 深度 + 1)
                if e:
                    return None, e
    if 类型 == "列表":
        项 = 节点.get("项")
        if 项 is not None and not isinstance(项, list):
            return None, err("B004", "参数校验失败（E405）：项 必须是数组（%s）" % 路径)
    if 类型 == "标题":
        级 = 节点.get("级别", 1)
        if not isinstance(级, int) or 级 < 1 or 级 > 4:
            return None, err("B004", "参数校验失败（E405）：标题 级别 只接受 1~4（%s）" % 路径)
    return 节点, None

def _页转义(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))

def _页表格片段(列名, 行, 标题=None):
    头 = "".join("<th>%s</th>" % _页转义(n) for n in 列名)
    体 = ["<tr>" + "".join("<td>%s</td>" % _页转义(_单元文本(v)) for v in r) + "</tr>" for r in 行]
    图 = ""
    if 标题:
        图 = '<caption>%s</caption>' % _页转义(标题)
    return ('<div class="scroll"><table>%s<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
            % (图, 头, "".join(体)))

def _页渲染(节点):
    if isinstance(节点, list):
        return "".join(_页渲染(n) for n in 节点)
    if not isinstance(节点, dict):
        return ""
    类型 = 节点.get("类型")
    if 类型 == "区块":
        类 = _页转义(节点.get("类") or "")
        return '<section class="blk %s">%s</section>' % (类, _页渲染(节点.get("子") or []))
    if 类型 == "网格":
        最小 = 节点.get("最小列宽") or "18rem"
        列距 = 节点.get("列间距")
        样式 = ' style="--mincol:%s%s"' % (_页转义(最小),
                                          ";--gap:%s" % _页转义(列距) if 列距 else "")
        return '<div class="grid"%s>%s</div>' % (样式, _页渲染(节点.get("子") or []))
    if 类型 == "标题":
        级 = int(节点.get("级别", 1))
        return "<h%d>%s</h%d>" % (级, _页转义(节点.get("文本") or ""), 级)
    if 类型 == "文本":
        return "<p>%s</p>" % _页转义(节点.get("文本") or "")
    if 类型 == "表格":
        列名, 类型们, 行 = _取表(节点)[0]
        return _页表格片段(列名, 行, 节点.get("标题"))
    if 类型 == "图片":
        比 = 节点.get("宽高比")
        样式 = ' style="aspect-ratio:%s;object-fit:cover;width:100%%"' % _页转义(比) if 比 else ' style="max-width:100%"'
        return '<img src="%s" alt="%s"%s>' % (_页转义(节点.get("地址") or ""),
                                              _页转义(节点.get("替代") or ""), 样式)
    if 类型 == "按钮":
        样 = 节点.get("样式") or "主"
        return '<a class="btn %s" href="%s">%s</a>' % (_页转义(样), _页转义(节点.get("链接") or "#"),
                                                       _页转义(节点.get("文本") or ""))
    if 类型 == "列表":
        标 = "ol" if 节点.get("有序") else "ul"
        return "<%s>%s</%s>" % (标, "".join("<li>%s</li>" % _页转义(x) for x in (节点.get("项") or [])), 标)
    if 类型 == "分隔":
        return "<hr>"
    return ""

def _页令牌(页面):
    """设计令牌：IR 未给就用预设，给了就按 clamp(最小,优选,最大) 归一。"""
    预设 = 页面预设.get(str(页面.get("预设") or "横屏默认")) or 页面预设["横屏默认"]
    令 = 页面.get("设计令牌") or {}
    幅 = 令.get("字号") or 令.get("基准字号") or 预设["幅"]
    题 = 令.get("标题字号") or 预设["题"]
    间 = 令.get("间距") or 预设["间距"]
    if not isinstance(幅, (list, tuple)) or len(幅) != 3:
        幅 = 预设["幅"]
    if not isinstance(题, (list, tuple)) or len(题) != 3:
        题 = 预设["题"]
    return 预设, 幅, 题, 间

def _astro字面量(值):
    """Astro frontmatter 段是 JS 源码：字面量必须按 JS 反引号规则转义。
    不能沿用 HTML 的 &quot; 口径，否则实体名会原样印到页面标题上。"""
    s = str(值)
    return s.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")

def _astro包名(名):
    """npm 包名只接受小写 ASCII 与 ._-：中文站名必须净化，否则 npm 直接拒绝装。"""
    s = "".join(c.lower() if (c.isascii() and (c.isalnum() or c in "._-")) else "-"
                for c in str(名))
    while "--" in s:
        s = s.replace("--", "-")
    s = s.strip("-.")
    return (s or "zhc-site")[:60]

def _页取入参(参数):
    """Astro 导出的入参解析：页面 IR 优先，表兼容模式兜底。
    校验口径与 html 导出完全一致（白名单 / 深度 12 / 表格 IR），不另立标准。"""
    if "页面" in 参数:
        页面 = 参数.get("页面")
        if not isinstance(页面, dict):
            return None, None, err("B004", "参数校验失败（E405）：页面 必须是对象")
        _, e = _页校验(页面.get("组件") or [], "组件")
        if e:
            return None, None, e
        return 页面, "页面IR", None
    if 参数.get("表") is not None:
        解, e = _取表(参数)
        if e:
            return None, None, e
        标题 = 参数.get("标题") or "ZHC 数据页"
        页面 = {"标题": 标题, "设计令牌": None, "预设": 参数.get("预设") or "横屏默认",
                "组件": [{"类型": "标题", "级别": 1, "文本": 标题},
                         {"类型": "表格", "表": 参数.get("表"), "标题": 参数.get("表格标题")}]}
        return 页面, "表兼容", None
    return None, None, err("B004", "参数校验失败：缺少 页面（或兼容模式的 表）")

def _astro文档(页面, 组件):
    预设, 幅, 题, 间 = _页令牌(页面)
    标题 = 页面.get("标题") or "ZHC 页面"
    宽 = 页面.get("宽") or 预设.get("宽")
    变量 = ("--fs-min:%srem;--fs-opt:%scqi;--fs-max:%srem;"
            "--h-min:%srem;--h-opt:%scqi;--h-max:%srem;--gap:%s;%s"
            % (幅[0], 幅[1], 幅[2], 题[0], 题[1], 题[2], 间,
               "--vp:%dpx" % 宽 if 宽 else "--vp:100%"))
    宽度说明 = ('<meta name="viewport" content="width=%d, initial-scale=1">' % 宽) if 宽 else \
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
    头 = ("---\n"
          "// 由 ZHC 生成，勿手改：改动请回写 IR 后重导。\n"
          "const 标题 = `%s`;\n"
          "const 视口宽 = %s;\n"
          "const 预设名 = `%s`;\n"
          "---\n"
          % (_astro字面量(标题), 宽 if 宽 else "null",
             _astro字面量(页面.get("预设") or "横屏默认")))
    样式 = ("<style is:global>%s\n:root{%s}\n</style>\n" % (_页样式, 变量))
    return (头
            + "<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
            + 宽度说明 + "\n<title>{标题}</title>\n" + 样式 + "</head>\n<body>\n"
            + _页渲染(组件) + "\n</body>\n</html>\n")

def 页面_导出astro(参数):
    """单页 Astro 源（.astro）。产物口径同 html 导出：无 script、无像素断点。"""
    路径, e = _取路径(参数, ".astro")
    if e:
        return e
    e = _查可写(路径)
    if e:
        return e
    页面, 模式, e = _页取入参(参数)
    if e:
        return e
    try:
        io.open(路径, "w", encoding="utf-8", newline="\n").write(
            _astro文档(页面, 页面.get("组件") or []))
    except OSError as ex:
        return err("B005", "写盘失败：%s" % ex)
    return ok({"路径": 路径, "模式": 模式,
               "组件数": _页数组件({"子": 页面.get("组件") or []}),
               "字节": os.path.getsize(路径)})

def 页面_导出astro站(参数):
    """最小可构建的 Astro 静态站：package.json + astro.config.mjs + src/pages/index.astro。
    桥只产源文件；npm i / astro build 属用户侧构建环节，ZHC 自身不依赖 Node。"""
    目录 = 参数.get("目录") or 参数.get("路径")
    if not 目录:
        return err("B004", "参数校验失败：缺少 目录")
    目录 = os.path.abspath(str(目录))
    页面, 模式, e = _页取入参(参数)
    if e:
        return e
    包 = ('{\n'
          '  "name": "%s",\n'
          '  "private": true,\n'
          '  "type": "module",\n'
          '  "scripts": {\n'
          '    "dev": "astro dev",\n'
          '    "build": "astro build",\n'
          '    "preview": "astro preview"\n'
          '  },\n'
          '  "dependencies": {\n'
          '    "astro": "%s"\n'
          '  }\n'
          '}\n' % (_astro包名(参数.get("站名") or 页面.get("标题")), Astro锁版本))
    相对页 = os.path.join("src", "pages", "index.astro")
    写 = {"package.json": 包, "astro.config.mjs": _astro配置,
         相对页: _astro文档(页面, 页面.get("组件") or [])}
    总 = 0
    for 相对, 内容 in 写.items():
        全 = os.path.join(目录, 相对)
        父 = os.path.dirname(全)
        try:
            if 父 and not os.path.isdir(父):
                os.makedirs(父, exist_ok=True)
            io.open(全, "w", encoding="utf-8", newline="\n").write(内容)
        except OSError as ex:
            return err("B005", "写盘失败：%s（%s）" % (全, ex))
        总 += os.path.getsize(全)
    return ok({"目录": 目录, "模式": 模式, "文件": sorted(写), "文件数": len(写),
               "Astro版本": Astro锁版本, "字节": 总})

def _页数组件(节点):
    if isinstance(节点, list):
        return sum(_页数组件(n) for n in 节点)
    if not isinstance(节点, dict):
        return 0
    return 1 + _页数组件(节点.get("子") or [])

# ---------------- 注册表 ----------------
方法表 = {
    ("表", "导出csv"): 表_导出csv,
    ("表", "导出xlsx"): 表_导出xlsx,
    ("表", "导出markdown"): 表_导出markdown,
    ("表", "导入csv"): 表_导入csv,
    ("表", "导入xlsx"): 表_导入xlsx,
    ("文档", "导出docx"): 文档_导出docx,
    ("文档", "导出pdf"): 文档_导出pdf,
    ("页面", "导出html"): 页面_导出html,
    ("页面", "导出astro"): 页面_导出astro,
    ("页面", "导出astro站"): 页面_导出astro站,
    ("桥", "版本"): 桥_版本,
}


def 处理(请求):
    if not isinstance(请求, dict):
        return err("B002", "报文非法：请求必须是 JSON 对象")
    if str(请求.get("版本") or "") != 协议版本:
        return err("B002", "报文非法：版本必须是 %s" % 协议版本)
    模块 = str(请求.get("模块") or "")
    方法 = str(请求.get("方法") or "")
    参数 = 请求.get("参数")
    if 参数 is None:
        参数 = {}
    if not isinstance(参数, dict):
        return err("B004", "参数校验失败：参数必须是 JSON 对象")
    fn = 方法表.get((模块, 方法))
    if fn is None:
        return err("B001", "后端不存在：%s.%s" % (模块, 方法))
    try:
        return fn(参数)
    except Exception as ex:  # 后端内部异常一律转成响应，不允许把栈打到 stdout
        sys.stderr.write(traceback.format_exc())
        return err("B005", "写盘失败：后端异常（%s）" % ex)


def main():
    # 一律二进制按行读写，避免 Windows 文本模式把 \r\n 或 \x1a 当结束符
    inp = sys.stdin.buffer
    out = sys.stdout.buffer
    for raw in inp:
        line = raw.strip()
        if not line:
            continue
        try:
            # 用 utf-8-sig：上游偶尔带 BOM（PowerShell 管道、记事本另存），不该因此判报文非法
            请求 = json.loads(line.decode("utf-8-sig"))
        except ValueError as ex:
            响应 = err("B002", "报文非法：%s" % ex)
        else:
            响应 = 处理(请求)
        out.write((json.dumps(响应, ensure_ascii=False) + "\n").encode("utf-8"))
        out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
