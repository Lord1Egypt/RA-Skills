"""Collect source-backed Nuxt $fetch paths and unresolved routing boundaries."""

from bisect import bisect_left
from collections import defaultdict
import re

from source_lex import MARKUP_COMMENT, SCRIPT_BLOCK, blank


NUXT_CONFIG = re.compile(r"nuxt\.config\.[cm]?[jt]s")
CALL = re.compile(r'(?<![\w$.])\$fetch(?:<[^();\n]+?>)?\s*\(')
FETCH_NAME = re.compile(r'(?<![\w$.])\$fetch(?![\w$])')
TOKEN = re.compile(r'[][(){},]')
PAIRS = {"(": ")", "[": "]", "{": "}"}
STRING = re.compile(r"""(['"\x60])([^'"\x60\\\r\n]*)\1""")
NAME = re.compile(r'[A-Za-z_$][\w$]*')
SAFE_PATH = re.compile(r'/?[\w.~-]+(?:/[\w.~-]+)*/?|/')


def fields(structure, opening):
    """Top-level argument/property spans. Strings and comments are already masked."""
    expected = [PAIRS[structure[opening]]]
    start = opening + 1
    spans = []
    for token in TOKEN.finditer(structure, start):
        char = token.group()
        if char in PAIRS:
            expected.append(PAIRS[char])
        elif char == ",":
            if len(expected) == 1:
                spans.append((start, token.start()))
                start = token.end()
        elif char == expected[-1]:
            expected.pop()
            if not expected:
                spans.append((start, token.start()))
                return spans, token.end()
        else:
            break
    return [], None


def literal(expression):
    match = STRING.fullmatch(expression)
    if match and not (match[1] == "`" and "${" in match[2]):
        return match[2]
    return None


def simple_path(value):
    return value is not None and SAFE_PATH.fullmatch(value) and not {".", ".."}.intersection(value.split("/"))


def options_at(source, structure, start, end):
    start += len(source[start:end]) - len(source[start:end].lstrip())
    if structure[start:start + 1] != "{":
        return None
    spans, close = fields(structure, start)
    if close is None or source[close:end].strip():
        return None
    options = {}
    for left, right in spans:
        raw = source[left:right].strip()
        if not raw:
            continue
        key, colon, value = raw.partition(":")
        key = key.strip()
        # A spread, computed key or request interceptor could replace routing options.
        if not NAME.fullmatch(key) or key in {"onRequest", "__proto__"}:
            return None
        if key in {"method", "baseURL"}:
            if key in options:
                return None
            expr = value.strip() if colon else key
            offset = left + source[left:right].index(raw)
            options[key] = (expr, offset, offset + len(raw) - len(expr))
    return options


def local_base(source, structure, name, uses):
    """Only fold a top-level const used exclusively as a baseURL option."""
    token = r'(?<![\w$])' + re.escape(name) + r'(?![\w$])'
    declarations = list(re.finditer(r'\bconst\s+(' + token + r')\s*=', structure))
    if len(declarations) != 1:
        return None, None
    decl = declarations[0]
    before = structure[:decl.start()]
    if any(before.count(left) != before.count(right) for left, right in PAIRS.items()):
        return None, None
    # A parameter, import or other binding with this name makes scope uncertain.
    for use in re.finditer(token, structure):
        prefix = structure[max(0, use.start() - 3):use.start()]
        if prefix.endswith(".") and prefix != "...":
            continue
        if use.start() != decl.start(1) and use.start() not in uses:
            return None, None
    value = re.match(r'\s*', source[decl.end():]).end() + decl.end()
    match = STRING.match(source, value)
    if match:
        tail = source[match.end():]
        if re.match(r'^[ \t]*(?:;|$|\n\s*(?:const|let|export|function|await|return|\$fetch)\b)', tail):
            return literal(match.group()), decl.start()
    return None, decl.start()


def inspect_call(source, structure, call, line, uses):
    spans, close = fields(structure, call.end() - 1)
    if close is None:
        return {"reason": "unsupported_arguments"}
    args = [(a, b) for a, b in spans if source[a:b].strip()]
    if not 1 <= len(args) <= 2:
        return {"reason": "unsupported_arguments"}
    a, b = args[0]
    url = literal(source[a:b].strip())
    if url is None:
        return {"reason": "dynamic_url"}
    path = url.partition("?")[0]
    if not simple_path(path):
        return {"reason": "external_or_unsupported_url"}
    details = {"request_path": path}
    options = options_at(source, structure, *args[1]) if len(args) == 2 else {}
    if options is None:
        return dict(details, reason="dynamic_options")
    method = literal(options["method"][0]) if "method" in options else "GET"
    if not method or method.upper() not in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}:
        return dict(details, reason="dynamic_or_unsupported_method")
    details["method"] = method.upper()
    if "baseURL" in options:
        expression, position, value_at = options["baseURL"]
        details["base_option_line"] = line(position)
        if NAME.fullmatch(expression):
            uses[expression].add(value_at)
            if expression == "baseURL":
                uses[expression].add(position)
            return dict(details, binding=expression)
        return with_base(details, literal(expression))
    elif not path.startswith("/"):
        return dict(details, reason="relative_url_without_base")
    return dict(details, resolved_path=path)


def with_base(details, base):
    if not simple_path(base) or not base.startswith("/"):
        return dict(details, reason="unresolved_base_url")
    path = details["request_path"]
    prefix = base.rstrip("/")
    if not prefix and not path.startswith("/"):
        return dict(details, reason="relative_url_without_base")
    if path != prefix and not path.startswith(prefix + "/"):
        path = prefix + "/" + path.lstrip("/")
    return dict(details, resolved_path=path)


def requests(body, source, structure, markup):
    if markup:
        visible = MARKUP_COMMENT.sub(lambda match: blank(match.group()), body)
        scripts = (match.span(1) for match in SCRIPT_BLOCK.finditer(visible))
    else:
        scripts = [(0, len(body))]
    for start, end in scripts:
        script, code = source[start:end], structure[start:end]
        matches = list(CALL.finditer(code))
        if not matches:
            continue
        first_line = body.count("\n", 0, start) + 1
        newlines = [m.start() for m in re.finditer("\n", code)]

        def line(position):
            return first_line + bisect_left(newlines, position)

        # A local import, parameter or declaration can replace the Nuxt helper.
        positions = {match.start() for match in matches}
        declarations = {match.end() - len("$fetch") for match in
                        re.finditer(r'\bfunction\s*\*?\s*\$fetch\b', code)}
        other_binding = any(match.start() not in positions and not code[match.end():].lstrip().startswith(".")
                            for match in FETCH_NAME.finditer(code))
        if declarations or other_binding:
            for match in matches:
                if match.start() not in declarations:
                    yield line(match.start()), "nuxt_request", {"reason": "unverified_fetch_binding"}
            continue
        uses = defaultdict(set)
        calls = [(call.start(), inspect_call(script, code, call, line, uses))
                 for call in matches]
        bindings = {name: local_base(script, code, name, offsets) for name, offsets in uses.items()}
        for position, details in calls:
            name = details.pop("binding", None)
            if name is not None:
                base, declaration = bindings[name]
                if declaration is not None and declaration < position:
                    details["base_declaration_line"] = line(declaration)
                    details = with_base(details, base)
                else:
                    details["reason"] = "unresolved_base_url"
            yield line(position), "nuxt_request", details
