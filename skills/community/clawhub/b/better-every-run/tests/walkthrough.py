"""Replay the demo's three corrections through the actual helper in temporary projects."""
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEMO = (ROOT / 'examples' / 'walkthrough.html').read_text(encoding='utf-8')
CASES = json.loads(re.search(r'<script id="examples" type="application/json">(.*?)</script>', DEMO, re.S)[1])


class Walkthrough(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(len(CASES), 3)
        for case in CASES:
            with self.subTest(case=case['file']), TemporaryDirectory() as project:
                def run(*args):
                    return subprocess.check_output(
                        ['node', str(ROOT / 'scripts' / 'ber.js'), *args],
                        cwd=project, text=True,
                    )

                target = Path(project) / case['file']
                target.parent.mkdir(exist_ok=True)
                scope = 'skill' if case['file'] == 'SKILL.md' else 'memory'
                original = '# Project notes\n'
                target.write_text(original)
                run('fix', f"{case['from']} -> {case['to']}", '--scope', scope)
                lesson = json.loads((Path(project) / '.better-every-run' / 'lessons.jsonl').read_text())
                self.assertEqual(lesson['from'], case['from'])
                self.assertEqual(lesson['to'], case['to'])
                args = (lesson['id'], '--to', scope, '--target', case['file'])
                self.assertIn('Verdict: clean', run('card', *args))
                self.assertEqual(target.read_text(), original)
                run('promote', *args)
                self.assertTrue(target.read_text().startswith(original))
                self.assertIn(case['to'], target.read_text())


if __name__ == '__main__':
    unittest.main()
