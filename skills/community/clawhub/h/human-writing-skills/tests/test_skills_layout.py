import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
EXPECTED_SKILLS = {"human-writing", "fiction-craft", "longform-studio"}


def _parse_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise AssertionError("Missing YAML frontmatter")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


class SkillsLayoutTests(unittest.TestCase):
    def test_root_skills_dir_contains_only_standard_skill_folders(self):
        entries = list(SKILLS_DIR.iterdir())
        files = [p.name for p in entries if p.is_file()]
        dirs = {p.name for p in entries if p.is_dir()}
        self.assertEqual(files, [], f"Unexpected stray files in skills/: {files}")
        self.assertEqual(dirs, EXPECTED_SKILLS)

    def test_each_skill_meets_size_frontmatter_and_link_hygiene(self):
        for name in sorted(EXPECTED_SKILLS):
            skill_dir = SKILLS_DIR / name
            skill_md = skill_dir / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing {skill_md}")
            text = skill_md.read_text(encoding="utf-8")
            fields = _parse_frontmatter(text)
            self.assertEqual(fields.get("name"), name)
            desc = fields.get("description", "")
            self.assertTrue(desc, f"{name} missing description")
            self.assertLessEqual(len(desc), 260, f"{name} description exceeds 260 chars: {len(desc)}")
            lines = text.splitlines()
            self.assertLessEqual(len(lines), 130, f"{name} SKILL.md exceeds 130 lines: {len(lines)}")
            for rel in re.findall(r"\]\((\./[^)]+)\)", text):
                target = (skill_dir / rel).resolve()
                self.assertTrue(target.is_file(), f"{name} broken reference link: {rel}")

    def test_no_root_router_skill_or_agents_manifest_and_clawhub_template_valid(self):
        self.assertFalse(
            (ROOT / "SKILL.md").exists(),
            "Root SKILL.md causes npx skills add to short-circuit to 1 meta-skill.",
        )
        self.assertFalse(
            (ROOT / "agents").exists(),
            "Root agents/openai.yaml should not remain when multi-skill discovery is active.",
        )
        clawhub_skill = ROOT / "marketplaces" / "clawhub-skill.md"
        self.assertTrue(clawhub_skill.is_file(), f"Missing {clawhub_skill}")
        text = clawhub_skill.read_text(encoding="utf-8")
        fields = _parse_frontmatter(text)
        self.assertEqual(fields.get("name"), "human-writing-skills")
        self.assertLessEqual(len(fields.get("description", "")), 300)
        self.assertLessEqual(len(text.encode("utf-8")), 3500)
        for rel in re.findall(r"\]\((skills/[^)]+)\)", text):
            self.assertTrue((ROOT / rel).is_file(), f"ClawHub template broken link: {rel}")


if __name__ == "__main__":
    unittest.main()
