"""
安全垃圾清理引擎测试
"""

import unittest
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestGarbageCleaner(unittest.TestCase):
    """垃圾清理引擎测试"""

    def setUp(self):
        """测试前置设置"""
        self.config = {
            "junk_file_extensions": [".tmp", ".log", ".bak", ".cache"],
            "quarantine": {"dir_name": "TestBackup", "date_format": "%Y-%m-%d"},
        }
        self.blacklist_config = {
            "system_core_dirs": ["Windows"],
            "windows_subdirs": [],
            "users_protected_subdirs": [],
            "system_drive_allowed_dirs": [],
            "permanent_exclude": [],
            "protected_extensions": [".sys", ".dll"],
        }

    def test_import(self):
        """测试模块可正常导入"""
        from src.engines.garbage_cleaner import GarbageCleaner, JunkFileItem
        self.assertTrue(True)

    def test_junk_file_item_creation(self):
        """测试 JunkFileItem 数据类"""
        from src.engines.garbage_cleaner import JunkFileItem
        item = JunkFileItem(
            file_path="D:\\temp\\test.tmp",
            file_name="test.tmp",
            size_bytes=1024,
            source="临时目录",
            last_modified="2025-01-01T00:00:00",
            category="临时文件"
        )
        self.assertEqual(item.file_name, "test.tmp")
        self.assertEqual(item.size_bytes, 1024)
        self.assertEqual(item.category, "临时文件")

    def test_temp_file_detection(self):
        """测试临时文件后缀识别"""
        from src.engines.garbage_cleaner import GarbageCleaner
        from src.core.security_guard import SecurityGuard

        guard = SecurityGuard(self.blacklist_config)
        cleaner = GarbageCleaner(self.config, guard)

        # 验证垃圾后缀集合
        self.assertIn(".tmp", cleaner._junk_extensions)
        self.assertIn(".log", cleaner._junk_extensions)
        self.assertIn(".bak", cleaner._junk_extensions)
        self.assertIn(".cache", cleaner._junk_extensions)

    def test_source_identification(self):
        """测试来源识别"""
        from src.engines.garbage_cleaner import GarbageCleaner
        from src.core.security_guard import SecurityGuard

        guard = SecurityGuard(self.blacklist_config)
        cleaner = GarbageCleaner(self.config, guard)

        self.assertEqual(cleaner._identify_source("C:\\Users\\chrome\\cache"), "浏览器缓存")
        self.assertEqual(cleaner._identify_source("D:\\downloads"), "下载目录")
        self.assertEqual(cleaner._identify_source("E:\\other\\folder"), "其他")


if __name__ == "__main__":
    unittest.main()
