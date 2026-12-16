"""Route registrations written as decorators or router calls: Flask, FastAPI, Django, NestJS and Go.

Only registrations are listed, as ``METHOD /path``. Following the call into a handler stays a source read.
"""

import re

PYTHON_ROUTE = re.compile(
    r"^\s*@[\w.]+\.(?P<verb>get|post|put|delete|patch|head|options|route|api_route)\(\s*"
    r"""[rbuf]*(?P<quote>["'])(?P<path>/[^"']*)(?P=quote)(?P<rest>[^\n]*)""")
PYTHON_METHODS = re.compile(r"methods\s*=\s*[\[(]([^\])]*)[\])]")
DJANGO_ROUTE = re.compile(r"""\b(?:path|re_path)\(\s*r?(?P<quote>["'])(?P<path>[^"']*)(?P=quote)\s*,""")
NEST_CONTROLLER = re.compile(r"""^\s*@Controller\(\s*(?:(?P<quote>["'`])(?P<path>[^"'`]*)(?P=quote))?\s*\)""")
NEST_ROUTE = re.compile(
    r"""^\s*@(?P<verb>Get|Post|Put|Delete|Patch|Head|Options)\(\s*(?:(?P<quote>["'`])(?P<path>[^"'`]*)(?P=quote))?\s*\)""")
GO_VERB = re.compile(r"""\.(?P<verb>GET|POST|PUT|DELETE|PATCH)\(\s*"(?P<path>/[^"]*)"\s*,""")
GO_HANDLE = re.compile(r"""\bHandle(?:Func)?\(\s*"(?P<path>(?:[A-Z]+\s+)?/[^"]*)"\s*,""")


def join(*parts):
    path = "/" + "/".join(part.strip("/") for part in parts if part and part.strip("/"))
    return path


def registrations(path, lines):
    """Yield ``(line number, "METHOD /path")`` for each registration found in a source file."""
    suffix, stem = path.suffix.lower(), path.stem.lower()
    prefix = ""
    for number, line in enumerate(lines, 1):
        if suffix == ".py":
            if match := PYTHON_ROUTE.match(line):
                verb = match["verb"]
                if verb in {"route", "api_route"}:
                    methods = PYTHON_METHODS.search(match["rest"])
                    found = re.findall(r"[A-Za-z]+", methods[1]) if methods else ["GET"]
                    for method in found:
                        yield number, f"{method.upper()} {match['path']}"
                else:
                    yield number, f"{verb.upper()} {match['path']}"
            elif stem.startswith("urls") and (match := DJANGO_ROUTE.search(line)) and not line.lstrip().startswith("#"):
                yield number, f"ANY {join(match['path'])}" if match["path"] else "ANY /"
        elif suffix in {".ts", ".js", ".mjs", ".cjs"}:
            if match := NEST_CONTROLLER.match(line):
                prefix = match["path"] or ""
            elif match := NEST_ROUTE.match(line):
                yield number, f"{match['verb'].upper()} {join(prefix, match['path'])}"
        elif suffix == ".go" and not line.lstrip().startswith("//"):
            if match := GO_VERB.search(line):
                yield number, f"{match['verb']} {match['path']}"
            elif match := GO_HANDLE.search(line):
                target = match["path"]
                yield number, target if " " in target else f"ANY {target}"
