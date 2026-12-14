"""Integration and editing invariants. No network, private media or model required."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from deliver import deliver, safe_name  # noqa: E402
from demo import demo  # noqa: E402
from edit import SR, Session, analyze, join_alerts, render  # noqa: E402


class Edits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "take one.wav"
        tone = np.sin(2 * np.pi * 440 * np.arange(6 * SR) / SR)
        sf.write(self.path, np.stack([tone, tone], axis=1) * 0.1, SR)
        self.grid = {"a": dict(file=self.path.name, bpm=120, zero=0.125)}

    def test_loops_and_crossfades_keep_bar_positions(self):
        clip = dict(src="a", bar=0, bars=1, repeat=2)
        out, marks = Session(
            dict(sources=self.grid, clips=[clip, dict(src="a", bar=1, bars=1)]),
            self.root,
        ).arrange()
        self.assertEqual(len(out), SR * 6)
        self.assertEqual(marks[1]["at"], 4)
        self.assertEqual(marks[1]["source_in"], 2.125)
        self.assertEqual(marks[1]["crossfade_ms"], 20)
        self.assertEqual(join_alerts(out, marks), [])

    def test_step_in_loop_is_flagged(self):
        x = np.zeros((SR, 2))
        x[SR // 2 :] = 0.2
        self.assertEqual(
            join_alerts(x, [dict(at=0, duration=1, name="hook", repeat=2)])[0]["at"],
            0.5,
        )

    def test_bad_edits_fail_before_output(self):
        for opts in [
            dict(end=9),
            dict(bar=0, start=0),
            dict(bars=1, end=2),
            dict(duration=1, to_bpm=60),
            dict(repeat=0),
            dict(barr=1),
            dict(end=1, layers=[dict(src="a", end=2)]),
        ]:
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                render(
                    dict(sources=self.grid, clips=[dict(src="a", **opts)]),
                    self.root,
                    self.root / "bad",
                )
            self.assertFalse((self.root / "bad").exists())

    def test_output_guard(self):
        with self.assertRaises(FileExistsError):
            render({}, self.root, self.root)
        for label in ["../collision", "a/b", "a:b", ".hidden", "bad\nname"]:
            with self.assertRaises(ValueError):
                safe_name(label)

    def test_movable_demo_and_delivery(self):
        folder = self.root / "a moveable edit"
        demo(self.root / "demo", study=True)
        (self.root / "demo").rename(folder)
        self.assertAlmostEqual(analyze(folder / "ride.wav")["bpm"], 96, delta=0.1)
        original = folder / "cut"
        spec = json.loads((original / "recipe.json").read_text())
        result = render(spec, original, folder / "repeat")
        self.assertEqual([x["at"] for x in result["markers"]], [0, 10, 15, 25])
        self.assertEqual(result["seconds"], 30)
        self.assertEqual(result["join_alerts"], [])
        self.assertEqual(
            (original / "cut.wav").read_bytes(),
            (folder / "repeat/repeat.wav").read_bytes(),
        )
        self.assertEqual(sf.info(original / "cut.wav").subtype, "PCM_24")
        self.assertLess(result["mp3"]["true_peak"], 0)
        dest = self.root / "listening"
        with self.assertRaises(FileExistsError):
            deliver(dest, [original, original])
        self.assertFalse(dest.exists())
        deliver(dest, [original])
        self.assertEqual(sorted(f.suffix for f in dest.iterdir()), [".mp3", ".wav"])
        with self.assertRaises(FileExistsError):
            deliver(dest, [original])

    def test_cli_malformed_recipe(self):
        f = self.root / "bad.json"
        f.write_text('{"lufs":NaN}')
        result = subprocess.run(
            ["bash", ROOT / "scripts/music", "render", f, self.root / "out"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Invalid number", result.stderr)
        self.assertFalse((self.root / "out").exists())

    def test_remote_quotes_each_argument(self):
        from remote import command
        import shlex

        args = ["inspect", "Kit's take; $(echo surprise).wav"]
        remote = command("studio", "/tmp/two takes", "/usr/local/music", args)
        self.assertEqual(shlex.split(remote[-1])[-2:], args)
        with self.assertRaises(ValueError):
            command("-invalid", "/tmp", "/bin/music", args)

    def test_piano_pair(self):
        folder = self.root / "piano"
        demo(folder)
        for version, reveal in [("cut", 15), ("late", 17.5)]:
            build = folder / version
            result = json.loads((build / "report.json").read_text())
            self.assertEqual(
                [m["at"] for m in result["markers"]], [0, 10, reveal, 22.4, 25]
            )
            self.assertEqual(result["seconds"], 30)
            self.assertEqual(result["join_alerts"], [])
            self.assertLess(result["mp3"]["true_peak"], 0)
            self.assertAlmostEqual(result["master"]["lufs"], -16, delta=0.2)
            self.assertEqual(sf.info(build / (version + ".wav")).frames, 30 * SR)
