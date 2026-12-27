"""Repo hygiene checks: frontmatter, line limits, no em/en dashes."""

import py_compile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_frontmatter(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fields = {}
    i = 1
    while i < len(lines) and lines[i].strip() != "---":
        line = lines[i]
        if ":" in line and not line.startswith(" "):
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            if value == "|":
                block = []
                i += 1
                while i < len(lines) and (
                    lines[i].startswith("  ") or not lines[i].strip()
                ):
                    if lines[i].strip():
                        block.append(lines[i].strip())
                    i += 1
                fields[key] = "\n".join(block)
                continue
            fields[key] = value.strip('"')
        i += 1
    return fields


def read_yaml_name(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip('"')
    return ""


class TestDocs(unittest.TestCase):
    def test_root_frontmatter_name_matches_yaml(self):
        # The directory name is not a reliable check: sandboxed copies
        # run under a generated directory name. The shipped files must
        # agree with each other instead.
        fields = read_frontmatter(ROOT / "SKILL.md")
        self.assertEqual(fields.get("name"), read_yaml_name(ROOT / "skill.yaml"))

    def test_root_frontmatter_description_length(self):
        fields = read_frontmatter(ROOT / "SKILL.md")
        description = fields.get("description", "")
        self.assertTrue(description, "description missing")
        self.assertLessEqual(len(description), 1024)

    def test_stage_frontmatter_names(self):
        for skill_file in sorted((ROOT / "skills").glob("*/SKILL.md")):
            fields = read_frontmatter(skill_file)
            name = fields.get("name", "")
            self.assertTrue(
                name.startswith("honest-job-hunt-"),
                "%s: name %r lacks the bundle prefix" % (skill_file, name),
            )
            description = fields.get("description", "")
            self.assertTrue(description, "%s: description missing" % skill_file)
            self.assertLessEqual(len(description), 1024, skill_file)

    def test_all_skill_md_under_500_lines(self):
        for skill_file in [ROOT / "SKILL.md"] + sorted(
            (ROOT / "skills").glob("*/SKILL.md")
        ):
            lines = skill_file.read_text(encoding="utf-8").splitlines()
            self.assertLess(len(lines), 500, skill_file)

    def test_no_em_or_en_dashes(self):
        bad = []
        for path in ROOT.rglob("*"):
            if path.is_dir() or "__pycache__" in path.parts:
                continue
            if path.suffix not in (".md", ".py", ".json", ".yaml", ".txt"):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if "\u2014" in text or "\u2013" in text:
                bad.append(str(path.relative_to(ROOT)))
        self.assertEqual(bad, [], "em/en dashes found in: %s" % bad)

    def test_examples_carry_fictional_banner(self):
        # Deliverable-style outputs (the resume, the letter) and
        # generated script reports are exempt: they model the real
        # artifacts. EXAMPLES.md declares every file fictional.
        exempt = {"resume.txt", "cover-letter.txt",
                  "gate-report.txt", "coverage-report.txt"}
        for path in (ROOT / "examples").rglob("*"):
            if path.is_file() and path.suffix in (".md", ".txt"):
                if path.name in exempt:
                    continue
                text = path.read_text(encoding="utf-8")
                self.assertIn("FICTIONAL", text, path)

    def test_skill_yaml_matches(self):
        fields = read_frontmatter(ROOT / "SKILL.md")
        yaml_text = (ROOT / "skill.yaml").read_text(encoding="utf-8")
        self.assertIn(fields.get("name", ""), yaml_text)

    def test_scripts_compile_and_offline(self):
        for script in (ROOT / "scripts").glob("*.py"):
            py_compile.compile(str(script), doraise=True)
            text = script.read_text(encoding="utf-8")
            for banned in ("urllib", "requests", "socket", "http.client"):
                self.assertNotIn(banned, text, "%s imports %s" % (script, banned))

    def test_no_fake_score_claims(self):
        banned = ("guaranteed ATS", "100 percent parse", "passes ATS",
                  "will rank your resume", "ATS score of")
        checked = [ROOT / "SKILL.md"] + sorted((ROOT / "skills").glob("*/SKILL.md"))
        checked += sorted((ROOT / "templates").glob("*"))
        for path in checked:
            text = path.read_text(encoding="utf-8")
            for paragraph in text.split("\n\n"):
                lowered = paragraph.lower()
                if "never" in lowered:
                    continue
                for phrase in banned:
                    self.assertNotIn(phrase, lowered, "%s claims %r" % (path, phrase))


if __name__ == "__main__":
    unittest.main()
