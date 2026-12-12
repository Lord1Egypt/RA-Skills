import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "scripts", "discover_roots.py")


def make_skill(root, name):
    d = os.path.join(root, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write("---\nname: %s\n---\n# %s\n" % (name, name))
    return d


class DiscoverRoots(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.env = dict(os.environ)
        self.env["HOME"] = self.home
        self.env.pop("SAFER_SKILLS_ROOTS", None)

    def run_script(self, *args):
        r = subprocess.run([sys.executable, SCRIPT, *args],
                           capture_output=True, text=True, env=self.env, cwd=self.tmp)
        return r

    def test_empty_env_yields_no_roots(self):
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["roots"], [])

    def test_discovers_claude_layout(self):
        root = os.path.join(self.home, ".claude", "skills")
        make_skill(root, "alpha")
        data = json.loads(self.run_script().stdout)
        self.assertIn(os.path.abspath(root), data["roots"])
        self.assertEqual([s["name"] for s in data["skills"]], ["alpha"])

    def test_env_override(self):
        root = os.path.join(self.tmp, "custom")
        make_skill(root, "beta")
        self.env["SAFER_SKILLS_ROOTS"] = root
        data = json.loads(self.run_script().stdout)
        self.assertIn(os.path.abspath(root), data["roots"])

    def test_extra_argument(self):
        root = os.path.join(self.tmp, "extra")
        make_skill(root, "gamma")
        data = json.loads(self.run_script("--extra", root).stdout)
        self.assertIn(os.path.abspath(root), data["roots"])

    def test_dir_without_skill_md_is_ignored(self):
        root = os.path.join(self.tmp, "empty")
        os.makedirs(os.path.join(root, "not-a-skill"))
        self.env["SAFER_SKILLS_ROOTS"] = root
        self.assertEqual(json.loads(self.run_script().stdout)["roots"], [])

    def test_nonexistent_path_is_safe(self):
        self.env["SAFER_SKILLS_ROOTS"] = os.path.join(self.tmp, "nope")
        r = self.run_script()
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout)["roots"], [])

    def test_roots_only_mode(self):
        root = os.path.join(self.tmp, "custom")
        make_skill(root, "delta")
        self.env["SAFER_SKILLS_ROOTS"] = root
        r = self.run_script("--roots-only")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), os.path.abspath(root))

    def test_roots_only_exit1_when_none(self):
        r = self.run_script("--roots-only")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout.strip(), "")

    def test_dedup_between_env_and_extra(self):
        root = os.path.join(self.tmp, "dup")
        make_skill(root, "eps")
        self.env["SAFER_SKILLS_ROOTS"] = root
        data = json.loads(self.run_script("--extra", root).stdout)
        self.assertEqual(len(data["roots"]), 1)

    def test_skip_noise_dirs(self):
        root = os.path.join(self.tmp, "noisy")
        make_skill(root, "real")
        os.makedirs(os.path.join(root, "node_modules", "pkg"), exist_ok=True)
        with open(os.path.join(root, "node_modules", "pkg", "SKILL.md"), "w") as f:
            f.write("---\nname: noise\n---\n")
        self.env["SAFER_SKILLS_ROOTS"] = root
        names = [s["name"] for s in json.loads(self.run_script().stdout)["skills"]]
        self.assertEqual(names, ["real"])


if __name__ == "__main__":
    unittest.main()
