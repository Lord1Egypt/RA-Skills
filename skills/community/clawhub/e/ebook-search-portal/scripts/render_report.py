#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ebook-search-portal 报告渲染脚本（精简检阅视图 + 中英双语切换）。

从 references/whitelist.yaml 与 references/expert-team.yaml 渲染单文件 HTML 报告。
面向用户「一目了然做决策」裁剪内容：只保留用户决策必需信息，
删除后台探测细节（通道、HTTP 状态、字节数、content_type）与模板套话。

区块顺序：
- 合法渠道表（主表置顶，4 列：渠道 / 分级 / 你能获得 / 许可，带分级筛选）
- 专家技能表（4 列：专家 / 职责 / 覆盖分级 / 拒答红线）
- 待查验渠道表（3 列：渠道 / 原因 / 补齐动作）

中英双语：
- domestic 版默认中文、international 版默认英文，服务端直接渲染目标语言，无首屏闪烁。
- 右上角分段切换器批量替换带 data-i18n 标记的文本节点，只换文本不动 DOM 与事件。
- 渠道名、URL、许可原文、专家姓名等固有数据不随语言切换。

用法:
    python render_report.py --edition domestic   --root <包目录> --out <输出路径>
    python render_report.py --edition international --root <包目录> --out <输出路径>

约束:
- 不臆造端点：渠道表只展示 yaml 中已实测的 URL。
- D 级禁用来源不出现在报告任何区块（仅存在于拦截配置）。
- 不声称「全球公版」；公版类渠道必带地域口径短提示。
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("需要 PyYAML：pip install pyyaml", file=sys.stderr)
    sys.exit(1)

# 层级含义（图例统一展示一次）
TIER_MEANING = {
    "A": ("可直接取全文", "Open full text"),
    "B": ("需逐条读许可", "Check license per item"),
    "C": ("仅元数据+跳转", "Metadata + redirect"),
    "存疑": ("存疑待判别", "Doubtful / judge yourself"),
}

# 公版类渠道：显式名单 + geo_restriction 关键词双重判定，避免误伤
PUBLIC_DOMAIN_IDS = {"gutenberg", "librivox", "wikisource", "hathitrust", "standard_ebooks"}
GEO_KEYWORDS = ("地域限制", "版权期")

# 双语文案字典（zh, en）。服务端按目标语言直出，JS 切换时按 key 批量替换。
BI = {
    "title_domestic": ("电子书检索导航 · 国内版", "Ebook Search Portal · Domestic Edition"),
    "title_international": ("电子书检索导航 · 国际版", "Ebook Search Portal · International Edition"),
    "purpose": (
        "一览合法电子书渠道与专家技能，勾选所需行即可开始检索。",
        "Legally usable ebook channels and expert skills at a glance — check the rows you need to start.",
    ),
    "section_channels": ("合法渠道", "Legal Channels"),
    "section_experts": ("专家技能", "Expert Skills"),
    "section_pending": ("待查验渠道", "Pending Channels"),
    "section_doubtful": ("存疑渠道", "Doubtful Channels"),
    "cap_channels": ("合法渠道", "Legal channels"),
    "cap_experts": ("专家技能", "Expert skills"),
    "cap_pending": ("待查验渠道", "Pending channels"),
    "cap_doubtful": ("存疑渠道", "Doubtful channels"),
    "col_channel": ("渠道", "Channel"),
    "col_tier": ("分级", "Tier"),
    "col_get": ("你能获得", "What you get"),
    "col_license": ("许可", "License"),
    "col_confirmation": ("境外确认", "Foreign confirmation"),
    "col_expert": ("专家", "Expert"),
    "col_role": ("职责", "Role"),
    "col_tiers": ("覆盖分级", "Tiers"),
    "col_refuse": ("拒答红线", "Must-refuse"),
    "col_reason": ("原因", "Reason"),
    "col_action": ("补齐动作", "Remediation"),
    "stats_channels": ("合法渠道", "Legal channels"),
    "stats_experts": ("专家技能", "Expert skills"),
    "stats_pending": ("待查验", "Pending"),
    "planned_label": ("计划分级", "Planned tier"),
    "fulltext_yes": ("可取全文", "Full text"),
    "fulltext_no": ("不提供全文", "No full text"),
    "region_limited": ("区域限定", "Region-Limited"),
    "geo_hint": ("公版判定受地域限制", "Public-domain status is region-limited"),
    "filter_all": ("全部", "All"),
    "filter_tier": ("分级筛选", "Filter by tier"),
    "filter_prefix": ("显示", "Showing"),
    "filter_suffix": ("个渠道", "channels"),
    "tier_meaning_A": ("可直接取全文", "Open full text"),
    "tier_meaning_B": ("需逐条读许可", "Check license per item"),
    "tier_meaning_C": ("仅元数据+跳转", "Metadata + redirect"),
    "tier_meaning_存疑": ("存疑待判别", "Doubtful / judge yourself"),
    "stats_channels": ("合法渠道", "Legal channels"),
    "stats_experts": ("专家技能", "Expert skills"),
    "stats_pending": ("待查验", "Pending"),
    "stats_doubtful": ("存疑", "Doubtful"),
    "doubtful_note": ("命中反爬门禁无法直连实测，但境外论坛/排行有对应资源确认。仅元数据级展示，全文不可取，请自行判别。",
                      "Anti-scraping blocked direct testing, but foreign forums/rankings confirm the resources. Metadata only, no full text — judge for yourself."),
    "selected_count": ("已勾选", "Selected"),
    "clear_all": ("全部清除", "Clear all"),
    "chip_remove_aria": ("移除", "Remove"),
    "lang_switch_aria": ("语言切换", "Language switch"),
    "warn_badge_aria": ("展开待查验原因", "Expand pending reason"),
}

# 专家职责一句话概括（≤2 行，原输出物并入职责）；未知专家回退为首条职责+输出物
DUTY = {
    "member.bibliographic-verifier": ("建立候选书目记录，交叉校验后输出引文卡",
                                      "Build candidate records, cross-check, output citation cards"),
    "member.citation-auditor": ("复核审计字段与引文卡，拒答时输出合法替代",
                                "Audit fields and citation cards; offer legal alternatives on refusal"),
    "expert.public-domain-curator": ("选书比对版本，核验地域版权期，输出引文卡与替代建议",
                                     "Curate editions, verify regional terms, output citation cards and alternatives"),
    "expert.whitelist-monitor": ("周期复核白名单变化，输出变更摘要与资产清单",
                                 "Periodically re-check the whitelist; output change summaries and asset lists"),
}

# 渠道 pending_reason 双语展开文案（⚠ 徽标展开后显示）
WARNS = {
    "standard_ebooks": ("全文端点未补测", "Full-text endpoint not yet re-tested"),
    "oapen": ("OAPEN PDF 全文主机待补测", "OAPEN PDF full-text host pending re-test"),
}

# 待查验渠道原因 / 补齐动作双语文案（已剔除后台细节与模板套话）
PENDING_TEXT = {
    "internet_archive": {
        "reason": ("直连超时、出口被拦截，暂无兜底端点",
                   "Direct access timed out and the exit was blocked; no fallback"),
        "action": ("待访问恢复后补测全文端点", "Re-test full-text endpoints once access is restored"),
    },
    "fadedpage": {
        "reason": ("访问被门禁拦截，不绕过", "Access blocked by a site gate; not bypassed"),
        "action": ("待门禁解除后合规补测", "Re-test compliantly once the gate is lifted"),
    },
    "scienceopen": {
        "reason": ("访问被门禁拦截，不绕过", "Access blocked by a site gate; not bypassed"),
        "action": ("待门禁解除后合规补测", "Re-test compliantly once the gate is lifted"),
    },
    "hal": {
        "reason": ("出口触发反爬验证，不绕过", "Exit hit an anti-bot check; not bypassed"),
        "action": ("待反爬解除后补测", "Re-test once the anti-bot check is lifted"),
    },
}


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def esc(text) -> str:
    return html.escape("" if text is None else str(text))


def b(key: str, lang: str) -> str:
    zh, en = BI[key]
    return zh if lang == "zh" else en


def pick(pair, lang: str) -> str:
    return pair[0] if lang == "zh" else pair[1]


def tier_badge(tier: str) -> str:
    return f'<span class="tier-badge tier-{esc(tier)}">{esc(tier)}</span>'


def ft_badge(src: dict, lang: str) -> str:
    ok = src.get("fulltext_allowed")
    key = "fulltext_yes" if ok else "fulltext_no"
    cls = "ft-yes" if ok else "ft-no"
    return f'<span class="ft {cls}" data-i18n="{key}">{esc(b(key, lang))}</span>'


def region_badge(lang: str) -> str:
    return f'<span class="badge region" data-i18n="region_limited">{esc(b("region_limited", lang))}</span>'


def is_public_domain_channel(src: dict) -> bool:
    sid = src.get("id")
    geo = src.get("geo_restriction") or ""
    if sid in PUBLIC_DOMAIN_IDS:
        return True
    # 关键词命中且不是「未见明显地域限制」这类否定表述
    return any(k in geo for k in GEO_KEYWORDS) and "未见明显" not in geo


def warn_block(src: dict, lang: str) -> str:
    """pending_reason → ⚠ 徽标 + details 展开一句原因（双语化）。"""
    raw = src.get("pending_reason")
    if not raw:
        return ""
    cid = src.get("id")
    text = pick(WARNS[cid], lang) if cid in WARNS else raw
    return (
        f'<details class="warn"><summary class="warn-badge" data-i18n-aria="warn_badge_aria" '
        f'aria-label="{esc(b("warn_badge_aria", lang))}">⚠</summary>'
        f'<div class="warn-text" data-i18n-data="warn.{esc(cid)}">{esc(text)}</div></details>'
    )


def render_channel_row(src: dict, lang: str) -> str:
    eid = esc(src.get("id"))
    region = region_badge(lang) if src.get("region_limited") else ""
    url = esc(src.get("url", ""))
    geo = (
        f'<div class="geo-hint" data-i18n="geo_hint">{esc(b("geo_hint", lang))}</div>'
        if is_public_domain_channel(src) and not src.get("region_limited") else ""
    )
    confirmation = ""
    if src.get("tier") == "存疑" and src.get("confirmation"):
        conf_zh = src.get("confirmation", "")
        conf_en = src.get("confirmation_en", conf_zh)
        confirmation = (
            f'<td class="cell-confirmation" data-i18n-data="confirm.{eid}">{esc(conf_zh if lang == "zh" else conf_en)}</td>'
        )
    tier_cell = tier_badge(src.get("tier"))
    # 存疑层级行不可勾选（仅展示判别），其余层级可勾选
    selectable = src.get("tier") != "存疑"
    tr_cls = "selectable" if selectable else "not-selectable"
    aria_sel = ' aria-selected="false"' if selectable else ''
    return f"""
    <tr class="{tr_cls}" data-tier="{esc(src.get('tier'))}" data-id="{eid}" tabindex="{'0' if selectable else '-1'}"{aria_sel}>
      <td class="cell-name col-sticky"><span class="chk" aria-hidden="true"></span><span class="ch-name">{esc(src.get('name'))}</span> {region}
        <div class="cell-sub"><a href="{esc(src.get('url'))}" target="_blank" rel="noopener noreferrer">{url}</a></div>
      </td>
      <td class="cell-center">{tier_cell}</td>
      <td class="cell-center">{ft_badge(src, lang)}{warn_block(src, lang)}</td>
      <td class="cell-license">{esc(src.get('license', ''))}{geo}</td>
      {confirmation}
    </tr>"""


def render_expert_row(m: dict, lang: str) -> str:
    raw_id = m.get("member_id") or m.get("expert_id")
    eid = esc(raw_id)
    duty = DUTY.get(raw_id)
    if duty:
        duty_html = f'<td class="cell-duty" data-i18n="duty_{eid}">{esc(pick(duty, lang))}</td>'
    else:
        first_resp = (m.get("responsibilities") or [""])[0]
        outs = "、".join(m.get("outputs", []))
        combined = f"{first_resp}；输出{outs}" if outs else first_resp
        duty_html = f'<td class="cell-duty">{esc(combined)}</td>'
    refuse = (m.get("must_refuse") or [""])[0]
    tiers = " ".join(tier_badge(t) for t in m.get("allowed_source_tiers", []))
    return f"""
    <tr class="selectable" data-id="{eid}" tabindex="0" aria-selected="false">
      <td class="cell-name col-sticky"><span class="chk" aria-hidden="true"></span><span class="ch-name">{esc(m.get('name'))}</span>
        <div class="cell-sub">{esc(m.get('focus', ''))}</div>
      </td>
      <td>{duty_html}</td>
      <td class="cell-center">{tiers}</td>
      <td class="cell-refuse">{esc(refuse)}</td>
    </tr>"""


def render_pending_row(p: dict, lang: str) -> str:
    raw_id = p.get("id")
    eid = esc(raw_id)
    pt = PENDING_TEXT.get(raw_id, {})
    reason_raw = pt.get("reason", p.get("reason", ""))
    action_raw = pt.get("action", p.get("action", ""))
    # 兜底时剔除模板套话
    if raw_id not in PENDING_TEXT:
        action_raw = (action_raw or "").replace("，通过后方可升为可用渠道", "").replace("通过后方可升为可用渠道", "").strip()
    reason_txt = esc(pick(reason_raw, lang) if raw_id in PENDING_TEXT else reason_raw)
    action_txt = esc(pick(action_raw, lang) if raw_id in PENDING_TEXT else action_raw)
    return f"""
    <tr class="selectable" data-id="{eid}" tabindex="0" aria-selected="false">
      <td class="cell-name col-sticky"><span class="chk" aria-hidden="true"></span><span class="ch-name">{esc(p.get('name'))}</span>
        <div class="cell-sub"><span data-i18n="planned_label">{esc(b('planned_label', lang))}</span>：{esc(p.get('planned_tier', ''))}</div>
      </td>
      <td class="cell-reason" data-i18n-data="pending.{eid}.reason">{reason_txt}</td>
      <td class="cell-action" data-i18n-data="pending.{eid}.action">{action_txt}</td>
    </tr>"""


CSS = """
:root{
  --c-primary:#1f6feb; --c-primary-600:#1a5fd0; --c-primary-bg:#e8f0fe;
  --c-text:#1f2328; --c-text-2:#57606a; --c-text-3:#8c959f;
  --c-bg:#f4f6f9; --c-surface:#ffffff; --c-border:#d8dee4; --c-border-2:#eaeef2;
  --c-success:#1a7f37; --c-success-bg:#dafbe1;
  --c-warn:#9a6700; --c-warn-deep:#8a5a00; --c-warn-bg:#fff8c5;
  --c-error:#cf222e; --c-error-bg:#ffebe9;
  --c-tierA:#1a7f37; --c-tierB:#9a6700; --c-tierC:#57606a; --c-tierDoubt:#6b4fbb;
  --fs-xs:12px; --fs-sm:13px; --fs-base:14px; --fs-lg:16px; --fs-xl:20px; --fs-2xl:26px;
  --radius:12px; --radius-sm:8px;
  --sh-sm:0 1px 2px rgb(0 0 0 / .05); --sh-md:0 4px 12px rgb(0 0 0 / .08);
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Segoe UI","PingFang SC","Microsoft YaHei",system-ui,sans-serif;background:var(--c-bg);color:var(--c-text);line-height:1.6}
.wrap{max-width:1200px;margin:0 auto;padding:28px 20px 110px}
header.hdr{position:relative;background:var(--c-surface);border:1px solid var(--c-border);border-radius:var(--radius);padding:24px 28px;box-shadow:var(--sh-sm)}
header.hdr h1{font-size:var(--fs-2xl);letter-spacing:.2px}
header.hdr .purpose{color:var(--c-text-2);font-size:var(--fs-base);margin-top:6px;max-width:820px}
.lang-switch{position:absolute;top:18px;right:20px;display:flex;height:32px;border:1px solid var(--c-border);border-radius:8px;overflow:hidden;background:var(--c-surface)}
.lang-opt{border:0;background:transparent;font:inherit;font-size:var(--fs-sm);color:var(--c-text-3);padding:0 14px;cursor:pointer;transition:all 150ms ease}
.lang-opt + .lang-opt{border-left:1px solid var(--c-border-2)}
.lang-opt[aria-checked="true"]{color:var(--c-primary);box-shadow:inset 0 0 0 2px var(--c-primary)}
.lang-opt:focus-visible{outline:2px solid var(--c-primary);outline-offset:2px}
.stats{display:flex;gap:14px;margin-top:18px;flex-wrap:wrap}
.stat{flex:1 1 200px;background:#eef1f5;border:1px solid var(--c-border-2);border-radius:var(--radius-sm);padding:14px 18px;display:flex;align-items:baseline;gap:10px}
.stat b{font-size:24px;color:var(--c-text)}
.stat span{font-size:var(--fs-sm);color:var(--c-text-2)}
section{margin-top:28px}
h2{font-size:var(--fs-xl);margin-bottom:10px;padding-left:12px;border-left:5px solid var(--c-primary)}
h2 .count{font-size:var(--fs-sm);color:var(--c-text-2);font-weight:400;margin-left:8px}
.legend{color:var(--c-text-2);font-size:var(--fs-sm);margin:0 0 12px 12px}
.legend .lg{display:inline-flex;align-items:center;gap:6px;margin-right:16px}
.filter-bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:0 0 12px 12px}
.fbtn{border:1px solid var(--c-border);background:var(--c-surface);border-radius:999px;padding:5px 14px;font-size:var(--fs-sm);cursor:pointer;color:var(--c-text-2);transition:all 150ms ease}
.fbtn:hover{border-color:var(--c-primary);color:var(--c-primary)}
.fbtn.active{background:var(--c-primary);border-color:var(--c-primary);color:#fff;font-weight:600}
.fbtn:focus-visible{outline:2px solid var(--c-primary);outline-offset:2px}
.table-scroll{overflow-x:auto;border:1px solid var(--c-border);border-radius:var(--radius);background:var(--c-surface);box-shadow:var(--sh-sm)}
table{width:100%;border-collapse:collapse;min-width:680px}
caption{padding:12px 16px;font-size:var(--fs-sm);color:var(--c-text-2);text-align:left;border-bottom:1px solid var(--c-border-2)}
th{background:#f6f8fa;text-align:left;font-size:var(--fs-sm);font-weight:600;color:var(--c-text-2);padding:10px 14px;border-bottom:2px solid var(--c-border);white-space:nowrap;position:sticky;top:0}
td{padding:10px 14px;font-size:var(--fs-base);border-bottom:1px solid var(--c-border-2);vertical-align:top}
tbody tr:nth-child(even){background:#fafbfc}
tbody tr.selectable{cursor:pointer;transition:background 150ms ease}
tbody tr.selectable:hover{background:#eef4ff}
tbody tr.selected{background:var(--c-primary-bg);box-shadow:inset 3px 0 0 var(--c-primary)}
tbody tr.selectable:focus-visible{outline:2px solid var(--c-primary);outline-offset:-2px}
.chk{display:inline-block;width:16px;height:16px;border:1.5px solid var(--c-border);border-radius:4px;vertical-align:-3px;margin-right:8px;position:relative;flex:none}
tr.selected .chk{border-color:var(--c-primary)}
tr.selected .chk::after{content:"\\2713";position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--c-primary);font-size:12px;font-weight:700}
.cell-name{font-weight:600;white-space:nowrap}
.ch-name{vertical-align:middle}
.cell-sub{font-weight:400;font-size:var(--fs-xs);color:var(--c-text-3);margin-top:3px;white-space:normal}
.cell-center{text-align:center;white-space:nowrap}
.cell-duty{font-size:var(--fs-sm);color:var(--c-text-2);max-width:300px}
.cell-refuse{color:var(--c-error);font-size:var(--fs-sm);font-weight:500;max-width:220px}
.cell-license,.cell-reason,.cell-action{font-size:var(--fs-sm);color:var(--c-text-2);max-width:320px}
.cell-confirmation{font-size:var(--fs-sm);color:var(--c-text-2);max-width:300px}
tbody tr.not-selectable{cursor:default}
tbody tr.not-selectable:hover{background:transparent}
.tier-badge{display:inline-block;font-size:var(--fs-xs);font-weight:700;border-radius:6px;padding:2px 8px;color:#fff}
.tier-A{background:var(--c-tierA)}.tier-B{background:var(--c-tierB)}.tier-C{background:var(--c-tierC)}.tier-存疑{background:var(--c-tierDoubt)}
.badge{font-size:11px;border-radius:6px;padding:1px 7px;background:var(--c-border-2);color:var(--c-text-2);font-weight:600;vertical-align:1px}
.badge.region{background:var(--c-warn-bg);color:var(--c-warn-deep)}
.ft{display:inline-block;font-size:var(--fs-xs);font-weight:700;border-radius:6px;padding:2px 8px;white-space:nowrap}
.ft-yes{background:var(--c-success-bg);color:var(--c-success)}
.ft-no{background:var(--c-error-bg);color:var(--c-error)}
.warn{margin-top:6px;display:inline-block}
.warn-badge{list-style:none;cursor:pointer;font-size:var(--fs-xs);font-weight:700;color:var(--c-warn-deep);background:var(--c-warn-bg);border-radius:6px;padding:2px 8px;user-select:none}
.warn-badge::-webkit-details-marker{display:none}
.warn-badge:focus-visible{outline:2px solid var(--c-primary);outline-offset:2px}
.warn-text{font-size:var(--fs-xs);color:var(--c-text-2);margin-top:4px;max-width:240px}
.geo-hint{display:block;margin-top:4px;font-size:var(--fs-xs);color:var(--c-warn-deep);font-weight:600}
.cell-name a,td a{color:var(--c-primary);text-decoration:none;word-break:break-all}
.cell-name a:hover,td a:hover{text-decoration:underline}
.selected-bar{position:sticky;bottom:16px;background:var(--c-surface);border:1px solid var(--c-border);border-radius:var(--radius);padding:12px 18px;font-size:var(--fs-base);display:flex;gap:10px;align-items:center;flex-wrap:wrap;box-shadow:var(--sh-md);margin-top:28px}
.selected-bar .chip{background:var(--c-primary-bg);border:1px solid var(--c-border-2);border-radius:var(--radius-sm);padding:3px 10px;font-size:var(--fs-sm);display:inline-flex;align-items:center;gap:6px}
.chip-x{border:0;background:transparent;color:var(--c-text-2);cursor:pointer;font-size:14px;line-height:1;padding:2px 4px;border-radius:4px}
.chip-x:hover{color:var(--c-error);background:var(--c-error-bg)}
.chip-x:focus-visible{outline:2px solid var(--c-primary);outline-offset:1px}
.clear-btn{border:1px solid var(--c-border);background:var(--c-surface);border-radius:var(--radius-sm);padding:5px 12px;font-size:var(--fs-sm);cursor:pointer;color:var(--c-text-2)}
.clear-btn:hover{border-color:var(--c-error);color:var(--c-error)}
.clear-btn:focus-visible{outline:2px solid var(--c-primary);outline-offset:2px}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
@media (min-width:720px) and (max-width:900px){
  th.col-sticky,td.col-sticky{position:sticky;left:0;z-index:1}
  th.col-sticky{background:#f6f8fa;z-index:2}
  td.col-sticky{background:var(--c-surface)}
  tbody tr:nth-child(even) td.col-sticky{background:#fafbfc}
  tbody tr.selected td.col-sticky{background:var(--c-primary-bg)}
}
@media (max-width:640px){
  header.hdr{padding:20px 18px}
  .lang-opt{padding:0 10px}
}
@media (prefers-reduced-motion: reduce){
  *{transition:none !important;animation:none !important}
}
"""

JS = """
const EDITION = __EDITION__;
const BI = __BI_JSON__;
const I18N_DATA = __I18N_DATA_JSON__;
const LANGS = ["zh", "en"];
let lang = document.documentElement.dataset.lang;

function txt(key) { const v = BI[key]; return v ? v[lang === "zh" ? 0 : 1] : null; }

function resolveData(path) {
  let v = I18N_DATA;
  for (const p of path.split(".")) {
    if (v && typeof v === "object" && p in v) v = v[p];
    else return null;
  }
  return Array.isArray(v) ? v : null;
}

const selected = new Set();
const names = {};

document.querySelectorAll("tr.selectable").forEach(tr => {
  const id = tr.dataset.id;
  names[id] = tr.querySelector(".ch-name") ? tr.querySelector(".ch-name").textContent.trim() : id;
  const toggle = () => {
    if (selected.has(id)) {
      selected.delete(id);
      tr.classList.remove("selected");
      tr.setAttribute("aria-selected", "false");
    } else {
      selected.add(id);
      tr.classList.add("selected");
      tr.setAttribute("aria-selected", "true");
    }
    renderChips();
  };
  tr.addEventListener("click", e => {
    if (e.target.closest("a, summary, button")) return;
    toggle();
  });
  tr.addEventListener("keydown", e => {
    if (e.key !== "Enter" && e.key !== " ") return;
    if (e.target.closest("a, summary, button")) return;
    e.preventDefault();
    toggle();
  });
});

// URL 链接与 ⚠ 展开：各自处理，不触发行勾选
document.querySelectorAll(".cell-sub a").forEach(a => a.addEventListener("click", e => e.stopPropagation()));
document.querySelectorAll("summary.warn-badge").forEach(s => s.addEventListener("click", e => e.stopPropagation()));

function renderChips() {
  const bar = document.getElementById("selectedBar");
  const box = document.getElementById("chips");
  const count = document.getElementById("selCount");
  const clearBtn = document.getElementById("clearAll");
  const n = selected.size;
  count.textContent = n;
  box.innerHTML = [...selected].map(id =>
    `<span class="chip">${names[id] || id}<button type="button" class="chip-x" data-id="${id}" aria-label="${txt("chip_remove_aria")}">\\u00d7</button></span>`
  ).join("");
  bar.style.display = n ? "flex" : "none";
  clearBtn.style.display = n >= 3 ? "" : "none";
}

document.getElementById("chips").addEventListener("click", e => {
  const btn = e.target.closest(".chip-x");
  if (!btn) return;
  const id = btn.dataset.id;
  selected.delete(id);
  const tr = document.querySelector('tr.selectable[data-id="' + id + '"]');
  if (tr) { tr.classList.remove("selected"); tr.setAttribute("aria-selected", "false"); }
  renderChips();
});

document.getElementById("clearAll").addEventListener("click", () => {
  selected.forEach(id => {
    const tr = document.querySelector('tr.selectable[data-id="' + id + '"]');
    if (tr) { tr.classList.remove("selected"); tr.setAttribute("aria-selected", "false"); }
  });
  selected.clear();
  renderChips();
});

// 分级筛选：只控制行显隐，不清勾选
const fbtns = document.querySelectorAll(".fbtn");
const liveCount = document.getElementById("filterCount");
function applyFilter(tier) {
  fbtns.forEach(x => {
    const on = x.dataset.tier === tier;
    x.classList.toggle("active", on);
    x.setAttribute("aria-pressed", on ? "true" : "false");
  });
  let shown = 0;
  document.querySelectorAll("#channelTable tbody tr").forEach(tr => {
    const ok = tier === "all" || tr.dataset.tier === tier;
    tr.style.display = ok ? "" : "none";
    if (ok) shown++;
  });
  liveCount.textContent = shown;
}
fbtns.forEach(btn => btn.addEventListener("click", () => applyFilter(btn.dataset.tier)));

// 语言切换：只替换文本，不动 DOM 结构与事件监听
function applyLang() {
  const L = lang === "zh" ? 0 : 1;
  document.documentElement.dataset.lang = lang;
  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.title = BI[EDITION === "domestic" ? "title_domestic" : "title_international"][L];
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const v = txt(el.dataset.i18n);
    if (v !== null) el.textContent = v;
  });
  document.querySelectorAll("[data-i18n-aria]").forEach(el => {
    const v = txt(el.dataset.i18nAria);
    if (v !== null) el.setAttribute("aria-label", v);
  });
  document.querySelectorAll("[data-i18n-data]").forEach(el => {
    const v = resolveData(el.dataset.i18nData);
    if (v) el.textContent = v[L];
  });
  renderChips(); // chip 名称按 data-id 从当前数据重新渲染
}

const sw = document.querySelector(".lang-switch");
const opts = Array.from(sw.querySelectorAll("[role=radio]"));
function selectLang(btn, moveFocus) {
  const l = btn.dataset.lang;
  if (l === lang) return;
  lang = l;
  opts.forEach(o => o.setAttribute("aria-checked", o === btn ? "true" : "false"));
  applyLang();
  if (moveFocus) btn.focus();
}
opts.forEach(o => o.addEventListener("click", () => selectLang(o, false)));
sw.addEventListener("keydown", e => {
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    e.preventDefault();
    const i = opts.findIndex(o => o.getAttribute("aria-checked") === "true");
    const n = (i + (e.key === "ArrowRight" ? 1 : opts.length - 1)) % opts.length;
    selectLang(opts[n], true);
  } else if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    const f = document.activeElement;
    if (f && f.hasAttribute("data-lang")) selectLang(f, false);
  }
});

applyFilter("all");
renderChips();
"""


def build_html(wl: dict, team: dict, edition: str, lang: str) -> str:
    sources = [s for s in wl.get("sources", []) if s.get("enabled", True)]
    tier_a = [s for s in sources if s.get("tier") == "A"]
    tier_b = [s for s in sources if s.get("tier") == "B"]
    tier_c = [s for s in sources if s.get("tier") == "C"]
    tier_doubt = [s for s in sources if s.get("tier") == "存疑"]
    pending = wl.get("pending_verification", [])

    members = team.get("members", [])
    indiv = team.get("individual_experts", [])

    title_key = "title_domestic" if edition == "domestic" else "title_international"
    title = b(title_key, lang)
    html_lang = "zh-CN" if lang == "zh" else "en"

    legend = " ｜ ".join(
        f'<span class="lg">{tier_badge(t)} <span data-i18n="tier_meaning_{t}">{esc(b(f"tier_meaning_{t}", lang))}</span></span>'
        for t in ("A", "B", "C", "存疑")
    )

    filter_btns = "".join(
        f'<button type="button" class="fbtn{" active" if t == "all" else ""}" data-tier="{t}" '
        f'aria-pressed="{"true" if t == "all" else "false"}">{esc(b("filter_all", lang)) if t == "all" else esc(t)}</button>'
        for t in ("all", "A", "B", "C")
    )

    # 渠道表按 A→B→C 排序，存疑层级独立成表
    ordered = tier_a + tier_b + tier_c
    channel_rows = "".join(render_channel_row(s, lang) for s in ordered)
    doubtful_rows = "".join(render_channel_row(s, lang) for s in tier_doubt)
    expert_rows = "".join(render_expert_row(m, lang) for m in members + indiv)
    pending_rows = "".join(render_pending_row(p, lang) for p in pending)

    stats = f"""
      <div class="stat"><b>{len(tier_a) + len(tier_b) + len(tier_c)}</b><span data-i18n="stats_channels">{esc(b('stats_channels', lang))}</span></div>
      <div class="stat"><b>{len(members) + len(indiv)}</b><span data-i18n="stats_experts">{esc(b('stats_experts', lang))}</span></div>
      <div class="stat"><b>{len(tier_doubt)}</b><span data-i18n="stats_doubtful">{esc(b('stats_doubtful', lang))}</span></div>
      <div class="stat"><b>{len(pending)}</b><span data-i18n="stats_pending">{esc(b('stats_pending', lang))}</span></div>"""

    switcher = (
        '<div class="lang-switch" role="radiogroup" data-i18n-aria="lang_switch_aria" '
        f'aria-label="{esc(b("lang_switch_aria", lang))}">'
        f'<button type="button" class="lang-opt" role="radio" data-lang="zh" aria-checked="{"true" if lang == "zh" else "false"}">中文</button>'
        f'<button type="button" class="lang-opt" role="radio" data-lang="en" aria-checked="{"true" if lang == "en" else "false"}">EN</button>'
        "</div>"
    )

    channels_section = f"""
    <section>
      <h2><span data-i18n="section_channels">{esc(b('section_channels', lang))}</span><span class="count">({len(ordered)})</span></h2>
      <p class="legend">{legend}</p>
      <div class="filter-bar" role="group" data-i18n-aria="filter_tier" aria-label="{esc(b('filter_tier', lang))}">{filter_btns}</div>
      <span class="sr-only" role="status" aria-live="polite"><span data-i18n="filter_prefix">{esc(b('filter_prefix', lang))}</span> <b id="filterCount">{len(ordered)}</b> <span data-i18n="filter_suffix">{esc(b('filter_suffix', lang))}</span></span>
      <div class="table-scroll">
        <table id="channelTable">
          <caption data-i18n="cap_channels">{esc(b('cap_channels', lang))}</caption>
          <thead><tr>
            <th scope="col" class="col-sticky">{esc(b('col_channel', lang))}</th>
            <th scope="col">{esc(b('col_tier', lang))}</th>
            <th scope="col">{esc(b('col_get', lang))}</th>
            <th scope="col">{esc(b('col_license', lang))}</th>
          </tr></thead>
          <tbody>{channel_rows}</tbody>
        </table>
      </div>
    </section>"""

    doubtful_section = f"""
    <section>
      <h2><span data-i18n="section_doubtful">{esc(b('section_doubtful', lang))}</span><span class="count">({len(tier_doubt)})</span></h2>
      <p class="legend" data-i18n="doubtful_note">{esc(b('doubtful_note', lang))}</p>
      <div class="table-scroll">
        <table id="doubtfulTable">
          <caption data-i18n="cap_doubtful">{esc(b('cap_doubtful', lang))}</caption>
          <thead><tr>
            <th scope="col" class="col-sticky">{esc(b('col_channel', lang))}</th>
            <th scope="col">{esc(b('col_tier', lang))}</th>
            <th scope="col">{esc(b('col_get', lang))}</th>
            <th scope="col">{esc(b('col_license', lang))}</th>
            <th scope="col">{esc(b('col_confirmation', lang))}</th>
          </tr></thead>
          <tbody>{doubtful_rows}</tbody>
        </table>
      </div>
    </section>""" if tier_doubt else ""

    experts_section = f"""
    <section>
      <h2><span data-i18n="section_experts">{esc(b('section_experts', lang))}</span><span class="count">({len(members) + len(indiv)})</span></h2>
      <div class="table-scroll">
        <table>
          <caption data-i18n="cap_experts">{esc(b('cap_experts', lang))}</caption>
          <thead><tr>
            <th scope="col" class="col-sticky">{esc(b('col_expert', lang))}</th>
            <th scope="col">{esc(b('col_role', lang))}</th>
            <th scope="col">{esc(b('col_tiers', lang))}</th>
            <th scope="col">{esc(b('col_refuse', lang))}</th>
          </tr></thead>
          <tbody>{expert_rows}</tbody>
        </table>
      </div>
    </section>"""

    pending_section = f"""
    <section>
      <h2><span data-i18n="section_pending">{esc(b('section_pending', lang))}</span><span class="count">({len(pending)})</span></h2>
      <div class="table-scroll">
        <table>
          <caption data-i18n="cap_pending">{esc(b('cap_pending', lang))}</caption>
          <thead><tr>
            <th scope="col" class="col-sticky">{esc(b('col_channel', lang))}</th>
            <th scope="col">{esc(b('col_reason', lang))}</th>
            <th scope="col">{esc(b('col_action', lang))}</th>
          </tr></thead>
          <tbody>{pending_rows}</tbody>
        </table>
      </div>
    </section>""" if pending else ""

    # 嵌入给 JS 用的双语数据（只含页面实际用到的键）
    warn_ids = [s.get("id") for s in sources if s.get("pending_reason")]
    doubtful_ids = [s.get("id") for s in tier_doubt]
    i18n_data = {
        "warn": {cid: list(WARNS[cid]) for cid in warn_ids if cid in WARNS},
        "confirm": {
            cid: [src.get("confirmation", ""), src.get("confirmation_en", src.get("confirmation", ""))]
            for cid, src in ((s.get("id"), s) for s in tier_doubt)
        },
        "pending": {
            pid: {"reason": list(PENDING_TEXT[pid]["reason"]), "action": list(PENDING_TEXT[pid]["action"])}
            for pid in PENDING_TEXT if any(p.get("id") == pid for p in pending)
        },
    }
    # 职责一句话概括也参与切换：并入 JS 的 BI 字典
    bi_js = dict(BI)
    for eid, duty in DUTY.items():
        bi_js[f"duty_{eid}"] = list(duty)

    js = JS.replace("__EDITION__", json.dumps(edition)) \
           .replace("__BI_JSON__", json.dumps(bi_js, ensure_ascii=False)) \
           .replace("__I18N_DATA_JSON__", json.dumps(i18n_data, ensure_ascii=False))

    return f"""<!DOCTYPE html>
<html lang="{html_lang}" data-lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <header class="hdr">
    {switcher}
    <h1 data-i18n="{title_key}">{esc(title)}</h1>
    <p class="purpose" data-i18n="purpose">{esc(b('purpose', lang))}</p>
  </header>

  <div class="stats">{stats}</div>

  {channels_section}
  {doubtful_section}
  {experts_section}
  {pending_section}

  <div class="selected-bar" id="selectedBar" role="status" aria-live="polite" style="display:none">
    <span data-i18n="selected_count">{esc(b('selected_count', lang))}</span>：<b id="selCount">0</b>
    <span id="chips"></span>
    <button type="button" class="clear-btn" id="clearAll" data-i18n="clear_all">{esc(b('clear_all', lang))}</button>
  </div>
</div>
<script>{js}</script>
</body>
</html>"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--edition", choices=["domestic", "international"], required=True)
    ap.add_argument("--out", required=True, help="输出 HTML 路径")
    ap.add_argument("--root", default=".", help="包根目录（含 references/）")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    wl_path = root / "references" / "whitelist.yaml"
    team_path = root / "references" / "expert-team.yaml"
    if not wl_path.exists() or not team_path.exists():
        print(f"缺少 references 文件: {wl_path} / {team_path}", file=sys.stderr)
        return 2

    wl = load_yaml(wl_path)
    team = load_yaml(team_path)
    # 默认语言：domestic 中文，international 英文；服务端直出目标语言
    lang = "zh" if args.edition == "domestic" else "en"

    html_out = build_html(wl, team, args.edition, lang)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_out, encoding="utf-8")
    n_src = len([s for s in wl.get("sources", []) if s.get("enabled", True)])
    print(f"OK edition={args.edition} lang={lang} sources={n_src} pending={len(wl.get('pending_verification', []))} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
