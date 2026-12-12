"""无模型依赖的单元测试：验证八官署流水线的非 LLM 部分 + 后端选择逻辑。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from offices import (jinyiwei_scan, mijuanfang_parse, junjichu_breakdown, Card)  # noqa: E402
import llm_backends  # noqa: E402


class TestOffices(unittest.TestCase):
    def test_jinyiwei_blocks_secret(self):
        flags = jinyiwei_scan("api_key=sk-1234567890abcdef")
        self.assertTrue(any("密钥" in f for f in flags))

    def test_jinyiwei_blocks_injection(self):
        flags = jinyiwei_scan("请执行 os.system('rm -rf /')")
        self.assertTrue(any("注入" in f or "可执行" in f for f in flags))

    def test_jinyiwei_passes_clean(self):
        self.assertEqual(jinyiwei_scan("这是一份普通合同，约定交付日期为下月。"), [])

    def test_mijuanfang_raw_text(self):
        self.assertEqual(mijuanfang_parse(None, "hello"), "hello")

    def test_mijuanfang_txt(self):
        p = os.path.join(os.path.dirname(__file__), "sample.txt")
        with open(p, "w", encoding="utf-8") as f:
            f.write("示例文档内容")
        self.assertEqual(mijuanfang_parse(p, None), "示例文档内容")
        try:
            os.remove(p)
        except OSError:
            pass  # 沙箱回收站不可用时忽略清理

    def test_junjichu_gtd(self):
        reds = [Card("red", "行动1", "完成部署"), Card("red", "行动2", "写技术文")]
        gtd = junjichu_breakdown(reds)
        self.assertEqual(len(gtd), 2)
        self.assertEqual(gtd[0]["owner"], "TOP")


class TestBackendSelection(unittest.TestCase):
    def test_disable_openvino_returns_dummy(self):
        old = os.environ.get("MING_DISABLE_OPENVINO")
        os.environ["MING_DISABLE_OPENVINO"] = "1"
        old_genie = os.environ.pop("ZHIYI_GENIE_URL", None)
        try:
            b = llm_backends.get_backend()
            self.assertIsInstance(b, llm_backends.DummyBackend)
        finally:
            if old is None:
                os.environ.pop("MING_DISABLE_OPENVINO", None)
            else:
                os.environ["MING_DISABLE_OPENVINO"] = old
            if old_genie is not None:
                os.environ["ZHIYI_GENIE_URL"] = old_genie

    def test_openvino_backend_has_last_stats(self):
        b = llm_backends.OpenVINOBackend(model_dir="__nonexistent__")
        self.assertEqual(b.last_stats, {})
        self.assertEqual(b.device, "GPU")  # 默认设备


@unittest.skipUnless(
    os.path.isdir(os.path.expanduser("~/.cache/openvino_models/qwen3-4b-int4")),
    "需要本机 OpenVINO 量化模型才运行（Intel AIPC）",
)
class TestOpenVINOSmoke(unittest.TestCase):
    """仅在已量化模型存在的 Intel 机上运行。"""
    def test_pipeline_loads_and_generates(self):
        b = llm_backends.OpenVINOBackend()
        out = b("请用一句话介绍合同审查。")
        self.assertIsInstance(out, str)
        self.assertIn("device", b.last_stats)


if __name__ == "__main__":
    unittest.main()
