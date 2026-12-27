"""Regression checks for command limits and streaming AAC packet evidence."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from render_timeline import FrameIO, PacketDigest, TimelineError, run, stop_process


def child(code):
    return [sys.executable, "-B", "-c", code]


def evidence(blob, step):
    sink = PacketDigest()
    for offset in range(0, len(blob), step):
        sink.feed(blob[offset:offset + step])
    return sink.finish()


class BudgetTests(unittest.TestCase):
    def test_timeout(self):
        start = time.monotonic()
        with self.assertRaisesRegex(TimelineError, "timed out"):
            run(child("import time; time.sleep(12)"), timeout=0.4)
        self.assertLess(time.monotonic() - start, 8)

    def test_side_channel_tail(self):
        with self.assertRaises(TimelineError) as cm:
            run(child("import sys; sys.stderr.write('x' * 400000 + 'LAST'); sys.exit(3)"))
        self.assertTrue(str(cm.exception).endswith("LAST"))
        self.assertLessEqual(len(str(cm.exception)), 5000)

    def test_output_limit(self):
        code = child("import sys; sys.stdout.buffer.write(b'a' * 100000)")
        self.assertEqual(len(run(code, limit=100000)), 100000)
        with self.assertRaisesRegex(TimelineError, "size limit"):
            run(code, limit=99999)

    def test_blocked_read(self):
        proc = subprocess.Popen(child("import time; time.sleep(12)"), stdout=subprocess.PIPE)
        try:
            with FrameIO(timeout=0.5) as watch, self.assertRaisesRegex(TimelineError, "pipe timed out"):
                watch.call(proc, proc.stdout.read, 1)
        finally:
            stop_process(proc)
        self.assertIsNotNone(proc.returncode)

    def test_blocked_write(self):
        proc = subprocess.Popen(child("import time; time.sleep(12)"), stdin=subprocess.PIPE)
        try:
            with FrameIO(timeout=0.5) as watch, self.assertRaisesRegex(TimelineError, "pipe timed out"):
                watch.call(proc, proc.stdin.write, bytes(4 * 1024 * 1024))
        finally:
            stop_process(proc)
        self.assertIsNotNone(proc.returncode)

    def test_progress_keeps_working(self):
        proc = subprocess.Popen(child("import sys; sys.stdout.buffer.write(b'1234')"),
                                stdout=subprocess.PIPE)
        try:
            with FrameIO(timeout=0.5) as watch:
                # No pipe operation is pending during a processing pause.
                time.sleep(0.6)
                self.assertEqual(watch.call(proc, proc.stdout.read, 4), b"1234")
        finally:
            stop_process(proc)


class EvidenceTests(unittest.TestCase):
    packet = {"pts_time": "-0.012", "dts_time": "-0.012", "duration_time": "0.021333",
              "size": "283", "data_hash": "SHA256:example", "side_data_list": [
                  {"side_data_type": '测试 " } ]', "skip_samples": 1024}]}

    def test_arbitrary_chunks(self):
        items = [self.packet, dict(self.packet, pts_time="0.001")]
        expected = hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()
        for indent in (None, 4):
            blob = json.dumps({"packets": items}, indent=indent, ensure_ascii=False).encode()
            for step in (1, 7, 65536):
                self.assertEqual(evidence(blob, step), (len(items), expected))

    def test_invalid_arrays(self):
        obj = json.dumps(self.packet).encode()
        for bad in (obj + obj, obj + b",", b"," + obj, obj + b",," + obj, b"", b"{}"):
            with self.subTest(sample=bad[:20]), self.assertRaises(TimelineError):
                evidence(b'{"packets":[' + bad + b']}', 7)
        for tail in (b"", b"]", b"]} extra"):
            with self.assertRaises(TimelineError):
                evidence(b'{"packets":[' + obj + tail, 7)

    def test_budget(self):
        with self.assertRaisesRegex(TimelineError, "Oversized"):
            evidence(b'{"packets":[{"pts_time":"' + b"b" * (1024 * 1024), 65536)

    def test_different_side_data(self):
        def check(n):
            sample = dict(self.packet, side_data_list=[{"skip_samples": n}])
            return evidence(json.dumps({"packets": [sample]}).encode(), 8)
        self.assertNotEqual(check(1024), check(512))


if __name__ == "__main__":
    unittest.main()
