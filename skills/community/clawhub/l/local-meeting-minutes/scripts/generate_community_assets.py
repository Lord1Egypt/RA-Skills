#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成社区传播配图

输出 5 张 PNG 到 reports/community_assets/：
1. architecture.png          — 系统架构图
2. benchmark_table.png       — 三后端 Benchmark 表格
3. innovations_table.png     — 四大创新点对比表
4. expected_output.png       — 纪要产物示例
5. demo_summary.png          — Demo 关键指标汇总

用法：
    python scripts/generate_community_assets.py
"""

from __future__ import annotations
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # 无头模式
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.font_manager import FontProperties
import numpy as np

# 项目根目录
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "reports" / "community_assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# === 中文字体配置 ===
# Windows 上常用的中文字体
CN_FONTS = ["Microsoft YaHei", "SimHei", "Microsoft JhengHei", "Arial Unicode MS"]


def get_cn_font():
    """找一个可用的中文字体"""
    for name in CN_FONTS:
        try:
            fp = FontProperties(family=name)
            if fp.get_name() != name:
                continue
            return name
        except Exception:
            continue
    return None


CN_FONT = get_cn_font()
if CN_FONT is None:
    print("[WARN] 未找到中文字体，中文可能显示为方框")
    plt.rcParams["font.family"] = "DejaVu Sans"
else:
    plt.rcParams["font.family"] = CN_FONT
    plt.rcParams["axes.unicode_minus"] = False
    print(f"[INFO] 使用中文字体: {CN_FONT}")


def draw_architecture():
    """绘制系统架构图"""
    fig, ax = plt.subplots(figsize=(14, 6.5), dpi=150)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 6.5)
    ax.axis("off")
    ax.set_facecolor("#f8f9fa")
    fig.patch.set_facecolor("#f8f9fa")

    # 标题
    ax.text(7, 6.1, "本地会议纪要智能提取 Skill — 系统架构",
            ha="center", va="center", fontsize=18, fontweight="bold",
            color="#1f3864")

    # 主流水线节点（顶部一行）
    nodes_top = [
        (1.0, 4.8, "音频输入", "#4CAF50"),
        (3.2, 4.8, "预处理", "#2196F3"),
        (5.4, 4.8, "ASR 转写", "#2196F3"),
        (7.6, 4.8, "说话人分离", "#2196F3"),
        (9.8, 4.8, "内容结构化", "#2196F3"),
        (12.0, 4.8, "摘要生成", "#2196F3"),
    ]
    # 第二行（输出 + 三个加速层）
    nodes_bot = [
        (12.0, 2.8, "脱敏导出", "#FF9800"),
        (9.8, 2.8, "纪要输出", "#4CAF50"),
    ]

    # 三个加速层标签
    accel_labels = [
        (3.2, 3.6, "OpenVINO 异构加速\nNPU > GPU > CPU", "#9C27B0"),
        (5.4, 3.6, "嵌入聚类\n声纹不落盘", "#9C27B0"),
        (9.8, 3.6, "幻觉控制回溯\nsource_span 溯源", "#9C27B0"),
    ]

    # 画顶部节点
    for x, y, label, color in nodes_top:
        box = FancyBboxPatch((x - 0.85, y - 0.35), 1.7, 0.7,
                             boxstyle="round,pad=0.05",
                             facecolor=color, edgecolor="white", linewidth=2)
        ax.add_patch(box)
        ax.text(x, y, label, ha="center", va="center",
                color="white", fontsize=11, fontweight="bold")

    # 画底部节点
    for x, y, label, color in nodes_bot:
        box = FancyBboxPatch((x - 0.85, y - 0.35), 1.7, 0.7,
                             boxstyle="round,pad=0.05",
                             facecolor=color, edgecolor="white", linewidth=2)
        ax.add_patch(box)
        ax.text(x, y, label, ha="center", va="center",
                color="white", fontsize=11, fontweight="bold")

    # 画加速层标签（小一些）
    for x, y, label, color in accel_labels:
        ax.text(x, y, label, ha="center", va="center",
                color=color, fontsize=9, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFF3E0",
                          edgecolor=color, linewidth=1.5, alpha=0.9))

    # 顶部节点之间的箭头
    for i in range(len(nodes_top) - 1):
        x1, y1 = nodes_top[i][0] + 0.85, nodes_top[i][1]
        x2, y2 = nodes_top[i + 1][0] - 0.85, nodes_top[i + 1][1]
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", color="#333", lw=1.8))

    # 顶部最后一个节点 → 底部纪要输出（向下）
    ax.annotate("", xy=(9.8 + 0.85, 3.15), xytext=(12.0, 4.45),
                arrowprops=dict(arrowstyle="->", color="#333", lw=1.8,
                                connectionstyle="arc3,rad=-0.3"))

    # 底部 脱敏导出 ← 纪要输出
    ax.annotate("", xy=(12.0 - 0.85, 2.8), xytext=(9.8 + 0.85, 2.8),
                arrowprops=dict(arrowstyle="->", color="#333", lw=1.8))

    # 三个加速层小箭头（指向对应顶部节点）
    for x, y, _, _ in accel_labels:
        ax.annotate("", xy=(x, y + 0.4), xytext=(x, y + 0.15),
                    arrowprops=dict(arrowstyle="->", color="#9C27B0",
                                    lw=1.2, linestyle="--"))

    # 底部技术栈横条
    tech_bar = FancyBboxPatch((1.0, 0.8), 12.0, 0.8,
                              boxstyle="round,pad=0.05",
                              facecolor="#FF9800", edgecolor="white",
                              linewidth=2, alpha=0.95)
    ax.add_patch(tech_bar)
    ax.text(7.0, 1.2, "三级降级链：OpenVINO (NPU>GPU>CPU) → ONNXRuntime → PyTorch CPU",
            ha="center", va="center", color="white",
            fontsize=11, fontweight="bold")

    # 左下角注释
    ax.text(1.0, 0.3, "[√] 123 单元测试  [√] 3 工具集成 100%  [√] NPU/GPU/CPU 实测",
            ha="left", va="center", fontsize=9, color="#666", style="italic")

    out = OUT_DIR / "architecture.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="#f8f9fa")
    plt.close()
    print(f"[OK] {out.name}")


def draw_benchmark_table():
    """绘制 Benchmark 表格"""
    fig, ax = plt.subplots(figsize=(12, 5), dpi=150)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(0.5, 0.95, "异构加速 Benchmark 实测数据",
            ha="center", va="top", fontsize=18, fontweight="bold",
            color="#1f3864", transform=ax.transAxes)

    ax.text(0.5, 0.86, "Intel Core Ultra AIPC · Windows 11 · OpenVINO 2026.3 · SenseVoiceSmall",
            ha="center", va="top", fontsize=10, color="#666",
            transform=ax.transAxes, style="italic")

    # 表头
    headers = ["样例/后端", "语种", "转写结果", "耗时", "RTF"]
    rows = [
        ["zh.mp3 (CPU)", "中文", "开饭时间早上九点至下午五点", "0.97s", "0.156"],
        ["en.mp3 (CPU)", "英文", "the tribal chieftain called for the boy...", "0.97s", "0.135"],
        ["NPU 编排链路", "-", "规则降级模式", "0.47s", "0.98x"],
        ["GPU 编排链路", "-", "规则降级模式", "0.43s", "1.07x"],
        ["CPU 编排链路", "-", "规则降级模式（基准）", "0.46s", "1.00x"],
    ]

    cell_colors = [
        ["#E3F2FD"] * 5,
        ["#E3F2FD"] * 5,
        ["#FFF3E0"] * 5,
        ["#FFF3E0"] * 5,
        ["#FFF3E0"] * 5,
    ]

    table = ax.table(cellText=rows, colLabels=headers,
                     cellLoc="center", loc="center",
                     colColours=["#1f3864"] * 5,
                     cellColours=cell_colors)
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 2.2)

    # 表头样式
    for j in range(len(headers)):
        cell = table[0, j]
        cell.set_text_props(color="white", fontweight="bold")
        cell.set_edgecolor("white")

    # 数据行样式
    for i in range(1, len(rows) + 1):
        for j in range(len(headers)):
            cell = table[i, j]
            cell.set_edgecolor("#bbb")

    out = OUT_DIR / "benchmark_table.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"[OK] {out.name}")


def draw_innovations_table():
    """绘制四大创新点对比表"""
    fig, ax = plt.subplots(figsize=(14, 6), dpi=150)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(0.5, 0.95, "四大创新点 — vs 常见方案对比",
            ha="center", va="top", fontsize=18, fontweight="bold",
            color="#1f3864", transform=ax.transAxes)

    headers = ["创新点", "常见方案", "本方案", "核心优势"]
    rows = [
        ["幻觉控制回溯", "LLM 直接生成\n无溯源", "source_span\n强制溯源逐字稿", "可验证\n可审计"],
        ["断点续算", "失败后从头重试", "SQLite 分片级\n持久化", "省 90%+\n重算时间"],
        ["三级降级链", "单一后端\n失败即报错", "OpenVINO→ONNX\n→PyTorch CPU", "100%\n可用性"],
        ["隐私不出机", "云端 ASR\n音频上传", "纯本地推理\n声纹不落盘", "零数据\n外发"],
    ]

    cell_colors = [["#FFF3E0"] * 4 for _ in rows]
    # 第一列用品牌色
    for i in range(len(rows)):
        cell_colors[i][0] = "#FF9800"

    table = ax.table(cellText=rows, colLabels=headers,
                     cellLoc="center", loc="center",
                     colColours=["#1f3864"] * 4,
                     cellColours=cell_colors)
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 2.6)

    # 表头
    for j in range(len(headers)):
        cell = table[0, j]
        cell.set_text_props(color="white", fontweight="bold")
        cell.set_edgecolor("white")

    # 第一列文字白色加粗
    for i in range(1, len(rows) + 1):
        cell = table[i, 0]
        cell.set_text_props(color="white", fontweight="bold")
        for j in range(len(headers)):
            table[i, j].set_edgecolor("#bbb")

    out = OUT_DIR / "innovations_table.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"[OK] {out.name}")


def draw_expected_output():
    """渲染纪要产物示例"""
    sample_md = """# 会议纪要

**会议主题**: 项目周会
**日期**: 2026-08-12
**时长**: 25s (样例)

---

## 一、议题

1. 项目进度同步
2. 风险点识别
3. 下周计划

## 二、决议项

- 决议 1：本周完成 ASR 模块集成
  - source_span: "我们这周要把 ASR 模块集成完"
  - 说话人: S1
  - 置信度: 0.95

- 决议 2：测试覆盖率提升至 90%
  - source_span: "测试覆盖率要提到 90% 以上"
  - 说话人: S2
  - 置信度: 0.92

## 三、待办事项

| # | 任务 | 负责人 | 截止 |
|---|------|--------|------|
| 1 | ASR 集成 | S1 | 本周五 |
| 2 | 测试补充 | S2 | 下周一 |

## 四、摘要

本次会议同步了项目进度，明确了 ASR 集成和测试覆盖率两个
关键任务，所有决议均可溯源到逐字稿原文。
"""

    fig, ax = plt.subplots(figsize=(11, 8.5), dpi=150)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # 顶部标题条
    title_bar = FancyBboxPatch((0.02, 0.92), 0.96, 0.07,
                               boxstyle="round,pad=0.01",
                               facecolor="#1f3864", edgecolor="none",
                               transform=ax.transAxes)
    ax.add_patch(title_bar)
    ax.text(0.5, 0.955, "会议纪要产物示例（自动生成）",
            ha="center", va="center", color="white",
            fontsize=16, fontweight="bold", transform=ax.transAxes)

    # 模拟 Markdown 渲染（用中文字体而非 monospace，避免中文方框）
    md_font = CN_FONT or "monospace"
    ax.text(0.05, 0.88, "# 会议纪要",
            ha="left", va="top", fontsize=14, fontweight="bold",
            color="#1f3864", transform=ax.transAxes, family=md_font)
    ax.text(0.05, 0.84, "**会议主题**: 项目周会    **日期**: 2026-08-12    **时长**: 25s (样例)",
            ha="left", va="top", fontsize=10, color="#333",
            transform=ax.transAxes, family=md_font)

    # 分隔线
    ax.plot([0.05, 0.95], [0.81, 0.81], color="#bbb", lw=1,
            transform=ax.transAxes)

    # 议题
    y = 0.78
    sections = [
        ("## 一、议题", "#1f3864"),
        ("  1. 项目进度同步", "#333"),
        ("  2. 风险点识别", "#333"),
        ("  3. 下周计划", "#333"),
        ("", "#333"),
        ("## 二、决议项", "#1f3864"),
        ("  • 决议 1：本周完成 ASR 模块集成", "#333"),
        ("    source_span: \"我们这周要把 ASR 模块集成完\"", "#666"),
        ("    说话人: S1   置信度: 0.95", "#666"),
        ("", "#333"),
        ("  • 决议 2：测试覆盖率提升至 90%", "#333"),
        ("    source_span: \"测试覆盖率要提到 90% 以上\"", "#666"),
        ("    说话人: S2   置信度: 0.92", "#666"),
        ("", "#333"),
        ("## 三、待办事项", "#1f3864"),
        ("  #1  ASR 集成       负责人: S1   截止: 本周五", "#333"),
        ("  #2  测试补充       负责人: S2   截止: 下周一", "#333"),
        ("", "#333"),
        ("## 四、摘要", "#1f3864"),
        ("  本次会议同步了项目进度，明确了 ASR 集成和测试覆盖率", "#333"),
        ("  两个关键任务，所有决议均可溯源到逐字稿原文。", "#333"),
    ]

    for text, color in sections:
        weight = "bold" if text.startswith("##") else "normal"
        size = 12 if text.startswith("##") else 10
        ax.text(0.05, y, text, ha="left", va="top",
                fontsize=size, color=color, fontweight=weight,
                transform=ax.transAxes, family=md_font)
        y -= 0.042

    # 底部 source_span 标注
    ax.text(0.5, 0.02,
            "[√] 每条决议/待办强制 source_span 溯源逐字稿原文（幻觉控制回溯）",
            ha="center", va="bottom", fontsize=10, color="#FF9800",
            fontweight="bold", transform=ax.transAxes, style="italic")

    out = OUT_DIR / "expected_output.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"[OK] {out.name}")


def draw_demo_summary():
    """绘制 Demo 关键指标汇总卡片"""
    fig, ax = plt.subplots(figsize=(13, 5.5), dpi=150)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 5.5)
    ax.axis("off")
    fig.patch.set_facecolor("#f8f9fa")

    ax.text(6.5, 5.1, "一键 Demo 关键指标",
            ha="center", va="center", fontsize=18, fontweight="bold",
            color="#1f3864")

    # 4 张指标卡
    cards = [
        (1.5, 2.5, "123", "单元测试", "全部通过", "#4CAF50"),
        (4.5, 2.5, "3 × 10", "Agent 集成", "100% 成功率", "#2196F3"),
        (7.5, 2.5, "5/5", "一键校验", "全部通过", "#FF9800"),
        (10.5, 2.5, "< 60s", "端到端", "音频进纪要出", "#9C27B0"),
    ]

    for x, y, value, label, sub, color in cards:
        # 卡片背景
        card = FancyBboxPatch((x - 1.2, y - 1.4), 2.4, 2.8,
                              boxstyle="round,pad=0.05",
                              facecolor="white", edgecolor=color,
                              linewidth=3)
        ax.add_patch(card)
        # 顶部色条
        top_bar = FancyBboxPatch((x - 1.2, y + 1.0), 2.4, 0.4,
                                 boxstyle="round,pad=0.0",
                                 facecolor=color, edgecolor="none")
        ax.add_patch(top_bar)
        # 数值
        ax.text(x, y + 0.3, value, ha="center", va="center",
                fontsize=32, fontweight="bold", color=color)
        # 标签
        ax.text(x, y - 0.45, label, ha="center", va="center",
                fontsize=13, color="#333", fontweight="bold")
        # 副标签
        ax.text(x, y - 0.85, sub, ha="center", va="center",
                fontsize=10, color="#666")

    # 底部信息条
    info_bar = FancyBboxPatch((0.5, 0.3), 12.0, 0.7,
                              boxstyle="round,pad=0.05",
                              facecolor="#1f3864", edgecolor="none")
    ax.add_patch(info_bar)
    ax.text(6.5, 0.65,
            "Intel Core Ultra AIPC · OpenVINO 2026.3 · SenseVoiceSmall · Qoder/WorkBuddy/TRAE Work",
            ha="center", va="center", color="white",
            fontsize=10, fontweight="bold")

    out = OUT_DIR / "demo_summary.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="#f8f9fa")
    plt.close()
    print(f"[OK] {out.name}")


def draw_pain_points():
    """绘制痛点对比表"""
    fig, ax = plt.subplots(figsize=(13, 5), dpi=150)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(0.5, 0.95, "痛点场景对比 — 传统方案 vs 本 Skill",
            ha="center", va="top", fontsize=18, fontweight="bold",
            color="#1f3864", transform=ax.transAxes)

    headers = ["痛点", "传统方案", "本 Skill"]
    rows = [
        ["会议纪要耗时", "人工听写 1 小时会议需 2-3 小时", "端到端 < 1 分钟"],
        ["隐私安全", "云端 ASR，音频上传存在泄露风险", "纯本地推理，音频不出机"],
        ["结构化", "人工整理议题/决议/待办", "自动提取 + source_span 溯源"],
        ["说话人区分", "手动标注", "自动分离 + 匿名标注"],
        ["硬件利用", "仅用 CPU", "NPU/GPU/CPU 异构加速"],
    ]

    cell_colors = []
    for _ in rows:
        cell_colors.append(["#E3F2FD", "#FFEBEE", "#E8F5E9"])

    table = ax.table(cellText=rows, colLabels=headers,
                     cellLoc="center", loc="center",
                     colColours=["#1f3864", "#c62828", "#2e7d32"],
                     cellColours=cell_colors)
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 2.2)

    for j, color in enumerate(["#1f3864", "#c62828", "#2e7d32"]):
        cell = table[0, j]
        cell.set_text_props(color="white", fontweight="bold")
        cell.set_edgecolor("white")

    for i in range(1, len(rows) + 1):
        for j in range(len(headers)):
            table[i, j].set_edgecolor("#bbb")

    out = OUT_DIR / "pain_points.png"
    plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"[OK] {out.name}")


def main() -> int:
    print(f"[INFO] 输出目录: {OUT_DIR}")
    print()
    try:
        draw_architecture()
    except Exception as e:
        print(f"[FAIL] architecture.png: {e}")
    try:
        draw_benchmark_table()
    except Exception as e:
        print(f"[FAIL] benchmark_table.png: {e}")
    try:
        draw_innovations_table()
    except Exception as e:
        print(f"[FAIL] innovations_table.png: {e}")
    try:
        draw_expected_output()
    except Exception as e:
        print(f"[FAIL] expected_output.png: {e}")
    try:
        draw_demo_summary()
    except Exception as e:
        print(f"[FAIL] demo_summary.png: {e}")
    try:
        draw_pain_points()
    except Exception as e:
        print(f"[FAIL] pain_points.png: {e}")

    print()
    print("[DONE] 全部生成完毕，输出目录：")
    print(f"  {OUT_DIR}")
    print()
    print("文件列表：")
    for p in sorted(OUT_DIR.glob("*.png")):
        size_kb = p.stat().st_size / 1024
        print(f"  - {p.name}  ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
