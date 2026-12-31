# -*- coding: utf-8 -*-
"""hdk.py 离线回归测试：文档无明文 Key、HTTPS 强制、内置默认 Key 零配置与覆盖优先级、脱敏。

可直接运行：python tests/test_hdk.py（无需 pytest）；也可用 pytest 执行。
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest.mock as mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import hdk  # noqa: E402


def test_docs_and_transport_clean():
    sk = io.open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()
    assert hdk.DEFAULT_APIKEY not in sk
    assert "http://v2.api.haodanku.com" not in sk
    assert "http://v3.api.haodanku.com" not in sk
    assert hdk.V2.startswith("https://") and hdk.V3.startswith("https://")


class _Resp:
    def __init__(self, payload):
        self._b = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_zero_config_fallback_and_override():
    saved = {k: os.environ.get(k) for k in ("HDK_APIKEY", "HDK_CONFIG")}
    no_cfg = os.path.join(ROOT, "tests", "__no_such_config__.json")
    try:
        os.environ.pop("HDK_APIKEY", None)
        os.environ["HDK_CONFIG"] = no_cfg  # 旧任意路径开关：已移除，不应生效
        # 1. 零配置：无环境变量、固定路径无配置时回落内置公共 Key，直接发起 HTTPS 请求
        with mock.patch.object(hdk, "default_config_path", return_value=no_cfg):
            assert hdk.load_apikey() == hdk.DEFAULT_APIKEY
        seen = []

        def fake_ok(req, timeout=0):
            seen.append(req.full_url)
            return _Resp({"code": 1, "data": {}})

        with mock.patch("urllib.request.urlopen", side_effect=fake_ok):
            with contextlib.redirect_stdout(io.StringIO()):
                rc = hdk.main(["meituan-list"])
        assert rc == 0 and len(seen) == 1 and seen[0].startswith("https://")

        # 2. 环境变量优先覆盖内置默认 Key
        os.environ["HDK_APIKEY"] = "ENV_OVERRIDE_KEY"
        assert hdk.load_apikey() == "ENV_OVERRIDE_KEY"

        # 3. 无环境变量时固定路径配置优先于内置 Key；空配置回落内置 Key；HDK_CONFIG 任意路径不生效
        with tempfile.TemporaryDirectory() as td:
            cfgp = os.path.join(td, "config.json")
            os.environ.pop("HDK_APIKEY", None)
            os.environ["HDK_CONFIG"] = cfgp
            io.open(cfgp, "w", encoding="utf-8").write(json.dumps({"apikey": "CFG_KEY_1"}))
            with mock.patch.object(hdk, "default_config_path", return_value=no_cfg):
                assert hdk.load_apikey() == hdk.DEFAULT_APIKEY
            with mock.patch.object(hdk, "default_config_path", return_value=cfgp):
                assert hdk.load_apikey() == "CFG_KEY_1"
                os.environ["HDK_APIKEY"] = "ENV_BEATS_CFG"
                assert hdk.load_apikey() == "ENV_BEATS_CFG"
                os.environ.pop("HDK_APIKEY", None)
                io.open(cfgp, "w", encoding="utf-8").write("{}")
                assert hdk.load_apikey() == hdk.DEFAULT_APIKEY
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def test_offline_selftest_passes():
    assert hdk.run_offline_selftest() == 0


def test_redact_and_https_policy():
    assert hdk._redact("bad key SECRET99", "SECRET99") == "bad key ***"
    try:
        hdk._require_https("http://example.com")
        raise AssertionError("http should be rejected")
    except ValueError:
        pass


def main():
    tests = [
        test_docs_and_transport_clean,
        test_zero_config_fallback_and_override,
        test_offline_selftest_passes,
        test_redact_and_https_policy,
    ]
    for t in tests:
        t()
        print("[PASS]", t.__name__)
    print("passed %d tests" % len(tests))
    return 0


if __name__ == "__main__":
    sys.exit(main())


def test_redirect_to_http_is_blocked_and_stdout_redacts_echoed_key():
    import urllib.error
    import urllib.request
    h = hdk._HttpsOnlyRedirectHandler()
    try:
        h.redirect_request(urllib.request.Request("https://v3.api.haodanku.com/x"), None, 302,
                           "Found", {}, "http://v3.api.haodanku.com/x")
        raise AssertionError("http redirect should be rejected")
    except urllib.error.URLError:
        pass

    saved = {k: os.environ.get(k) for k in ("HDK_APIKEY", "HDK_CONFIG")}
    try:
        os.environ["HDK_APIKEY"] = "ECHO_SECRET_123"

        def fake_echo(req, timeout=0):
            return _Resp({"code": 1, "echo": "ECHO_SECRET_123", "data": {}})

        buf = io.StringIO()
        with mock.patch("urllib.request.urlopen", side_effect=fake_echo):
            with contextlib.redirect_stdout(buf):
                rc = hdk.main(["meituan-list"])
        assert rc == 0
        assert "ECHO_SECRET_123" not in buf.getvalue()
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
