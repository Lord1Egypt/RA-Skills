"""
按日期归档管理引擎 (DateArchiver)

职责：
- 重复文件备份回收站管理
- 软件缓存按日期归档目录管理
- 单文件/整目录一键恢复至原始路径
- 隔离仓跟随归档盘同步切换
"""

import os
import shutil
from datetime import datetime
from typing import List, Optional, Dict
from dataclasses import dataclass, field


@dataclass
class ArchiveItem:
    """归档条目"""
    file_name: str
    original_path: str
    archive_path: str
    archived_date: str
    file_size: int
    category: str  # duplicate / junk


@dataclass
class RestoreResult:
    """恢复结果"""
    restored_count: int = 0
    failed_files: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)


class DateArchiver:
    """
    按日期归档管理引擎

    两套物理独立存储分区：
    1. 重复文件备份回收站 - 永久保留
    2. 软件缓存按日期归档目录 - YYYY-MM-DD 子目录
    """

    def __init__(self, config: dict, archive_drive: str = "D:"):
        """
        初始化日期归档管理器

        Args:
            config: 来自 default_config.yaml 的配置
            archive_drive: 归档盘盘符
        """
        self._config = config
        self._archive_drive = archive_drive.rstrip("\\") + "\\"

        # 两套存储目录
        dup_config = config.get("duplicate_recycle", {})
        self._duplicate_dir = os.path.join(self._archive_drive, dup_config.get("dir_name", "DuplicateRecycle"))

        quarantine_config = config.get("quarantine", {})
        self._junk_dir = os.path.join(self._archive_drive, quarantine_config.get("dir_name", "FileCleaner_Backup"))

        # 确保目录存在
        os.makedirs(self._duplicate_dir, exist_ok=True)
        os.makedirs(self._junk_dir, exist_ok=True)

    def set_archive_drive(self, drive_letter: str) -> None:
        """
        切换归档盘（路径同步迁移）

        Args:
            drive_letter: 新的归档盘盘符
        """
        new_drive = drive_letter.rstrip("\\") + "\\"
        new_dup_dir = os.path.join(new_drive, os.path.basename(self._duplicate_dir))
        new_junk_dir = os.path.join(new_drive, os.path.basename(self._junk_dir))

        # 迁移数据
        if os.path.exists(self._duplicate_dir) and os.listdir(self._duplicate_dir):
            if not os.path.exists(new_dup_dir):
                shutil.copytree(self._duplicate_dir, new_dup_dir)
        if os.path.exists(self._junk_dir) and os.listdir(self._junk_dir):
            if not os.path.exists(new_junk_dir):
                shutil.copytree(self._junk_dir, new_junk_dir)

        self._archive_drive = new_drive
        self._duplicate_dir = new_dup_dir
        self._junk_dir = new_junk_dir

    def archive_duplicate(self, file_path: str, file_name: str) -> str:
        """
        归档重复文件到回收站

        Args:
            file_path: 源文件路径
            file_name: 文件名

        Returns:
            归档后的路径
        """
        target = os.path.join(self._duplicate_dir, file_name)
        if os.path.exists(target):
            name, ext = os.path.splitext(file_name)
            target = os.path.join(self._duplicate_dir, f"{name}_{datetime.now().strftime('%H%M%S')}{ext}")

        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.move(file_path, target)
        return target

    def archive_junk(self, file_path: str, file_name: str) -> str:
        """
        归档垃圾文件到按日期目录

        Args:
            file_path: 源文件路径
            file_name: 文件名

        Returns:
            归档后的路径
        """
        date_str = datetime.now().strftime(
            self._config.get("quarantine", {}).get("date_format", "%Y-%m-%d")
        )
        date_dir = os.path.join(self._junk_dir, date_str)
        os.makedirs(date_dir, exist_ok=True)

        target = os.path.join(date_dir, file_name)
        if os.path.exists(target):
            name, ext = os.path.splitext(file_name)
            target = os.path.join(date_dir, f"{name}_{datetime.now().strftime('%H%M%S')}{ext}")

        shutil.move(file_path, target)
        return target

    def list_duplicates(self) -> List[ArchiveItem]:
        """列出重复文件回收站中的所有文件"""
        items = []
        for root, dirs, files in os.walk(self._duplicate_dir):
            for f in files:
                full_path = os.path.join(root, f)
                try:
                    stat = os.stat(full_path)
                    items.append(ArchiveItem(
                        file_name=f,
                        original_path="",  # 原始路径需从操作日志获取
                        archive_path=full_path,
                        archived_date=datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d"),
                        file_size=stat.st_size,
                        category="duplicate"
                    ))
                except OSError:
                    continue
        return items

    def list_junk_by_date(self, date_str: Optional[str] = None) -> Dict[str, List[ArchiveItem]]:
        """
        列出按日期归档的垃圾文件

        Args:
            date_str: 指定日期（YYYY-MM-DD），None 表示列出全部

        Returns:
            日期 -> 文件列表 的字典
        """
        result: Dict[str, List[ArchiveItem]] = {}

        for date_dir_name in os.listdir(self._junk_dir):
            if date_str and date_dir_name != date_str:
                continue

            date_path = os.path.join(self._junk_dir, date_dir_name)
            if not os.path.isdir(date_path):
                continue

            items = []
            for f in os.listdir(date_path):
                full_path = os.path.join(date_path, f)
                try:
                    stat = os.stat(full_path)
                    items.append(ArchiveItem(
                        file_name=f,
                        original_path="",
                        archive_path=full_path,
                        archived_date=date_dir_name,
                        file_size=stat.st_size,
                        category="junk"
                    ))
                except OSError:
                    continue
            if items:
                result[date_dir_name] = items

        return result

    def restore_file(self, archive_path: str, original_path: str) -> RestoreResult:
        """
        恢复单个文件到原始路径

        Args:
            archive_path: 归档中的文件路径
            original_path: 原始路径

        Returns:
            RestoreResult
        """
        result = RestoreResult()
        if not os.path.exists(archive_path):
            result.errors.append(f"文件不存在: {archive_path}")
            return result

        try:
            os.makedirs(os.path.dirname(original_path), exist_ok=True)
            shutil.move(archive_path, original_path)
            result.restored_count = 1
        except Exception as e:
            result.errors.append(f"恢复失败: {str(e)}")
            result.failed_files.append(archive_path)

        return result

    def restore_directory(self, date_dir: str, path_mapping: Dict[str, str]) -> RestoreResult:
        """
        批量恢复某日期的全部文件

        Args:
            date_dir: 日期目录名（YYYY-MM-DD）
            path_mapping: 归档路径 -> 原始路径 的映射

        Returns:
            RestoreResult
        """
        result = RestoreResult()
        source_dir = os.path.join(self._junk_dir, date_dir)

        if not os.path.isdir(source_dir):
            result.errors.append(f"日期目录不存在: {date_dir}")
            return result

        for archive_path, original_path in path_mapping.items():
            if os.path.exists(archive_path):
                try:
                    os.makedirs(os.path.dirname(original_path), exist_ok=True)
                    shutil.move(archive_path, original_path)
                    result.restored_count += 1
                except Exception as e:
                    result.failed_files.append(archive_path)
                    result.errors.append(str(e))

        return result

    def get_storage_stats(self) -> Dict:
        """获取存储空间统计"""
        dup_size = 0
        dup_count = 0
        for root, dirs, files in os.walk(self._duplicate_dir):
            for f in files:
                try:
                    dup_size += os.path.getsize(os.path.join(root, f))
                    dup_count += 1
                except OSError:
                    pass

        junk_size = 0
        junk_count = 0
        for root, dirs, files in os.walk(self._junk_dir):
            for f in files:
                try:
                    junk_size += os.path.getsize(os.path.join(root, f))
                    junk_count += 1
                except OSError:
                    pass

        return {
            "duplicate_dir": self._duplicate_dir,
            "duplicate_count": dup_count,
            "duplicate_size_mb": dup_size / (1024 * 1024),
            "junk_dir": self._junk_dir,
            "junk_count": junk_count,
            "junk_size_mb": junk_size / (1024 * 1024),
        }
