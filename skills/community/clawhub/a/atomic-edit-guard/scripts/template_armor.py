"""Sacred config & template overwrite armor against destructive AI writes."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

SHRINK_THRESHOLD_RATIO = 0.40
MIN_SHRINK_GUARD_CHARS = 40
ESCAPED_DOLLAR_RE = re.compile(r"\\\$")


@dataclass
class ArmorResult:
    """Result of evaluating a proposed edit against sacred-config rules."""

    blocked: bool
    rule: str = ""
    category: str = ""
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def sacred_category(file_path: Union[str, Path]) -> Optional[str]:
    """Return the sacred config category if protected, else None."""
    norm = str(file_path).replace("\\", "/")
    lower = norm.lower()
    name = Path(norm).name
    lower_name = name.lower()

    if lower_name == ".env" or lower_name.startswith(".env."):
        return "dotenv"
    if "/.gitlab/merge_request_templates/" in lower or lower.startswith(".gitlab/merge_request_templates/"):
        return "gitlab_mr_template"
    if (
        "/.github/pull_request_template" in lower
        or lower.startswith(".github/pull_request_template")
    ):
        return "github_pr_template"
    if lower_name == "tsconfig.json" or (
        lower_name.startswith("tsconfig.") and lower_name.endswith(".json")
    ):
        return "tsconfig"
    if lower_name == "pyproject.toml":
        return "pyproject"
    return None


def is_sacred_config(file_path: Union[str, Path]) -> bool:
    return sacred_category(file_path) is not None


def _find_lost_escaped_dollars(old_content: str, new_content: str) -> Tuple[int, int, List[str]]:
    old_count = len(ESCAPED_DOLLAR_RE.findall(old_content))
    new_count = len(ESCAPED_DOLLAR_RE.findall(new_content))
    if old_count == 0 or new_count >= old_count:
        return old_count, new_count, []

    new_lines_set = set(new_content.splitlines())
    affected: List[str] = []
    for idx, line in enumerate(old_content.splitlines(), start=1):
        if r"\$" in line and line not in new_lines_set:
            key = line.split("=", 1)[0].strip() if "=" in line else f"line:{idx}"
            # Avoid leaking raw secret values; only show key or line marker
            affected.append(f"L{idx} ({key})" if key and not key.startswith("line:") else f"L{idx}")
    return old_count, new_count, affected[:8]


def check_template_armor(
    file_path: Union[str, Path],
    old_content: Optional[str],
    new_content: Optional[str],
    tool_name: str = "Write",
) -> ArmorResult:
    """Inspect a proposed edit to a sacred config for escape-stripping or >40% shrink."""
    category = sacred_category(file_path)
    if category is None:
        return ArmorResult(blocked=False)
    if old_content is None or new_content is None:
        return ArmorResult(blocked=False, category=category)

    # Rule 1: Protect existing `\$` escapes from being silently stripped
    old_esc, new_esc, affected_lines = _find_lost_escaped_dollars(old_content, new_content)
    if old_esc > 0 and new_esc < old_esc:
        lost = old_esc - new_esc
        return ArmorResult(
            blocked=True,
            rule="ESCAPED_DOLLAR_STRIPPED",
            category=category,
            message=(
                f"Sacred config ({category}) would lose {lost} `\\$` escape sequence(s) "
                f"({old_esc} -> {new_esc}). Preserve escaped dollar signs to prevent shell/env expansion."
            ),
            details={
                "rule": "ESCAPED_DOLLAR_STRIPPED",
                "category": category,
                "old_escaped_dollars": old_esc,
                "new_escaped_dollars": new_esc,
                "affected_locations": affected_lines,
                "tool_name": tool_name,
            },
        )

    # Rule 2: Block violent full-file `Write` shrinking existing sacred config by >40%
    tool_lower = (tool_name or "").strip().lower()
    old_len = len(old_content)
    new_len = len(new_content)
    if tool_lower == "write" and old_len >= MIN_SHRINK_GUARD_CHARS:
        shrink_ratio = 1.0 - (new_len / float(old_len))
        if shrink_ratio > SHRINK_THRESHOLD_RATIO:
            pct = round(shrink_ratio * 100.0, 1)
            old_lines = len(old_content.splitlines())
            new_lines = len(new_content.splitlines())
            return ArmorResult(
                blocked=True,
                rule="DESTRUCTIVE_SHRINK",
                category=category,
                message=(
                    f"Full-file Write on sacred config ({category}) shrinks content by {pct}% "
                    f"({old_len} -> {new_len} chars, {old_lines} -> {new_lines} lines; limit 40%). "
                    "Use targeted Edit instead of overwriting the whole file."
                ),
                details={
                    "rule": "DESTRUCTIVE_SHRINK",
                    "category": category,
                    "old_chars": old_len,
                    "new_chars": new_len,
                    "old_lines": old_lines,
                    "new_lines": new_lines,
                    "shrink_percent": pct,
                    "threshold_percent": int(SHRINK_THRESHOLD_RATIO * 100),
                    "tool_name": tool_name,
                },
            )

    return ArmorResult(blocked=False, category=category)
