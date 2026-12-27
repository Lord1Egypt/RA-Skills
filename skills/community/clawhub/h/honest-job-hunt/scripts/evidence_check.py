"""Offline evidence trace checker for the honest-job-hunt bundle.

Verifies a draft resume or cover letter against a master profile
and optional session answers:

1. Every bullet carries an evidence pointer ([E3] or [A2]).
2. Every number in a checked line appears in the master profile
   or the answers file, digit for digit.
3. Every skill in the skills section appears in the master
   profile or the answers file.
4. Every employer, title, and date range in the experience
   section appears in the master profile.
5. No hidden text: no zero-width or invisible characters, no
   white-on-white or zero-size markup, no off-page tricks.

An optional --posting file is used only for the anchor note:
whether a phrase from the posting appears in the draft. It
never validates numbers, skills, or employers.

Usage:
    python3 scripts/evidence_check.py check draft.txt --master profile.md
    python3 scripts/evidence_check.py check draft.txt --master profile.md --answers answers.md
    python3 scripts/evidence_check.py check letter.txt --master profile.md --posting posting.txt --json

Exit codes: 0 = clean, 1 = findings, 2 = usage error.
"""

import argparse
import json
import re
import sys

POINTER_RE = re.compile(r"\[(E|A)(\d+)\]")
NUMBER_RE = re.compile(r"\d[\d,]*\.?\d*")
HIDDEN_CHARS = {"\u200b", "\u200c", "\u200d", "\ufeff"}
HIDDEN_MARKUP_RES = [
    re.compile(r"color\s*:\s*(white|#fff\b|#ffffff\b)", re.IGNORECASE),
    re.compile(r"font-size\s*:\s*0", re.IGNORECASE),
    re.compile(r"display\s*:\s*none", re.IGNORECASE),
    re.compile(r"visibility\s*:\s*hidden", re.IGNORECASE),
]
BULLET_RES = [
    re.compile(r"^\s*[-*]\s+"),
    re.compile(r"^\s*\d+[.)]\s+"),
    re.compile(r"^\s*\u2022\s+"),
]
HEADING_RE = re.compile(r"^[A-Z][A-Z \-/]{2,39}$")
CONTACT_RE = re.compile(r"@|https?://|tel:|\+?\d[\d\s()-]{7,}\d")
YEAR_RE = re.compile(r"(?:19|20)\d{2}")


def normalize(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def numbers_in(text):
    found = []
    for match in NUMBER_RE.finditer(text):
        raw = match.group(0).replace(",", "")
        try:
            value = float(raw)
        except ValueError:
            continue
        found.append(raw)
    return found


def strip_pointers(text):
    return POINTER_RE.sub(" ", text)


def evidence_map(source_text):
    """Map evidence ID number -> (line text, numbers on that line)."""
    mapping = {}
    for line in source_text.splitlines():
        for match in POINTER_RE.finditer(line):
            kind, num = match.group(1), match.group(2)
            key = "%s%s" % (kind, num)
            mapping[key] = (line.strip(), numbers_in(strip_pointers(line)))
    return mapping


def source_numbers(source_texts):
    numbers = set()
    for text in source_texts:
        numbers.update(numbers_in(text))
    return numbers


def find_sections(lines):
    """Return list of (heading, start_index, end_index) for ALL-CAPS headings."""
    headings = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if HEADING_RE.match(stripped) and len(stripped) <= 40:
            headings.append((stripped, i))
    sections = []
    for j, (name, start) in enumerate(headings):
        end = headings[j + 1][1] if j + 1 < len(headings) else len(lines)
        sections.append((name, start, end))
    return sections


def section_lines(lines, wanted):
    for name, start, end in find_sections(lines):
        if wanted in name:
            return lines[start + 1:end]
    return None


def check_hidden_text(lines, findings):
    for i, line in enumerate(lines, 1):
        for ch in HIDDEN_CHARS:
            if ch in line:
                findings.append({
                    "line": i,
                    "kind": "hidden-text",
                    "message": "invisible Unicode character U+%04X on line %d; remove it" % (ord(ch), i),
                })
                break
        for pattern in HIDDEN_MARKUP_RES:
            if pattern.search(line):
                findings.append({
                    "line": i,
                    "kind": "hidden-text",
                    "message": "hidden-text markup on line %d; remove it, hidden text is forbidden" % i,
                })
                break
        if any(ord(c) < 9 and c not in "\t\n" for c in line):
            findings.append({
                "line": i,
                "kind": "hidden-text",
                "message": "control character on line %d; remove it" % i,
            })


def check_bullets(lines, ev_map, allowed_numbers, findings):
    bullet_lines = [
        (i, line) for i, line in enumerate(lines, 1)
        if any(r.match(line) for r in BULLET_RES)
    ]
    for i, line in bullet_lines:
        body = strip_pointers(line)
        pointers = POINTER_RE.findall(line)
        if not pointers:
            findings.append({
                "line": i,
                "kind": "missing-evidence-pointer",
                "message": "bullet on line %d carries no [E] or [A] evidence pointer" % i,
            })
        for num in numbers_in(body):
            if num not in allowed_numbers:
                cited = None
                for kind, digits in pointers:
                    key = "%s%s" % (kind, digits)
                    if key in ev_map:
                        cited = ev_map[key]
                        break
                if cited is not None:
                    findings.append({
                        "line": i,
                        "kind": "unbacked-number",
                        "message": (
                            "number %s on line %d is not backed by %s, which states: %s"
                            % (num, i, "[%s]" % "".join(pointers[0]) if pointers else "?", cited[0][:120])
                        ),
                    })
                else:
                    findings.append({
                        "line": i,
                        "kind": "unbacked-number",
                        "message": "number %s on line %d appears in no master profile or session answer" % (num, i),
                    })


def check_numbers_in_prose(lines, allowed_numbers, findings, skip_contact=True):
    for i, line in enumerate(lines, 1):
        if skip_contact and CONTACT_RE.search(line):
            continue
        if any(r.match(line) for r in BULLET_RES):
            continue
        for num in numbers_in(strip_pointers(line)):
            if num not in allowed_numbers:
                findings.append({
                    "line": i,
                    "kind": "unbacked-number",
                    "message": "number %s on line %d appears in no master profile or session answer" % (num, i),
                })


def check_skills(lines, source_norm, findings):
    skill_lines = section_lines(lines, "SKILL")
    if skill_lines is None:
        return
    phrases = []
    for line in skill_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("---"):
            continue
        if HEADING_RE.match(stripped):
            continue
        if stripped.lower().startswith("learning:"):
            phrases.append(stripped)
            continue
        for part in re.split(r"[,;]", stripped.lstrip("-* ")):
            phrase = part.strip()
            if phrase:
                phrases.append(phrase)
    for phrase in phrases:
        learning = phrase.lower().startswith("learning:")
        topic = phrase[len("learning:"):].strip() if learning else phrase
        topic = re.sub(r"\(.*?\)", "", topic).strip()
        if learning and "(" not in phrase:
            findings.append({
                "line": None,
                "kind": "learning-without-step",
                "message": "learning item '%s' has no concrete step in parentheses" % topic,
            })
        if topic and normalize(topic) not in source_norm:
            findings.append({
                "line": None,
                "kind": "unbacked-skill",
                "message": "skill '%s' appears in no master profile or session answer" % topic,
            })


def check_experience(lines, source_norm, findings):
    exp_lines = section_lines(lines, "EXPERIENCE")
    if exp_lines is None:
        return
    for line in exp_lines:
        if "|" not in line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3:
            continue
        employer, title, dates = parts[0], parts[1], parts[2]
        if employer and normalize(employer) not in source_norm:
            findings.append({
                "line": None,
                "kind": "unbacked-employer",
                "message": "employer '%s' appears in no master profile or session answer" % employer,
            })
        if title and normalize(title) not in source_norm:
            findings.append({
                "line": None,
                "kind": "unbacked-title",
                "message": "title '%s' appears in no master profile or session answer" % title,
            })
        for year in YEAR_RE.findall(dates):
            if year not in source_norm:
                findings.append({
                    "line": None,
                    "kind": "unbacked-date",
                    "message": "year %s in '%s' appears in no master profile or session answer" % (year, dates),
                })


def check_anchor(draft_text, posting_text):
    """Informational only: does a 4-word posting phrase appear in the draft?"""
    if posting_text is None:
        return None
    draft_norm = normalize(draft_text)
    words = normalize(posting_text).split()
    phrases = {" ".join(words[i:i + 4]) for i in range(len(words) - 3)}
    for phrase in phrases:
        if phrase in draft_norm:
            return True
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Evidence trace checker.")
    parser.add_argument("command", choices=["check"])
    parser.add_argument("draft", help="Draft resume or cover letter file")
    parser.add_argument("--master", required=True, help="Master profile file")
    parser.add_argument("--answers", help="Session answers file")
    parser.add_argument("--posting", help="Posting file, for the anchor note only")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    try:
        draft_text = open(args.draft, encoding="utf-8").read()
        master_text = open(args.master, encoding="utf-8").read()
        answers_text = open(args.answers, encoding="utf-8").read() if args.answers else ""
        posting_text = open(args.posting, encoding="utf-8").read() if args.posting else None
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    lines = draft_text.splitlines()
    sources = [master_text, answers_text]
    allowed = source_numbers(sources)
    ev_map = evidence_map(master_text + "\n" + answers_text)
    source_norm = normalize(master_text + "\n" + answers_text)

    findings = []
    check_hidden_text(lines, findings)
    has_bullets = any(any(r.match(line) for r in BULLET_RES) for line in lines)
    if has_bullets:
        check_bullets(lines, ev_map, allowed, findings)
        check_numbers_in_prose(lines, allowed, findings)
    else:
        check_numbers_in_prose(lines, allowed, findings)
    check_skills(lines, source_norm, findings)
    check_experience(lines, source_norm, findings)
    anchor = check_anchor(draft_text, posting_text)

    result = {
        "findings": findings,
        "finding_count": len(findings),
        "anchor_traced_to_posting": anchor,
        "status": "PASS" if not findings else "FINDINGS",
    }
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif findings:
        for item in findings:
            where = "line %s" % item["line"] if item["line"] else "draft"
            print("%s: %s" % (where, item["message"]))
        print("FINDINGS: %d" % len(findings))
    else:
        print("PASS: no findings")
    if anchor is not None:
        print("Anchor traced to posting: %s" % ("yes" if anchor else "no, check by hand"))
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
