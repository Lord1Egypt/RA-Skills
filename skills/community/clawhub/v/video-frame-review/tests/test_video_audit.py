"""Offline acceptance checks for the local audit and matched-export comparison."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

AUDIT = Path(__file__).resolve().parents[1] / 'scripts/video_audit.py'


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def clip(self, name, flashes=(), rate=25, frames=75):
        path = self.root / (name + '.mkv')
        data = b''.join(bytes([230 if i in flashes else 24 + i % 5]) * 160 * 90
                        for i in range(frames))
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-s', '160x90',
                        '-pix_fmt', 'gray', '-r', str(rate), '-i', 'pipe:', '-c:v', 'ffv1',
                        str(path)], input=data, check=True)
        return path

    def audit(self, path, *flags, ok=True):
        out = self.root / (path.stem + '-audit')
        result = subprocess.run([sys.executable, str(AUDIT), str(path), '--output', str(out),
                                 *map(str, flags)], capture_output=True, text=True)
        manifest = out / 'audit.json'
        if not ok:
            self.assertNotEqual(result.returncode, 0)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(manifest.read_text())

    def test_playlist_disguised_as_video_is_rejected(self):
        clip = self.clip('sample')
        playlist = self.root / 'playlist.mp4'
        playlist.write_text(f"ffconcat version 1.0\nfile '{clip.name}'\nduration 3\n")
        for script in (AUDIT, AUDIT.with_name('video_frame_review.py')):
            with self.subTest(script=script.name):
                out = self.root / script.stem
                result = subprocess.run([sys.executable, str(script), str(playlist),
                                         '--output', str(out)], capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(out.exists())

    def test_isolated_and_double_pulses(self):
        report = self.audit(self.clip('source', [8, 41, 42]))
        self.assertEqual(report['decoded'], 75)
        self.assertFalse(report['audio_reviewed'])
        self.assertFalse(report['motion_reviewed'])
        self.assertEqual([(e['frame'], e['width'], e['pts']) for e in report['signals']],
                         [(8, 1, .32), (41, 2, 1.64)])
        from PIL import Image
        with Image.open(self.root / 'source-audit' / report['signals'][1]['strip']) as im:
            self.assertEqual(im.width, 4 * 160 + 6)

    def test_straight_cut_and_hold(self):
        r = self.audit(self.clip('cut', range(25, 75)))
        self.assertFalse(r['signals'])
        self.assertEqual(r['holds'][0]['frame'], 25)

    def test_export_diff_and_timebase(self):
        old = self.clip('old', [10, 25, 40])
        new = self.clip('new', [25, 40, 41, 60])
        r = self.audit(new, '--before', old)
        self.assertEqual(r['comparison']['pulses'], dict(added=[60], retained=[25], absent=[10], changed=[40]))
        for different in [self.clip('rate', rate=24), self.clip('short', frames=74)]:
            mismatch = self.audit(different, '--before', old)
            self.assertEqual(mismatch['comparison']['status'], 'unaligned')
            self.assertNotIn('pulses', mismatch['comparison'])

    def test_changed_hold_and_strip_cap(self):
        old = self.clip('hold', range(20, 74))
        new = self.clip('shorter', range(20, 57))
        self.assertEqual(self.audit(new, '--before', old)['comparison']['holds']['changed'], [20])
        events = self.audit(self.clip('busy', range(1, 100, 4), frames=101))['signals']
        self.assertEqual(len(events), 25)
        self.assertEqual(sum(bool(e['strip']) for e in events), 20)

    def test_invalid_and_existing_output(self):
        src = self.clip('short', frames=2)
        self.assertIn('three', self.audit(src, ok=False))
        bad = self.root / 'bad.mp4'
        bad.write_bytes(b'bad')
        self.assertIn('ffprobe', self.audit(bad, ok=False))
        src = self.clip('good')
        self.audit(src)
        self.assertIn('exists', self.audit(src, ok=False))
        self.assertTrue((self.root / 'good-audit/audit.json').exists())


if __name__ == '__main__':
    unittest.main()
