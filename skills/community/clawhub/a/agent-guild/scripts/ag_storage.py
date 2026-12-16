"""Strict local file primitives. No directory traversal or link following."""
import json
import math
import os
import stat
from pathlib import Path


class StorageError(Exception):
    def __init__(self, code, message, exit_code=1, **details):
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code
        self.details = details


def _require(condition, message, code="invalid_data"):
    if not condition:
        raise StorageError(code, message)


def _node(path, kind=None, missing=False):
    """只检查实际节点；不使用会跟随符号链接的 exists/is_file。"""
    try:
        info = path.lstat()
    except FileNotFoundError:
        if missing:
            return None
        raise StorageError("missing_data", "数据缺失：" + str(path))
    _require(not stat.S_ISLNK(info.st_mode) and
             not (getattr(info, "st_file_attributes", 0) & 0x400),
             "拒绝符号链接或重解析点：" + str(path), "unsafe_path")
    _require(stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode),
             "拒绝非普通文件节点：" + str(path), "unsafe_path")
    if stat.S_ISREG(info.st_mode):
        _require(info.st_nlink == 1, "拒绝硬链接：" + str(path), "unsafe_path")
    if kind == "file":
        _require(stat.S_ISREG(info.st_mode), "需要普通文件：" + str(path), "unsafe_path")
    if kind == "dir":
        _require(stat.S_ISDIR(info.st_mode), "需要目录：" + str(path), "unsafe_path")
    return info


def _path(path, kind=None, missing=False):
    _require(path.is_absolute() and ".." not in path.parts, "需要无路径穿越的绝对路径", "unsafe_path")
    current = Path(path.anchor)
    for part in path.parts[1:-1]:
        current = current / part
        _node(current, "dir")
    return _node(path, kind, missing)


def _mkdir(path):
    if _path(path, "dir", missing=True) is None:
        path.mkdir(mode=0o700, exist_ok=True)
        _path(path, "dir")


def _read_bytes(path, limit=None):
    before = _path(path, "file")
    _require(bool(before.st_mode & 0o444), "文件没有读取权限：" + str(path), "permission_denied")
    if limit is not None:
        _require(before.st_size <= limit, "数据文件过大：" + str(path))
    try:
        descriptor = os.open(str(path), os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) |
                             getattr(os, 'O_BINARY', 0))
    except PermissionError as exc:
        # An ACL can deny access independently of the POSIX mode bits.
        raise StorageError('permission_denied', 'Cannot read file: ' + str(path)) from exc
    with os.fdopen(descriptor, "rb") as stream:
        opened = os.fstat(stream.fileno())
        _require((before.st_dev, before.st_ino) == (opened.st_dev, opened.st_ino) and
                 stat.S_ISREG(opened.st_mode) and opened.st_nlink == 1,
                 "文件读取期间发生变化", "unsafe_path")
        data = stream.read() if limit is None else stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    _require((opened.st_size, opened.st_mtime_ns) == (after.st_size, after.st_mtime_ns) and
             len(data) == after.st_size, "文件读取期间发生变化", "data_changed")
    if limit is not None:
        _require(len(data) <= limit, "数据文件过大")
    return data


def root_path(directory):
    root = Path(directory).expanduser().absolute()
    _node(root, 'dir')
    return root.resolve(strict=True)


def strict_json(data):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError('duplicate JSON field')
        return obj

    def invalid(_):
        raise ValueError('invalid number')

    def finite(text):
        value = float(text)
        if not math.isfinite(value):
            raise ValueError('out-of-range number')
        return value

    try:
        return json.loads(data, object_pairs_hook=unique, parse_constant=invalid, parse_float=finite)
    except RecursionError as exc:
        raise ValueError('nested JSON exceeds limit') from exc


def _sync_dir(path):
    if os.name != "nt":
        descriptor = os.open(str(path), os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def _write_bytes(path, data):
    _path(path, "file", missing=True)
    descriptor = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                         getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    _sync_dir(path.parent)


def _write_json(api, path, value):
    _path(path, "file", missing=True)
    api.atomic_write_json(path, value)  # flush the writer before replacing
    _sync_dir(path.parent)
