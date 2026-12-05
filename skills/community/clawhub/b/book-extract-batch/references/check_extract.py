#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_extract.py — 书籍萃取 v3「元层基座版·完整版」自动质检

用法：
    python3 check_extract.py <md文件或目录> [<md文件或目录> ...]

对每个 md 校验：
  A. 三字段头（萃取定位/元层归类/未来可落，且未来可落双写「方法论体系+应用方向」，内部旧口径兼容）
  B. 顺序：三字段头 → H1(含日期) → 档案卡(作者/英文原版/中文版/全书结构) → 〇
  C. 13 段齐全（〇 + 一~十一 + 附录）
  D. 要素下限：单元>=6 且每单元五要素齐全；模型>=2；金句>=6(带出处)；
     反常识>=4；时限行动>=4 档(带完成标志)；表格有实表头
  E. 格式红线：无 | | | 空表头 / 无裸 - / 无 ===== / 无类XML / 无过程信息
  F. 体量：>=13KB（约 3,800 中文字）

退出码：0 = 全部 PASS；1 = 存在 FAIL
"""
import os
import re
import sys

MIN_BYTES = 13 * 1024
MIN_CJK = 3800  # 与 13KB 同水平（约 3.9 字节/中文字）

DOMAINS = ["认知", "判断", "决策", "学习", "系统思维", "品牌咨询业务"]

# 13 段（用宽松匹配，容忍 “〇、” / “〇 ” / 带副标题）
SECTIONS = [
    ("〇 元认知导语", r"^#{1,3}\s*〇[、\s]*元认知导语"),
    ("一 定位扫描", r"^#{1,3}\s*一[、\s]*定位扫描"),
    ("二 萃取目标", r"^#{1,3}\s*二[、\s]*萃取目标"),
    ("三 核心单元", r"^#{1,3}\s*三[、\s]*核心(知识)?单元"),
    ("四 深度剖析", r"^#{1,3}\s*四[、\s]*深度(逻辑)?剖析"),
    ("五 模型化", r"^#{1,3}\s*五[、\s]*(结构化与)?模型化"),
    ("六 场景迁移", r"^#{1,3}\s*六[、\s]*场景(化应用)?迁移"),
    ("七 行动转化", r"^#{1,3}\s*七[、\s]*(内化与)?行动转化"),
    ("八 反常识", r"^#{1,3}\s*八[、\s]*\S*反常识"),
    ("九 金句", r"^#{1,3}\s*九[、\s]*金句"),
    ("十 延伸", r"^#{1,3}\s*十[、\s]*(成长资源)?延伸"),
    ("十一 终极凝结", r"^#{1,3}\s*十一[、\s]*终极凝结"),
    ("附录", r"^#{1,3}\s*附录"),
]

# 单元五要素
UNIT_FIELDS = {
    "核心内容": r"(核心内容|机制陈述)",
    "书籍依据": r"(书籍依据|原文依据|原著依据)",
    "认知卡点": r"(认知卡点|元能力|如何增强)",
    "场景应用": r"(场景应用|应用场景)",
    "误区": r"(误区|常见误读|误读)",
}

PROCESS_WORDS = [
    "本批", "进行中", "萃取进度", "本对话", "✅", "待补", "本次回复",
    "已完成以上", "以上为", "以上是",
]


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def check_file(path: str):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    raw = text.encode("utf-8")
    lines = text.splitlines()
    issues = []      # 硬性 FAIL
    warns = []       # 提示

    def fail(msg):
        issues.append(msg)

    def warn(msg):
        warns.append(msg)

    # ---------- A. 三字段头 ----------
    head = "\n".join(lines[:12])
    if "第二大脑·元认知资产" not in head:
        fail("A1 文首缺「萃取定位：第二大脑·元认知资产…」")
    if not re.search(r"当前阶段[：:]\s*基础蒸馏", head):
        fail("A2 文首缺「当前阶段：基础蒸馏·储备待应用」")
    if not re.search(r"^元层归类[：:]", head, re.M):
        fail("A3 文首缺「元层归类」字段")
    else:
        m = re.search(r"^元层归类[：:]\s*(.+)$", head, re.M)
        if m and not any(d in m.group(1) for d in DOMAINS):
            fail("A4 元层归类未取用问题域清单（认知/判断/决策/学习/系统思维/品牌咨询业务）")
    if not re.search(r"^未来可落", head, re.M):
        fail("A5 文首缺「未来可落（待应用）」字段")
    else:
        fr = re.search(r"^未来可落[^\n]*", head, re.M).group(0)
        # 双口径兼容（2026-12-02）：内部卡=区别品牌方法论四环节+品牌咨询业务；对外通用卡=业务方法论体系+应用方向
        if not ("区别品牌方法论四环节" in fr or "业务方法论体系" in fr):
            fail("A6 未来可落未写方法论体系方向（内部=区别品牌方法论四环节 / 通用=业务方法论体系）")
        if not ("品牌咨询业务" in fr or "应用方向" in fr):
            fail("A7 未来可落未写应用方向（内部=品牌咨询业务 / 通用=应用方向）")

    # ---------- B. 顺序 + 档案卡 ----------
    h1_idx = next((i for i, l in enumerate(lines) if re.match(r"^#\s+榨干一本书", l)), None)
    if h1_idx is None:
        fail("B1 缺 H1 标题「# 榨干一本书：《书名》」")
    else:
        if not re.search(r"\d{4}-\d{2}-\d{2}", lines[h1_idx]):
            warn("B2 H1 未带日期戳（建议 ｜ YYYY-MM-DD）")
        if h1_idx > 6:
            warn(f"B3 H1 出现在第 {h1_idx + 1} 行，建议紧跟三字段头（前 5 行内）")
        block = "\n".join(lines[h1_idx: h1_idx + 12])
        for name, pat in [("作者", r"^作者[：:]"), ("英文原版", r"^(英文原版|原版|原书名)[：:]"),
                          ("中文版", r"^(中文版|中译版|译本)[：:]"), ("全书结构", r"^全书结构[：:]")]:
            if not re.search(pat, block, re.M):
                fail(f"B4 档案卡缺「{name}」字段")
    if not re.search(r"^#{1,3}\s*〇", text, re.M):
        fail("B5 缺「〇 元认知导语」段")

    # ---------- C. 13 段 ----------
    missing = [name for name, pat in SECTIONS if not re.search(pat, text, re.M)]
    if missing:
        fail("C1 缺段：" + "、".join(missing))

    # ---------- D. 要素下限 ----------
    # D1 单元五要素
    unit_blocks = re.split(r"^#{3,4}\s*单元\s*\d+", text, flags=re.M)[1:]
    if len(unit_blocks) < 6:
        fail(f"D1 核心单元仅 {len(unit_blocks)} 个（v3 要求 >=6）")
    for i, blk in enumerate(unit_blocks, 1):
        for fname, pat in UNIT_FIELDS.items():
            if not re.search(pat, blk):
                fail(f"D2 单元{i} 缺要素「{fname}」")
    if unit_blocks and not any(re.search(r"第\s*[0-9一二三四五六七八九十百千]+\s*[章章节]|引言|导言", b) for b in unit_blocks):
        warn("D3 单元内未见章节号定位（书籍依据建议带章节）")

    # D4 模型数
    models = len(re.findall(r"^#{3,4}\s*模型\s*\d", text, re.M))
    if models < 2:
        fail(f"D4 模型仅 {models} 个（v3 要求 >=2）")

    # D5 金句 + 出处
    jinju = re.search(r"^#{1,3}\s*九[、\s]*金句(.*?)(?=^#{1,3}\s*十[、\s])", text, re.S | re.M)
    if jinju:
        seg = jinju.group(1)
        quotes = re.findall(r"[“\"「][^”\"」]{6,}[”\"」]", seg)
        if len(quotes) < 6:
            fail(f"D5 金句仅 {len(quotes)} 条（v3 要求 >=6）")
        src_marks = seg.count("——") + seg.count("—")
        if src_marks < max(3, len(quotes) // 2):
            fail("D6 金句缺少来源/出处标注（建议每条带「——出处 / 场景 / 口号」）")

    # D7 反常识 >=4
    fans = re.search(r"^#{1,3}\s*八[、\s]*辨识?关键?反常识(.*?)(?=^#{1,3}\s*九[、\s])", text, re.S | re.M)
    if fans:
        seg = fans.group(1)
        n = len(re.findall(r"^\s*\d+[\.、)]", seg, re.M)) or len(re.findall(r"尝试[：:]", seg))
        if n < 4:
            fail(f"D7 反常识仅 {n} 条（v3 要求 >=4）")

    # D8 时限行动 >=4 档 + 完成标志
    acts = re.search(r"^#{1,3}\s*七[、\s]*(内化与)?行动转化(.*?)(?=^#{1,3}\s*八[、\s])", text, re.S | re.M)
    if acts:
        seg = acts.group(2)
        slots = re.findall(r"[【\[]\s*\d+\s*(?:小时|天|周|个月)", seg)
        if len(slots) < 4:
            fail(f"D8 时限行动仅 {len(slots)} 档（v3 要求 >=4：24小时/3天/7天/30天）")
        if "完成标志" not in seg:
            fail("D9 时限行动缺「完成标志」")
        if "费曼" not in seg:
            warn("D10 行动转化未见「费曼输出」")

    # D11 表格须有实表头
    for i, l in enumerate(lines, 1):
        if re.match(r"^\|[\s|]*\|$", l.strip()):
            fail(f"D11 第 {i} 行为空表头（| | |），markdown 表格会渲染破损")

    # ---------- E. 格式红线 ----------
    if re.search(r"={4,}", text):
        fail("E1 含长串等号（=====）——历史事故标记，禁止")
    if re.search(r"<[A-Z][A-Z_]{2,}>", text):
        fail("E2 含类 XML 标记（如 <TAG>），禁止")
    for i, l in enumerate(lines, 1):
        if re.match(r"^-\s*$", l) or re.match(r"^\*\s*$", l):
            fail(f"E3 第 {i} 行为裸 bullet（孤立 - ），渲染为空列表项")
    for w in PROCESS_WORDS:
        if w in text:
            fail(f"E4 含会话过程信息「{w}」（批次进度/对话痕迹不得写入长期资产）")
    # 主定位不得展开四环节
    if re.search(r"四环节[·\s]*[（(]?(定位|策略|识别设计|营销传播)?[)）]?[：:]\s*\S{20,}", text):
        warn("E5 疑把「四环节」当主定位展开（应仅在未来可落提示）")

    # ---------- F. 体量 ----------
    nb = len(raw)
    nc = cjk_count(text)
    if nb < MIN_BYTES and nc < MIN_CJK:
        fail(f"F1 体量不足：{nb} 字节 / 中文字符 {nc}（v3 下限 13KB ≈ 3,800 中文字）")

    return {
        "path": path,
        "bytes": nb,
        "cjk": nc,
        "units": len(unit_blocks),
        "models": models,
        "issues": issues,
        "warns": warns,
    }


def collect(targets):
    files = []
    for t in targets:
        if os.path.isdir(t):
            for root, _, names in os.walk(t):
                for n in sorted(names):
                    # 目录扫描默认只收萃取稿，避免误扫总目录/模板/清单
                    if n.startswith("榨干一本书") and n.endswith(".md"):
                        files.append(os.path.join(root, n))
        elif t.endswith(".md"):
            files.append(t)
    return files


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        # 无参数/求助：打印用法并优雅退出（沙箱与首次运行友好，2026-12-02）
        print(__doc__)
        print("示例：python3 check_extract.py 榨干一本书：真需求.md")
        return 0
    files = collect(args)
    if not files:
        print("未找到 .md 文件")
        return 1

    all_pass = True
    for p in files:
        if not os.path.isfile(p):
            print(f"⚠ 跳过（文件不存在）：{p}")
            continue
        r = check_file(p)
        ok = not r["issues"]
        all_pass &= ok
        print("=" * 72)
        print(f"{'✅ PASS' if ok else '❌ FAIL'}  {os.path.basename(p)}")
        print(f"  体量 {r['bytes']}B / 中文 {r['cjk']} 字 · 单元 {r['units']} 个 · 模型 {r['models']} 个")
        for m in r["issues"]:
            print(f"  ✗ {m}")
        for m in r["warns"]:
            print(f"  ⚠ {m}")
    print("=" * 72)
    print(f"共 {len(files)} 个文件，{'全部 PASS' if all_pass else '存在 FAIL，请返工'}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
