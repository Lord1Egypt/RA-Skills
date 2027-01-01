"""Check skill metadata, local links, evaluation fixtures and optional release files."""
import argparse
from collections import Counter
import json
import re
import sys
from zipfile import ZipFile

import yaml

from build_release import ARCHIVE, ENTRY, NAME, PORTABLE, ROOT, portable_text, runtime_files

sys.path.insert(0, str(ROOT / "evals"))
from run_cases import assemble_prompt, load_cases

COVERAGE = {
    "trigger": 30, "basic": 20, "domain": 30, "environment": 10, "mode": 18,
    "adaptation": 15, "feedback": 15, "visual": 12, "materials": 15,
    "assessment": 20, "conversation": 15, "edge": 10,
}
LINK = re.compile(r"\]\(([^)]+)\)")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return path.read_text(encoding="utf-8")


def check_skill(files):
    content = read(ENTRY)
    front = re.match(r"^---\n(.+?)\n---\n", content, re.S)
    check(front, "Missing YAML front matter")
    meta = yaml.safe_load(front[1])
    description = meta["description"]
    check(meta["name"] == NAME and isinstance(description, str)
          and 0 < len(description.strip()) <= 1024, "Bad skill metadata")
    check(len(content.splitlines()) < 500, "Move detailed instructions to references/")
    ui = yaml.safe_load(read(ROOT / "agents/openai.yaml"))["interface"]
    check(ui["display_name"] and 25 <= len(ui["short_description"]) <= 64, "Check display strings")
    check("$" + NAME in ui["default_prompt"], "The UI must invoke the declared skill")
    for folder, pattern in [("references", "*.md"), ("assets", "*.*"), ("scripts", "*.py")]:
        for path in (ROOT / folder).glob(pattern):
            if path.is_file() and not path.name.startswith("."):
                check(path in files, f"Unlisted runtime resource: {path}")

    docs = list(ROOT.glob("*.md"))
    for folder in ["assets", "references", "examples", "evals", "docs"]:
        docs.extend((ROOT / folder).rglob("*.md"))
    for doc in docs:
        body = read(doc)
        check(body.strip() and body.count("```") % 2 == 0, f"Empty or unclosed block in {doc}")
        for url in LINK.findall(body):
            if url.startswith(("https://", "http://", "#")):
                continue
            target = (doc.parent / url.split("#")[0]).resolve()
            check(target.is_relative_to(ROOT) and target.is_file(), f"{doc.name}: broken link {url}")
            if doc in files:
                check(target in files, f"Unpackaged dependency in {doc.name}: {url}")
    print(f"Checked {len(docs)} Markdown files and {len(files)} runtime files")


def check_cases():
    check(json.loads(read(ROOT / "evals/evals.json"))["skill_name"] == NAME, "Wrong evaluation target")
    cases = load_cases()
    counts = Counter(case["category"] for case in cases)
    check(counts == COVERAGE, f"Update coverage and docs if intentional: {counts}")
    for key in ("id", "prompt"):
        check(len({case[key].strip() for case in cases}) == len(cases), f"Duplicate {key}")
    triggers = Counter()
    turns = restarts = 0
    for case in cases:
        category, label = case["category"], case["id"]
        check(re.fullmatch(category + r"-\d{2}", label), f"Bad ID {label}")
        check(bool(case.get("turns")) == (category == "conversation"), f"Check follow-ups in {label}")
        if category == "trigger":
            check(type(case["should_trigger"]) is bool, f"Expected Boolean in {label}")
            triggers[case["split"], case["should_trigger"]] += 1
        for turn in [case, *case.get("turns", [])]:
            turns += 1
            check(turn["prompt"].strip(), f"Missing input in {label}")
            if category != "trigger":
                check(turn["expected_output"].strip(), f"Missing expectation in {label}")
            if "restart_from_last_reply" in turn:
                check(turn is not case and turn["restart_from_last_reply"] is True, label)
                restarts += 1
            # Assemble every prompt, including bounded fixture reads, without a model.
            assemble_prompt(case, [], turn, "current")
    for split, count in [("development", 10), ("holdout", 5)]:
        check(all(triggers[split, positive] == count for positive in (True, False)), split)
    check(restarts >= 3, "Missing handoff coverage")
    modes = re.findall(r"^\| ([A-Za-z ]+) \|", read(ROOT / "references/teaching-modes.md"), re.M)
    labels = [c["expected_output"].split(".")[0] for c in cases if c["category"] == "mode"]
    check(len(set(labels)) == COVERAGE["mode"] and modes[1:] == labels, "Review mode coverage")
    print(f"Validated {len(cases)} scenarios, {turns} turns and {restarts} restarts. No model calls.")


def check_release(files):
    with ZipFile(ARCHIVE) as archive:
        expected = {f"{NAME}/{p.relative_to(ROOT).as_posix()}": p for p in files}
        check(sorted(archive.namelist()) == sorted(expected), "Unexpected or missing ZIP paths")
        for name, source in expected.items():
            check(archive.read(name) == source.read_bytes(), f"Stale resource: {name}")
    prompt = read(PORTABLE)
    check(prompt == portable_text(), "Stale portable prompt")
    check(prompt.startswith("# Adaptive Tutor\n"), "Prompt should start with the title")
    check(read(ROOT / "LICENSE").strip() in prompt, "Missing portable license")
    check(not re.search(r"(references|assets|scripts|agents)/|SKILL\.md", prompt), "Local dependency")
    check(all(url.startswith(("https://", "#")) for url in LINK.findall(prompt)), "Portable link")
    print("ZIP manifest, byte contents and standalone Markdown verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="also compare built artifacts to source")
    args = parser.parse_args()
    files = set(runtime_files())
    check_skill(files)
    check_cases()
    if args.release:
        check_release(files)


if __name__ == "__main__":
    main()
