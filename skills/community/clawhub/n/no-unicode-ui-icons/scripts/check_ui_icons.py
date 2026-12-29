#!/usr/bin/env python3
"""Read-only UI icon check. Exit 0 = clean, 1 = findings, 2 = incomplete."""

import argparse
import codecs
import html
import os
from pathlib import Path
import re
import sys
import unicodedata


EXTENSIONS = set("""
.gd .tscn .tres .cs .unity .prefab .asset .uxml .uss .shader .qml .ui .xaml
.axaml .razor .cshtml .cpp .cc .cxx .c .h .hpp .m .mm .swift .storyboard .xib
.java .kt .kts .dart .arb .lua .luau .py .pyw .kv .rb .rs .go .zig .hx .haxe
.js .jsx .ts .tsx .mjs .cjs .vue .svelte .astro .html .htm .svg .css .scss .less
.wxml .wxss .axml .ets .json .json5 .yaml .yml .xml .resx .strings .po .pot
.csv .toml .ini .cfg .properties .ftl .rpy .gml .yy .scene .fire .gui .fxml
""".split())
IGNORE_DIRS = {
    ".git", ".svn", ".hg", ".godot", ".import", ".dart_tool", ".gradle",
    ".venv", "venv", "__pycache__", "node_modules", "vendor", "build",
    "dist", "target", "obj", ".next", ".nuxt", "DerivedData", "Pods",
}
HASH_COMMENTS = set(".gd .py .pyw .rpy .rb .kv .yaml .yml .po .pot .toml .ini .cfg .properties".split())
STYLES = {".css", ".scss", ".less", ".uss", ".wxss"}

# These five are checked even in indirect mappings and localization data.
FIXED = {0x25A3, 0x25A4, 0x25A5, 0x25A6, 0x2727}
RANGES = (
    (0x00d7, 0x00d7),
    (0x2190, 0x21ff), (0x2300, 0x23ff), (0x2500, 0x27bf),
    (0x2900, 0x297f), (0x2b00, 0x2bff), (0xe000, 0xf8ff),
    (0x1f000, 0x1faff), (0xf0000, 0xffffd), (0x100000, 0x10fffd),
)
SYMBOLS = re.compile("[" + "".join(f"{chr(a)}-{chr(b)}" for a, b in RANGES) + "]")
UI_HINT = re.compile(
    r"label|button|icon|glyph|badge|caption|title|text|tooltip|placeholder|"
    r"draw_string|drawstr|set_?string|content\s*:|hud|menu|sprite|\btabs?\b", re.I
)

# Preserve quoted URLs, color codes and line numbers when removing comments.
QUOTED = r'''"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\\n])*`'''


def without_comments(source, ext):
    comments = [r"<!--[\s\S]*?-->"]
    if ext in HASH_COMMENTS or ext in {".tscn", ".tres", ".unity", ".prefab", ".asset"}:
        comments.append(r"#[^\n]*")
        if ext in {".tscn", ".tres", ".ini", ".cfg"}:
            comments.append(r";[^\n]*")
    elif ext in {".lua", ".luau"}:
        comments.extend([r"--\[\[[\s\S]*?\]\]", r"--[^\n]*"])
    elif ext not in {".xml", ".xaml", ".axaml", ".ui", ".csv", ".html", ".htm", ".svg", ".json", ".arb", ".resx"}:
        comments.extend([r"/\*[\s\S]*?\*/", r"//[^\n]*"])
    tokens = re.compile(f"({QUOTED})|{'|'.join(comments)}")
    return tokens.sub(lambda m: m[1] if m[1] else " " + "\n" * m[0].count("\n"), source)


ESCAPES = re.compile(
    r"\\(?:u([0-9a-fA-F]{4})|U([0-9a-fA-F]{8})|[ux]\{([0-9a-fA-F]{1,8})\}"
    r"|x([0-9a-fA-F]{4})|N\{([^}\n]+)\})"
)
ENTITY = re.compile(r"&(?:#[xX][\da-fA-F]{1,8}|#\d{1,8}|[a-zA-Z]\w{1,32});")
CONSTRUCTOR = re.compile(
    r"(?:\b(?:chr|chrW|char|QChar|fromCodePoint|fromCharCodes?|"
    r"ConvertFromUtf32|UnicodeScalar|toChar|from_u32)\s*\(\s*|\(char\)\s*)"
    r"(0x[\da-f]+|\d{4,7})\b", re.I
)
SURROGATES = re.compile(r"[\ud800-\udbff][\udc00-\udfff]")


def decode_line(line, ext):
    def escape(m):
        try:
            if m[5]:
                return unicodedata.lookup(m[5])
            return chr(int(next(group for group in m.groups() if group), 16))
        except (ValueError, KeyError):
            return m[0]

    def constructor(m):
        try:
            return '"' + chr(int(m[1], 0)) + '"'
        except ValueError:
            return m[0]

    if "\\" in line:
        line = ESCAPES.sub(escape, line)
        line = SURROGATES.sub(
            lambda m: chr(0x10000 + ((ord(m[0][0]) - 0xd800) << 10) + ord(m[0][1]) - 0xdc00), line
        )
        if ext in STYLES or re.search(r"\bcontent\s*:", line):
            line = re.sub(r"\\([\da-fA-F]{3,6})\s?", lambda m: chr(min(int(m[1], 16), 0x10ffff)), line)
    if "&" in line:
        line = ENTITY.sub(lambda m: html.unescape(m[0]), line)
    if "(" in line:
        line = CONSTRUCTOR.sub(constructor, line)
    return line


def looks_like_icon(line, match, hint):
    # Narrow ambiguous cases such as "5 × 6" and "A → B" to label boundaries.
    start = match.start() - 1
    while start >= 0 and line[start].isspace():
        start -= 1
    end = match.end()
    while end < len(line) and (line[end].isspace() or line[end] in "\ufe0f\ufe0e"):
        end += 1
    at_start = start < 0 or line[start] in "\"'`>:=(["
    at_end = end == len(line) or line[end] in "\"'`<,)]}"
    if at_start and at_end:
        return True
    cp = ord(match[0])
    if 0x25a0 <= cp <= 0x27bf or cp >= 0xe000:
        return bool(hint or at_start or at_end)
    return bool(cp != 0xd7 and hint and (at_start or at_end))


def findings(source, ext):
    for number, raw in enumerate(without_comments(source, ext).splitlines(), 1):
        if raw.isascii() and not any(c in raw for c in "\\&("):
            continue
        line = decode_line(raw, ext)
        hint = UI_HINT.search(line)
        seen = set()
        for match in SYMBOLS.finditer(line):
            symbol = match[0]
            if symbol in seen:
                continue
            cp = ord(symbol)
            if cp in FIXED or looks_like_icon(line, match, hint):
                seen.add(symbol)
                yield number, cp, "UI001" if cp in FIXED else "UI002"


def linked(path):
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def files(paths, error):
    for root in paths:
        if root.is_file():
            # An explicitly named text file is checked regardless of extension.
            yield root
        elif root.is_dir():
            for folder, dirs, names in os.walk(root, onerror=lambda e: error(e.filename, "cannot list directory")):
                dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS and not linked(Path(folder) / d))
                for name in sorted(names):
                    path = Path(folder) / name
                    if path.suffix.lower() in EXTENSIONS and not linked(path):
                        yield path
        else:
            error(root, "path not found or inaccessible")


def read_source(path):
    data = path.read_bytes()
    if data.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        return data.decode("utf-32")
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16")
    if b"\0" in data:
        raise UnicodeError("binary")
    return data.decode("utf-8-sig")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, help="UI source files or directories (default: .)")
    args = parser.parse_args()
    errors = hits = 0
    checked = set()

    def error(path, reason):
        nonlocal errors
        errors += 1
        print(f"{path}: {reason}", file=sys.stderr)

    for path in files(args.paths or [Path(".")], error):
        try:
            key = path.resolve()
            if key in checked:
                continue
            source = read_source(path)
            checked.add(key)
            for line, cp, rule in findings(source, path.suffix.lower()):
                hits += 1
                print(f"{path}:{line}: {rule} U+{cp:04X} check icon usage")
        except UnicodeError:
            error(path, "binary or unsupported encoding; inspect manually")
        except OSError:
            error(path, "cannot read file")
    if not checked and not errors:
        error("scan", "no eligible files; specify UI source paths")
    print(f"files={len(checked)} findings={hits} errors={errors}")
    return 2 if errors else int(bool(hits))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")
    sys.exit(main())
