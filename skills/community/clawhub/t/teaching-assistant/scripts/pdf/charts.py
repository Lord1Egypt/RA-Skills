# -*- coding: utf-8 -*-
"""步骤 4：简洁版图表 —— ①上次学情指标卡 ②知识模块掌握度横向条形图（薄弱红色）"""
import os

from common import load, pick_last_work, setup_font

C_RED, C_GREEN, C_BLUE, C_ORANGE = "#d64545", "#3aa76d", "#4a72b8", "#e08a2e"
RED_DARK, BLUE_DARK = "#b53030", "#2E5A9C"


def _kpi(outdir, D, A):
    """四张指标卡：上次作业提交率/未交人数、上次签到率/未签人数。"""
    import numpy as np  # noqa: F401  (保持与 matplotlib 一同加载)
    plt, _ = setup_font()
    S = A["summary"]
    lw = pick_last_work(D["works"]) or {}
    sub, total = lw.get("workSubmit", 0), max(lw.get("totalPublish", 1), 1)
    rate = sub / total * 100
    unsub = max(total - sub, 0)
    absent = S.get("last_absent") or []
    nsigned = S.get("nsigned", 0)

    cards = [
        ("上次作业提交率", f"{rate:.1f}%", f"{sub}/{total} 人已交", C_BLUE),
        ("上次未交作业", f"{unsub} 人", "待限期补交" if unsub else "全员已交", C_RED),
        ("上次签到率", f"{S.get('last_sign_rate', 0):.1f}%",
         f"{nsigned}/{nsigned + S.get('nnot', 0)} 人已到", C_GREEN),
        ("上次未签到", f"{len(absent)} 人", "、".join(absent) or "无", C_ORANGE),
    ]
    fig, ax = plt.subplots(figsize=(10, 1.7))
    ax.set_xlim(0, 4)
    ax.set_ylim(0, 1)
    ax.axis("off")
    for i, (title, big, sub_txt, color) in enumerate(cards):
        x = i + 0.04
        ax.add_patch(plt.Rectangle((x, 0.08), 0.92, 0.84, facecolor="#F7F9FC",
                                   edgecolor=color, linewidth=2.2, zorder=1))
        ax.text(x + 0.46, 0.78, title, ha="center", va="center", fontsize=12, color="#555", zorder=2)
        ax.text(x + 0.46, 0.46, big, ha="center", va="center", fontsize=26,
                fontweight="bold", color=color, zorder=2)
        ax.text(x + 0.46, 0.18, sub_txt, ha="center", va="center", fontsize=9.5,
                color="#777", zorder=2)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.05)
    p = os.path.join(outdir, "charts", "brief_kpi.png")
    fig.savefig(p, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


def _modules(outdir, K):
    """知识模块掌握度条形图：低于薄弱线的模块标红，一眼看出补讲优先序。"""
    plt, _ = setup_font()
    mods = sorted(K["modules"], key=lambda m: m["avg"])
    names = [m["name"] for m in mods]
    scores = [m["avg"] for m in mods]
    colors = [C_RED if m["weak"] else "#B9C8DE" for m in mods]
    line = float(K.get("weak_line") or 82)
    height = max(2.9, 0.34 * len(mods) + 0.95)

    fig, ax = plt.subplots(figsize=(10, height))
    y = range(len(mods))
    bars = ax.barh(list(y), scores, color=colors, height=0.62, zorder=3)
    ax.set_yticks(list(y))
    ax.set_yticklabels(names, fontsize=10.5)
    lo = max(0, min(scores) - 8) if scores else 60
    ax.set_xlim(lo, 100)
    ax.set_ylim(-1.05, len(mods) - 0.4)
    ax.axvline(line, color=C_RED, linestyle="--", linewidth=1.2, zorder=2)
    ax.text(line + 0.4, -0.82, f"薄弱线 {line:.0f}", fontsize=9, color=RED_DARK)
    for bar, sc, m in zip(bars, scores, mods):
        ax.text(sc + 0.6, bar.get_y() + bar.get_height() / 2, f"{sc:.1f}",
                va="center", fontsize=10.5, fontweight="bold",
                color=RED_DARK if m["weak"] else "#445577")
        if m["weak"]:
            ax.text(lo + 0.8, bar.get_y() + bar.get_height() / 2, "薄弱",
                    va="center", fontsize=9, color="white", fontweight="bold")
    ax.set_xlabel("作业均分（反映该知识模块掌握度）", fontsize=10)
    ax.set_title("各知识模块掌握度（红色 = 共性薄弱知识点）", fontsize=13.5,
                 fontweight="bold", pad=10)
    ax.grid(axis="x", alpha=0.25, zorder=0)
    fig.subplots_adjust(left=0.30, right=0.97, top=0.90, bottom=0.13)
    p = os.path.join(outdir, "charts", "brief_modules.png")
    fig.savefig(p, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


def run(course, clazz, outdir, **kw):
    D = load(os.path.join(outdir, "fulldata.json"))
    A = load(os.path.join(outdir, "analysis.json"))
    K = load(os.path.join(outdir, "knowledge.json"))
    p1 = _kpi(outdir, D, A)
    p2 = _modules(outdir, K)
    print("[charts] %s / %s" % (os.path.basename(p1), os.path.basename(p2)))
    return [p1, p2]
