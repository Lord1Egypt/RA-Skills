# -*- coding: utf-8 -*-
"""知识体系图谱 .xmind 生成引擎（复刻生物图绿色系体例）。

数据契约（数据文件放在一个目录里，如工作目录）：
  必须定义:
    MODULES = [m1, m2, ...]                # 按教学顺序排列的教材模块
      每个 module = {
        "title": "必修第一册（…）",          # 模块名，括号内可附章主题速览
        "chaps": [
          {"title": "第1章 …",
           "secs": [{"title": "1.1 …",
                     "kps": [{"t": 知识点标题, "l": 层级标签, "n": 四要素备注}, ...]}]}]
      }
    层级标签 l ∈ {"了解","理解","掌握","综合运用"}
    备注 n 为字符串，四段式：是什么：…\\n为什么：…\\n常见考法：…\\n怎么解：…

  可选定义:
    MAP_TITLE   = "XX学科（高考）知识体系"    # Sheet1 根标题（默认"高中学科（高考）知识体系"）
    ROOT_NOTE   = "…"                        # 根节点备注（体系说明）
    INTRO_NOTE  = {"键": "四要素备注", ...}   # 使用说明节点
    EXTRA_TOPICS= [{"t","l","n","children":[{"t","l","n"},...]}, ...]  # Sheet2 追加专题
    EXTRA_KPS   = {"S级": [ {...}, ... ], ...}  # Sheet3 各优先级组追加考点

用法:
    python gen_xmind.py --data-dir <数据文件所在目录> --out <输出.xmind> [--module map_data]

    --module: 数据模块名（该目录下的 .py 文件名，默认 map_data；
              也可多个，用逗号分隔，后面的覆盖前面的同名定义）
"""
import json, zipfile, uuid, os, sys, argparse, importlib

# —— 样式常量（绿色系，与参照生物图一致） ——
C_ROOT   = {"svg:fill": "#0E6B3A", "fo:color": "#FFFFFF", "border-line-color": "#1F9D55"}
C_MODULE = {"svg:fill": "#1F9D55", "fo:color": "#FFFFFF", "border-line-color": "#1F9D55"}
C_CHAP   = {"svg:fill": "#E8F5EE", "fo:color": "#0E6B3A", "border-line-color": "#1F9D55"}
C_SEC    = {"svg:fill": "#F5FAF7", "fo:color": "#1F9D55", "border-line-color": "#1F9D55"}
LABEL_STYLE = {
    "了解":     {"svg:fill": "#E3F2FD", "fo:color": "#1565C0", "border-line-color": "#1F9D55"},
    "理解":     {"svg:fill": "#E8F5EE", "fo:color": "#0E6B3A", "border-line-color": "#1F9D55"},
    "掌握":     {"svg:fill": "#FFF3E0", "fo:color": "#E65100", "border-line-color": "#1F9D55"},
    "综合运用": {"svg:fill": "#FDECEA", "fo:color": "#C62828", "border-line-color": "#1F9D55"},
}
DEFAULT_ROOT_NOTE = ("体系说明：本图依据教材原文逐册核对编制，覆盖列出的全部册次。\n"
    "章、节标题均取自教材目录，按『教材模块 → 章 → 节 → 知识点』四级展开；"
    "每个知识点按『是什么／为什么／常见考法／怎么解』四要素描述（见该节点备注），"
    "并以标签标注考试要求层级：了解／理解／掌握／综合运用。\n"
    "颜色约定：深绿=模块，浅绿=章，浅灰绿=节；知识点按层级配色——蓝=了解、绿=理解、橙=掌握、红=综合运用。")
DEFAULT_INTRO = {
    "教材依据（已逐册核对）":
        "是什么：本图所依据的教材版本与册次（在数据文件中写明）。章、节标题取自教材目录。\n"
        "为什么：高考命题以教材与课程标准为依据，概念表述与实验规范应以教材为准。\n"
        "常见考法：不直接命题，但概念表述与化学用语必须按教材写法作答。\n"
        "怎么解：复习时以教材目录为骨架、本图为索引；凡本图与教材不一致处，一律以教材为准。",
    "考试依据":
        "是什么：课程标准规定的必修与选择性必修内容，以及高考评价体系。\n"
        "为什么：课标与评价体系决定命题范围与能力要求。\n"
        "常见考法：不直接命题，但决定各模块复习优先级。\n"
        "怎么解：按S级优先投入，A级保稳，B、C级查漏。",
    "标注与读法说明":
        "是什么：四级考试要求层级（了解／理解／掌握／综合运用）；知识点四要素为『是什么／为什么／常见考法／怎么解』。\n"
        "为什么：统一标注便于检索与取舍。\n"
        "常见考法：不直接命题。\n"
        "怎么解：一轮复习展开全部四要素；二轮只看『常见考法+怎么解』；考前只扫红橙节点。",
}

_ids = set()
def nid():
    while True:
        s = uuid.uuid4().hex[:16]
        if s not in _ids:
            _ids.add(s)
            return s

def topic(title, style=None, label=None, note=None, children=None):
    t = {"id": nid(), "class": "topic", "title": title}
    if style:
        t["style"] = {"id": "style_" + nid()[:6], "properties": dict(style)}
    if label:
        t["labels"] = [label]
    if note:
        t["notes"] = {"plain": {"content": note}}
    if children:
        t["children"] = {"attached": children}
    return t

def kp_node(kp):
    return topic(kp["t"], style=LABEL_STYLE[kp["l"]], label=kp["l"], note=kp["n"])

def module_node(m):
    chaps = []
    for ch in m["chaps"]:
        secs = [topic(s["title"], style=C_SEC, children=[kp_node(k) for k in s["kps"]])
                for s in ch["secs"]]
        chaps.append(topic(ch["title"], style=C_CHAP, children=secs))
    return topic(m["title"], style=C_MODULE, children=chaps)

def intro_node(intro_note):
    kids = [topic("本图的依据来源", style=C_SEC,
                  children=[topic(k, style=LABEL_STYLE["了解"], label="了解", note=v)
                            for k, v in intro_note.items()])]
    return topic("使用说明与依据", style=C_CHAP, children=kids)

def s2_node(d):
    return topic(d["t"], style=LABEL_STYLE[d["l"]], label=d["l"], note=d["n"],
                 children=[topic(c["t"], style=LABEL_STYLE[c["l"]], label=c["l"], note=c["n"])
                           for c in d.get("children", [])])

def s3_node(d):
    return topic(d["t"], style=LABEL_STYLE[d["l"]], label=d["l"], note=d["n"],
                 children=[topic(c["t"], style=LABEL_STYLE[c["l"]], label=c["l"], note=c["n"])
                           for c in d.get("children", [])])

def load_data(data_dir, module_names):
    ns = {}
    for name in module_names:
        sys.path.insert(0, data_dir)
        mod = importlib.import_module(name)
        for k, v in vars(mod).items():
            if not k.startswith("_"):
                ns[k] = v
    return ns

def build(ns):
    modules = ns["MODULES"]
    map_title = ns.get("MAP_TITLE", "高中学科（高考）知识体系")
    root_note = ns.get("ROOT_NOTE", DEFAULT_ROOT_NOTE)
    intro = ns.get("INTRO_NOTE", DEFAULT_INTRO)
    # Sheet3 默认结构（可被数据文件的 SHEET3_BASE 覆盖）
    base3 = ns.get("SHEET3_BASE", [
        {"t": "S级 必考核心（一轮必须吃透）", "l": "综合运用",
         "n": "是什么：占分最高、重现率最高的核心板块。\n为什么：决定及格线与高分下限。\n常见考法：大题与实验综合。\n怎么解：一轮吃透四要素，二轮限时训练。"},
        {"t": "A级 重点保稳（高频中档）", "l": "掌握",
         "n": "是什么：高频但难度中档的板块。\n为什么：稳住基本盘。\n常见考法：选择与填空。\n怎么解：套路化训练，确保不失分。"},
        {"t": "B级 巩固提高", "l": "理解",
         "n": "是什么：次高频板块。\n为什么：拉区分度。\n常见考法：中档题。\n怎么解：查漏补缺。"},
        {"t": "C级 了解即可（低频边缘）", "l": "了解",
         "n": "是什么：低频或纯记忆内容。\n为什么：投入产出比低。\n常见考法：偶尔出现在选择题。\n怎么解：考前扫一遍即可。"},
    ])
    # 注入增补考点
    extra_kps = ns.get("EXTRA_KPS", {})
    for d in base3:
        for key, items in extra_kps.items():
            if d["t"].startswith(key.split()[0]):
                d.setdefault("children", []).extend(items)
    base2 = ns.get("SHEET2_BASE", [
        {"t": "专题一 实验与探究", "l": "综合运用",
         "n": "是什么：教材重要实验与探究方法汇总。\n为什么：实验是高考必考板块。\n常见考法：装置选择、现象描述、误差分析。\n怎么解：按『目的—原理—装置—操作—现象—结论』六要素整理每个实验。"},
    ])
    for t in ns.get("EXTRA_TOPICS", []):
        base2.append(t)
    sheets = [
        {"id": "sheet1", "class": "sheet", "title": "① 教材知识体系（模块→章→节→知识点）",
         "rootTopic": topic(map_title, style=C_ROOT, note=root_note,
                            children=[intro_node(intro)] + [module_node(m) for m in modules])},
        {"id": "sheet2", "class": "sheet", "title": "② 专题突破",
         "rootTopic": topic("专题突破", style=C_ROOT, children=[s2_node(d) for d in base2])},
        {"id": "sheet3", "class": "sheet", "title": "③ 高频考点与复习优先级清单",
         "rootTopic": topic("高频考点与复习优先级", style=C_ROOT, children=[s3_node(d) for d in base3])},
    ]
    return sheets

def write_xmind(sheets, out_path):
    metadata = {"creator": {"name": "WorkBuddy", "version": "1.0"}, "dataStructureVersion": "2"}
    manifest = {"file-entries": {"content.json": {}, "metadata.json": {}}}
    meta_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="no"?>'
                '<meta xmlns="http://www.xmind.net/1.0/" xmlns:x="http://www.xmind.net/1.0/Domestic/"/>')
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("content.json", json.dumps(sheets, ensure_ascii=False))
        z.writestr("metadata.json", json.dumps(metadata, ensure_ascii=False))
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))
        z.writestr("META-INF/manifest.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="no"?>'
                   '<manifest xmlns="urn:xmind:mant:3"><file-entry full-path="content.json" media-type="application/json"/>'
                   '<file-entry full-path="metadata.json" media-type="application/json"/></manifest>')
        z.writestr("meta.xml", meta_xml)

def cnt(t):
    n = 1
    for c in (t.get("children", {}) or {}).get("attached", []) or []:
        n += cnt(c)
    return n

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--module", default="map_data", help="数据模块名，逗号分隔多个")
    args = ap.parse_args()
    ns = load_data(args.data_dir, [m.strip() for m in args.module.split(",") if m.strip()])
    sheets = build(ns)
    write_xmind(sheets, args.out)
    for s in sheets:
        print(s["title"], "nodes =", cnt(s["rootTopic"]))
    print("OK ->", args.out)

if __name__ == "__main__":
    main()
