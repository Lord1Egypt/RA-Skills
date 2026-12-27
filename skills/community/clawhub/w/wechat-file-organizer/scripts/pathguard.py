# -*- coding: utf-8 -*-
"""实现级路径边界守卫（纯标准库、纯计算，不读写磁盘）。

设计目标：把「只允许操作应用自有副本、绝不触碰微信源文件」从调用方约定
下沉到文件操作本身。所有解析均使用 realpath，能穿透 symlink / junction，
比较使用 normcase 以兼容 Windows 大小写不敏感文件系统。

用法：由调用方（wechat_manager）在每次操作时动态构造 roots 传入，不缓存
模块级路径，确保测试沙箱重定向目录后立即生效。
"""
import os


def canonical(path):
    """规范化为绝对真实路径；失败返回空串。"""
    if not isinstance(path, str) or not path.strip():
        return ""
    try:
        return os.path.realpath(os.path.abspath(path))
    except (OSError, ValueError):
        return ""


def is_within(path, root):
    """path 是否严格位于 root 目录之内（不含 root 本身）。"""
    c, r = canonical(path), canonical(root)
    if not c or not r:
        return False
    try:
        rel = os.path.relpath(c, r)
    except ValueError:
        return False
    if rel == os.curdir or rel.startswith(".." + os.sep) or rel == "..":
        return False
    return os.path.commonpath([os.path.normcase(c),
                               os.path.normcase(r)]) == os.path.normcase(r)


def is_same_or_within(path, root):
    """path 是否等于或位于 root 目录之内（用于目录本身判定）。"""
    c, r = canonical(path), canonical(root)
    if not c or not r:
        return False
    return os.path.normcase(c) == os.path.normcase(r) or is_within(c, r)


def authorized_roots(cfg, app_dirs):
    """返回允许被应用回收/恢复/永久删除的权威根目录。

    仅包含归档目标目录与应用自有数据目录；微信源目录永不加入。
    """
    out = []
    for p in list(app_dirs or []) + [str((cfg or {}).get("dest_dir") or "")]:
        if not p:
            continue
        c = canonical(p)
        if c and c not in out:
            out.append(c)
    return out


def source_roots(cfg):
    """返回禁止触碰的微信源目录。"""
    out = []
    for p in (cfg or {}).get("source_dirs") or []:
        c = canonical(p)
        if c and c not in out:
            out.append(c)
    return out


def guard_file(path, allowed_roots, denied_roots=()):
    """校验一个文件的真实路径：必须在 allowed_roots 内且不在 denied_roots 内。

    返回 (ok: bool, reason: str)。reason 可直接写入操作失败记录。
    """
    c = canonical(path)
    if not c:
        return False, "invalid_path"
    if not os.path.isfile(c):
        return False, "not_a_file"
    for d in denied_roots or ():
        if is_same_or_within(c, d):
            return False, "source_file_protected"
    if not any(is_within(c, a) for a in allowed_roots or ()):
        return False, "outside_authorized_root"
    return True, ""


def guard_inside(path, root):
    """校验路径（文件或目录）严格位于指定根目录内。"""
    c = canonical(path)
    if not c:
        return False, "invalid_path"
    if not is_within(c, root):
        return False, "outside_root"
    return True, ""


def guard_destination(path, allowed_roots, denied_roots=()):
    """校验目标路径边界，不要求文件已存在（用于恢复/写入前检查）。"""
    c = canonical(path)
    if not c:
        return False, "invalid_path"
    for d in denied_roots or ():
        if is_same_or_within(c, d):
            return False, "source_file_protected"
    if not any(is_within(c, a) for a in allowed_roots or ()):
        return False, "outside_authorized_root"
    return True, ""
