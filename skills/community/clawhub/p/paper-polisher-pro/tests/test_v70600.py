# -*- coding: utf-8 -*-
"""v7.6.0 契约测试（test_v70600）：安装完整性自证（清单+--deep 深检+双闸）。"""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
SCRIPTS = PKG / "scripts"


class TestManifest(unittest.TestCase):
    def test_manifest_covers_all_data_and_reference_json(self):
        m = json.loads((PKG / "data" / "INTEGRITY_MANIFEST.json").read_text(encoding="utf-8"))
        expected = {f"data/{p.name}" for p in (PKG / "data").glob("*.json")
                    if p.name != "INTEGRITY_MANIFEST.json"}
        expected |= {f"references/{p.name}" for p in (PKG / "references").glob("*.json")}
        self.assertEqual(set(m["files"].keys()), expected)

    def test_manifest_hashes_match(self):
        m = json.loads((PKG / "data" / "INTEGRITY_MANIFEST.json").read_text(encoding="utf-8"))
        for rel, want in m["files"].items():
            got = hashlib.sha256((PKG / rel).read_bytes()).hexdigest()
            self.assertEqual(got, want["sha256"], f"{rel} 与清单不符")
            self.assertEqual((PKG / rel).stat().st_size, want["bytes"])

    def test_generator_reproduces(self):
        p = subprocess.run([sys.executable, str(PKG / "eval" / "gen_integrity_manifest.py")],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr[-200:])
        m = json.loads((PKG / "data" / "INTEGRITY_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(m["files"]), 14)


class TestDeepCheck(unittest.TestCase):
    def test_deep_passes_on_clean_tree(self):
        p = subprocess.run([sys.executable, str(SCRIPTS / "pp_doctor.py"), "--deep"],
                           capture_output=True, text=True, timeout=300)
        self.assertIn("完整性深检 --deep", p.stdout)
        self.assertIn("全部一致", p.stdout)
        self.assertIn("GREEN", p.stdout)

    def test_deep_catches_tampering(self):
        """截断/篡改场景：篡改清单在册文件 → --deep 给出精确文件名与哈希对。

        v8.0.0 并发安全根修：旧实现临时截断**真树**文件再还原——smoke 全量运行时
        主进程探针并发读取同文件，截断窗口期=状态污染（曾两轮实损真树
        term_variants.json 各 20B 且被清单把中间态合法化——纪律红线 5"临时改全局
        状态必须副本隔离"的机制化兑现）。现 copytree 完整副本 + --root 指向副本：
        篡改副本内文件→断言精确指名→临时目录自毁，真树零接触。
        """
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory(prefix="ppp_deep_tamper_") as td:
            copy = Path(td) / "pkg"
            shutil.copytree(PKG, copy, ignore=shutil.ignore_patterns(
                ".git", "__pycache__", ".pytest_cache", ".venv"))
            target = copy / "references" / "term_variants.json"
            target.write_bytes(target.read_bytes()[:-20])  # 副本内截断
            p = subprocess.run([sys.executable, str(SCRIPTS / "pp_doctor.py"),
                                "--deep", "--root", str(copy)],
                               capture_output=True, text=True, timeout=300)
            self.assertIn("哈希不符", p.stdout)
            self.assertIn("term_variants.json", p.stdout)
            self.assertIn("期望", p.stdout)


if __name__ == "__main__":
    unittest.main()
