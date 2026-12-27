"""Signal, timing, validation and round-trip checks for the sample-free sequencer."""

import csv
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
from edit import SR, Session, render  # noqa: E402
from synth import compile_score, synthesize  # noqa: E402


def score(*events, **options):
    return {"bpm": 120, "synth": {"bars": 1, "sequence": list(events), **options}}


def bundled(name):
    return json.loads((ROOT / "examples/synth" / (name + ".json")).read_text())


class Sequencer(unittest.TestCase):
    def setUp(self):
        session = tempfile.TemporaryDirectory()
        self.addCleanup(session.cleanup)
        self.root = Path(session.name)

    def test_picture_events_and_musical_repeats(self):
        s = score(
            {"pattern": "tick", "repeat": 2, "every": 1.5},
            {"voice": "ping", "frame": 32, "note": 69},
            {"voice": "snare", "seconds": 1.61},
            patterns={"tick": [{"voice": "click", "beat": 0.125}]},
            fps=30000 / 1001,
            transpose=-2,
        )
        x, marks = synthesize(s)
        self.assertEqual([m["sample"] for m in marks], [3000, 39000, 51251, 77280])
        self.assertEqual(marks[2]["notes"], "67")
        self.assertEqual(x.shape, (2 * SR, 2))
        self.assertTrue(np.all(np.isfinite(x)))
        self.assertLess(np.max(np.abs(x[:3000])), 1e-10)
        self.assertGreater(np.max(np.abs(x[3000:3200])), 0.01)

    def test_same_pattern_follows_bpm_but_frame_cue_stays_put(self):
        s = score(
            {"voice": "kick", "bar": 1},
            {"voice": "ping", "frame": 25, "note": 76},
            fps=25, bars=2,
        )
        fast = compile_score(s)
        slow = compile_score({**s, "bpm": 96})
        self.assertEqual([e[1] for e in fast[2]], [2, 1])
        self.assertEqual([e[1] for e in slow[2]], [2.5, 1])
        self.assertEqual((fast[0][0], slow[0][0]), (4 * SR, 5 * SR))

    def test_clock_units_and_unknown_inputs_fail(self):
        for bad in [
            {"voice": "harp"}, {"voice": "ping"},
            {"voice": "kick", "note": 5}, {"voice": "snare", "ghost": "no"},
            {"voice": "kick", "frame": 1}, {"voice": "hat", "pan": -2},
            {"voice": "ping", "note": 128}, {"voice": "click", "seconds": -1},
            {"voice": "kick", "beat": 4}, {"voice": "wash", "notes": []},
            {"voice": "ping", "note": 64, "length": 1, "beats": 1},
            {"voice": "riser", "length": 0}, {"voice": "stab", "note": 40, "beats": None},
            {"voice": "ride", "beat": 1, "seconds": 0}, {"pattern": "missing"},
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compile_score(score(bad))
        for opts in [
            {"seed": True}, {"bars": 200000}, {"loop": 1}, {"seconds": 2},
            {"seed": -2}, {"levels": {"typo": 0}}, {"levels": {"click": float("nan")}},
        ]:
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                compile_score(score({"voice": "kick"}, **opts))
        for source in [{}, dict(score({"voice": "kick"}), file="no.wav")]:
            with self.assertRaisesRegex(ValueError, "exactly one"):
                Session({"sources": {"a": source}, "clips": [{"src": "a"}]}, self.root)

    def test_seed_and_no_leakage_across_nonloop_boundary(self):
        s = score({"voice": "ping", "note": 65, "seconds": 1.94}, seed=77)
        x, _ = synthesize(s)
        self.assertLess(np.max(np.abs(x[:SR])), 1e-10)
        s["synth"]["loop"] = True
        y, _ = synthesize(s)
        self.assertGreater(np.max(np.abs(y[:SR])), 0.01)
        self.assertLess(max(abs(y[0] - y[-1])), 1e-8)
        np.testing.assert_array_equal(y, synthesize(s)[0])
        s["synth"]["seed"] += 1
        self.assertFalse(np.array_equal(y, synthesize(s)[0]))

    def test_file_bed_crosses_edit_without_restart(self):
        sf.write(self.root / "silence.wav", np.zeros((SR, 2)), SR)
        bed = score({"voice": "kick", "seconds": 0.97})
        spec = {
            "sources": {"silence": {"file": "silence.wav"}, "bed": bed},
            "clips": [{"src": "silence"}] * 2,
            "layers": [{"src": "bed", "fade_in": 0, "fade_out": 0}],
            "fade_in": 0, "fade_out": 0,
        }
        whole, _ = Session(spec, self.root).arrange()
        np.testing.assert_array_equal(whole, synthesize(bed)[0].astype("f"))
        for bad in [{"offset": 1}, {"offset_beats": 1}, {"offset": -1}]:
            spec["layers"] = [{"src": "bed", **bad}]
            with self.assertRaises(ValueError):
                Session(spec, self.root).arrange()

    def test_edited_scores_survive_fresh_export_and_delivery(self):
        first = self.root / "ident"
        args = ["bash", ROOT / "scripts/music", "synth", "ident", first]
        subprocess.run(args, check=True, capture_output=True)
        self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
        recipe = json.loads((first / "recipe.json").read_text())
        self.assertEqual(recipe, bundled("ident"))
        self.assertEqual(sf.info(first / "ident.wav").frames, 8 * SR)
        with (first / "synth-cues.csv").open(newline="") as f:
            marks = list(csv.DictReader(f))
        hit = next(m for m in marks if m["name"] == "Eagle lands")
        self.assertEqual(int(hit["sample"]), 6 * SR)
        report = render(recipe, first, self.root / "again")
        self.assertEqual(report["synth"]["events"], 45)
        self.assertEqual((first / "ident.wav").read_bytes(),
                         (self.root / "again/again.wav").read_bytes())
        self.assertLess(report["mp3"]["true_peak"], 0)

    def test_orbital_score(self):
        source = bundled("orbital")["sources"]["orbital"]
        audio, marks = synthesize(source)
        self.assertEqual(audio.shape, (24 * SR, 2))
        self.assertEqual(len(marks), 494)
        bars = [m for m in marks if m["name"].startswith("Request ")]
        self.assertEqual([m["sample"] for m in bars],
                         [round(SR * (15.39 + 0.072 * i)) for i in range(17)])
        arrival = next(m for m in marks if m["name"] == "First model token")
        self.assertEqual(arrival["sample"], round(9.775 * SR))
        self.assertTrue(0.1 < np.max(np.abs(audio)) < 1)

    def test_hybrid_relocates_recordings_only(self):
        path = ROOT / "examples/synth"
        first = self.root / "blue-hour"
        report = render(bundled("blue-hour"), path, first)
        self.assertEqual([m["at"] for m in report["markers"]], [0, 10, 15, 22.4, 25])
        self.assertEqual(report["seconds"], 30)
        self.assertEqual(report["join_alerts"], [])
        saved = json.loads((first / "recipe.json").read_text())
        sources = saved["sources"]
        self.assertTrue((first / sources["still"]["file"]).is_file())
        self.assertNotIn("file", sources["horizon"])
        render(saved, first, self.root / "blue2")
        self.assertEqual((first / "blue-hour.wav").read_bytes(),
                         (self.root / "blue2/blue2.wav").read_bytes())
