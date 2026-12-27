"""End-to-end preview checks on temporary synthetic media only."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "prepare_previews.py"
if not SCRIPT.is_file():
    SCRIPT = ROOT / "tools" / "prepare_previews.py"
FF = os.getenv("FFMPEG") or shutil.which("ffmpeg")
PROBE = os.getenv("FFPROBE") or shutil.which("ffprobe")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@unittest.skipUnless(FF and PROBE, "Set FFMPEG and FFPROBE to local binaries")
class PreviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = self.root / "plan.json"
        self.out = self.root / "review" / "out.json"
        self.cache = self.root / "cache"
        self.video = self.root / "silent.mp4"
        self.tone = self.root / "tone.wav"
        self.photo = self.root / "still.png"
        self.ff("-f", "lavfi", "-i", "testsrc2=size=120x90:rate=30:duration=2",
                "-c:v", "libx264", "-an", self.video)
        self.ff("-f", "lavfi", "-i", "sine=frequency=880:duration=2", self.tone)
        self.picture("red")
        self.clips = [
            {"id": "A", "kind": "video", "asset_id": "V", "source": self.video.name,
             "source_in": 0, "source_out": 1, "speed": 1,
             "audio_source": {"asset_id": "T", "source": self.tone.name, "source_in": 0.5,
                              "source_out": 1.5, "speed": 1}},
            {"id": "B", "kind": "video", "asset_id": "V", "source": self.video.name,
             "source_in": 0.5, "source_out": 1.5, "speed": 2},
            {"id": "C", "kind": "photo", "asset_id": "P", "source": self.photo.name, "duration": 2},
        ]
        self.data = {"beats": [{"id": "s", "selected": ["A", "B", "C"]}], "candidates": self.clips}

    def ff(self, *args):
        subprocess.run([FF, "-v", "error", "-nostdin", "-y", *args], check=True, timeout=30)

    def picture(self, color):
        self.ff("-f", "lavfi", "-i", f"color={color}:s=96x96", "-frames:v", "1", self.photo)

    def build(self, *params, fail=False):
        self.plan.write_text(json.dumps(self.data), encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.plan), str(self.out),
                                 "--ffmpeg", FF, "--ffprobe", PROBE, "--cache", str(self.cache),
                                 "--replace", *params], capture_output=True, timeout=60)
        if fail:
            self.assertNotEqual(result.returncode, 0)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        self.built = json.loads(self.out.read_text(encoding="utf-8"))
        return json.loads(result.stdout)["rebuilt"]

    def media(self, i, field="preview"):
        return self.out.parent / self.built["candidates"][i][field]

    def streams(self, i):
        return json.loads(subprocess.check_output(
            [PROBE, "-v", "error", "-show_entries", "stream=codec_type,duration",
             "-of", "json", self.media(i)]))["streams"]

    def test_cached_selection_and_independent_sound(self):
        self.assertEqual(self.build(), ["A", "B", "C"])
        self.assertEqual([s["codec_type"] for s in self.streams(0)], ["video", "audio"])
        video = self.streams(1)
        self.assertEqual(len(video), 1)
        self.assertAlmostEqual(float(video[0]["duration"]), 1, places=2)
        self.data["beats"][0]["narration"] = "new text"
        self.assertEqual(self.build(), [])
        old = self.media(0)
        self.clips[0]["audio_source"].update(source_in=1, source_out=2)
        self.assertEqual(self.build(), ["A"])
        self.assertNotEqual(old, self.media(0))
        self.assertTrue(old.is_file())
        self.clips[0].update(source_in=0.25, source_out=1.25)
        self.assertEqual(self.build(), ["A"])
        self.media(1).write_bytes(b"broken")
        self.assertEqual(self.build(), ["B"])
        self.picture("green")
        self.assertEqual(self.build(), ["C"])
        self.clips[0].update(speed=2)
        self.build(fail=True)
        self.clips[0]["audio_source"].update(source_out=1.5)
        self.assertEqual(self.build(), ["A"])

    def test_filter_pin_and_no_fallback(self):
        pins = self.root / "pins.json"
        pins.write_text(json.dumps({"P": sha(self.photo)}), encoding="utf-8")
        self.clips[0]["source"] = self.clips[1]["source"] = "missing.mp4"
        params = ["--pins", pins, "--require-pins", "--ids", "C"]
        self.assertEqual(self.build(*params), ["C"])
        self.assertEqual(self.built["beats"][0]["selected"], ["C"])
        self.assertEqual(len(self.built["candidates"]), 1)
        original_output = sha(self.out)
        self.picture("blue")
        self.build(*params, fail=True)
        self.assertEqual(original_output, sha(self.out))
        self.photo.unlink()
        self.build(*params, fail=True)
        self.assertEqual(original_output, sha(self.out))

    def test_proxy_missing_audio_retry(self):
        proxies = self.root / "proxies.json"
        proxies.write_text(json.dumps({"T": self.video.name}), encoding="utf-8")
        self.build("--ids", "A", "--proxies", proxies, fail=True)
        self.assertFalse(self.out.exists())
        proxies.write_text(json.dumps({"T": self.tone.name}), encoding="utf-8")
        self.assertEqual(self.build("--ids", "A", "--proxies", proxies), ["A"])
        self.assertEqual(self.build("--ids", "A", "--proxies", proxies), [])


if __name__ == "__main__":
    unittest.main()
