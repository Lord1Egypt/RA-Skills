"""Deterministic fit gate for the honest-job-hunt bundle.

Counts must-have coverage against the master profile and checks
a hard-knockout list (required credential, required degree,
location, work authorization). Thresholds are internal
draft-quality thresholds, labeled as such, never employer
outcomes.

Usage:
    python3 scripts/fit_gate.py gate --master profile.md --jd posting.txt
    python3 scripts/fit_gate.py gate --master profile.md --jd posting.txt --answers answers.md --json
    python3 scripts/fit_gate.py gate --master profile.md --jd posting.txt --override "reason" --append-log notes.md

Exit codes: 0 = report ready, 2 = usage error. The gate never
exits 1 for a HOLD verdict: a HOLD is information, not an error.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from keyword_coverage import extract_terms, coverage, load_synonyms  # noqa: E402

THRESHOLD = 70
LABEL = (
    "Internal draft-quality threshold: %d percent must-have "
    "coverage. Not an employer outcome." % THRESHOLD
)

CREDENTIAL_RES = [
    re.compile(
        r"([A-Z][A-Za-z0-9 +#./-]{1,60}?(?:certification|certificate|license|licence|clearance))",
        re.IGNORECASE,
    ),
]
DEGREE_WORDS = ("bachelor", "b.s.", "bsc", "b.e.", "beng", "master", "m.s.", "msc", "mba", "phd", "doctorate")
LOCATION_RES = re.compile(r"\b(?:onsite|on-site|hybrid|based in|located in)\b[^.\n]{0,60}", re.IGNORECASE)
AUTH_RES = re.compile(
    r"(work authorization|authorized to work|eligible to work|no sponsorship|must be authorized|work permit|visa sponsorship)",
    re.IGNORECASE,
)


def normalize(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def check_credential(required_text_lines, master_text, master_norm):
    knockouts = []
    joined = " ".join(required_text_lines)
    for pattern in CREDENTIAL_RES:
        for match in pattern.finditer(joined):
            phrase = match.group(1).strip(" .")
            if len(phrase) < 4:
                continue
            if normalize(phrase) not in master_norm:
                start = max(0, match.start() - 40)
                knockouts.append({
                    "kind": "credential",
                    "detail": phrase,
                    "posting_line": joined[start:match.end() + 20].strip(),
                })
    seen = set()
    unique = []
    for item in knockouts:
        key = item["detail"].lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def has_form(flat_text, forms):
    return any(re.search(r"\b%s\b" % re.escape(f), flat_text) for f in forms)


def check_degree(required_text_lines, master_text, master_norm):
    knockouts = []
    joined = " ".join(required_text_lines).lower()
    needs_degree = "degree" in joined or any(w in joined for w in DEGREE_WORDS)
    if not needs_degree:
        return knockouts
    education = ""
    in_education = False
    for line in master_text.splitlines():
        if re.match(r"^#{0,3}\s*education", line.strip(), re.IGNORECASE):
            in_education = True
            continue
        if in_education and re.match(r"^#{0,3}\s+\w", line.strip()):
            break
        if in_education:
            education += " " + line
    education_norm = normalize(education)
    edu_flat = education_norm.replace(".", "")
    if not education.strip():
        knockouts.append({
            "kind": "degree",
            "detail": "unconfirmed: no education section in the master profile",
            "posting_line": "posting requires a degree; profile states none",
        })
        return knockouts
    joined_flat = joined.replace(".", "")
    wanted = []
    if "bachelor" in joined or "b.s." in joined or has_form(joined_flat, ("bsc", "beng")):
        wanted.append(("bachelor", ("bachelor", "bs", "bsc", "be", "beng")))
    if "master" in joined or "m.s." in joined or has_form(joined_flat, ("msc", "mba")):
        wanted.append(("master", ("master", "ms", "msc", "mba")))
    if "phd" in joined or "doctorate" in joined:
        wanted.append(("phd", ("phd", "doctorate")))
    if not wanted:
        if not has_form(edu_flat, ("bachelor", "bs", "bsc", "be", "beng", "master", "ms", "msc", "mba", "phd", "doctorate")):
            knockouts.append({
                "kind": "degree",
                "detail": "posting requires a degree; no degree named in the profile",
                "posting_line": "degree required",
            })
        return knockouts
    for label, forms in wanted:
        if not has_form(edu_flat, forms):
            knockouts.append({
                "kind": "degree",
                "detail": "posting requires a %s degree; none named in the profile" % label,
                "posting_line": "degree: %s" % label,
            })
    return knockouts


def check_location(jd_text, master_text, master_norm):
    knockouts = []
    location_text = ""
    in_contact = False
    for line in master_text.splitlines():
        if re.match(r"^#{0,3}\s*contact", line.strip(), re.IGNORECASE):
            in_contact = True
            continue
        if in_contact and re.match(r"^#{0,3}\s+\w", line.strip()):
            break
        if in_contact:
            location_text += " " + line
    location_norm = normalize(location_text)
    for match in LOCATION_RES.finditer(jd_text):
        fragment = match.group(0)
        place_match = re.search(r"\bin\s+([A-Z][A-Za-z .,-]{2,40})", fragment)
        if not place_match:
            continue
        place = place_match.group(1).strip(" .,")
        place_tokens = [t for t in re.split(r"[^A-Za-z]+", place.lower()) if len(t) >= 3]
        if not location_text.strip():
            knockouts.append({
                "kind": "location",
                "detail": "unconfirmed: posting requires presence in %s; profile states no location" % place,
                "posting_line": fragment.strip(),
            })
        elif place_tokens and not any(t in location_norm for t in place_tokens):
            knockouts.append({
                "kind": "location",
                "detail": "posting requires presence in %s; profile states: %s" % (place, location_text.strip()[:100]),
                "posting_line": fragment.strip(),
            })
    return knockouts


def check_authorization(jd_text, master_norm):
    knockouts = []
    if AUTH_RES.search(jd_text):
        if not any(w in master_norm for w in ("authoriz", "eligible to work", "work permit", "visa", "citizen", "permanent resident")):
            knockouts.append({
                "kind": "authorization",
                "detail": "unconfirmed: posting requires work authorization; profile does not confirm it",
                "posting_line": "work authorization requirement in posting",
            })
    return knockouts


def build_gate(master_text, jd_text, synonyms):
    required_terms, preferred_terms, req_lines, pref_lines = extract_terms(jd_text)
    req_found, req_missing, _ = coverage(master_text, required_terms, synonyms)
    pref_found, pref_missing, _ = coverage(master_text, preferred_terms, synonyms)
    master_norm = normalize(master_text)
    knockouts = []
    knockouts += check_credential(req_lines, master_text, master_norm)
    knockouts += check_degree(req_lines, master_text, master_norm)
    knockouts += check_location(jd_text, master_text, master_norm)
    knockouts += check_authorization(jd_text, master_norm)
    total = len(required_terms)
    pct = (len(req_found) / total * 100) if total else 100.0
    if knockouts:
        verdict = "HOLD"
    elif pct >= THRESHOLD:
        verdict = "PROCEED"
    else:
        verdict = "STRETCH"
    return {
        "verdict": verdict,
        "label": LABEL,
        "coverage_percent": round(pct, 1),
        "required": {"found": len(req_found), "total": total, "missing": req_missing},
        "preferred": {"found": len(pref_found), "total": len(preferred_terms), "missing": pref_missing},
        "knockouts": knockouts,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Deterministic fit gate.")
    parser.add_argument("command", choices=["gate"])
    parser.add_argument("--master", required=True, help="Master profile file")
    parser.add_argument("--jd", required=True, help="Job description file")
    parser.add_argument("--answers", help="Session answers file")
    parser.add_argument("--synonyms", help="Confirmed synonyms file")
    parser.add_argument("--override", help="Override reason, in the user's words")
    parser.add_argument("--append-log", help="File to append the override record to")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args(argv)

    try:
        master_text = open(args.master, encoding="utf-8").read()
        jd_text = open(args.jd, encoding="utf-8").read()
        if args.answers:
            master_text += "\n" + open(args.answers, encoding="utf-8").read()
        synonyms = load_synonyms(args.synonyms) if args.synonyms else {}
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    result = build_gate(master_text, jd_text, synonyms)
    result["override"] = args.override or None
    if args.override and args.append_log:
        try:
            with open(args.append_log, "a", encoding="utf-8") as handle:
                handle.write(
                    "FIT GATE OVERRIDE: gate said %s; user overrode with reason: %s\n"
                    % (result["verdict"], args.override)
                )
        except OSError as exc:
            print("error: %s" % exc, file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print("FIT GATE: %s" % result["verdict"])
    if result["knockouts"]:
        print("Knockouts:")
        for item in result["knockouts"]:
            print("  - [%s] %s" % (item["kind"], item["detail"]))
    else:
        print("Knockouts: none")
    req = result["required"]
    print("Required coverage: %d of %d must-have terms found in the profile (labeled estimate)" % (req["found"], req["total"]))
    print("Missing must-have terms: %s" % (", ".join(req["missing"]) or "none"))
    pref = result["preferred"]
    print("Preferred coverage: %d of %d preferred terms found (labeled estimate)" % (pref["found"], pref["total"]))
    print("Override: %s" % (args.override or "none"))
    if result["verdict"] == "PROCEED":
        print("Next: tailor")
    elif result["verdict"] == "STRETCH":
        print("Next: tailor, with gaps named in the honesty report")
    else:
        print("Next: answer the knockout questions, or search the better-fit title")
    return 0


if __name__ == "__main__":
    sys.exit(main())
