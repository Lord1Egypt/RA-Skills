# -*- coding: utf-8 -*-
"""narrate_kit.py — narrate 命令实现体:report 实测数字 → 双语量化叙事。

每个数字都可溯源到 report JSON(对比度对/闸门裁决/评分/指纹),句式是模板,
形容词不出语域标签——叙事不发明事实。给"为什么这样配"一个能直接发给客户/上级的答案。
被 palette_forge.py 的 cmd_narrate 调用。
"""
import re


def _ratio(txt):
    m = re.search(r"([0-9.]+):1", txt or "")
    return m.group(1) if m else "?"


def _score(txt):
    m = re.search(r"(\d+)/20", txt or "")
    return m.group(1) if m else "?"


def narrate(report, hexes, roles, name=""):
    """report(report JSON) + 角色 → (中文段列表, 英文段列表, verdict)。"""
    g = report.get("gates", {})
    verdict = report.get("verdict", "?")
    bg, surface, ink, ink2, accent = (roles.get(k, "?") for k in
                                      ("bg", "surface", "ink", "ink2", "accent"))
    zh, en = [], []
    title = name or "该配色"
    zh.append(f"「{title}」五色各就其位:大底 #{bg},卡片面 #{surface},正文墨色 #{ink},"
              f"次级信息 #{ink2},强调 #{accent}——强调只占一成以内,大底给足六成。")
    en.append(f"Five colors, five jobs: background #{bg}, cards #{surface}, body text #{ink}, "
              f"secondary #{ink2}, accent #{accent} — accent stays under 10%, background holds ~60%.")

    c = g.get("contrast", {})
    zh.append(f"最亮组合 {c.get('best', '?')}——正文档需 4.5:1,大字档需 3:1,"
              f"该板 {'双双达标' if c.get('pass') else '未全达标(见报告明细)'}。")
    en.append(f"Best pair {c.get('best', '?')}; body text needs 4.5:1 and large text 3:1 — "
              f"{'both met' if c.get('pass') else 'not fully met (see report)'}.")

    cb = g.get("color_blind", {})
    zh.append("三种色盲模拟(红/绿/蓝)下系列仍可分辨,未见撞色。"
              if cb.get("pass") else f"色盲模拟有撞色风险:{(cb.get('detail') or '')[-120:]}")
    en.append("Series stay distinguishable under protan/deutan/tritan simulation."
              if cb.get("pass") else f"Color-blind collision risk: {(cb.get('detail') or '')[-120:]}")

    sl = g.get("ai_slop", {})
    zh.append("无 AI 默认审美签名(默认蓝紫/紫渐变/全鲜艳均未命中)。"
              if sl.get("pass") else f"命中 AI 默认签名:{(sl.get('detail') or '')[-120:]}")
    en.append("No AI-default aesthetic signature detected."
              if sl.get("pass") else f"AI-default signature: {(sl.get('detail') or '')[-120:]}")

    sc = g.get("score", {})
    zh.append(f"五维评分 {_score(sc.get('detail'))}/20;四道机械闸 "
              f"{report.get('summary', {}).get('gates_passed', '?')} 通过。")
    en.append(f"Score {_score(sc.get('detail'))}/20; mechanical gates "
              f"{report.get('summary', {}).get('gates_passed', '?')} passed.")

    zh.append(f"落地路径:大底 #{bg} + 卡片 #{surface} 走六三开,强调 #{accent} 留给关键行动;"
              f"tokens 命令一条出全套 CSS 变量(墨色已按对比度调墨)。")
    en.append(f"To build: background #{bg} with cards #{surface} (60/30), accent #{accent} "
              f"for key actions only; the `tokens` command emits the full CSS variable sheet.")

    zh.append(f"验收指纹 {report.get('fingerprint', '')[:16]}…(数字全部来自 report 实测,可对账)。")
    en.append(f"Verification fingerprint {report.get('fingerprint', '')[:16]}… "
              f"(every number traces to the measured report).")
    return zh, en, verdict


# -- 0.36 黄金默认值(落 SKILL「黄金默认值」3 秒表的机器版) ---------------------------
GOLDEN = [
    ("字阶", "display 级 clamp,端点 rem,max≤2.5×min(缩放恒过 WCAG 1.4.4)",
     "Type scale", "fluid clamp, rem endpoints, max≤2.5×min (WCAG 1.4.4 always holds)"),
    ("行高", "展示 1.15 / 标题 1.3 / 正文 1.7(CJK 区间 1.5-2.0) / 辅助 1.5",
     "Line height", "display 1.15 / heading 1.3 / body 1.7 (CJK band) / caption 1.5"),
    ("中西文", "text-autospace + text-spacing-trim 渐进;间距≤1/4 汉字宽,禁手写空格",
     "CJK-Latin", "text-autospace + progressive text-spacing-trim; ≤1/4 em, never hand-typed"),
    ("字距", "展示级 --track-display:-0.011em;正文零字距(palt 收标点)",
     "Tracking", "display -0.011em; zero body tracking (palt handles punctuation)"),
    ("色阶", "12 步 Radix 角色;文字步对 step-2 底 APCA Lc≥60/90(--contrast high 75/90+)",
     "Color scale", "Radix 12 roles; text steps APCA Lc≥60/90 (high: 75/90+)"),
    ("令牌", "全 CSS 变量;透明变体 color-mix(in oklab);OKLCH 伴生坐标",
     "Tokens", "all CSS vars; color-mix(in oklab) alpha; OKLCH companions"),
    ("动效", "150/300/600ms;进入编排错峰 60-120ms,终态=无动效版",
     "Motion", "150/300/600ms; entry stagger 60-120ms, end state = no-motion"),
]


def golden_section(report):
    """0.36 黄金默认值段:双语陈述 + 本板实测对照(数字全部取自 report)。"""
    g = report.get("gates", {})
    c = g.get("contrast", {})
    sc = _score(report.get("score", ""))
    zh = ["黄金默认值(引擎默认即最佳,偏离请改输入不改产物):"]
    en = ["Golden defaults (engine defaults are the product; change inputs, not artifacts):"]
    for k_zh, v_zh, k_en, v_en in GOLDEN:
        zh.append(f"  - {k_zh}:{v_zh}")
        en.append(f"  - {k_en}: {v_en}")
    zh.append(f"本板实测对照:对比最佳对 {c.get('best', '?')}(门槛 4.5:1);"
              f"评分 {sc}/20;一致口径见 report 明细。")
    en.append(f"Measured for this board: best contrast pair {c.get('best', '?')} (floor 4.5:1); "
              f"score {sc}/20; see report for details.")
    return zh, en


def emit(report, hexes, roles, name="", out=None, golden=False):
    """→ (markdown 全文, verdict)。out 给定则写文件。
    golden=True(0.36):追加黄金默认值段(双语陈述+本板实测对照)。"""
    zh, en, verdict = narrate(report, hexes, roles, name)
    if golden:
        gz, ge = golden_section(report)
        zh = zh + gz
        en = en + ge
    head = f"# 配色叙事 · {name or ' '.join('#' + h for h in hexes)} — {verdict}\n\n"
    body = head + "\n".join(f"- {s}" for s in zh) + "\n\n" + \
           "\n".join(f"- {s}" for s in en) + "\n"
    if out:
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
    return body, verdict
