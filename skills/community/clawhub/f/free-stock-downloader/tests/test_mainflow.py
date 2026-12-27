"""Main-flow and regression tests — no network, no API keys.

Run from the skill root:
    python -m unittest discover -s tests -t . -v

Covers: stdout hardening (GBK regression), ffprobe UTF-8 decoding
regression, audit path-repair after a folder move, CLI exit codes,
429/Retry-After download retry, and cross-keyword hardlink reuse.
"""

from __future__ import annotations

import contextlib
import io
import json
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "download_stock.py"
sys.path.insert(0, str(ROOT / "scripts"))

import download_stock as ds  # noqa: E402
import sources  # noqa: E402

JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"0" * 4096


class TestStdioHardening(unittest.TestCase):
    def test_stdout_is_utf8_after_import(self):
        # _safe_stdio() runs at import time; whatever the host locale is
        # (cp936 on Chinese Windows), the script must print in UTF-8.
        self.assertEqual(sys.stdout.encoding.lower().replace("-", ""), "utf8")

    def test_emoji_survives_gbk_stream_after_reconfigure(self):
        # Regression P0-1: a GBK-encoded stream used to raise
        # UnicodeEncodeError on the first emoji (U+1F50E) printed.
        raw = io.BytesIO()
        stream = io.TextIOWrapper(raw, encoding="gbk")
        with contextlib.suppress(Exception):
            stream.reconfigure(encoding="utf-8", errors="replace")
        stream.write("\U0001f50e done\n")
        stream.flush()
        self.assertIn("\U0001f50e".encode("utf-8"), raw.getvalue())


class TestFfprobeUtf8Decoding(unittest.TestCase):
    def _fake_proc(self, filename: str):
        payload = json.dumps(
            {"format": {"filename": filename, "duration": "520.0"},
             "streams": [{"codec_type": "audio"}]},
            ensure_ascii=False).encode("utf-8")

        class FakeProc:
            returncode = 0
            stdout = payload  # bytes, exactly like capture_output=True yields
            stderr = b""

        return FakeProc()

    def test_chinese_filenames_parse(self):
        # Regression P0-2: ffprobe's JSON carries the input filename;
        # text=True misdecoded it via cp936 and broke the JSON for many
        # Chinese paths. The decode must be explicit UTF-8.
        for filename in ("素材\\治愈_吉他\\a.mp3",
                         r"C:\repo\free-stock-downloader（新）\work\a.mp3"):
            with patch("shutil.which", return_value="ffprobe"), \
                 patch("subprocess.run", return_value=self._fake_proc(filename)):
                info, error = ds._ffprobe_info(Path("a.mp3"))
            self.assertIsNone(error, filename)
            self.assertEqual(info.get("duration"), 520.0, filename)


class TestVerifyMediaDowngrade(unittest.TestCase):
    """P0 regression: SKILL.md promises magic-only downgrade when ffprobe is
    absent; the old code deleted valid audio/video as '时长不可读' instead."""

    def _mp3(self, directory: Path) -> Path:
        p = directory / "a.mp3"
        p.write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x00" + b"\x00" * 12000)
        return p

    def test_missing_ffprobe_downgrades_to_magic_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mp3(Path(tmp))
            with patch("shutil.which", return_value=None):
                ok, info = ds.verify_media(p, "music")
            self.assertTrue(ok)
            self.assertEqual(info.get("verification"), "magic-only")

    def test_decode_failure_is_rejected_even_when_ffprobe_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self._mp3(Path(tmp))
            # Decoder exists but returns a non-zero exit → real corruption.
            with patch("shutil.which", return_value="ffprobe"), \
                 patch("subprocess.run", return_value=type(
                     "P", (), {"returncode": 1, "stdout": b"", "stderr": b"bad"})()):
                ok, info = ds.verify_media(p, "music")
            self.assertFalse(ok)
            self.assertIn("ffprobe", info.get("reason", ""))

    def test_too_small_file_still_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "a.mp3"
            p.write_bytes(b"ID3" + b"\x00" * 10)  # < MIN_BYTES['music']
            with patch("shutil.which", return_value=None):
                ok, info = ds.verify_media(p, "music")
            self.assertFalse(ok)
            self.assertIn("过小", info.get("reason", ""))


class TestAuditPathMove(unittest.TestCase):
    def test_moved_folder_repairs_stale_paths(self):
        # P1: entries store absolute paths; moving the output folder must
        # not make the audit report everything missing.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old_home = root / "old"
            kw = root / "new" / "kw"
            kw.mkdir(parents=True)
            asset = kw / "a.jpg"
            asset.write_bytes(JPEG_BYTES)
            prov = kw / "provenance.json"
            prov.write_text(json.dumps({"items": [{
                "file": "a.jpg",
                "path": str(old_home / "kw" / "a.jpg"),
                "type": "image",
                "md5": ds.md5_file(asset),
            }]}), encoding="utf-8")

            report = ds.audit_provenance(kw, prov, verify=False)
            self.assertEqual(report["missing"], [])
            self.assertEqual(report["ok"], 1)
            self.assertEqual(report["fields_fixed"], 1)
            fixed = json.loads(prov.read_text(encoding="utf-8"))["items"][0]
            self.assertEqual(Path(fixed["path"]).name, "a.jpg")
            self.assertTrue(fixed["path"].startswith(str(root / "new")))


class TestCliExitCodes(unittest.TestCase):
    def _run(self, *args: str):
        return sp.run([sys.executable, str(SCRIPT), *args],
                      capture_output=True, timeout=120)

    def test_list_sources_exits_zero(self):
        # Also a live P0-1 regression: the child prints emoji into a pipe
        # whose encoding is the host locale (cp936 here).
        r = self._run("--list-sources")
        self.assertEqual(r.returncode, 0)

    def test_unknown_source_exits_two(self):
        r = self._run("-k", "x", "-s", "nosuchsource")
        self.assertEqual(r.returncode, 2)

    def test_missing_keyword_exits_two(self):
        r = self._run("-t", "image")
        self.assertEqual(r.returncode, 2)

    def test_verify_without_provenance_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self._run("-k", "x", "-o", tmp,
                          "--verify-existing", "--no-verify")
            self.assertEqual(r.returncode, 1)

    def test_verify_ok_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            kwdir = Path(tmp) / "x"
            kwdir.mkdir()
            f = kwdir / "a.jpg"
            f.write_bytes(JPEG_BYTES)
            (kwdir / "provenance.json").write_text(json.dumps({"items": [{
                "file": "a.jpg", "path": str(f), "type": "image",
                "md5": ds.md5_file(f),
            }]}), encoding="utf-8")
            r = self._run("-k", "x", "-o", tmp,
                          "--verify-existing", "--no-verify")
            self.assertEqual(r.returncode, 0)


class TestDownloadRetry(unittest.TestCase):
    def test_429_honours_retry_after_then_succeeds(self):
        import urllib.error

        remaining = bytearray(JPEG_BYTES)

        class Resp:
            def read(self, n: int = -1) -> bytes:
                if n is None or n < 0:
                    chunk, remaining[:] = bytes(remaining), b""
                else:
                    chunk, remaining[:] = bytes(remaining[:n]), remaining[n:]
                return chunk

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        calls = {"n": 0}
        sleeps: list[float] = []

        def fake_urlopen(req, timeout=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise urllib.error.HTTPError(
                    "https://x/y.jpg", 429, "Too Many Requests",
                    {"Retry-After": "1"}, None)
            return Resp()

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "y.jpg"
            with patch("urllib.request.urlopen", side_effect=fake_urlopen), \
                 patch("time.sleep", side_effect=lambda s: sleeps.append(s)):
                ok = ds.download_file("https://x/y.jpg", dest,
                                      retries=1, timeout=30)
            self.assertTrue(ok)
            self.assertTrue(dest.exists())
            self.assertEqual(calls["n"], 2)
            self.assertEqual(sleeps, [1])  # Retry-After honoured, no blind wait


class TestCrossKeywordReuse(unittest.TestCase):
    def _candidate(self, url: str, title: str) -> dict:
        return {"source": "fake", "type": "image", "url": url, "title": title,
                "page": "", "author": "", "license": "CC0",
                "width": 100, "height": 100, "ext": ".jpg"}

    def test_same_url_hardlinked_across_keywords(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            hits = [self._candidate("https://cdn.example/a.jpg", "A")]
            transfers = {"n": 0}

            def fake_download(url, dest, **kwargs):
                transfers["n"] += 1
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(JPEG_BYTES)
                return True

            with patch.object(sources, "search_all", return_value=(hits, [])), \
                 patch.object(ds, "download_file", side_effect=fake_download):
                ds.search_and_download("image", "alpha", out, limit=5,
                                       verify=False)
                self.assertEqual(transfers["n"], 1)
                ds.search_and_download("image", "beta", out, limit=5,
                                       verify=False)
                # Second keyword, same URL: hardlink, no new transfer.
                self.assertEqual(transfers["n"], 1)

            beta = json.loads((out / "beta" / "provenance.json")
                              .read_text(encoding="utf-8"))
            self.assertIn("reused_from", beta["items"][0])
            self.assertTrue((out / "beta" / "fake_A.jpg").exists())


if __name__ == "__main__":
    unittest.main()