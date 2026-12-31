import contextlib
import importlib.util
import io
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "aigc_check.py"
SPEC = importlib.util.spec_from_file_location("aigc_check", SCRIPT_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "aigc"
TEXT = "他把茶碗推过去，指节在案上轻轻一叩。\n\n夜色像被谁拧了一把，浓得化不开。\n"


def body(softmax, ratio=None, segments=None):
    ratio = ratio or {"0": 0.98, "1": 0.01, "2": 0.01}
    return {
        "status": "success",
        "softmax_confidence": softmax,
        "ratio_confidence": max(ratio.values()) if ratio else 0,
        "labels_ratio": ratio,
        "segment_labels": segments or [],
        "msg": "",
        "makers_models_usage": {"total_tokens": 40},
    }


class FakeZhuque(BaseHTTPRequestHandler):
    server_version = "fake-zhuque"

    def log_message(self, *args):
        return

    def do_POST(self):
        meta = self.server.meta
        length = int(self.headers.get("Content-Length") or 0)
        meta["payloads"].append(json.loads(self.rfile.read(length).decode("utf-8")))
        meta["requests"].append(
            {"path": self.path, "authorization": self.headers.get("Authorization")}
        )
        data = json.dumps(meta["body"], ensure_ascii=False).encode("utf-8")
        self.send_response(meta["status"])
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = MODULE.main(argv)
    return code, out.getvalue(), err.getvalue()


class AigcCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeZhuque)
        cls.server.meta = {"body": body(0.10), "status": 200, "requests": [], "payloads": []}
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.endpoint = "http://127.0.0.1:{}/v1/providers/zhuque-text/classify".format(
            cls.server.server_address[1]
        )

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.server.meta.update({"body": body(0.10), "status": 200, "requests": [], "payloads": []})

    def tearDown(self):
        self.tmp.cleanup()

    # ---------------------------------------------------------------- helpers

    def project(self, *, mode="advisory", configured=True, sample="every_chapter",
                thresholds=None, cred_mode=0o600, disabled=False, state_version=1,
                project_root=None, text=TEXT, extra_chapters=()):
        root = Path(self.tmp.name).resolve()
        state_dir = root / ".novelforge" / "state"
        state_dir.mkdir(parents=True, exist_ok=True)
        (state_dir / "project.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "engine": "jin-yong",
                    "aigc_check": {
                        "mode": mode,
                        "on_missing": "skip",
                        "sample": sample,
                        "thresholds": thresholds or {},
                        "retries": 0,
                        "timeout": 5,
                        "max_chars": 5000,
                    },
                }
            ),
            encoding="utf-8",
        )
        chapters = root / "chapters"
        chapters.mkdir(exist_ok=True)
        chapter = chapters / "v01-c01.md"
        chapter.write_text(text, encoding="utf-8")
        for name in extra_chapters:
            (chapters / name).write_text(text, encoding="utf-8")
        if configured:
            aigc = root / ".novelforge" / "aigc"
            aigc.mkdir(parents=True, exist_ok=True)
            credentials = aigc / "credentials.json"
            credentials.write_text(json.dumps({"schema": 1, "api_key": "mk-test-123456"}), encoding="utf-8")
            credentials.chmod(cred_mode)
            (aigc / "state.json").write_text(
                json.dumps(
                    {
                        "schema": 1,
                        "state_version": state_version,
                        "provider": MODULE.PROVIDER,
                        "endpoint": self.endpoint,
                        "project_root": project_root if project_root is not None else str(root),
                        "configured": True,
                        "key_source": "file",
                        "disabled_at": "2026-01-01T00:00:00Z" if disabled else None,
                        "usage": {"month": "2026-01", "total_tokens": 0},
                    }
                ),
                encoding="utf-8",
            )
        return root, chapter

    def evidence_file(self, root, chapter="v01-c01"):
        return MODULE.evidence_path(root, chapter)

    # ----------------------------------------------------------- verdict levels

    def test_pass_level_writes_evidence(self):
        root, chapter = self.project()
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["verdict"], "PASS")
        self.assertTrue(self.evidence_file(root).is_file())

    def test_warning_level_keeps_gate_open(self):
        self.server.meta["body"] = body(0.71, {"0": 0.66, "1": 0.05, "2": 0.29})
        root, chapter = self.project()
        code, out, _err = run(["check", str(chapter), "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["verdict"], "WARNING")

    def test_fail_level_is_advisory_by_default(self):
        self.server.meta["body"] = body(0.95, {"0": 0.02, "1": 0.05, "2": 0.93})
        _root, chapter = self.project()
        code, out, _err = run(["check", str(chapter), "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["verdict"], "FAIL")

    def test_fail_level_closes_gate_in_blocking_mode(self):
        self.server.meta["body"] = body(0.95, {"0": 0.02, "1": 0.05, "2": 0.93})
        _root, chapter = self.project(mode="blocking")
        code, out, _err = run(["check", str(chapter), "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(payload["status"], "FAIL")

    def test_threshold_boundaries(self):
        cases = [
            (0.599, 0.10, "PASS"),
            (0.600, 0.10, "WARNING"),
            (0.799, 0.10, "WARNING"),
            (0.800, 0.10, "FAIL"),
            (0.10, 0.199, "PASS"),
            (0.10, 0.200, "WARNING"),
            (0.10, 0.499, "WARNING"),
            (0.10, 0.500, "FAIL"),
        ]
        for softmax, share, expected in cases:
            with self.subTest(softmax=softmax, share=share):
                self.assertEqual(MODULE.judge({"softmax": softmax, "ai_share": share}), expected)

    def test_gate_status_only_blocks_in_blocking_mode(self):
        self.assertEqual(MODULE.gate_status("FAIL", "advisory"), "PASS")
        self.assertEqual(MODULE.gate_status("FAIL", "blocking"), "FAIL")
        self.assertEqual(MODULE.gate_status("WARNING", "blocking"), "PASS")

    # ------------------------------------------------------- skipped reasons

    def test_skipped_not_configured_sends_no_request(self):
        root, chapter = self.project(configured=False)
        code, out, err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["status"], "SKIPPED")
        self.assertEqual(json.loads(out)["reason"], "not_configured")
        self.assertEqual(self.server.meta["requests"], [])
        self.assertFalse(self.evidence_file(root).exists())
        self.assertIn(MODULE.SETUP_HINT, err)

    def test_skipped_when_disabled(self):
        root, chapter = self.project(disabled=True)
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["reason"], "disabled")
        self.assertEqual(self.server.meta["requests"], [])
        self.assertFalse(self.evidence_file(root).exists())

    def test_skipped_state_outdated(self):
        _root, chapter = self.project(state_version=99)
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["reason"], "state_outdated")
        self.assertEqual(self.server.meta["requests"], [])

    def test_skipped_state_foreign(self):
        _root, chapter = self.project(project_root="/elsewhere")
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["reason"], "state_foreign")
        self.assertEqual(self.server.meta["requests"], [])

    def test_skipped_not_initialized(self):
        root = Path(self.tmp.name).resolve()
        chapter = root / "chapters" / "v01-c01.md"
        chapter.parent.mkdir(parents=True, exist_ok=True)
        chapter.write_text(TEXT, encoding="utf-8")
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["reason"], "not_initialized")
        self.assertEqual(self.server.meta["requests"], [])

    def test_skipped_insecure_credentials(self):
        _root, chapter = self.project(cred_mode=0o644)
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["reason"], "insecure_permissions")
        self.assertEqual(self.server.meta["requests"], [])

    def test_skipped_sample_miss(self):
        _root, chapter = self.project(sample="every_n:3", extra_chapters=("v01-c02.md",))
        target = chapter.parent / "v01-c02.md"
        code, out, _err = run(["check", str(target), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["reason"], "sample_miss")
        self.assertEqual(self.server.meta["requests"], [])

    # ---------------------------------------------------------- failures

    def test_unavailable_on_rate_limit(self):
        self.server.meta["status"] = 429
        root, chapter = self.project()
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["status"], "UNAVAILABLE")
        self.assertFalse(self.evidence_file(root).exists())

    def test_error_on_invalid_key(self):
        self.server.meta["status"] = 401
        root, chapter = self.project()
        code, out, _err = run(["check", str(chapter), "--json"])
        payload = json.loads(out)
        self.assertEqual(code, 2)
        self.assertEqual(payload["status"], "ERROR")
        self.assertIn("1–2 分钟", payload["reason"])
        self.assertFalse(self.evidence_file(root).exists())

    def test_error_on_unsuccessful_inference_status(self):
        self.server.meta["body"] = {"status": "failed", "msg": "boom"}
        _root, chapter = self.project()
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["status"], "ERROR")

    # ------------------------------------------------------------- cache

    def test_second_run_uses_cache_without_extra_request(self):
        _root, chapter = self.project()
        run(["check", str(chapter), "--json"])
        self.assertEqual(len(self.server.meta["requests"]), 1)
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["source"], "cache")
        self.assertEqual(len(self.server.meta["requests"]), 1)

    def test_edited_chapter_invalidates_cache(self):
        _root, chapter = self.project()
        run(["check", str(chapter), "--json"])
        chapter.write_text(TEXT + "他又坐了回去。\n", encoding="utf-8")
        run(["check", str(chapter), "--json"])
        self.assertEqual(len(self.server.meta["requests"]), 2)

    def test_rejudge_never_touches_network(self):
        _root, chapter = self.project()
        run(["check", str(chapter), "--json"])
        self.assertEqual(len(self.server.meta["requests"]), 1)
        project_file = chapter.parents[1] / ".novelforge" / "state" / "project.json"
        document = json.loads(project_file.read_text(encoding="utf-8"))
        document["aigc_check"]["thresholds"] = {"fail_softmax": 0.05, "warn_softmax": 0.04}
        project_file.write_text(json.dumps(document), encoding="utf-8")
        code, out, _err = run(["rejudge", str(chapter), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["verdict"], "FAIL")
        self.assertEqual(len(self.server.meta["requests"]), 1)

    # ----------------------------------------------------------- pure units

    def test_flag_positions_map_to_source_lines(self):
        segments = [
            {"text": "他把茶碗推过去，指节在案上轻轻一叩。", "label": 0, "conf": 0.12,
             "order": 1, "position": [0, 18]},
            {"text": "夜色像被谁拧了一把，浓得化不开。", "label": 2, "conf": 0.83,
             "order": 2, "position": [20, 16]},
        ]
        derived = MODULE.derive(
            [{"body": body(0.83, {"0": 0.5, "1": 0.0, "2": 0.5}, segments), "offset": 0, "length": len(TEXT)}],
            TEXT,
        )
        self.assertEqual([item["line"] for item in derived["flagged_segments"]], [3])
        self.assertTrue(derived["flagged_segments"][0]["excerpt"].startswith("夜色"))
        self.assertAlmostEqual(derived["softmax"], 0.83, places=4)

    def test_position_second_value_is_length_not_end(self):
        """position = [start, length]；文档示例 [0,11] 两种语义切片相同，无法区分。"""
        text = "甲" * 60 + "乙" * 20 + "丙" * 20
        segments = [
            {"order": 1, "label": 2, "conf": 0.9, "position": [60, 20], "text": "WRONG"}
        ]
        derived = MODULE.derive(
            [{"body": body(0.9, {"0": 0.0, "1": 1.0, "2": 0.0}, segments),
              "offset": 0, "length": len(text)}],
            text,
        )
        flagged = derived["flagged_segments"]
        self.assertEqual(len(flagged), 1)
        # 摘录对齐自然段，因此包含上下文；关键是能切到「乙」而不是回退到 text 字段
        self.assertIn("乙" * 20, flagged[0]["excerpt"])
        self.assertNotIn("WRONG", flagged[0]["excerpt"])
        self.assertEqual(flagged[0]["line"], 1)

    def test_map_positions_handles_crlf_and_offsets(self):
        text = "第一行\r\n第二行\r\n第三行"
        self.assertEqual(MODULE.map_positions_to_lines(text, [(0, 3), (5, 8), (10, 13)]), [1, 2, 3])

    def test_parse_response_accepts_async_envelope(self):
        inner = body(0.42)
        parsed = MODULE.parse_response({"TaskId": "s1", "Status": "SUCCEEDED", "Output": json.dumps(inner)})
        self.assertEqual(parsed["softmax_confidence"], 0.42)
        with self.assertRaises(ValueError):
            MODULE.parse_response({"TaskId": "s1", "Status": "FAILED", "Output": "{}"})

    def test_chunk_text_preserves_characters(self):
        text = ("甲" * 400 + "。") * 10
        pieces = MODULE.chunk_text(text, 500)
        self.assertGreater(len(pieces), 1)
        self.assertEqual("".join(piece for _offset, piece in pieces), text)
        for offset, piece in pieces:
            self.assertEqual(text[offset: offset + len(piece)], piece)

    def test_chunk_text_breaks_on_blank_lines_only(self):
        paragraphs = ["第{}段{}".format(index, "甲" * 60) for index in range(12)]
        text = "\n\n".join(paragraphs)
        pieces = MODULE.chunk_text(text, 200)
        self.assertGreater(len(pieces), 1)
        self.assertEqual("".join(piece for _offset, piece in pieces), text)
        for index, (offset, piece) in enumerate(pieces):
            self.assertEqual(text[offset: offset + len(piece)], piece)
            if index < len(pieces) - 1:
                # 块边界必须落在空行上，不得切开自然段
                self.assertTrue(piece.endswith("\n\n"), msg="块在段中间被切开: {!r}".format(piece[-8:]))
                self.assertFalse(text[offset + len(piece)].isspace() and text[offset + len(piece)] != "\n")

    def test_chunk_text_falls_back_to_sentences_for_one_paragraph(self):
        text = "乙" * 180 + "。" + "丙" * 180 + "。" + "丁" * 180 + "。"
        pieces = MODULE.chunk_text(text, 200)
        self.assertGreater(len(pieces), 1)
        self.assertEqual("".join(piece for _offset, piece in pieces), text)
        for _offset, piece in pieces[:-1]:
            self.assertTrue(piece.endswith("。"), msg="句子被切断: {!r}".format(piece[-8:]))

    # --------------------------------------------------------- thresholds

    def test_thresholds_report_baseline_by_default(self):
        self.project()
        code, out, _err = run(["thresholds", "--root", self.tmp.name, "--json"])
        payload = json.loads(out)["thresholds"]
        self.assertEqual(code, 0)
        self.assertEqual(payload["fail_softmax"], {"value": 0.8, "source": "baseline"})
        self.assertEqual(payload["warn_ai_share"], {"value": 0.2, "source": "baseline"})

    def test_thresholds_set_writes_project_override(self):
        self.project()
        code, out, _err = run(["thresholds", "--root", self.tmp.name,
                               "--set", "warn_softmax=0.05", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)["thresholds"]
        self.assertEqual(payload["warn_softmax"], {"value": 0.05, "source": "project"})
        self.assertEqual(payload["fail_softmax"]["source"], "baseline")

    def test_thresholds_reset_restores_baseline(self):
        self.project()
        run(["thresholds", "--root", self.tmp.name, "--set", "warn_softmax=0.05", "--json"])
        code, out, _err = run(["thresholds", "--root", self.tmp.name, "--reset", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["thresholds"]["warn_softmax"]["source"], "baseline")

    def test_thresholds_reject_out_of_range(self):
        self.project()
        code, out, _err = run(["thresholds", "--root", self.tmp.name,
                               "--set", "fail_softmax=1.5", "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["reason"], "out_of_range")

    def test_thresholds_reject_inconsistent_pairs(self):
        self.project()
        code, out, _err = run(["thresholds", "--root", self.tmp.name,
                               "--set", "warn_softmax=0.9", "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["reason"], "inconsistent")

    def test_calibrated_thresholds_are_applied(self):
        """calibrate --write 写入 state.json 的阈值必须生效（曾经被忽略）。"""
        root, chapter = self.project()
        state_file = root / ".novelforge" / "aigc" / "state.json"
        document = json.loads(state_file.read_text(encoding="utf-8"))
        document["thresholds"] = {"fail_softmax": 0.05, "warn_softmax": 0.04}
        state_file.write_text(json.dumps(document), encoding="utf-8")
        self.server.meta["body"] = body(0.10, {"0": 0.90, "1": 0.05, "2": 0.05})
        code, out, _err = run(["check", str(chapter), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["verdict"], "FAIL")

    def test_fixtures_parse(self):
        for path in sorted(FIXTURES.glob("*.json")):
            with self.subTest(fixture=path.name):
                parsed = MODULE.parse_response(json.loads(path.read_text(encoding="utf-8")))
                self.assertIn("softmax_confidence", parsed)


if __name__ == "__main__":
    unittest.main()
