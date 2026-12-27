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
    def test_frontmatter_name_matches_yaml(self):
        # The directory name is not a reliable check: sandboxed copies
        # run under a generated directory name. The shipped files must
        # agree with each other instead.
        fields = read_frontmatter(ROOT / "SKILL.md")
        self.assertEqual(fields.get("name"), read_yaml_name(ROOT / "skill.yaml"))

    def test_frontmatter_description_length(self):
        fields = read_frontmatter(ROOT / "SKILL.md")
        description = fields.get("description", "")
        self.assertTrue(description, "description missing")
        self.assertLessEqual(len(description), 1024)

    def test_skill_md_under_500_lines(self):
        lines = (ROOT / "SKILL.md").read_text(encoding="utf-8").splitlines()
        self.assertLess(len(lines), 500)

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

    def test_templates_carry_disclaimer(self):
        for name in ("proposal.md", "sow.md", "change-order.md"):
            text = (ROOT / "templates" / name).read_text(encoding="utf-8")
            self.assertIn("not legal advice", text.lower(), name)

    def test_readme_carries_disclaimer(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("not legal advice", text.lower())

    def test_skill_yaml_matches(self):
        fields = read_frontmatter(ROOT / "SKILL.md")
        yaml_text = (ROOT / "skill.yaml").read_text(encoding="utf-8")
        self.assertIn(fields.get("name", ""), yaml_text)

    def test_scripts_compile(self):
        for script in (ROOT / "scripts").glob("*.py"):
            py_compile.compile(str(script), doraise=True)

    def test_hooks_fragment_is_valid_json(self):
        import json

        fragment = ROOT / "hooks" / "settings-fragment.json"
        data = json.loads(fragment.read_text(encoding="utf-8"))
        self.assertIn("hooks", data)


if __name__ == "__main__":
    unittest.main()
