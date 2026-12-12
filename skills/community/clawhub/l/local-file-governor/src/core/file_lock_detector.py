"""
文件占用智能检测模块 (FileLockDetector)

职责：
- 执行移动/删除前检测文件锁状态
- 若文件被占用，自动跳过不报错
- 记录被占用文件列表供后续处理
"""

import os
from typing import List, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class FileLockInfo:
    """文件锁定信息"""
    file_path: str
    is_locked: bool
    process_name: Optional[str] = None
    error_message: Optional[str] = None


class FileLockDetector:
    """
    文件占用智能检测器

    特性：
    - 检测文件句柄是否被占用
    - 使用 try-except 捕获 PermissionError
    - 可选使用 psutil 获取占用进程信息
    - 不中断批量任务流程
    """

    def __init__(self):
        """初始化文件锁检测器"""
        self._locked_files: List[FileLockInfo] = []
        self._psutil_available = False
        try:
            import psutil
            self._psutil_available = True
        except ImportError:
            pass

    def is_file_locked(self, file_path: str) -> FileLockInfo:
        """
        检测文件是否被占用

        Args:
            file_path: 文件路径

        Returns:
            FileLockInfo 锁定信息
        """
        if not os.path.exists(file_path):
            return FileLockInfo(file_path=file_path, is_locked=False)

        # 方法1：尝试以独占模式打开文件
        try:
            with open(file_path, 'a'):
                pass
            return FileLockInfo(file_path=file_path, is_locked=False)
        except PermissionError as e:
            lock_info = FileLockInfo(
                file_path=file_path,
                is_locked=True,
                error_message=str(e)
            )
            # 尝试获取占用进程
            if self._psutil_available:
                lock_info.process_name = self._get_locking_process(file_path)
            self._locked_files.append(lock_info)
            return lock_info
        except Exception as e:
            return FileLockInfo(
                file_path=file_path,
                is_locked=True,
                error_message=str(e)
            )

    def _get_locking_process(self, file_path: str) -> Optional[str]:
        """尝试获取占用文件的进程名称（需要 psutil）"""
        try:
            import psutil
            norm_path = os.path.normpath(file_path).lower()
            for proc in psutil.process_iter(['name', 'open_files']):
                try:
                    for f in proc.info['open_files'] or []:
                        if os.path.normpath(f.path).lower() == norm_path:
                            return proc.info['name']
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    continue
        except Exception:
            pass
        return None

    def safe_move(self, source: str, target: str) -> Tuple[bool, Optional[str]]:
        """
        安全移动文件（占用则跳过）

        Args:
            source: 源路径
            target: 目标路径

        Returns:
            (是否成功, 错误信息)
        """
        lock_info = self.is_file_locked(source)
        if lock_info.is_locked:
            return False, f"文件被占用: {lock_info.process_name or '未知进程'}"

        try:
            target_dir = os.path.dirname(target)
            os.makedirs(target_dir, exist_ok=True)
            os.rename(source, target)
            return True, None
        except PermissionError:
            return False, "权限被拒绝（文件可能被占用）"
        except Exception as e:
            return False, str(e)

    def safe_delete(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """
        安全删除文件（占用则跳过）

        Args:
            file_path: 文件路径

        Returns:
            (是否成功, 错误信息)
        """
        lock_info = self.is_file_locked(file_path)
        if lock_info.is_locked:
            return False, f"文件被占用: {lock_info.process_name or '未知进程'}"

        try:
            os.remove(file_path)
            return True, None
        except PermissionError:
            return False, "权限被拒绝"
        except Exception as e:
            return False, str(e)

    def get_locked_files_report(self) -> List[FileLockInfo]:
        """
        获取所有被占用文件的报告

        Returns:
            被占用文件信息列表
        """
        return self._locked_files.copy()

    def clear_report(self) -> None:
        """清空占用报告"""
        self._locked_files.clear()
