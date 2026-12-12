"""First-layer ATS required-field audit, independent of canonical completeness."""

from __future__ import annotations

import re
from typing import Any


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _normal(value: Any) -> str:
    return re.sub(r"\s+", "", _clean(value)).replace("*", "").lower()


def canonical_field_values(canonical: dict[str, Any]) -> dict[str, str]:
    """Flatten canonical Profile V2 facts without adding any inferred facts."""
    values: dict[str, str] = {}
    for section, payload in (canonical.get("sections") or {}).items():
        if not isinstance(payload, dict):
            continue
        for index, entry in enumerate(payload.get("entries") or []):
            if isinstance(entry, dict):
                for label, value in entry.items():
                    if _clean(value):
                        values[f"{section}[{index}].{label}"] = _clean(value)
        for label, value in (payload.get("values") or {}).items():
            if _clean(value):
                values[f"{section}.{label}"] = _clean(value)
    return values


def _candidate_key(field: dict[str, Any], available: dict[str, str], seen: dict[str, int]) -> str | None:
    explicit = _clean(field.get("canonical_key"))
    if explicit in available:
        return explicit
    section, index, label = _clean(field.get("section")), field.get("index"), _clean(field.get("label"))
    if section and isinstance(index, int):
        possible = f"{section}[{index}].{label}"
        if possible in available:
            return possible
    if section:
        possible = f"{section}.{label}"
        if possible in available:
            return possible
    # A label fallback is allowed only when the exact canonical label occurs
    # once, or when DOM occurrence order maps to repeated canonical records.
    matching = [key for key in available if _normal(key.rsplit(".", 1)[-1]) == _normal(label)]
    offset = seen.get(_normal(label), 0)
    seen[_normal(label)] = offset + 1
    return matching[offset] if offset < len(matching) else None


def audit_required_fields(canonical: dict[str, Any], fields: list[dict[str, Any]]) -> dict[str, Any]:
    """Classify every ATS-required / invalid field, even when Profile has no mapping."""
    expected = canonical_field_values(canonical)
    rows: list[dict[str, Any]] = []
    used_labels: dict[str, int] = {}
    for field in fields:
        if not isinstance(field, dict):
            continue
        required = bool(field.get("required"))
        validation = bool(field.get("validation_error"))
        if not required and not validation:
            continue
        label = _clean(field.get("label")) or "未命名必填字段"
        key = _candidate_key(field, expected, used_labels)
        actual = _clean(field.get("actual"))
        canonical_value = expected.get(key, "") if key else ""
        if not canonical_value:
            status = "NEED_USER_INPUT"
        elif not actual:
            status = "MISMATCH"
        elif _normal(actual) == _normal(canonical_value):
            status = "MATCH"
        else:
            status = "MISMATCH"
        display = _clean(field.get("display")) or label
        rows.append({
            "field": display, "required": True, "actual": actual or "empty",
            "canonical": canonical_value or "无", "canonical_key": key or "",
            "validation_error": validation, "status": status,
        })
    blocked = [row["field"] for row in rows if row["status"] != "MATCH"]
    needs_user = [row["field"] for row in rows if row["status"] == "NEED_USER_INPUT"]
    mismatches = [row["field"] for row in rows if row["status"] == "MISMATCH"]
    status = "PASS" if not blocked else "BLOCKED_NEED_USER_INPUT" if needs_user else "BLOCKED_MISMATCH"
    return {"status": status, "rows": rows, "needs_user_input": needs_user, "mismatches": mismatches,
            "blocked_fields": blocked, "scanned_required_field_count": len(rows)}
