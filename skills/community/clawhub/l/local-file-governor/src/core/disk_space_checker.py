"""
磁盘空间检测模块 (DiskSpaceChecker)

职责：
- 获取所有磁盘分区的空间信息
- 校验目标归档盘剩余空间是否足够
- 提供自动换盘建议
"""

import os
import shutil
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class DiskInfo:
    """磁盘信息"""
    drive: str
    label: str
    total_gb: float
    free_gb: float
    used_gb: float
    usage_percent: float


class DiskSpaceChecker:
    """
    磁盘空间检测器

    特性：
    - 枚举所有可用磁盘分区
    - 计算空间使用率
    - 校验归档空间是否足够
    - 提供自动换盘建议（按剩余空间排序）
    """

    def __init__(self):
        """初始化磁盘空间检测器"""
        pass

    def get_disk_info(self, drive_letter: str) -> Optional[DiskInfo]:
        """
        获取指定盘符的空间信息

        Args:
            drive_letter: 盘符（如 "C" 或 "C:"）

        Returns:
            DiskInfo 或 None（盘符不存在时）
        """
        drive = drive_letter.upper().rstrip(":\\") + ":\\"
        try:
            usage = shutil.disk_usage(drive)
            # 尝试获取卷标
            label = self._get_volume_label(drive)
            return DiskInfo(
                drive=drive.rstrip("\\"),
                label=label,
                total_gb=usage.total / (1024 ** 3),
                free_gb=usage.free / (1024 ** 3),
                used_gb=usage.used / (1024 ** 3),
                usage_percent=(usage.used / usage.total) * 100 if usage.total > 0 else 0
            )
        except (FileNotFoundError, OSError):
            return None

    def get_all_disks_info(self) -> List[Dict]:
        """
        获取所有磁盘分区信息

        Returns:
            磁盘信息字典列表
        """
        results = []
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            drive_path = f"{letter}:\\"
            if os.path.exists(drive_path):
                info = self.get_disk_info(letter)
                if info:
                    results.append({
                        "drive": info.drive,
                        "label": info.label,
                        "total_gb": round(info.total_gb, 1),
                        "free_gb": round(info.free_gb, 1),
                        "used_gb": round(info.used_gb, 1),
                        "usage_percent": round(info.usage_percent, 1),
                    })
        return results

    def check_space(self, drive_letter: str, required_bytes: int) -> bool:
        """
        校验目标盘是否有足够空间

        Args:
            drive_letter: 目标盘符
            required_bytes: 需要的字节数

        Returns:
            True 表示空间足够
        """
        info = self.get_disk_info(drive_letter)
        if info is None:
            return False
        return info.free_gb * (1024 ** 3) > required_bytes

    def get_drives_sorted_by_free_space(self, exclude_drives: Optional[List[str]] = None) -> List[DiskInfo]:
        """
        按剩余空间排序获取所有数据盘

        Args:
            exclude_drives: 排除的盘符列表（系统盘、锁定盘）

        Returns:
            按剩余空间降序排列的磁盘信息列表
        """
        exclude = set()
        if exclude_drives:
            for d in exclude_drives:
                exclude.add(d.upper().rstrip(":\\") + ":")

        all_disks = []
        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            drive_path = f"{letter}:\\"
            if os.path.exists(drive_path):
                drive_key = f"{letter}:"
                if drive_key not in exclude:
                    info = self.get_disk_info(letter)
                    if info:
                        all_disks.append(info)

        all_disks.sort(key=lambda d: d.free_gb, reverse=True)
        return all_disks

    def suggest_archive_drive(self, required_bytes: int, exclude_drives: Optional[List[str]] = None) -> Optional[str]:
        """
        推荐归档盘（剩余空间最大的可用盘）

        Args:
            required_bytes: 需要的空间
            exclude_drives: 排除的盘符

        Returns:
            推荐的盘符，或 None（无可用盘）
        """
        drives = self.get_drives_sorted_by_free_space(exclude_drives)
        for drive in drives:
            if drive.free_gb * (1024 ** 3) > required_bytes:
                return drive.drive
        return None

    def _get_volume_label(self, drive_path: str) -> str:
        """获取磁盘卷标"""
        try:
            import ctypes
            volume_name_buffer = ctypes.create_unicode_buffer(261)
            ctypes.windll.kernel32.GetVolumeInformationW(
                drive_path, volume_name_buffer, 261, None, None, None, None, 0
            )
            return volume_name_buffer.value or ""
        except Exception:
            return ""
