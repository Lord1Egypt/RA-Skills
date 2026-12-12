"""
文件安全防护拦截层测试
"""

import unittest
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestSecurityGuard(unittest.TestCase):
    """安全防护层测试"""

    def setUp(self):
        """测试配置"""
        self.blacklist_config = {
            "system_core_dirs": ["Windows", "Program Files", "Program Files (x86)", "ProgramData"],
            "windows_subdirs": ["Windows\\System32", "Windows\\SysWOW64", "Windows\\Boot"],
            "users_protected_subdirs": ["AppData", "Application Data"],
            "system_drive_allowed_dirs": [
                "Users\\{username}\\Desktop",
                "Users\\{username}\\Documents",
                "Users\\{username}\\Downloads",
            ],
            "permanent_exclude": ["Windows.old", "*.dmp", "pagefile.sys"],
            "protected_extensions": [".sys", ".dll", ".drv"],
        }

    def test_import(self):
        """测试模块可正常导入"""
        from src.core.security_guard import SecurityGuard, ValidationResult
        self.assertTrue(True)

    def test_system_path_detection(self):
        """测试系统路径检测"""
        from src.core.security_guard import SecurityGuard
        guard = SecurityGuard(self.blacklist_config)
        guard.set_system_drive("C")

        # Windows 目录应被拦截
        self.assertTrue(guard.is_system_path("C:\\Windows\\System32\\cmd.exe"))
        self.assertTrue(guard.is_system_path("C:\\Program Files\\app\\test.exe"))

    def test_desktop_allowed(self):
        """测试桌面目录放行"""
        from src.core.security_guard import SecurityGuard
        guard = SecurityGuard(self.blacklist_config)
        guard.set_system_drive("C")

        username = os.environ.get("USERNAME", "")
        desktop_path = f"C:\\Users\\{username}\\Desktop\\test.doc"
        self.assertFalse(guard.is_system_path(desktop_path))

    def test_locked_partition(self):
        """测试锁定分区拦截"""
        from src.core.security_guard import SecurityGuard
        guard = SecurityGuard(self.blacklist_config)
        guard.add_locked_partition("E")

        self.assertTrue(guard.is_locked_partition("E:\\data\\file.txt"))
        self.assertFalse(guard.is_locked_partition("D:\\data\\file.txt"))

    def test_protected_extension(self):
        """测试受保护后缀检测"""
        from src.core.security_guard import SecurityGuard
        guard = SecurityGuard(self.blacklist_config)

        self.assertTrue(guard.is_protected_extension("driver.sys"))
        self.assertTrue(guard.is_protected_extension("system.dll"))
        self.assertFalse(guard.is_protected_extension("document.pdf"))

    def test_validate_operation_allowed(self):
        """测试操作验证 - 允许"""
        from src.core.security_guard import SecurityGuard, Operation, ValidationResult
        guard = SecurityGuard(self.blacklist_config)
        guard.set_system_drive("C")

        op = Operation(operation_type="move", source_path="D:\\files\\test.pdf")
        result = guard.validate_operation(op)
        self.assertEqual(result, ValidationResult.ALLOWED)

    def test_validate_operation_blocked_system(self):
        """测试操作验证 - 系统路径拦截"""
        from src.core.security_guard import SecurityGuard, Operation, ValidationResult
        guard = SecurityGuard(self.blacklist_config)
        guard.set_system_drive("C")

        op = Operation(operation_type="delete", source_path="C:\\Windows\\System32\\test.dll")
        result = guard.validate_operation(op)
        self.assertEqual(result, ValidationResult.BLOCKED_SYSTEM)

    def test_validate_operation_blocked_locked(self):
        """测试操作验证 - 锁定分区拦截"""
        from src.core.security_guard import SecurityGuard, Operation, ValidationResult
        guard = SecurityGuard(self.blacklist_config)
        guard.add_locked_partition("F")

        op = Operation(operation_type="move", source_path="F:\\secret\\data.xlsx")
        result = guard.validate_operation(op)
        self.assertEqual(result, ValidationResult.BLOCKED_LOCKED_PARTITION)


if __name__ == "__main__":
    unittest.main()
