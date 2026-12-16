"""Find the limits, thresholds and fallbacks in the source that no note cites.

A successor is asked "why is this one missing" or "why 30 and not 365". The answer is a number in a condition, a
default in a setting, or a branch that shows something else when data runs out. These sit outside the main flow, so
notes miss them. The same files are chosen whatever the notes cite, so the list gets shorter as they are read.
"""

from collections import defaultdict
from pathlib import PurePosixPath
import re

from path_roles import is_test_path


CODE = {".java", ".kt", ".groovy", ".scala", ".cs", ".py", ".go", ".rb", ".php", ".js", ".ts", ".mjs"}
QUERIES = {".xml", ".sql"}
LINES_PER_FILE = 4
FILES_PER_FOLDER = 3  # at least; a project with few folders lists more from each
NEAR = 4
MINIMUM = 4
TEXT = 110

NUMBER = r"-?\d[\d_]*(?:\.\d+)?[lLdDfF]?"
# A number other than 0 and 1 that a comparison or a ratio turns on.
COMPARED = re.compile(r"(?<![-=<>])(?:[<>]=?|===?|!==?)\s*[\w.()]*\s*(?:\*\s*)?(?:\d[\d_]+|\d+\.\d+|[2-9])[lLdDfF]?\b(?!\.?\w*\()"
                      r"|\b[A-Za-z_]\w*\s*\*\s*\d+\.\d+")
NAMED = re.compile(rf"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b[^=;(]*=\s*(?:{NUMBER}|[\w.]*(?:Duration|Period|TimeUnit|timedelta)\b"
                   r"|[A-Z][A-Z0-9_]+\s*[-+*])")
LIFETIME = re.compile(r"\bDuration\.of\w+\(\s*\d|\btimedelta\(|\bTimeUnit\.\w+\.to\w+\(\s*\d|\bminus(?:Days|Hours|Weeks|Months)\(\s*\d")
DEFAULT = re.compile(r"\$\{[\w.\-]+:(?:\d[^}]*|true|false|[^}]*,[^}]*)\}|\b(?:getenv|environ\.get)\([^)]*,\s*['\"]?\d")
QUERY = re.compile(r"\bHAVING\b|\bLIMIT\s+\d|\bINTERVAL\s+\d+|\b\w+\s*[<>]=?\s*\d{2,}")
FALLBACK = re.compile(r"(?i)fall_?back|best_?effort|\bdegraded\w*")
# A stored result that counts only while its version matches the code.
VERSIONED = re.compile(r"(?i)version\w*(?:\(\))?\s*(?:==|!=)\s*\w|\bversion\(\)\.equals\(")
DECLARED = re.compile(r"^\s*(?:(?:public |private |static )*record\s|for\s*\(|while\s*\(|<[\w.-]*version>|(?:public|protected|private|abstract|final|static)\s[^=;]*\{\s*$|(?:abstract |final )*class\s|import|package|from|using|@Table|@Index|@Column|@Size|@Schema|@Parameter|@Operation)\b")
LOG = re.compile(r"\b(?:log|logger|console|logging)\.\w+\(")
# Plumbing and presentation: a reader rarely asks for these numbers.
PLUMBING = re.compile(r"(?i)retr(?:y|ies)|backoff|\w*batch_?size|chunk|buffer|page_?size|token_?length|\.length\b|"
                      r"max_length|status\w*\s*[<>=]|connect_?timeout|read_?timeout|poll|thumbnail|image|timer|theme|font|style|"
                      r"size\(\)\s*[<>=]+\s*2\b|scale|setter|subList\(|\blimit 1\b|max_execution_time|serialVersionUID")
BUSINESS = re.compile(r"(?i)(?:^|/)(?:application|domain|service|services|usecases?|schedulers?|jobs?|tasks?|policy|"
                      r"rules?|repository|repositories|queries)(?:/|$)")
PRESENTATION = re.compile(r"(?i)(?:^|/)(?:utils?|plugins?|theme|styles|assets|public|dto|config|entity|entities|models?|"
                          r"types?|constants?)(?:/|$)")


def rule_weight(suffix, line, code):
    """How likely one line is to decide what someone sees; 0 for an ordinary line."""
    if DECLARED.match(line) or LOG.search(code):
        return 0
    if suffix in QUERIES:
        return 2 * bool(QUERY.search(line))
    weight = 3 * bool(FALLBACK.search(code)) + 3 * bool(VERSIONED.search(code)) + 2 * bool(COMPARED.search(code)) \
        + 3 * bool(NAMED.search(code)) + 2 * bool(LIFETIME.search(code)) + 2 * bool(DEFAULT.search(line)) \
        + 3 * bool((line != code or not line.strip().endswith((";", "{", "}"))) and QUERY.search(line)
                   and not QUERY.search(code))
    return weight // 3 if weight and PLUMBING.search(line) else weight


def decision_files(code, limit):
    """The files most likely to hold such rules, whatever the notes say: {path: [(line, text)]}."""
    folders = defaultdict(list)
    for name, (source, structure) in code.items():
        path = PurePosixPath(name)
        suffix = path.suffix.lower()
        if suffix not in CODE | QUERIES or is_test_path(path) or re.search(r"(?i)migration|schema|/sql/", name):
            continue
        rows, seen = [], set()
        for number, (line, bare) in enumerate(zip(source, structure), 1):
            weight = rule_weight(suffix, line, bare)
            text = " ".join(line.split())
            if weight and text not in seen:
                seen.add(text)
                rows.append((weight, number, text[:TEXT]))
        # Neighbouring lines are one rule, and a file that names a fallback eight times has one fallback.
        rows.sort(key=lambda row: (-row[0], row[1]))
        kept = []
        for weight, number, text in rows:
            if all(abs(number - other) > 1 for _, other, _ in kept) or weight >= 3:
                kept.append((weight, number, text))
            if len(kept) == LINES_PER_FILE:
                break
        folder = path.parent.as_posix()
        score = sum(weight for weight, _, _ in kept)
        if score < MINIMUM:
            continue
        score += 4 * bool(BUSINESS.search(folder)) - 4 * bool(PRESENTATION.search(folder))
        folders[folder].append((score, name, sorted((number, text) for _, number, text in kept)))
    chosen, share = [], max(FILES_PER_FOLDER, -(-limit // max(len(folders), 1)))
    for found in folders.values():
        chosen += sorted(found, key=lambda item: (-item[0], item[1]))[:share]
    chosen.sort(key=lambda item: (-item[0], item[1]))
    return {name: rows for _, name, rows in chosen[:limit]}


def uncited_rules(cited, code, limit):
    rows = []
    for name, rules in decision_files(code, limit).items():
        # A file with one of its rules cited has been read; asking for the rest costs more than it finds.
        if all(abs(number - line) > NEAR for number, _ in rules for line in cited.get(name, ())):
            left = [f"{number}: {text}" for number, text in rules]
            rows.append({"path": name, "rules": left})
    return rows
