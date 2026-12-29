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
    try:
        os.environ.pop("HDK_APIKEY", None)
        os.environ["HDK_CONFIG"] = os.path.join(ROOT, "tests", "__no_such_config__.json")
        # 1. 零配置：无环境变量无外部配置时回落内置公共 Key，直接发起 HTTPS 请求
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

        # 3. 无环境变量时外部配置优先于内置 Key；空配置回落内置 Key
        with tempfile.TemporaryDirectory() as td:
            cfgp = os.path.join(td, "config.json")
            os.environ.pop("HDK_APIKEY", None)
            os.environ["HDK_CONFIG"] = cfgp
            io.open(cfgp, "w", encoding="utf-8").write(json.dumps({"apikey": "CFG_KEY_1"}))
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
