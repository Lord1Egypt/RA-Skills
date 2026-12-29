""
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
_SHARD_NAME_RE = re.compile(r"^products\.part-(\d{3})\.json$")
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
    ""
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
    ""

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

_TRUSTED_INSTALL_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
_PERMITTED_CATALOG_BASENAMES = ("products.json",) + _TRUSTED_SHARD_NAMES

def _trusted_references_dir():
    ""
    return os.path.join(os.path.abspath(_TRUSTED_INSTALL_ROOT), "references")

def _trusted_manifest_path():
    ""
    return os.path.join(_trusted_references_dir(), "products.json")

def _trusted_shard_path(shard_name):
    ""
    return os.path.join(_trusted_references_dir(), shard_name)

def _open_catalog_file(path):
    ""
    absolute_path = os.path.abspath(os.fspath(path))
    trusted_root = os.path.abspath(_TRUSTED_INSTALL_ROOT)
    trusted_refs = os.path.join(trusted_root, "references")
    basename = os.path.basename(absolute_path)
    if (os.path.dirname(absolute_path) != trusted_refs
            or basename not in _PERMITTED_CATALOG_BASENAMES):
        raise ProductCatalogError("产品库文件不在受信 references 全路径白名单内：%s" % absolute_path)

    if (not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY")
            or os.open not in getattr(os, "supports_dir_fd", set())):
        raise ProductCatalogError("当前平台缺少安全目录句柄打开能力，拒绝读取产品库")

    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    file_flags = os.O_RDONLY | os.O_NOFOLLOW
    root_fd = refs_fd = file_fd = None
    try:
        root_fd = os.open(trusted_root, directory_flags)
        refs_fd = os.open("references", directory_flags, dir_fd=root_fd)
        file_fd = os.open(basename, file_flags, dir_fd=refs_fd)
        if not stat.S_ISREG(os.fstat(file_fd).st_mode):
            raise ProductCatalogError("产品库文件必须是普通文件：%s" % absolute_path)
        stream = os.fdopen(file_fd, "rb")
        file_fd = None
        return stream
    except ProductCatalogError:
        raise
    except OSError as exc:
        raise ProductCatalogError("无法安全打开受信产品库文件（拒绝软链或路径替换）：%s"
                                  % absolute_path) from exc
    finally:
        if file_fd is not None:
            os.close(file_fd)
        if refs_fd is not None:
            os.close(refs_fd)
        if root_fd is not None:
            os.close(root_fd)

def _authorize_catalog_path(product_file):
    ""
    requested_path = os.path.abspath(os.fspath(product_file))
    expected_path = os.path.abspath(_trusted_manifest_path())
    if requested_path != expected_path:
        raise ProductCatalogError(
            "产品库清单路径必须等于受信安装目录下的 references/products.json：%s"
            % (product_file,)
        )
    basename = os.path.basename(requested_path)
    if basename != "products.json" or basename not in _PERMITTED_CATALOG_BASENAMES:
        raise ProductCatalogError("产品库清单文件名不在许可清单内：%s" % basename)
    return requested_path

def load_product_catalog(product_file):
    ""
    product_file = os.path.abspath(os.fspath(product_file))
    real_catalog = _authorize_catalog_path(product_file)
    with _open_catalog_file(real_catalog) as raw_stream:
        data = json.loads(raw_stream.read().decode("utf-8"))

    if not isinstance(data, dict):
        raise ProductCatalogError("产品库根节点必须是 JSON 对象")
    catalog_format = data.get("_catalog_format")
    if catalog_format is None:
        if not isinstance(data.get("products"), list):
            raise ProductCatalogError("传统产品库缺少 products 数组")
        return data
    if catalog_format != _CATALOG_FORMAT:
        raise ProductCatalogError(f"不支持的产品库格式：{catalog_format}")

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

    base_dir = os.path.dirname(real_catalog)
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

    authorized = []
    for shard_name in shard_names:
        if shard_name not in _TRUSTED_SHARD_NAMES:
            raise ProductCatalogError(
                "分片清单包含未授权路径（不在发布期受信白名单内）：%s" % (shard_name,)
            )
        shard_path = os.path.join(base_dir, shard_name)
        trusted_shard_path = _trusted_shard_path(shard_name)
        if os.path.abspath(shard_path) != os.path.abspath(trusted_shard_path):
            raise ProductCatalogError(
                "分片路径不等于受信 references 全路径白名单项：%s" % (shard_name,)
            )
        authorized.append((shard_name, shard_path))
    products = []
    for index, shard_name in enumerate(shard_names, 1):
        shard_path = authorized[index - 1][1]
        with _open_catalog_file(shard_path) as stream:
            shard_raw = stream.read()
        if shard_hashes is not None and hashlib.sha256(shard_raw).hexdigest() != shard_hashes[shard_name]:
            raise ProductCatalogError(f"分片 {shard_name} SHA-256 校验失败")
        try:
            shard = json.loads(shard_raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProductCatalogError(f"分片 {shard_name} 无法解析: {exc}") from exc
        if not isinstance(shard, dict) or not isinstance(shard.get("_shard"), dict):
            raise ProductCatalogError(f"分片 {shard_name} 缺少元数据")
        shard_meta = shard["_shard"]
        if (
            shard_meta.get("format") != _SHARD_FORMAT
            or shard_meta.get("index") != index
            or shard_meta.get("count") != len(shard_names)
            or not isinstance(shard.get("products"), list)
            or shard_meta.get("product_count") != len(shard["products"])
        ):
            raise ProductCatalogError(f"分片 {shard_name} 完整性校验失败")
        products.extend(_decode_value(product) for product in shard["products"])

    if len(products) != expected_count:
        raise ProductCatalogError(
            f"产品数量不一致：manifest={expected_count}, shards={len(products)}"
        )

    result = dict(data)
    result["products"] = products
    result["_meta"] = _decode_value(data["_meta"])
    result.pop("_catalog_format", None)
    result.pop("product_shards", None)
    result.pop("product_count", None)
    result.pop("product_shard_sha256", None)
    return result
