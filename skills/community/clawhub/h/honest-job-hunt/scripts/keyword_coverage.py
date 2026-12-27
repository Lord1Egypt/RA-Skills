"""Deterministic keyword coverage estimate for the honest-job-hunt bundle.

Compares a target text (a resume draft, or a master profile for the
fit gate) against a job description. Splits posting terms into
required and preferred, matches whole words only, and applies
synonyms only from a user-confirmed synonyms file.

Every figure this script prints is a labeled estimate of wording
overlap. It measures wording, not how any real hiring system
will rank a resume.

Usage:
    python3 scripts/keyword_coverage.py check resume.txt --jd posting.txt
    python3 scripts/keyword_coverage.py check --master profile.md --jd posting.txt
    python3 scripts/keyword_coverage.py check resume.txt --jd posting.txt --synonyms synonyms.md --json

Exit codes: 0 = report ready, 2 = usage error.
"""

import argparse
import json
import re
import sys
from collections import Counter

LABEL = (
    "Labeled estimate: this counts wording overlap between the "
    "resume and the posting. It measures wording, not how any "
    "real hiring system will rank the resume."
)

STOPWORDS = {
    "the", "and", "with", "for", "you", "will", "are", "have", "has",
    "our", "your", "work", "team", "experience", "years", "year",
    "ability", "strong", "excellent", "good", "great", "from", "that",
    "this", "into", "per", "via", "plus", "all", "any", "each", "more",
    "other", "some", "such", "than", "then", "them", "they", "about",
    "after", "also", "well", "when", "who", "its", "including",
    "minimum", "preferred", "required", "requirements", "responsibilities",
    "qualifications", "nice", "must", "should", "able", "etc", "using",
    "use", "used", "one", "two", "etc.",
}

REQUIRED_HEADINGS = (
    "requirement", "must have", "must-have", "required",
    "qualification", "what you bring", "what we require",
    "essential", "you have", "you bring",
)
PREFERRED_HEADINGS = (
    "nice to have", "nice-to-have", "preferred", "bonus", "a plus",
    "desirable", "would be great", "ideal candidate",
)
IGNORE_HEADINGS = (
    "about the company", "about us", "benefits", "perks",
    "what we offer", "compensation", "salary", "how to apply",
    "about the role", "overview", "about this role",
)

TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9+.#-]*")


def is_heading(line):
    stripped = line.strip()
    if not stripped or len(stripped) > 60:
        return None
    lowered = stripped.rstrip(":").strip().lower()
    if line.lstrip().startswith("#"):
        if any(lowered.startswith(h) for h in PREFERRED_HEADINGS):
            return "preferred"
        if any(lowered.startswith(h) for h in REQUIRED_HEADINGS):
            return "required"
        return "ignore"
    if not (stripped.endswith(":") or len(stripped.split()) <= 4):
        return None
    if any(lowered.startswith(h) for h in IGNORE_HEADINGS):
        return "ignore"
    if any(lowered.startswith(h) for h in PREFERRED_HEADINGS):
        return "preferred"
    if any(lowered.startswith(h) for h in REQUIRED_HEADINGS):
        return "required"
    return None


def extract_sections(jd_text):
    """Split posting lines into required and preferred buckets."""
    section = None
    required_lines = []
    preferred_lines = []
    for raw in jd_text.splitlines():
        heading = is_heading(raw)
        if heading is not None:
            section = heading
            continue
        stripped = raw.strip().lstrip("-*").strip()
        if not stripped or section is None or section == "ignore":
            continue
        if section == "required":
            required_lines.append(stripped)
        else:
            preferred_lines.append(stripped)
    return required_lines, preferred_lines


def tokenize(text):
    tokens = []
    for match in TOKEN_RE.finditer(text):
        token = match.group(0).strip("-.#").lower()
        if len(token) >= 3 and token not in STOPWORDS:
            tokens.append(token)
    return tokens


def extract_terms(jd_text):
    """Return (required_terms, preferred_terms, required_lines, preferred_lines).

    Terms are sorted unique tokens from each section's lines.
    """
    required_lines, preferred_lines = extract_sections(jd_text)
    required_terms = sorted(set(tokenize(" ".join(required_lines))))
    preferred_terms = sorted(set(tokenize(" ".join(preferred_lines))))
    return required_terms, preferred_terms, required_lines, preferred_lines


def load_synonyms(path):
    """Parse 'canonical = alias1, alias2' lines. Returns dict alias -> canonical."""
    mapping = {}
    if not path:
        return mapping
    for line in open(path, encoding="utf-8").read().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        canonical, _, aliases = line.partition("=")
        canonical = canonical.strip().lower()
        for alias in aliases.split(","):
            alias = alias.strip().lower()
            if alias:
                mapping[alias] = canonical
    return mapping


def coverage(target_text, terms, synonyms):
    """Return (found, missing, via_synonym) for one term list."""
    target_tokens = set(tokenize(target_text))
    raw_tokens = {t.lower() for t in TOKEN_RE.findall(target_text)}
    found = []
    missing = []
    via_synonym = {}
    for term in terms:
        if term in target_tokens or term in raw_tokens:
            found.append(term)
            continue
        alias = next(
            (a for a, c in synonyms.items() if c == term and a in target_tokens),
            None,
        )
        if alias is not None:
            found.append(term)
            via_synonym[term] = alias
        else:
            missing.append(term)
    return found, missing, via_synonym


def top_marks(jd_text, required_terms, found, via_synonym):
    """Mark the top 15 posting keywords NAILED, WEAK, or GAP.

    Ranked by frequency in the posting text. WEAK means covered
    only through a confirmed synonym.
    """
    counts = Counter(tokenize(jd_text))
    ranked = sorted(required_terms, key=lambda t: (-counts.get(t, 0), t))
    marks = []
    for term in ranked[:15]:
        if term in via_synonym:
            marks.append((term, "WEAK"))
        elif term in found:
            marks.append((term, "NAILED"))
        else:
            marks.append((term, "GAP"))
    return marks


def build_report(target_text, jd_text, synonyms):
    required_terms, preferred_terms, _, _ = extract_terms(jd_text)
    req_found, req_missing, req_syn = coverage(target_text, required_terms, synonyms)
    pref_found, pref_missing, pref_syn = coverage(target_text, preferred_terms, synonyms)
    marks = top_marks(jd_text, required_terms, req_found, req_syn)
    return {
        "label": LABEL,
        "required": {
            "found": len(req_found),
            "total": len(required_terms),
            "missing": req_missing,
            "via_synonym": req_syn,
        },
        "preferred": {
            "found": len(pref_found),
            "total": len(preferred_terms),
            "missing": pref_missing,
            "via_synonym": pref_syn,
        },
        "top_keywords": [{"term": t, "mark": m} for t, m in marks],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Labeled keyword coverage estimate.")
    parser.add_argument("command", choices=["check"])
    parser.add_argument("target", nargs="?", help="Resume draft or profile file")
    parser.add_argument("--master", help="Profile file (alias for target)")
    parser.add_argument("--jd", required=True, help="Job description file")
    parser.add_argument("--synonyms", help="Confirmed synonyms file")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    target_path = args.master or args.target
    if not target_path:
        parser.error("a target file or --master is required")
    try:
        target_text = open(target_path, encoding="utf-8").read()
        jd_text = open(args.jd, encoding="utf-8").read()
        synonyms = load_synonyms(args.synonyms) if args.synonyms else {}
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    report = build_report(target_text, jd_text, synonyms)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    print(LABEL)
    print()
    req = report["required"]
    print("Required: %d of %d must-have terms found." % (req["found"], req["total"]))
    print("Missing must-have terms: %s" % (", ".join(req["missing"]) or "none"))
    pref = report["preferred"]
    print("Preferred: %d of %d preferred terms found." % (pref["found"], pref["total"]))
    print("Missing preferred terms: %s" % (", ".join(pref["missing"]) or "none"))
    print()
    print("Top keywords:")
    for item in report["top_keywords"]:
        print("  %s: %s" % (item["term"], item["mark"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
