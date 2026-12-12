"""
磁盘分区管控引擎 (PartitionManager)

职责：
- 自动识别系统盘并开启保护模式
- 扫描所有磁盘分区并展示信息
- 支持用户锁定/解锁指定分区
- 归档盘空间检测与自动分流
- 提供可扫描分区列表（过滤系统黑名单和锁定分区）
"""

import os
import json
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass, field

from src.core.security_guard import SecurityGuard
from src.core.disk_space_checker import DiskSpaceChecker, DiskInfo


@dataclass
class PartitionInfo:
    """分区信息"""
    drive_letter: str       # 盘符（如 "C:"）
    label: str              # 卷标
    total_space_gb: float   # 总空间（GB）
    free_space_gb: float    # 剩余空间（GB）
    is_system: bool         # 是否系统盘
    is_locked: bool         # 是否被用户锁定
    file_system: str        # 文件系统类型


@dataclass
class SpaceCheckResult:
    """空间校验结果"""
    sufficient: bool        # 空间是否充足
    target_drive: str       # 目标归档盘
    required_gb: float      # 需要的空间（GB）
    available_gb: float     # 可用空间（GB）
    alternative_drives: List[str] = field(default_factory=list)  # 备选盘符


class PartitionManager:
    """
    磁盘分区管控引擎

    特性：
    - 系统盘自动识别与强制保护
    - 用户锁定分区管理（持久化至配置文件）
    - 归档盘智能选择与空间校验
    - 与安全拦截层联动
    """

    def __init__(self, config: dict):
        """
        初始化分区管理器

        Args:
            config: 来自 default_config.yaml 的配置字典
        """
        self._config = config
        self._partitions: List[PartitionInfo] = []
        self._locked_partitions: set = set()
        self._system_drive: str = ""
        self._archive_drive: Optional[str] = None
        self._checker = DiskSpaceChecker()
        self._guard: Optional[SecurityGuard] = None

        # 持久化锁定状态的文件路径
        self._state_file = os.path.join(
            Path(__file__).parent.parent.parent, "data", "partition_state.json"
        )
        self._load_state()

    def set_security_guard(self, guard: SecurityGuard) -> None:
        """关联安全防护层"""
        self._guard = guard

    def scan_partitions(self) -> List[PartitionInfo]:
        """
        扫描所有磁盘分区

        Returns:
            PartitionInfo 列表
        """
        # 识别系统盘
        self._system_drive = os.environ.get("SYSTEMDRIVE", "C:").rstrip("\\")
        if len(self._system_drive) == 2 and self._system_drive[1] == ":":
            pass
        else:
            self._system_drive = "C:"

        self._partitions = []

        for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            drive_path = f"{letter}:\\"
            if os.path.exists(drive_path):
                disk_info = self._checker.get_disk_info(letter)
                if disk_info:
                    is_system = f"{letter}:" == self._system_drive
                    is_locked = f"{letter}:" in self._locked_partitions

                    partition = PartitionInfo(
                        drive_letter=f"{letter}:",
                        label=disk_info.label,
                        total_space_gb=disk_info.total_gb,
                        free_space_gb=disk_info.free_gb,
                        is_system=is_system,
                        is_locked=is_locked,
                        file_system="NTFS"  # 简化处理
                    )
                    self._partitions.append(partition)

        # 同步到安全防护层
        if self._guard:
            self._guard.set_system_drive(self._system_drive.rstrip(":"))
            for locked in self._locked_partitions:
                self._guard.add_locked_partition(locked)

        return self._partitions

    def get_default_archive_drive(self) -> str:
        """
        获取默认归档盘（剩余空间最大的非系统、非锁定盘）

        Returns:
            归档盘盘符（如 "D:"）
        """
        if self._archive_drive:
            return self._archive_drive

        candidates = [
            p for p in self._partitions
            if not p.is_system and not p.is_locked
        ]
        if not candidates:
            # 回退到系统盘的用户目录
            return self._system_drive

        candidates.sort(key=lambda p: p.free_space_gb, reverse=True)
        self._archive_drive = candidates[0].drive_letter
        return self._archive_drive

    def set_archive_drive(self, drive_letter: str) -> None:
        """手动设置归档盘"""
        drive = drive_letter.upper().rstrip(":\\") + ":"
        self._archive_drive = drive

    def lock_partition(self, drive_letter: str) -> bool:
        """
        锁定分区（禁止扫描和修改）

        Args:
            drive_letter: 盘符

        Returns:
            是否成功
        """
        drive = drive_letter.upper().rstrip(":\\") + ":"
        # 不允许锁定系统盘
        if drive == self._system_drive:
            return False
        self._locked_partitions.add(drive)
        if self._guard:
            self._guard.add_locked_partition(drive)
        self._save_state()
        return True

    def unlock_partition(self, drive_letter: str) -> bool:
        """
        解锁分区

        Args:
            drive_letter: 盘符

        Returns:
            是否成功
        """
        drive = drive_letter.upper().rstrip(":\\") + ":"
        self._locked_partitions.discard(drive)
        if self._guard:
            self._guard.remove_locked_partition(drive)
        self._save_state()
        return True

    def is_path_allowed(self, path: str) -> bool:
        """
        判断路径是否允许访问

        Args:
            path: 文件/目录路径

        Returns:
            True 表示允许
        """
        if self._guard:
            if self._guard.is_system_path(path):
                return False
            if self._guard.is_locked_partition(path):
                return False
        return True

    def get_scannable_partitions(self) -> List[PartitionInfo]:
        """
        获取可扫描的分区列表（排除锁定分区）

        Returns:
            可扫描的 PartitionInfo 列表
        """
        return [p for p in self._partitions if not p.is_locked]

    def get_scan_roots(self) -> List[str]:
        """
        获取所有允许扫描的根目录

        Returns:
            目录路径列表
        """
        roots = []
        for p in self._partitions:
            if p.is_locked:
                continue
            if self._guard:
                scan_dirs = self._guard.get_scan_roots(p.drive_letter)
                roots.extend(scan_dirs)
            else:
                roots.append(f"{p.drive_letter}\\")
        return roots

    def check_archive_space(self, required_bytes: int) -> SpaceCheckResult:
        """
        校验归档盘空间是否充足

        Args:
            required_bytes: 需要的字节数

        Returns:
            SpaceCheckResult 校验结果
        """
        target = self.get_default_archive_drive()
        disk_info = self._checker.get_disk_info(target.rstrip(":"))

        required_gb = required_bytes / (1024 ** 3)
        available_gb = disk_info.free_gb if disk_info else 0

        # 获取备选盘
        exclude = [self._system_drive] + list(self._locked_partitions)
        alternatives = self._checker.get_drives_sorted_by_free_space(exclude)
        alt_drives = [d.drive for d in alternatives if d.drive != target]

        return SpaceCheckResult(
            sufficient=available_gb > required_gb,
            target_drive=target,
            required_gb=required_gb,
            available_gb=available_gb,
            alternative_drives=alt_drives
        )

    def _load_state(self) -> None:
        """从文件加载锁定状态"""
        if os.path.exists(self._state_file):
            try:
                with open(self._state_file, "r", encoding="utf-8") as f:
                    state = json.load(f)
                    self._locked_partitions = set(state.get("locked_partitions", []))
                    self._archive_drive = state.get("archive_drive")
            except (json.JSONDecodeError, IOError):
                pass

    def _save_state(self) -> None:
        """持久化锁定状态"""
        os.makedirs(os.path.dirname(self._state_file), exist_ok=True)
        state = {
            "locked_partitions": list(self._locked_partitions),
            "archive_drive": self._archive_drive
        }
        with open(self._state_file, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
