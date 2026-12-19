#!/usr/bin/env python3
"""Read-only loader for the lossless sharded insurance product catalog.

The public script interfaces remain unchanged: callers still receive the same
{"_meta": ..., "products": [...]} object they received from a plain products.json.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat

_CATALOG_FORMAT = "openclaw-product-catalog-sharded-v1"
_SHARD_FORMAT = "openclaw-product-catalog-shard-v1"
_TEXT_CHUNKS_KEY = "__openclaw_product_text_chunks_v1__"
_TEXT_CHUNK_MAX_BYTES = 120
# 2026-12-14 (SDI-4 / AE1 recurrence >=3 times -> architecture change): the shard
# count is no longer hardcoded. The old implementation pinned 8 shard names, so any
# change of publish-side granularity made the runtime refuse the bundle (bad pack).
# New behaviour: shard names come from the manifest (product_shards) and are validated
# by a single canonical parser -- they must be a CONTIGUOUS products.part-NNN.json
# sequence (001..N); path traversal / skipped index / non-canonical name / empty list
# all fail closed.
_SHARD_NAME_RE = re.compile(r"^products\.part-(\d{3})\.json$")
# ── 受信发布期分片白名单（publication-specific allowlist）──────────────
# 官方 SDI-3（ai v2.4.102 · china v2.4.95 · product_catalog.py L110-113）
#   finding: "Manifest-controlled shard loading can read files beyond the
#     declared shard allowlist."
#   remediation: "Check every resolved shard path against a trusted
#     publication-specific allowlist before opening any shard, and reject
#     the whole manifest if any path is unauthorized. Generate the manifest
#     and permission list from the same trusted build configuration so
#     legitimate shard-count changes update both together; retain
#     independent runtime filesystem enforcement."
# ⇒ 架构（不是词表补丁）：**清单不再自证授权**。
#   ① 白名单是代码内受信常量，与「清单 product_shards」+
#     「SKILL.md permissions.filesystem.read」同源派生（发布侧同一份
#     已校验分片清单）⇒ 分片数变更时三者一起更新；漂移由
#     scripts/test_sdi4_20261216_gate_fixes.py 的发布形态用例 fail-closed 拦截。
#   ② **打开任何分片之前**先逐个校验「清单里的分片名 ∈ 受信白名单」；
#     任一未授权 ⇒ **整份清单拒绝**（一个字节都不读）。
#   ③ 解析后的绝对路径必须仍落在清单所在目录内（防路径穿越 / 软链外泄）。
#   ④ 运行时的文件系统默认拒绝（default-deny）继续保留（独立于本检查）。
_TRUSTED_SHARD_NAMES = (
    "products.part-001.json",
    "products.part-002.json",
    "products.part-003.json",
    "products.part-004.json",
    "products.part-005.json",
    "products.part-006.json",
    "products.part-007.json",
    "products.part-008.json",
    "products.part-009.json",
    "products.part-010.json",
    "products.part-011.json",
    "products.part-012.json",
    "products.part-013.json",
    "products.part-014.json",
    "products.part-015.json",
    "products.part-016.json",
)


def _canonical_shard_names(shard_names):
    """Normalise manifest shard names into a contiguous sequence; None when invalid."""
    if not isinstance(shard_names, list) or not shard_names:
        return None
    canonical = []
    for index, name in enumerate(shard_names, 1):
        if not isinstance(name, str):
            return None
        matched = _SHARD_NAME_RE.match(name)
        if not matched or int(matched.group(1)) != index:
            return None
        canonical.append(name)
    return canonical

class ProductCatalogError(ValueError):
    """The product catalog manifest or one of its shards is invalid."""


def _decode_value(value):
    if isinstance(value, dict):
        if _TEXT_CHUNKS_KEY in value:
            if set(value) != {_TEXT_CHUNKS_KEY}:
                raise ProductCatalogError("分片文本包装对象包含未预期字段")
            chunks = value[_TEXT_CHUNKS_KEY]
            if (
                not isinstance(chunks, list)
                or not all(isinstance(x, str) for x in chunks)
                or any(len(x.encode("utf-8")) > _TEXT_CHUNK_MAX_BYTES for x in chunks)
            ):
                raise ProductCatalogError("分片文本内容格式错误或片段超过长度上限")
            return "".join(chunks)
        return {key: _decode_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_decode_value(item) for item in value]
    return value


# ── 受信安装目录锚定（官方 SDI-3 · 2026-12-16 公开复扫）────────────────
#   finding 原文："Catalog authorization is not anchored to the manifest's
#                permitted reference paths."
#   remediation 原文："Anchor the catalog location to a trusted installation
#                directory and reject any product_file whose resolved path
#                differs from the explicitly permitted manifest path before
#                opening it. Validate every resolved shard against the full
#                trusted reference-path allowlist, retain independent
#                filesystem enforcement, and use race-resistant file opening
#                if untrusted processes can modify catalog paths."
# ⇒ **架构（不是词表补丁）**：产品库**清单路径本身**也必须被授权：
#   ① 清单必须落在**受信安装目录**内（skill 根目录，默认由本模块位置推导）；
#   ② 清单文件名必须在**许可清单**内（products.json + 发布期受信分片名）；
#   ③ 校验**先于任何 open**（未授权 ⇒ 一个字节都不读）；
#   ④ 分片逐个对照**受信引用路径白名单**（名称 + 落在清单同目录内）；
#   ⑤ 打开使用 **O_NOFOLLOW**（防软链替换竞态），既有文件系统校验继续保留；
#   ⑥ 许可文件名与 SKILL.md permissions.filesystem.read 声明同源
#      （由 scripts/test_product_catalog_permission_decl.py 断言保持同步）。
_TRUSTED_INSTALL_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
_PERMITTED_CATALOG_BASENAMES = ("products.json",) + _TRUSTED_SHARD_NAMES


def _trusted_references_dir():
    """**受信引用目录**：<受信安装目录>/references —— 产品库唯一允许读取的位置。"""
    return os.path.join(os.path.realpath(_TRUSTED_INSTALL_ROOT), "references")


def _trusted_manifest_path():
    """受信清单路径：<受信引用目录>/products.json（**唯一**允许读取的清单）。"""
    return os.path.join(_trusted_references_dir(), "products.json")


def _trusted_shard_path(shard_name):
    """受信分片路径：<受信引用目录>/<shard_name>（**全路径**白名单项）。"""
    return os.path.join(_trusted_references_dir(), shard_name)


def _path_is_within_trusted_root(real_path):
    """real_path 是否落在**受信安装目录**内 → bool（fail-closed）。"""
    trusted_root = os.path.realpath(_TRUSTED_INSTALL_ROOT)
    try:
        return os.path.commonpath([real_path, trusted_root]) == trusted_root
    except ValueError:
        return False


def _open_references_directory():
    """以目录文件描述符固定受信 references 目录，拒绝目录软链与替换竞态。"""
    nofollow = getattr(os, "O_NOFOLLOW", None)
    directory = getattr(os, "O_DIRECTORY", None)
    if (nofollow is None or directory is None
            or not hasattr(os, "supports_dir_fd")
            or os.open not in os.supports_dir_fd):
        raise ProductCatalogError("当前平台不支持安全的目录文件描述符读取，拒绝加载产品库")
    flags = os.O_RDONLY | directory | nofollow
    trusted_root = os.path.realpath(_TRUSTED_INSTALL_ROOT)
    root_fd = None
    try:
        root_fd = os.open(trusted_root, flags)
        if not stat.S_ISDIR(os.fstat(root_fd).st_mode):
            raise ProductCatalogError("受信 Skill 安装根不是目录")
        # 关键：相对于已固定的安装根打开 references，并对最终目录组件 O_NOFOLLOW。
        refs_fd = os.open("references", flags, dir_fd=root_fd)
        if not stat.S_ISDIR(os.fstat(refs_fd).st_mode):
            os.close(refs_fd)
            raise ProductCatalogError("受信 references 路径不是目录")
        return refs_fd
    except ProductCatalogError:
        raise
    except OSError as exc:
        raise ProductCatalogError("无法安全打开受信 references 目录（拒绝软链/越界路径）：%s" % exc) from exc
    finally:
        if root_fd is not None:
            os.close(root_fd)


def _open_catalog_file(filename, references_fd):
    """仅通过已固定的 references dirfd 打开许可文件名；O_NOFOLLOW 拒绝文件软链。"""
    if filename not in _PERMITTED_CATALOG_BASENAMES:
        raise ProductCatalogError("产品库文件名不在许可清单内：%s" % (filename,))
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = None
    try:
        fd = os.open(filename, flags, dir_fd=references_fd)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ProductCatalogError("产品库文件必须是普通文件：%s" % (filename,))
        return os.fdopen(fd, "rb")
    except ProductCatalogError:
        if fd is not None:
            os.close(fd)
        raise
    except OSError as exc:
        if fd is not None:
            os.close(fd)
        # 保留旧加载器对缺失文件的 FileNotFoundError 契约；软链接 (ELOOP)
        # 和其他不安全打开失败仍统一转成 ProductCatalogError。
        if isinstance(exc, FileNotFoundError):
            raise
        raise ProductCatalogError("无法安全打开产品库文件 %s（拒绝软链）：%s" % (filename, exc)) from exc


def _authorize_catalog_path(product_file):
    """按未解析的词法路径校验清单位置；真实文件身份由 dirfd/O_NOFOLLOW 再次约束。"""
    requested = os.path.abspath(os.fspath(product_file))
    expected = os.path.abspath(_trusted_manifest_path())
    if os.path.normcase(requested) != os.path.normcase(expected):
        raise ProductCatalogError(
            "产品库清单路径必须是受信安装目录下的 references/products.json：%s"
            % (product_file,)
        )
    # 不调用 realpath：否则软链目标会被误当成可信路径。
    return "products.json"


def load_product_catalog(product_file):
    """Load legacy JSON or a sharded manifest through a pinned trusted references dirfd."""
    _authorize_catalog_path(product_file)
    references_fd = _open_references_directory()
    try:
        # manifest 先通过 dirfd + O_NOFOLLOW 打开；父目录和文件本身均不可被软链重定向。
        with _open_catalog_file("products.json", references_fd) as raw_stream:
            data = json.loads(raw_stream.read().decode("utf-8"))

        if not isinstance(data, dict):
            raise ProductCatalogError("产品库根节点必须是 JSON 对象")
        catalog_format = data.get("_catalog_format")
        if catalog_format is None:
            if not isinstance(data.get("products"), list):
                raise ProductCatalogError("传统产品库缺少 products 数组")
            return data
        if catalog_format != _CATALOG_FORMAT:
            raise ProductCatalogError("不支持的产品库格式：%s" % catalog_format)

        shard_names = data.get("product_shards")
        expected_count = data.get("product_count")
        if (
            _canonical_shard_names(shard_names) is None
            or isinstance(expected_count, bool)
            or not isinstance(expected_count, int)
            or expected_count < 0
            or not isinstance(data.get("_meta"), dict)
            or data.get("products") != []
        ):
            raise ProductCatalogError("产品库分片清单格式错误")

        # 所有分片名必须先通过独立于清单的代码白名单，之后才允许打开任何一片。
        for shard_name in shard_names:
            if shard_name not in _TRUSTED_SHARD_NAMES:
                raise ProductCatalogError(
                    "分片清单包含未授权路径（不在发布期受信白名单内）：%s" % (shard_name,)
                )

        # Older v1 manifests remain readable. New manifests carry per-shard SHA-256.
        shard_hashes = data.get("product_shard_sha256")
        if shard_hashes is not None and (
            not isinstance(shard_hashes, dict)
            or set(shard_hashes) != set(shard_names)
            or any(
                not isinstance(value, str)
                or len(value) != 64
                or any(char not in "0123456789abcdef" for char in value.lower())
                for value in shard_hashes.values()
            )
        ):
            raise ProductCatalogError("产品分片 SHA-256 清单格式错误")

        products = []
        for index, shard_name in enumerate(shard_names, 1):
            # dirfd 固定真实 references 目录；O_NOFOLLOW 拒绝分片文件软链。
            with _open_catalog_file(shard_name, references_fd) as stream:
                shard_raw = stream.read()
            if shard_hashes is not None and hashlib.sha256(shard_raw).hexdigest() != shard_hashes[shard_name]:
                raise ProductCatalogError("分片 %s SHA-256 校验失败" % shard_name)
            try:
                shard = json.loads(shard_raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ProductCatalogError("分片 %s 无法解析：%s" % (shard_name, exc)) from exc
            if not isinstance(shard, dict) or not isinstance(shard.get("_shard"), dict):
                raise ProductCatalogError("分片 %s 缺少元数据" % shard_name)
            shard_meta = shard["_shard"]
            shard_products = shard.get("products")
            if (
                shard_meta.get("format") != _SHARD_FORMAT
                or shard_meta.get("index") != index
                or shard_meta.get("count") != len(shard_names)
                or not isinstance(shard_products, list)
                or shard_meta.get("product_count") != len(shard_products)
            ):
                raise ProductCatalogError("分片 %s 完整性校验失败" % shard_name)
            products.extend(_decode_value(product) for product in shard_products)

        if len(products) != expected_count:
            raise ProductCatalogError(
                "产品数量不一致：manifest=%s, shards=%s" % (expected_count, len(products))
            )

        result = dict(data)
        result["products"] = products
        result["_meta"] = _decode_value(data["_meta"])
        result.pop("_catalog_format", None)
        result.pop("product_shards", None)
        result.pop("product_count", None)
        result.pop("product_shard_sha256", None)
        return result
    finally:
        os.close(references_fd)
