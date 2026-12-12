"""
磁盘分区管控引擎测试
"""

import unittest
import os
import sys
from pathlib import Path

# 将项目根目录加入路径
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestPartitionManager(unittest.TestCase):
    """分区管理器测试"""

    def setUp(self):
        """测试前置设置"""
        self.config = {
            "archive": {"root_dir_name": "测试归档库"},
            "system_drive_whitelist": ["Desktop", "Documents"],
            "quarantine": {"dir_name": "TestBackup"},
        }

    def test_import(self):
        """测试模块可正常导入"""
        from src.engines.partition_manager import PartitionManager, PartitionInfo
        self.assertTrue(True)

    def test_partition_info_creation(self):
        """测试 PartitionInfo 数据类"""
        from src.engines.partition_manager import PartitionInfo
        p = PartitionInfo(
            drive_letter="D:",
            label="Data",
            total_space_gb=500.0,
            free_space_gb=200.0,
            is_system=False,
            is_locked=False,
            file_system="NTFS"
        )
        self.assertEqual(p.drive_letter, "D:")
        self.assertFalse(p.is_system)
        self.assertFalse(p.is_locked)
        self.assertEqual(p.free_space_gb, 200.0)

    def test_lock_system_drive_fails(self):
        """测试锁定系统盘应返回 False"""
        from src.engines.partition_manager import PartitionManager
        pm = PartitionManager(self.config)
        pm._system_drive = "C:"
        result = pm.lock_partition("C")
        self.assertFalse(result)

    def test_lock_data_drive(self):
        """测试锁定数据盘"""
        from src.engines.partition_manager import PartitionManager
        pm = PartitionManager(self.config)
        pm._system_drive = "C:"
        result = pm.lock_partition("D")
        self.assertTrue(result)
        self.assertIn("D:", pm._locked_partitions)

    def test_unlock_partition(self):
        """测试解锁分区"""
        from src.engines.partition_manager import PartitionManager
        pm = PartitionManager(self.config)
        pm._system_drive = "C:"
        pm.lock_partition("D")
        pm.unlock_partition("D")
        self.assertNotIn("D:", pm._locked_partitions)


if __name__ == "__main__":
    unittest.main()
