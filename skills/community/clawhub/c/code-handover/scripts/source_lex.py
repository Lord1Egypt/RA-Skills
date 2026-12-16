"""Lexical views with source offsets preserved for candidate extraction."""

import re


JAVA_LEXEME = re.compile(
    r'(?P<comment>//[^\n]*|/\*[\s\S]*?(?:\*/|\Z))|'
    r'"""[\s\S]*?(?:"""|\Z)|"(?:\\.|[^"\\\n])*"|'
    r"'(?:\\.|[^'\\\n])*'"
)
CLIENT_LEXEME = re.compile(
    r'(?P<comment>//[^\n]*|/\*[\s\S]*?(?:\*/|\Z))|'
    r'"(?:\\.|[^"\\\n])*"|'
    r"'(?:\\.|[^'\\\n])*'|"
    r'\x60(?:\\[\s\S]|[^\\\x60])*(?:\x60|\Z)'
)
SQL_LEXEME = re.compile(
    r'(?P<comment>--[^\n]*|/\*[\s\S]*?(?:\*/|\Z))|'
    r"'(?:''|[^'])*'|" r'"(?:""|[^"])*"|' r'\x60[^\x60]*\x60'
)
MARKUP_COMMENT = re.compile(r'<%--[\s\S]*?(?:--%>|\Z)|<!--[\s\S]*?(?:-->|\Z)')
SCRIPT_BLOCK = re.compile(
    r'<script\b[^>]*>([\s\S]*?)(?:</script\s*>|\Z)', re.I
)
CLIENT_FILES = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}


def blank(text):
    return re.sub(r"[^\n]", " ", text)


def lexical_views(body, pattern):
    """Return comment-free text and a structure-only view on the same offsets."""
    source, structure = [], []
    previous = 0
    for match in pattern.finditer(body):
        active = body[previous:match.start()]
        token = match.group()
        masked = blank(token)
        source.extend((active, masked if match["comment"] else token))
        structure.extend((active, masked))
        previous = match.end()
    source.append(body[previous:])
    structure.append(body[previous:])
    return "".join(source), "".join(structure)


def client_views(body, *, markup=False):
    if not markup:
        return lexical_views(body, CLIENT_LEXEME)
    body = MARKUP_COMMENT.sub(lambda match: blank(match.group()), body)
    padding = blank(body)
    chunks, code_chunks = [], []
    previous = 0
    for match in SCRIPT_BLOCK.finditer(body):
        start, end = match.span(1)
        visible, code = lexical_views(match[1], CLIENT_LEXEME)
        gap = padding[previous:start]
        chunks.extend((gap, visible))
        code_chunks.extend((gap, code))
        previous = end
    return "".join(chunks) + padding[previous:], "".join(code_chunks) + padding[previous:]


class UnsupportedCommentFilter(ValueError):
    """No comment filter exists for this file type."""


def uncomment_lines(path, lines):
    body = "\n".join(lines)
    suffix = path.suffix.lower()
    if suffix == ".java":
        source, _ = lexical_views(body, JAVA_LEXEME)
    elif suffix in CLIENT_FILES or suffix == ".vue":
        source, _ = client_views(body, markup=suffix == ".vue")
    elif suffix == ".sql":
        source, _ = lexical_views(body, SQL_LEXEME)
    else:
        raise UnsupportedCommentFilter("comment filtering supports Java, JS/TS, Vue scripts and SQL")
    return source.split("\n")
