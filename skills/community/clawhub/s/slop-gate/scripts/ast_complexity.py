"""Deterministic AST & lexical complexity analyzer (zero dependencies).

Computes per-function McCabe cyclomatic complexity (M = 1 + branches) and
maximum control-flow / brace nesting depth for:
  - Python (.py): exact stdlib `ast` traversal
  - TypeScript / JavaScript / Go / Rust (.ts/.tsx/.js/.jsx/.mjs/.cjs/.go/.rs):
    lightweight deterministic lexical state machine that ignores strings,
    template literals, and single/multi-line comments.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

EXT_TO_LANGUAGE: Dict[str, str] = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".go": "go",
    ".rs": "rust",
}

CONTROL_KEYWORDS = frozenset(
    {
        "if",
        "else",
        "for",
        "while",
        "switch",
        "catch",
        "try",
        "do",
        "with",
        "match",
        "loop",
        "select",
        "return",
        "throw",
        "new",
        "typeof",
        "delete",
        "void",
        "case",
        "default",
        "yield",
        "await",
    }
)

BRANCH_KEYWORDS_BY_LANG: Dict[str, frozenset] = {
    "typescript": frozenset({"if", "for", "while", "case", "catch"}),
    "javascript": frozenset({"if", "for", "while", "case", "catch"}),
    "go": frozenset({"if", "for", "case"}),
    "rust": frozenset({"if", "for", "while", "loop"}),
}


@dataclass
class FunctionMetric:
    name: str
    lineno: int
    end_lineno: int
    cyclomatic: int
    max_nesting: int
    language: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "lineno": self.lineno,
            "end_lineno": self.end_lineno,
            "cyclomatic": self.cyclomatic,
            "max_nesting": self.max_nesting,
            "language": self.language,
        }


@dataclass
class FileComplexity:
    path: str
    language: str
    functions: List[FunctionMetric] = field(default_factory=list)
    max_cyclomatic: int = 0
    max_nesting: int = 0
    parse_error: Optional[str] = None

    def to_dict(self) -> Dict[str, object]:
        return {
            "path": self.path,
            "language": self.language,
            "functions": [fn.to_dict() for fn in self.functions],
            "max_cyclomatic": self.max_cyclomatic,
            "max_nesting": self.max_nesting,
            "parse_error": self.parse_error,
        }


def detect_language(path: Union[str, Path]) -> Optional[str]:
    suffix = Path(str(path)).suffix.lower()
    return EXT_TO_LANGUAGE.get(suffix)


# ---------------------------------------------------------------------------
# Python AST Analyzer
# ---------------------------------------------------------------------------

_MATCH_CLS = getattr(ast, "Match", None)
_MATCH_CASE_CLS = getattr(ast, "match_case", None)
_TRY_STAR_CLS = getattr(ast, "TryStar", None)
_MATCH_AS_CLS = getattr(ast, "MatchAs", None)


def _is_wildcard_match_case(case_node: ast.AST) -> bool:
    if _MATCH_CASE_CLS is None or not isinstance(case_node, _MATCH_CASE_CLS):
        return False
    pattern = getattr(case_node, "pattern", None)
    guard = getattr(case_node, "guard", None)
    if guard is not None:
        return False
    if _MATCH_AS_CLS is not None and isinstance(pattern, _MATCH_AS_CLS):
        return getattr(pattern, "pattern", None) is None and getattr(pattern, "name", None) is None
    return False


def _python_function_metrics(fn_node: Union[ast.FunctionDef, ast.AsyncFunctionDef]) -> Tuple[int, int]:
    """Compute (cyclomatic_complexity, max_nesting_depth) for one Python function."""
    branches = 0
    max_depth = 0

    def walk_expr(node: ast.AST) -> None:
        nonlocal branches
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return
        if isinstance(node, ast.IfExp):
            branches += 1
        elif isinstance(node, ast.BoolOp):
            branches += max(0, len(node.values) - 1)
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            for gen in node.generators:
                branches += 1 + len(gen.ifs)
        for child in ast.iter_child_nodes(node):
            walk_expr(child)

    def walk_stmt(stmt: ast.AST, depth: int) -> None:
        nonlocal branches, max_depth
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            # Nested definitions are reported separately with their own metrics.
            return

        if isinstance(stmt, ast.If):
            branches += 1
            walk_expr(stmt.test)
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth
            for child in stmt.body:
                walk_stmt(child, next_depth)
            if len(stmt.orelse) == 1 and isinstance(stmt.orelse[0], ast.If):
                # Flat `elif` chain stays at the same nesting depth.
                walk_stmt(stmt.orelse[0], depth)
            elif stmt.orelse:
                for child in stmt.orelse:
                    walk_stmt(child, next_depth)
            return

        if isinstance(stmt, (ast.For, ast.AsyncFor)):
            branches += 1
            walk_expr(stmt.iter)
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth
            for child in stmt.body:
                walk_stmt(child, next_depth)
            for child in stmt.orelse:
                walk_stmt(child, next_depth)
            return

        if isinstance(stmt, ast.While):
            branches += 1
            walk_expr(stmt.test)
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth
            for child in stmt.body:
                walk_stmt(child, next_depth)
            for child in stmt.orelse:
                walk_stmt(child, next_depth)
            return

        if isinstance(stmt, ast.Try) or (_TRY_STAR_CLS is not None and isinstance(stmt, _TRY_STAR_CLS)):
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth
            for child in stmt.body:
                walk_stmt(child, next_depth)
            for handler in stmt.handlers:
                branches += 1
                for child in handler.body:
                    walk_stmt(child, next_depth)
            for child in stmt.orelse:
                walk_stmt(child, next_depth)
            for child in stmt.finalbody:
                walk_stmt(child, next_depth)
            return

        if isinstance(stmt, (ast.With, ast.AsyncWith)):
            for item in stmt.items:
                walk_expr(item.context_expr)
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth
            for child in stmt.body:
                walk_stmt(child, next_depth)
            return

        if _MATCH_CLS is not None and isinstance(stmt, _MATCH_CLS):
            walk_expr(stmt.subject)
            next_depth = depth + 1
            if next_depth > max_depth:
                max_depth = next_depth
            for case_node in stmt.cases:
                if not _is_wildcard_match_case(case_node):
                    branches += 1
                if getattr(case_node, "guard", None) is not None:
                    walk_expr(case_node.guard)
                for child in case_node.body:
                    walk_stmt(child, next_depth)
            return

        # Ordinary statement: inspect expressions inside it.
        walk_expr(stmt)

    for stmt in fn_node.body:
        walk_stmt(stmt, 0)

    return 1 + branches, max_depth


def analyze_python_source(source: str, path: str = "<memory>") -> FileComplexity:
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        return FileComplexity(
            path=path,
            language="python",
            parse_error=f"SyntaxError at line {exc.lineno}: {exc.msg}",
        )

    functions: List[FunctionMetric] = []

    def visit(node: ast.AST, prefix: str = "") -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                cls_prefix = f"{prefix}{child.name}."
                visit(child, cls_prefix)
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qualname = f"{prefix}{child.name}"
                cyc, nest = _python_function_metrics(child)
                end_line = getattr(child, "end_lineno", None) or child.lineno
                functions.append(
                    FunctionMetric(
                        name=qualname,
                        lineno=child.lineno,
                        end_lineno=end_line,
                        cyclomatic=cyc,
                        max_nesting=nest,
                        language="python",
                    )
                )
                visit(child, f"{qualname}.")
            else:
                visit(child, prefix)

    visit(tree)

    return FileComplexity(
        path=path,
        language="python",
        functions=functions,
        max_cyclomatic=max((f.cyclomatic for f in functions), default=0),
        max_nesting=max((f.max_nesting for f in functions), default=0),
    )


# ---------------------------------------------------------------------------
# Brace-Language Deterministic Lexical State Machine (TS / JS / Go / Rust)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class _Token:
    kind: str  # IDENT, OP, LBRACE, RBRACE, LPAREN, RPAREN, SEMI, OTHER
    value: str
    line: int


def _tokenize_brace_lang(source: str, language: str) -> List[_Token]:
    """Deterministic single-pass lexer that skips strings and comments."""
    tokens: List[_Token] = []
    n = len(source)
    i = 0
    line = 1
    is_js_ts = language in {"javascript", "typescript"}
    # Track JS/TS template-literal interpolation `${ ... }` brace stacks.
    template_brace_stack: List[int] = []

    def prev_allows_regex() -> bool:
        if not tokens:
            return True
        prev = tokens[-1]
        if prev.kind in {"LBRACE", "LPAREN", "SEMI"}:
            return True
        if prev.kind == "OP" and prev.value not in {"++", "--", "]"}:
            return True
        if prev.kind == "IDENT" and prev.value in {"return", "case", "throw", "in", "of", "typeof", "yield", "await"}:
            return True
        return False

    def skip_template_literal(start_idx: int, cur_line: int) -> Tuple[int, int, bool]:
        """Advance past backtick template text; return (next_i, next_line, entered_interp)."""
        j = start_idx
        ln = cur_line
        while j < n:
            c = source[j]
            if c == "\n":
                ln += 1
                j += 1
                continue
            if c == "\\" and is_js_ts and j + 1 < n:
                if source[j + 1] == "\n":
                    ln += 1
                j += 2
                continue
            if is_js_ts and c == "$" and j + 1 < n and source[j + 1] == "{":
                return j + 2, ln, True
            if c == "`":
                return j + 1, ln, False
            j += 1
        return j, ln, False

    while i < n:
        ch = source[i]

        if ch == "\n":
            line += 1
            i += 1
            continue
        if ch in " \t\r\f\v":
            i += 1
            continue

        # Single-line comment //
        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            i += 2
            while i < n and source[i] != "\n":
                i += 1
            continue

        # Multi-line comment /* ... */ (supports Rust nested comments)
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            depth = 1
            i += 2
            while i < n and depth > 0:
                if source[i] == "\n":
                    line += 1
                    i += 1
                elif language == "rust" and source[i] == "/" and i + 1 < n and source[i + 1] == "*":
                    depth += 1
                    i += 2
                elif source[i] == "*" and i + 1 < n and source[i + 1] == "/":
                    depth -= 1
                    i += 2
                else:
                    i += 1
            continue

        # JS/TS regex literal /.../flags
        if is_js_ts and ch == "/" and prev_allows_regex():
            j = i + 1
            in_class = False
            closed = False
            while j < n and source[j] != "\n":
                rc = source[j]
                if rc == "\\":
                    j += 2
                    continue
                if rc == "[":
                    in_class = True
                elif rc == "]":
                    in_class = False
                elif rc == "/" and not in_class:
                    j += 1
                    while j < n and source[j].isalpha():
                        j += 1
                    closed = True
                    break
                j += 1
            if closed:
                tokens.append(_Token("OTHER", "/regex/", line))
                i = j
                continue

        # Rust raw string r#"..."#
        if language == "rust" and ch == "r" and i + 1 < n and source[i + 1] in {'"', "#"}:
            j = i + 1
            hashes = 0
            while j < n and source[j] == "#":
                hashes += 1
                j += 1
            if j < n and source[j] == '"':
                j += 1
                end_seq = '"' + ("#" * hashes)
                while j < n:
                    if source[j] == "\n":
                        line += 1
                    if source.startswith(end_seq, j):
                        j += len(end_seq)
                        break
                    j += 1
                tokens.append(_Token("OTHER", "str", line))
                i = j
                continue

        # Double or single quoted string (Rust lifetimes like `'a` handled safely)
        if ch == '"' or ch == "'":
            if language == "rust" and ch == "'":
                # Distinguish char literal `'x'` / `'\n'` from lifetime `'a`
                if i + 2 < n and source[i + 1] == "\\":
                    j = i + 2
                    while j < n and source[j] != "'" and source[j] != "\n":
                        j += 1
                    i = j + 1 if j < n and source[j] == "'" else j
                    tokens.append(_Token("OTHER", "char", line))
                    continue
                if i + 2 < n and source[i + 2] == "'":
                    i += 3
                    tokens.append(_Token("OTHER", "char", line))
                    continue
                # Rust lifetime token: skip apostrophe + ident
                i += 1
                continue

            quote = ch
            i += 1
            while i < n:
                sc = source[i]
                if sc == "\n":
                    line += 1
                    i += 1
                    if quote != "`":
                        break
                    continue
                if sc == "\\" and i + 1 < n:
                    if source[i + 1] == "\n":
                        line += 1
                    i += 2
                    continue
                if sc == quote:
                    i += 1
                    break
                i += 1
            tokens.append(_Token("OTHER", "str", line))
            continue

        # Backtick template / raw string
        if ch == "`":
            i, line, entered = skip_template_literal(i + 1, line)
            if entered:
                template_brace_stack.append(0)
            else:
                tokens.append(_Token("OTHER", "str", line))
            continue

        # Braces (handling template interpolation exit cleanly)
        if ch == "{":
            if template_brace_stack:
                template_brace_stack[-1] += 1
            tokens.append(_Token("LBRACE", "{", line))
            i += 1
            continue

        if ch == "}":
            if template_brace_stack:
                if template_brace_stack[-1] == 0:
                    template_brace_stack.pop()
                    i, line, entered = skip_template_literal(i + 1, line)
                    if entered:
                        template_brace_stack.append(0)
                    continue
                template_brace_stack[-1] -= 1
            tokens.append(_Token("RBRACE", "}", line))
            i += 1
            continue

        if ch == "(":
            tokens.append(_Token("LPAREN", "(", line))
            i += 1
            continue
        if ch == ")":
            tokens.append(_Token("RPAREN", ")", line))
            i += 1
            continue
        if ch == ";":
            tokens.append(_Token("SEMI", ";", line))
            i += 1
            continue

        # Identifiers
        if ch.isalpha() or ch in {"_", "$"}:
            start = i
            i += 1
            while i < n and (source[i].isalnum() or source[i] in {"_", "$"}):
                i += 1
            tokens.append(_Token("IDENT", source[start:i], line))
            continue

        # Multi-char operators
        two = source[i : i + 2]
        if two in {"&&", "||", "??", "=>", "?.", "==", "!=", "<=", ">=", "++", "--", "->"}:
            tokens.append(_Token("OP", two, line))
            i += 2
            continue

        tokens.append(_Token("OP", ch, line))
        i += 1

    return tokens


def _match_balanced_parens(tokens: Sequence[_Token], open_idx: int) -> int:
    depth = 0
    for idx in range(open_idx, len(tokens)):
        if tokens[idx].kind == "LPAREN":
            depth += 1
        elif tokens[idx].kind == "RPAREN":
            depth -= 1
            if depth == 0:
                return idx
    return -1


def _match_balanced_braces(tokens: Sequence[_Token], open_idx: int) -> int:
    depth = 0
    for idx in range(open_idx, len(tokens)):
        if tokens[idx].kind == "LBRACE":
            depth += 1
        elif tokens[idx].kind == "RBRACE":
            depth -= 1
            if depth == 0:
                return idx
    return -1


def _find_brace_body_after_signature(tokens: Sequence[_Token], start_idx: int, max_scan: int = 40) -> int:
    """Locate the opening `{` of a function body after its closing `)`."""
    limit = min(len(tokens), start_idx + max_scan)
    angle_depth = 0
    paren_depth = 0
    for idx in range(start_idx, limit):
        tok = tokens[idx]
        if tok.kind == "SEMI":
            return -1
        if tok.kind == "LPAREN":
            paren_depth += 1
        elif tok.kind == "RPAREN":
            paren_depth = max(0, paren_depth - 1)
        elif tok.value == "<":
            angle_depth += 1
        elif tok.value == ">":
            angle_depth = max(0, angle_depth - 1)
        elif tok.kind == "LBRACE" and paren_depth == 0:
            # Skip TypeScript inline return type object `{ a: string }` only if followed by `=>`
            return idx
    return -1


def _measure_brace_body(
    tokens: Sequence[_Token],
    open_brace_idx: int,
    close_brace_idx: int,
    language: str,
) -> Tuple[int, int]:
    """Compute (cyclomatic, max_brace_nesting) inside `[open_brace_idx, close_brace_idx]`."""
    branch_keywords = BRANCH_KEYWORDS_BY_LANG.get(language, frozenset({"if", "for", "while", "case", "catch"}))
    branches = 0
    depth = 0
    max_depth = 0

    for idx in range(open_brace_idx + 1, close_brace_idx):
        tok = tokens[idx]
        if tok.kind == "LBRACE":
            depth += 1
            if depth > max_depth:
                max_depth = depth
        elif tok.kind == "RBRACE":
            depth = max(0, depth - 1)
        elif tok.kind == "IDENT":
            if tok.value in branch_keywords:
                branches += 1
        elif tok.kind == "OP":
            if tok.value in {"&&", "||", "??"}:
                branches += 1
            elif tok.value == "=>" and language == "rust":
                # Each Rust `match` arm counts as a branch
                branches += 1
            elif tok.value == "?" and language in {"javascript", "typescript"}:
                # Count ternary `?` while skipping TS optional property `foo?:` or `foo?,` or `foo?)`
                nxt = tokens[idx + 1] if idx + 1 < close_brace_idx else None
                if nxt is not None and nxt.value not in {":", ",", ")", ".", "?"}:
                    branches += 1

    return 1 + branches, max_depth


def _extract_brace_functions(tokens: Sequence[_Token], language: str) -> List[Tuple[str, int, int, int]]:
    """Return list of (name, start_line, open_brace_idx, close_brace_idx)."""
    found: List[Tuple[str, int, int, int]] = []
    seen_open_braces = set()
    n = len(tokens)
    i = 0

    while i < n:
        tok = tokens[i]

        # 1. Go: `func Name(...) ... {` or `func (r *T) Name(...) ... {`
        if language == "go" and tok.kind == "IDENT" and tok.value == "func":
            j = i + 1
            name = "<anonymous>"
            if j < n and tokens[j].kind == "LPAREN":
                recv_end = _match_balanced_parens(tokens, j)
                if recv_end != -1:
                    j = recv_end + 1
            if j < n and tokens[j].kind == "IDENT":
                name = tokens[j].value
                j += 1
            # Skip generic type params `[T any]`
            if j < n and tokens[j].value == "[":
                while j < n and tokens[j].value != "]":
                    j += 1
                j += 1
            if j < n and tokens[j].kind == "LPAREN":
                param_end = _match_balanced_parens(tokens, j)
                if param_end != -1:
                    body_open = _find_brace_body_after_signature(tokens, param_end + 1)
                    if body_open != -1 and body_open not in seen_open_braces:
                        body_close = _match_balanced_braces(tokens, body_open)
                        if body_close != -1:
                            seen_open_braces.add(body_open)
                            found.append((name, tok.line, body_open, body_close))
                            i = body_open + 1
                            continue

        # 2. Rust: `fn name<...>(...) ... {`
        elif language == "rust" and tok.kind == "IDENT" and tok.value == "fn":
            j = i + 1
            if j < n and tokens[j].kind == "IDENT":
                name = tokens[j].value
                j += 1
                if j < n and tokens[j].value == "<":
                    depth = 1
                    j += 1
                    while j < n and depth > 0:
                        if tokens[j].value == "<":
                            depth += 1
                        elif tokens[j].value == ">":
                            depth -= 1
                        j += 1
                if j < n and tokens[j].kind == "LPAREN":
                    param_end = _match_balanced_parens(tokens, j)
                    if param_end != -1:
                        body_open = _find_brace_body_after_signature(tokens, param_end + 1, max_scan=60)
                        if body_open != -1 and body_open not in seen_open_braces:
                            body_close = _match_balanced_braces(tokens, body_open)
                            if body_close != -1:
                                seen_open_braces.add(body_open)
                                found.append((name, tok.line, body_open, body_close))
                                i = body_open + 1
                                continue

        # 3. JS / TS: `function foo(...) {`
        elif language in {"javascript", "typescript"} and tok.kind == "IDENT" and tok.value == "function":
            j = i + 1
            if j < n and tokens[j].value == "*":
                j += 1
            name = "<anonymous>"
            if j < n and tokens[j].kind == "IDENT":
                name = tokens[j].value
                j += 1
            if j < n and tokens[j].value == "<":
                depth = 1
                j += 1
                while j < n and depth > 0:
                    if tokens[j].value == "<":
                        depth += 1
                    elif tokens[j].value == ">":
                        depth -= 1
                    j += 1
            if j < n and tokens[j].kind == "LPAREN":
                param_end = _match_balanced_parens(tokens, j)
                if param_end != -1:
                    body_open = _find_brace_body_after_signature(tokens, param_end + 1)
                    if body_open != -1 and body_open not in seen_open_braces:
                        body_close = _match_balanced_braces(tokens, body_open)
                        if body_close != -1:
                            seen_open_braces.add(body_open)
                            found.append((name, tok.line, body_open, body_close))
                            i = body_open + 1
                            continue

        # 4. JS / TS arrow function: `const foo = (async)? (...) => {`
        elif language in {"javascript", "typescript"} and tok.kind == "OP" and tok.value == "=>":
            if i + 1 < n and tokens[i + 1].kind == "LBRACE":
                body_open = i + 1
                if body_open not in seen_open_braces:
                    body_close = _match_balanced_braces(tokens, body_open)
                    if body_close != -1:
                        # Look backward outside parameter parens to infer variable/property name
                        name = "<arrow>"
                        start_line = tok.line
                        k = i - 1
                        pdepth = 0
                        while k >= max(0, i - 40):
                            tk = tokens[k]
                            if tk.kind == "RPAREN":
                                pdepth += 1
                            elif tk.kind == "LPAREN":
                                pdepth = max(0, pdepth - 1)
                            elif pdepth == 0:
                                if tk.value == "=" and k >= 1 and tokens[k - 1].kind == "IDENT":
                                    name = tokens[k - 1].value
                                    start_line = tokens[k - 1].line
                                    break
                                if tk.value == ":" and k >= 1 and tokens[k - 1].kind == "IDENT":
                                    # Avoid matching TS return type `): ReturnType =>`
                                    if k >= 2 and tokens[k - 2].kind != "RPAREN":
                                        name = tokens[k - 1].value
                                        start_line = tokens[k - 1].line
                                        break
                                if tk.kind in {"SEMI", "LBRACE", "RBRACE"}:
                                    break
                            k -= 1
                        seen_open_braces.add(body_open)
                        found.append((name, start_line, body_open, body_close))
                        i = body_open + 1
                        continue

        # 5. JS / TS class/object method: `methodName(...) {`
        elif (
            language in {"javascript", "typescript"}
            and tok.kind == "IDENT"
            and tok.value not in CONTROL_KEYWORDS
            and i + 1 < n
            and tokens[i + 1].kind == "LPAREN"
        ):
            prev_tok = tokens[i - 1] if i > 0 else None
            # Reject call expressions like `obj.foo(...)` or `return foo(...)`
            if prev_tok is None or (prev_tok.value != "." and prev_tok.kind != "OP"):
                param_end = _match_balanced_parens(tokens, i + 1)
                if param_end != -1:
                    nxt_idx = param_end + 1
                    # Optional TS return type `: Foo`
                    body_open = -1
                    if nxt_idx < n and tokens[nxt_idx].kind == "LBRACE":
                        body_open = nxt_idx
                    elif nxt_idx < n and tokens[nxt_idx].value == ":":
                        body_open = _find_brace_body_after_signature(tokens, nxt_idx + 1, max_scan=16)
                    if body_open != -1 and body_open not in seen_open_braces:
                        # Ensure no `=>` before `{` (handled by arrow rule)
                        has_arrow = any(tokens[m].value == "=>" for m in range(param_end + 1, body_open))
                        if not has_arrow:
                            body_close = _match_balanced_braces(tokens, body_open)
                            if body_close != -1:
                                seen_open_braces.add(body_open)
                                found.append((tok.value, tok.line, body_open, body_close))
                                i = body_open + 1
                                continue

        i += 1

    return found


def analyze_brace_source(source: str, language: str, path: str = "<memory>") -> FileComplexity:
    tokens = _tokenize_brace_lang(source, language)
    extracted = _extract_brace_functions(tokens, language)
    functions: List[FunctionMetric] = []

    for name, start_line, open_idx, close_idx in extracted:
        cyc, nest = _measure_brace_body(tokens, open_idx, close_idx, language)
        end_line = tokens[close_idx].line
        functions.append(
            FunctionMetric(
                name=name,
                lineno=start_line,
                end_lineno=end_line,
                cyclomatic=cyc,
                max_nesting=nest,
                language=language,
            )
        )

    return FileComplexity(
        path=path,
        language=language,
        functions=functions,
        max_cyclomatic=max((f.cyclomatic for f in functions), default=0),
        max_nesting=max((f.max_nesting for f in functions), default=0),
    )


# ---------------------------------------------------------------------------
# Public Entrypoints
# ---------------------------------------------------------------------------

def analyze_source(
    source: str,
    path: str = "<memory>",
    language: Optional[str] = None,
) -> FileComplexity:
    lang = language or detect_language(path) or "python"
    if lang == "python":
        return analyze_python_source(source, path=path)
    if lang in {"typescript", "javascript", "go", "rust"}:
        return analyze_brace_source(source, language=lang, path=path)
    return FileComplexity(path=path, language=lang)


def analyze_file(path: Union[str, Path]) -> FileComplexity:
    file_path = Path(path)
    lang = detect_language(file_path)
    if lang is None:
        return FileComplexity(path=str(file_path), language="unknown")
    source = file_path.read_text(encoding="utf-8", errors="replace")
    return analyze_source(source, path=str(file_path), language=lang)
