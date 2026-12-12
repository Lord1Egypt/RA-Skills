#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ai-dev-workflow · 格式自检脚本（自检点1 / 自检点2）

本脚本自身遵循本技能的方法论：功能按「原子方法」拆分（每个方法单一职责、
显式参数、显式返回值、无全局副作用），整体形态按「样本形态裁剪规则 · CLI 工具」
裁剪（UI 层 = 命令行参数解析与输出；ViewModel / UseCase 合并为入口编排；
数据访问隔离在解析层）。

方法调用结构（CLI 形态）：
  入口层   main(argv)                       —— 编排：参数 → 校验 → 汇总 → 裁决 → 退出码
  参数层   build_arg_parser()               —— 命令行参数解析（UI 层）
  解析层   extract_headings(path)           —— 文件 → 标题列表（跳过 ``` 围栏）
  解析层   child_sections(headings, i, lv)  —— 节内直属 level 级子节
  校验层   requirement_roots(headings)      —— 「## 需求点」根下标
  校验层   check_description_doc(path)      —— 自检点1：三级结构 + 执行点双槽
  校验层   check_structure_doc(path)        —— 自检点2：客户端五层 + 服务器两层
  校验层   slot_defects(inner)              —— 单个执行点的双槽缺陷（原子）
  校验层   structure_section_defects(...)   —— 单个功能点的分层缺陷（原子）
  校验层   has_prefixed(titles, prefix)     —— 前缀存在性判断（原子）
  报告层   summarize(entries)               —— 读数统计
  报告层   verdict(entries)                 —— 三态裁决 + 退出码
  报告层   conclusion_text(name)            —— 结论文案
  报告层   render(entries, counts, text)    —— 输出格式化
  测试层   selftest()                       —— 内置夹具断言三态行为（验证器自应用）

用法:
  python scripts/validate_format.py <复杂功能描述.md> [--structure <方法调用结构.md>]
  python scripts/validate_format.py --selftest

三态输出: PASS / WARN / FAIL（存在 FAIL 时退出码为 1）。
  复杂功能描述: ## 需求点 → ### 功能点 → #### 执行点 三级齐全;
                每个执行点含「用户操作」「系统逻辑」双槽（前缀匹配, 缺槽记 WARN）。
  方法调用结构: 每个功能点下 #### 客户端 含 UI层/ViewModel层/UseCase层/Repository层/数据源层
                （##### 前缀匹配）; #### 服务器 含 Controller层/Service层;
                服务器 / 客户端缺失降级为 WARN（刻意裁剪的形态请人工确认）。
"""
import argparse
import os
import re
import sys
import tempfile

SEV_FAIL = "FAIL"
SEV_WARN = "WARN"
SEV_PASS = "PASS"


# ---------------------------------------------------------------- 参数层（UI）
def build_arg_parser():
    """构建命令行参数解析器。"""
    parser = argparse.ArgumentParser(description="ai-dev-workflow 自检点1/2 格式校验")
    parser.add_argument("doc", nargs="?", default=None,
                        help="复杂功能描述 Markdown 文件")
    parser.add_argument("--structure", dest="structure", default=None,
                        help="方法调用结构 Markdown 文件（可选）")
    parser.add_argument("--selftest", action="store_true",
                        help="运行内置夹具自检（验证脚本自身行为）")
    return parser


# ---------------------------------------------------------------- 解析层
def extract_headings(path):
    """读入文件并提取全部 Markdown 标题，跳过 ``` 围栏代码块。
    返回 [(级别, 标题, 行号)]。"""
    headings = []
    in_fence = False
    with open(path, encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            matched = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
            if matched:
                headings.append((len(matched.group(1)),
                                 matched.group(2).strip(), line_no))
    return headings


def child_sections(headings, index, level):
    """取 headings[index] 节内直属的 level 级子节。
    返回 [(全局下标, (级别, 标题, 行号), 子节内部更低级别标题列表)]。"""
    sections = []
    total = len(headings)
    cursor = index + 1
    while cursor < total:
        level_here, title_here, line_here = headings[cursor]
        if level_here <= headings[index][0]:
            break
        if level_here == level:
            end = cursor + 1
            while end < total and headings[end][0] > level:
                end += 1
            sections.append((cursor, headings[cursor], headings[cursor + 1:end]))
            cursor = end
        else:
            cursor += 1
    return sections


def requirement_roots(headings):
    """返回全部「## 需求点」二级标题的全局下标。"""
    return [index for index, (level, title, line) in enumerate(headings)
            if level == 2 and title.startswith("需求点")]


# ---------------------------------------------------------------- 校验层（原子）
def has_prefixed(titles, prefix):
    """判断标题列表中是否存在以 prefix 开头的标题。"""
    return any(title.startswith(prefix) for title in titles)


def slot_defects(inner_headings):
    """校验单个执行点的双槽（用户操作 / 系统逻辑）。
    返回缺陷文案列表（空列表 = 无缺陷）。"""
    titles = [title for level, title, line in inner_headings if level == 5]
    defects = []
    if not has_prefixed(titles, "用户操作"):
        defects.append("缺「用户操作」槽")
    if not has_prefixed(titles, "系统逻辑"):
        defects.append("缺「系统逻辑」槽")
    return defects


def client_layer_defects(layer_titles):
    """校验客户端五层齐全。返回缺失缺陷文案列表。"""
    required = ("UI层", "ViewModel层", "UseCase层", "Repository层", "数据源层")
    return [f"客户端缺「{name}」层" for name in required
            if not has_prefixed(layer_titles, name)]


def server_layer_defects(layer_titles):
    """校验服务器两层齐全。返回缺失缺陷文案列表。"""
    required = ("Controller层", "Service层")
    return [f"服务器缺「{name}」层" for name in required
            if not has_prefixed(layer_titles, name)]


def section_index(sections, prefix):
    """在子节列表中定位首个标题以 prefix 开头的子节全局下标。"""
    return next(index for index, (level, title, line), inner in sections
                if title.startswith(prefix))


def section_layer_titles(headings, index):
    """取 headings[index] 节内直属五级标题的标题文本列表。"""
    return [title for index, (level, title, line), inner
            in child_sections(headings, index, 5)]


def structure_section_defects(headings, index):
    """校验单个功能点的分层结构（自检点2 的原子检查）。
    返回 [(severity, message)] —— message 不含位置前缀，由调用方拼接。"""
    defects = []
    sections = child_sections(headings, index, 4)
    titles = [title for index, (level, title, line), inner in sections]
    has_client = has_prefixed(titles, "客户端")
    has_server = has_prefixed(titles, "服务器")

    if not has_client and not has_server:
        defects.append((SEV_FAIL, "下无「#### 客户端」也无「#### 服务器」分层"))
        return defects

    if has_client:
        client_index = section_index(sections, "客户端")
        layer_titles = section_layer_titles(headings, client_index)
        for defect in client_layer_defects(layer_titles):
            defects.append((SEV_WARN, defect))
    else:
        defects.append((SEV_WARN, "无客户端分层（纯服务器形态, 如刻意裁剪请人工确认）"))

    if has_server:
        server_index = section_index(sections, "服务器")
        layer_titles = section_layer_titles(headings, server_index)
        for defect in server_layer_defects(layer_titles):
            defects.append((SEV_WARN, defect))
    else:
        defects.append((SEV_WARN, "无服务器分层（纯客户端形态, 如刻意裁剪请人工确认）"))
    return defects


def description_slot_defects(headings, function_index):
    """校验单个功能点下的全部执行点双槽。
    返回 [(severity, message)]。"""
    entries = []
    exec_sections = child_sections(headings, function_index, 4)
    if not exec_sections:
        entries.append((SEV_FAIL,
                        f"「{headings[function_index][1]}」下无任何「#### 执行点」"))
        return entries
    for _, exec_head, inner in exec_sections:
        level, exec_title, exec_line = exec_head
        if not exec_title.startswith("执行点"):
            entries.append((SEV_WARN,
                            f"「{exec_title}」为功能点下的四级标题但未以「执行点」开头"))
            continue
        for defect in slot_defects(inner):
            entries.append((SEV_WARN,
                            f"执行点「{exec_title}」{defect}"))
    return entries


# ---------------------------------------------------------------- 校验层（组合）
def check_description_doc(path):
    """自检点1：复杂功能描述文档校验。返回 [(severity, message)]。"""
    entries = []
    headings = extract_headings(path)
    roots = requirement_roots(headings)
    if not roots:
        return [(SEV_FAIL, f"{path}: 未找到任何「## 需求点」二级标题")]
    entries.append((SEV_PASS, f"{path}: 需求点 ×{len(roots)}"))

    function_count = 0
    execution_count = 0
    for root in roots:
        root_title = headings[root][1]
        root_line = headings[root][2]
        function_sections = child_sections(headings, root, 3)
        if not function_sections:
            entries.append((SEV_FAIL,
                            f"{path}:{root_line} 「{root_title}」下无任何「### 功能点」"))
            continue
        for function_index, function_head, _ in function_sections:
            function_title = function_head[1]
            function_line = function_head[2]
            if not function_title.startswith("功能点"):
                entries.append((SEV_WARN,
                                f"{path}:{function_line} 「{function_title}」为需求点下的三级标题"
                                f"但未以「功能点」开头"))
                continue
            function_count += 1
            for severity, message in description_slot_defects(headings, function_index):
                entries.append((severity, f"{path}:{function_line} {message}"))
            execution_count += len(child_sections(headings, function_index, 4))
    entries.append((SEV_PASS,
                    f"{path}: 功能点 ×{function_count} · 执行点 ×{execution_count}"))
    return entries


def check_structure_doc(path):
    """自检点2：方法调用结构文档校验。返回 [(severity, message)]。"""
    entries = []
    headings = extract_headings(path)
    roots = requirement_roots(headings)
    if not roots:
        return [(SEV_FAIL, f"{path}: 未找到任何「## 需求点」二级标题")]
    entries.append((SEV_PASS, f"{path}: 需求点 ×{len(roots)}"))

    for root in roots:
        root_title = headings[root][1]
        root_line = headings[root][2]
        function_sections = child_sections(headings, root, 3)
        if not function_sections:
            entries.append((SEV_FAIL,
                            f"{path}:{root_line} 「{root_title}」下无任何「### 功能点」"))
            continue
        for function_index, function_head, _ in function_sections:
            function_title = function_head[1]
            function_line = function_head[2]
            if not function_title.startswith("功能点"):
                entries.append((SEV_WARN,
                                f"{path}:{function_line} 「{function_title}」未以「功能点」开头"))
                continue
            for severity, defect in structure_section_defects(headings, function_index):
                entries.append((severity,
                                f"{path}:{function_line} 功能点「{function_title}」{defect}"))
    return entries


# ---------------------------------------------------------------- 报告层
def summarize(entries):
    """统计三态读数。返回 {FAIL: n, WARN: n, PASS: n}。"""
    counts = {SEV_FAIL: 0, SEV_WARN: 0, SEV_PASS: 0}
    for severity, message in entries:
        counts[severity] += 1
    return counts


def verdict(entries):
    """三态裁决：FAIL 优先，其次 WARN，否则 PASS。
    返回 (结论名, 退出码)。"""
    counts = summarize(entries)
    if counts[SEV_FAIL]:
        return "FAIL", 1
    if counts[SEV_WARN]:
        return "WARN", 0
    return "PASS", 0


def conclusion_text(verdict_name):
    """把三态结论名翻译为文案。"""
    if verdict_name == "FAIL":
        return "FAIL —— 按缺陷层级回环修复后复检"
    if verdict_name == "WARN":
        return "WARN —— 请人工确认 WARN 项是否为刻意裁剪"
    return "PASS"


def render(entries, counts, conclusion):
    """格式化全部输出。返回多行字符串。"""
    lines = [f"[{severity}] {message}" for severity, message in entries]
    lines.append("")
    lines.append(f"自检读数: FAIL ×{counts[SEV_FAIL]} · WARN ×{counts[SEV_WARN]}"
                 f" · PASS ×{counts[SEV_PASS]}")
    lines.append(f"自检结论: {conclusion}")
    return "\n".join(lines)


# ---------------------------------------------------------------- 测试层
SELFTEST_DESC_PASS = (
    "## 需求点0：示例\n"
    "### 功能点0.1：示例功能\n"
    "#### 执行点0.1.1：示例执行\n"
    "##### 用户操作\n1. 点击。\n"
    "##### 系统逻辑\n1. 处理。\n"
)
SELFTEST_DESC_FAIL = "这是一个没有任何需求点标题的文档。\n"
SELFTEST_DESC_WARN = (
    "## 需求点0：示例\n"
    "### 功能点0.1：示例功能\n"
    "#### 执行点0.1.1：示例执行\n"
    "##### 用户操作\n1. 点击。\n"
)
SELFTEST_STRUCT_PASS = (
    "## 需求点0：示例\n"
    "### 功能点0.1：示例功能\n"
    "#### 客户端\n"
    "##### UI层\n##### ViewModel层\n##### UseCase层\n##### Repository层\n##### 数据源层\n"
    "#### 服务器\n"
    "##### Controller层\n##### Service层\n"
)
SELFTEST_STRUCT_WARN = (
    "## 需求点0：示例\n"
    "### 功能点0.1：示例功能\n"
    "#### 客户端\n"
    "##### UI层\n##### ViewModel层\n##### UseCase层\n##### Repository层\n##### 数据源层\n"
)
SELFTEST_STRUCT_FAIL = (
    "## 需求点0：示例\n"
    "### 功能点0.1：示例功能\n"
)


def run_selftest_case(name, files, check, expect):
    """写入临时夹具 → 运行对应检查 → 断言三态结论。返回 (名称, 是否通过, 说明)。"""
    with tempfile.TemporaryDirectory() as temp_dir:
        paths = {}
        for file_name, content in files.items():
            file_path = os.path.join(temp_dir, file_name)
            with open(file_path, "w", encoding="utf-8") as handle:
                handle.write(content)
            paths[file_name] = file_path
        if check is check_description_doc:
            entries = check(paths["doc"])
        else:
            entries = check(paths["structure"])
        verdict_name, _ = verdict(entries)
        return (name, verdict_name == expect, f"实际={verdict_name} 期望={expect}")


def selftest():
    """验证器自应用：内置夹具断言脚本三态行为。返回是否全部通过。"""
    cases = [
        ("描述文档 · 完整结构 → PASS",
         {"doc": SELFTEST_DESC_PASS}, check_description_doc, "PASS"),
        ("描述文档 · 无需求点 → FAIL",
         {"doc": SELFTEST_DESC_FAIL}, check_description_doc, "FAIL"),
        ("描述文档 · 缺系统逻辑槽 → WARN",
         {"doc": SELFTEST_DESC_WARN}, check_description_doc, "WARN"),
        ("结构文档 · 客户端五层 + 服务器两层 → PASS",
         {"structure": SELFTEST_STRUCT_PASS}, check_structure_doc, "PASS"),
        ("结构文档 · 纯客户端裁剪 → WARN",
         {"structure": SELFTEST_STRUCT_WARN}, check_structure_doc, "WARN"),
        ("结构文档 · 无分层 → FAIL",
         {"structure": SELFTEST_STRUCT_FAIL}, check_structure_doc, "FAIL"),
    ]
    all_passed = True
    for name, files, check, expect in cases:
        case_name, passed, detail = run_selftest_case(name, files, check, expect)
        mark = "PASS" if passed else "FAIL"
        print(f"[{mark}] 自检夹具: {case_name}（{detail}）")
        all_passed = all_passed and passed
    print(f"\n内置夹具: {'全部通过 —— 验证器自应用成立' if all_passed else '存在失败'}")
    return all_passed


# ---------------------------------------------------------------- 入口层
def main(argv=None):
    """编排：参数解析 → 校验采集 → 读数汇总 → 三态裁决 → 退出码。"""
    args = build_arg_parser().parse_args(argv)
    if args.selftest:
        passed = selftest()
        return 0 if passed else 1

    entries = []
    if args.doc:
        entries.extend(check_description_doc(args.doc))
    if args.structure:
        entries.extend(check_structure_doc(args.structure))
    if not entries:
        print("未提供校验对象：请传入 <复杂功能描述.md>（或使用 --selftest）")
        return 2

    counts = summarize(entries)
    verdict_name, exit_code = verdict(entries)
    print(render(entries, counts, conclusion_text(verdict_name)))
    return exit_code


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main())
