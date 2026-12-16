"""Candidate lists for failure and operations traps a handover usually misses.

Every row is a lead to read in source, not a conclusion. The scan is lexical: it reads comment-free
text with string contents blanked, so a brace or keyword inside a string literal cannot mislead it.
"""

from bisect import bisect_right
from pathlib import Path, PurePosixPath
import re

from path_roles import is_test_path
from source_lex import JAVA_LEXEME, client_views, lexical_views


KINDS = ("swallowed_exception", "unread_setting", "destructive_endpoint", "cache_lifetime", "retired_marker")
BRACE_SUFFIXES = {".java", ".kt", ".groovy", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue"}
CODE_SUFFIXES = BRACE_SUFFIXES | {".py", ".go", ".rb", ".php", ".cs", ".scala"}
CONFIG_SUFFIXES = {".yml", ".yaml", ".properties"}
CONFIG_PREFIX = re.compile(r"^(application|bootstrap)[\w.\-]*\.(ya?ml|properties)$", re.I)
FRAMEWORK_ROOTS = {"spring", "server", "logging", "management", "springdoc", "resilience4j", "mybatis",
                   "flyway", "liquibase", "quarkus", "micronaut", "debug", "info"}
VALUE_KEY = re.compile(r"\$\{([\w.\-]+\.[\w.\-]+)[:}]")
BUILD_FILES = {"build.gradle", "build.gradle.kts", "pom.xml"}
IMPORTS_CONFIG = re.compile(r"(?i)spring[._]config[._](?:import|location|additional|name)|^\s*import:", re.M)
GENERIC_LEAVES = {"enabled", "enable", "url", "uri", "port", "host", "name", "path", "timeout", "size", "username",
                  "password", "key", "value", "type", "mode", "interval", "limit", "max", "min", "count", "id"}

CATCH = re.compile(r"\bcatch\b\s*(\([^)]*\))?\s*\{")
PROMISE_CATCH = re.compile(
    r"\.catch\(\s*(?:\([^)]*\)|\w*)\s*=>\s*(?:\{\s*\}|null|undefined|\[\]|\{\}|void 0)\s*\)")
LOG_CALL = re.compile(
    r"^(?:[\w.]*\.)?(?:log|logger|LOG|LOGGER|logging)\w*\.(?:trace|debug|info|warn|warning|error|fatal|severe|exception)\s*\("
    r"|^(?:System\.(?:err|out)\.print\w*|console\.(?:log|warn|error|info|debug)|\w+\.printStackTrace|print)\s*\(")
TRIVIAL_EXIT = re.compile(
    r"^(?:return(?:\s+(?:null|false|true|undefined|None|\[\]|\{\}|Optional\.empty\(\s*\)|"
    r"(?:Collections|List|Set|Map)\.(?:emptyList|emptySet|emptyMap|of)\(\s*\)))?|continue|break|pass|\.\.\.)$")
MAPPING = re.compile(r"@(Get|Post|Put|Patch|Delete|Request)Mapping\b(\s*\([^)]*\))?")
DESTRUCTIVE_NAME = re.compile(r"(?i)delete|remove|reject|purge|drop|truncate|wipe|withdraw|revoke")
DELETE_CALL = re.compile(r"\.\s*(?:delete|remove|purge|truncate)\w*\s*\(|\bdeleteAll\w*\s*\(")
HTTP_DELETE_ROUTE = re.compile(
    r"""(?:\b(?:app|router|\w+Router)\.delete\(|@\w+\.delete\()\s*['"`]([^'"`]+)""")
CACHE_WORDS = re.compile(
    r"(?i)expireAfter(?:Write|Access)|refreshAfterWrite|(?<![a-z0-9])ttl(?![a-z0-9])|time-to-live|timeToLive|\bsetEx\b|\.expire\(|@Cacheable|@CacheEvict")
RETIRED_WORDS = re.compile(
    r"@Deprecated\b|(?i:\bdeprecated\b|\bno longer\b|\bobsolete\b|\bretired\b)|수집\s*중단|중단됨|중단했|더 이상|폐기|미사용|제거 예정")


def line_starts(text):
    starts = [0]
    starts.extend(match.end() for match in re.finditer(r"\n", text))
    return starts


def match_close(text, open_index, opener, closer):
    depth = 0
    for index in range(open_index, len(text)):
        char = text[index]
        if char == opener:
            depth += 1
        elif char == closer:
            depth -= 1
            if depth == 0:
                return index
    return -1


def views(path, lines):
    body = "\n".join(lines)
    suffix = path.suffix.lower()
    if suffix == ".vue" or suffix in {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}:
        return client_views(body, markup=suffix == ".vue")
    return lexical_views(body, JAVA_LEXEME)


def statements(structure_body):
    return [part.strip() for part in structure_body.split(";") if part.strip()]


def swallowed_in_braces(path, lines):
    source, structure = views(path, lines)
    starts = line_starts(structure)
    for match in CATCH.finditer(structure):
        open_at = match.end() - 1
        close_at = match_close(structure, open_at, "{", "}")
        if close_at < 0:
            continue
        body = structure[open_at + 1:close_at]
        if re.search(r"\bthrow\b", body):
            continue
        parts = statements(body)
        logged = [part for part in parts if LOG_CALL.match(part)]
        rest = [part for part in parts if not LOG_CALL.match(part)]
        if rest and not all(TRIVIAL_EXIT.match(part) for part in rest):
            continue
        how = ("logs only" if logged and not rest else "empty" if not parts
               else "returns a default" if not logged else "logs, then returns a default")
        number = bisect_right(starts, match.start())
        caught = source[match.start(1):match.end(1)].strip("() ") if match.group(1) else ""
        yield number, {"detail": how, "exception": caught[:80]}
    for match in PROMISE_CATCH.finditer(structure):
        yield bisect_right(starts, match.start()), {"detail": "promise rejection ignored", "exception": ""}


def swallowed_in_python(lines):
    for index, line in enumerate(lines):
        match = re.match(r"^(\s*)except\b([^:]*):\s*(.*)$", line)
        if not match:
            continue
        indent = len(match[1])
        body, depth = [], 0
        if match[3] and not match[3].startswith("#"):
            body.append(match[3].strip())
        for follow in lines[index + 1:]:
            stripped = follow.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if len(follow) - len(follow.lstrip()) <= indent and depth <= 0:
                break
            if depth > 0:
                depth += follow.count("(") - follow.count(")")
                continue
            body.append(stripped)
            depth = stripped.count("(") - stripped.count(")")
        if any(re.match(r"^raise\b", part) for part in body):
            continue
        logged = [part for part in body if LOG_CALL.match(part)]
        rest = [part for part in body if not LOG_CALL.match(part)]
        if rest and not all(TRIVIAL_EXIT.match(part) for part in rest):
            continue
        how = "logs only" if logged and not rest else "empty" if not body else "returns a default"
        yield index + 1, {"detail": how, "exception": match[2].strip()[:80]}


def method_signature(structure, start):
    """Name and parenthesis of the declaration after annotations that begin at ``start``."""
    position = start
    while True:
        rest = structure[position:]
        stripped = rest.lstrip()
        position += len(rest) - len(stripped)
        annotation = re.match(r"@[\w.]+", stripped)
        if not annotation:
            break
        position += annotation.end()
        if structure[position:position + 1] == "(":
            end = match_close(structure, position, "(", ")")
            if end < 0:
                return None
            position = end + 1
    paren = structure.find("(", position)
    if paren < 0:
        return None
    signature = structure[position:paren]
    name = re.search(r"(\w+)\s*$", signature)
    if not name or re.search(r"\b(?:class|interface|object|enum|record)\b", signature):
        return None
    return name[1], paren


def destructive_in_braces(path, lines):
    source, structure = views(path, lines)
    starts = line_starts(structure)
    for match in MAPPING.finditer(structure):
        annotation = source[match.start():match.end()]
        verb = "DELETE" if match[1] == "Delete" or "RequestMethod.DELETE" in annotation else match[1].upper()
        found = method_signature(structure, match.end())
        if not found:
            continue
        name, paren = found
        close_paren = match_close(structure, paren, "(", ")")
        if close_paren < 0:
            continue
        brace_at = structure.find("{", close_paren)
        semicolon = structure.find(";", close_paren)
        body = ""
        if brace_at >= 0 and (semicolon < 0 or brace_at < semicolon):
            end = match_close(structure, brace_at, "{", "}")
            body = structure[brace_at:end if end > 0 else len(structure)]
        reasons = []
        if verb == "DELETE":
            reasons.append("DELETE mapping")
        if DESTRUCTIVE_NAME.search(name):
            reasons.append(f"handler name {name}")
        if DELETE_CALL.search(body):
            reasons.append("body calls a delete method")
        if not reasons:
            continue
        route = re.search(r"[\"']([^\"']*)[\"']", annotation)
        yield bisect_right(starts, match.start()), {
            "detail": "; ".join(reasons), "method": name, "verb": verb, "route": route[1] if route else ""}
    for match in HTTP_DELETE_ROUTE.finditer(source):
        yield bisect_right(starts, match.start()), {"detail": "DELETE route", "method": "", "verb": "DELETE", "route": match[1]}


def destructive_in_python(lines):
    for index, line in enumerate(lines, 1):
        match = HTTP_DELETE_ROUTE.search(line)
        if match:
            yield index, {"detail": "DELETE route", "method": "", "verb": "DELETE", "route": match[1]}


def pattern_lines(lines, pattern):
    for index, line in enumerate(lines, 1):
        if pattern.search(line):
            yield index, {}


def comment_free_lines(path, lines):
    suffix = path.suffix.lower()
    if suffix in BRACE_SUFFIXES:
        return views(path, lines)[0].split("\n")
    return [re.sub(r"\s#.*$", "", line) if suffix == ".py" else line for line in lines]


def yaml_keys(lines):
    stack = []
    for number, line in enumerate(lines, 1):
        if line.startswith("---"):
            stack = []
            continue
        match = re.match(r"^(\s*)([A-Za-z0-9_.\-\"']+):\s*(.*?)\s*$", line)
        if not match or line.lstrip().startswith(("#", "-")):
            continue
        indent = len(match[1])
        while stack and stack[-1][0] >= indent:
            stack.pop()
        key = match[2].strip("\"'")
        value = re.sub(r"\s+#.*$", "", match[3])
        stack.append((indent, key))
        if value and value[0] not in "|>&*":
            yield number, ".".join(part for _, part in stack), value


def property_keys(lines):
    for number, line in enumerate(lines, 1):
        match = re.match(r"^\s*([\w.\-\[\]]+)\s*[=:]\s*(.*?)\s*$", line)
        if match and not line.lstrip().startswith(("#", "!")) and match[2]:
            yield number, match[1], match[2]


def normalize(text):
    return re.sub(r"[-_.]", "", text).casefold()


def bound_settings(code):
    """The full keys Spring code names in ``${...}``, by their spelling-independent form."""
    return {normalize_key(key): key for key in VALUE_KEY.findall(code)}


def normalize_key(key):
    return ".".join(normalize(part) for part in re.sub(r"\[\d*\]", "", key).split("."))


def misplaced(key, keys):
    """The key the code reads when the same setting is written under a prefix that nothing reads by name."""
    name = normalize_key(key)
    if name in keys:
        return None
    tail = name.split(".")[-2:]
    return next((full for other, full in sorted(keys.items())
                 if other.count(".") >= len(tail) and other.split(".")[-2:] == tail), None)


def shadowed_configs(configs):
    """Config files that a module depending on them hides by having one of the same name.

    Spring Boot reads one ``classpath:/application.yml``, and a runnable module's own file comes first.
    """
    by_name = {}
    for path, _ in configs:
        match = re.fullmatch(r"(?:(.*)/)?src/main/resources/([^/]+)", path.as_posix())
        if match:
            by_name.setdefault(match[2], []).append((match[1] or ".", path))
    return {name: found for name, found in by_name.items() if len(found) > 1}


def unread_settings(configs, corpus, placeholder_text, bound):
    seen = {}
    for path, lines in configs:
        pairs = property_keys(lines) if path.suffix.lower() == ".properties" else yaml_keys(lines)
        for number, key, value in pairs:
            if key.split(".")[0].split("[")[0].casefold() in FRAMEWORK_ROOTS:
                continue
            segments = [part for part in re.split(r"[.\[\]]+", key) if part]
            other = misplaced(key, bound)
            if other and "${" + key not in placeholder_text:
                seen.setdefault(key, {"path": path, "line": number, "value": value[:60], "files": set(),
                                      "detail": f"code reads {other} instead; check whether anything reads this key"})["files"].add(path.as_posix())
                continue
            leaf, parent = normalize(segments[-1]), normalize(segments[-2]) if len(segments) > 1 else ""
            if leaf in corpus and (leaf not in GENERIC_LEAVES or not parent or parent in corpus):
                continue
            if "${" + key in placeholder_text:
                continue
            seen.setdefault(key, {"path": path, "line": number, "value": value[:60], "files": set()})["files"].add(path.as_posix())
    return seen


def depends_on(root, module, library, read_text, coverage):
    """Whether a module's build file names the library module. Both are folders below the source root."""
    name = PurePosixPath(library).name
    for build in sorted(BUILD_FILES):
        path = PurePosixPath(module) / build
        if not (root / path).is_file():
            continue
        lines = read_text(root, Path(path), coverage) or []
        pattern = rf"project\(\s*(?:path\s*[:=]\s*)?['\"]:(?:[\w.\-]+:)*{re.escape(name)}['\"]" \
            rf"|<artifactId>\s*{re.escape(name)}\s*</artifactId>"
        if any(re.search(pattern, line) for line in lines):
            return True
    return False


def collect_risks(root, args, result, source_files, read_text, evidence):
    wanted = args.kind or list(KINDS)
    coverage = result["coverage"]
    rows = result["risks"] = []
    found = {kind: 0 for kind in wanted}
    listed = {kind: 0 for kind in wanted}

    def add(kind, path, number, lines, **extra):
        found[kind] += 1
        if listed[kind] < args.limit:
            listed[kind] += 1
            rows.append({"kind": kind, **evidence(path, number, lines[number - 1] if number <= len(lines) else ""), **extra})

    configs, code_text, spring_text, placeholder_parts = [], [], [], []
    code_files = 0
    for index, path in enumerate(source_files(root, args)):
        if index == args.max_files:
            coverage["stopped_at"] = "file limit"
            break
        suffix = path.suffix.lower()
        if suffix not in CODE_SUFFIXES | CONFIG_SUFFIXES:
            continue
        lines = read_text(root, path, coverage)
        if lines is None:
            continue
        if suffix in CONFIG_SUFFIXES:
            if CONFIG_PREFIX.match(path.name):
                configs.append((path, lines))
            placeholder_parts.append("\n".join(lines))
            if {"cache_lifetime"} & set(wanted):
                for number, _ in pattern_lines(lines, CACHE_WORDS):
                    add("cache_lifetime", path, number, lines)
            continue
        if is_test_path(path):
            continue
        code_files += 1
        if "unread_setting" in wanted:
            code_text.append("\n".join(lines))
            if suffix in {".java", ".kt", ".groovy"}:
                spring_text.append(code_text[-1])
        try:
            if "swallowed_exception" in wanted:
                found_rows = swallowed_in_python(lines) if suffix == ".py" else swallowed_in_braces(path, lines) \
                    if suffix in BRACE_SUFFIXES else ()
                for number, extra in found_rows:
                    add("swallowed_exception", path, number, lines, **extra)
            if "destructive_endpoint" in wanted:
                found_rows = destructive_in_python(lines) if suffix == ".py" else destructive_in_braces(path, lines) \
                    if suffix in BRACE_SUFFIXES else ()
                for number, extra in found_rows:
                    add("destructive_endpoint", path, number, lines, **extra)
            clean = comment_free_lines(path, lines)
            if "cache_lifetime" in wanted:
                for number, _ in pattern_lines(clean, CACHE_WORDS):
                    add("cache_lifetime", path, number, lines)
            if "retired_marker" in wanted:
                for number, line in enumerate(lines, 1):
                    mark = RETIRED_WORDS.search(line)
                    # A word in a comment, or @Deprecated; the same word in a log message or string is only text.
                    if mark and (mark[0] == "@Deprecated" or not RETIRED_WORDS.search(clean[number - 1])):
                        add("retired_marker", path, number, lines)
        except ValueError as error:
            coverage["skipped"][path.as_posix()] = str(error)
    if "unread_setting" in wanted:
        if not code_files:
            raise ValueError("unread_setting needs the code that would read the settings among the selected paths.")
        corpus, bound = normalize("\n".join(code_text)), bound_settings("\n".join(spring_text))
        placeholder_text = "\n".join(placeholder_parts)
        for key, info in unread_settings(configs, corpus, placeholder_text, bound).items():
            found["unread_setting"] += 1
            if listed["unread_setting"] < args.limit:
                listed["unread_setting"] += 1
                rows.append({"kind": "unread_setting", "path": info["path"].as_posix(), "line": info["line"],
                             "text": f"{key}: {info['value']}", "line_truncated": False, "key": key,
                             "detail": info.get("detail", "no code in the selected paths mentions this key")})
        if not IMPORTS_CONFIG.search(placeholder_text):
            for name, files in shadowed_configs(configs).items():
                for module, path in files:
                    users = sorted(other for other, _ in files if other != module
                                   and depends_on(root, other, module, read_text, coverage))
                    if not users:
                        continue
                    found["unread_setting"] += 1
                    # One row stands for every key in the file, so it comes first and no limit cuts it off.
                    listed["unread_setting"] += 1
                    rows.insert(0, {"kind": "unread_setting", "path": path.as_posix(), "line": 1,
                                 "text": f"{name} (the whole file is ignored)",
                                 "line_truncated": False, "key": "",
                                 "detail": f"whole file: {', '.join(users)} depend on this module and have their own "
                                           f"{name}, which Spring Boot reads instead"})
    result["summary"] = {kind: {"found": found[kind], "listed": listed[kind]} for kind in wanted}
    result["code_files_scanned"] = code_files
    result["note"] = ("Candidates only: read each one. A logged-only catch can be deliberate, a setting can be read by a "
                      "module outside the selected paths, and a delete can be a soft delete.")
