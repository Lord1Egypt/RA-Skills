"""Documentation and frontmatter invariants for socratic-n8n-tutor."""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TEXT_EXTENSIONS = (".md", ".py", ".yaml", ".yml", ".csv", ".txt")


def repo_files():
    found = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in files:
            if name.endswith(TEXT_EXTENSIONS):
                found.append(os.path.join(base, name))
    return found


def read_skill_frontmatter():
    with open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8") as handle:
        text = handle.read()
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "SKILL.md must start with a YAML frontmatter block"
    fields = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip('"')
    return fields


class TestFrontmatter(unittest.TestCase):
    def test_name_and_description(self):
        fields = read_skill_frontmatter()
        self.assertEqual(fields.get("name"), "socratic-n8n-tutor")
        description = fields.get("description", "")
        self.assertTrue(description)
        self.assertLessEqual(len(description), 1024)

    def test_skill_yaml_matches(self):
        fields = read_skill_frontmatter()
        with open(os.path.join(ROOT, "skill.yaml"), encoding="utf-8") as handle:
            yaml_text = handle.read()
        self.assertIn('name: "socratic-n8n-tutor"', yaml_text)
        self.assertIn('version: "0.1.0"', yaml_text)
        self.assertIn(fields["description"][:40], yaml_text)


class TestSkillMechanicsPresent(unittest.TestCase):
    def test_session_rules_present(self):
        with open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8") as handle:
            text = handle.read().lower()
        for phrase in (
            "one question at a time",
            "just tell me",
            "save state",
            "resume from",
            "make cards",
            "give me a build",
            "2 or more independent checks",
            "working execution",
            "trace to one of two sources",
            "show progress",
        ):
            self.assertIn(phrase, text, "SKILL.md missing: %s" % phrase)

    def test_no_added_facts_rule_in_guide(self):
        guide = os.path.join(ROOT, "references", "anki-fsrs-guide.md")
        with open(guide, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("No added facts rule", text)
        self.assertIn("FSRS", text)


class TestHygiene(unittest.TestCase):
    def test_no_em_or_en_dashes(self):
        for path in repo_files():
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertNotIn("\u2014", text, "em dash in %s" % path)
            self.assertNotIn("\u2013", text, "en dash in %s" % path)

    def test_files_under_500_lines(self):
        for path in repo_files():
            with open(path, encoding="utf-8") as handle:
                lines = handle.readlines()
            self.assertLessEqual(
                len(lines), 500, "%s has %d lines" % (path, len(lines))
            )

    def test_readme_mentions_genanki(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("pip install genanki", text)


if __name__ == "__main__":
    unittest.main()
