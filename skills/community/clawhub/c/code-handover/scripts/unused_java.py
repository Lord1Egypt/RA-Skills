"""Find private Java methods with no other identifier use in their declaring file."""

from collections import Counter
import re

from source_lex import JAVA_LEXEME, lexical_views


IDENTIFIER = r"(?:[^\W\d]|[$])[\w$]*"
IDENTIFIERS = re.compile(IDENTIFIER)
PRIVATE_METHOD = re.compile(
    r"\bprivate\s+(?:(?:static|final|synchronized|strictfp)\s+)*"
    r"(?:<[^;{}()]*>\s*)?"
    r"[\w$][\w$.\s<>,?&\[\]]*?\s+(?P<name>" + IDENTIFIER + r")\s*(?P<opening>\()"
)
BODY_START = re.compile(r"\s*(?:throws\s+[\w$.,\s]+)?\{")
ANNOTATION = re.compile(r"@(" + IDENTIFIER + r"(?:\." + IDENTIFIER + r")*)")
BARE_STRING = re.compile(r'"(' + IDENTIFIER + r')"')


def closing_parenthesis(structure, opening):
    depth = 1
    for offset in range(opening + 1, len(structure)):
        char = structure[offset]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return offset
    return None


def member_prefix(structure, start):
    # Annotation array values may contain braces inside their argument lists.
    depth = 0
    for offset in range(start - 1, -1, -1):
        char = structure[offset]
        if char == ")":
            depth += 1
        elif char == "(":
            depth -= 1
        elif depth == 0 and char in ";{}":
            return structure[offset + 1:start]
    return structure[:start]


def private_method_hints(lines):
    body = "\n".join(lines)
    _, structure = lexical_views(body, JAVA_LEXEME)
    methods = []
    for match in PRIVATE_METHOD.finditer(structure):
        closing = closing_parenthesis(structure, match.start("opening"))
        if closing is not None and BODY_START.match(structure, closing + 1):
            methods.append(match)

    occurrences = Counter(IDENTIFIERS.findall(structure))
    declarations = Counter(match["name"] for match in methods)
    string_names = set()
    for match in JAVA_LEXEME.finditer(body):
        literal = BARE_STRING.fullmatch(match.group())
        if literal:
            string_names.add(literal[1])

    for match in methods:
        symbol = match["name"]
        if occurrences[symbol] != declarations[symbol]:
            continue

        reasons = []
        annotations = ANNOTATION.findall(member_prefix(structure, match.start()))
        if annotations:
            reasons.append("annotations: " + ", ".join("@" + name for name in annotations))
        if symbol in string_names:
            reasons.append("same-name string literal in declaring file")

        yield {
            "symbol": symbol,
            "line": body.count("\n", 0, match.start("name")) + 1,
            "status": "needs_runtime_check" if reasons else "no_in_file_reference",
            "runtime_signals": reasons,
        }
