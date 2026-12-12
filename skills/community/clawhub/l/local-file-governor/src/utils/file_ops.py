"""
文件读写底层工具 (file_ops)

职责：
- 安全的文件读写操作
- 目录创建与权限检查
- 大文件分块读取
- 文件信息获取
"""

import os
import shutil
from typing import Optional, Generator, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class FileInfo:
    """文件信息"""
    path: str
    name: str
    extension: str
    size_bytes: int
    created_time: datetime
    modified_time: datetime
    is_readable: bool
    is_writable: bool


def get_file_info(file_path: str) -> Optional[FileInfo]:
    """
    获取文件详细信息

    Args:
        file_path: 文件路径

    Returns:
        FileInfo 或 None
    """
    try:
        stat = os.stat(file_path)
        return FileInfo(
            path=file_path,
            name=os.path.basename(file_path),
            extension=os.path.splitext(file_path)[1].lower(),
            size_bytes=stat.st_size,
            created_time=datetime.fromtimestamp(stat.st_ctime),
            modified_time=datetime.fromtimestamp(stat.st_mtime),
            is_readable=os.access(file_path, os.R_OK),
            is_writable=os.access(file_path, os.W_OK),
        )
    except (OSError, PermissionError):
        return None


def safe_copy(source: str, target: str) -> Tuple[bool, Optional[str]]:
    """
    安全复制文件

    Args:
        source: 源路径
        target: 目标路径

    Returns:
        (成功, 错误信息)
    """
    try:
        target_dir = os.path.dirname(target)
        os.makedirs(target_dir, exist_ok=True)
        shutil.copy2(source, target)
        return True, None
    except PermissionError:
        return False, "权限被拒绝"
    except FileNotFoundError:
        return False, "源文件不存在"
    except Exception as e:
        return False, str(e)


def safe_move(source: str, target: str) -> Tuple[bool, Optional[str]]:
    """
    安全移动文件

    Args:
        source: 源路径
        target: 目标路径

    Returns:
        (成功, 错误信息)
    """
    try:
        target_dir = os.path.dirname(target)
        os.makedirs(target_dir, exist_ok=True)
        shutil.move(source, target)
        return True, None
    except PermissionError:
        return False, "权限被拒绝（文件可能被占用）"
    except FileNotFoundError:
        return False, "源文件不存在"
    except Exception as e:
        return False, str(e)


def safe_delete(file_path: str) -> Tuple[bool, Optional[str]]:
    """
    安全删除文件

    Args:
        file_path: 文件路径

    Returns:
        (成功, 错误信息)
    """
    try:
        os.remove(file_path)
        return True, None
    except PermissionError:
        return False, "权限被拒绝"
    except FileNotFoundError:
        return True, None  # 已不存在视为成功
    except Exception as e:
        return False, str(e)


def read_file_chunks(file_path: str, chunk_size: int = 8192) -> Generator[bytes, None, None]:
    """
    分块读取大文件

    Args:
        file_path: 文件路径
        chunk_size: 块大小（字节）

    Yields:
        数据块
    """
    try:
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                yield chunk
    except (PermissionError, OSError):
        return


def read_text_preview(file_path: str, max_chars: int = 2000) -> str:
    """
    读取文本文件预览（前 N 个字符）

    Args:
        file_path: 文件路径
        max_chars: 最大字符数

    Returns:
        文本内容
    """
    encodings = ['utf-8', 'gbk', 'gb2312', 'latin-1']
    for enc in encodings:
        try:
            with open(file_path, 'r', encoding=enc) as f:
                return f.read(max_chars)
        except (UnicodeDecodeError, PermissionError):
            continue
    return ""


def list_files(directory: str, extensions: Optional[set] = None,
               recursive: bool = True) -> list:
    """
    列出目录下的文件

    Args:
        directory: 目录路径
        extensions: 后缀过滤集合（如 {'.pdf', '.doc'}）
        recursive: 是否递归

    Returns:
        文件路径列表
    """
    results = []
    if not os.path.isdir(directory):
        return results

    if recursive:
        for root, dirs, files in os.walk(directory):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for f in files:
                if extensions:
                    ext = os.path.splitext(f)[1].lower()
                    if ext not in extensions:
                        continue
                results.append(os.path.join(root, f))
    else:
        for f in os.listdir(directory):
            full = os.path.join(directory, f)
            if os.path.isfile(full):
                if extensions:
                    ext = os.path.splitext(f)[1].lower()
                    if ext not in extensions:
                        continue
                results.append(full)

    return results
