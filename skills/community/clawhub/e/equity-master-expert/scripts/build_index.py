#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""资料索引生成器：读取 manifest.json，按主题规则分类，产出资料总索引 CSV + 检索 database。"""
import json, re, csv
from pathlib import Path

META = Path("/Users/wdj/WorkBuddy/2026-12-13-20-13-24/.equity-build/meta/manifest.json")
OUTDIR = Path("/Users/wdj/.workbuddy/skills/equity-master-expert/assets")
OUTDIR.mkdir(parents=True, exist_ok=True)

# 主题分类规则（按优先级匹配文件名关键词）
TOPIC_RULES = [
    ("T3", "股权节税与税务", ["节税", "税收法规", "财税", "个税", "所得税", "税务总局", "国税函"]),
    ("T2", "股权激励", ["股权激励", "激励", "员工持股", "股份计划", "购股权", "期权计划", "限制性股票", "虚拟股权", "126号令"]),
    ("T5", "控制权与公司治理", ["控制权", "公司治理", "法律实务", "争议解决", "九种模式"]),
    ("T6", "股权估值与投融资实务", ["估值", "尽调", "交易结构", "股权转让", "转让表", "转让情况", "投融资：风险"]),
    ("T7", "私募股权与基金", ["PE", "VC", "私募", "FOF", "LP", "接续基金", "私募股权", "创业投资", "私募股权投资数据分析", "战胜市场"]),
    ("T8", "杠杆收购与资本运作", ["杠杆收购", "LBO", "众筹", "SpaceX", "资本运作"]),
    ("T1", "股权架构与设计", ["架构", "股权分配", "持股平台", "股权金字塔", "股权最重要", "从创业到上市", "人人都是股权架构师", "股权设计"]),
    ("T4", "股权融资", ["融资", "一级市场", "股权融资工具", "创业融资"]),
    ("T9", "市场数据与产业趋势", ["市场", "行业", "产业", "格局", "趋势", "展望", "股权财政", "合肥", "可持续投资", "信息披露", "薪酬", "白皮书", "北格局", "Q3", "Q1", "上半年", "前三季度"]),
]

# 时效状态规则
STALE_RULES = [
    ("部分条款废止", ["101号", "62号", "35号", "2005年35号"]),
    ("现行核心·2027到期", ["2024年第2号", "2024年2号"]),
    ("现行核心", ["41号", "2021年第41号"]),
]


def classify(name: str):
    for tid, tname, kws in TOPIC_RULES:
        for kw in kws:
            if kw.lower() in name.lower():
                return tid, tname
    return "T9", "市场数据与产业趋势"  # 兜底


def stale_status(name: str):
    for status, kws in STALE_RULES:
        for kw in kws:
            if kw in name:
                return status
    return "—"


NOISE = ("研报资讯", "请联系删除", "下载日志", "仅供内部", "股票报告网", "版权所有",
         "客服热线", "电子邮箱", "责任编辑", "出版发行", "书号", "ISBN", "China Machine",
         "当前位置", "目录", "前言", "序", "http", "www.", "微博", "微信")


def core_desc(rec):
    """从预览抽取一句核心描述：跳过水印/版权行，取有信息量的正文句子。"""
    txt = rec.get("preview", "")
    lines = [re.sub(r"\s+", " ", l).strip() for l in txt.split("\n")]
    cands = []
    for l in lines:
        if len(l) < 15 or re.match(r"^[-\d\W_]+$", l):
            continue
        if any(n in l for n in NOISE):
            continue
        # 中文字符占比需过半，排除乱码/纯英文版权
        zh = len(re.findall(r"[\u4e00-\u9fff]", l))
        if zh < len(l) * 0.4:
            continue
        cands.append(l)
    if not cands:
        return "（图像型资料/详见语料全文）"
    desc = max(cands, key=len)  # 取信息量最大的一句
    if len(desc) > 100:
        desc = desc[:100] + "…"
    return desc


def main():
    records = json.loads(META.read_text(encoding="utf-8"))
    valid = [r for r in records if r["status"] == "ok" and r["chars"] > 300
             and not r["source_name"].startswith(".DS_Store")]
    rows = []
    for i, r in enumerate(valid, 1):
        tid, tname = classify(r["source_name"])
        rows.append({
            "编号": f"E{i:03d}",
            "主题ID": tid,
            "主题": tname,
            "文件名": r["source_name"],
            "格式": r["ext"].lstrip(".").upper(),
            "字数": r["chars"],
            "核心内容": core_desc(r),
            "时效状态": stale_status(r["source_name"]),
            "语料文件": r["corpus_file"],
            "源文件路径": r["source_file"],
        })

    out_csv = OUTDIR / "资料总索引.csv"
    with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    db = {"total": len(rows), "topics": {}, "items": rows}
    for r in rows:
        db["topics"].setdefault(r["主题"], []).append(r["编号"])
    (OUTDIR / "index_db.json").write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"索引生成: {len(rows)} 份 -> {out_csv}")
    print("\n=== 主题分布 ===")
    for t, ids in sorted(db["topics"].items()):
        print(f"  {t}: {len(ids)} 份")


if __name__ == "__main__":
    main()
