"""Offline parser tests — no network, no API keys.

Run from the skill root:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import download_stock as ds  # noqa: E402
import sources  # noqa: E402
from sources import base, bing, commons, freesound, mixkit, pixabay, so360  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class TestFreesound(unittest.TestCase):
    def test_parses_multiline_cards_and_skips_incomplete(self):
        # Real markup puts the tag on several lines and one card may lack
        # data-mp3; both used to break the parser.
        with patch("sources.freesound.http_text", return_value=fixture("freesound.html")):
            hits = freesound.search("rain", 5, "music")
        self.assertEqual(len(hits), 2)
        self.assertEqual(hits[0]["title"], "Cinematic Ambient ,Bart.wav")
        self.assertEqual(hits[1]["title"], "Rain & Thunder")  # entity decoded
        self.assertEqual(hits[1]["author"], "acclivity")
        self.assertEqual(hits[1]["page"],
                         "https://freesound.org/people/acclivity/sounds/52037/")
        self.assertTrue(hits[0]["url"].endswith("-lq.mp3"))
        self.assertIn("CC0", hits[0]["license"])

    def test_limit_is_respected(self):
        with patch("sources.freesound.http_text", return_value=fixture("freesound.html")):
            hits = freesound.search("rain", 1, "music")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["author"], "BassmanJourney")

    def test_cc0_filter_is_requested_first(self):
        calls: list[str] = []

        def fake(url, **kwargs):
            calls.append(url)
            return fixture("freesound.html")

        with patch("sources.freesound.http_text", side_effect=fake):
            freesound.search("rain", 2, "music")
        self.assertEqual(len(calls), 1)  # CC0 pass succeeded, no fallback
        self.assertIn("f=license", calls[0])

    def test_fallback_reads_license_per_page(self):
        calls: list[str] = []

        def fake(url, **kwargs):
            calls.append(url)
            if "/search/" in url and "f=license" in url:
                return "<html>no results</html>"
            if "/search/" in url:
                return fixture("freesound.html")
            return fixture("freesound_sound_page.html")

        with patch("sources.freesound.http_text", side_effect=fake):
            hits = freesound.search("rain", 1, "music")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["license"], "CC BY 4.0")
        self.assertIn("f=license", calls[0])
        self.assertNotIn("f=license", calls[1])
        self.assertTrue(any("/sounds/" in url for url in calls[2:]))

    def test_license_mapping(self):
        cases = {
            ("publicdomain/zero", "1.0"): "CC0",
            ("licenses/by", "4.0"): "CC BY 4.0",
            ("licenses/by-sa", "4.0"): "CC BY-SA 4.0",
            ("licenses/by-nc", "4.0"): "禁止商用",
            ("licenses/by-nd", "4.0"): "禁止演绎",
        }
        for (path, version), expected in cases.items():
            self.assertIn(expected, freesound._cc_name(path, version))

    def test_license_page_failures_are_labelled(self):
        with patch("sources.freesound.http_text", side_effect=base.SourceError("blocked")):
            self.assertIn("未能读取", freesound._license_from_page("https://freesound.org/x"))
        with patch("sources.freesound.http_text", return_value="<html>no cc link</html>"):
            self.assertIn("unknown", freesound._license_from_page("https://freesound.org/x"))

    def test_other_types_return_empty(self):
        self.assertEqual(freesound.search("rain", 5, "image"), [])


class TestPixabayMusic(unittest.TestCase):
    def test_payload_parsing(self):
        data = json.loads(fixture("pixabay_bootstrap.json"))
        hits = pixabay._tracks_from_payload(data, 5)
        self.assertEqual(len(hits), 2)
        self.assertEqual(hits[0]["title"], "Soft Ambient")
        self.assertEqual(hits[0]["author"], "Sub_Clair")
        self.assertEqual(hits[0]["page"],
                         "https://pixabay.com/music/ambient-soft-ambient-634887/")
        self.assertTrue(hits[0]["url"].startswith("https://cdn.pixabay.com/audio/"))

    def test_browser_can_be_disabled(self):
        old = os.environ.get("FSD_DISABLE_BROWSER")
        os.environ["FSD_DISABLE_BROWSER"] = "1"
        try:
            self.assertFalse(pixabay.available_for("music"))
        finally:
            if old is None:
                os.environ.pop("FSD_DISABLE_BROWSER", None)
            else:
                os.environ["FSD_DISABLE_BROWSER"] = old


class TestHttpLayer(unittest.TestCase):
    """P0 regression: configurable UA, 429/503 backoff, 4xx fail-fast,
    and Commons mirror fallback for restricted networks."""

    def _http_error(self, code, headers=None):
        import urllib.error
        return urllib.error.HTTPError("https://x/w/api.php", code, "err",
                                      headers or {}, None)

    def test_ua_env_override_and_contact(self):
        old_ua = os.environ.get("FSD_UA")
        old_ct = os.environ.get("FSD_CONTACT")
        try:
            os.environ.pop("FSD_UA", None)
            os.environ.pop("FSD_CONTACT", None)
            self.assertIn("FreeStockDownloader/1.1", base.get_ua())
            os.environ["FSD_CONTACT"] = "me@example.com"
            self.assertIn("me@example.com", base.get_ua())
            os.environ["FSD_UA"] = "MyAgent/2.0 (contact: me@example.com)"
            self.assertEqual(base.get_ua(), "MyAgent/2.0 (contact: me@example.com)")
        finally:
            for k, v in (("FSD_UA", old_ua), ("FSD_CONTACT", old_ct)):
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_429_retries_then_succeeds(self):
        calls = {"n": 0}

        def fake_urlopen(req, timeout=None):
            calls["n"] += 1
            if calls["n"] == 1:
                raise self._http_error(429, {"Retry-After": "0"})
            return type("R", (), {
                "read": lambda self: b"{}",
                "headers": {},
                "__enter__": lambda self: self,
                "__exit__": lambda self, *a: False,
            })()

        with patch("urllib.request.urlopen", side_effect=fake_urlopen), \
             patch("time.sleep"):
            data = base.http_get("https://x/w/api.php", retries=2)
        self.assertEqual(data, b"{}")
        self.assertEqual(calls["n"], 2)

    def test_403_fails_fast_with_actionable_error(self):
        with patch("urllib.request.urlopen",
                   side_effect=self._http_error(403)):
            with self.assertRaises(base.SourceError) as ctx:
                base.http_get("https://commons.wikimedia.org/w/api.php", retries=3)
        self.assertIn("FSD_UA", str(ctx.exception))

    def test_commons_mirror_fallback(self):
        old = os.environ.get("FSD_COMMONS_MIRROR")
        try:
            os.environ["FSD_COMMONS_MIRROR"] = "https://mirror.example/w/api.php"
            urls = commons._api_urls()
            self.assertEqual(urls[0], "https://commons.wikimedia.org/w/api.php")
            self.assertEqual(urls[1], "https://mirror.example/w/api.php")
            calls = {"n": 0}

            def fake_http_json(url, **kwargs):
                calls["n"] += 1
                if "mirror" in url:
                    return {"query": {"pages": {}}}
                raise base.SourceError("HTTP 403 blocked")

            with patch("sources.commons.http_json", side_effect=fake_http_json):
                commons._api_json("action=query&format=json")
            self.assertEqual(calls["n"], 2)
        finally:
            if old is None:
                os.environ.pop("FSD_COMMONS_MIRROR", None)
            else:
                os.environ["FSD_COMMONS_MIRROR"] = old


class TestRegistry(unittest.TestCase):
    def test_every_source_exposes_the_contract(self):
        for name, module in sources.MODULES.items():
            self.assertTrue(callable(getattr(module, "search", None)), name)
            self.assertTrue(callable(getattr(module, "available", None)), name)
            self.assertTrue(module.TYPES, name)
            self.assertIn(name, sources.names())


class TestSo360(unittest.TestCase):
    def test_parses_list_and_skips_empty_url(self):
        with patch("sources.so360.http_json",
                   return_value=json.loads(fixture("so360.json"))):
            hits = so360.search("池州平天湖", 5, "image")
        self.assertEqual(len(hits), 2)
        self.assertEqual(hits[0]["source"], "so360")
        self.assertTrue(hits[0]["license"].startswith("unknown"))
        self.assertEqual(hits[0]["width"], 1305)
        # HTML entities in the page link must be decoded.
        self.assertEqual(hits[1]["page"],
                         "https://mbd.baidu.com/newspage?nid=1&from=homepage")

    def test_returns_nothing_for_other_types(self):
        self.assertEqual(so360.search("x", 5, "video"), [])


class TestCommons(unittest.TestCase):
    def test_uses_thumburl_and_filters_non_media(self):
        with patch("sources.commons.http_json",
                   return_value=json.loads(fixture("commons_image.json"))):
            hits = commons.search("Pingtian Lake", 5, "image")
        self.assertEqual(len(hits), 1)  # the PDF is filtered by mime
        self.assertIn("/thumb/", hits[0]["url"])
        self.assertEqual(hits[0]["author"], "William Ng")
        self.assertEqual(hits[0]["license"], "CC BY-SA 4.0")

    def test_resolve_turns_page_into_direct_url(self):
        item = {
            "source": "commons",
            "type": "image",
            "url": "https://commons.wikimedia.org/wiki/File%3ALianhuatai_Pingtian_Lake.jpg",
            "page": "https://commons.wikimedia.org/wiki/File%3ALianhuatai_Pingtian_Lake.jpg",
            "needs_resolve": True,
        }
        with patch("sources.commons.http_json",
                   return_value=json.loads(fixture("commons_resolve.json"))):
            merged = sources.resolve_item(item)
        self.assertIsNotNone(merged)
        self.assertIn("/thumb/", merged["url"])
        self.assertFalse(merged["needs_resolve"])
        self.assertEqual(merged["width"], 1439)
        # The original page is kept for provenance.
        self.assertEqual(merged["page"], item["page"])

    def test_resolve_returns_none_on_empty_page(self):
        with patch("sources.commons.http_json",
                   return_value={"query": {"pages": {}}}):
            self.assertIsNone(commons.resolve(
                {"type": "image", "page": "https://commons.wikimedia.org/wiki/File%3AX.jpg"}))


class TestBing(unittest.TestCase):
    def test_parses_json_blobs_and_drops_aggregator_junk(self):
        with patch("sources.bing.http_text", return_value=fixture("bing.html")):
            hits = bing.search("ocean waves", 5, "image")
        self.assertEqual(len(hits), 1)
        self.assertIn("ocean-waves-sunset", hits[0]["url"])
        self.assertEqual(hits[0]["title"], "Ocean Waves at Sunset")
        self.assertTrue(hits[0]["license"].startswith("unknown"))


class TestMixkit(unittest.TestCase):
    def test_pairs_titles_with_mp3_urls(self):
        with patch("sources.mixkit.http_text", return_value=fixture("mixkit.html")):
            hits = mixkit.search("治愈 吉他", 5, "music")
        self.assertEqual([h["title"] for h in hits], ["Beautiful Dream", "Tears of Joy"])
        self.assertEqual(hits[0]["url"], "https://assets.mixkit.co/music/493/493.mp3")

    def test_unknown_genre_falls_back_to_default(self):
        with patch("sources.mixkit.http_text", return_value=fixture("mixkit.html")):
            hits = mixkit.search("城市夜景", 1, "music")
        self.assertEqual(len(hits), 1)


class TestRelevance(unittest.TestCase):
    def test_cjk_bigrams(self):
        tokens = base.keyword_tokens("池州平天湖 风景")
        self.assertIn("平天", tokens[1])
        self.assertTrue(base.is_relevant("安徽池州：平天湖景美如画", tokens))
        self.assertFalse(base.is_relevant("今日要闻", tokens))

    def test_latin_words(self):
        tokens = base.keyword_tokens("ocean waves")
        self.assertTrue(base.is_relevant("Ocean Waves at Sunset", tokens))
        self.assertFalse(base.is_relevant("今日要闻", tokens))


class TestQualityFilters(unittest.TestCase):
    def test_min_width(self):
        self.assertEqual(ds.quality_issue(960, 1280, None, 1200, "any", 0),
                         "宽度 960 < 1200")
        self.assertEqual(ds.quality_issue(1305, 734, None, 1200, "any", 0), "")

    def test_orientation(self):
        self.assertIn("方向不符", ds.quality_issue(1305, 734, None, 0, "portrait", 0))
        self.assertEqual(ds.quality_issue(1920, 1080, None, 0, "landscape", 0), "")
        self.assertEqual(ds.quality_issue(1080, 1080, None, 0, "square", 0), "")

    def test_min_duration(self):
        self.assertIn("时长", ds.quality_issue(1920, 1080, 97.0, 0, "any", 200))
        self.assertEqual(ds.quality_issue(1920, 1080, 201.0, 0, "any", 200), "")


class TestProvenanceAudit(unittest.TestCase):
    def test_missing_then_prune(self):
        with tempfile.TemporaryDirectory() as tmp:
            keyword_dir = Path(tmp) / "kw"
            keyword_dir.mkdir()
            asset = keyword_dir / "a.jpg"
            asset.write_bytes(b"\xff\xd8\xff" + b"0" * 4096)
            prov = keyword_dir / "provenance.json"
            prov.write_text(json.dumps({
                "items": [{"file": "a.jpg", "path": str(asset), "type": "image",
                           "md5": ds.md5_file(asset)}]
            }), encoding="utf-8")

            report = ds.audit_provenance(keyword_dir, prov, verify=False)
            self.assertEqual((report["checked"], report["ok"]), (1, 1))

            asset.unlink()
            report = ds.audit_provenance(keyword_dir, prov, verify=False)
            self.assertEqual(report["missing"], ["a.jpg"])

            report = ds.audit_provenance(keyword_dir, prov, verify=False, prune=True)
            self.assertEqual(report["pruned"], 1)
            remaining = json.loads(prov.read_text(encoding="utf-8"))["items"]
            self.assertEqual(remaining, [])


class TestDoubleEncodingGuard(unittest.TestCase):
    """v1.0.2: 审核指出括号文件名被拼成双重编码缩略图 URL 导致 404。"""

    def test_parentheses_filename_not_double_encoded(self):
        # API 返回的 URL 里文件名是 %28/%29 编码形式
        original = ("https://upload.wikimedia.org/wikipedia/commons/9/9d/"
                    "Cat_%28playing%29.jpg")
        out = commons._thumb_url(original)
        self.assertIsNotNone(out)
        self.assertIn("Cat_%28playing%29.jpg", out)
        self.assertNotIn("%2528", out)  # 双重编码会被这里抓到
        self.assertNotIn("%2529", out)

    def test_encoded_and_raw_filenames_produce_same_url(self):
        raw = "https://upload.wikimedia.org/wikipedia/commons/9/9d/Cat_(playing).jpg"
        encoded = ("https://upload.wikimedia.org/wikipedia/commons/9/9d/"
                   "Cat_%28playing%29.jpg")
        self.assertEqual(commons._thumb_url(raw), commons._thumb_url(encoded))


class TestSo360BadPayload(unittest.TestCase):
    """v1.0.2: 360 返回非 JSON 时应给可操作 SourceError，不是裸 JSONDecodeError。"""

    def test_non_json_raises_source_error_with_hint(self):
        with patch("sources.so360.http_json",
                   side_effect=json.JSONDecodeError("Expecting value", "<html>", 0)):
            with self.assertRaises(base.SourceError) as ctx:
                so360.search("池州", 5, "image")
        self.assertIn("--source commons", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
