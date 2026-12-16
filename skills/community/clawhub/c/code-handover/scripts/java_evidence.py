"""Extract navigation candidates from selected Java application sources."""

from bisect import bisect_right
from html.parser import HTMLParser
from pathlib import Path
import re
from xml.parsers import expat

from source_lex import CLIENT_FILES, JAVA_LEXEME, MARKUP_COMMENT, SQL_LEXEME, blank, client_views, lexical_views


PAGE_SUFFIXES = {".html", ".htm", ".xhtml", ".jsp", ".jspx", ".jspf", ".tag", ".tagx", ".ftl", ".ftlh"}
CLIENT_SUFFIXES = CLIENT_FILES | {".vue"}
SOURCE_SUFFIXES = PAGE_SUFFIXES | CLIENT_SUFFIXES | {".java", ".xml", ".sql"}

# Lexical candidates retain source spelling so the agent can verify configuration,
# overloaded methods, dynamic URLs and the concrete persistence implementation.
JAVA_TOKEN = re.compile(
    r'@(?:[\w$]+\.)*(?P<annotation>[\w$]+)|'
    r'\b(?:extends|implements)\s+(?P<base>(?:[\w$]+\.)*[\w$]+)|'
    r'\b(?P<api>jdbcTemplate|namedParameterJdbcTemplate|entityManager|'
    r'kafkaTemplate|rabbitTemplate|applicationEventPublisher)\s*\.\s*(?P<method>\w+)|'
    r'\.\s*(?P<jdbc_method>prepareStatement|prepareCall|executeUpdate|executeBatch|executeQuery)\s*\(', re.S
)
GROUPS = {
    "request": "RequestMapping GetMapping PostMapping PutMapping DeleteMapping PatchMapping WebServlet Path GET POST PUT DELETE PATCH",
    "mapping": "Mapper Select Insert Update Delete SelectProvider InsertProvider UpdateProvider DeleteProvider",
    "persistence": "Entity Table Column JoinColumn Query Modifying NamedQuery Transactional",
    "dispatch": "EventListener TransactionalEventListener KafkaListener RabbitListener JmsListener Scheduled",
    "wiring": "Qualifier Primary Profile Bean",
}
ANNOTATIONS = {name: kind for kind, names in GROUPS.items() for name in names.split()}
CLIENT_CALL = re.compile(r'(?<![\w$.])(?:fetch|axios\.(?:get|post|put|patch|delete)|\$\.(?:ajax|get|post))\s*\(')
BROWSER_STORAGE = re.compile(
    r'(?<![\w$.])(?:(?:window|globalThis)\s*\.\s*)?'
    r'(?:localStorage|sessionStorage)\s*\.\s*(?:getItem|setItem|removeItem|clear)\s*\('
)
NUXT_FETCH = re.compile(
    r'(?<![\w$.])\$fetch(?:<[^();\n]+?>)?\s*\(\s*'
    r"""(?P<quote>['"\x60])(?P<url>[^'"\x60\r\n]+)(?P=quote)\s*(?=[,)])"""
)
SQL = re.compile(r'\b(?:insert\s+into|delete\s+from|update|merge\s+into|create\s+table|alter\s+table)\s+([\w."$]+)', re.I)


class PageHints(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []

    def handle_starttag(self, tag, attrs):
        line = self.getpos()[0]
        for name, value in attrs:
            if not value:
                continue
            if ((tag in {"form", "form:form"} and name in {"action", "th:action", "method"})
                    or name in {"formaction", "th:formaction", "hx-post", "hx-get", "hx-put", "hx-delete"}
                    or (tag == "script" and name == "src")):
                self.rows.append((line, "view", f"{tag} {name}={value}"))


def xml_hints(body):
    parser = expat.ParserCreate()
    rows = []
    mapper = ""
    stack = []
    descriptor_values = {"servlet-name", "servlet-class", "filter-name", "filter-class", "url-pattern"}
    value_parts = []
    value_line = 0

    def start(name, attrs):
        nonlocal mapper, value_line
        local = name.rsplit(":", 1)[-1]
        parent = stack[-1] if stack else ""
        stack.append(local)
        if len(stack) == 1 and local == "mapper":
            mapper = attrs.get("namespace", "")
        if parent == "mapper" and mapper and local in {"select", "insert", "update", "delete", "resultMap", "sql"}:
            rows.append((parser.CurrentLineNumber, "mapper_xml", f"{mapper}.{attrs.get('id', '')} ({local})"))
        elif local in descriptor_values:
            value_parts.clear()
            value_line = parser.CurrentLineNumber
        elif local in {"entity", "mapped-superclass", "table", "named-query", "persistence-unit"}:
            rows.append((parser.CurrentLineNumber, "orm_xml", attrs.get("class") or attrs.get("name") or local))

    def reject_entity(*_):
        raise ValueError("XML entity declarations are unsupported")

    def characters(value):
        if stack and stack[-1] in descriptor_values:
            value_parts.append(value)

    def end(_):
        local = stack.pop()
        if local in descriptor_values and stack:
            value = "".join(value_parts).strip()
            if value:
                rows.append((value_line, "web_xml", f"{stack[-1]}/{local}={value}"))

    parser.StartElementHandler = start
    parser.CharacterDataHandler = characters
    parser.EndElementHandler = end
    parser.EntityDeclHandler = reject_entity
    parser.Parse(body, True)
    return rows


def hints(path: Path, lines):
    suffix = path.suffix.lower()
    body = "\n".join(lines)
    if suffix == ".xml":
        try:
            yield from xml_hints(body)
        except expat.ExpatError as error:
            raise ValueError(f"XML line {error.lineno}: {error}") from error
    elif suffix == ".java":
        starts = [match.start() for match in re.finditer("\n", body)]
        _, structure = lexical_views(body, JAVA_LEXEME)
        for match in JAVA_TOKEN.finditer(structure):
            kind = ANNOTATIONS.get(match["annotation"])
            if match["base"] and match["base"].split(".")[-1] in {"JpaRepository", "CrudRepository", "JpaSpecificationExecutor"}:
                kind = "repository"
            if match["api"]:
                kind = "api_call"
            if match["jdbc_method"]:
                kind = "jdbc_candidate"
            if kind:
                yield bisect_right(starts, match.start()) + 1, kind, body[match.start():match.end()].strip()
    else:
        if suffix in PAGE_SUFFIXES:
            parser = PageHints()
            try:
                parser.feed(MARKUP_COMMENT.sub(lambda match: blank(match.group()), body))
                parser.close()
            except AssertionError as error:
                raise ValueError("unsupported template markup") from error
            yield from parser.rows
        if suffix == ".sql":
            source, structure = lexical_views(body, SQL_LEXEME)
            patterns = ((SQL, "sql"),)
        else:
            source, structure = client_views(body, markup=suffix in PAGE_SUFFIXES or suffix == ".vue")
            patterns = ((NUXT_FETCH, "nuxt_request"), (CLIENT_CALL, "client_request"),
                        (BROWSER_STORAGE, "browser_storage"))
        # Printed line evidence comes from the original source. Require the
        # candidate to start in code before comparing its literal arguments.
        points = []
        for pattern, kind in patterns:
            for match in pattern.finditer(source):
                if not structure[match.start()].isspace():
                    anchor = match["url"] if kind == "nuxt_request" else match.group()
                    points.append((match.start(), kind, anchor))
        for offset, kind, anchor in sorted(points):
            yield source.count("\n", 0, offset) + 1, kind, anchor
