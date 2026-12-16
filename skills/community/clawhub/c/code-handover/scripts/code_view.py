"""Print many source files in one compact, numbered, page-sized text."""

import re

from path_roles import is_test_path
from source_lex import CLIENT_FILES, MARKUP_COMMENT, UnsupportedCommentFilter, blank, uncomment_lines
from source_scope import source_files

RANGE = re.compile(r"^(.+):(\d+)-(\d+)$")
WIDEST_LINE = 300
PUNCTUATION = re.compile(r"[\s{}()\[\];,]*")
JAVA_NOISE = re.compile(
    r"(?:import|package)\s[\w.*\s]+;"
    r"|@(?:Override|Slf4j|Getter|Setter|Builder|Data|ToString|EqualsAndHashCode|RequiredArgsConstructor"
    r"|NoArgsConstructor|AllArgsConstructor|SuppressWarnings|Operation|Tag|Schema|Parameter|ApiResponses?)"
    r"(?:\([^()]*\))?")
MARKUP_FILES = {".vue", ".html", ".htm", ".svelte"}
HASH_COMMENTS = {".py", ".yml", ".yaml", ".sh", ".properties", ".toml", ".rb", ".conf"}
BLOCK = re.compile(r"<(style|script)\b[^>]*>[\s\S]*?(?:</\1\s*>|\Z)", re.I)
LOOKS = re.compile(r'<i\b[^>]*></i>|\s(?:class|aria-hidden|width|height|radius)="[^"]*"')
BULK_NAMES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "gradlew", "mvnw"}
BULK_SUFFIXES = {".svg", ".map", ".lock", ".css", ".scss", ".csv"}


def markup_lines(path, lines):
    """Keep the template, drop comments and styles, and filter comments inside scripts."""
    body = MARKUP_COMMENT.sub(lambda m: blank(m.group()), "\n".join(lines))
    body = BLOCK.sub(lambda m: blank(m.group()) if m[1].lower() == "style" else m.group(), body)
    kept = body.split("\n")
    if path.suffix.lower() != ".vue":
        return kept
    scripts = set()
    for match in BLOCK.finditer(body):
        if match[1].lower() == "script":
            first = body.count("\n", 0, match.start())
            scripts.update(range(first + 1, first + match.group().count("\n")))
    code = uncomment_lines(path, lines)
    # Icons and styling attributes say how a screen looks; its words and handlers say what it does.
    return [code[i] if i in scripts else LOOKS.sub("", line) for i, line in enumerate(kept)]


def compact(path, lines, comments=False):
    """Yield (number, text) for the lines that can carry behaviour."""
    suffix = path.suffix.lower()
    step = 2 if suffix in MARKUP_FILES | CLIENT_FILES | {".yml", ".yaml"} else 4
    shown = lines
    if not comments:
        try:
            shown = markup_lines(path, lines) if suffix in MARKUP_FILES else uncomment_lines(path, lines)
        except UnsupportedCommentFilter:
            shown = lines
    for number, line in enumerate(shown, 1):
        text = line.strip()
        if PUNCTUATION.fullmatch(text):
            continue
        if not comments:
            if suffix == ".java" and JAVA_NOISE.fullmatch(text):
                continue
            if suffix in HASH_COMMENTS and text.startswith("#") and not text.startswith("#!"):
                continue
        indent = len(line) - len(line.lstrip())
        if len(text) > WIDEST_LINE:
            text = text[:WIDEST_LINE] + f" …(+{len(text) - WIDEST_LINE})"
        yield number, " " * (1 + indent // step) + text


def selected(root, args):
    """Resolve files, folders, globs and path:start-end ranges to (relative path, range, named directly)."""
    seen = set()
    for item in args.paths:
        match = RANGE.match(item)
        span = (int(match[2]), int(match[3])) if match else None
        name = match[1] if match else item
        names = [name]
        if any(char in name for char in "*?") and not (root / name).exists():
            names = [p.relative_to(root).as_posix() for p in sorted(root.glob(name)) if p.is_file()]
            if not names:
                yield name, None, None
        for one in names:
            args.paths = [one]
            direct = span is not None or (len(names) == 1 and (root / one).is_file())
            for path in source_files(root, args):
                if (path, span) not in seen:
                    seen.add((path, span))
                    yield path, span, direct


def pages(blocks, size):
    """Split file blocks into pages at line boundaries, repeating the file header on a continued page."""
    result, current, used = [], [], 0
    for header, rows in blocks:
        for index, row in enumerate([header, *rows]):
            if used + len(row) + 1 > size and current:
                result.append(current)
                current, used = [], 0
                if index:
                    current.append(header + " (continued)")
                    used = len(current[0]) + 1
            current.append(row)
            used += len(row) + 1
    if current:
        result.append(current)
    return result


def code_view(root, args, read_text):
    coverage = {"files_read": [], "bytes_read": 0, "skipped": {}}
    blocks, tests, unmatched = [], 0, []
    for path, span, direct in selected(root, args):
        if direct is None:
            unmatched.append(path)
            continue
        if not direct:
            if is_test_path(path) and not args.tests:
                tests += 1
                continue
            if path.name in BULK_NAMES or path.suffix.lower() in BULK_SUFFIXES:
                coverage["skipped"][path.as_posix()] = "lock, style or asset file"
                continue
        lines = read_text(root, path, coverage)
        if lines is None:
            continue
        rows = [f"{n}{text}" for n, text in compact(path, lines, args.comments)
                if span is None or span[0] <= n <= span[1]]
        blocks.append((f"## {path.as_posix()} ({len(lines)} lines)", rows))
    book = pages(blocks, args.chars)
    page = args.page
    if book and page > len(book):
        raise ValueError(f"--page {page} is past the end: {len(book)} page(s); use --page 1 to {len(book)}.")
    out = list(book[page - 1]) if book else []
    notes = [f"page {page}/{max(len(book), 1)}, {len(blocks)} files"]
    if page < len(book):
        notes.append(f"next: --page {page + 1}")
    if tests:
        notes.append(f"{tests} test files left out (--tests keeps them)")
    if coverage["skipped"]:
        names = list(coverage["skipped"])
        notes.append(f"{len(names)} skipped: " + ", ".join(names[:3]) + (" …" if len(names) > 3 else ""))
    if unmatched:
        notes.append("no match: " + ", ".join(unmatched))
    return "\n".join(["[" + "; ".join(notes) + "]", *out])
