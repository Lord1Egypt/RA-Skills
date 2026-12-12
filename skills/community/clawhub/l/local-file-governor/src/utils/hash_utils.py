"""
文件哈希计算工具 (hash_utils)

职责：
- 计算文件 MD5/SHA256 哈希
- 快速指纹（首尾采样 + 大小）
- 支持大文件分块计算
"""

import os
import hashlib
from typing import Optional


def compute_md5(file_path: str, chunk_size: int = 8192) -> Optional[str]:
    """
    计算文件完整 MD5 哈希

    Args:
        file_path: 文件路径
        chunk_size: 分块大小

    Returns:
        MD5 哈希字符串或 None
    """
    try:
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                hasher.update(chunk)
        return hasher.hexdigest()
    except (PermissionError, OSError):
        return None


def compute_sha256(file_path: str, chunk_size: int = 8192) -> Optional[str]:
    """
    计算文件完整 SHA256 哈希

    Args:
        file_path: 文件路径
        chunk_size: 分块大小

    Returns:
        SHA256 哈希字符串或 None
    """
    try:
        hasher = hashlib.sha256()
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                hasher.update(chunk)
        return hasher.hexdigest()
    except (PermissionError, OSError):
        return None


def quick_hash(file_path: str, sample_size: int = 4096) -> Optional[str]:
    """
    快速文件指纹（读取首尾各 sample_size 字节 + 文件大小）

    适用于大批量重复文件初筛，速度远快于完整哈希。

    Args:
        file_path: 文件路径
        sample_size: 采样大小（字节）

    Returns:
        快速哈希字符串或 None
    """
    try:
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            return None

        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            # 读取头部
            hasher.update(f.read(sample_size))

            # 如果文件足够大，读取尾部
            if file_size > sample_size * 2:
                f.seek(-sample_size, 2)
                hasher.update(f.read(sample_size))

        # 加入文件大小
        hasher.update(str(file_size).encode('utf-8'))
        return hasher.hexdigest()
    except (PermissionError, OSError):
        return None


def full_hash(file_path: str) -> Optional[str]:
    """
    完整文件哈希（用于最终确认重复）

    Args:
        file_path: 文件路径

    Returns:
        SHA256 哈希字符串或 None
    """
    return compute_sha256(file_path)


def hash_directory_files(directory: str, extensions: Optional[set] = None) -> dict:
    """
    批量计算目录下文件哈希

    Args:
        directory: 目录路径
        extensions: 后缀过滤

    Returns:
        {hash_value: [file_paths]} 字典
    """
    hash_map = {}
    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for filename in files:
            if extensions:
                ext = os.path.splitext(filename)[1].lower()
                if ext not in extensions:
                    continue
            file_path = os.path.join(root, filename)
            h = quick_hash(file_path)
            if h:
                if h not in hash_map:
                    hash_map[h] = []
                hash_map[h].append(file_path)
    return hash_map
