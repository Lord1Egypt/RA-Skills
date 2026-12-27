"""
Pure-Python AST & Symbol Navigator for Gemma 4 Developer Skill (gemma4-dev).

Supports two localization modes using strictly the Python standard library
with zero subprocess execution and zero external dependencies:
  1. Live Workspace Mode (--workspace / --query / --outline): Pure-Python
     os.walk + re scanner paired with stdlib `ast` symbol outlining and
     BM25/IDF ranking across live repository files.
  2. Offline AST Multigraph Mode (--graph): Resolves candidate symbols against
     precomputed NetworkX AST graph JSON files using Hybrid Symbol + Source-Body
     BM25/IDF scoring and 1-hop call centrality.
"""

import argparse
import ast
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Set, Tuple, Union

STOP_WORDS: Set[str] = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when", "at",
    "by", "for", "with", "about", "against", "between", "into", "through",
    "during", "before", "after", "above", "below", "to", "from", "up", "down",
    "in", "out", "on", "off", "over", "under", "again", "further", "then",
    "once", "here", "there", "all", "any", "both", "each", "few", "more",
    "most", "other", "some", "such", "no", "nor", "not", "only", "own",
    "same", "so", "than", "too", "very", "can", "will", "just", "don",
    "should", "now", "issue", "bug", "error", "fail", "test", "tests",
    "code", "file", "line", "fix", "please", "help", "expected", "actual",
    "problem", "using", "work", "works", "fastapi", "python",
    "pull", "request", "pr", "github", "com", "http", "https", "link",
    "discussion", "obvious", "typo", "fixes", "address", "closed",
    "author", "commit", "review", "merge", "description", "disclaimer",
    "created", "reported", "steps", "reproduce", "behavior", "solution",
}

SKIP_DIRS: Set[str] = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "node_modules",
    "dist",
    "build",
    "archive",
    "vendor",
    "target",
    ".gemma4-anchors",
}

MAX_SCAN_FILE_BYTES = 1_048_576  # 1 MiB


def _is_test_path(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/").strip().lstrip("/")
    return (
        norm.startswith("tests/")
        or "/tests/" in norm
        or Path(norm).name.startswith("test_")
        or Path(norm).name.endswith("_test.py")
    )


def _is_binary_or_too_large(fpath: Path) -> bool:
    try:
        if fpath.stat().st_size > MAX_SCAN_FILE_BYTES:
            return True
        with fpath.open("rb") as handle:
            sample = handle.read(4096)
        return b"\x00" in sample
    except OSError:
        return True


def extract_candidate_symbols(problem_statement: str) -> List[str]:
    """
    Extracts candidate symbols from a problem statement:
    1. Explicit file/module paths (e.g. pkg/routing.py -> pkg.routing).
    2. Code backtick spans (`...`), exception/error classes, function/method names, decorators.
    3. Distinctive code literals, parameter names, and error message substrings.
    """
    if not problem_statement:
        return []

    candidates: List[str] = []
    seen: Set[str] = set()

    def add_candidate(cand: str) -> None:
        cleaned = cand.strip().strip("'\"`()[]{},:;*<>")
        cleaned = re.sub(r"\.+$", "", cleaned)
        if not cleaned or len(cleaned) < 2:
            return
        if cleaned.lower() in STOP_WORDS:
            return
        if cleaned.isdigit():
            return
        if cleaned not in seen:
            seen.add(cleaned)
            candidates.append(cleaned)

    for match in re.findall(r"`([^`\n]+)`", problem_statement):
        match_clean = match.strip()
        add_candidate(match_clean)
        if "=" in match_clean:
            parts = match_clean.split("=", 1)
            add_candidate(parts[0].strip())
            add_candidate(parts[1].strip())
        clean_parens = re.sub(r"\([^)]*\)", "", match_clean).strip()
        if clean_parens and clean_parens != match_clean:
            add_candidate(clean_parens)
        if "/" in match_clean or "." in match_clean:
            for sub in re.split(r"[/.]", match_clean):
                add_candidate(sub)
            if "/" in match_clean:
                as_mod = match_clean.replace("/", ".")
                if as_mod.endswith(".py"):
                    as_mod = as_mod[:-3]
                add_candidate(as_mod)

    for match in re.findall(r"(?:[\w.-]+/)+[\w.-]+\.py", problem_statement):
        add_candidate(match)
        as_mod = match.replace("/", ".")[:-3]
        add_candidate(as_mod)
        stem = Path(match).stem
        add_candidate(stem)
        for part in Path(match).parts:
            if part.endswith(".py"):
                part = part[:-3]
            add_candidate(part)

    for match in re.findall(r"@([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)*)", problem_statement):
        add_candidate(f"@{match}")
        add_candidate(match)
        for part in match.split("."):
            add_candidate(part)

    for match in re.findall(r"\b[A-Z][a-zA-Z0-9_]*(?:Error|Exception|Warning|Fault)\b", problem_statement):
        add_candidate(match)

    for match in re.findall(r"\b[a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)+\b", problem_statement):
        add_candidate(match)
        for part in match.split("."):
            add_candidate(part)

    for match in re.findall(r"\b([a-zA-Z_]\w{2,})\s*\(", problem_statement):
        add_candidate(match)

    for match in re.findall(r"\b([a-zA-Z_]\w{2,})\s*=", problem_statement):
        add_candidate(match)

    for match in re.findall(r"\b[A-Z][a-zA-Z0-9]*(?:[A-Z][a-zA-Z0-9]*)+\b", problem_statement):
        add_candidate(match)

    for match in re.findall(r"\b_?[a-zA-Z0-9]+_[a-zA-Z0-9_]+\b", problem_statement):
        add_candidate(match)

    for match in re.findall(r"['\"]([a-zA-Z0-9_.-]{3,})['\"]", problem_statement):
        add_candidate(match)

    first_lines = "\n".join(problem_statement.splitlines()[:5])
    for match in re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]{3,}\b", first_lines):
        if match.lower() not in STOP_WORDS:
            add_candidate(match)

    return candidates


def outline_python_file(file_path: Union[str, Path]) -> List[Dict[str, Any]]:
    """
    Parses a Python file with stdlib `ast` and returns a structured outline of
    all classes, functions, and async functions with 1-based line ranges.
    """
    target = Path(file_path)
    source = target.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(source, filename=target.as_posix())
    entries: List[Dict[str, Any]] = []

    def _visit(node: ast.AST, prefix: str = "") -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                qualname = f"{prefix}.{child.name}" if prefix else child.name
                entries.append(
                    {
                        "name": child.name,
                        "qualname": qualname,
                        "kind": type(child).__name__,
                        "line": child.lineno,
                        "end_line": getattr(child, "end_lineno", child.lineno),
                    }
                )
                _visit(child, qualname)

    _visit(tree)
    return entries


def _search_with_python(
    workspace: Path,
    pattern: str,
    *,
    literal: bool = False,
    glob_suffix: Optional[str] = None,
    max_hits: int = 40,
) -> List[Dict[str, Any]]:
    compiled = None
    if not literal:
        try:
            compiled = re.compile(pattern)
        except re.error:
            literal = True

    hits: List[Dict[str, Any]] = []
    for root, dirs, files in os.walk(workspace):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for fname in sorted(files):
            if glob_suffix and not fname.endswith(glob_suffix):
                continue
            fpath = Path(root) / fname
            if fpath.is_symlink() or _is_binary_or_too_large(fpath):
                continue
            rel_file = fpath.relative_to(workspace).as_posix()
            try:
                content = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for idx, line in enumerate(content.splitlines(), 1):
                matched = (pattern in line) if literal else bool(compiled and compiled.search(line))
                if matched:
                    hits.append(
                        {
                            "file": rel_file,
                            "line": idx,
                            "text": line.strip()[:200],
                            "is_test": _is_test_path(rel_file),
                        }
                    )
                    if len(hits) >= max_hits * 3:
                        return hits
    return hits


def search_workspace(
    workspace: Union[str, Path],
    pattern: str,
    *,
    literal: bool = False,
    python_only: bool = True,
    max_hits: int = 35,
) -> Dict[str, Any]:
    """
    Searches a live workspace using pure-Python os.walk + re (skipping common
    vendor/build/anchor directories, binary files, and files >1 MiB).
    Separates implementation hits from test file matches.
    """
    ws = Path(workspace).resolve()
    suffix_arg = ".py" if python_only else None
    raw_hits = _search_with_python(ws, pattern, literal=literal, glob_suffix=suffix_arg, max_hits=max_hits)

    impl_hits = [h for h in raw_hits if not h["is_test"]][:max_hits]
    test_files = sorted({h["file"] for h in raw_hits if h["is_test"]})[:max_hits]
    return {
        "backend": "python",
        "pattern": pattern,
        "impl_hits": impl_hits,
        "test_files": test_files,
    }


def build_workspace_ast_graph(
    workspace: Union[str, Path],
    candidate_files: Optional[List[str]] = None,
    max_files: int = 200,
) -> Dict[str, Any]:
    """
    Builds a lightweight in-memory AST graph (nodes + 1-hop call edges) for
    Python files in a live workspace so resolve_nodes_in_graph can rank symbols
    with BM25/IDF without requiring a precomputed NetworkX JSON artifact.
    """
    ws = Path(workspace).resolve()
    py_files: List[Path] = []

    if candidate_files:
        for rel in candidate_files:
            p = ws / rel
            if p.exists() and p.is_file() and not p.is_symlink() and p.suffix == ".py":
                py_files.append(p)
    else:
        for root, dirs, files in os.walk(ws):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for fname in sorted(files):
                if fname.endswith(".py"):
                    p = Path(root) / fname
                    if not p.is_symlink() and not _is_binary_or_too_large(p):
                        py_files.append(p)
                        if len(py_files) >= max_files:
                            break
            if len(py_files) >= max_files:
                break

    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []
    name_to_ids: Dict[str, List[str]] = defaultdict(list)
    raw_calls: List[Tuple[str, str]] = []

    for fpath in py_files[:max_files]:
        rel = fpath.relative_to(ws).as_posix()
        mod_id = rel[:-3].replace("/", ".")
        try:
            source = fpath.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source, filename=rel)
        except (OSError, SyntaxError):
            continue

        lines = source.splitlines()

        def _collect(parent: ast.AST, prefix: str) -> None:
            for child in ast.iter_child_nodes(parent):
                if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    nid = f"{prefix}.{child.name}"
                    start = max(child.lineno - 1, 0)
                    end = getattr(child, "end_lineno", child.lineno)
                    snippet = "\n".join(lines[start:end])
                    nodes.append(
                        {
                            "id": nid,
                            "name": child.name,
                            "file": rel,
                            "line": child.lineno,
                            "type": type(child).__name__,
                            "text": snippet,
                        }
                    )
                    name_to_ids[child.name].append(nid)
                    for sub in ast.walk(child):
                        if isinstance(sub, ast.Call):
                            if isinstance(sub.func, ast.Name):
                                raw_calls.append((nid, sub.func.id))
                            elif isinstance(sub.func, ast.Attribute):
                                raw_calls.append((nid, sub.func.attr))
                    _collect(child, nid)

        _collect(tree, mod_id)

    for src_id, callee_name in raw_calls:
        for tgt_id in name_to_ids.get(callee_name, []):
            if tgt_id != src_id:
                edges.append({"source": src_id, "target": tgt_id, "type": "calls"})

    return {"nodes": nodes, "edges": edges}


def localize_workspace(
    workspace: Union[str, Path],
    *,
    problem: str = "",
    symbols: Optional[List[str]] = None,
    top_k: int = 5,
) -> Dict[str, Any]:
    """
    End-to-end live workspace localization combining pure-Python search
    with on-the-fly AST + source-body BM25/IDF ranking.
    """
    ws = Path(workspace).resolve()
    query_syms: List[str] = []
    if symbols:
        query_syms.extend(s.strip() for s in symbols if s.strip())
    if problem:
        query_syms.extend(extract_candidate_symbols(problem))

    dedup: List[str] = []
    seen: Set[str] = set()
    for sym in query_syms:
        if sym not in seen:
            seen.add(sym)
            dedup.append(sym)

    if not dedup:
        return {"backend": "none", "symbols": [], "resolved": [], "test_files": []}

    top_terms = [re.escape(s) for s in dedup[:8] if len(s) >= 2]
    pattern = "|".join(top_terms)
    search_res = search_workspace(ws, pattern, literal=False, python_only=True, max_hits=50)

    candidate_files = sorted({h["file"] for h in search_res["impl_hits"]})
    graph = build_workspace_ast_graph(ws, candidate_files=candidate_files or None)
    resolved = resolve_nodes_in_graph(graph, dedup, top_k=top_k)

    return {
        "backend": search_res["backend"],
        "symbols": dedup[:12],
        "resolved": resolved,
        "test_files": search_res["test_files"],
    }


def resolve_nodes_in_graph(
    graph_data: Dict[str, Any],
    query_symbols: List[str],
    top_k: int = 10,
) -> List[Dict[str, Any]]:
    """
    Hybrid Symbol + Source-Body BM25/TF-IDF Scorer:
      1. Scores nodes[*].id and nodes[*].name with high weight for exact/suffix/module path matches.
      2. Scores nodes[*].text using rare-token inverse document frequency (IDF) across the graph.
      3. Boosts score of nodes connected via 'calls' edges to other high-scoring candidates (1-hop centrality).
      4. Prioritizes implementation source nodes over test helper nodes.
    """
    nodes = graph_data.get("nodes", [])
    edges = graph_data.get("edges", [])

    if not nodes or not query_symbols:
        return []

    incoming_calls: Dict[str, List[str]] = defaultdict(list)
    outgoing_calls: Dict[str, List[str]] = defaultdict(list)

    for edge in edges:
        edge_type = edge.get("type", "calls")
        if edge_type == "calls":
            src = edge.get("source")
            tgt = edge.get("target")
            if src and tgt:
                incoming_calls[tgt].append(src)
                outgoing_calls[src].append(tgt)

    num_nodes = len(nodes)
    query_tokens: Set[str] = set()
    for s in query_symbols:
        for tok in re.findall(r"[a-zA-Z_]\w*", s):
            tok_low = tok.lower()
            if len(tok_low) >= 2 and tok_low not in STOP_WORDS:
                query_tokens.add(tok_low)

    doc_freq: Dict[str, int] = defaultdict(int)
    node_tokens_map: List[Counter] = []
    node_lens: List[int] = []

    for node in nodes:
        text = node.get("text") or ""
        node_id = str(node.get("id", ""))
        node_name = str(node.get("name", ""))
        full_text = f"{node_id} {node_name} {text}"
        tokens = [t.lower() for t in re.findall(r"[a-zA-Z_]\w*", full_text)]
        counts = Counter(tokens)
        node_tokens_map.append(counts)
        node_lens.append(len(tokens))
        for qtok in query_tokens:
            if qtok in counts:
                doc_freq[qtok] += 1

    avg_dl = sum(node_lens) / max(num_nodes, 1)

    idf: Dict[str, float] = {}
    for qtok in query_tokens:
        df = doc_freq[qtok]
        idf[qtok] = 0.0 if df == 0 else math.log(1.0 + (num_nodes - df + 0.5) / (df + 0.5))

    k1 = 1.2
    b = 0.75
    base_scores: Dict[str, float] = {}

    for idx, node in enumerate(nodes):
        nid = str(node.get("id", ""))
        nname = str(node.get("name", nid))
        nid_lower = nid.lower()
        nname_lower = nname.lower()
        id_suffix = re.split(r"[.:]", nid)[-1]
        name_suffix = re.split(r"[.:]", nname)[-1]

        symbol_score = 0.0
        for sym in query_symbols:
            sym_clean = sym.strip()
            sym_lower = sym_clean.lower()
            sym_suffix = re.split(r"[.:]", sym_clean)[-1]

            if sym_clean == nid or sym_clean == nname:
                symbol_score = max(symbol_score, 1200.0)
            elif nid.startswith(sym_clean + ".") or nid.startswith(sym_clean + ":") or nid == sym_clean:
                symbol_score = max(symbol_score, 900.0)
            elif sym_suffix and (sym_suffix == id_suffix or sym_suffix == name_suffix):
                symbol_score = max(symbol_score, 600.0)
            elif sym_lower == nid_lower or sym_lower == nname_lower:
                symbol_score = max(symbol_score, 400.0)
            elif sym_suffix and (sym_suffix.lower() == id_suffix.lower() or sym_suffix.lower() == name_suffix.lower()):
                symbol_score = max(symbol_score, 300.0)
            elif len(sym_lower) >= 3 and (sym_lower in nid_lower or sym_lower in nname_lower):
                ratio = len(sym_lower) / max(len(nid), 1)
                symbol_score = max(symbol_score, 80.0 + ratio * 80.0)

        bm25_score = 0.0
        counts = node_tokens_map[idx]
        dl = node_lens[idx]
        for qtok, token_idf in idf.items():
            if token_idf <= 0:
                continue
            tf = counts.get(qtok, 0)
            if tf > 0:
                tf_norm = (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * (dl / max(avg_dl, 1.0))))
                bm25_score += token_idf * tf_norm * 25.0

        raw_text = node.get("text") or ""
        phrase_bonus = 0.0
        for sym in query_symbols:
            if len(sym) >= 4 and sym in raw_text:
                phrase_bonus += 150.0

        total_base = symbol_score + bm25_score + phrase_bonus
        if total_base > 0:
            base_scores[nid] = total_base

    final_scores: Dict[str, float] = {}
    for nid, score in base_scores.items():
        centrality_bonus = 0.0
        neighbors = set(incoming_calls.get(nid, []) + outgoing_calls.get(nid, []))
        for neighbor in neighbors:
            if neighbor in base_scores:
                centrality_bonus += 0.15 * base_scores[neighbor]
        final_scores[nid] = score + min(centrality_bonus, 500.0)

    scored_nodes = [(final_scores[str(n.get("id", ""))], n) for n in nodes if str(n.get("id", "")) in final_scores]
    scored_nodes.sort(key=lambda item: (item[0], -len(str(item[1].get("id", "")))), reverse=True)

    impl_results: List[Dict[str, Any]] = []
    test_results: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()

    for score, node in scored_nodes:
        nid = str(node.get("id", ""))
        if nid in seen_ids:
            continue
        seen_ids.add(nid)

        raw_text = node.get("text") or ""
        truncated_text = _truncate_text(raw_text, max_chars=1200, max_lines=25)
        callers = sorted(set(incoming_calls.get(nid, [])))
        callees = sorted(set(outgoing_calls.get(nid, [])))

        node_entry = {
            "id": nid,
            "name": node.get("name", nid),
            "file": node.get("file"),
            "line": node.get("line"),
            "type": node.get("type"),
            "score": round(score, 2),
            "text": truncated_text,
            "callers": callers,
            "callees": callees,
        }

        nfile = (node.get("file") or "").replace("\\", "/").strip().lstrip("/")
        is_test = (
            nid.startswith("tests.")
            or nid.startswith("test_")
            or ".tests." in nid
            or ".test_" in nid
            or _is_test_path(nfile)
        )

        if is_test:
            test_results.append(node_entry)
        else:
            impl_results.append(node_entry)

    return (impl_results + test_results)[:top_k]


def _truncate_text(text: str, max_chars: int = 1200, max_lines: int = 25) -> str:
    if not text:
        return ""
    lines = text.splitlines()
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines.append("    # ... [truncated lines]")
    truncated = "\n".join(lines)
    if len(truncated) > max_chars:
        truncated = truncated[:max_chars] + "\n    # ... [truncated characters]"
    return truncated


def format_surgical_briefing(resolved_nodes: List[Dict[str, Any]]) -> str:
    """
    Formats a compact Markdown briefing (< 120 lines) showing the exact symbol ID,
    code snippet, and 1-hop callers/callees.
    """
    if not resolved_nodes:
        return "## AST Surgical Navigation Briefing\n\nNo matching AST symbols found."

    lines: List[str] = [
        "## AST Surgical Navigation Briefing",
        f"Located {len(resolved_nodes)} candidate symbols in AST graph:\n",
    ]

    for i, node in enumerate(resolved_nodes, 1):
        nid = node["id"]
        loc = ""
        if node.get("file"):
            loc = f" (`{node['file']}`"
            if node.get("line"):
                loc += f":{node['line']}"
            loc += ")"

        lines.append(f"### {i}. `{nid}`{loc}")

        callers = node.get("callers", [])
        callees = node.get("callees", [])

        callers_str = ", ".join(f"`{c}`" for c in callers[:4]) if callers else "None"
        if len(callers) > 4:
            callers_str += f" (+{len(callers) - 4} more)"
        callees_str = ", ".join(f"`{c}`" for c in callees[:4]) if callees else "None"
        if len(callees) > 4:
            callees_str += f" (+{len(callees) - 4} more)"

        lines.append(f"- **Callers (Incoming)**: {callers_str}")
        lines.append(f"- **Callees (Outgoing)**: {callees_str}")

        text = node.get("text", "").strip()
        if text:
            snippet_lines = text.splitlines()[:8]
            if len(text.splitlines()) > 8:
                snippet_lines.append("    # ...")
            lines.append("```python")
            lines.extend(snippet_lines)
            lines.append("```")
        lines.append("")

    briefing = "\n".join(lines).strip()
    briefing_lines = briefing.splitlines()
    if len(briefing_lines) > 120:
        briefing = "\n".join(briefing_lines[:118]) + "\n\n<!-- briefing truncated to 120 lines -->"
    return briefing


def _safe_print(text: str) -> None:
    try:
        print(text)
    except UnicodeEncodeError:
        print(text.encode("utf-8", errors="replace").decode("ascii", errors="replace"))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pure-Python AST & Symbol Navigator for gemma4-dev."
    )
    parser.add_argument("--workspace", type=str, default=None, help="Live workspace directory to search/localize.")
    parser.add_argument("--outline", type=str, default=None, help="Python file path to outline via stdlib AST.")
    parser.add_argument("--graph", type=str, default=None, help="Path to offline AST graph JSON file.")
    parser.add_argument("--problem", type=str, default="", help="Problem statement text.")
    parser.add_argument("--symbol", type=str, default="", help="Candidate symbol(s) (comma-separated).")
    parser.add_argument("--query", type=str, default="", help="Direct search pattern for live workspace search.")
    parser.add_argument("--literal", action="store_true", help="Treat --query as literal string.")
    parser.add_argument("--all-files", action="store_true", help="Search all file types instead of only *.py.")
    parser.add_argument("--top-k", type=int, default=5, help="Max candidate nodes to return.")
    parser.add_argument("--json", action="store_true", help="Output raw JSON instead of Markdown.")

    args = parser.parse_args()

    if args.outline:
        target = Path(args.outline)
        if not target.exists():
            print(f"Error: File not found: {target}", file=sys.stderr)
            sys.exit(1)
        outline = outline_python_file(target)
        if args.json:
            print(json.dumps(outline, indent=2))
        else:
            for item in outline:
                _safe_print(f"{item['line']}-{item['end_line']}: {item['kind']} {item['qualname']}")
        return

    if args.graph:
        graph_path = Path(args.graph)
        if not graph_path.exists():
            print(f"Error: Graph file not found: {graph_path}", file=sys.stderr)
            sys.exit(1)
        with graph_path.open("r", encoding="utf-8") as handle:
            graph_data = json.load(handle)

        symbols: List[str] = []
        if args.symbol:
            symbols.extend([s.strip() for s in args.symbol.split(",") if s.strip()])
        if args.problem:
            symbols.extend(extract_candidate_symbols(args.problem))

        dedup_symbols = list(dict.fromkeys(symbols))
        resolved = resolve_nodes_in_graph(graph_data, dedup_symbols, top_k=args.top_k)
        if args.json:
            print(json.dumps(resolved, indent=2))
        else:
            _safe_print(format_surgical_briefing(resolved))
        return

    workspace = Path(args.workspace) if args.workspace else Path.cwd()
    if not workspace.exists():
        print(f"Error: Workspace not found: {workspace}", file=sys.stderr)
        sys.exit(1)

    if args.query:
        res = search_workspace(
            workspace,
            args.query,
            literal=args.literal,
            python_only=not args.all_files,
            max_hits=max(args.top_k * 5, 25),
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            _safe_print(f"# Search ({res['backend']}) for `{res['pattern']}`")
            for hit in res["impl_hits"][: args.top_k * 3]:
                _safe_print(f"{hit['file']}:{hit['line']}: {hit['text']}")
            if res["test_files"]:
                _safe_print("\n## Matching Test Files")
                for tf in res["test_files"][: args.top_k * 2]:
                    _safe_print(f"- {tf}")
        return

    if args.problem or args.symbol:
        syms = [s.strip() for s in args.symbol.split(",") if s.strip()] if args.symbol else []
        loc = localize_workspace(workspace, problem=args.problem, symbols=syms, top_k=args.top_k)
        if args.json:
            print(json.dumps(loc, indent=2))
        else:
            _safe_print(format_surgical_briefing(loc["resolved"]))
            if loc["test_files"]:
                _safe_print("\n### Candidate Test Files")
                for tf in loc["test_files"][:5]:
                    _safe_print(f"- `{tf}`")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
