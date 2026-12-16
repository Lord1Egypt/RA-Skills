#!/usr/bin/env python3
"""
Zero-dependency static Markdown linter aligned with default markdownlint / GFM rules.

Checks 12 high-signal formatting rules (MD001, MD010, MD022, MD025, MD028, MD031, MD032,
MD040, MD041, MD047, MD058, MD060) with support for YAML frontmatter, CommonMark code
fences, HTML-comment blank semantics, and markdownlint-disable* comment directives.

Designed as a reusable standard-library-only module (Python 3.8+) with an optional CLI.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import re
import sys
from typing import Any


# Directory names skipped during recursive CLI directory scans
CLI_IGNORED_DIRS = frozenset(
    {
        ".git",
        "node_modules",
        "__pycache__",
        ".venv",
        "venv",
    }
)


# Regex detecting YAML frontmatter opening delimiter lines
FRONTMATTER_OPEN_PATTERN = re.compile(r"^---\s*$")

# Regex detecting YAML frontmatter closing delimiter lines
FRONTMATTER_CLOSE_PATTERN = re.compile(r"^(?:---|\.\.\.)\s*$")

# Regex detecting a non-empty title field inside YAML frontmatter
FRONTMATTER_TITLE_PATTERN = re.compile(r"^\s*title\s*:\s*\S", re.IGNORECASE)

# Regex detecting markdownlint HTML comment directives
LINT_DIRECTIVE_PATTERN = re.compile(
    r"<!--\s*markdownlint-(disable-file|disable-next-line|disable-line|disable|enable)(?:\s+([^>]*?))?\s*-->",
    re.IGNORECASE,
)

# Regex detecting individual markdownlint rule codes (for example MD040)
RULE_CODE_PATTERN = re.compile(r"\bMD\d{3}\b", re.IGNORECASE)

# Regex matching one CommonMark blockquote marker (0 to 3 spaces, '>', and at most one optional space)
SINGLE_BLOCKQUOTE_PATTERN = re.compile(r"^ {0,3}> ?")

# Regex detecting fenced code block opening lines with captured fence marker and info string
FENCE_OPEN_PATTERN = re.compile(r"^\s*(?:(`{3,})([^`]*)$|(~{3,})(.*)$)")

# Regex detecting fenced code block closing delimiter lines
FENCE_CLOSE_PATTERN = re.compile(r"^\s*(`{3,}|~{3,})\s*$")

# Regex detecting top-level ATX headings (levels 1 through 6)
ATX_HEADING_PATTERN = re.compile(r"^ {0,3}(#{1,6})\s+\S")

# Regex detecting top-level HTML h1 opening tags
HTML_H1_PATTERN = re.compile(r"^ {0,3}<h1(?:\s|>)", re.IGNORECASE)

# Regex detecting unordered or ordered Markdown list item lines
LIST_ITEM_PATTERN = re.compile(r"^( *)(?:([-*+])|(\d+[.)]))\s+")

# Regex detecting Markdown thematic breaks so horizontal rules are not misclassified as list items
THEMATIC_BREAK_PATTERN = re.compile(
    r"^ {0,3}(?:-\s*-\s*-[-\s]*|\*\s*\*\s*\*[\*\s]*|_\s*_\s*_[_\s]*)$"
)

# Regex detecting GFM table delimiter rows
TABLE_DELIMITER_PATTERN = re.compile(
    r"^\s*\|?\s*:?-{1,}:?(?:\s*\|\s*:?-{1,}:?)*\s*\|?\s*$"
)

# Regex detecting top-level blockquote lines
TOP_BLOCKQUOTE_PATTERN = re.compile(r"^ {0,3}>")

# Standard markdownlint rule alias map to canonical MDxxx codes
RULE_ALIAS_MAP: dict[str, str] = {
    "heading-increment": "MD001",
    "no-hard-tabs": "MD010",
    "blanks-around-headings": "MD022",
    "single-title": "MD025",
    "single-h1": "MD025",
    "no-blanks-blockquote": "MD028",
    "blanks-around-fences": "MD031",
    "blanks-around-lists": "MD032",
    "fenced-code-language": "MD040",
    "first-line-heading": "MD041",
    "first-line-h1": "MD041",
    "single-trailing-newline": "MD047",
    "blanks-around-tables": "MD058",
    "table-column-style": "MD060",
}


@dataclass(frozen=True)
class MarkdownViolation:
    """
    Represents a single Markdown formatting violation detected during static analysis.
    """

    # 1-based line number containing the violation
    line_no: int

    # Canonical uppercase markdownlint rule code (for example MD032 or MD040)
    rule_code: str

    # Stable per-violation signature for incremental diff deduplication
    signature: str

    # Default English remediation message
    message: str

    # Optional structured format parameters for localized renderers
    params: tuple[tuple[str, Any], ...] = ()


def normalize_newlines(text: str) -> str:
    """
    Normalizes CRLF and CR line endings to LF for deterministic line-based analysis.

    :param text: Raw document text
    :returns: Text using LF line endings only
    """

    return text.replace("\r\n", "\n").replace("\r", "\n")


def is_blank_line_for_lint(line: str | None) -> bool:
    """
    Determines whether a single line counts as blank under markdownlint semantics (ignoring complete HTML comments and quote markers).

    :param line: Single line text, or None to represent document boundaries
    :returns: True when the line is treated as blank for spacing checks
    """

    if line is None or not line.strip():
        return True

    # Strip complete inline HTML comment segments (not unmatched '-->' prose arrows)
    remaining = line
    while True:
        start_idx = remaining.find("<!--")
        if start_idx == -1:
            break

        end_idx = remaining.find("-->", start_idx + 4)
        if end_idx == -1:
            remaining = remaining[:start_idx]
            break

        remaining = remaining[:start_idx] + remaining[end_idx + 3 :]

    # Treat lines containing only blockquote markers and whitespace as blank
    return not remaining.replace(">", "").strip()


def parse_directive_rules(raw_rules: str | None) -> set[str]:
    """
    Parses rule codes and aliases from a markdownlint HTML comment directive.

    :param raw_rules: Optional rule list segment following the directive action
    :returns: Set of canonical uppercase rule codes, {"*"} when omitted, or empty set when only unknown rules are named
    """

    if raw_rules is None or not raw_rules.strip():
        return {"*"}

    resolved: set[str] = set()
    for match in RULE_CODE_PATTERN.findall(raw_rules):
        resolved.add(match.upper())

    for token in re.split(r"[\s,]+", raw_rules.strip().lower()):
        mapped = RULE_ALIAS_MAP.get(token)
        if mapped is not None:
            resolved.add(mapped)

    return resolved


def mask_inline_code_and_escapes(line: str) -> str:
    """
    Masks inline code spans and backslash escapes with placeholder characters so table pipe parsing stays accurate.

    :param line: Single line of Markdown text
    :returns: Same-length string with inline code and escaped punctuation masked
    """

    chars = list(line)
    length = len(chars)
    idx = 0
    while idx < length:
        if chars[idx] == "\\" and idx + 1 < length:
            chars[idx] = "x"
            chars[idx + 1] = "x"
            idx += 2
            continue

        if chars[idx] == "`":
            tick_end = idx
            while tick_end < length and chars[tick_end] == "`":
                tick_end += 1

            tick_len = tick_end - idx
            pos = tick_end
            closed = False
            while pos < length:
                if chars[pos] != "`":
                    pos += 1
                    continue

                run_end = pos
                while run_end < length and chars[run_end] == "`":
                    run_end += 1

                if (run_end - pos) == tick_len:
                    for fill_idx in range(idx, run_end):
                        chars[fill_idx] = "x"

                    idx = run_end
                    closed = True
                    break

                pos = run_end

            if not closed:
                idx = tick_end

            continue

        idx += 1

    return "".join(chars)


def strip_blockquote_prefix(line: str, max_depth: int | None = None) -> tuple[int, str]:
    """
    Splits leading CommonMark blockquote markers from the remaining body while preserving body indentation.

    :param line: Raw Markdown line
    :param max_depth: Optional maximum number of blockquote levels to strip
    :returns: Tuple of (stripped blockquote depth, remaining line body with indentation intact)
    """

    depth = 0
    pos = 0
    while max_depth is None or depth < max_depth:
        match = SINGLE_BLOCKQUOTE_PATTERN.match(line[pos:])
        if match is None:
            break

        depth += 1
        pos += match.end()

    return (depth, line[pos:])


def is_list_item_line(line: str) -> tuple[bool, int]:
    """
    Checks whether a line body starts an unordered or ordered list item while excluding thematic breaks.

    :param line: Single line with any blockquote prefix removed
    :returns: Tuple of (is_list_item, leading_space_indent)
    """

    if THEMATIC_BREAK_PATTERN.match(line) is not None:
        return (False, 0)

    match = LIST_ITEM_PATTERN.match(line)
    if match is None:
        return (False, 0)

    return (True, len(match.group(1)))


def is_table_delimiter_row(masked_body: str) -> bool:
    """
    Checks whether a masked line body is a valid GFM table alignment delimiter row.

    :param masked_body: Blockquote-stripped and inline-code-masked line text
    :returns: True when the line is a valid GFM table delimiter row
    """

    if "|" not in masked_body:
        return False

    return TABLE_DELIMITER_PATTERN.match(masked_body) is not None


def check_table_column_style(masked_rows: list[tuple[int, str]]) -> int | None:
    """
    Validates GFM table pipe spacing under MD060 default mode (aligned, compact, or tight).

    :param masked_rows: Sequence of (1-based line number, masked row text) pairs
    :returns: First offending 1-based line number when no consistent style matches, otherwise None
    """

    # Normalize outer whitespace before comparing pipe geometry across rows
    stripped_rows: list[tuple[int, str]] = [
        (line_no, body.strip())
        for line_no, body in masked_rows
    ]

    # Accept aligned tables where every row places pipe columns at identical offsets
    pipe_positions = [
        [idx for idx, ch in enumerate(text) if ch == "|"]
        for _, text in stripped_rows
    ]
    if pipe_positions and all(pos == pipe_positions[0] for pos in pipe_positions):
        return None

    # Otherwise verify that all rows consistently use either compact ('| cell |') or tight ('|cell|') spacing
    all_compact = True
    all_tight = True
    compact_rows = 0
    tight_rows = 0
    first_non_compact: int | None = None
    first_non_tight: int | None = None
    for line_no, text in stripped_rows:
        has_leading = text.startswith("|")
        has_trailing = text.endswith("|")
        inner = text[1 if has_leading else 0 : len(text) - 1 if has_trailing else len(text)]
        cells = inner.split("|")

        row_compact = True
        row_tight = True
        for cell_idx, cell in enumerate(cells):
            needs_left = has_leading or cell_idx > 0
            needs_right = has_trailing or cell_idx < (len(cells) - 1)

            if needs_left and not cell.startswith(" "):
                row_compact = False

            if needs_right and not cell.endswith(" "):
                row_compact = False

            if cell == "" and (needs_left or needs_right):
                row_compact = False

            if needs_left and cell.startswith(" "):
                row_tight = False

            if needs_right and cell.endswith(" "):
                row_tight = False

        if row_compact:
            compact_rows += 1
        else:
            all_compact = False
            if first_non_compact is None:
                first_non_compact = line_no

        if row_tight:
            tight_rows += 1
        else:
            all_tight = False
            if first_non_tight is None:
                first_non_tight = line_no

    if all_compact or all_tight:
        return None

    if tight_rows > compact_rows and first_non_tight is not None:
        return first_non_tight

    return first_non_compact


def lint_markdown_text(
    text: str,
    skip_md041: bool = False,
) -> list[MarkdownViolation]:
    """
    Runs high-signal GFM and default markdownlint checks against a full Markdown document string.

    :param text: Complete Markdown text (LF or CRLF line endings)
    :param skip_md041: When True, skips MD041 first-line heading validation
    :returns: List of detected MarkdownViolation records ordered by line number and rule code
    """

    # Strip optional leading UTF-8 BOM and skip empty documents
    text = text.lstrip("\ufeff")
    if not text:
        return []

    normalized = normalize_newlines(text)
    lines = normalized.split("\n")
    if normalized.endswith("\n"):
        lines = lines[:-1]

    line_count = len(lines)
    if line_count == 0:
        return []

    # Parse optional YAML frontmatter and detect frontmatter title declarations
    frontmatter_end_idx = -1
    has_frontmatter_title = False
    if FRONTMATTER_OPEN_PATTERN.match(lines[0]) is not None:
        for idx in range(1, line_count):
            if FRONTMATTER_CLOSE_PATTERN.match(lines[idx]) is not None:
                frontmatter_end_idx = idx
                break

        if frontmatter_end_idx != -1:
            for idx in range(1, frontmatter_end_idx):
                if FRONTMATTER_TITLE_PATTERN.match(lines[idx]) is not None:
                    has_frontmatter_title = True
                    break

    content_start_idx = frontmatter_end_idx + 1

    # Pass 1: Track fenced code blocks, indented code blocks, HTML comments, and directives
    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_bq_depth = 0
    fence_max_close_indent = 3
    in_html_comment = False
    prev_was_blank = True
    in_list_context = False
    list_bq_depth = 0
    list_content_indent = 0

    is_fence_line = [False] * line_count
    is_fence_open = [False] * line_count
    is_fence_close = [False] * line_count
    fence_info_missing = [False] * line_count
    is_indented_code_line = [False] * line_count
    is_comment_line = [False] * line_count

    disabled_file_rules: set[str] = set()
    active_disabled_rules: set[str] = set()
    line_disabled_rules: list[set[str]] = [set() for _ in range(line_count)]

    for idx in range(content_start_idx, line_count):
        raw_line = lines[idx]
        line_disabled_rules[idx].update(active_disabled_rules)

        if in_fence:
            bq_depth, body = strip_blockquote_prefix(raw_line)
            if fence_bq_depth > 0 and bq_depth < fence_bq_depth:
                # Leaving a blockquote terminates any unclosed fence inside it
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_bq_depth = 0
                fence_max_close_indent = 3
            else:
                is_fence_line[idx] = True
                close_indent = len(body) - len(body.lstrip(" "))
                close_match = FENCE_CLOSE_PATTERN.match(body)
                if (
                    close_match is not None and
                    bq_depth == fence_bq_depth and
                    close_indent <= fence_max_close_indent and
                    close_match.group(1)[0] == fence_char and
                    len(close_match.group(1)) >= fence_len
                ):
                    in_fence = False
                    fence_char = ""
                    fence_len = 0
                    fence_bq_depth = 0
                    fence_max_close_indent = 3
                    is_fence_close[idx] = True

                prev_was_blank = False
                continue

        bq_depth, body = strip_blockquote_prefix(raw_line)
        if not in_html_comment:
            if not body.strip():
                prev_was_blank = True
            else:
                leading_spaces = len(body) - len(body.lstrip(" "))
                prev_indented = idx > content_start_idx and is_indented_code_line[idx - 1]
                inside_active_list = in_list_context and bq_depth == list_bq_depth
                base_indent = list_content_indent if inside_active_list else 0
                if leading_spaces >= base_indent + 4 and (prev_was_blank or prev_indented):
                    is_indented_code_line[idx] = True
                    prev_was_blank = False
                    continue

                open_match = FENCE_OPEN_PATTERN.match(body)
                if open_match is not None and leading_spaces <= base_indent + 3:
                    if inside_active_list and leading_spaces < base_indent:
                        if leading_spaces < 2:
                            in_list_context = False
                            list_content_indent = 0
                            base_indent = 0
                        else:
                            list_content_indent = leading_spaces
                            base_indent = leading_spaces

                    marker = open_match.group(1) or open_match.group(3)
                    info = open_match.group(2) if open_match.group(1) is not None else open_match.group(4)
                    in_fence = True
                    fence_char = marker[0]
                    fence_len = len(marker)
                    fence_bq_depth = bq_depth
                    fence_max_close_indent = base_indent + 3
                    is_fence_line[idx] = True
                    is_fence_open[idx] = True
                    fence_info_missing[idx] = not bool((info or "").strip())
                    prev_was_blank = False
                    continue

                list_match = None if THEMATIC_BREAK_PATTERN.match(body) is not None else LIST_ITEM_PATTERN.match(body)
                if list_match is not None and len(list_match.group(1)) <= 3:
                    in_list_context = True
                    list_bq_depth = bq_depth
                    list_content_indent = len(list_match.group(0))
                elif inside_active_list and list_match is not None:
                    list_content_indent = len(list_match.group(0))
                elif inside_active_list and leading_spaces >= max(2, list_content_indent):
                    pass
                else:
                    in_list_context = False
                    list_content_indent = 0

                prev_was_blank = False

        # Scan real HTML comments on the line while masking inline code spans outside open comments
        masked_for_open = mask_inline_code_and_escapes(raw_line)
        saw_comment_token = in_html_comment
        outside_parts: list[str] = []
        comment_segments: list[str] = []
        scan_pos = 0
        line_len = len(raw_line)
        while scan_pos < line_len:
            if in_html_comment:
                end_pos = raw_line.find("-->", scan_pos)
                if end_pos == -1:
                    comment_segments.append(raw_line[scan_pos:])
                    scan_pos = line_len
                else:
                    comment_segments.append(raw_line[scan_pos : end_pos + 3])
                    in_html_comment = False
                    scan_pos = end_pos + 3
            else:
                start_pos = masked_for_open.find("<!--", scan_pos)
                if start_pos == -1:
                    outside_parts.append(raw_line[scan_pos:])
                    scan_pos = line_len
                else:
                    saw_comment_token = True
                    outside_parts.append(raw_line[scan_pos:start_pos])
                    end_pos = raw_line.find("-->", start_pos + 4)
                    if end_pos == -1:
                        comment_segments.append(raw_line[start_pos:])
                        in_html_comment = True
                        scan_pos = line_len
                    else:
                        comment_segments.append(raw_line[start_pos : end_pos + 3])
                        scan_pos = end_pos + 3

        if saw_comment_token and not "".join(outside_parts).replace(">", "").strip():
            is_comment_line[idx] = True

        # Apply markdownlint directives strictly inside real HTML comment segments
        for segment in comment_segments:
            for directive_match in LINT_DIRECTIVE_PATTERN.finditer(segment):
                action = directive_match.group(1).lower()
                rules = parse_directive_rules(directive_match.group(2))
                if not rules:
                    continue

                if action == "disable-file":
                    disabled_file_rules.update(rules)
                elif action == "disable":
                    active_disabled_rules.update(rules)
                    line_disabled_rules[idx].update(rules)
                elif action == "enable":
                    if "*" in rules:
                        active_disabled_rules.clear()
                    else:
                        active_disabled_rules.difference_update(rules)
                elif action == "disable-line":
                    line_disabled_rules[idx].update(rules)
                elif action == "disable-next-line" and idx + 1 < line_count:
                    line_disabled_rules[idx + 1].update(rules)

    def is_rule_disabled(line_idx: int, rule_code: str) -> bool:
        """
        Checks whether a rule is suppressed on line_idx by markdownlint comment directives.

        :param line_idx: 0-based line index
        :param rule_code: Canonical uppercase rule code
        :returns: True when suppressed
        """

        if "*" in disabled_file_rules or rule_code in disabled_file_rules:
            return True

        disabled_on_line = line_disabled_rules[line_idx]
        return "*" in disabled_on_line or rule_code in disabled_on_line

    def is_blank_at(line_idx: int | None) -> bool:
        """
        Determines whether line_idx counts as blank using Pass-1 stateful comment tracking.

        :param line_idx: 0-based line index, or None for document/frontmatter boundaries
        :returns: True when the line is empty, quote-only, or a standalone HTML comment line
        """

        if line_idx is None or line_idx < content_start_idx or line_idx >= line_count:
            return True

        if is_comment_line[line_idx]:
            return True

        return not lines[line_idx].replace(">", "").strip()

    def prev_idx_for_blank(line_idx: int) -> int | None:
        """
        Returns the preceding content line index, or None at the document/frontmatter start.

        :param line_idx: 0-based line index
        :returns: Preceding 0-based line index or None
        """

        if line_idx <= content_start_idx:
            return None

        return line_idx - 1

    def next_idx_for_blank(line_idx: int) -> int | None:
        """
        Returns the following content line index, or None at the document end.

        :param line_idx: 0-based line index
        :returns: Following 0-based line index or None
        """

        if line_idx + 1 >= line_count:
            return None

        return line_idx + 1

    violations: list[MarkdownViolation] = []

    def add_violation(
        line_idx: int,
        rule_code: str,
        message: str,
        signature: str | None = None,
        params: tuple[tuple[str, Any], ...] = (),
    ) -> None:
        """
        Records a Markdown formatting violation unless suppressed by a markdownlint directive.

        :param line_idx: 0-based line index
        :param rule_code: Canonical uppercase rule code
        :param message: Default English remediation message
        :param signature: Optional custom deduplication signature (defaults to stripped line text)
        :param params: Optional structured parameters for localized message rendering
        """

        if is_rule_disabled(line_idx, rule_code):
            return

        resolved_sig = signature if signature is not None else lines[line_idx].strip()
        violations.append(
            MarkdownViolation(
                line_no=line_idx + 1,
                rule_code=rule_code,
                signature=resolved_sig,
                message=message,
                params=params,
            )
        )

    # Pass 2: Check MD010, MD040, MD031, MD041, MD025, MD001, MD022, and MD028
    first_content_checked = False
    h1_count = 1 if has_frontmatter_title else 0
    prev_heading_level = 1 if has_frontmatter_title else 0
    last_nonblank_is_top_bq = False
    saw_pure_blank_since_bq = False

    for idx in range(content_start_idx, line_count):
        raw_line = lines[idx]

        # Flag hard tabs across both prose and code blocks (MD010)
        if "\t" in raw_line:
            add_violation(idx, "MD010", "MD010 replace hard tab (\\t) with spaces")

        # Check fenced code block language and surrounding blank lines (MD040 / MD031 / MD028)
        if is_fence_open[idx]:
            is_top_bq = TOP_BLOCKQUOTE_PATTERN.match(raw_line) is not None
            if is_top_bq and last_nonblank_is_top_bq and saw_pure_blank_since_bq:
                add_violation(
                    idx,
                    "MD028",
                    "MD028 avoid blank line between adjacent blockquotes (merge with '>' or use list items '- >')",
                )

            if fence_info_missing[idx]:
                add_violation(idx, "MD040", "MD040 specify a language on fenced code block (e.g. ```text)")

            if not is_blank_at(prev_idx_for_blank(idx)):
                add_violation(idx, "MD031", "MD031 add a blank line before fenced code block")

            if not first_content_checked:
                first_content_checked = True
                if not skip_md041 and not has_frontmatter_title:
                    add_violation(
                        idx,
                        "MD041",
                        "MD041 first line should be a top-level '# <Title>' heading",
                        signature="MD041",
                    )

            last_nonblank_is_top_bq = is_top_bq
            saw_pure_blank_since_bq = False
            continue

        if is_fence_close[idx]:
            if not is_blank_at(next_idx_for_blank(idx)):
                add_violation(idx, "MD031", "MD031 add a blank line after fenced code block")

            last_nonblank_is_top_bq = TOP_BLOCKQUOTE_PATTERN.match(raw_line) is not None
            saw_pure_blank_since_bq = False
            continue

        if is_fence_line[idx]:
            continue

        # Handle indented code blocks without skipping MD041 first-line validation
        if is_indented_code_line[idx]:
            if not first_content_checked:
                first_content_checked = True
                if not skip_md041 and not has_frontmatter_title:
                    add_violation(
                        idx,
                        "MD041",
                        "MD041 first line should be a top-level '# <Title>' heading",
                        signature="MD041",
                    )

            last_nonblank_is_top_bq = False
            saw_pure_blank_since_bq = False
            continue

        # Track pure blank lines and standalone HTML comments for blockquote continuity (MD028)
        if not raw_line.strip():
            if last_nonblank_is_top_bq:
                saw_pure_blank_since_bq = True

            continue

        if is_comment_line[idx]:
            last_nonblank_is_top_bq = False
            saw_pure_blank_since_bq = False
            continue

        if TOP_BLOCKQUOTE_PATTERN.match(raw_line) is not None:
            if last_nonblank_is_top_bq and saw_pure_blank_since_bq:
                add_violation(
                    idx,
                    "MD028",
                    "MD028 avoid blank line between adjacent blockquotes (merge with '>' or use list items '- >')",
                )

            last_nonblank_is_top_bq = True
            saw_pure_blank_since_bq = False
        else:
            last_nonblank_is_top_bq = False
            saw_pure_blank_since_bq = False

        # Verify first content line is a top-level heading (MD041)
        heading_match = ATX_HEADING_PATTERN.match(raw_line)
        is_html_h1 = HTML_H1_PATTERN.match(raw_line) is not None
        if not first_content_checked:
            first_content_checked = True
            if not skip_md041 and not has_frontmatter_title:
                is_h1 = (
                    (heading_match is not None and len(heading_match.group(1)) == 1) or
                    is_html_h1
                )
                if not is_h1:
                    add_violation(
                        idx,
                        "MD041",
                        "MD041 first line should be a top-level '# <Title>' heading",
                        signature="MD041",
                    )

        # Track top-level HTML <h1> headings for MD025 and MD001 hierarchy checks
        if is_html_h1 and heading_match is None:
            h1_count += 1
            if h1_count > 1:
                add_violation(idx, "MD025", "MD025 keep only one top-level '#' heading per document")

            prev_heading_level = 1

        # Verify ATX heading hierarchy, single H1, and surrounding blank lines (MD025 / MD001 / MD022)
        if heading_match is not None:
            level = len(heading_match.group(1))
            if level == 1:
                h1_count += 1
                if h1_count > 1:
                    add_violation(idx, "MD025", "MD025 keep only one top-level '#' heading per document")

            if prev_heading_level > 0 and level > prev_heading_level + 1:
                add_violation(
                    idx,
                    "MD001",
                    f"MD001 heading level jumped from h{prev_heading_level} to h{level}",
                    params=(("prev", prev_heading_level), ("level", level)),
                )

            prev_heading_level = level
            if not is_blank_at(prev_idx_for_blank(idx)):
                add_violation(idx, "MD022", "MD022 add a blank line before heading")

            if not is_blank_at(next_idx_for_blank(idx)):
                add_violation(idx, "MD022", "MD022 add a blank line after heading")

    # Pass 3: Detect GFM tables and check surrounding blank lines and pipe style (MD058 / MD060)
    is_table_line = [False] * line_count
    idx = content_start_idx
    while idx < line_count:
        if (
            is_fence_line[idx] or
            is_indented_code_line[idx] or
            is_comment_line[idx] or
            not lines[idx].strip()
        ):
            idx += 1
            continue

        bq_depth, body = strip_blockquote_prefix(lines[idx])
        masked_body = mask_inline_code_and_escapes(body)
        if (
            idx + 1 < line_count and
            "|" in masked_body and
            not is_fence_line[idx + 1] and
            not is_comment_line[idx + 1]
        ):
            next_bq_depth, next_body = strip_blockquote_prefix(lines[idx + 1])
            next_masked = mask_inline_code_and_escapes(next_body)
            if next_bq_depth == bq_depth and is_table_delimiter_row(next_masked):
                table_start = idx
                table_end = idx + 1
                table_rows: list[tuple[int, str]] = [
                    (idx + 1, masked_body),
                    (idx + 2, next_masked),
                ]
                scan = idx + 2
                while scan < line_count:
                    if is_fence_line[scan] or is_comment_line[scan] or not lines[scan].strip():
                        break

                    row_bq, row_body = strip_blockquote_prefix(lines[scan])
                    if row_bq != bq_depth:
                        break

                    if ATX_HEADING_PATTERN.match(row_body) is not None:
                        break

                    row_is_list, _ = is_list_item_line(row_body)
                    if row_is_list:
                        break

                    row_masked = mask_inline_code_and_escapes(row_body)
                    if "|" not in row_masked:
                        break

                    table_end = scan
                    table_rows.append((scan + 1, row_masked))
                    scan += 1

                for t_idx in range(table_start, table_end + 1):
                    is_table_line[t_idx] = True

                if not is_blank_at(prev_idx_for_blank(table_start)):
                    add_violation(table_start, "MD058", "MD058 add a blank line before table")

                if not is_blank_at(next_idx_for_blank(table_end)):
                    add_violation(table_end, "MD058", "MD058 add a blank line after table")

                bad_style_line = check_table_column_style(table_rows)
                if bad_style_line is not None:
                    add_violation(
                        bad_style_line - 1,
                        "MD060",
                        "MD060 use consistent spaces around table pipes (e.g. '| col |' and '| --- |')",
                    )

                idx = table_end + 1
                continue

        idx += 1

    # Pass 4: Detect outer list blocks and verify surrounding blank lines (MD032)
    idx = content_start_idx
    while idx < line_count:
        if (
            is_fence_line[idx] or
            is_indented_code_line[idx] or
            is_comment_line[idx] or
            is_table_line[idx] or
            not lines[idx].strip()
        ):
            idx += 1
            continue

        bq_depth, body = strip_blockquote_prefix(lines[idx])
        starts_list, start_indent = is_list_item_line(body)
        if not starts_list or start_indent > 3:
            idx += 1
            continue

        # Record outer list start and check blank line before list
        list_start = idx
        if not is_blank_at(prev_idx_for_blank(list_start)):
            add_violation(list_start, "MD032", "MD032 add a blank line before list")

        # Advance through nested items, indented continuations, and fenced blocks inside the list
        list_end = idx
        scan = idx + 1
        while scan < line_count:
            if is_fence_line[scan]:
                fence_bq, fence_body = strip_blockquote_prefix(lines[scan], max_depth=bq_depth)
                fence_indent = len(fence_body) - len(fence_body.lstrip(" "))
                if fence_bq == bq_depth and (fence_indent >= 2 or not is_fence_open[scan]):
                    list_end = scan
                    scan += 1
                    continue

                break

            if is_blank_at(scan):
                lookahead = scan + 1
                while lookahead < line_count and is_blank_at(lookahead):
                    lookahead += 1

                if lookahead >= line_count:
                    break

                la_bq, la_body = strip_blockquote_prefix(lines[lookahead], max_depth=bq_depth)
                if la_bq != bq_depth:
                    break

                la_is_list, _ = is_list_item_line(la_body)
                la_indent = len(la_body) - len(la_body.lstrip(" "))
                if la_is_list or la_indent >= 2:
                    scan = lookahead
                    continue

                break

            cur_bq, cur_body = strip_blockquote_prefix(lines[scan], max_depth=bq_depth)
            if cur_bq != bq_depth:
                break

            cur_is_list, _ = is_list_item_line(cur_body)
            cur_indent = len(cur_body) - len(cur_body.lstrip(" "))
            if cur_is_list or cur_indent >= 2:
                list_end = scan
                scan += 1
                continue

            break

        # Verify blank line after outer list block
        if not is_blank_at(next_idx_for_blank(list_end)):
            add_violation(list_end, "MD032", "MD032 add a blank line after list")

        idx = list_end + 1

    # Pass 5: Verify file ends with a single trailing newline (MD047)
    if not normalized.endswith("\n") or normalized.endswith("\n\n"):
        add_violation(
            line_count - 1,
            "MD047",
            "MD047 end file with a single trailing newline",
            signature="MD047",
        )

    violations.sort(key=lambda item: (item.line_no, item.rule_code))
    return violations


def collect_target_files(raw_inputs: list[str]) -> list[tuple[str, Path]]:
    """
    Expands CLI file and directory arguments into a deduplicated, deterministic list of Markdown files.

    :param raw_inputs: Raw file or directory paths supplied on the command line
    :returns: List of (display_path, resolved_path) pairs
    """

    targets: list[tuple[str, Path]] = []
    seen_keys: set[str] = set()

    def add_target(display: str, candidate: Path) -> None:
        """
        Adds a file target unless its normalized absolute path has already been queued.
        """

        norm_key = os.path.normcase(os.path.abspath(str(candidate)))
        if norm_key in seen_keys:
            return

        seen_keys.add(norm_key)
        targets.append((display, candidate))

    for raw_entry in raw_inputs:
        entry_path = Path(raw_entry)
        if entry_path.is_dir():
            discovered: list[Path] = []
            for root_str, dir_names, file_names in os.walk(entry_path):
                dir_names[:] = sorted(
                    name for name in dir_names if name not in CLI_IGNORED_DIRS
                )
                for file_name in sorted(file_names):
                    candidate = Path(root_str) / file_name
                    if candidate.suffix.lower() in (".md", ".markdown"):
                        discovered.append(candidate)

            for item in discovered:
                add_target(str(item), item)
        else:
            add_target(raw_entry, entry_path)

    return targets


def main(argv: list[str] | None = None) -> int:
    """
    Standalone CLI entrypoint for checking one or more Markdown files or directories.

    :param argv: Optional argument list (defaults to sys.argv)
    :returns: Exit code 0 when all files pass, 1 when violations or read errors occur
    """

    # Ensure non-ASCII paths and messages render safely across terminal codepages
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Static Markdown linter aligned with default markdownlint / GFM rules.",
    )
    parser.add_argument("files", nargs="+", help="Markdown file or directory path(s) to check")
    parser.add_argument(
        "--skip-md041",
        action="store_true",
        help="Skip MD041 first-line top-level heading validation",
    )
    args = parser.parse_args(argv)

    has_findings = False
    for display_path, file_path in collect_target_files(args.files):
        try:
            content = file_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            sys.stderr.write(f"[markdown-lint] main() > Failed to read file. Path: \"{display_path}\", Error: \"{exc}\"\n")
            has_findings = True
            continue

        file_violations = lint_markdown_text(content, skip_md041=args.skip_md041)
        for item in file_violations:
            print(f"{display_path}:{item.line_no} {item.message}")
            has_findings = True

    return 1 if has_findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
