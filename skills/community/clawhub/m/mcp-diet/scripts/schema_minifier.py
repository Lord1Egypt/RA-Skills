"""Deterministic JSON Schema token estimator, minifier, and bloat diagnostician."""

from __future__ import annotations

import copy
import json
import math
import re
from typing import Any, Dict, List, Set, Tuple

# Structural punctuation adds extra BPE token splits in JSON schemas.
_STRUCT_PUNCT_RE = re.compile(r'[\{\}\[\]:,"]')
_WHITESPACE_RE = re.compile(r"\s+")
_MD_PREFIX_RE = re.compile(r"^(?:[#>*\-]+\s*)+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])(?:\s+|$)|(?<=[。！？])\s*")

# Metadata keys that consume context tokens without changing call validation contracts.
STRIP_SCHEMA_KEYS: Set[str] = {
    "$schema",
    "$id",
    "$comment",
    "title",
    "examples",
    "example",
    "deprecated",
    "readOnly",
    "writeOnly",
    "externalDocs",
    "contentMediaType",
    "contentEncoding",
}


def estimate_tokens(obj: Any) -> int:
    """Estimate LLM BPE token usage for a JSON schema / tool object or text.

    Uses ``utf8_bytes / 3.7`` plus a structural punctuation weight for JSON
    delimiters (``{}[]:,"``) which BPE tokenizers frequently split into
    standalone tokens.
    """
    if obj is None:
        return 0
    if isinstance(obj, str):
        raw = obj
    else:
        raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    if not raw:
        return 0

    utf8_bytes = len(raw.encode("utf-8", errors="replace"))
    punct_count = len(_STRUCT_PUNCT_RE.findall(raw))
    estimated = (utf8_bytes / 3.7) + (punct_count * 0.16)
    return max(1, int(math.ceil(estimated)))


def extract_first_sentence(text: str, max_len: int = 120) -> str:
    """Collapse multi-paragraph marketing prose to a crisp first sentence <= max_len."""
    if not text or not isinstance(text, str):
        return ""

    # Take first non-empty paragraph/line block before double newline or bullet dump
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    first_para = paragraphs[0] if paragraphs else text.strip()
    cleaned = _MD_PREFIX_RE.sub("", first_para)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    if not cleaned:
        return ""

    # Extract first sentence (avoiding common abbreviations like e.g. / i.e. / v1.2)
    masked = re.sub(r"\b(e\.g|i\.e|vs|etc)\.", r"\1<DOT>", cleaned, flags=re.IGNORECASE)
    masked = re.sub(r"(\d)\.(\d)", r"\1<DOT>\2", masked)
    parts = _SENTENCE_SPLIT_RE.split(masked, maxsplit=1)
    sentence = parts[0].replace("<DOT>", ".").strip()
    if not sentence:
        sentence = cleaned

    if len(sentence) <= max_len:
        return sentence

    # Word-boundary safe truncation
    budget = max(8, max_len - 1)
    cut = sentence[:budget].rstrip(" ,;:-")
    if " " in cut and len(cut) > budget * 0.6:
        cut = cut.rsplit(" ", 1)[0].rstrip(" ,;:-")
    return f"{cut}…"


def _minify_node(node: Any, depth: int = 0) -> Any:
    """Recursively minify a JSON Schema node while preserving 100% of type/required contracts."""
    if isinstance(node, list):
        return [_minify_node(item, depth=depth) for item in node]
    if not isinstance(node, dict):
        return copy.deepcopy(node)

    out: Dict[str, Any] = {}
    for key, value in node.items():
        if key in STRIP_SCHEMA_KEYS or key.startswith("x-"):
            continue

        if key == "description":
            if not isinstance(value, str) or not value.strip():
                continue
            if depth == 0:
                # Top-level inputSchema description duplicates tool description
                continue
            if depth == 1:
                short = extract_first_sentence(value, max_len=72)
                if short:
                    out[key] = short
            elif depth == 2:
                short = extract_first_sentence(value, max_len=44)
                if short:
                    out[key] = short
            else:
                # Deeply nested nodes keep types & constraints without prose walls
                continue
            continue

        if key == "properties" and isinstance(value, dict):
            minified_props: Dict[str, Any] = {}
            for prop_name, prop_schema in value.items():
                minified_props[prop_name] = _minify_node(prop_schema, depth=depth + 1)
            out[key] = minified_props
            continue

        if key in {"$defs", "definitions", "patternProperties"} and isinstance(value, dict):
            out[key] = {k: _minify_node(v, depth=depth + 1) for k, v in value.items()}
            continue

        if key in {"items", "additionalProperties"} and isinstance(value, dict):
            out[key] = _minify_node(value, depth=depth + 1)
            continue

        if key in {"oneOf", "anyOf", "allOf"} and isinstance(value, list):
            out[key] = [_minify_node(branch, depth=depth + 1) for branch in value]
            continue

        # Preserve contract keys verbatim (type, required, enum, const, default, format, bounds, etc.)
        out[key] = copy.deepcopy(value)

    return out


def minify_tool_schema(tool: Dict[str, Any]) -> Dict[str, Any]:
    """Minify an MCP tool definition while preserving 100% of parameter types and required fields."""
    if not isinstance(tool, dict):
        return {}

    minified: Dict[str, Any] = {}
    for passthrough in ("tool_id", "server", "name"):
        if passthrough in tool:
            minified[passthrough] = tool[passthrough]

    raw_desc = tool.get("description", "")
    if isinstance(raw_desc, str) and raw_desc.strip():
        minified["description"] = extract_first_sentence(raw_desc, max_len=120)
    else:
        minified["description"] = ""

    raw_schema = tool.get("inputSchema")
    if isinstance(raw_schema, dict):
        minified["inputSchema"] = _minify_node(raw_schema, depth=0)
    elif raw_schema is not None:
        minified["inputSchema"] = copy.deepcopy(raw_schema)
    else:
        minified["inputSchema"] = {"type": "object", "properties": {}}

    return minified


def _schema_depth(node: Any, current: int = 0) -> int:
    if isinstance(node, dict):
        best = current
        for key, val in node.items():
            if key == "properties" and isinstance(val, dict):
                for prop_val in val.values():
                    best = max(best, _schema_depth(prop_val, current + 1))
            elif key in {"items", "additionalProperties"} and isinstance(val, dict):
                best = max(best, _schema_depth(val, current + 1))
            elif key in {"oneOf", "anyOf", "allOf"} and isinstance(val, list):
                for item in val:
                    best = max(best, _schema_depth(item, current + 1))
        return best
    if isinstance(node, list):
        return max((_schema_depth(x, current) for x in node), default=current)
    return current


def _inspect_schema_flags(node: Any) -> Tuple[int, int, int]:
    """Return (max_enum_len, example_hits, metadata_noise_hits)."""
    max_enum = 0
    example_hits = 0
    noise_hits = 0

    def _walk(cur: Any) -> None:
        nonlocal max_enum, example_hits, noise_hits
        if isinstance(cur, dict):
            for k, v in cur.items():
                if k == "enum" and isinstance(v, list):
                    max_enum = max(max_enum, len(v))
                elif k in {"examples", "example"}:
                    example_hits += 1
                elif k in {"$schema", "$id", "$comment", "title", "externalDocs"} or k.startswith("x-"):
                    noise_hits += 1
                _walk(v)
        elif isinstance(cur, list):
            for item in cur:
                _walk(item)

    _walk(node)
    return max_enum, example_hits, noise_hits


def diagnose_schema_bloat(tools: List[Dict[str, Any]]) -> List[str]:
    """Produce concise diagnostic tags explaining why a server's schemas are bloated."""
    if not tools:
        return ["Empty catalog"]

    desc_lengths = [len(str(t.get("description", ""))) for t in tools]
    avg_desc = sum(desc_lengths) / max(1, len(desc_lengths))
    multi_para = sum(1 for t in tools if "\n\n" in str(t.get("description", "")))

    max_depth = 0
    max_enum = 0
    total_examples = 0
    total_noise = 0

    for tool in tools:
        schema = tool.get("inputSchema")
        if isinstance(schema, dict):
            max_depth = max(max_depth, _schema_depth(schema))
            e_len, ex_cnt, n_cnt = _inspect_schema_flags(schema)
            max_enum = max(max_enum, e_len)
            total_examples += ex_cnt
            total_noise += n_cnt

    tags: List[str] = []
    if avg_desc >= 160 or multi_para >= max(1, len(tools) // 4):
        tags.append("Verbose prose")
    if max_depth >= 3:
        tags.append("Deep schemas")
    if max_enum >= 8:
        tags.append("Redundant enums")
    if total_examples >= max(2, len(tools) // 3):
        tags.append("Example bloat")
    if total_noise >= max(3, len(tools) // 2) and len(tags) < 3:
        tags.append("Metadata noise")
    if len(tools) >= 25 and len(tags) < 3:
        tags.append("Tool sprawl")

    if not tags:
        tags.append("Compact")
    return tags[:3]
