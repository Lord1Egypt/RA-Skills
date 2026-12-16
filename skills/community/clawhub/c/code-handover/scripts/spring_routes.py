"""Resolve literal paths on common Spring MVC composed mappings."""

import re


ANNOTATION = re.compile(
    r'@(?:[\w$]+\.)*(RequestMapping|(?:Get|Post|Put|Patch|Delete)Mapping)\b'
)
ANNOTATION_OR_BRACE = re.compile(ANNOTATION.pattern + r"|[{}]")
LITERAL = re.compile(r'"([^"\\\n]*)"')
NAMED_PATH = {"value", "path"}


def top_level_args(structure):
    depth = 0
    start = 0
    for index, char in enumerate(structure):
        if char in "({[":
            depth += 1
        elif char in ")}]":
            depth -= 1
        elif char == "," and depth == 0:
            yield start, index
            start = index + 1
    yield start, len(structure)


def literal_paths(value):
    if value.startswith("{") and value.endswith("}"):
        values = value[1:-1].strip()
        if not values:
            return ("",)
        paths = re.fullmatch(r'\s*"[^"\\\n]*"\s*(?:,\s*"[^"\\\n]*"\s*)*,?\s*', values)
        return tuple(LITERAL.findall(values)) if paths else None
    match = LITERAL.fullmatch(value)
    return (match[1],) if match else None


def mapping_paths(source, structure):
    path = None
    for start, end in top_level_args(structure):
        argument = source[start:end].strip()
        if not argument:
            continue
        named = re.match(r"^(\w+)\s*=", argument)
        if named and named[1] not in NAMED_PATH:
            continue
        if path is not None:
            return None
        value = argument[named.end():].strip() if named else argument
        path = literal_paths(value)
        if path is None:
            return None
    return path if path is not None else ("",)


def annotation_paths(source, structure, end):
    opening = re.match(r"\s*\(", structure[end:])
    if not opening:
        return ("",)
    start = end + opening.end()
    depth = 1
    for cursor in range(start, len(structure)):
        if structure[cursor] == "(":
            depth += 1
        elif structure[cursor] == ")":
            depth -= 1
            if depth == 0:
                return mapping_paths(source[start:cursor], structure[start:cursor])
    return None


def spring_routes(source, structure, declaration):
    class_mappings = [
        match for match in ANNOTATION.finditer(structure, 0, declaration.start())
        if match[1] == "RequestMapping"
    ]
    if len(class_mappings) > 1:
        return
    bases = annotation_paths(source, structure, class_mappings[0].end()) if class_mappings else ("",)
    if bases is None:
        return
    depth = 0
    for match in ANNOTATION_OR_BRACE.finditer(structure, declaration.end()):
        token = match.group()
        if token == "{":
            depth += 1
            continue
        if token == "}":
            depth -= 1
            continue
        if depth != 1 or match[1] == "RequestMapping":
            continue
        paths = annotation_paths(source, structure, match.end())
        if paths is None:
            continue
        for base in bases:
            for path in paths:
                joined = base.rstrip("/") + "/" + path.lstrip("/") if path else base
                yield match.start(), match[1][:-len("Mapping")].upper(), "/" + joined.lstrip("/")
