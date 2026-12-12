"""
路径处理工具 (path_utils)

职责：
- 路径规范化与安全检查
- 盘符提取与分区判断
- 相对路径/绝对路径转换
- 路径冲突检测
"""

import os
from pathlib import Path
from typing import Optional, List


def normalize_path(path: str) -> str:
    """
    规范化路径（统一分隔符、去除冗余）

    Args:
        path: 原始路径

    Returns:
        规范化后的路径
    """
    return os.path.normpath(os.path.abspath(path))


def get_drive_letter(path: str) -> str:
    """
    提取路径的盘符

    Args:
        path: 文件路径

    Returns:
        盘符（如 "C:"），无盘符返回空字符串
    """
    norm = os.path.normpath(os.path.abspath(path))
    if len(norm) >= 2 and norm[1] == ":":
        return norm[:2]
    return ""


def is_on_drive(path: str, drive_letter: str) -> bool:
    """
    判断路径是否在指定盘符上

    Args:
        path: 文件路径
        drive_letter: 盘符（如 "C" 或 "C:"）

    Returns:
        True 表示在指定盘
    """
    path_drive = get_drive_letter(path)
    target = drive_letter.upper().rstrip(":") + ":"
    return path_drive.upper() == target


def get_relative_path(file_path: str, base_dir: str) -> str:
    """
    获取相对路径

    Args:
        file_path: 文件路径
        base_dir: 基准目录

    Returns:
        相对路径字符串
    """
    try:
        return os.path.relpath(file_path, base_dir)
    except ValueError:
        return file_path


def ensure_unique_path(target_path: str) -> str:
    """
    确保路径唯一（重名时自动添加后缀）

    Args:
        target_path: 目标路径

    Returns:
        唯一路径
    """
    if not os.path.exists(target_path):
        return target_path

    name, ext = os.path.splitext(target_path)
    counter = 1
    while os.path.exists(f"{name}_{counter}{ext}"):
        counter += 1
    return f"{name}_{counter}{ext}"


def is_subpath(child: str, parent: str) -> bool:
    """
    判断 child 是否为 parent 的子路径

    Args:
        child: 子路径
        parent: 父路径

    Returns:
        True 表示 child 在 parent 之下
    """
    child_norm = normalize_path(child).lower()
    parent_norm = normalize_path(parent).lower()
    return child_norm.startswith(parent_norm + os.sep) or child_norm == parent_norm


def get_directory_size(directory: str) -> int:
    """
    计算目录总大小（字节）

    Args:
        directory: 目录路径

    Returns:
        总大小（字节）
    """
    total = 0
    try:
        for root, dirs, files in os.walk(directory):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
    except PermissionError:
        pass
    return total


def find_conflicts(source_paths: List[str], target_dir: str) -> List[tuple]:
    """
    检测路径冲突（源文件移动后是否与已有文件重名）

    Args:
        source_paths: 源文件路径列表
        target_dir: 目标目录

    Returns:
        冲突列表 [(source, existing_target)]
    """
    conflicts = []
    for source in source_paths:
        filename = os.path.basename(source)
        target = os.path.join(target_dir, filename)
        if os.path.exists(target):
            conflicts.append((source, target))
    return conflicts


def human_readable_size(size_bytes: int) -> str:
    """
    将字节数转为人类可读格式

    Args:
        size_bytes: 字节数

    Returns:
        格式化字符串（如 "1.5 GB"）
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(size_bytes) < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"
