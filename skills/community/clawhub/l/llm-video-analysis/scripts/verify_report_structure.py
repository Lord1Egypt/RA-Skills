#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告本地结构硬门禁

纯标准库、**不上网**。在 agent 写完 Markdown 报告后调用，直接读磁盘上的
报告文件（`sixpart_analysis_report.md` / `creative_report.md`）做本地结构判定：

- analysis 模式（--mode analysis）：六节是否齐全且顺序正确、各表表头列是否齐全、
  六维评分六个维度是否齐、结构拆解「段落」列有无「中段N」占位、是否误带
  「脚本类型与中段段落功能对照」参考表、各节是否非空。
- creative 模式（默认）：四节是否齐全且顺序正确、3 个方案
  （A/B/C）是否齐全、每方案五部分（创意概述/脚本/分镜表/拍摄准备清单/
  测试方案）是否齐全、各表表头列是否齐全、有无未替换的尖括号占位符。

用法:
    python3 verify_report_structure.py <report_md_path>              # 默认 creative
    python3 verify_report_structure.py --mode analysis <report_md_path>
    # 或从 stdin 读：
    cat 报告文件 | python3 verify_report_structure.py -

stdout 输出（始终输出，供 agent 解析）:
    === WX_REPORT_STRUCTURE_START ===
    { "ok": true|false, "section_count": N, "missing_sections": [...],
      "missing_columns": {"结构拆解": [...], ...},
      "missing_dimensions": [...], "issues": [...],
      "file_stats": {"line_count": N, "char_count": N, "tail_preview": "..."} }
    === WX_REPORT_STRUCTURE_END ===

`file_stats` 为文件规模统计（行数/字符数/尾部 40 字符预览），用于替代门禁通过后的
Read/tail 重读：`ok=true` + `line_count`/`char_count` 正常 + `tail_preview` 完整收尾
即终验，agent 无需再读盘确认。

退出码:
    0   结构达标（ok=true）
    12  结构不达标（ok=false）——agent 须按 missing_*/issues 补写后重跑
    2   输入错误 / 文件不存在 / 读取失败
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

RESULT_START = "=== WX_REPORT_STRUCTURE_START ==="
RESULT_END = "=== WX_REPORT_STRUCTURE_END ==="

# 六节固定标题（## 级、文字本身，不带 Part 前缀），顺序固定。
SECTION_TITLES = [
    "基本信息",
    "结构拆解",
    "内容归因分析",
    "六维评分",
    "总体评估",
    "标签",
]

# 六节表格必须保留模板原列名与顺序。
EXPECTED_COLUMNS = {
    "基本信息": ["字段", "内容"],
    "结构拆解": ["序号", "段落", "起始秒", "结束秒", "段落功能",
               "Hook/CTA 类型", "台词/画面", "备注"],
    "内容归因分析": ["排序", "层", "因素", "详细描述", "贡献度"],
    "六维评分": ["维度", "评分", "节奏证据", "评分理由", "改进建议"],
}

# 六维评分固定行与顺序，评分值可为合法数字或明确未知/不适用。
EXPECTED_DIMENSIONS = [
    "Hook 强度", "信息密度", "节奏控制", "产品展示", "情绪曲线", "转化引导",
]
ANALYSIS_BASIC_ROWS = ["视频ID", "标题", "作者", "行业", "目的", "视频时长", "分辨率", "编码"]
ANALYSIS_ASSESSMENT_FIELDS = ["总体评分", "可复制性", "亮点/问题 1", "亮点/问题 2", "亮点/问题 3", "首要改进"]
ANALYSIS_ATTRIBUTION_FIELDS = ["一句话总结", "可借鉴的策略", "不适用的场景"]

# 禁止出现在报告中的参考表标题（模板注明「不输出到报告」）。
FORBIDDEN_REFERENCE_HEADING = "脚本类型与中段段落功能对照"

# 「段落」列禁止的占位：中段1 / 中段2 / 中段N …
MIDFRAME_PLACEHOLDER_RE = re.compile(r"中段\s*[0-9一二三四五六七八九十Nn]")

# ============ creative 模式（可拍摄创意方案模板）============

# 四节固定标题（## 级），顺序固定。
CREATIVE_SECTION_TITLES = [
    "源视频分析",
    "创意方案",
    "通用拍摄与运营建议",
    "总结",
]

# 3 个方案标题（### 级，如「### 方案 A：与美甲师的心理战」）。
CREATIVE_SCHEME_LETTERS = ["A", "B", "C"]

# 每个方案必须包含的五部分（#### 级，按文字匹配，如「#### 2.1 创意概述」）。
CREATIVE_PART_TITLES = [
    "创意概述",
    "脚本",
    "分镜表",
    "拍摄准备清单",
    "测试方案",
]

# 创意表格必须逐列保留模板原列名和顺序。
CREATIVE_EXPECTED_COLUMNS = {
    "创意概述": ["项目", "内容"],
    "脚本": ["时间", "场景", "人物/动作", "台词（字幕）"],
    "分镜表": ["镜号", "时间", "景别", "画面内容", "运镜", "声音/字幕"],
    "拍摄准备清单": ["类别", "具体物品"],
    "测试方案": ["测试项", "A 版", "B 版", "观测指标", "决策标准"],
}

# 源视频分析 / 运营建议节的必含子标题（### 级，按文字匹配）。
CREATIVE_OPS_REQUIRED_HEADINGS = ["执行优先级", "拍摄通用原则", "发布与测试节奏", "关键数据指标"]

# 未替换的占位符：任何残留尖括号 <…> 都视为没写完整（<br>/<br/> 等合法换行标记除外）。
# 负向先行断言 (?!\s*[0-9０-９])：排除「<10%」「<3 个百分点」「< 10%」这类比较表达式
# （< 后紧跟数字），避免把自然语言阈值误判为占位符（如「完播率 <10% 则切短版；… >」）。
PLACEHOLDER_TAG_RE = re.compile(r"<(?!br\s*/?>)(?!\s*[0-9０-９])[^<>]{1,30}>")
CREATIVE_PLACEHOLDER_TAG_RE = re.compile(r"<(?!br\s*/?>)(?!\s*[0-9０-９])[^<>\r\n]+>")


def _file_stats(content: str) -> dict:
    """文件规模统计：供 agent 一次性确认「写完整 + 未截断」，替代门禁后的 Read/tail 重读。

    - line_count / char_count：文件行数与字符数，异常小说明可能只写了半份；
    - tail_preview：文件尾部（去空白后 40 字符）预览，确认以完整收尾而非半句截断。
    """
    lines = content.splitlines()
    tail = re.sub(r"\s+", "", content)[-40:]
    return {
        "line_count": len(lines),
        "char_count": len(content),
        "tail_preview": tail,
    }


def log(msg: str) -> None:
    print(f"[verify_report_structure] {msg}", file=sys.stderr, flush=True)


def emit(payload: dict) -> None:
    print(RESULT_START, flush=True)
    # Windows pipes may use a legacy code page. Escapes preserve the JSON text.
    ascii_output = (sys.stdout.encoding or "").lower() not in {"utf-8", "utf8"}
    print(json.dumps(payload, ensure_ascii=ascii_output, indent=2), flush=True)
    print(RESULT_END, flush=True)


def _norm(s: str) -> str:
    """归一化单元格/标题文本用于匹配：去空白、转小写、统一分隔符。

    把 `·` `/` `／` 都标准化为 `/`，并把所有空白去掉，这样
    `Hook/CTA 类型` / `Hook·CTA 类型` / `Hook / CTA 类型` 都能命中
    预期 `hook/cta类型`；`Hook 强度` / `Hook强度` 都能命中 `hook强度`。
    """
    if not s:
        return ""
    s = s.replace("·", "/").replace("／", "/")
    s = s.lower()
    s = re.sub(r"\s+", "", s)
    return s


def read_content(src: str) -> "str | None":
    if src == "-":
        try:
            return sys.stdin.read()
        except Exception as e:  # noqa: BLE001
            log(f"读取 stdin 失败：{e}")
            return None
    p = Path(src).expanduser()
    if not p.exists() or not p.is_file():
        log(f"报告文件不存在：{p}")
        return None
    try:
        return p.read_text("utf-8")
    except Exception as e:  # noqa: BLE001
        log(f"读取报告文件失败：{e}")
        return None


def _section_heading_re(title: str) -> re.Pattern:
    # 匹配 `## 基本信息` 这样的二级标题行（行首可有空格，行尾可有空白）。
    # 兼容 creative 模板的 `## 一、源视频分析` 中文序号前缀。
    # 用 [^\S\n]* 而非 \s*：避免空白跨越换行，导致 .start() 指向标题前的 \n。
    return re.compile(
        rf"^[^\S\n]*##[^\S\n]+(?:[一二三四五六七八九十]+、)?{re.escape(title)}[^\S\n]*$",
        re.MULTILINE,
    )


def _split_table_rows(block: str) -> list[list[str]]:
    """从一节文本里抽出所有表格行的单元格列表（已 strip）。

    跳过分隔行（|---|）。返回行列表，每行是单元格文本列表。
    """
    rows = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|") or not line.rstrip().endswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        # 分隔行：所有单元格只含 -、:、空格
        if all(re.fullmatch(r"[\s:\-]*", c) for c in cells):
            continue
        rows.append(cells)
    return rows


def _find_sections(content: str, titles: "list[str] | None" = None) -> dict:
    """返回 {标题: 起始位置}；同时返回全文按二级标题切分的内容块。"""
    positions = {}
    for title in (titles or SECTION_TITLES):
        m = _section_heading_re(title).search(content)
        if m:
            positions[title] = m.start()
    return positions


def _section_block(content: str, positions: dict, title: str) -> str:
    """取某节标题之后到下一个 ## 标题之前的文本。"""
    start = positions[title]
    # 跳过标题行本身
    after = content[start:]
    nl = after.find("\n")
    body = after[nl + 1:] if nl != -1 else ""
    # 找下一个 ## 标题（[^\S\n]* 限制不跨行）
    m = re.search(r"^[^\S\n]*##[^\S\n]+\S", body, re.MULTILINE)
    if m:
        body = body[:m.start()]
    return body


def _analysis_text(value: str) -> str:
    """Inspect visible inline content without changing the stored report."""
    return re.sub(r"\*\*|__|`|<br\s*/?>", "", value).strip()


def _analysis_filled(value: str) -> bool:
    return _analysis_text(value) not in {"", "…", "...", "—", "-", "待填写", "待补充"}


def _analysis_unknown(value: str) -> bool:
    """Unknown facts are explicit states, never implicit numeric zeroes."""
    text = _analysis_text(value).strip("[]【】")
    if re.fullmatch(r"(?:未知|不适用|无法确定|无法判断|无法评分|未提供|unknown|n/a)(?:[（(].*[）)]|[，：:].*)?", text, re.IGNORECASE):
        return True
    return text.startswith("本视频") and text.endswith("不适用")


def _analysis_interval(value: str) -> tuple[float, float] | None:
    text = _analysis_text(value).replace("[推断]", "").strip().removesuffix("秒").strip()
    match = re.fullmatch(r"(\d+(?:\.\d+)?)(?:\s*[–—~～至-]\s*(\d+(?:\.\d+)?))?", text)
    if match is None:
        return None
    start = float(match[1])
    end = float(match[2]) if match[2] is not None else start
    return (start, end) if math.isfinite(start) and math.isfinite(end) and start <= end else None


def _analysis_duration(value: str) -> float | None:
    text = _analysis_text(value).replace("[推断]", "").strip()
    if re.fullmatch(r"\d+:\d{2}(?::\d{2}(?:\.\d+)?)?", text) is None:
        return None
    parts = [float(part) for part in text.split(":")]
    if not all(math.isfinite(part) for part in parts) or any(part >= 60 for part in parts[1:]):
        return None
    return sum(part * 60 ** index for index, part in enumerate(reversed(parts)))


def _analysis_score(value: str, maximum: int) -> bool:
    text = _analysis_text(value)
    if _analysis_unknown(text):
        return True
    numerator, separator, denominator = text.partition("/")
    if separator and _analysis_unknown(numerator) and re.fullmatch(rf"{maximum}(?:\s*[（(].*[）)])?", denominator):
        return True
    match = re.fullmatch(rf"(\d+(?:\.\d+)?)\s*/\s*{maximum}(?:\s*[（(].*[）)]|\s*\[推断\])?", text)
    return match is not None and math.isfinite(float(match[1])) and float(match[1]) <= maximum


def _analysis_table(block: str, columns: list[str], name: str) -> tuple[list[list[str]], list[str]]:
    tables = _creative_tables(block)
    if len(tables) != 1:
        return [], [f"「{name}」必须保留一张完整模板表格"]
    rows = tables[0]
    # GFM pads a omitted final cell. Only the template's optional advice column
    # may use this representation; all other missing cells remain invalid.
    if name == "六维评分":
        rows = [row + [""] if index >= 2 and len(row) == len(columns) - 1 else row for index, row in enumerate(rows)]
    issues: list[str] = []
    if rows[0] != columns:
        issues.append(f"「{name}」表头列名、列数或列序与模板不一致")
    if len(rows) < 3:
        issues.append(f"「{name}」表格缺少实际数据行")
    if any(len(row) != len(columns) for row in rows):
        issues.append(f"「{name}」表格行的列数与模板不一致")
    if issues:
        return [], issues
    for row in rows[2:]:
        for index, cell in enumerate(row):
            # The template permits blank improvement advice and explicit dashes
            # for middle Hook/CTA types and scoring rhythm evidence only.
            if name == "六维评分" and index == 4:
                continue
            if (name == "六维评分" and index == 2 or name == "结构拆解" and index == 5) and _analysis_text(cell) == "—":
                continue
            if not _analysis_filled(cell):
                issues.append(f"「{name}」表格含未填写的必需内容")
                break
    return rows[2:], issues


def _analysis_fields(block: str, labels: list[str], name: str) -> tuple[dict[str, str], list[str]]:
    matches = re.findall(r"^[-*+][ \t]+\*\*([^*\n]+)\*\*[：:][ \t]*(.*)$", block, re.MULTILINE)
    if [label for label, _ in matches] != labels:
        return {}, [f"「{name}」固定字段缺失、改名、新增或顺序错误"]
    values = dict(matches)
    if any(not _analysis_filled(value) for value in values.values()):
        return values, [f"「{name}」固定字段内容未填写"]
    return values, []


def _analysis_structure_issues(rows: list[list[str]], block: str, duration: float | None) -> list[str]:
    issues: list[str] = []
    if not re.search(r"^\*\*脚本类型\*\*[：:][ \t]*\S.+$", block, re.MULTILINE):
        issues.append("「结构拆解」缺少实际脚本类型")
    evidence = re.search(r"^\*\*判断依据\*\*[：:][ \t]*\n([\s\S]*?)(?=\n>|\n\||\Z)", block, re.MULTILINE)
    if evidence is None or not re.search(r"^[-*+][ \t]+\S.+$", evidence[1], re.MULTILINE):
        issues.append("「结构拆解」缺少列表形式的判断依据")
    if not rows:
        return issues
    if _analysis_text(rows[0][1]) != "Hook 段" or _analysis_text(rows[-1][1]) != "CTA 段":
        issues.append("「结构拆解」须保留首个 Hook 段和末个 CTA 段")
    expected = [str(index) for index in range(1, len(rows))] + ["末"]
    if [_analysis_text(row[0]) for row in rows] != expected:
        issues.append("「结构拆解」序号必须连续并以末段收尾")
    previous: tuple[float, float] | None = None
    for index, row in enumerate(rows):
        if MIDFRAME_PLACEHOLDER_RE.search(_analysis_text(row[1])):
            issues.append("「结构拆解」段落名仍含中段序号占位符")
        start = _analysis_interval(row[2])
        end = _analysis_interval(row[3])
        if start is None and not _analysis_unknown(row[2]) or end is None and not _analysis_unknown(row[3]):
            issues.append("「结构拆解」时间必须为非负秒数、标注推断的区间或明确未知")
        if start is not None and end is not None and start[0] > end[1]:
            issues.append("「结构拆解」起始秒不得晚于结束秒")
        if index == 0 and start is not None and start[0] != 0:
            issues.append("「结构拆解」须从视频起点开始")
        if previous is not None and start is not None and (previous[1] < start[0] - 1e-6 or start[1] < previous[0] - 1e-6):
            issues.append("「结构拆解」时间范围存在缺口或重叠")
        if duration is not None:
            if any(interval is not None and interval[1] > duration + 1e-6 for interval in [start, end]):
                issues.append("「结构拆解」时间超出已知视频时长")
            if index == len(rows) - 1 and end is not None and not end[0] <= duration <= end[1]:
                issues.append("「结构拆解」末段须覆盖已知视频结尾")
        previous = end
    return issues


def _frame_evidence_issues(rows: list[list[str]], observed: dict[int, float]) -> list[str]:
    issues: list[str] = []
    for index, row in enumerate(rows, start=1):
        if len(row) != 8:
            continue  # The table validator already reports malformed rows.
        start, end = _analysis_interval(row[2]), _analysis_interval(row[3])
        refs = re.findall(r"\[帧 (\d+) @ (\d+(?:\.\d+)?)s\]", row[7])
        if not refs:
            issues.append(f"结构拆解第 {index} 行备注缺少 [帧 N @ Ts] 观察引用")
            continue
        for frame, seconds in refs:
            timestamp = float(seconds)
            if (observed.get(int(frame)) != timestamp or start is None or end is None
                    or not start[0] <= timestamp <= end[1]):
                issues.append(f"结构拆解第 {index} 行的帧 {frame} 与观察时间或段落范围不符")
    return issues


def _read_observed_times(path: Path) -> dict[int, float]:
    with path.open("rb") as stream:
        data = stream.read(1_048_577)
    if len(data) > 1_048_576:
        raise ValueError
    records = json.loads(data)
    if not isinstance(records, list) or not 1 <= len(records) <= 1600:
        raise ValueError
    times: dict[int, float] = {}
    for item in records:
        frame, seconds = item["frame"], item["seconds"]
        if (type(frame) is not int or not 1 <= frame <= 1600 or frame in times
                or type(seconds) not in (float, int) or not math.isfinite(seconds) or seconds < 0):
            raise ValueError
        times[frame] = seconds
    return times


def verify(content: str, *, observed_times: dict[int, float] | None = None) -> dict[str, object]:
    """Validate the complete six-section artifact without echoing model content."""
    missing_sections: list[str] = []
    missing_columns: dict[str, list[str]] = {}
    missing_dimensions: list[str] = []
    issues: list[str] = []
    headings = list(re.finditer(r"^[ \t]{0,3}(#{1,6})[ \t]+([^\n]+?)\s*$", content, re.MULTILINE))
    actual = [(len(match[1]), match[2].strip()) for match in headings]
    if not actual or actual[0][0] != 1 or not re.fullmatch(r"视频拆解报告：.+", actual[0][1]):
        issues.append("报告主标题与六节模板不一致")
    if len(actual) != 7 or actual[1:] != [(2, title) for title in SECTION_TITLES]:
        issues.append("六节标题文字、层级、数量或顺序与模板不一致")
    lines = content.splitlines()
    for index, line in enumerate(lines[1:], start=1):
        if re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*", line):
            previous_line = lines[index - 1].strip()
            if previous_line and not re.match(r"(?:\||>|#{1,6}\s|[-+*]\s|\d+[.)]\s)", previous_line):
                issues.append("六节报告不得增添Setext标题")
                break
    if re.search(r"^[ \t]*(```|~~~)", content, re.MULTILINE):
        issues.append("六节报告不得把模板包在代码块中")
    blocks: dict[str, str] = {}
    for title in SECTION_TITLES:
        matches = [index for index, item in enumerate(actual) if item == (2, title)]
        if len(matches) != 1:
            missing_sections.append(title)
            continue
        index = matches[0]
        end = headings[index + 1].start() if index + 1 < len(headings) else len(content)
        blocks[title] = content[headings[index].end():end].strip()
        if not blocks[title]:
            issues.append(f"「{title}」内容为空")
    tables: dict[str, list[list[str]]] = {}
    for name, columns in EXPECTED_COLUMNS.items():
        if name in blocks:
            rows, table_issues = _analysis_table(blocks[name], columns, name)
            tables[name] = rows
            if table_issues:
                missing_columns[name] = table_issues
                issues.extend(table_issues)
    if len(_creative_tables(content)) != len(EXPECTED_COLUMNS):
        issues.append("六节报告必须保留模板规定的四张表格，不得增删或改成列表")
    duration: float | None = None
    basic = tables.get("基本信息", [])
    if basic:
        if [_analysis_text(row[0]) for row in basic] != ANALYSIS_BASIC_ROWS:
            issues.append("「基本信息」固定字段缺失、改名、新增或顺序错误")
        values = {_analysis_text(row[0]): row[1] for row in basic}
        if "视频时长" in values:
            duration = _analysis_duration(values["视频时长"])
            if duration is None and not _analysis_unknown(values["视频时长"]):
                issues.append("「基本信息」视频时长格式无效")
    if "结构拆解" in blocks:
        issues.extend(_analysis_structure_issues(tables.get("结构拆解", []), blocks["结构拆解"], duration))
    if observed_times is not None:
        issues.extend(_frame_evidence_issues(tables.get("结构拆解", []), observed_times))
    if "内容归因分析" in blocks:
        _, field_issues = _analysis_fields(blocks["内容归因分析"], ANALYSIS_ATTRIBUTION_FIELDS, "内容归因分析")
        issues.extend(field_issues)
        for row in tables.get("内容归因分析", []):
            if _analysis_text(row[4]) not in {"高", "中", "低"} and not _analysis_unknown(row[4]):
                issues.append("「内容归因分析」贡献度须为高、中、低或明确未知")
    dimensions = tables.get("六维评分", [])
    if dimensions:
        labels = [_analysis_text(row[0]) for row in dimensions]
        missing_dimensions = [label for label in EXPECTED_DIMENSIONS if label not in labels]
        if labels != EXPECTED_DIMENSIONS:
            issues.append("「六维评分」六个维度须按模板原行名和顺序保留")
        if any(not _analysis_score(row[1], 10) for row in dimensions):
            issues.append("「六维评分」评分须为 0–10/10 或明确未知、不适用")
    if "总体评估" in blocks:
        values, field_issues = _analysis_fields(blocks["总体评估"], ANALYSIS_ASSESSMENT_FIELDS, "总体评估")
        issues.extend(field_issues)
        if "总体评分" in values and not _analysis_score(values["总体评分"], 100):
            issues.append("「总体评估」总体评分须为 0–100/100 或明确未知")
        if "可复制性" in values and not _analysis_unknown(values["可复制性"]):
            match = re.fullmatch(r"([1-5])(?:\s*[（(]★{1,5}[）)])?", _analysis_text(values["可复制性"]))
            if match is None:
                issues.append("「总体评估」可复制性须为 1–5 或明确未知")
    if "标签" in blocks:
        tags = blocks["标签"].split("·")
        if len(tags) != 3 or any(not _analysis_filled(tag) for tag in tags):
            issues.append("「标签」须填写行业、脚本类型和主题关键词")
    if CREATIVE_PLACEHOLDER_TAG_RE.search(content):
        issues.append("残留未替换占位符")
    if FORBIDDEN_REFERENCE_HEADING in content:
        issues.append("报告中误带脚本类型与中段段落功能对照参考表")
    return {
        "ok": not (missing_sections or missing_columns or missing_dimensions or issues),
        "section_count": len(blocks),
        "missing_sections": missing_sections,
        "missing_columns": missing_columns,
        "missing_dimensions": missing_dimensions,
        "issues": list(dict.fromkeys(issues)),
    }


# ---------- creative 模式 ----------


def _creative_heading_specs() -> list[tuple[int, str, str]]:
    """模板标题的完整顺序；仅视频 ID、方案主题和脚本时长可替换。"""
    specs = [
        (1, r"视频 .+ 研究与可直接拍摄创意方案", "报告标题"),
        (2, re.escape("源视频分析"), "源视频分析"),
        (3, re.escape("1.1 叙事结构拆解"), "叙事结构拆解"),
        (3, re.escape("1.2 可直接复用的爆款公式"), "可直接复用的爆款公式"),
        (2, re.escape("创意方案"), "创意方案"),
    ]
    for scheme_index, letter in enumerate(CREATIVE_SCHEME_LETTERS):
        specs.append((3, rf"方案 {letter}：.+", f"方案 {letter}"))
        for part_index, part in enumerate(CREATIVE_PART_TITLES, start=1):
            number = scheme_index * 5 + part_index
            heading = re.escape(f"2.{number} {part}")
            if part == "脚本":
                heading += r"（约 .+ 秒）"
            specs.append((4, heading, f"方案 {letter}·{part}"))
    specs.append((2, re.escape("通用拍摄与运营建议"), "通用拍摄与运营建议"))
    for index, part in enumerate(CREATIVE_OPS_REQUIRED_HEADINGS, start=1):
        specs.append((3, re.escape(f"3.{index} {part}"), part))
    specs.append((2, re.escape("总结"), "总结"))
    return specs


def _creative_row(line: str) -> tuple[list[str], bool]:
    """按 GFM 解析可选左右边界，转义竖线留在单元格内容中。"""
    line = line.strip()
    cells: list[str] = []
    start = 0
    index = 0
    while index < len(line):
        if line[index] == "\\" and index + 1 < len(line):
            index += 2
            continue
        if line[index] == "|":
            cells.append(line[start:index].strip())
            start = index + 1
        index += 1
    cells.append(line[start:].strip())
    has_pipe = len(cells) > 1
    if len(cells) > 1 and not cells[0]:
        cells = cells[1:]
    if len(cells) > 1 and not cells[-1]:
        cells = cells[:-1]
    return cells, has_pipe


def _creative_tables(block: str) -> list[list[list[str]]]:
    """用表头/分隔行识别 GFM 表，不能静默忽略无边界或列数不足的行。"""
    tables: list[list[list[str]]] = []
    lines = block.splitlines()
    index = 0
    while index + 1 < len(lines):
        header, header_has_pipe = _creative_row(lines[index])
        separator, separator_has_pipe = _creative_row(lines[index + 1])
        if not (header_has_pipe or separator_has_pipe) or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in separator):
            index += 1
            continue
        rows = [header, separator]
        index += 2
        while index < len(lines) and lines[index].strip():
            # 下一块标题/列表/引用结束表；普通文本行仍可能是 GFM 的单列数据行。
            if re.match(r"^[ \t]{0,3}(?:#{1,6}[ \t]|>[ \t]|[-*+][ \t]|\d+\.[ \t]|`{3}|~{3}|-{3,}$)", lines[index]):
                break
            rows.append(_creative_row(lines[index])[0])
            index += 1
        tables.append(rows)
    return tables


def _creative_table_issues(
    block: str, columns: list[str], name: str, required_rows: list[str] | None = None,
) -> list[str]:
    """要求一张表、原列名/列序/固定行、非空数据行和一致列数。"""
    tables = _creative_tables(block)
    if len(tables) != 1:
        return [f"「{name}」必须保留一张完整模板表格"]
    rows = tables[0]
    issues: list[str] = []
    if rows[0] != columns:
        issues.append(f"「{name}」表头列名、列数或列序与模板不一致")
    if len(rows) < 3:
        issues.append(f"「{name}」表格缺少非空数据行")
    if len(rows) < 2 or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in rows[1]):
        issues.append(f"「{name}」表格缺少合法分隔行")
    if any(len(row) != len(columns) for row in rows):
        issues.append(f"「{name}」表格行的列数与模板不一致")
    if any(not cell for row in rows[2:] for cell in row):
        issues.append(f"「{name}」表格含空单元格（未知内容须明确标注未知）")
    if required_rows is not None:
        labels = [re.sub(r"\*\*", "", row[0]).strip() for row in rows[2:] if row]
        if labels != required_rows:
            issues.append(f"「{name}」表格固定行缺失、改名、新增或顺序错误")
    return issues


def verify_creative(content: str) -> dict:
    missing_sections: list[str] = []
    missing_columns: dict[str, list[str]] = {}
    issues: list[str] = []
    specs = _creative_heading_specs()
    headings = list(re.finditer(r"^[ \t]{0,3}(#{1,6})[ \t]+([^\n]+?)\s*$", content, re.MULTILINE))
    positions: dict[str, int] = {}
    blocks: dict[str, str] = {}
    expected_order: list[int] = []
    for level, pattern, name in specs:
        matches = [(index, heading) for index, heading in enumerate(headings)
                   if len(heading.group(1)) == level and re.fullmatch(pattern, heading.group(2).strip())]
        if len(matches) != 1:
            missing_sections.append(name)
            continue
        index, heading = matches[0]
        expected_order.append(index)
        positions[name] = heading.start()
        end = headings[index + 1].start() if index + 1 < len(headings) else len(content)
        blocks[name] = content[heading.end():end].strip()
    if len(headings) != len(specs) or expected_order != list(range(len(specs))):
        issues.append("标题文字、层级、数量或顺序与创意模板不一致")
    if re.search(r"^[ \t]*(```|~~~)", content, re.MULTILINE):
        issues.append("创意报告不得把模板包在代码块中")

    table_columns = {
        "源视频分析": ["项目", "内容"],
        "可直接复用的爆款公式": ["元素", "具体做法"],
        "执行优先级": ["优先级", "方案", "理由"],
        "发布与测试节奏": ["阶段", "动作", "时间"],
        "关键数据指标": ["指标", "合格线", "优秀线"],
    }
    for letter in CREATIVE_SCHEME_LETTERS:
        for part, columns in CREATIVE_EXPECTED_COLUMNS.items():
            table_columns[f"方案 {letter}·{part}"] = columns
    required_rows = {
        "源视频分析": ["文件", "标题", "时长", "分辨率", "帧率", "类型", "场景数", "出镜/角色"],
        "执行优先级": ["P0", "P1", "P2"],
        "发布与测试节奏": ["第 1 天", "第 2–3 天", "第 4 天", "第 7 天"],
        "关键数据指标": ["3 秒完播率", "完播率", "点赞率", "评论率", "转发率"],
    }
    for letter in CREATIVE_SCHEME_LETTERS:
        required_rows[f"方案 {letter}·创意概述"] = ["创意名称", "一句话卖点", "核心创意", "目标平台", "目标人群", "情绪曲线"]
        required_rows[f"方案 {letter}·拍摄准备清单"] = ["场地", "出镜/演员", "服装/道具", "设备", "后期"]
    for name, columns in table_columns.items():
        if name in blocks:
            table_issues = _creative_table_issues(blocks[name], columns, name, required_rows.get(name))
            if table_issues:
                missing_columns[name] = table_issues
                issues.extend(table_issues)
    if len(_creative_tables(content)) != len(table_columns):
        issues.append("创意报告必须保留模板规定的 20 张表格，不得增删或改成列表")
    if "叙事结构拆解" in blocks:
        narrative_items = re.findall(r"^\d+\.[ \t]+\S.+$", blocks["叙事结构拆解"], re.MULTILINE)
        if len(narrative_items) < 4:
            issues.append("叙事结构拆解至少需要四个实际段落")
    for name in ["叙事结构拆解", "拍摄通用原则", "总结"]:
        if name in blocks and not blocks[name]:
            issues.append(f"「{name}」内容为空")
    if "总结" in blocks and len(re.sub(r"[`\s·]", "", blocks["总结"])) < 20:
        issues.append("「总结」节内容疑似被截断（篇幅过短，可能停在半句）")
    if CREATIVE_PLACEHOLDER_TAG_RE.search(content):
        issues.append("残留未替换占位符")
    return {
        "ok": not (missing_sections or missing_columns or issues),
        "section_count": sum(title in positions for title in CREATIVE_SECTION_TITLES),
        "missing_sections": missing_sections,
        "missing_columns": missing_columns,
        "missing_dimensions": [],
        "issues": issues,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="报告本地结构硬门禁（不达标退出码 12）")
    ap.add_argument("report", help="报告 Markdown 文件路径，或 '-' 从 stdin 读取")
    ap.add_argument("--mode", choices=["analysis", "creative"], default="creative",
                    help="报告模式：creative=可拍摄创意方案报告（默认）；analysis=六节拆解报告（用户明确要求时）")
    ap.add_argument("--observations", type=Path, help="本地拆解报告的帧观察 JSON，用于核对段落引用")
    args = ap.parse_args()
    observed_times = None
    if args.observations is not None:
        if args.mode != "analysis":
            ap.error("--observations requires --mode analysis")
        try:
            observed_times = _read_observed_times(args.observations)
        except (OSError, ValueError, KeyError, TypeError, OverflowError):
            emit({"ok": False, "issues": ["观察文件不可读或帧时间无效"]})
            return 2

    content = read_content(args.report)
    default_missing = CREATIVE_SECTION_TITLES[:] if args.mode == "creative" else SECTION_TITLES[:]
    if content is None:
        emit({"ok": False, "section_count": 0, "missing_sections": default_missing,
              "missing_columns": {}, "missing_dimensions": [],
              "issues": ["报告文件不存在或读取失败"]})
        return 2
    if not content.strip():
        emit({"ok": False, "section_count": 0, "missing_sections": default_missing,
              "missing_columns": {}, "missing_dimensions": [],
              "issues": ["报告内容为空"]})
        return 12

    result = verify_creative(content) if args.mode == "creative" else verify(content, observed_times=observed_times)
    result["file_stats"] = _file_stats(content)
    emit(result)
    return 0 if result["ok"] else 12


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        log(f"内部异常：{e}")
        emit({"ok": False, "section_count": 0, "missing_sections": SECTION_TITLES[:],
              "missing_columns": {}, "missing_dimensions": [],
              "issues": [f"unexpected: {e}"]})
        sys.exit(12)
