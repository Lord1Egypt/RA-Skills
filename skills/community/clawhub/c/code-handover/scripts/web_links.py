"""Join scoped navigation candidates by HTTP method/path or MyBatis statement key."""

from collections import defaultdict
from html.parser import HTMLParser
import re
from xml.parsers.expat import ExpatError

from java_evidence import CLIENT_SUFFIXES, PAGE_SUFFIXES, xml_hints
from nuxt_requests import NUXT_CONFIG, requests as nuxt_requests
from source_lex import JAVA_LEXEME, MARKUP_COMMENT, blank, client_views, lexical_views
from spring_routes import spring_routes
from route_traces import Script, trace_routes


# Accept literals and simple path parameters. Computed URLs need a source read.
URL = r"""(?P<quote>['"\x60])(?P<url>/[^'"\x60\s]*)(?P=quote)"""
CLIENT = re.compile(r"\baxios\.(?P<verb>get|post|put|patch|delete)\s*\(\s*" + URL + r"\s*(?=[,)])")
FETCH = re.compile(r"(?<![\w$.])fetch\s*\(\s*" + URL + r"\s*(?P<options>\)|,\s*\{\s*method\s*:\s*['\"](?P<method>GET|POST|PUT|PATCH|DELETE)['\"])", re.I)
EXPRESS = re.compile(r"\b(?:app|router)\.(get|post|put|patch|delete)\s*\(\s*['\"](/[^'\"]*)['\"]\s*,")
TYPE_OR_BRACE = re.compile(r"\b(?:class|interface|record|enum)\s+(\w+)|[{}]")
PACKAGE = re.compile(r'\bpackage\s+([\w.]+)\s*;')
METHOD = re.compile(r'\b(\w+)\s*\([^;{}]*\)\s*(?:throws\s+[\w.,\s]+)?;')
PARAM = re.compile(r'^(?:\$\{[\w.]+\}|\{\w+\}|:\w+)$')


def route_key(method, url):
    if not url.startswith("/") or url.startswith("//"):
        return None
    segments = url.partition("?")[0].split("/")
    path = []
    for segment in segments:
        if PARAM.fullmatch(segment):
            path.append("{}")
        elif re.fullmatch(r"[\w.~-]*", segment):
            path.append(segment)
        else:
            return None
    return method.upper() + " " + "/".join(path)


class Forms(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "form" and values.get("action") and "th:action" not in values:
            method = values.get("method") or "GET"
            self.forms.append((self.getpos()[0], "request", route_key(method, values["action"])))


FIELD = re.compile(r'^\s*(?:private|protected|public)\s+(?:final\s+)?([\w.]+)\s+(\w+)\s*;', re.M)
IMPLEMENTATION = re.compile(r'\bimplements\s+([\w.]+)\s*\{')
SIGNATURE = re.compile(r'^\s*(?:(?:public|protected|private|final|static|abstract)\s+)*'
                       r'[\w.<>,?\[\]]+\s+(\w+)\s*\([^;{}]*?\)\s*(?:throws\s+[\w.,\s]+)?[;{]', re.M)


CONSTANT_MEMBER = re.compile(
    r"\b(?:static\s+final|final\s+static)\s+[\w.]+(?:\s*<[^;{}=]+>)?(?:\s*\[\])*\s+"
    r"(?P<field>[A-Z][A-Z0-9_]*)\s*=|[{}]"
)
CONSTANT_USE = re.compile(r"(?<![\w$.])([A-Z][\w$]*)\s*\.\s*([A-Z][A-Z0-9_]*)\b(?!\s*\()")


def java_constants(structure, declaration, owner, imports):
    depth = 0
    for match in CONSTANT_MEMBER.finditer(structure, declaration.end()):
        token = match.group()
        if token == "{":
            depth += 1
        elif token == "}":
            depth -= 1
        elif depth == 1:
            line = structure.count("\n", 0, match.start("field")) + 1
            yield line, "constant_declaration", owner + "." + match["field"]
    for match in CONSTANT_USE.finditer(structure, declaration.end()):
        target = owner if match[1] == declaration[1] else imports.get(match[1])
        if target:
            line = structure.count("\n", 0, match.start(2)) + 1
            yield line, "constant_use", target + "." + match[2]


def java_calls(structure, declaration, package, include_constants=False):
    # Only simple fields and single-interface implementations; DI and overload
    # selection require the caller to inspect source and runtime configuration.
    imports = {name.rsplit(".", 1)[-1]: name for name in
               re.findall(r'\bimport\s+([\w.]+)\s*;', structure)}
    if include_constants:
        yield from java_constants(structure, declaration, package + "." + declaration[1], imports)

    def qualified(name):
        return name if "." in name else imports.get(name, package + "." + name)

    receiver_types = {field: qualified(type_name) for type_name, field in FIELD.findall(structure)}
    for match in re.finditer(r'\b(\w+)\s*\.\s*(\w+)\s*\(', structure):
        receiver = receiver_types.get(match[1])
        if receiver:
            yield structure.count("\n", 0, match.start()) + 1, "typed_call", receiver + "." + match[2]

    tail = structure[declaration.end():].partition("{")[0].strip()
    implementation = IMPLEMENTATION.fullmatch(tail + " {")
    for match in SIGNATURE.finditer(structure, declaration.end()):
        if match[1] in {"if", "for", "while", "switch", "catch"}:
            continue
        line = structure.count("\n", 0, match.start(1)) + 1
        yield line, "java_method", package + "." + declaration[1] + "." + match[1]
        if implementation:
            yield line, "implementation_candidate", qualified(implementation[1]) + "." + match[1]


def top_level_types(structure):
    depth = 0
    for match in TYPE_OR_BRACE.finditer(structure):
        token = match.group()
        if token == "{":
            depth += 1
        elif token == "}":
            depth -= 1
        elif depth == 0:
            yield match


def facts(path, lines, *, include_constants=False):
    suffix = path.suffix.lower()
    body = "\n".join(lines)
    if suffix == ".xml":
        for line, kind, label in xml_hints(body):
            if kind == "mapper_xml" and label.endswith((" (select)", " (update)", " (delete)", " (insert)")):
                yield line, "statement", label.rsplit(" ", 1)[0]
    elif suffix == ".java":
        source, structure = lexical_views(body, JAVA_LEXEME)
        declarations = list(top_level_types(structure))
        if len(declarations) != 1:
            return
        declaration = declarations[0]
        package = PACKAGE.search(structure, 0, declaration.start())
        if package:
            yield from java_calls(structure, declaration, package.group(1), include_constants)
        if package and declaration.group().split()[0] == "interface":
            for match in METHOD.finditer(structure, declaration.end()):
                key = ".".join((package[1], declaration[1], match[1]))
                yield structure.count("\n", 0, match.start(1)) + 1, "interface_method", key
        for offset, method, url in spring_routes(source, structure, declaration):
            yield structure.count("\n", 0, offset) + 1, "handler", route_key(method, url)
    else:
        if suffix in PAGE_SUFFIXES:
            parser = Forms()
            parser.feed(MARKUP_COMMENT.sub(lambda match: blank(match.group()), body))
            parser.close()
            yield from parser.forms
        markup = suffix in PAGE_SUFFIXES or suffix == ".vue"
        source, structure = client_views(body, markup=markup)
        yield from nuxt_requests(body, source, structure, markup)
        if NUXT_CONFIG.fullmatch(path.name):
            for match in re.finditer(r"\bruntimeConfig\s*:\s*\{", structure):
                yield structure.count("\n", 0, match.start()) + 1, "nuxt_config_hint", "runtimeConfig"
        for pattern, role, verb, url in (
            (CLIENT, "request", "verb", "url"),
            (FETCH, "request", "method", "url"),
            (EXPRESS, "handler", 1, 2),
        ):
            for match in pattern.finditer(source):
                if not structure[match.start()].isspace():
                    line = structure.count("\n", 0, match.start()) + 1
                    yield line, role, route_key(match[verb] or "GET", match[url])


FAMILY = {"request": "http", "handler": "http", "nuxt_request": "http", "nuxt_config_hint": "http",
          "typed_call": "java_call", "java_method": "java_call", "implementation_candidate": "java_call",
          "constant_use": "java_constant", "constant_declaration": "java_constant",
          "interface_method": "mybatis", "statement": "mybatis"}


def collect_links(root, args, result, source_files, read_text):
    coverage = result["coverage"]
    groups = defaultdict(lambda: defaultdict(list))
    unresolved = []
    configs = []
    trace = getattr(args, "trace_routes", False)
    scripts = {}
    requests = defaultdict(list)
    count = 0
    families = getattr(args, "family", None)
    supported = PAGE_SUFFIXES | CLIENT_SUFFIXES | {".java", ".xml"}
    paths = (path for path in source_files(root, args) if path.suffix.lower() in supported)
    for i, path in enumerate(paths):
        if i >= args.max_files:
            coverage["stopped_at"] = "file limit"
            break
        lines = read_text(root, path, coverage)
        if lines is None:
            continue
        if trace and path.suffix.lower() in CLIENT_SUFFIXES | {".vue"}:
            scripts[path] = Script(path, lines)
        try:
            for number, role, key in facts(path, lines, include_constants=getattr(args, "java_constants", False)):
                if key is None or (families and FAMILY[role] not in families):
                    continue
                if count >= args.limit:
                    coverage["stopped_at"] = "evidence limit"
                    break
                location = {"path": path.as_posix(), "line": number}
                count += 1
                if role == "nuxt_config_hint":
                    configs.append((path.parent, location))
                    continue
                if role == "nuxt_request":
                    location.update(key)
                    if trace:
                        requests[path].append(location.copy())
                    if "reason" in location:
                        unresolved.append((path, location))
                        continue
                    role, key = "request", route_key(location["method"], location["resolved_path"])
                groups[(FAMILY[role], key)][role].append(location)
        except (ValueError, ExpatError, AssertionError) as error:
            coverage["skipped"][path.as_posix()] = str(error)
        if "stopped_at" in coverage:
            break

    if "stopped_at" in coverage:
        result["incomplete"] = (f"Stopped at the {coverage['stopped_at']}. An unpaired row does not mean the other end "
                                "is missing. Raise the limit, narrow the paths, or select a --family.")
    result["unresolved_requests"] = []
    for path, request in unresolved:
        if request["reason"] == "unresolved_base_url":
            hints = [location for directory, location in configs if directory in path.parents]
            if hints:
                request["config_hints"] = hints
        result["unresolved_requests"].append(request)

    if trace:
        app_configs = defaultdict(list)
        for path, script in scripts.items():
            if NUXT_CONFIG.fullmatch(path.name):
                app_configs[path.parent].append(script)
        traces = trace_routes(scripts, app_configs, requests, groups, args.limit + 1)
        result["route_traces"] = traces[:args.limit]
        if "stopped_at" in coverage:
            for item in result["route_traces"]:
                if item["boundary"] == "handler_mapping":
                    # No handler was found, but evidence collection ended early: the search is incomplete.
                    item["search_stopped_at"] = coverage["stopped_at"]
        if len(traces) > args.limit:
            coverage["route_traces_truncated"] = True

    links = result["candidates"] = []
    for (family, key), ends in sorted(groups.items()):
        if family == "http":
            left, right = "request", "handler"
        elif family == "mybatis":
            left, right = "interface_method", "statement"
        elif family == "java_constant":
            left, right = "constant_use", "constant_declaration"
        else:
            left = "typed_call"
            right = "implementation_candidate" if ends.get("implementation_candidate") else "java_method"
        targets = len(ends.get(right, []))
        status = "one_candidate" if targets == 1 and ends.get(left) else "unpaired"
        if targets > 1 and ends.get(left):
            status = "ambiguous"
        wanted = getattr(args, "status", None)
        if wanted and status not in wanted:
            coverage["candidates_filtered_out"] = coverage.get("candidates_filtered_out", 0) + 1
            continue
        links.append({"family": family, "key": key, "status": status, "evidence": dict(ends)})
