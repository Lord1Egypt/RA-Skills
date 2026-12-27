#!/usr/bin/env python3
"""Plan 一致性检查器（Python 标准库，零第三方依赖）。

子命令：
  check <plan.md|.plan-runner 目录|-> [--json] [--strict-only]
                                              只读检查，绝不修改文件；--strict-only 只检查含 STRICT_TAG 标记的 Plan（供 Hook/Harness 使用）
  refresh-hash <plan.md> [--json]               在非哈希检查与任务覆盖检查全部通过后，仅刷新 Prompt 元数据中的契约哈希

退出码：0 通过（可有 warning）；1 存在 error；2 参数或 IO 错误。
规则编号（稳定契约，只新增不改义）：
  PR001 结构无法解析（缺审核总表或执行清单、表头缺列、行列数不符、Prompt 区块存在但无代码块）
  PR002 状态值非法（含状态单元格带括号说明、文件头状态混入任务 ID）
  PR003 状态多源或标识重复（详情内写状态行、ID 重复、Prompt 区块重复、常规模式嵌套复选框）
  PR004 Prompt 契约哈希缺失或与当前（契约视图 + Prompt 正文）不一致
  PR005 已批准/已完成项仍有未收敛的「待选门禁」
  PR006 正文出现手写的任务总数/批次/状态快照短语
  PR007 详情小节与总表对应错误（缺失/孤儿/标题不一致/分区错误/已否决或暂缓存档超过 4 行）
  PR008 文件所有权冲突（已批准并行任务写同一精确文件且无互相依赖；常规模式记 warning）
  PR009 完成态缺少验证证据
  PR010 跨文件与引用完整性（OVERVIEW 链接失效、依赖指向不存在的任务 ID）
  PR011 Prompt 正文遗漏当前有效任务 ID（refresh-hash 时强制阻断）
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

STRICT_TAG = "plan-runner: v0.5-strict"


def has_strict_tag(text: str) -> bool:
    return STRICT_TAG in text[:2500]


def is_strict_plan_path(path: Path) -> bool:
    return path.is_file() and path.suffix == ".md" and ".plan-runner" in path.parts


REVIEW_STATUSES = {"待审核", "已批准", "修改后再审", "暂缓", "已否决", "已完成"}
ACTIVE_STATUSES = {"待审核", "已批准", "修改后再审", "已完成"}
APPROVED_STATUSES = {"已批准", "已完成"}
HEADER_LIFECYCLE_STATUSES = {"方案中", "规划中", "执行中", "待复盘", "已归档"}
ITEM_ID_RE = re.compile(r"^[A-Z][A-Z0-9]*-\d+$")
HASH_RE = re.compile(r"契约哈希[：:]\s*`?([0-9a-f]{64})`?")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
CHECKBOX_RE = re.compile(r"^-\s*\[([ x~])\]\s+(\S+)(?:\s+(.*))?$")
INDENT_CHECKBOX_RE = re.compile(r"^\s+-\s*\[[ x~]\]")

SNAPSHOT_PATTERNS = [
    (re.compile(r"一次审完\s*\d+\s*项"), "禁止写死「一次审完 N 项」，数量由总表推导"),
    (re.compile(r"按下面[一二三四五六七八九十两\d]+批"), "禁止写死「按下面 N 批」且批次写死，改用表格批次列或编号列表"),
    (re.compile(r"全部编号均"), "禁止手写全量状态快照句（如「全部编号均未批准」），状态只看总表"),
    (re.compile(r"其余编号(?:待|均|一律)"), "禁止手写「其余编号…」快照句，未批准项以总表状态为准"),
    (re.compile(r"共\s*\d+\s*(?:项|个)(?:任务|审核项|编号)"), "禁止手写任务总数句，数量由总表推导"),
]


@dataclass
class Finding:
    code: str
    severity: str
    message: str
    line: int = 0
    file: str = ""

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "severity": self.severity,
            "file": self.file,
            "line": self.line,
            "message": self.message,
        }


@dataclass
class Section:
    level: int
    title: str
    start: int
    end: int
    parent: Optional[int] = None


@dataclass
class TaskInfo:
    id: str
    title: str
    status: str
    gate: str = "无"
    deps: str = "无"
    row_line: int = 0
    detail_title: str = ""
    detail_lines: list = field(default_factory=list)
    detail_line_no: int = 0
    detail_zone: str = ""  # 'active' | 'archive'
    files: set = field(default_factory=set)


def split_lines(text: str) -> list:
    return text.split("\n")


def fence_map(lines: list) -> list:
    """返回每行是否在围栏代码块内（含围栏行本身为 True）。"""
    inside = []
    open_marker = None
    for line in lines:
        m = FENCE_RE.match(line)
        if open_marker is None:
            if m:
                open_marker = (m.group(2)[0], len(m.group(2)))
                inside.append(True)
            else:
                inside.append(False)
        else:
            inside.append(True)
            if m and m.group(2)[0] == open_marker[0] and len(m.group(2)) >= open_marker[1] and not m.group(3).strip():
                open_marker = None
    return inside


def parse_sections(lines: list, fenced: list) -> list:
    sections = []
    stack = []
    for idx, line in enumerate(lines):
        if fenced[idx]:
            continue
        m = HEADING_RE.match(line)
        if not m:
            continue
        level = len(m.group(1))
        title = m.group(2).strip()
        while stack and sections[stack[-1]].level >= level:
            sections[stack.pop()].end = idx
        parent = stack[-1] if stack else None
        sec_idx = len(sections)
        sections.append(Section(level=level, title=title, start=idx, end=len(lines), parent=parent))
        stack.append(sec_idx)
    return sections


def find_sections(sections: list, predicate) -> list:
    return [s for s in sections if predicate(s.title)]


def section_content_lines(lines: list, fenced: list, sec: Section) -> list:
    """返回 (line_index, raw_line)，排除小节内的围栏代码块与标题行本身。"""
    out = []
    for idx in range(sec.start + 1, sec.end):
        if not fenced[idx]:
            out.append((idx, lines[idx]))
    return out


def strip_ticks(value: str) -> str:
    return value.strip().strip("`").strip()


def parse_table_row(line: str) -> list:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    parts = re.split(r"(?<!\\)\|", body)
    return [p.replace("\\|", "|").strip() for p in parts]


def is_separator_row(cells: list) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells)


def parse_first_table(lines: list, fenced: list, sec: Section) -> tuple:
    table_lines = [(idx, lines[idx]) for idx in range(sec.start + 1, sec.end) if not fenced[idx] and lines[idx].strip().startswith("|")]
    if len(table_lines) < 2:
        raise ValueError("未找到 Markdown 表格")
    header_idx, header_raw = table_lines[0]
    header = parse_table_row(header_raw)
    rows = []
    for idx, raw in table_lines[1:]:
        cells = parse_table_row(raw)
        if is_separator_row(cells):
            continue
        if len(cells) != len(header):
            raise ValueError(f"第 {idx + 1} 行表格列数（{len(cells)}）与表头（{len(header)}）不一致")
        rows.append((idx, dict(zip(header, cells))))
    return header, rows, header_idx


def split_list_cell(value: str) -> set:
    v = value.strip()
    if not v or v == "无":
        return set()
    items = re.split(r"[、,，\s]+", v)
    return {strip_ticks(x) for x in items if x and strip_ticks(x) != "无"}


def extract_files_from_lines(content_pairs: list) -> set:
    files = set()
    for _, line in content_pairs:
        m = re.match(r"^\s*-\s*涉及\s*[：:]\s*(.*)$", line)
        if not m:
            continue
        raw = m.group(1).strip()
        ticks = re.findall(r"`([^`]+)`", raw)
        candidates = ticks if ticks else re.split(r"[、,，\s]+", raw)
        for item in candidates:
            p = item.strip().strip("`").strip()
            if p and p not in {"无", "待补充", "待定"} and not any(ch in p for ch in "*<>") and "://" not in p:
                files.add(p)
    return files


def normalize_lines_for_hash(lines: list, exclude_record_lines: bool = True) -> list:
    out = []
    for line in lines:
        s = line.strip()
        if not s or HEADING_RE.match(s):
            continue
        if exclude_record_lines and re.match(r"^-\s*(决定记录|验证记录|进度记录|完成记录)\s*[：:]", s):
            continue
        out.append(s)
    return out


def normalize_prompt_body(body: str) -> str:
    return "\n".join(line.rstrip() for line in body.splitlines()).strip()


def compute_contract_hash(contract_view: dict, prompt_body: str) -> str:
    payload = json.dumps(contract_view, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    blob = payload + "\n---PROMPT---\n" + normalize_prompt_body(prompt_body)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def extract_prompt_block(lines: list, sec: Section) -> tuple:
    """返回 (body_text, body_start_idx, body_end_idx_exclusive, fence_start_idx)。找不到抛 ValueError。"""
    open_idx = None
    marker = None
    for idx in range(sec.start + 1, sec.end):
        m = FENCE_RE.match(lines[idx])
        if open_idx is None and m:
            open_idx = idx
            marker = (m.group(2)[0], len(m.group(2)))
            continue
        if open_idx is not None and m and m.group(2)[0] == marker[0] and len(m.group(2)) >= marker[1] and not m.group(3).strip():
            body = "\n".join(lines[open_idx + 1:idx])
            return body, open_idx + 1, idx, open_idx
    raise ValueError("Agent 执行 Prompt 区块内缺少完整的围栏代码块")


def id_mentioned_in_prompt(task_id: str, prompt_body: str) -> bool:
    if re.fullmatch(r"\d+", task_id):
        pattern = re.compile(r"(?<!\d)" + re.escape(task_id) + r"\.?(?=\s|$|[、，,。)）:：])", re.M)
    else:
        pattern = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(task_id) + r"(?![A-Za-z0-9_-])")
    return bool(pattern.search(prompt_body))


class PlanAnalysis:
    def __init__(self, text: str, file_label: str = "<plan>"):
        self.text = text
        self.file_label = file_label
        self.lines = split_lines(text)
        self.fenced = fence_map(self.lines)
        self.sections = parse_sections(self.lines, self.fenced)
        self.findings: list[Finding] = []
        self.mode = "unknown"
        self.tasks: dict[str, TaskInfo] = {}
        self.task_order: list[str] = []
        self.prompt_sec: Optional[Section] = None
        self.prompt_body: Optional[str] = None
        self.contract_hash: Optional[str] = None
        self.computed_hash: Optional[str] = None

    def add(self, code: str, severity: str, message: str, line: int = 0):
        self.findings.append(Finding(code=code, severity=severity, message=message, line=line, file=self.file_label))

    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "error")

    def warning_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "warning")

    def run(self, check_hash: bool = True):
        self._check_header_status()
        self._locate_prompt()
        has_review = bool(find_sections(self.sections, lambda t: t == "任务与审核总表"))
        checklist_secs = find_sections(self.sections, lambda t: t.startswith("执行清单"))
        if has_review:
            self.mode = "review"
            self._analyze_review(check_hash=check_hash)
        elif checklist_secs:
            self.mode = "checklist"
            self._analyze_checklist(checklist_secs[0], check_hash=check_hash)
        else:
            self.mode = "unknown"
            self.add("PR001", "error", "未找到 `## 任务与审核总表` 或 `## 执行清单（阶段 4）`", 1)
        self._check_snapshot_phrases()
        return self

    def _check_header_status(self):
        # 只扫描第一个二级标题之前的头部表格
        first_h2 = next((s.start for s in self.sections if s.level == 2), len(self.lines))
        for idx in range(first_h2):
            if self.fenced[idx] or not self.lines[idx].strip().startswith("|"):
                continue
            cells = parse_table_row(self.lines[idx])
            if len(cells) == 2 and cells[0] == "状态":
                val = cells[1]
                if re.search(r"\b[A-Z][A-Z0-9]*-\d+\b", val) or "全部编号" in val or "其余编号" in val:
                    self.add("PR002", "error", "文件头「状态」只允许写整体生命周期状态（方案中/规划中/执行中/待复盘/已归档，或审核计划整体结论），不得混入任务 ID 或逐任务状态摘要", idx + 1)

    def _locate_prompt(self):
        prompt_secs = find_sections(self.sections, lambda t: t.startswith("Agent 执行 Prompt"))
        if len(prompt_secs) > 1:
            self.add("PR003", "error", "存在多个 `## Agent 执行 Prompt` 区块，只允许一个", prompt_secs[1].start + 1)
        if not prompt_secs:
            return
        self.prompt_sec = prompt_secs[0]
        try:
            body, _, _, _ = extract_prompt_block(self.lines, self.prompt_sec)
            self.prompt_body = body
        except ValueError as e:
            self.add("PR001", "error", str(e), self.prompt_sec.start + 1)

    def _verify_prompt_hash(self, contract_view: dict, require_prompt: bool):
        self.computed_hash = None
        if self.prompt_sec is None or self.prompt_body is None:
            if require_prompt:
                self.add("PR004", "error", "存在已批准任务或已要求生成 Prompt，但未找到完整 `## Agent 执行 Prompt` 代码块", 1)
            return
        self.computed_hash = compute_contract_hash(contract_view, self.prompt_body)
        sec_lines = [self.lines[i] for i in range(self.prompt_sec.start + 1, self.prompt_sec.end) if not self.fenced[i]]
        hash_value = None
        for text in sec_lines:
            m = HASH_RE.search(text)
            if m:
                hash_value = m.group(1)
                break
        if hash_value is None:
            self.add("PR004", "error", "Prompt 元数据缺少 `契约哈希`，请整段生成 Prompt 后运行 refresh-hash 写入", self.prompt_sec.start + 1)
        elif hash_value != self.computed_hash:
            self.add("PR004", "error", "Plan 契约或 Prompt 正文在生成后发生变化，契约哈希不一致：必须整段重新生成 Prompt 代码块并运行 refresh-hash，禁止局部手改 Prompt 片段", self.prompt_sec.start + 1)

    def _check_snapshot_phrases(self):
        skip_start = self.prompt_sec.start if self.prompt_sec is not None else None
        skip_end = self.prompt_sec.end if self.prompt_sec is not None else None
        for idx, line in enumerate(self.lines):
            if self.fenced[idx]:
                continue
            if skip_start is not None and skip_start <= idx < skip_end:
                continue
            for pattern, advice in SNAPSHOT_PATTERNS:
                if pattern.search(line):
                    self.add("PR006", "error", advice, idx + 1)

    def _analyze_review(self, check_hash: bool):
        sec_list = find_sections(self.sections, lambda t: t == "任务与审核总表")
        sec = sec_list[0]
        try:
            _, rows, _ = parse_table_row_safe(self.lines, self.fenced, sec)
        except ValueError as e:
            self.add("PR001", "error", f"任务与审核总表解析失败：{e}", sec.start + 1)
            return

        required_cols = {"ID", "审核项", "状态", "待选门禁", "依赖"}
        header_set = set()
        for line_idx in range(sec.start + 1, sec.end):
            if not self.fenced[line_idx] and self.lines[line_idx].strip().startswith("|"):
                header_set = set(parse_table_row(self.lines[line_idx]))
                break
        missing_cols = required_cols - header_set
        if missing_cols:
            self.add("PR001", "error", f"审核总表缺少必需列：{'、'.join(sorted(missing_cols))}（要求表头 `| ID | 审核项 | 状态 | 待选门禁 | 依赖 |`）", sec.start + 1)
            return

        active_detail_sec = next(iter(find_sections(self.sections, lambda t: t == "审核项详情")), None)
        archive_sec = next(iter(find_sections(self.sections, lambda t: t == "暂缓与已否决存档")), None)
        zone_of_heading = {}
        detail_map = {}
        for h3 in [s for s in self.sections if s.level == 3]:
            if h3.parent is not None and self.sections[h3.parent] in (active_detail_sec, archive_sec):
                token = h3.title.split()[0] if h3.title.split() else ""
                zone = "active" if self.sections[h3.parent] is active_detail_sec else "archive"
                content_pairs = section_content_lines(self.lines, self.fenced, h3)
                detail = {
                    "id": token,
                    "title": h3.title[len(token):].strip(),
                    "line_no": h3.start + 1,
                    "zone": zone,
                    "content_pairs": content_pairs,
                    "body_lines": [raw for _, raw in content_pairs],
                    "count": len(normalize_lines_for_hash([raw for _, raw in content_pairs], exclude_record_lines=False)),
                }
                detail_map.setdefault(token, []).append(detail)

        table_ids = set()
        for idx, row in rows:
            tid = row["ID"].strip()
            if not tid:
                self.add("PR001", "error", "总表存在空 ID 行", idx + 1)
                continue
            if tid in table_ids:
                self.add("PR003", "error", f"任务 ID `{tid}` 在总表中重复", idx + 1)
                continue
            table_ids.add(tid)
            status = row["状态"].strip()
            gate = row["待选门禁"].strip() or "无"
            deps = row["依赖"].strip() or "无"
            title = row["审核项"].strip()
            if status not in REVIEW_STATUSES:
                self.add("PR002", "error", f"任务 `{tid}` 状态 `{status}` 非法或带了括号说明；状态列只允许纯枚举：{'、'.join(sorted(REVIEW_STATUSES))}", idx + 1)
            info = TaskInfo(id=tid, title=title, status=status, gate=gate, deps=deps, row_line=idx + 1)
            self.tasks[tid] = info
            self.task_order.append(tid)

            if status in APPROVED_STATUSES and (gate.startswith("待选") or gate in {"待定", "待确认", "未定"}):
                self.add("PR005", "error", f"任务 `{tid}` 已标记为 `{status}`，但待选门禁仍是 `{gate}`；批准前必须收敛为 `无` 或 `已选定：…`", idx + 1)

        # 详情区归属、唯一性、标题一致性
        for tid in self.task_order:
            info = self.tasks[tid]
            matches = detail_map.get(tid, [])
            if len(matches) == 0:
                self.add("PR007", "error", f"总表任务 `{tid}` 缺少对应的详情小节（应在对应分区内使用 `### {tid} {info.title}`）", info.row_line)
                continue
            if len(matches) > 1:
                self.add("PR007", "error", f"任务 `{tid}` 有 {len(matches)} 个详情小节，必须唯一", matches[1]["line_no"])
            d = matches[0]
            info.detail_title = d["title"]
            info.detail_lines = d["body_lines"]
            info.detail_line_no = d["line_no"]
            info.detail_zone = d["zone"]
            if info.status in ACTIVE_STATUSES and d["zone"] != "active":
                self.add("PR007", "error", f"任务 `{tid}` 状态为 `{info.status}`，详情小节应放在 `## 审核项详情`", d["line_no"])
            elif info.status in {"暂缓", "已否决"} and d["zone"] != "archive":
                self.add("PR007", "error", f"任务 `{tid}` 状态为 `{info.status}`，详情小节应移入 `## 暂缓与已否决存档` 并压缩为决定记录", d["line_no"])
            if info.status in {"暂缓", "已否决"} and d["count"] > 4:
                self.add("PR007", "error", f"已否决/暂缓任务 `{tid}` 存档详情有 {d['count']} 行内容（上限 4 行），请删除不再执行的长步骤，只留决定记录与边界", d["line_no"])
            if d["title"] != info.title:
                self.add("PR007", "error", f"任务 `{tid}` 详情标题 `{d['title']}` 与总表「审核项」`{info.title}` 不一致；修改范围时请先把总表一句话改准，再让详情标题与其一致", d["line_no"])

        for orphan_id, entries in detail_map.items():
            if orphan_id not in self.tasks:
                self.add("PR007", "error", f"详情小节 ID `{orphan_id}` 不在任务与审核总表中（孤儿小节）", entries[0]["line_no"])

        for info in self.tasks.values():
            for pair in info.detail_lines:
                s = pair.strip()
                if re.match(r"^-\s*(审核状态|任务状态|状态)\s*[：:]", s):
                    self.add("PR003", "error", f"任务 `{info.id}` 详情中重复写了状态行，状态只准存放在「任务与审核总表」", info.detail_line_no)
            info.files = extract_files_from_lines(list(enumerate(info.detail_lines)))
            info.deps = " ".join(filter(None, [info.deps] + [m.group(1) for m in (re.match(r"^\s*-\s*依赖\s*[：:]\s*(.*)$", l) for l in info.detail_lines) if m]))
            deps_set = split_list_cell(info.deps)
            for dep_id in deps_set:
                if dep_id not in self.tasks:
                    self.add("PR010", "error", f"任务 `{info.id}` 依赖不存在的任务 ID `{dep_id}`", info.row_line)
            if info.status == "已完成":
                if not self._has_verification_record(info.detail_lines):
                    self.add("PR009", "error", f"任务 `{info.id}` 标为 `已完成`，但详情中缺少非空的 `- 验证记录：`（实际执行结果；`- 验证：` 只是计划方法不算证据）", info.detail_line_no)

        self._check_dependency_cycles()
        self._check_file_conflicts(mode="review")

        boundaries = []
        for bsec in self.sections:
            if bsec.title in {"目标与边界", "锁定决策"}:
                boundaries.extend(normalize_lines_for_hash([raw for _, raw in section_content_lines(self.lines, self.fenced, bsec)]))
        task_contracts = []
        for tid in sorted(self.tasks.keys()):
            info = self.tasks[tid]
            task_contracts.append({
                "id": info.id,
                "title": info.title,
                "gate": info.gate,
                "deps": info.deps,
                "approved": info.status in APPROVED_STATUSES,
                "detail": normalize_lines_for_hash(info.detail_lines, exclude_record_lines=True),
            })
        contract_view = {"boundaries": boundaries, "tasks": task_contracts}
        if check_hash:
            self._verify_prompt_hash(contract_view, require_prompt=False)

    @staticmethod
    def _has_verification_record(detail_lines: list) -> bool:
        for line in detail_lines:
            m = re.match(r"^\s*-\s*验证记录\s*[：:]\s*(.*)$", line)
            if m and m.group(1).strip() not in {"", "待执行", "待补充", "待验证"}:
                return True
        return False

    @staticmethod
    def _has_verification_evidence(detail_lines: list) -> bool:
        for line in detail_lines:
            m = re.match(r"^\s*-\s*(验证记录|验证)\s*[：:]\s*(.*)$", line)
            if m and m.group(2).strip() not in {"", "待执行", "待补充", "待验证"}:
                return True
        return False

    def _dependency_closure(self) -> dict:
        direct = {tid: split_list_cell(info.deps) for tid, info in self.tasks.items()}
        closure: dict[str, set] = {}

        def visit(tid: str, stack: set):
            if tid in closure:
                return closure[tid]
            if tid in stack:
                # 环由 _check_dependency_cycles 报告，此处截断避免无限递归
                return set()
            stack.add(tid)
            out = set()
            for d in direct.get(tid, set()):
                out.add(d)
                out |= visit(d, stack)
            stack.discard(tid)
            closure[tid] = out
            return out

        for tid in self.tasks:
            visit(tid, set())
        return closure

    def _check_dependency_cycles(self):
        direct = {tid: (split_list_cell(info.deps) & set(self.tasks.keys())) for tid, info in self.tasks.items()}
        visited = set()
        stack: list[str] = []

        def dfs(node: str):
            visited.add(node)
            stack.append(node)
            for nxt in sorted(direct.get(node, set())):
                if nxt not in visited:
                    dfs(nxt)
                elif nxt in stack:
                    cycle = stack[stack.index(nxt):] + [nxt]
                    self.add("PR010", "error", "任务依赖存在循环，无法排出执行顺序：" + " → ".join(cycle), self.tasks[node].row_line)
            stack.pop()

        for tid in self.tasks:
            if tid not in visited:
                dfs(tid)

    def _check_file_conflicts(self, mode: str):
        if mode != "review":
            return
        active = [t for t in self.tasks.values() if t.status == "已批准"]
        closure = self._dependency_closure()
        for i in range(len(active)):
            for j in range(i + 1, len(active)):
                a, b = active[i], active[j]
                shared = a.files & b.files
                if not shared:
                    continue
                if b.id in closure.get(a.id, set()) or a.id in closure.get(b.id, set()):
                    continue
                label = ", ".join(sorted(shared))
                self.add("PR008", "error", f"任务 `{a.id}` 与 `{b.id}` 都要写入同一文件 `{label}`，但互相未声明依赖顺序；请指定先后依赖或由主 Agent 统一修改", a.row_line)

    def _analyze_checklist(self, sec: Section, check_hash: bool):
        # 常规模式：执行清单顶层 checkbox 是唯一任务状态存放点
        for idx in range(sec.start, sec.end):
            line = self.lines[idx]
            if self.fenced[idx]:
                continue
            m = CHECKBOX_RE.match(line)
            if m and not line.startswith((" ", "\t")):
                mark, raw_id, rest = m.group(1), m.group(2), (m.group(3) or "").strip()
                tid = raw_id[:-1] if raw_id.endswith(".") and raw_id[:-1].isdigit() else raw_id
                if tid in self.tasks:
                    self.add("PR003", "error", f"执行清单任务 ID `{tid}` 重复", idx + 1)
                    continue
                end = sec.end
                for nxt in range(idx + 1, sec.end):
                    if HEADING_RE.match(self.lines[nxt]) and not self.fenced[nxt]:
                        end = nxt
                        break
                    nm = CHECKBOX_RE.match(self.lines[nxt])
                    if nm and not self.lines[nxt].startswith((" ", "\t")):
                        end = nxt
                        break
                sub = [(k, self.lines[k]) for k in range(idx + 1, end) if not self.fenced[k] and self.lines[k].strip()]
                body_lines = [l for _, l in sub]
                deps_line = "无"
                for l in body_lines:
                    dm = re.match(r"^\s*-\s*依赖\s*[：:]\s*(.*)$", l)
                    if dm:
                        deps_line = dm.group(1).strip()
                info = TaskInfo(id=tid, title=rest, status=f"[{mark}]", deps=deps_line, row_line=idx + 1, detail_lines=body_lines)
                info.files = extract_files_from_lines(sub)
                info._active = mark in {" ", "~"}
                self.tasks[tid] = info
                self.task_order.append(tid)
                if mark == "x" and not self._has_verification_evidence(body_lines):
                    self.add("PR009", "error", f"任务 `{tid}` 已勾选 `[x]`，但缺少非空 `- 验证：` 或 `- 验证记录：` 证据", idx + 1)
            elif INDENT_CHECKBOX_RE.match(line):
                self.add("PR003", "error", "执行清单出现嵌套复选框；只允许一层 `- [ ]` / `- [~]` / `- [x]`，补充说明用不带复选框的缩进 `-`", idx + 1)

        # 常规模式详情若按 ### ID 组织，同样禁止另写状态行
        for s in self.sections:
            if s.level == 3 and s.title.split() and s.title.split()[0] in self.tasks:
                content_pairs = section_content_lines(self.lines, self.fenced, s)
                for k, l in content_pairs:
                    if re.match(r"^\s*-\s*(状态|审核状态)\s*[：:]", l):
                        self.add("PR003", "error", f"任务 `{s.title.split()[0]}` 详情中重复写了状态行，状态只看执行清单复选框", k + 1)

        # 为文件冲突复用统一接口
        active_tasks = []
        for tid in self.task_order:
            t = self.tasks[tid]
            active_tasks.append({"id": t.id, "files": t.files, "deps": t.deps, "row_line": t.row_line, "active": t.status in {"[ ]", "[~]"}})
        for i in range(len(active_tasks)):
            for j in range(i + 1, len(active_tasks)):
                a, b = active_tasks[i], active_tasks[j]
                shared = a["files"] & b["files"]
                if shared and b["id"] not in split_list_cell(a["deps"]) and a["id"] not in split_list_cell(b["deps"]):
                    self.add("PR008", "warning", f"未完成任务 `{a['id']}` 与 `{b['id']}` 都涉及 `{', '.join(sorted(shared))}`，并行时需由主 Agent 明确文件所有权或补依赖顺序", a["row_line"])

        boundaries = []
        for bsec in self.sections:
            if bsec.title in {"目标与边界", "锁定决策"}:
                boundaries.extend(normalize_lines_for_hash([raw for _, raw in section_content_lines(self.lines, self.fenced, bsec)]))
        checklist_view = []
        for tid in self.task_order:
            t = self.tasks[tid]
            checklist_view.append({
                "id": tid,
                "title": t.title,
                "deps": t.deps,
                "lines": normalize_lines_for_hash(t.detail_lines, exclude_record_lines=True),
            })
        contract_view = {"boundaries": boundaries, "tasks": checklist_view}
        if check_hash:
            self._verify_prompt_hash(contract_view, require_prompt=False)

    def prompt_coverage_errors(self) -> list:
        if self.prompt_body is None:
            return [Finding("PR011", "error", self.file_label, 1, "缺少 Prompt 代码块正文")]
        out = []
        if self.mode == "review":
            required = [t for t in self.task_order if self.tasks[t].status in APPROVED_STATUSES]
        elif self.mode == "checklist":
            required = [t for t in self.task_order if self.tasks[t].status in {"[ ]", "[~]"}]
        else:
            required = []
        for tid in required:
            if not id_mentioned_in_prompt(tid, self.prompt_body):
                out.append(Finding("PR011", "error", self.file_label, self.prompt_sec.start + 1 if self.prompt_sec else 1, f"Prompt 正文未提及当前有效任务 ID `{tid}`，拒绝写入契约哈希；请整段补全 Prompt 后重试"))
        return out


def parse_table_row_safe(lines: list, fenced: list, sec: Section):
    return parse_first_table(lines, fenced, sec)


def parse_text(text: str, label: str = "<plan>") -> PlanAnalysis:
    return PlanAnalysis(text, label).run(check_hash=True)


def compute_fresh_hash(analysis: PlanAnalysis) -> str:
    # 用与 check 相同的逻辑重建契约视图：通过临时运行（不计 PR004）获取详情已解析状态
    fresh = PlanAnalysis(analysis.text, analysis.file_label).run(check_hash=False)
    if fresh.error_count() > 0:
        codes = sorted({f.code for f in fresh.findings if f.severity == "error"})
        raise ValueError(f"计划存在非哈希错误（{', '.join(codes)}），请先修复再 refresh-hash")
    if fresh.prompt_body is None:
        raise ValueError("缺少 `## Agent 执行 Prompt` 代码块，无法计算哈希；请先生成完整 Prompt")
    # 重算契约视图
    boundaries = []
    for bsec in fresh.sections:
        if bsec.title in {"目标与边界", "锁定决策"}:
            boundaries.extend(normalize_lines_for_hash([raw for _, raw in section_content_lines(fresh.lines, fresh.fenced, bsec)]))
    tasks = []
    if fresh.mode == "review":
        for tid in sorted(fresh.tasks.keys()):
            info = fresh.tasks[tid]
            tasks.append({"id": info.id, "title": info.title, "gate": info.gate, "deps": info.deps, "approved": info.status in APPROVED_STATUSES, "detail": normalize_lines_for_hash(info.detail_lines, exclude_record_lines=True)})
    else:
        for tid in fresh.task_order:
            t = fresh.tasks[tid]
            tasks.append({"id": tid, "title": t.title, "deps": t.deps, "lines": normalize_lines_for_hash(t.detail_lines, exclude_record_lines=True)})
    return compute_contract_hash({"boundaries": boundaries, "tasks": tasks}, fresh.prompt_body)


def replace_hash_in_text(text: str, new_hash: str) -> str:
    lines = split_lines(text)
    fenced = fence_map(lines)
    sections = parse_sections(lines, fenced)
    prompt_secs = find_sections(sections, lambda t: t.startswith("Agent 执行 Prompt"))
    if not prompt_secs:
        raise ValueError("未找到 `## Agent 执行 Prompt`")
    sec = prompt_secs[0]
    for idx in range(sec.start + 1, sec.end):
        if not fenced[idx] and HASH_RE.search(lines[idx]):
            lines[idx] = HASH_RE.sub(lambda m: f"契约哈希：{new_hash}", lines[idx], count=1)
            return "\n".join(lines)
    # 没有哈希字段时写入 Prompt 标题下第一条引用行，或新建一条
    for idx in range(sec.start + 1, sec.end):
        if not fenced[idx] and lines[idx].strip().startswith(">"):
            lines[idx] = lines[idx].rstrip() + f" · 契约哈希：{new_hash}"
            return "\n".join(lines)
    lines.insert(sec.start + 1, f"> 契约哈希：{new_hash}")
    return "\n".join(lines)


def check_overview_dir(root: Path) -> list:
    findings = []
    overview = root / "OVERVIEW.md"
    plans_dir = root / "plans"
    plan_files = sorted(plans_dir.glob("*.md")) if plans_dir.is_dir() else []

    if overview.is_file():
        text = overview.read_text(encoding="utf-8")
        label = str(overview)
        for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", text):
            raw_target = m.group(1).strip().split()[0]
            if raw_target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            path_part = raw_target.split("#")[0]
            if not path_part.endswith(".md"):
                continue
            target = (overview.parent / path_part).resolve()
            line_no = text[:m.start()].count("\n") + 1
            if not target.is_file():
                findings.append(Finding("PR010", "error", label, line_no, f"OVERVIEW 链接目标不存在：{raw_target}"))
    elif plans_dir.is_dir():
        pass
    return findings, plan_files


def print_human(findings: list, file_label: str = ""):
    errors = [f for f in findings if f.severity == "error"]
    warnings = [f for f in findings if f.severity == "warning"]
    for f in findings:
        loc = f"{f.file}:" if f.file else ""
        line_s = f"{f.line}:" if f.line else ""
        print(f"{f.severity.upper()} [{f.code}] {loc}{line_s} {f.message}")
    print(f"汇总：{len(errors)} 个错误，{len(warnings)} 个警告（计数由本次扫描实时计算）")


def to_json_result_with_skipped(ok: bool, files_checked: int, findings: list, skipped: int) -> str:
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")
    payload = {
        "ok": ok,
        "summary": {"files_checked": files_checked, "skipped_untagged": skipped, "errors": errors, "warnings": warnings},
        "findings": [f.to_dict() for f in findings],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def to_json_result(ok: bool, files_checked: int, findings: list, extra: Optional[dict] = None) -> str:
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")
    payload = {
        "ok": ok,
        "summary": {"files_checked": files_checked, "errors": errors, "warnings": warnings},
        "findings": [f.to_dict() for f in findings],
    }
    if extra:
        payload.update(extra)
    return json.dumps(payload, ensure_ascii=False, indent=2)


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Plan 一致性检查器（只读检查 + 显式 Prompt 契约哈希刷新）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="只读检查 Plan 文件或 .plan-runner 目录（绝不修改文件）")
    p_check.add_argument("path", help="Plan Markdown 路径、.plan-runner 目录，或 `-` 从 stdin 读取")
    p_check.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    p_check.add_argument("--strict-only", action="store_true", help="只检查带 plan-runner: v0.5-strict 标记的文件，供 Hook/Harness 门禁使用")

    p_hash = sub.add_parser("refresh-hash", help="仅在非哈希检查与任务覆盖通过后，仅更新 Prompt 契约哈希字段")
    p_hash.add_argument("path", help="Plan Markdown 文件路径（不支持 stdin 或目录）")
    p_hash.add_argument("--json", action="store_true", help="输出机器可读 JSON")

    args = parser.parse_args(argv)

    try:
        if args.command == "check":
            all_findings = []
            skipped_untagged = 0
            if args.path == "-":
                text = sys.stdin.read()
                if args.strict_only and not has_strict_tag(text):
                    skipped_untagged = 1
                    ok = True
                    payload = {
                        "ok": True,
                        "summary": {"files_checked": 0, "skipped_untagged": skipped_untagged, "errors": 0, "warnings": 0},
                        "findings": [],
                    }
                    print(json.dumps(payload, ensure_ascii=False, indent=2) if args.json else "跳过未标记 strict 的 Plan（0 错误）")
                    return 0
                a = parse_text(text, "<stdin>")
                all_findings.extend(a.findings)
                files_checked = 1
                label = "<stdin>"
            else:
                p = Path(args.path)
                if not p.exists():
                    print(f"路径不存在：{p}", file=sys.stderr)
                    return 2
                files_checked = 0
                label = str(p)
                if p.is_dir():
                    all_plans = sorted((p / "plans").glob("*.md")) if (p / "plans").is_dir() else []
                    if args.strict_only:
                        plan_files = []
                        for pf in all_plans:
                            try:
                                t = pf.read_text(encoding="utf-8")
                            except (OSError, UnicodeError):
                                continue
                            if has_strict_tag(t):
                                plan_files.append(pf)
                            else:
                                skipped_untagged += 1
                        if not plan_files:
                            if args.json:
                                payload = {
                                    "ok": True,
                                    "summary": {"files_checked": 0, "skipped_untagged": skipped_untagged, "errors": 0, "warnings": 0},
                                    "findings": [],
                                }
                                print(json.dumps(payload, ensure_ascii=False, indent=2))
                            else:
                                print("无 strict 标记的 Plan，门禁放行（0 个检查项）")
                            return 0
                    else:
                        plan_files = all_plans

                    # OVERVIEW 链接检查只在检查其链接时执行（strict-only 仅核对指向已检查 strict Plan 的链接存在性，不全盘扫旧链接）
                    ov_findings = []
                    if not args.strict_only:
                        ov_findings, _ = check_overview_dir(p)
                    else:
                        ov = p / "OVERVIEW.md"
                        if ov.is_file() and plan_files:
                            strict_names = {pf.name for pf in plan_files}
                            ov_text = ov.read_text(encoding="utf-8")
                            for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", ov_text):
                                raw_target = m.group(1).strip().split()[0]
                                if raw_target.startswith(("http://", "https://", "#", "mailto:")):
                                    continue
                                path_part = raw_target.split("#")[0]
                                target = (ov.parent / path_part).resolve()
                                if target.name in strict_names and not target.is_file():
                                    ov_findings.append(Finding("PR010", "error", str(ov), ov_text[:m.start()].count("\n") + 1, f"OVERVIEW 链接目标不存在：{raw_target}"))
                    all_findings.extend(ov_findings)
                    if plan_files:
                        for pf in plan_files:
                            a = parse_text(pf.read_text(encoding="utf-8"), str(pf))
                            all_findings.extend(a.findings)
                        files_checked = len(plan_files)
                    elif not all_findings:
                        print(f"目录下未找到 plans/*.md：{p}", file=sys.stderr)
                        return 2
                else:
                    text = p.read_text(encoding="utf-8")
                    if args.strict_only and not has_strict_tag(text):
                        if args.json:
                            payload = {
                                "ok": True,
                                "summary": {"files_checked": 0, "skipped_untagged": 1, "errors": 0, "warnings": 0},
                                "findings": [],
                            }
                            print(json.dumps(payload, ensure_ascii=False, indent=2))
                        else:
                            print(f"跳过未标记 strict 的文件：{p}")
                        return 0
                    a = parse_text(text, str(p))
                    all_findings.extend(a.findings)
                    files_checked = 1
            ok = not any(f.severity == "error" for f in all_findings)
            if args.json:
                print(to_json_result_with_skipped(ok, files_checked, all_findings, skipped_untagged))
            else:
                print_human(all_findings, label)
            return 0 if ok else 1

        # refresh-hash
        p = Path(args.path)
        if not p.is_file():
            print(f"文件不存在：{p}", file=sys.stderr)
            return 2
        raw = p.read_bytes().decode("utf-8")
        newline = "\r\n" if "\r\n" in raw else "\n"
        normalized_raw = raw.replace("\r\n", "\n")
        a = parse_text(normalized_raw, str(p))
        non_hash_errors = [f for f in a.findings if f.severity == "error" and f.code != "PR004"]
        cov_errors = a.prompt_coverage_errors() if a.prompt_body is not None else []
        blocking = non_hash_errors + [f for f in cov_errors]
        if blocking:
            report_findings = a.findings + cov_errors
            if args.json:
                print(to_json_result(False, 1, report_findings, {"refreshed": False}))
            else:
                print_human(report_findings, str(p))
                print("未写入文件：请先修复上述错误并整段补全 Prompt。", file=sys.stderr)
            return 1
        if a.prompt_body is None:
            findings = list(a.findings) + [Finding("PR004", "error", str(p), 1, "缺少 Prompt 代码块，无法 refresh-hash")]
            if args.json:
                print(to_json_result(False, 1, findings, {"refreshed": False}))
            else:
                print_human(findings, str(p))
            return 1
        try:
            new_hash = compute_fresh_hash(a)
            new_norm = replace_hash_in_text(normalized_raw, new_hash)
        except ValueError as e:
            findings = list(a.findings) + [Finding("PR001", "error", str(p), 1, str(e))]
            if args.json:
                print(to_json_result(False, 1, findings, {"refreshed": False}))
            else:
                print_human(findings, str(p))
            return 1
        # 写前自检：新文本完整 check 必须 0 error
        verify = parse_text(new_norm, str(p))
        if verify.error_count() > 0:
            if args.json:
                print(to_json_result(False, 1, verify.findings, {"refreshed": False}))
            else:
                print_human(verify.findings, str(p))
            return 1
        output_text = new_norm.replace("\n", "\r\n") if newline == "\r\n" else new_norm
        p.write_bytes(output_text.encode("utf-8"))
        extra = {"refreshed": True, "contract_hash": new_hash}
        if args.json:
            print(to_json_result(True, 1, verify.findings, extra))
        else:
            print(f"已更新 Prompt 契约哈希：{new_hash}")
            print("已复跑完整 check：0 错误。")
        return 0
    except (OSError, UnicodeError) as e:
        print(f"IO/编码错误：{e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
