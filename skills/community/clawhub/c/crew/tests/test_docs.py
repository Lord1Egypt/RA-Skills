"""Keeps SKILL.md (with references/) and crew.py's command line in step: every command
and option the script accepts is documented, and every reference file linked exists.

Run from the skill directory: python3 -m unittest discover -s tests
"""
import argparse
import glob
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import crew  # noqa: E402

INTERNAL = {"flush"}  # started by crew itself, not by users or agents


def read(p):
    with open(p) as f:
        return f.read()


SKILL = read(os.path.join(ROOT, "SKILL.md"))
DOCS = SKILL + "".join(read(p) for p in sorted(glob.glob(os.path.join(ROOT, "references", "*.md"))))
HINT = re.search(r"^argument-hint: (.*)$", SKILL, re.M).group(1)


def commands():
    p = crew.build_parser()
    sub = next(a for a in p._actions if isinstance(a, argparse._SubParsersAction))
    return {n: s for n, s in sub.choices.items() if n not in INTERNAL}


class Docs(unittest.TestCase):
    def test_every_command_is_in_argument_hint(self):
        missing = [n for n in commands() if not re.search(r"\b%s\b" % re.escape(n), HINT)]
        self.assertEqual(missing, [], "argument-hint is missing these commands")

    def test_every_command_is_documented(self):
        missing = [n for n in commands()
                   if not re.search(r"(\$CREW |`)%s\b" % re.escape(n), DOCS)]
        self.assertEqual(missing, [], "SKILL.md / references never show these commands")

    def test_every_option_is_documented(self):
        missing = []
        for name, sp in commands().items():
            for a in sp._actions:
                if a.help == argparse.SUPPRESS:
                    continue
                for o in a.option_strings:
                    if o.startswith("--") and o != "--help" and o not in DOCS:
                        missing.append("%s %s" % (name, o))
        self.assertEqual(missing, [], "options not mentioned anywhere in the docs")

    def test_linked_reference_files_exist(self):
        for rel in set(re.findall(r"references/[\w.-]+\.md", SKILL)):
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), rel)

    def test_every_reference_file_is_linked(self):
        for p in glob.glob(os.path.join(ROOT, "references", "*.md")):
            self.assertIn("references/" + os.path.basename(p), SKILL)


if __name__ == "__main__":
    unittest.main()
