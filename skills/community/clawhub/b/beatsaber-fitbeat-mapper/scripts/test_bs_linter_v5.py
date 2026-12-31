"""
Tests for bs_linter_v5. Run: python scripts/test_bs_linter_v5.py
Each hazard is planted in a clean map, and the linter must name it. The benchmark test
is skipped when benchmarks/ is missing; the audio tests are skipped without ffmpeg.
"""
import os
import shutil
import tempfile
import unittest
import wave

import numpy as np

import bs_linter_v5 as lint
from bs_engine import BeatmapV3, DL, DOWN, DR, LEFT, RIGHT, UL, UP, UR

BPM = 120.0
HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.join(HERE, "benchmarks")


def clean():
    bm = BeatmapV3(BPM, 18.0, -0.5, "ExpertPlus")
    bm.double(4, 1, 0, DOWN, 2, 0, DOWN)
    return bm


def run(bm, **kw):
    return lint.lint_map(bm, 60.0, **kw)


def clicks(path, bpm, offset, seconds=60):
    sr, y, rng = 44100, np.zeros(44100 * seconds), np.random.default_rng(0)
    t = np.arange(int(0.12 * sr)) / sr
    for k in range(int(seconds * bpm / 60) - 1):
        s = int((k * 60 / bpm + offset) * sr)
        if s >= 0:
            z = rng.normal(size=len(t)) * np.exp(-t * 40)
            y[s:s + len(t)] += z[:max(0, len(y) - s)]
    pcm = (y / np.abs(y).max() * 2e4).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


class Hazards(unittest.TestCase):
    def has(self, kind, name, bm, **kw):
        self.assertIn(name, run(bm, **kw)[kind])
        self.assertTrue(run(bm, **kw)[kind][name], f"{name} not caught")

    def hasnt(self, kind, name, bm, **kw):
        self.assertFalse(run(bm, **kw)[kind].get(name), f"{name} false alarm")

    def test_clean_map_has_no_errors(self):
        self.assertEqual(run(clean())["issue_counts"], {})

    def test_off_grid_and_exception(self):
        bm = clean()
        bm.left(10.35, 0, 1, UL)
        self.has("issues", "off_grid", bm)
        self.hasnt("issues", "off_grid", bm, grid_exceptions=[10.35])
        self.hasnt("issues", "off_grid", bm, grid_exceptions=[(10, 11)])

    def test_grid_accepts_real_fractions(self):
        bm = clean()
        for i, b in enumerate((8, 9.25, 10 + 1 / 3, 11.5, 12 + 1 / 6, 14.125)):
            bm.note(b, i % 2, 0 if i % 2 == 0 else 3, 1, UP if i < 2 else DOWN)
        self.hasnt("issues", "off_grid", bm)

    def test_fast_double_directional(self):
        bm = clean()
        bm.left(10, 0, 2, UP)
        bm.left(10.5, 0, 2, UP)
        self.has("issues", "parity_resets", bm)

    def test_slow_reset_is_a_warning_unless_bombs_cue_it(self):
        bm = clean()
        bm.left(10, 0, 0, DOWN)
        bm.left(12, 0, 0, DOWN)
        self.hasnt("issues", "parity_resets", bm)
        self.has("warnings", "uncued_resets", bm)
        bm.bomb(11.25, 0, 0)
        self.hasnt("warnings", "uncued_resets", bm)

    def test_ergonomic_horizontals_are_legal(self):
        bm = clean()                       # right hand: DL, RIGHT, DL, UR, LEFT, UR
        for i, (x, y, d) in enumerate(((1, 0, DL), (3, 1, RIGHT), (1, 0, DL), (3, 2, UR), (2, 0, LEFT), (3, 2, UR))):
            bm.right(10 + i, x, y, d)
        r = run(bm)
        self.assertFalse(r["issues"]["parity_resets"] or r["warnings"]["uncued_resets"])

    def test_shrado_needs_three_lanes(self):
        near, far = clean(), clean()
        for bm, x in ((near, 1), (far, 2)):
            bm.left(10, 0, 0, DL)
            bm.left(10.5, x, 2, UP)
        self.hasnt("warnings", "shrado_angles", near)
        self.has("warnings", "shrado_angles", far)

    def test_crouch_checks_include_corner_crouches(self):
        for wall in ("crouch_gate", "quarter_open_left"):
            bm = clean()
            getattr(bm, wall)(10)
            bm.left(10.25, 0, 2, UP)
            self.has("warnings", "crouch_exit", bm)
            bm = clean()
            bm.left(9.75, 0, 2, UP)
            getattr(bm, wall)(10)
            self.has("issues", "crouch_leadin", bm)

    def test_crouch_density(self):
        bm = clean()
        bm.crouch_gate(10)
        bm.crouch_gate(12)
        self.has("warnings", "crouch_density", bm)

    def test_face_bombs(self):
        bm = clean()
        bm.bomb(10, 1, 1)
        bm.left(10.5, 0, 0, DOWN)
        self.has("warnings", "face_bombs", bm)

    def test_chains(self):
        bm = clean()
        bm.stack(10, 0, 0, DOWN)
        bm.chain(10, 0, 0, 2, DOWN, 0, 0, dur=0.125, add_head=False)
        self.has("issues", "chain_overlap", bm)
        bm = clean()
        bm.chain(10, 0, 0, 2, DOWN, 0, 0, dur=0.5)
        bm.left(10.75, 0, 2, UP)
        self.has("issues", "chain_recovery", bm)

    def test_execution_slam_has_no_chain_overlap(self):
        for use_chain in (True, False):    # an early version stacked a note on the chain head
            bm = clean()
            bm.amaranth_execution_slam(20, 22, use_chain=use_chain)
            self.hasnt("issues", "chain_overlap", bm)

    def test_arc_through_wall(self):
        bm = clean()
        bm.left(9, 0, 2, UP)
        bm.left(11, 0, 0, DOWN)
        bm.arc(9, 0, 0, 2, UP, 11, 0, 0, DOWN)
        bm.dodge_right(10)
        self.has("warnings", "arc_through_wall", bm)

    def test_converging_hands_and_flams(self):
        bm = clean()
        bm.window_diag(10, 0, 0, 0, 2, 2, UR)
        bm.stack(10, 1, 3, UP)
        self.has("warnings", "hands_converge", bm)
        bm = clean()
        bm.left(10, 1, 0, DOWN)
        bm.right(10.125, 2, 0, DOWN)
        self.has("warnings", "flams", bm)

    def test_mirroring_gives_the_same_verdict(self):
        counts = []
        for m in (False, True):
            bm = BeatmapV3(BPM, 18.0, -0.5, "ExpertPlus")
            with bm.mirrored(m):
                for i, (x, y, d) in enumerate(((0, 0, DOWN), (0, 2, UL), (2, 0, DR), (0, 2, UP), (0, 2, UP))):
                    bm.left(8 + i * 0.5, x, y, d)
            counts.append(run(bm)["issue_counts"])
        self.assertEqual(*counts)


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not found")
class Audio(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def path(self, offset, bpm=BPM):
        p = os.path.join(self.dir.name, f"{offset}_{bpm}.wav")
        clicks(p, bpm, offset)
        return p

    def test_reads_known_offsets(self):
        for bpm in (110.0, 125.0, 153.0):
            for off in (-0.054, 0.0, 0.030):
                self.assertAlmostEqual(lint.beat_phase(self.path(off, bpm), bpm)[0], off * 1000, delta=3.0)

    def test_flags_a_late_map_only(self):
        self.assertTrue(run(clean(), audio_path=self.path(-0.054))["issues"]["audio_offset"])
        self.assertIn("late", run(clean(), audio_path=self.path(-0.054))["issues"]["audio_offset"][0])
        self.assertFalse(run(clean(), audio_path=self.path(0.0))["issues"]["audio_offset"])

    def test_flags_wrong_bpm(self):
        r = run(clean(), audio_path=self.path(0.0, 120.3))
        self.assertTrue(r["issues"]["audio_drift"] or r["warnings"]["audio_unclear"])


@unittest.skipUnless(os.path.isdir(BENCH), "benchmarks/ not found")
class HumanMaps(unittest.TestCase):
    def test_most_human_expert_plus_maps_pass_parity_and_grid(self):
        clean_parity = clean_grid = n = 0
        for name in sorted(os.listdir(BENCH)):
            if "drum_go" in name or not os.path.exists(os.path.join(BENCH, name, "ExpertPlusStandard.dat")):
                continue                   # drum_go_dum needs Noodle Extensions
            try:
                reports = dict(lint.lint_folder(os.path.join(BENCH, name), use_audio=False)[0])
            except (KeyError, ValueError):
                continue
            r = reports.get("ExpertPlus")
            if r:
                n += 1
                clean_parity += not r["issues"]["parity_resets"]
                clean_grid += len(r["issues"]["off_grid"]) <= 0.03 * r["notes"]
        self.assertGreater(n, 5)
        self.assertGreaterEqual(clean_parity / n, 0.7)
        self.assertGreaterEqual(clean_grid / n, 0.8)


if __name__ == "__main__":
    unittest.main()
