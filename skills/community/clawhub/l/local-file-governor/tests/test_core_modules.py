"""
撤销机制与文件锁检测单元测试
"""

import unittest
import os
import sys
import tempfile
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestUndoManager(unittest.TestCase):
    """撤销管理器测试"""

    def setUp(self):
        """创建临时测试目录"""
        self.test_dir = tempfile.mkdtemp(prefix="fg_test_undo_")
        self.config = {
            "undo": {
                "max_days": 7,
                "db_path": "test_operation_log.db"
            }
        }

    def tearDown(self):
        """清理临时目录"""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_import(self):
        """测试模块导入"""
        from src.core.undo_manager import UndoManager, OperationRecord, UndoResult
        self.assertTrue(True)

    def test_init_creates_db(self):
        """测试初始化创建数据库"""
        from src.core.undo_manager import UndoManager
        mgr = UndoManager(self.config, data_dir=self.test_dir)
        db_path = os.path.join(self.test_dir, "test_operation_log.db")
        self.assertTrue(os.path.exists(db_path))

    def test_record_and_get_history(self):
        """测试记录操作并获取历史"""
        from src.core.undo_manager import UndoManager
        mgr = UndoManager(self.config, data_dir=self.test_dir)

        mgr.record_operation(
            operation_type="move",
            source_path="C:\\test\\file1.pdf",
            target_path="D:\\archive\\file1.pdf",
            file_name="file1.pdf",
            file_size=1024,
            batch_id="batch_001"
        )
        mgr.record_operation(
            operation_type="move",
            source_path="C:\\test\\file2.doc",
            target_path="D:\\archive\\file2.doc",
            file_name="file2.doc",
            file_size=2048,
            batch_id="batch_001"
        )

        history = mgr.get_history(days=7)
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0].batch_id, "batch_001")
        self.assertEqual(history[0].file_name, "file2.doc")  # 最新在前

    def test_record_batch(self):
        """测试批量记录操作"""
        from src.core.undo_manager import UndoManager
        mgr = UndoManager(self.config, data_dir=self.test_dir)

        operations = [
            {"operation_type": "move", "source_path": "A", "target_path": "B", "file_name": "a.txt", "file_size": 100},
            {"operation_type": "move", "source_path": "C", "target_path": "D", "file_name": "b.txt", "file_size": 200},
            {"operation_type": "quarantine", "source_path": "E", "target_path": "F", "file_name": "c.tmp", "file_size": 50},
        ]
        mgr.record_batch(operations, batch_id="batch_002")

        history = mgr.get_history(days=7)
        self.assertEqual(len(history), 3)

    def test_undo_no_operations(self):
        """测试无操作可撤销"""
        from src.core.undo_manager import UndoManager
        mgr = UndoManager(self.config, data_dir=self.test_dir)
        result = mgr.undo_last(days=7)
        self.assertEqual(result.restored_count, 0)
        self.assertTrue(len(result.errors) > 0)

    def test_undo_moves_file_back(self):
        """测试撤销将文件移回原位"""
        from src.core.undo_manager import UndoManager
        mgr = UndoManager(self.config, data_dir=self.test_dir)

        # 创建模拟文件
        source = os.path.join(self.test_dir, "source", "test.txt")
        target = os.path.join(self.test_dir, "target", "test.txt")
        os.makedirs(os.path.dirname(source), exist_ok=True)
        os.makedirs(os.path.dirname(target), exist_ok=True)

        # 模拟文件已被移动到 target
        with open(target, "w") as f:
            f.write("hello")

        # 记录操作
        mgr.record_operation(
            operation_type="move",
            source_path=source,
            target_path=target,
            file_name="test.txt",
            file_size=5,
            batch_id="batch_test"
        )

        # 撤销
        result = mgr.undo_last(days=7)
        self.assertEqual(result.restored_count, 1)
        self.assertTrue(os.path.exists(source))
        self.assertFalse(os.path.exists(target))


class TestFileLockDetector(unittest.TestCase):
    """文件锁检测测试"""

    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="fg_test_lock_")
        self.detector_module = None

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_import(self):
        """测试模块导入"""
        from src.core.file_lock_detector import FileLockDetector, FileLockInfo
        self.assertTrue(True)

    def test_unlocked_file(self):
        """测试未锁定文件检测"""
        from src.core.file_lock_detector import FileLockDetector
        detector = FileLockDetector()

        # 创建一个普通文件
        test_file = os.path.join(self.test_dir, "test.txt")
        with open(test_file, "w") as f:
            f.write("content")

        info = detector.is_file_locked(test_file)
        self.assertFalse(info.is_locked)

    def test_nonexistent_file(self):
        """测试不存在文件"""
        from src.core.file_lock_detector import FileLockDetector
        detector = FileLockDetector()

        info = detector.is_file_locked(os.path.join(self.test_dir, "nonexistent.txt"))
        self.assertFalse(info.is_locked)

    def test_safe_move_success(self):
        """测试安全移动成功"""
        from src.core.file_lock_detector import FileLockDetector
        detector = FileLockDetector()

        source = os.path.join(self.test_dir, "source.txt")
        target = os.path.join(self.test_dir, "subdir", "target.txt")
        with open(source, "w") as f:
            f.write("data")

        success, error = detector.safe_move(source, target)
        self.assertTrue(success)
        self.assertIsNone(error)
        self.assertTrue(os.path.exists(target))
        self.assertFalse(os.path.exists(source))

    def test_safe_move_nonexistent_source(self):
        """测试移动不存在的源文件"""
        from src.core.file_lock_detector import FileLockDetector
        detector = FileLockDetector()

        success, error = detector.safe_move(
            os.path.join(self.test_dir, "no_such_file.txt"),
            os.path.join(self.test_dir, "target.txt")
        )
        self.assertFalse(success)
        self.assertIsNotNone(error)

    def test_locked_files_report(self):
        """测试锁定文件报告"""
        from src.core.file_lock_detector import FileLockDetector
        detector = FileLockDetector()

        # 初始报告应为空
        report = detector.get_locked_files_report()
        self.assertEqual(len(report), 0)

        detector.clear_report()
        report = detector.get_locked_files_report()
        self.assertEqual(len(report), 0)


class TestHashUtils(unittest.TestCase):
    """哈希工具测试"""

    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="fg_test_hash_")

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_compute_md5(self):
        """测试 MD5 计算"""
        from src.utils.hash_utils import compute_md5
        test_file = os.path.join(self.test_dir, "hash_test.txt")
        with open(test_file, "w") as f:
            f.write("hello world")

        result = compute_md5(test_file)
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 32)  # MD5 hex is 32 chars

    def test_compute_sha256(self):
        """测试 SHA256 计算"""
        from src.utils.hash_utils import compute_sha256
        test_file = os.path.join(self.test_dir, "sha_test.txt")
        with open(test_file, "w") as f:
            f.write("hello world")

        result = compute_sha256(test_file)
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 64)  # SHA256 hex is 64 chars

    def test_quick_hash(self):
        """测试快速哈希"""
        from src.utils.hash_utils import quick_hash
        test_file = os.path.join(self.test_dir, "quick_test.bin")
        with open(test_file, "wb") as f:
            f.write(b"x" * 10000)

        result = quick_hash(test_file)
        self.assertIsNotNone(result)

    def test_quick_hash_same_content(self):
        """测试相同内容快速哈希一致"""
        from src.utils.hash_utils import quick_hash
        file1 = os.path.join(self.test_dir, "file1.dat")
        file2 = os.path.join(self.test_dir, "file2.dat")
        content = b"identical content here" * 100

        with open(file1, "wb") as f:
            f.write(content)
        with open(file2, "wb") as f:
            f.write(content)

        self.assertEqual(quick_hash(file1), quick_hash(file2))

    def test_quick_hash_different_content(self):
        """测试不同内容快速哈希不同"""
        from src.utils.hash_utils import quick_hash
        file1 = os.path.join(self.test_dir, "diff1.dat")
        file2 = os.path.join(self.test_dir, "diff2.dat")

        with open(file1, "wb") as f:
            f.write(b"content A" * 1000)
        with open(file2, "wb") as f:
            f.write(b"content B" * 1000)

        self.assertNotEqual(quick_hash(file1), quick_hash(file2))

    def test_empty_file(self):
        """测试空文件哈希"""
        from src.utils.hash_utils import quick_hash
        test_file = os.path.join(self.test_dir, "empty.txt")
        with open(test_file, "w") as f:
            pass

        result = quick_hash(test_file)
        self.assertIsNone(result)  # 空文件返回 None


class TestPathUtils(unittest.TestCase):
    """路径工具测试"""

    def test_get_drive_letter(self):
        """测试盘符提取"""
        from src.utils.path_utils import get_drive_letter
        self.assertEqual(get_drive_letter("C:\\Users\\test"), "C:")
        self.assertEqual(get_drive_letter("D:\\data\\file.txt"), "D:")

    def test_is_on_drive(self):
        """测试盘符判断"""
        from src.utils.path_utils import is_on_drive
        self.assertTrue(is_on_drive("C:\\Users\\test", "C"))
        self.assertTrue(is_on_drive("C:\\Users\\test", "C:"))
        self.assertFalse(is_on_drive("C:\\Users\\test", "D"))

    def test_human_readable_size(self):
        """测试可读大小格式"""
        from src.utils.path_utils import human_readable_size
        self.assertEqual(human_readable_size(500), "500.0 B")
        self.assertEqual(human_readable_size(1024), "1.0 KB")
        self.assertEqual(human_readable_size(1048576), "1.0 MB")
        self.assertEqual(human_readable_size(1073741824), "1.0 GB")

    def test_ensure_unique_path(self):
        """测试唯一路径生成"""
        import tempfile
        from src.utils.path_utils import ensure_unique_path

        # 不存在的路径应直接返回
        result = ensure_unique_path(os.path.join(tempfile.gettempdir(), "nonexist_xyz.txt"))
        self.assertTrue(result.endswith("nonexist_xyz.txt"))

    def test_is_subpath(self):
        """测试子路径判断"""
        from src.utils.path_utils import is_subpath
        self.assertTrue(is_subpath("C:\\Users\\test\\file.txt", "C:\\Users\\test"))
        self.assertFalse(is_subpath("C:\\Users\\other", "C:\\Users\\test"))


if __name__ == "__main__":
    unittest.main()
