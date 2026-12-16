"""Find the functions a script exports as a service: object members, class methods and plain functions."""

import posixpath
from pathlib import Path
import re

from nuxt_requests import fields


NAME = r"[A-Za-z_$][\w$]*"
TYPE_ARGUMENTS = r"(?:<[^();\n]{1,200}?>\s*)?"
IMPORT = re.compile(r"""\bimport\s+(?!type\b)([\w$\s{},]+?)\s+from\s*['"]([.~@][\w./@~-]*)['"]""")
DEFAULT_EXPORT = re.compile(r"\bexport\s+default\s+")
EXPORT_LIST = re.compile(r"\bexport\s*\{([^{}]*)\}(?!\s*from\b)")
CLASS_TOKEN = re.compile(r"(" + NAME + r")\s*" + TYPE_ARGUMENTS + r"(?=\()|[{(\[]")
METHOD_BODY = re.compile(r"\s*(?::\s*[^{};=]+)?\{")
FUNCTION_HEAD = re.compile(r"\s*(?:async\b\s*)?(?:function\b\s*)?(?:" + NAME + r"\s*)?" + TYPE_ARGUMENTS + r"\(")
BARE_ARROW = re.compile(r"\s*(?:async\s+)?(" + NAME + r")\s*=>\s*")
ARROW = re.compile(r"\s*(?::\s*[^={};]+)?=>\s*")
FIRST_PARAMETER = re.compile(r"\s*(" + NAME + r")\s*\??\s*(?::|$)")


def imports(script):
    """Yield (match, local name, exported name, module) for named and default imports of project files."""
    for match in script.matches(IMPORT):
        clause, module = match.groups()
        named = re.search(r"\{([^{}]*)\}", clause)
        default = re.sub(r"\{[^{}]*\}", "", clause).strip(" \t\n,")
        if re.fullmatch(NAME, default):
            yield match, default, "default", module
        for item in named[1].split(",") if named else ():
            names = re.fullmatch(r"\s*(" + NAME + r")(?:\s+as\s+(" + NAME + r"))?\s*", item)
            if names:
                yield match, names[2] or names[1], names[1], module


def module_script(caller, app, module, scripts):
    base = app / module[2:] if module.startswith(("~/", "@/")) else caller.path.parent / module
    base = Path(posixpath.normpath(base.as_posix()))
    found = [script for path, script in scripts.items() if path == base or (
        not base.suffix and path.suffix in {".js", ".ts", ".mjs"}
        and path.with_suffix("") in {base, base / "index"})]
    return found[0] if len(found) == 1 else None


def class_methods(code, opening):
    _, end = fields(code, opening)
    if end is None:
        return {}
    found, repeated = {}, set()
    position = opening + 1
    while True:
        token = CLASS_TOKEN.search(code, position, end - 1)
        if not token:
            break
        _, position = fields(code, token.end() if token[1] else token.start())
        if position is None:
            return {}
        body = METHOD_BODY.match(code, position, end) if token[1] else None
        if body:
            _, position = fields(code, body.end() - 1)
            if position is None:
                return {}
            if token[1] in found:
                repeated.add(token[1])
            found[token[1]] = (token.start(), position)
    return {name: span for name, span in found.items() if name not in repeated}


def object_methods(code, opening):
    """Spreads, computed keys and duplicate keys make the whole object uncertain."""
    spans, end = fields(code, opening)
    if end is None:
        return {}
    found = {}
    for start, stop in spans:
        if not code[start:stop].strip():
            continue
        member = re.match(r"\s*(?:async\s+)?(" + NAME + r")\s*([:(]|$)", code[start:stop])
        if not member or member[1] in found:
            return {}
        if member[2] == ":":
            found[member[1]] = (start + member.end(), stop)
        elif member[2] == "(":
            found[member[1]] = (start, stop)
        else:  # `{ list }` refers to a function declared in the same file
            found[member[1]] = declared(code, member[1]).get(None)
    return {name: span for name, span in found.items() if span}


def value_methods(code, start):
    """Callable members of the expression at ``start``; a plain function is stored under None."""
    if code.startswith("{", start):
        return object_methods(code, start)
    instance = re.compile(r"new\s+(" + NAME + r")\b").match(code, start)
    if instance:
        return class_declaration(code, instance[1])
    if FUNCTION_HEAD.match(code, start) or BARE_ARROW.match(code, start):
        return {None: (start, len(code))}
    return {}


def class_declaration(code, name):
    found = list(re.finditer(r"\bclass\s+" + re.escape(name) + r"\b[^{};]*\{", code))
    return class_methods(code, found[0].end() - 1) if len(found) == 1 else {}


def declared(code, name):
    """Callable members of the one thing this file declares as ``name``."""
    token = re.escape(name) + r"(?![\w$])"
    values = list(re.finditer(r"\b(?:const|let|var)\s+" + token + r"(?:\s*:\s*[^=;{}]+)?\s*=\s*", code))
    functions = list(re.finditer(r"\bfunction\s+" + token, code))
    classes = list(re.finditer(r"\bclass\s+" + token, code))
    if len(values) + len(functions) + len(classes) != 1:
        return {}
    if values:
        return value_methods(code, values[0].end())
    return {None: (functions[0].start(), len(code))} if functions else class_declaration(code, name)


def exported(code, name):
    """Callable members of an export, as {member name or None: (start, end)}."""
    if name == "default":
        found = list(DEFAULT_EXPORT.finditer(code))
        if len(found) != 1:
            return {}
        start = found[0].end()
        reference = re.compile(r"(" + NAME + r")[ \t]*(?:;|\n|$)").match(code, start)
        if reference:
            return declared(code, reference[1])
        kind = re.compile(r"class\b[^{};]*\{").match(code, start)
        return class_methods(code, kind.end() - 1) if kind else value_methods(code, start)
    direct = r"\bexport\s+(?:(?:const|let|var|class|(?:async\s+)?function)\s+)" + re.escape(name) + r"(?![\w$])"
    if re.search(direct, code):
        return declared(code, name)
    for listed in EXPORT_LIST.finditer(code):
        for item in listed[1].split(","):
            names = re.fullmatch(r"\s*(" + NAME + r")(?:\s+as\s+(" + NAME + r"))?\s*", item)
            if names and (names[2] or names[1]) == name:
                return declared(code, names[1])
    return {}


def function_parts(code, start, end):
    """(first parameter, body start, body end) of the function at ``start``, or None when it is not that simple."""
    arrow = BARE_ARROW.match(code, start, end)
    if arrow:
        return arrow[1], arrow.end(), body_end(code, arrow.end(), end)
    head = FUNCTION_HEAD.match(code, start, end)
    if not head:
        return None
    spans, close = fields(code, head.end() - 1)
    parameter = FIRST_PARAMETER.match(code[slice(*spans[0])]) if close is not None and close <= end else None
    if not parameter:
        return None
    body = ARROW.match(code, close, end) or METHOD_BODY.match(code, close, end)
    if not body:
        return None
    opening = body.end() - 1 if code[body.end() - 1] == "{" else body.end()
    return parameter[1], opening, body_end(code, opening, end)


def body_end(code, start, end):
    if code[start:start + 1] in {"{", "("}:
        _, close = fields(code, start)
        return min(close, end) if close is not None else start
    stop = re.compile(r";|\n[ \t]*\n|$").search(code, start, end)
    return stop.start() if stop else end
