#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""整文件完整性校验：读取服务端权威摘要，下载完成后核对。

支持三种服务端摘要：
  - x-oss-hash-crc64ecma：夸克 / 阿里云 OSS 整对象 CRC64/XZ（ECMA-182 反射）
  - Content-MD5 / ETag（32 位 hex）：百度 PCS 整对象 MD5
  - x-bs-meta-crc32：百度 PCS 元数据 CRC32（兜底）

CRC64 优先调用随包编译的 crc64_fast.dll（slice-by-8，吞吐 >1GB/s）；
无 DLL 时回退纯 Python 查表实现（约 3-4 MB/s，仅小文件校验）。
"""

import ctypes
import hashlib
import os
import re
import sys
import zlib

_MASK = 0xFFFFFFFFFFFFFFFF
_POLY = 0xC96C5795D7870F42  # CRC64/XZ reflected (OSS x-oss-hash-crc64ecma)
_T0 = []
for _i in range(256):
    _c = _i
    for _ in range(8):
        _c = (_c >> 1) ^ _POLY if _c & 1 else _c >> 1
    _T0.append(_c)
_T = [_T0]
for _k in range(1, 8):
    _T.append([_T0[p & 0xff] ^ (p >> 8) for p in _T[-1]])

_native = None
_native_tried = False


def _get_native():
    global _native, _native_tried
    if _native_tried:
        return _native
    _native_tried = True
    if os.name != "nt":
        return None
    bases = [os.path.dirname(os.path.abspath(__file__))]
    if getattr(sys, "frozen", False):
        bases.insert(0, getattr(sys, "_MEIPASS", os.path.dirname(sys.executable)))
    for base in bases:
        dll = os.path.join(base, "crc64_fast.dll")
        if not os.path.exists(dll):
            continue
        try:
            lib = ctypes.CDLL(dll)
            fn = lib.crc64_ecma_file
            fn.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint64)]
            fn.restype = ctypes.c_int
            _native = fn
            break
        except Exception:
            pass
    return _native


def crc64_file(path, max_python_mb=128):
    """返回整文件 CRC64-ECMA-182 整数；无法计算时返回 None。"""
    fn = _get_native()
    if fn is not None:
        out = ctypes.c_uint64()
        try:
            if fn(os.path.abspath(path), ctypes.byref(out)) == 0:
                return int(out.value)
        except Exception:
            pass
        return None
    # 纯 Python 回退：超大文件不阻塞界面，只做大小校验
    if os.path.getsize(path) > max_python_mb * 1024 * 1024:
        return None
    crc = _MASK
    t0 = _T0
    with open(path, "rb") as f:
        while True:
            buf = f.read(262144)
            if not buf:
                break
            i, n = 0, len(buf)
            while i + 8 <= n:
                crc ^= int.from_bytes(buf[i:i + 8], "little")
                crc = (_T[7][crc & 0xff] ^ _T[6][(crc >> 8) & 0xff] ^
                       _T[5][(crc >> 16) & 0xff] ^ _T[4][(crc >> 24) & 0xff] ^
                       _T[3][(crc >> 32) & 0xff] ^ _T[2][(crc >> 40) & 0xff] ^
                       _T[1][(crc >> 48) & 0xff] ^ _T[0][crc >> 56])
                i += 8
            while i < n:
                crc = t0[(crc ^ buf[i]) & 0xff] ^ (crc >> 8)
                i += 1
    return crc ^ _MASK


_MD5_RE = re.compile(r"^[0-9a-fA-F]{32}$")


def digest_from_headers(headers):
    """从 HTTP 响应头提取服务端权威摘要，返回 (kind, expected) 或 None。"""
    if not headers:
        return None
    try:
        v = headers.get("x-oss-hash-crc64ecma") or ""
        if v.strip().isdigit():
            val = int(v.strip())
            if 0 <= val <= _MASK:
                return ("crc64", val)
        md5 = headers.get("Content-MD5") or headers.get("content-md5") or ""
        md5 = md5.strip().strip('"')
        if _MD5_RE.match(md5):
            return ("md5", md5.lower())
        etag = headers.get("ETag") or headers.get("etag") or ""
        etag = etag.strip().strip('"')
        if _MD5_RE.match(etag):
            return ("md5", etag.lower())
        c32 = headers.get("x-bs-meta-crc32") or ""
        if c32.strip().isdigit():
            return ("crc32", int(c32.strip()) & 0xFFFFFFFF)
    except Exception:
        pass
    return None


def compute_digest(path, kind):
    """按指定算法计算整文件摘要，返回可与 expected 直接比较的值。"""
    if kind == "md5":
        h = hashlib.md5()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
    if kind == "crc32":
        c = 0
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                c = zlib.crc32(chunk, c)
        return c & 0xFFFFFFFF
    if kind == "crc64":
        return crc64_file(path)
    return None


def verify_digest(path, expected):
    """校验整文件摘要，返回 (状态, 说明)。

    状态为 True（通过）、False（不通过）或 None（未验证：无法取得或计算服务端摘要，
    仅完成大小校验）。expected 为 (kind, value) 或 None。
    """
    if not expected:
        return None, "unverified"
    kind, want = expected
    got = compute_digest(path, kind)
    if got is None:
        return None, f"{kind.upper()} unverified"
    if got == want:
        return True, f"{kind.upper()} {got}"
    return False, f"{kind.upper()} expected={want} got={got}"
