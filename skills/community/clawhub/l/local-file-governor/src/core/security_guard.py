"""
文件安全防护拦截层 (SecurityGuard)

四层安全防护：
1. 系统底层拦截：匹配系统核心文件黑名单
2. 用户自定义拦截：用户锁定分区全部拦截
3. C 盘差异化拦截：仅放行用户个人目录
4. 业务项目目录锁定：AI 识别的成套项目包拦截
"""

import os
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass, field
from enum import Enum


class ValidationResult(Enum):
    """操作验证结果"""
    ALLOWED = "allowed"
    BLOCKED_SYSTEM = "blocked_system"
    BLOCKED_LOCKED_PARTITION = "blocked_locked_partition"
    BLOCKED_PROJECT_DIR = "blocked_project_dir"
    BLOCKED_PROTECTED_EXT = "blocked_protected_extension"
    BLOCKED_PERMANENT_EXCLUDE = "blocked_permanent_exclude"


@dataclass
class Operation:
    """文件操作描述"""
    operation_type: str  # move / delete / copy
    source_path: str
    target_path: Optional[str] = None


@dataclass
class SecurityGuardConfig:
    """安全防护配置"""
    system_core_dirs: List[str] = field(default_factory=list)
    windows_subdirs: List[str] = field(default_factory=list)
    users_protected_subdirs: List[str] = field(default_factory=list)
    system_drive_allowed_dirs: List[str] = field(default_factory=list)
    permanent_exclude: List[str] = field(default_factory=list)
    protected_extensions: List[str] = field(default_factory=list)


class SecurityGuard:
    """
    文件安全防护拦截层

    职责：
    - 判断路径是否为系统核心目录
    - 判断路径是否属于用户锁定分区
    - 验证文件操作是否安全
    - 维护受保护项目目录列表
    """

    def __init__(self, blacklist_config: dict):
        """
        初始化安全防护层

        Args:
            blacklist_config: 来自 system_blacklist.yaml 的配置字典
        """
        self._system_core_dirs = [d.lower() for d in blacklist_config.get("system_core_dirs", [])]
        self._windows_subdirs = [d.lower() for d in blacklist_config.get("windows_subdirs", [])]
        self._users_protected_subdirs = [d.lower() for d in blacklist_config.get("users_protected_subdirs", [])]
        self._system_drive_allowed_dirs = blacklist_config.get("system_drive_allowed_dirs", [])
        self._permanent_exclude = [p.lower() for p in blacklist_config.get("permanent_exclude", [])]
        self._protected_extensions = [e.lower() for e in blacklist_config.get("protected_extensions", [])]

        # 运行时动态添加
        self._locked_partitions: set = set()  # 用户锁定的分区盘符
        self._protected_project_dirs: List[str] = []  # AI 识别的受保护项目目录
        self._user_whitelist_dirs: List[str] = []  # 用户自定义白名单目录
        self._system_drive: str = ""  # 系统盘盘符（如 "C"）

    def set_system_drive(self, drive_letter: str) -> None:
        """设置系统盘盘符"""
        self._system_drive = drive_letter.upper().rstrip(":\\")

    def add_locked_partition(self, drive_letter: str) -> None:
        """添加锁定分区"""
        self._locked_partitions.add(drive_letter.upper().rstrip(":\\") + ":")

    def remove_locked_partition(self, drive_letter: str) -> None:
        """移除锁定分区"""
        key = drive_letter.upper().rstrip(":\\") + ":"
        self._locked_partitions.discard(key)

    def add_protected_project_dir(self, dir_path: str) -> None:
        """添加 AI 识别的受保护项目目录"""
        self._protected_project_dirs.append(os.path.normpath(dir_path).lower())

    def add_user_whitelist_dir(self, dir_path: str) -> None:
        """添加用户自定义白名单目录"""
        self._user_whitelist_dirs.append(os.path.normpath(dir_path).lower())

    def is_system_path(self, path: str) -> bool:
        """
        判断路径是否为系统核心目录

        Args:
            path: 待检查的文件/目录路径

        Returns:
            True 表示属于系统核心目录，禁止操作
        """
        norm_path = os.path.normpath(path).lower()
        path_parts = Path(norm_path).parts

        # 检查是否在系统盘
        if len(path_parts) > 0:
            drive = path_parts[0].rstrip("\\")
            if drive.upper() == f"{self._system_drive}:":
                # 检查是否在白名单用户目录内
                if self._is_in_allowed_user_dir(norm_path):
                    return False
                # 检查是否匹配系统核心目录
                if len(path_parts) > 1:
                    top_dir = path_parts[1]
                    if top_dir in self._system_core_dirs:
                        return True
                # 检查 Windows 子目录
                for sub in self._windows_subdirs:
                    if sub.replace("\\", os.sep) in norm_path:
                        return True

        # 检查永久排除项
        filename = os.path.basename(norm_path)
        for exclude in self._permanent_exclude:
            if exclude.startswith("*"):
                if filename.endswith(exclude[1:]):
                    return True
            elif filename == exclude:
                return True

        return False

    def is_locked_partition(self, path: str) -> bool:
        """
        判断路径是否属于用户锁定分区

        Args:
            path: 待检查路径

        Returns:
            True 表示属于锁定分区
        """
        norm_path = os.path.normpath(path)
        if len(norm_path) >= 2 and norm_path[1] == ":":
            drive = norm_path[:2].upper()
            return drive in self._locked_partitions
        return False

    def is_protected_project_dir(self, path: str) -> bool:
        """判断路径是否在受保护项目目录内"""
        norm_path = os.path.normpath(path).lower()
        for protected in self._protected_project_dirs:
            if norm_path.startswith(protected):
                return True
        return False

    def is_protected_extension(self, path: str) -> bool:
        """判断文件后缀是否为受保护类型"""
        ext = os.path.splitext(path)[1].lower()
        return ext in self._protected_extensions

    def _is_in_allowed_user_dir(self, norm_path: str) -> bool:
        """检查路径是否在系统盘允许的用户目录内"""
        username = os.environ.get("USERNAME", "")
        for allowed in self._system_drive_allowed_dirs:
            allowed_resolved = allowed.replace("{username}", username).replace("\\", os.sep).lower()
            if allowed_resolved in norm_path:
                return True
        return False

    def validate_operation(self, operation: Operation) -> ValidationResult:
        """
        验证文件操作是否安全

        Args:
            operation: 文件操作描述

        Returns:
            ValidationResult 枚举值
        """
        source = operation.source_path

        # 第一层：系统核心黑名单
        if self.is_system_path(source):
            return ValidationResult.BLOCKED_SYSTEM

        # 第二层：用户锁定分区
        if self.is_locked_partition(source):
            return ValidationResult.BLOCKED_LOCKED_PARTITION

        # 第三层：AI 项目保护目录
        if self.is_protected_project_dir(source):
            return ValidationResult.BLOCKED_PROJECT_DIR

        # 第四层：受保护文件后缀
        if self.is_protected_extension(source):
            return ValidationResult.BLOCKED_PROTECTED_EXT

        # 检查永久排除
        filename = os.path.basename(source).lower()
        for exclude in self._permanent_exclude:
            if exclude.startswith("*"):
                if filename.endswith(exclude[1:]):
                    return ValidationResult.BLOCKED_PERMANENT_EXCLUDE
            elif filename == exclude:
                return ValidationResult.BLOCKED_PERMANENT_EXCLUDE

        return ValidationResult.ALLOWED

    def get_scan_roots(self, drive_letter: str) -> List[str]:
        """
        获取指定盘符下允许扫描的根目录列表

        Args:
            drive_letter: 盘符（如 "C"）

        Returns:
            允许扫描的目录路径列表
        """
        drive = drive_letter.upper().rstrip(":\\")
        drive_root = f"{drive}:\\"

        if drive == self._system_drive:
            # 系统盘：仅返回白名单用户目录
            username = os.environ.get("USERNAME", "")
            allowed = []
            for pattern in self._system_drive_allowed_dirs:
                resolved = pattern.replace("{username}", username)
                full_path = os.path.join(drive_root, resolved)
                if os.path.isdir(full_path):
                    allowed.append(full_path)
            return allowed
        else:
            # 数据盘：检查是否锁定
            if f"{drive}:" in self._locked_partitions:
                return []
            return [drive_root]
