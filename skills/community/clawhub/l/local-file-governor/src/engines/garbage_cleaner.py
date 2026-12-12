"""
安全垃圾清理引擎 (GarbageCleaner)

职责：
- 扫描用户临时文件、第三方软件缓存
- 基于文件后缀+目录特征+修改时间识别垃圾
- 按日期归档至隔离仓
- 四层安全防护拦截
- 不自动删除，支持用户手动恢复
"""

import os
import shutil
from datetime import datetime
from typing import List, Optional
from dataclasses import dataclass, field

from src.core.security_guard import SecurityGuard, ValidationResult, Operation
from src.core.file_lock_detector import FileLockDetector


@dataclass
class JunkFileItem:
    """垃圾文件条目"""
    file_path: str
    file_name: str
    size_bytes: int
    source: str           # 来源标签（桌面/浏览器/设计软件等）
    last_modified: str
    category: str         # 分类（临时文件/日志/缓存/安装包残留）


@dataclass
class QuarantineResult:
    """隔离结果"""
    moved_count: int = 0
    skipped_count: int = 0
    total_size_bytes: int = 0
    quarantine_path: str = ""
    errors: List[str] = field(default_factory=list)
    locked_files: List[str] = field(default_factory=list)


class GarbageCleaner:
    """
    安全垃圾清理引擎

    特性：
    - 仅扫描用户侧临时文件和第三方软件缓存
    - 全局系统资源黑名单强制跳过
    - 按日期创建隔离仓目录
    - 文件占用智能跳过
    - 可视化清单预览
    """

    def __init__(self, config: dict, guard: SecurityGuard):
        """
        初始化垃圾清理引擎

        Args:
            config: 来自 default_config.yaml 的配置
            guard: 安全防护拦截层实例
        """
        self._config = config
        self._guard = guard
        self._lock_detector = FileLockDetector()
        self._junk_extensions = set(config.get("junk_file_extensions", []))
        self._quarantine_dir_name = config.get("quarantine", {}).get("dir_name", "FileCleaner_Backup")

        # 常见缓存目录特征
        self._cache_dir_patterns = [
            "cache", "temp", "tmp", "log", "logs",
            "__pycache__", "node_modules", ".cache",
            "CrashReports", "Crashdumps",
        ]

        # 软件缓存来源标签映射
        self._source_map = {
            "chrome": "浏览器缓存",
            "firefox": "浏览器缓存",
            "edge": "浏览器缓存",
            "opera": "浏览器缓存",
            "wechat": "即时通讯缓存",
            "dingtalk": "即时通讯缓存",
            "wps": "Office缓存",
            "adobe": "设计软件缓存",
            "photoshop": "设计软件缓存",
            "autodesk": "设计软件缓存",
            "npm": "开发工具缓存",
            "pip": "开发工具缓存",
            "nuget": "开发工具缓存",
            "gradle": "开发工具缓存",
            "maven": "开发工具缓存",
        }

    def scan_junk_files(self, partitions: list) -> List[JunkFileItem]:
        """
        扫描垃圾文件

        Args:
            partitions: 可扫描的分区列表

        Returns:
            垃圾文件条目列表
        """
        junk_files = []

        for partition in partitions:
            drive = partition.drive_letter if hasattr(partition, 'drive_letter') else str(partition)
            scan_roots = self._guard.get_scan_roots(drive.rstrip(":"))

            for root_dir in scan_roots:
                if not os.path.isdir(root_dir):
                    continue
                self._scan_directory(root_dir, junk_files)

        return junk_files

    def _scan_directory(self, directory: str, results: List[JunkFileItem]) -> None:
        """递归扫描目录中的垃圾文件"""
        try:
            for root, dirs, files in os.walk(directory):
                # 安全检查：跳过系统目录
                if self._guard.is_system_path(root):
                    dirs.clear()
                    continue

                # 过滤隐藏目录和受保护目录
                dirs[:] = [d for d in dirs if not d.startswith('.') and
                           not self._guard.is_system_path(os.path.join(root, d))]

                for filename in files:
                    file_path = os.path.join(root, filename)
                    item = self._evaluate_file(file_path, root)
                    if item:
                        results.append(item)
        except PermissionError:
            pass
        except Exception:
            pass

    def _evaluate_file(self, file_path: str, parent_dir: str) -> Optional[JunkFileItem]:
        """
        评估文件是否为垃圾

        Args:
            file_path: 文件路径
            parent_dir: 父目录

        Returns:
            JunkFileItem 或 None
        """
        try:
            filename = os.path.basename(file_path)
            ext = os.path.splitext(filename)[1].lower()
            stat = os.stat(file_path)

            # 规则1：临时文件后缀
            if ext in self._junk_extensions:
                return JunkFileItem(
                    file_path=file_path,
                    file_name=filename,
                    size_bytes=stat.st_size,
                    source=self._identify_source(parent_dir),
                    last_modified=datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    category="临时文件"
                )

            # 规则2：缓存目录中的文件（基于目录名特征）
            parent_name = os.path.basename(parent_dir).lower()
            for pattern in self._cache_dir_patterns:
                if pattern in parent_name:
                    return JunkFileItem(
                        file_path=file_path,
                        file_name=filename,
                        size_bytes=stat.st_size,
                        source=self._identify_source(parent_dir),
                        last_modified=datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        category="缓存文件"
                    )

            # 规则3：安装包残留（.exe/.msi 在 Downloads 或 Temp 目录中）
            if ext in ('.exe', '.msi', '.dmg') and self._is_download_or_temp_dir(parent_dir):
                # 修改时间超过30天
                age_days = (datetime.now().timestamp() - stat.st_mtime) / 86400
                if age_days > 30:
                    return JunkFileItem(
                        file_path=file_path,
                        file_name=filename,
                        size_bytes=stat.st_size,
                        source="安装包残留",
                        last_modified=datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        category="安装包残留"
                    )

        except (PermissionError, OSError):
            pass
        return None

    def _identify_source(self, dir_path: str) -> str:
        """识别垃圾文件来源"""
        dir_lower = dir_path.lower()
        for keyword, label in self._source_map.items():
            if keyword in dir_lower:
                return label
        if "download" in dir_lower:
            return "下载目录"
        if "desktop" in dir_lower:
            return "桌面"
        if "temp" in dir_lower or "tmp" in dir_lower:
            return "临时目录"
        return "其他"

    def _is_download_or_temp_dir(self, dir_path: str) -> bool:
        """判断是否为下载或临时目录"""
        dir_lower = dir_path.lower()
        return any(kw in dir_lower for kw in ["download", "temp", "tmp"])

    def quarantine_files(self, file_list: List[JunkFileItem],
                         archive_drive: Optional[str] = None) -> QuarantineResult:
        """
        将垃圾文件移入隔离仓

        Args:
            file_list: 待隔离文件列表
            archive_drive: 归档盘盘符（默认使用配置）

        Returns:
            QuarantineResult 隔离结果
        """
        result = QuarantineResult()
        date_str = datetime.now().strftime(
            self._config.get("quarantine", {}).get("date_format", "%Y-%m-%d")
        )

        # 确定隔离仓路径
        if archive_drive is None:
            archive_drive = "D:"
        quarantine_base = os.path.join(archive_drive.rstrip("\\") + "\\", self._quarantine_dir_name, date_str)
        os.makedirs(quarantine_base, exist_ok=True)
        result.quarantine_path = quarantine_base

        for item in file_list:
            # 安全校验
            op = Operation(operation_type="quarantine", source_path=item.file_path,
                           target_path=os.path.join(quarantine_base, item.file_name))
            validation = self._guard.validate_operation(op)
            if validation != ValidationResult.ALLOWED:
                result.skipped_count += 1
                continue

            # 文件占用检测
            lock_info = self._lock_detector.is_file_locked(item.file_path)
            if lock_info.is_locked:
                result.locked_files.append(item.file_path)
                result.skipped_count += 1
                continue

            # 执行移动
            target_path = os.path.join(quarantine_base, item.file_name)
            # 处理重名
            if os.path.exists(target_path):
                name, ext = os.path.splitext(item.file_name)
                target_path = os.path.join(quarantine_base, f"{name}_{id(item)}{ext}")

            success, error = self._lock_detector.safe_move(item.file_path, target_path)
            if success:
                result.moved_count += 1
                result.total_size_bytes += item.size_bytes
            else:
                result.errors.append(f"{item.file_name}: {error}")
                result.skipped_count += 1

        return result

    def restore_from_quarantine(self, quarantine_path: str, file_name: str,
                                original_path: str) -> bool:
        """
        从隔离仓恢复文件

        Args:
            quarantine_path: 隔离仓中的文件路径
            file_name: 文件名
            original_path: 原始路径

        Returns:
            是否成功恢复
        """
        source = os.path.join(quarantine_path, file_name)
        if not os.path.exists(source):
            return False

        try:
            os.makedirs(os.path.dirname(original_path), exist_ok=True)
            shutil.move(source, original_path)
            return True
        except Exception:
            return False
