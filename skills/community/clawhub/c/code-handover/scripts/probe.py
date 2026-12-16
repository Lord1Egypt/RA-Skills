"""Collect source paths and line evidence for a local code handover."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

from code_view import code_view
from reach import reach
from risk_hints import KINDS, collect_risks
from web_links import collect_links
from source_lex import UnsupportedCommentFilter, uncomment_lines
from unused_java import private_method_hints
from java_evidence import CLIENT_SUFFIXES, SOURCE_SUFFIXES, hints
from path_roles import candidate_roles, feature_entry_kind, is_test_path
from source_scope import MissingSourceError, source_files, source_path
from jsonout import dump_json


BACKGROUND_ANNOTATION = re.compile(
    r"@(?:Scheduled|EventListener|TransactionalEventListener|KafkaListener|RabbitListener|JmsListener|SqsListener)\b")
DATA_ANNOTATION = re.compile(r"@(?:Entity|Embeddable|MappedSuperclass|Document|Table)\b")
REQUEST_ANNOTATION = re.compile(
    r"@(?:RestController|Controller|RequestMapping|GetMapping|PostMapping|PutMapping|DeleteMapping|PatchMapping|WebServlet)\b")
MAX_TEXT_BYTES = 2 * 1024 * 1024
MAX_LINE_CHARS = 300


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer.")
    return number


def survey(root, args, result):
    roles = defaultdict(lambda: {"count": 0, "paths": []})
    directories = defaultdict(int)
    components = defaultdict(lambda: defaultdict(list))
    weak_entries = defaultdict(list)
    scope_children = {Path(name): set() for name in args.paths}
    coverage = result["coverage"]
    coverage["paths_listed"] = 0
    sample_paths = result["sample_paths"] = []
    for relative in source_files(root, args):
        coverage["paths_listed"] += 1
        if len(sample_paths) < args.limit:
            sample_paths.append(relative.as_posix())
        directories[relative.parts[0] if len(relative.parts) > 1 else "."] += 1
        for parent in relative.parents:
            if parent in scope_children:
                parts = relative.relative_to(parent).parts
                if len(parts) > 1:
                    scope_children[parent].add((parent / parts[0]).as_posix())
        if (relative.suffix.lower() in {".html", ".htm", ".xhtml", ".jsp", ".asp", ".aspx", ".php"}
                or (relative.stem.lower() in {"main", "app", "server", "program"}
                    and relative.suffix.lower() in CLIENT_SUFFIXES | {".py", ".go", ".rs", ".cs", ".rb"})):
            samples = weak_entries[relative.parent]
            if len(samples) < 3:
                samples.append(relative.as_posix())
        for role in candidate_roles(relative):
            group = roles[role]
            group["count"] += 1
            if len(group["paths"]) < args.limit:
                group["paths"].append(relative.as_posix())
            if role == "manifest":
                components[relative.parent]["manifests"].append(relative.as_posix())
            elif role == "web_entry":
                components[relative.parent]["web_entries"].append(relative.as_posix())
    result["directories"] = dict(sorted(directories.items(), key=lambda item: (-item[1], item[0]))[:args.limit])
    result["directory_count"] = len(directories)
    # Keep every sibling visible even when representative file samples are capped.
    result["scope_children"] = {path.as_posix(): sorted(children) for path, children in scope_children.items()}
    declared = set(components)
    for directory, paths in weak_entries.items():
        if directory in declared or any(p.parts and p in declared for p in directory.parents):
            continue
        components[directory]["entry_hints"] = paths
    project_roots = sorted(components, key=lambda path: (len(path.parts), path.as_posix()))
    result["project_candidate_count"] = len(project_roots)
    result["project_candidates"] = [
        {"directory": path.as_posix(), **{kind: sorted(files) for kind, files in components[path].items()}}
        for path in project_roots[:args.limit]
    ]
    result["candidates"] = dict(roles)


def java_content_role(path, lines):
    """Read a Java file's own annotations: its name and folder only suggest what it does."""
    code = "\n".join(uncomment_lines(path, lines))
    request = REQUEST_ANNOTATION.search(code)
    background = BACKGROUND_ANNOTATION.search(code)
    declares_class = re.search(r"^\s*(?:(?:public|abstract|final|static)\s+)*(?:class|enum|record)\s", code, re.M)
    declares_interface = re.search(r"^\s*(?:(?:public|static)\s+)*interface\s", code, re.M)
    if declares_interface and not declares_class:
        declaration = "interface"
    elif DATA_ANNOTATION.search(code):
        declaration = "data_class"
    else:
        declaration = None
    return request, background, declaration


def feature_inventory(root, args, result):
    rows = []
    paths_listed = 0
    scan = not getattr(args, "names_only", False)
    for path in source_files(root, args):
        paths_listed += 1
        kind = feature_entry_kind(path)
        scanned = scan and path.suffix.lower() == ".java" and not is_test_path(path)
        row = {"path": path.as_posix(), "kind": kind} if kind else None
        if scanned and (kind is None or kind in {"server_handler", "background_entry"}):
            lines = read_text(root, path, result["coverage"])
            request, background, declaration = java_content_role(path, lines) if lines else (None, None, None)
            signal = request or background
            if row is None and signal:
                row = {"path": path.as_posix(), "kind": "server_handler" if request else "background_entry"}
            if row is not None and signal and row["kind"] == ("server_handler" if request else "background_entry"):
                row["signal"] = signal.group()
            if row is not None and declaration and not signal:
                # The folder or file name suggested a role, but an interface or a persistence/data class
                # cannot be an entry point by itself.
                row["declaration"] = declaration
        if row:
            rows.append(row)
    result["coverage"]["paths_listed"] = paths_listed
    result["entry_inventory"] = rows
    if args.review is None:
        return

    records = json.loads(args.review.read_text(encoding="utf-8-sig"))
    if not isinstance(records, dict):
        raise ValueError("Expected a review object keyed by source-relative inventory path.")
    expected = {row["path"] for row in rows}
    valid_status = {"documented", "redirect", "supporting", "unverified"}
    counts = dict.fromkeys(sorted(valid_status), 0)
    invalid = []
    unverified = []
    for path in sorted(expected.intersection(records)):
        entry = records[path]
        if (not isinstance(entry, dict) or not isinstance(entry.get("status"), str)
                or entry["status"] not in valid_status or not isinstance(entry.get("description"), str)
                or not entry["description"].strip()):
            invalid.append(path)
            continue
        counts[entry["status"]] += 1
        if entry["status"] == "unverified":
            unverified.append(path)
    missing = sorted(expected.difference(records))
    extra = sorted(records.keys() - expected)
    result["entry_review"] = {"missing": missing, "invalid": invalid, "extra": extra, "unverified": unverified,
                              "counts": counts, "complete": not (missing or invalid or extra)}


HANGUL = re.compile("[가-힣]")


def decode_source(data):
    """Decode a source file as UTF-8, or as CP949 (a superset of EUC-KR) when that is the only fit.

    CP949 is accepted only when the result contains Hangul, so a Western legacy file is skipped instead of
    being read as Korean noise. Returns ``(text, None)``, ``(text, "cp949")`` or ``(None, None)``.
    """
    try:
        return data.decode("utf-8-sig"), None
    except UnicodeDecodeError:
        pass
    try:
        text = data.decode("cp949")
    except UnicodeDecodeError:
        return None, None
    return (text, "cp949") if HANGUL.search(text) else (None, None)


def read_text(root, relative, coverage):
    name = relative.as_posix()
    path = source_path(root, name)
    if not path.is_file():
        raise ValueError(f"Expected a regular source file: {name}")
    if path.stat().st_size > MAX_TEXT_BYTES:
        coverage["skipped"][name] = "file exceeds the byte limit"
        return None
    with path.open("rb") as file:
        data = file.read(MAX_TEXT_BYTES + 1)
    coverage["files_read"].append(name)
    coverage["bytes_read"] += len(data)
    if len(data) > MAX_TEXT_BYTES or b"\0" in data:
        coverage["skipped"][name] = "file exceeds the byte limit or contains NUL bytes"
        return None
    text, encoding = decode_source(data)
    if text is None:
        coverage["skipped"][name] = "file is not UTF-8 or Korean CP949"
        return None
    if encoding:
        coverage.setdefault("encodings", {})[name] = encoding
    return text.splitlines()


def evidence(relative, number, line):
    return {
        "path": relative.as_posix(),
        "line": number,
        "text": line[:MAX_LINE_CHARS],
        "line_truncated": len(line) > MAX_LINE_CHARS,
    }


def search(root, args, result):
    terms = [args.literal, *args.also]
    if any(not term.strip() for term in terms):
        raise ValueError("Search literals must be nonempty.")
    needles = [term.casefold() for term in terms]
    result["terms"] = terms
    result["ignore_comments"] = args.ignore_comments
    matches = result["matches"] = []
    coverage = result["coverage"]
    for index, relative in enumerate(source_files(root, args)):
        if index == args.max_files:
            coverage["stopped_at"] = "file limit"
            break
        lines = read_text(root, relative, coverage)
        if lines is None:
            continue
        try:
            searchable = uncomment_lines(relative, lines) if args.ignore_comments else lines
        except ValueError as error:
            coverage["skipped"][relative.as_posix()] = str(error)
            continue
        for number, line in enumerate(searchable, 1):
            folded = line.casefold()
            matched = [term for term, needle in zip(terms, needles) if needle in folded]
            if matched:
                if len(matches) == args.limit:
                    coverage["stopped_at"] = "match limit"
                    return
                matches.append({**evidence(relative, number, lines[number - 1]), "terms": matched})


def java_trace(root, args, result):
    coverage = result["coverage"]
    rows = result["hints"] = []
    inspected = 0
    for path in source_files(root, args):
        if path.suffix.lower() not in SOURCE_SUFFIXES:
            continue
        if inspected >= args.max_files:
            coverage["stopped_at"] = "file limit"
            break
        inspected += 1
        lines = read_text(root, path, coverage)
        if lines is None:
            continue
        try:
            for number, kind, anchor in hints(path, lines):
                if len(rows) >= args.limit:
                    coverage["stopped_at"] = "hint limit"
                    return
                rows.append({**evidence(path, number, lines[number - 1]), "kind": kind, "anchor": anchor[:MAX_LINE_CHARS]})
        except ValueError as error:
            coverage["skipped"][path.as_posix()] = str(error)


def web_links(root, args, result):
    deployment = args.compose or args.gateway
    if deployment and not (args.trace_routes and args.environment):
        raise ValueError("Use --trace-routes and name the assumed --environment with deployment files.")
    if args.environment and not deployment:
        raise ValueError("--environment requires --compose or --gateway.")
    if args.trace_routes and args.family and "http" not in args.family:
        raise ValueError("--trace-routes needs --family http.")
    collect_links(root, args, result, source_files, read_text)
    if deployment:
        from deployment_routes import deployment_context
        deployment_context(root, args, result, read_text)


def unused_java(root, args, result):
    coverage = result["coverage"]
    candidates = result["candidates"] = []
    java_files = (path for path in source_files(root, args) if path.suffix.lower() == ".java")
    for index, path in enumerate(java_files):
        if index == args.max_files:
            coverage["stopped_at"] = "file limit"
            break
        lines = read_text(root, path, coverage)
        if lines is None:
            continue
        for candidate in private_method_hints(lines):
            if len(candidates) == args.limit:
                coverage["stopped_at"] = "candidate limit"
                return
            candidates.append({"path": path.as_posix(), **candidate})


def risks(root, args, result):
    collect_risks(root, args, result, source_files, read_text, evidence)


def excerpt(root, args, result):
    end = args.end if args.end is not None else args.start + 79
    if not args.start <= end < args.start + 200:
        raise ValueError("Select an inclusive range of up to 200 lines.")
    relative = source_path(root, args.path).relative_to(root)
    lines = read_text(root, relative, result["coverage"])
    result["requested_lines"] = [args.start, end]
    result["lines"] = [
        evidence(relative, number, line)
        for number, line in enumerate((lines or [])[args.start - 1:end], args.start)
    ]


def anchor_status(lines, expected_line, literal, *, exact=False):
    def matches(line):
        return line == literal if exact else literal in line

    if expected_line <= len(lines) and matches(lines[expected_line - 1]):
        return {"status": "matched", "line": expected_line}

    locations = [number for number, line in enumerate(lines, 1) if matches(line)]
    if len(locations) == 1:
        return {"status": "moved", "line": locations[0]}
    if locations:
        return {
            "status": "ambiguous",
            "candidate_count": len(locations),
            "candidate_lines": locations[:10],
        }
    return {"status": "not_found"}


def anchors_from_file(path):
    """Read [path, line, literal] triples from JSON so shell quoting cannot alter a literal."""
    items = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(items, list) or not all(isinstance(item, list) and len(item) == 3 for item in items):
        raise ValueError("Expected a JSON array of [path, line, literal] triples.")
    return [(str(name), str(line), literal if isinstance(literal, str) else "") for name, line, literal in items]


def verify(root, args, result):
    checks = []
    requested = list(args.at or []) + (anchors_from_file(args.anchors) if args.anchors else [])
    if not requested:
        raise ValueError("Give at least one --at PATH LINE LITERAL or an --anchors JSON file.")
    for name, raw_line, literal in requested:
        try:
            expected_line = int(raw_line)
        except ValueError:
            raise ValueError(f"Expected an integer line number for {name}.") from None
        if expected_line < 1 or not literal.strip() or literal.splitlines() != [literal]:
            raise ValueError(f"Expected a positive line number and one nonempty literal for {name}.")
        checks.append((Path(name), expected_line, literal))

    result["scope"] = list(dict.fromkeys(path.as_posix() for path, _, _ in checks))
    anchors = result["anchors"] = []
    result["ignore_comments"] = args.ignore_comments
    coverage = result["coverage"]
    files, unfiltered = {}, set()
    for path, expected_line, literal in checks:
        if path not in files:
            try:
                lines = read_text(root, path, coverage)
                if lines is not None and args.ignore_comments:
                    try:
                        lines = uncomment_lines(path, lines)
                    except UnsupportedCommentFilter:
                        # Compare the raw line and say so; failing would only teach callers to drop the flag.
                        unfiltered.add(path)
                files[path] = (lines, "unreadable")
            except (FileNotFoundError, MissingSourceError):
                coverage["skipped"][path.as_posix()] = "file not found"
                files[path] = (None, "missing_file")
            except (OSError, ValueError) as error:
                coverage["skipped"][path.as_posix()] = str(error)
                files[path] = (None, "unreadable")
        lines, failure = files[path]
        status = anchor_status(lines, expected_line, literal, exact=args.strict) if lines is not None else {"status": failure}
        anchors.append({
            "path": path.as_posix(), "expected_line": expected_line, "literal": literal, **status,
            **({"comments": "not filtered"} if path in unfiltered else {})
        })


def add_source_scope_flags(command):
    command.add_argument("--name", action="append", default=[], help="Filename glob (repeatable)")
    command.add_argument("--exclude", action="append", default=[], help="Source-relative path to omit (repeatable)")
    command.add_argument("--no-gitignore", action="store_true",
                         help="Also walk plain directories the root .gitignore lists (e.g. output/)")


def add_scope_flags(command):
    add_source_scope_flags(command)
    command.add_argument("--limit", type=positive, default=20, help="Candidate samples per group or total matches")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    commands = parser.add_subparsers(dest="action", required=True)
    survey_cmd = commands.add_parser("survey", help="Group architecture candidates without reading file contents")
    survey_cmd.add_argument("paths", nargs="*", default=["."])
    add_scope_flags(survey_cmd)
    inventory_cmd = commands.add_parser("feature-inventory", help="List conventional entry files and check their review coverage")
    inventory_cmd.add_argument("paths", nargs="+")
    inventory_cmd.add_argument("--review", type=Path, help="JSON review keyed by source-relative entry path")
    inventory_cmd.add_argument("--names-only", action="store_true",
                               help="Classify by file and folder name only. By default Java files are also opened "
                                    "to find handlers and scheduled or message-listening classes by annotation")
    add_source_scope_flags(inventory_cmd)
    search_cmd = commands.add_parser("search", help="Find literal anchors within explicit files or directories")
    search_cmd.add_argument("literal")
    search_cmd.add_argument("paths", nargs="+")
    search_cmd.add_argument("--also", action="append", default=[], help="Additional literal to find (repeatable)")
    search_cmd.add_argument("--ignore-comments", action="store_true")
    search_cmd.add_argument("--max-files", type=positive, default=200)
    add_scope_flags(search_cmd)
    trace_cmd = commands.add_parser("web-trace", aliases=["java-trace"],
                                    help="Collect view, request and storage candidates in selected sources")
    trace_cmd.add_argument("paths", nargs="+")
    trace_cmd.add_argument("--max-files", type=positive, default=200)
    add_scope_flags(trace_cmd)
    links_cmd = commands.add_parser("web-links", help="Pair HTTP and MyBatis evidence in explicit source scopes")
    links_cmd.add_argument("paths", nargs="+")
    links_cmd.add_argument("--max-files", type=positive, default=200)
    links_cmd.add_argument("--java-constants", action="store_true",
                           help="Pair Type.CONSTANT uses with static final declarations in the selected files")
    links_cmd.add_argument("--trace-routes", action="store_true",
                           help="Trace selected Nuxt requests through caller bindings and runtime config defaults")
    links_cmd.add_argument("--status", action="append", choices=["one_candidate", "ambiguous", "unpaired"],
                           help="List only candidates with this pairing status (repeatable); the rest are counted "
                                "in coverage.candidates_filtered_out")
    links_cmd.add_argument("--family", action="append", choices=["http", "java_call", "mybatis", "java_constant"],
                           help="Collect only this kind of evidence (repeatable), so others do not use up --limit")
    links_cmd.add_argument("--compose", help="Selected source-relative Compose declaration")
    links_cmd.add_argument("--gateway", help="Selected source-relative Nginx declaration")
    links_cmd.add_argument("--environment", help="Label for the explicitly selected deployment declarations")
    add_scope_flags(links_cmd)
    unused_cmd = commands.add_parser("unused-java", help="Find private Java methods needing usage checks")
    unused_cmd.add_argument("paths", nargs="+")
    unused_cmd.add_argument("--max-files", type=positive, default=200)
    add_scope_flags(unused_cmd)
    reach_cmd = commands.add_parser("reach", help="Where a value or setting is set, defined and checked, by module")
    reach_cmd.add_argument("term", help="A value such as INACTIVE, or a setting key")
    reach_cmd.add_argument("paths", nargs="*", default=["."])
    reach_cmd.add_argument("--also", action="append", default=[], help="Another spelling of the same thing (repeatable)")
    reach_cmd.add_argument("--max-files", type=positive, default=5000)
    add_scope_flags(reach_cmd)
    risks_cmd = commands.add_parser("risks", help="List candidate failure and operations traps to read in source")
    risks_cmd.add_argument("paths", nargs="+")
    risks_cmd.add_argument("--kind", action="extend", nargs="+", choices=list(KINDS),
                           help="Only this kind of candidate (one or more, after the paths); default is every kind")
    risks_cmd.add_argument("--max-files", type=positive, default=3000)
    add_scope_flags(risks_cmd)
    code_cmd = commands.add_parser("code", help="Print many files at once as compact numbered text, one page per call")
    code_cmd.add_argument("paths", nargs="+", help="Files, folders, globs or path:start-end ranges")
    code_cmd.add_argument("--page", type=positive, default=1)
    code_cmd.add_argument("--chars", type=positive, default=26000, help="Longest page (default 26000)")
    code_cmd.add_argument("--tests", action="store_true", help="Keep test files found in folders and globs")
    code_cmd.add_argument("--comments", action="store_true", help="Keep comments, imports and boilerplate annotations")
    add_source_scope_flags(code_cmd)
    read_cmd = commands.add_parser("read", help="Return a numbered excerpt from one file")
    read_cmd.add_argument("path")
    read_cmd.add_argument("--start", type=positive, default=1)
    read_cmd.add_argument("--end", type=positive)
    verify_cmd = commands.add_parser("verify", help="Check file and line anchors against current source")
    verify_cmd.add_argument("--ignore-comments", action="store_true")
    verify_cmd.add_argument("--strict", action="store_true",
                            help="Require complete matching lines at all cited positions and exit nonzero on mismatch")
    verify_cmd.add_argument("--at", nargs=3, action="append", metavar=("PATH", "LINE", "LITERAL"))
    verify_cmd.add_argument("--anchors", type=Path,
                            help="JSON array of [path, line, literal] triples; avoids shell quoting problems")
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error("--root must be an existing directory")

    if args.action == "code":
        sys.stdout.reconfigure(encoding="utf-8")
        try:
            print(code_view(args.root.resolve(), args, read_text))
        except (OSError, ValueError) as error:
            print(f"error: {error}")
            return 1
        return 0

    result = {
        "action": args.action,
        "scope": [],
        "coverage": {"files_read": [], "bytes_read": 0, "skipped": {}},
    }
    if hasattr(args, "paths"):
        result.update(scope=args.paths, name_filters=args.name, excluded_paths=args.exclude)
    elif args.action == "read":
        result["scope"] = [args.path]
    try:
        handlers = {
            "survey": survey, "feature-inventory": feature_inventory, "search": search, "read": excerpt, "verify": verify,
            "web-trace": java_trace, "java-trace": java_trace, "web-links": web_links, "unused-java": unused_java, "risks": risks,
            "reach": lambda root, args, result: reach(root, args, result, source_files, read_text),
        }
        handlers[args.action](args.root.resolve(), args, result)
        if args.action == "reach":
            result["coverage"]["files_read"] = len(result["coverage"]["files_read"])
    except (OSError, ValueError) as error:
        result["error"] = str(error)
    sys.stdout.reconfigure(encoding="utf-8")
    print(dump_json(result))
    if "error" in result or ("entry_review" in result and not result["entry_review"]["complete"]):
        return 1
    return int(args.action == "verify" and args.strict and any(a["status"] != "matched" for a in result["anchors"]))


if __name__ == "__main__":
    raise SystemExit(main())
