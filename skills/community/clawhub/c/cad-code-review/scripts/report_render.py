#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""report_render.py — 报告渲染：六大分区 + 三态口径 + 置灰保护。

硬要求：
  * 分区固定为强条、结构安全相关非强条、公共利益非强条、节能绿建非强条、政策项、人工项
  * “已判”只允许 M1+E1 的 pass/fail；M1+E2 与 M2 是候选判定，M3/草卡/E3 只进人工项
  * final_conclusion=false；不可判率 > 40% 时不出通过率/合规率类统计
  * 固定免责句，不替代法定审查、不出合格书、不构成符合性法律结论
"""
from __future__ import annotations

GRAY_THRESHOLD = 0.40


def _pct(part: int, whole: int) -> str:
    if not whole:
        return "—"
    return f"{part / whole:.1%}"


def _esc(value) -> str:
    text = "—" if value is None or value == "" else str(value)
    return text.replace("|", "｜").replace("\n", " ").strip() or "—"


def _fmt_measured(value) -> str:
    import math as _math
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "—"
    if isinstance(value, float):
        if not _math.isfinite(value):
            return "—"
        return f"{value:.3f}".rstrip("0").rstrip(".")
    return str(value)


def _source(row: dict) -> str:
    page = row.get("source_page")
    return f"PDF P{page}" if page not in (None, "") else "—"


def _evidence_label(row: dict) -> str:
    actual = row.get("evidence_actual") or "—"
    return f"{actual}/{'已判' if row.get('counted') is True else '候选'}"


def _decision_row(r: dict) -> str:
    return ("| " + " | ".join([
        _esc(r.get("rule_id")), _esc(r.get("version")), _esc(r.get("clause_no")),
        _esc(r.get("clause_title")), _esc(r.get("verdict")),
        _esc(_fmt_measured(r.get("measured")) + (r.get("unit") or "")),
        _esc(r.get("limit_expr")), _esc(r.get("calc")), _esc(_source(r)),
        _esc(_evidence_label(r)), _esc(r.get("evidence_note")),
    ]) + " |")


DECISION_HEADER = (
    "| 规则ID | 版本 | 条款号 | 条款标题 | 判定 | 实测值 | 限值 | 计算式 | 来源 | 证据 | 说明 |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|"
)


def _undetermined_row(r: dict) -> str:
    missing = "、".join(r.get("missing") or []) or "—"
    hint = r.get("review_hint") or r.get("evidence_note") or "—"
    return ("| " + " | ".join([
        _esc(r.get("rule_id")), _esc(r.get("version")), _esc(r.get("clause_no")),
        _esc(r.get("clause_title")), _esc(r.get("evidence_actual") or "—"),
        _esc(missing), _esc(hint),
    ]) + " |")


UNDETERMINED_HEADER = (
    "| 规则ID | 版本 | 条款号 | 条款标题 | 证据 | 缺失前提 | 人工复核指引 |\n"
    "|---|---|---|---|---|---|---|"
)


def _entity_label(r: dict) -> str:
    entity = r.get("entity") or {}
    if not entity:
        return "—"
    parts = [str(entity.get("entity_id") or "—")]
    if entity.get("field"):
        parts.append(str(entity.get("field")))
    if entity.get("bbox"):
        parts.append("@(" + ",".join(str(x) for x in entity.get("bbox")) + ")")
    return "/".join(parts)


def _manual_row(r: dict) -> str:
    return ("| " + " | ".join([
        _esc(r.get("rule_id")), _esc(r.get("version")), _esc(r.get("clause_no")),
        _esc(r.get("clause_title")),
        _esc(f"{r.get('maturity') or '—'} / {r.get('evidence_actual') or '—'}"),
        _esc(_entity_label(r)),
        _esc(r.get("evidence_note") or r.get("review_hint")),
        _esc(r.get("review_hint")),
    ]) + " |")


MANUAL_HEADER = (
    "| 规则ID | 版本 | 条款号 | 条款标题 | M/E | 图元定位 | 原因 | 复核指引 |\n"
    "|---|---|---|---|---|---|---|---|"
)


def _na_row(r: dict) -> str:
    return (f"- `{_esc(r.get('rule_id'))}` {_esc(r.get('clause_no'))} "
            f"{_esc(r.get('clause_title'))}（版本：{_esc(r.get('version'))}）")


def _table(rows: list[dict], header: str, row_fn) -> list[str]:
    if not rows:
        return ["- 无", ""]
    return [header, *[row_fn(r) for r in rows], ""]


def _zone_count_table(title: str, counts: dict) -> list[str]:
    return [
        f"**{title}**：规则数 {counts.get('total_rules', 0)}；已判 "
        f"{counts.get('judged', 0)}（不满足 {counts.get('not_met', 0)} / 满足 {counts.get('met', 0)}）；"
        f"候选判定 {counts.get('candidate_judged', 0)}；不可判 {counts.get('undetermined', 0)}；"
        f"不适用 {counts.get('not_applicable', 0)}。",
        "",
    ]


def _render_rule_zone(lines: list[str], title: str, zone: dict) -> None:
    rules = zone.get("rules") or []
    counts = zone.get("counts") or {}
    lines.append(f"## {title}")
    lines.append("")
    lines.extend(_zone_count_table("分区计数", counts))
    for key, label in (
        ("not_met", "已判且不满足（仅 M1+E1）"),
        ("met", "已判且满足（仅 M1+E1）"),
    ):
        rows = [r for r in rules if r.get("verdict") == ("fail" if key == "not_met" else "pass") and r.get("counted") is True]
        lines.append(f"### {label}")
        lines.append("")
        lines.extend(_table(rows, DECISION_HEADER, _decision_row))

    candidate = [r for r in rules if r.get("verdict") in ("pass", "fail") and r.get("counted") is not True]
    lines.append(f"### 候选判定（M1+E2 或 M2，不计入已判）")
    lines.append("")
    lines.extend(_table(candidate, DECISION_HEADER, _decision_row))

    undet = [r for r in rules if r.get("verdict") == "undetermined"]
    lines.append("### 不可判（缺前提）")
    lines.append("")
    lines.extend(_table(undet, UNDETERMINED_HEADER, _undetermined_row))

    na = [r for r in rules if r.get("verdict") == "not_applicable"]
    lines.append("### 不适用")
    lines.append("")
    if na:
        lines.extend([_na_row(r) for r in na])
        lines.append("")
    else:
        lines.extend(["- 无", ""])


def _policy_row(item: dict) -> str:
    docs = item.get("source_doc") or item.get("source_documents") or []
    doc = "；".join(docs) if isinstance(docs, list) else _esc(docs)
    return ("| " + " | ".join([
        _esc(item.get("policy_id")), _esc(item.get("title")),
        _esc(item.get("verdict")), _esc(item.get("maturity") or "M2/M3"),
        _esc(doc), _esc(item.get("note")),
    ]) + " |")


POLICY_HEADER = (
    "| 政策编号 | 事项 | 判定 | 成熟度 | 依据文件 | 说明 |\n"
    "|---|---|---|---|---|---|"
)


def render(payload: dict) -> str:
    counts = payload.get("counts") or {}
    buckets = payload.get("buckets") or {}
    zones = payload.get("zones") or {}
    gate = payload.get("gate") or {}
    regression = payload.get("regression") or {}

    total = int(counts.get("total_rules") or 0)
    judged = int(counts.get("judged") or 0)
    undet = int(counts.get("undetermined") or 0)
    undet_ratio = (undet / total) if total else 0.0
    gray = undet_ratio > GRAY_THRESHOLD

    lines: list[str] = []
    lines.append("# 施工图强条自查清单（非法定审查意见）")
    lines.append("")
    lines.append(f"> 输入：`{_esc(payload.get('input'))}`　规则集：`{_esc(payload.get('ruleset'))}` "
                 f"v{_esc(payload.get('ruleset_version'))}　final_conclusion=false")
    lines.append(f"> 底座闸门：{'通过' if gate.get('ok') else '未通过/跳过（见 JSON gate 字段）'}　"
                 f"reader={_esc(gate.get('reader_version'))}")
    semantic = gate.get("semantic")
    if semantic:
        channels = semantic.get("channels") or {}
        if semantic.get("unit_declared"):
            lines.append(f"> 0.65 语义通道：wall/opening/dimension/multi 已接入；"
                         f"显式语义单位={_esc(semantic.get('unit_declared'))}，"
                         "仅语义证据按规则单位换算，结果仍为 review_required；样本不等于全量。")
        else:
            lines.append("> 0.65 语义通道：wall/opening/dimension/multi 已接入；"
                         "未声明语义单位，backend_raw 不判限值；样本不等于全量，结果仅作复核证据。")
            lines.append("> 语义证据不改变已判口径。")
        for name, row in channels.items():
            lines.append(f"> - {name}: coverage={_esc(row.get('semantic_coverage'))}，"
                         f"sample={_esc(row.get('items_sample_count'))}，"
                         f"failures={_esc(row.get('failures_count'))}，"
                         f"review_required={_esc(row.get('review_required'))}")
    lines.append("")

    scope = payload.get("review_scope") or {}
    lines.append("## 审查范围、法规依据与接近法定图审控制")
    lines.append("")
    lines.append(f"- 规则库内全量处理：{_esc(scope.get('processed_rule_cards'))}/"
                 f"{_esc(scope.get('processed_rule_cards'))} 张规则卡；"
                 "M3/草卡固定人工复核，不出机器结论。")
    lines.append(f"- 全量口径边界：{_esc(scope.get('boundary'))}")
    lines.append("- 接近法定图审的控制项：条款号、规范版本、限值、实测/缺失、证据档、"
                 "来源页、复核指引、错误清单、免责声明与人工签署均保留。")
    lines.append("- 仍不是法定图审：本工具不出合格书、不构成法律结论；"
                 "专业审查人员必须复核并签署。")
    lines.append("")
    sources = payload.get("regulatory_sources") or {}
    if sources.get("available"):
        lines.append(f"- 官方资料目录：已核验 {sources.get('entries')} 份住建部官网标准公告附件；"
                     "PDF 只保存在本机工作目录，不随发布包上传。")
    lines.append("### 规范/法规依据汇总")
    lines.append("")
    basis = payload.get("regulatory_basis") or []
    if basis:
        lines.append("| 依据 | 规则卡数 | 唯一条款数 | 类别分布 | 校验状态 | 来源页 |")
        lines.append("|---|---:|---:|---|---|---|")
        for row in basis:
            lines.append("| " + " | ".join([
                _esc(row.get("version")), str(row.get("rule_card_count") or 0),
                str(row.get("unique_clause_count") or 0),
                _esc(row.get("category_counts")), _esc(row.get("state_counts")),
                _esc(row.get("source_pages")),
            ]) + " |")
        lines.append("")
    else:
        lines.append("- 无")
        lines.append("")

    ocr = payload.get("ocr") or {}
    if ocr.get("enabled"):
        lines.append(f"### OCR 证据说明（{_esc(ocr.get('skill_name'))}）")
        lines.append("")
        lines.append(f"- OCR 模式：{_esc(ocr.get('mode'))}；记录数："
                     f"{_esc(ocr.get('records'))}；低置信度记录：{_esc(ocr.get('low_confidence_records'))}。")
        premise_candidates = ((payload.get("premises") or {}).get("ocr_candidates") or {})
        summary = premise_candidates.get("summary") or {}
        lines.append("- OCR 结果只作为 E3/review_required 文字候选：不进入已判统计，"
                     "不直接判定限值；低置信度必须人工核对。")
        lines.append(f"- OCR 前提候选：{summary.get('candidate_variables', 0)} 个；冲突候选："
                     f"{summary.get('conflict_variables', 0)} 个。候选未确认不进入判定；"
                     "人工确认文件 --confirmed-premises-json 且 confirmed=true 才生效。")
        lines.append(f"- 运行边界：{_esc(ocr.get('runtime_network_policy'))}")
        lines.append("")
    else:
        lines.append("### OCR 证据说明")
        lines.append("")
        lines.append("- 未启用 OCR；如启用，OCR 仅作 E3 文字候选；前提候选必须人工确认。")
        lines.append("")

    lines.append("## 一、三个数字与判定口径")
    lines.append("")
    lines.append("| 指标 | 数值 | 说明 |")
    lines.append("|---|---|---|")
    lines.append(f"| 已判条文 / 规则集总数 | {judged} / {total}（{_pct(judged, total)}） | "
                 "只计 M1+E1 的已判满足/不满足；候选判定、人工项不混入 |")
    lines.append(f"| 不可判项占比 | {_pct(undet, total)}（{undet}/{total}） | "
                 f"{'**超过 40%：不出通过率/合规率类统计，只出清单**' if gray else '未超过 40%，统计仍须经人工抽核'} |")
    lines.append(f"| 政策项 | {len(payload.get('policy_results') or [])} 项 | "
                 "单独分区，不满足≠违反强条，属报审/政策口径 |")
    lines.append("")
    lines.append("| 成熟度 | 语义 | 统计口径 |")
    lines.append("|---|---|---|")
    lines.append("| M1 | 规则可直接判定 | E1 时 pass/fail 计入已判；E2 只作候选判定 |")
    lines.append("| M2 | 依赖抽取前提 | 即使有 pass/fail 也只作候选判定，不计已判 |")
    lines.append("| M3 / 草卡 | 不建自动判定 | 只进人工项，不建结论 |")
    lines.append("| E1 | 本次证据充分 | confirmed_evidence + 坐标 + 图层 |")
    lines.append("| E2 | 本次证据为候选 | 需人工抽核，不计已判 |")
    lines.append("| E3 | 证据不足 | 仅提示/人工，不计已判 |")
    lines.append("")

    if gray:
        lines.append("> ⚠️ **结论区已置灰**：不可判项超过 40%，本次不输出任何"
                     "“通过率/合规率”统计。请补齐前提与图纸后重跑，或全部转人工审查。")
    else:
        lines.append("> 结论摘要：已判不满足 "
                     f"{len(buckets.get('not_met') or [])} 条、已判满足 {len(buckets.get('met') or [])} 条、"
                     f"候选判定 {counts.get('candidate_judged', 0)} 条、不可判 {undet} 条、"
                     f"需人工 {counts.get('manual', 0)} 条。所有结论须经专业审查人员复核。")
    lines.append("")

    zone_titles = [
        ("mandatory", "二、强条"),
        ("structural_non_mandatory", "三、结构安全相关非强条"),
        ("public_interest_non_mandatory", "四、公共利益非强条"),
        ("energy_green_non_mandatory", "五、节能绿建非强条"),
        ("policy", "六、政策项"),
        ("manual", "七、人工项"),
    ]
    for key, title in zone_titles:
        zone = zones.get(key)
        if zone is None:
            lines.extend([f"## {title}", "", "- 分区未生成，按缺省处理为无条目。", ""])
            continue
        if key == "policy":
            lines.extend([f"## {title}", ""])
            lines.extend(_zone_count_table("规则库政策管理项计数", zone.get("counts") or {}))
            lines.append("### 政策库项（单独计数，不计入规则总数）")
            lines.append("")
            lines.extend(_table(zone.get("policy_items") or [], POLICY_HEADER, _policy_row))
            lines.append("### 规则库政策管理项（category=5）")
            lines.append("")
            lines.extend(_table(zone.get("rules") or [], DECISION_HEADER, _decision_row))
        elif key == "manual":
            lines.extend([f"## {title}", "",
                          "本区为跨分区人工复核聚合；M3、草卡、E3 与证据不足项不得计入已判。",
                          ""])
            lines.extend(_table(zone.get("rules") or [], MANUAL_HEADER, _manual_row))
        else:
            _render_rule_zone(lines, title, zone)

    lines.append("## 八、自检与运行")
    lines.append("")
    lines.append(f"- 规则 sample 回归：{regression.get('passed', '—')}/{regression.get('tested', '—')} 通过，"
                 f"失败 {regression.get('failed', '—')}")
    errors = payload.get("errors") or []
    if errors:
        lines.append(f"- 有 {len(errors)} 条取数/运行提示，见 JSON `errors`：")
        for e in errors[:10]:
            lines.append(f"  - {_esc(e)}")
    else:
        lines.append("- 无取数错误")
    lines.append("")
    lines.append("> **免责声明**：" + payload.get("disclaimer", ""))
    lines.append("> 本报告为本机隔离候选产出，未经人工复审、未发布、未安装。"
                 "条款号来自官方规范 PDF 逐页目视核对，例外情形与条款引用关系尚待专业审查人员复核。")
    lines.append("")
    return "\n".join(lines)
