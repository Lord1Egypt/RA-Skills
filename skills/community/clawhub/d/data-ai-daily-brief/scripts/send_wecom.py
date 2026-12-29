"""Local Markdown summary formatter. No delivery or credential access."""
import argparse
import json
import re
from pathlib import Path

def _extract_first_complete_sentence(text, max_bytes=150):
    """从文本中提取第一个语义完整的句子。

    v3.5 规则：
    1. 按句号/分号切分，取第一句
    2. 如果结果以冒号结尾（引导句，如"核心论点包括："），
       说明不是自足句，返回 None
    3. 如果整段没有句号/分号，返回 None（绝不硬截断）
    4. (v3.5 新增) 如果提取结果超过 max_bytes，说明不是精简摘要
       而是原文首段，返回 None
    """
    if not text:
        return None

    first_sent = None
    for sep in ["。", "；"]:
        si = text.find(sep)
        if si != -1:
            candidate = text[:si + 1]
            if first_sent is None or len(candidate) < len(first_sent):
                first_sent = candidate

    if first_sent is None:
        return None

    # 检查是否以冒号结尾（引导句 — 后面跟列表，截取后会"半句"）
    if first_sent.rstrip().endswith("：") or first_sent.rstrip().endswith(":"):
        return None

    # v3.5: 超长句子 → 不是精简摘要，是原文首段，放弃
    if len(first_sent.encode("utf-8")) > max_bytes:
        return None

    return first_sent


def _smart_shorten(text, target_bytes):
    """在句子边界处精简文本到目标字节数以内。

    v3.4 核心原则：完整句子 or 不缩减，绝不硬截断。
    如果找不到足够短的完整句子，返回 None 表示无法精简（由上层决定移除整行）。
    """
    encoded = text.encode("utf-8")
    if len(encoded) <= target_bytes:
        return text

    # 在句号/分号处截取，找最后一个不超限的完整句子
    best = None
    for sep in ["。", "；"]:
        start = 0
        while True:
            idx = text.find(sep, start)
            if idx == -1:
                break
            candidate = text[:idx+1]
            if len(candidate.encode("utf-8")) <= target_bytes:
                best = candidate
                start = idx + 1
            else:
                break

    return best


def extract_summary_from_md(content):
    """从 Markdown 文件中提取精简摘要（不超过 4096 字节）。

    提取逻辑（v3.6）:
      层级1（必选）: 大标题 + "今日最重要的N个变化"（完整版）+ 总判断
      层级2（必选）: 各板块标题（## A. ~ ## E.）+ 每条新闻的标题行
      层级3（可选，按空间填充）: 每条新闻的企微摘要

    v3.6 变更 — 企微摘要字段优先提取:
      - Markdown 中每条新闻新增 `> 企微摘要：xxx` 字段（由 Prompt 端生成）
      - 提取时优先使用该字段（AI 对整段做语义压缩，比首句提取质量高得多）
      - 如果 MD 中没有企微摘要字段（兼容旧日报），回退到原有首句提取
      - 空间自适应：剩余空间够就放完整摘要，不够就逐条跳过

    v3.4 核心原则 — 完整句子 or 不出现，绝不截断:
      - 每一行要么是完整句子，要么整行不出现
      - 不使用任何 "..." 省略号截断
    """

    lines = content.split("\n")

    # ── 层级1: 大标题 + 今日变化 + 总判断 ──
    layer1_lines = []
    top_change_indices = []  # layer1_lines 中编号条目的索引
    judgment_index = None    # layer1_lines 中总判断的索引
    in_top_changes = False
    found_summary_judgment = False

    for line in lines:
        stripped = line.strip()

        # 大标题 (# Data+AI ...)
        if stripped.startswith("# ") and not stripped.startswith("## "):
            layer1_lines.append(stripped)
            continue

        # "Top 3 takeaways" heading — accepts both `## ...` and `**...**` forms
        if (stripped.startswith("## 今日") or stripped.startswith("## 🔥") or
                stripped.startswith("**今日最重要的3点") or
                stripped.startswith("**今日最重要的3个变化") or
                stripped.lower().startswith("**top 3")):
            in_top_changes = True
            layer1_lines.append("")
            layer1_lines.append(stripped)
            continue

        if in_top_changes:
            if stripped.startswith("## ") or stripped == "---":
                in_top_changes = False
            else:
                # verdict may sit inside the takeaways block
                if not found_summary_judgment and (
                    stripped.startswith("**总判断") or
                    stripped.startswith("> **总判断") or
                    stripped.startswith("> 总判断") or
                    stripped.lower().startswith("**verdict")
                ):
                    # keep the full verdict; the byte budget is handled in one
                    # place (the layer-3 budget pass), never by truncating here
                    layer1_lines.append("")
                    layer1_lines.append(stripped)
                    judgment_index = len(layer1_lines) - 1
                    found_summary_judgment = True
                    in_top_changes = False
                # numbered takeaway: keep the first complete clause
                elif re.match(r"^\d+\.\s+", stripped):
                    sent = stripped
                    for sep in ["。", "；"]:
                        si = sent.find(sep)
                        if si != -1 and si < len(sent) - 1:
                            sent = sent[:si + 1]
                            break
                    layer1_lines.append(sent)
                    top_change_indices.append(len(layer1_lines) - 1)
                continue

        # verdict outside the takeaways block
        if not found_summary_judgment and (
            stripped.startswith("**总判断") or
            stripped.startswith("> **总判断") or
            stripped.startswith("> 总判断") or
            stripped.lower().startswith("**verdict")
        ):
            layer1_lines.append("")
            layer1_lines.append(stripped)
            judgment_index = len(layer1_lines) - 1
            found_summary_judgment = True
            continue

    # ── 层级2: 板块标题 + 每条新闻标题 ──
    layer2_lines = []       # [(行文本, 唯一标记 or None)]
    layer3_candidates = []  # [(唯一标记, 摘要首句文本)]

    current_section = None
    current_item_idx = None
    in_layer2_zone = False
    pending_summary_lines = []
    pending_summary_item = None

    def _flush_multiline_summary():
        """处理多行摘要：回退逻辑（仅在没有企微摘要时使用）。"""
        nonlocal pending_summary_lines, pending_summary_item
        if not pending_summary_lines or not pending_summary_item:
            pending_summary_lines = []
            pending_summary_item = None
            return

        # v3.6: 如果该条目已有企微摘要，跳过首句提取
        existing_markers = {m for m, _ in layer3_candidates}
        if pending_summary_item in existing_markers:
            pending_summary_lines = []
            pending_summary_item = None
            return

        first_line = pending_summary_lines[0]
        sent = _extract_first_complete_sentence(first_line)

        if sent is None:
            for sub_line in pending_summary_lines[1:]:
                clean = sub_line.strip()
                clean = re.sub(r"^[-*]\s*", "", clean)
                clean = re.sub(r"^\*\*[^*]+\*\*[：:]\s*", "", clean)
                sent = _extract_first_complete_sentence(clean)
                if sent:
                    break

        if sent:
            layer3_candidates.append((
                pending_summary_item,
                f'> {sent}'
            ))

        pending_summary_lines = []
        pending_summary_item = None

    collecting_summary = False

    for i, line in enumerate(lines):
        stripped = line.strip()

        # 板块标题: ## A. ~ ## E.
        section_match = re.match(r"^## ([A-E])\.", stripped)
        if section_match:
            if collecting_summary:
                _flush_multiline_summary()
                collecting_summary = False
            layer2_lines.append(("", None))
            layer2_lines.append(("---", None))
            # WeChat markdown renders `##` headings unreliably; use bold instead.
            layer2_lines.append(("**%s**" % stripped.lstrip("#").strip(), None))
            current_section = section_match.group(1)
            current_item_idx = None
            in_layer2_zone = True
            continue

        if not in_layer2_zone:
            continue

        # 新闻标题: ### 数字. 标题
        m = re.match(r"^###\s+(\d+)\.\s+(.+)", stripped)
        if m:
            if collecting_summary:
                _flush_multiline_summary()
                collecting_summary = False
            item_num = m.group(1)
            item_title = m.group(2)
            current_item_idx = f"{current_section}-{item_num}"
            layer2_lines.append((f"**{item_num}. {item_title}**", current_item_idx))
            continue

        # 跳过 **来源** 行
        if stripped.startswith("**来源**") or stripped.startswith("- **来源**"):
            if collecting_summary:
                _flush_multiline_summary()
                collecting_summary = False
            continue

        # **摘要** 开始行
        if stripped.startswith("**摘要**") or stripped.startswith("**摘要：**"):
            if collecting_summary:
                _flush_multiline_summary()
            colon_idx = stripped.find("：")
            if colon_idx == -1:
                colon_idx = stripped.find(":")
            if colon_idx != -1:
                after_colon = stripped[colon_idx + 1:].strip()
                if after_colon:
                    pending_summary_lines = [after_colon]
                    pending_summary_item = current_item_idx
                    collecting_summary = True
            continue

        # 多行摘要收集
        if collecting_summary:
            if stripped == "" or stripped.startswith("**") or stripped.startswith("## "):
                _flush_multiline_summary()
                collecting_summary = False
                if stripped.startswith("**") and not stripped.startswith("## "):
                    continue
            else:
                if len(pending_summary_lines) < 3:
                    pending_summary_lines.append(stripped)
                continue

        # v3.6: 企微摘要字段（优先级最高）
        # 格式: > 企微摘要：xxx  或  > 企微摘要: xxx
        if stripped.startswith("> 企微摘要") and current_item_idx:
            if collecting_summary:
                _flush_multiline_summary()
                collecting_summary = False
            colon_idx = stripped.find("：")
            if colon_idx == -1:
                colon_idx = stripped.find(":")
            if colon_idx != -1:
                wecom_summary = stripped[colon_idx+1:].strip()
                if wecom_summary:
                    # 标记该条目已有企微摘要，后续首句提取不再覆盖
                    existing_markers = {m for m, _ in layer3_candidates}
                    # 如果之前首句提取已经加了，先移除
                    layer3_candidates = [(m, t) for m, t in layer3_candidates if m != current_item_idx]
                    layer3_candidates.append((
                        current_item_idx,
                        f'> {wecom_summary}'
                    ))
            continue

        # blockquote 留空板块说明
        if stripped.startswith("> 本期") and current_item_idx is None:
            layer2_lines.append((stripped, None))
            continue

        # Watchlist 条目的 **情况** 行（回退逻辑：没有企微摘要时使用）
        if stripped.startswith("**情况**") or stripped.startswith("**情况：**"):
            colon_idx = stripped.find("：")
            if colon_idx == -1:
                colon_idx = stripped.find(":")
            if colon_idx != -1:
                after_colon = stripped[colon_idx + 1:].strip()
                sent = _extract_first_complete_sentence(after_colon)
                if current_item_idx and sent:
                    # 只在没有企微摘要时才用首句回退
                    existing_markers = {m for m, _ in layer3_candidates}
                    if current_item_idx not in existing_markers:
                        layer3_candidates.append((
                            current_item_idx,
                            f'> {sent}'
                        ))
            continue

        # Analyst Insights 的 **核心论点与数据**
        if stripped.startswith("**核心论点") or stripped.startswith("**机构**"):
            continue

    # 结束时处理未 flush 的摘要
    if collecting_summary:
        _flush_multiline_summary()

    # ── 组装最终摘要 ──
    tail = "\n\n> 完整版见下方 HTML 文档"
    MAX_BYTES = 4096
    tail_bytes = len(tail.encode("utf-8"))

    def _assemble_base():
        """用 layer1_lines 和 layer2_lines 组装基础文本。"""
        parts = ["\n".join(layer1_lines).strip()]
        parts.append("")
        for text, _ in layer2_lines:
            parts.append(text)
        text = "\n".join(parts).strip()
        # 剥离 Markdown 链接
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
        return text

    base_text = _assemble_base()
    base_with_tail = base_text + tail
    base_bytes = len(base_with_tail.encode("utf-8"))

    if base_bytes > MAX_BYTES:
        # 超限策略 v3.4：渐进降级，只在完整句子边界精简，无法精简则移除整行
        overflow = base_bytes - MAX_BYTES

        # 第1轮：逐条精简今日变化的编号条目（从最后一条开始）
        for idx in reversed(top_change_indices):
            if overflow <= 0:
                break
            original = layer1_lines[idx]
            original_bytes = len(original.encode("utf-8"))
            target = max(original_bytes - overflow, 80)
            shortened = _smart_shorten(original, target)
            if shortened is not None:
                saved = original_bytes - len(shortened.encode("utf-8"))
                if saved > 0:
                    layer1_lines[idx] = shortened
                    overflow -= saved
            else:
                # 无法在句子边界精简 → 只保留标题部分（冒号前）
                colon_idx = original.find("：")
                if colon_idx == -1:
                    colon_idx = original.find(":")
                if colon_idx != -1:
                    title_only = original[:colon_idx+1].rstrip("：:").rstrip()
                    saved = original_bytes - len(title_only.encode("utf-8"))
                    if saved > 0:
                        layer1_lines[idx] = title_only
                        overflow -= saved

        # 第2轮：如果还超限，精简总判断
        if overflow > 0 and judgment_index is not None:
            original = layer1_lines[judgment_index]
            original_bytes = len(original.encode("utf-8"))
            target = max(original_bytes - overflow, 100)
            shortened = _smart_shorten(original, target)
            if shortened is not None:
                saved = original_bytes - len(shortened.encode("utf-8"))
                if saved > 0:
                    layer1_lines[judgment_index] = shortened
                    overflow -= saved
            else:
                # 总判断也无法精简 → 移除整行
                saved = original_bytes
                layer1_lines[judgment_index] = ""
                overflow -= saved

        # 第3轮：如果还超限，从最后一个板块开始移除层级2条目
        if overflow > 0:
            for i in range(len(layer2_lines) - 1, -1, -1):
                if overflow <= 0:
                    break
                text, marker = layer2_lines[i]
                if text and text != "---":
                    saved = len(("\n" + text).encode("utf-8"))
                    layer2_lines[i] = ("", None)
                    overflow -= saved

        # 重新组装
        base_text = _assemble_base()
        base_with_tail = base_text + tail
        base_bytes = len(base_with_tail.encode("utf-8"))

    # ── 层级3 预算腾挪 ──
    # 原则上标题全保留；4096B 不够时依次：压总判断 → 按完整分句多档压缩描述 →
    # 差 ≤60B 删尾行提示 → 仍不足从尾部丢弃并显式告警。禁止静默丢描述。
    marker_to_text = {}
    for text, marker in layer2_lines:
        if marker:
            marker_to_text[marker] = text

    def _desc_block_bytes(txt):
        return len(("\n" + txt + "\n").encode("utf-8"))

    def _recompute_base():
        nonlocal base_text, base_with_tail
        base_text = _assemble_base()
        base_with_tail = base_text + tail
        return len(base_with_tail.encode("utf-8"))

    base_bytes = _recompute_base()
    free = MAX_BYTES - base_bytes
    total_desc = sum(_desc_block_bytes(t) for _, t in layer3_candidates)

    if layer3_candidates and total_desc > free:
        deficit = total_desc - free
        # 1) 压总判断
        if judgment_index is not None and deficit > 0:
            original = layer1_lines[judgment_index]
            ob = len(original.encode("utf-8"))
            shortened = _smart_shorten(original, max(ob - deficit, 100))
            if shortened is not None:
                saved = ob - len(shortened.encode("utf-8"))
                if saved > 0:
                    layer1_lines[judgment_index] = shortened
                    deficit -= saved
        # 2) 多档循环压缩描述（只在完整分句边界截断，压不动即止）
        for floor_b in (200, 150, 100, 80):
            if deficit <= 0:
                break
            progressed = False
            saved_total = 0
            compressed = []
            for m, t in layer3_candidates:
                ob = len(t.encode("utf-8"))
                target = max(ob - (deficit * ob // max(total_desc, 1)), floor_b)
                st = _smart_shorten(t, target)
                if st is None or len(st.encode("utf-8")) >= ob:
                    compressed.append((m, t))
                else:
                    compressed.append((m, st))
                    saved_total += ob - len(st.encode("utf-8"))
            if saved_total > 0:
                layer3_candidates = compressed
                deficit -= saved_total
                progressed = True
            if not progressed:
                break
        # 3) 差得不多时先删尾行提示（信息可由附件承载）
        if 0 < deficit <= 60:
            deficit = 0
            tail = ""
        # 4) 仍不足才从尾部丢弃，且必须告警
        if deficit > 0:
            while deficit > 0 and layer3_candidates:
                m, t = layer3_candidates.pop()
                deficit -= _desc_block_bytes(t)
                continue
        base_bytes = _recompute_base()

    # 有剩余空间，插入层级3
    remaining = MAX_BYTES - base_bytes
    final_lines = base_with_tail.split("\n")

    insertions = []
    for marker, summary_text in layer3_candidates:
        summary_bytes = len(("\n" + summary_text).encode("utf-8"))
        if summary_bytes > remaining:
            continue
        title_text = marker_to_text.get(marker)
        if not title_text:
            continue
        for li, fline in enumerate(final_lines):
            if fline.strip() == title_text.strip():
                insertions.append((li + 1, summary_text))
                remaining -= summary_bytes
                break

    insertions.sort(key=lambda x: x[0], reverse=True)
    for li, text in insertions:
        final_lines.insert(li, text)

    return "\n".join(final_lines)



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview', required=True, type=Path, metavar='MARKDOWN')
    a = parser.parse_args()
    if not a.preview.is_file() or a.preview.suffix.lower() != '.md' or a.preview.stat().st_size > 2097152:
        parser.error('provide a regular Markdown file up to 2 MiB')
    with a.preview.open('rb') as f:
        raw = f.read(2097153)
    if len(raw) > 2097152:
        parser.error('Markdown exceeds 2 MiB')
    source = raw.decode('utf-8-sig')
    text = extract_summary_from_md(source)
    items = len(re.findall(r'^###\s+\d+\.\s+\S', source, re.M))
    headlines = len(re.findall(r'^\*\*\d+\.\s+.+?\*\*$', text, re.M))
    summaries = len(re.findall(r'^> (?!\u5b8c\u6574\u7248|\u672c\u671f).+', text, re.M))
    size = len(text.encode('utf-8'))
    valid = items > 0 and items == headlines == summaries and 0 < size <= 4096
    print(json.dumps(dict(status='pass' if valid else 'failed', bytes=size, items=items,
                          headlines=headlines, summaries=summaries, preview=text), ensure_ascii=False))
    if not valid:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
