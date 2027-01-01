# -*- coding: utf-8 -*-
"""源-副本腾空间向导（P2，纯标准库，零子进程、不读聊天数据库）。

定位：扫描「归档台账」中 action=archive 且 status=active 的记录，逐条核对
  - 归档副本仍在应用授权目录内、且 SHA-256 与归档时一致（副本完整）；
  - 微信源文件仍在真实接收子目录内、且 SHA-256 与归档时一致（未被改动）。
只有两者都成立的源文件才列为「可安全清理」；清理仍走系统回收站（FOF_ALLOWUNDO）
并需服务端一次性高危确认令牌，绝不永久删除、绝不触碰归档副本。

与桌面 GUI「重复文件查找（腾空间）」的关系：本模块是 Web 管理器侧基于归档台账的
确定性对照口径，不依赖启发式相似度；无台账记录的文件一律不进入候选。
"""
import ctypes
import hashlib
import os
from ctypes import wintypes

MAX_ITEMS = 500

# 前端词条（由 p2_api.P2_STRINGS 合并进 V2_STRINGS）
SPACE_STRINGS = {
    "v2.sw_title": {"zh": "源-副本腾空间向导", "en": "Source / copy space wizard"},
    "v2.sw_hint": {"zh": "只列出「归档副本完整且源文件未改动」的微信接收文件；清理仅把源文件移入系统回收站（可恢复），归档副本完整保留。", "en": "Only WeChat received files whose archived copy is intact and whose source is unchanged are listed. Cleaning moves the source to the system Recycle Bin (recoverable); archived copies stay untouched."},
    "v2.sw_load": {"zh": "核对源与副本", "en": "Check sources & copies"},
    "v2.sw_recycle": {"zh": "清理选中源文件（回收站）", "en": "Recycle selected sources"},
    "v2.sw_ready": {"zh": "可安全清理 {n} 份 · {s}", "en": "{n} safe to recycle · {s}"},
    "v2.sw_none": {"zh": "没有可安全清理的源文件（需先完成归类且副本完整）", "en": "No safe sources to recycle (organize first and keep copies intact)"},
    "v2.sw_confirm": {"zh": "确定把选中的 {n} 份微信源文件移入系统回收站？归档副本会完整保留，源文件可在回收站恢复。", "en": "Move {n} selected WeChat source file(s) to the system Recycle Bin? Archived copies remain intact and sources can be restored."},
    "v2.sw_done": {"zh": "已移入回收站 {n} 份，拒绝 {r} 份", "en": "Recycled {n}, rejected {r}"},
    "v2.sw_r_ready": {"zh": "副本完整，源文件未改动", "en": "Copy intact, source unchanged"},
    "v2.sw_r_dst_missing": {"zh": "归档副本缺失，保留源文件", "en": "Archived copy missing; source kept"},
    "v2.sw_r_dst_changed": {"zh": "归档副本已变更，保留源文件", "en": "Archived copy changed; source kept"},
    "v2.sw_r_src_changed": {"zh": "源文件已变更，保留源文件", "en": "Source changed; kept"},
    "v2.sw_r_unauthorized": {"zh": "不在授权的微信接收目录内，拒绝", "en": "Outside authorized WeChat receive folders; denied"},
    "v2.sw_r_copy_denied": {"zh": "归档副本不在授权目录内，拒绝", "en": "Archived copy outside authorized folders; denied"},
}


def item_key(src, dst):
    """稳定短键：不把用户路径原文放进高危确认令牌。"""
    seed = (os.path.normcase(os.path.abspath(src)) + "|"
            + os.path.normcase(os.path.abspath(dst))).encode("utf-8")
    return hashlib.sha1(seed).hexdigest()[:16]


def analyze(entries, authorized, copy_ok, hash_fn, exists_fn=os.path.isfile,
            limit=MAX_ITEMS):
    """纯计算层：按归档台账逐条对照源与副本，返回候选清单。

    entries   归档台账记录列表（含 src/dst/sha256/status/action）
    authorized(src) -> bool   源文件是否属于授权微信接收目录且非链接/网络卷
    copy_ok(dst) -> bool      归档副本是否属于应用自有授权目录
    hash_fn(path) -> str      sha256 计算（可注入以便测试）
    """
    out, seen = [], set()
    for rec in reversed(entries or []):
        if not isinstance(rec, dict) or rec.get("action") != "archive":
            continue
        if rec.get("status") not in (None, "active"):
            continue
        src, dst, digest = rec.get("src"), rec.get("dst"), rec.get("sha256")
        if not all(isinstance(x, str) and x for x in (src, dst, digest)):
            continue
        key = item_key(src, dst)
        if key in seen:
            continue
        seen.add(key)
        if not authorized(src):
            reason, ready = "unauthorized", False
        elif not copy_ok(dst):
            reason, ready = "copy_denied", False
        elif not exists_fn(dst):
            reason, ready = "dst_missing", False
        elif hash_fn(dst) != digest:
            reason, ready = "dst_changed", False
        elif not exists_fn(src):
            reason, ready = "src_changed", False   # 源文件已不在，不列为可清理
        elif hash_fn(src) != digest:
            reason, ready = "src_changed", False
        else:
            reason, ready = "ready", True
        out.append({"key": key, "src": src, "dst": dst, "size": int(rec.get("size") or 0),
                    "sha256": digest, "reason": reason, "ready": ready})
        if len(out) >= limit:
            break
    return out


def _module():
    """延迟读取 wechat_manager 模块属性，兼容测试沙箱打桩。"""
    import wechat_manager as m
    return m


def _source_authorized(m, path):
    """源文件必须在真实微信接收子目录内、非网络卷、无重解析点逃逸。"""
    try:
        import pathguard
        roots = m._authorized_source_roots()
        if not roots or pathguard.is_network_path(path):
            return False
        if os.path.abspath(path) != pathguard.canonical(path):
            return False
        ok, _reason = pathguard.guard_file(path, roots, ())
        return ok
    except Exception:
        return False


def preview(m=None):
    """生成当前源-副本对照清单。"""
    m = m or _module()
    items = analyze(
        m._archive_log(),
        lambda p: _source_authorized(m, p),
        lambda p: m._guard_delete(p)[0],
        m.sha256,
    )
    ready = [x for x in items if x["ready"]]
    return {"ok": True, "items": items,
            "summary": {"ready": len(ready), "blocked": len(items) - len(ready),
                        "bytes": sum(x["size"] for x in ready)}}


def _ready_map(m=None):
    m = m or _module()
    return {x["key"]: x for x in preview(m)["items"] if x["ready"]}


def confirm(keys, m=None):
    """为当前可清理键签发一次性高危确认令牌。"""
    m = m or _module()
    ready = _ready_map(m)
    chosen = sorted(set(k for k in keys if isinstance(k, str) and k in ready))
    if not chosen:
        return {"ok": False, "error": "no_ready_source"}
    return {"ok": True, "count": len(chosen),
            "confirm_token": m.issue_danger_confirm("space_recycle", chosen)}


def recycle_sources(paths):
    """把已复核的微信源文件移入系统回收站（FOF_ALLOWUNDO，绝不永久删除）。

    与 main.py 的桌面清理口径一致：仅 Windows 支持；其他平台 fail-closed 保留文件。
    返回 (成功数, 失败原因列表)。
    """
    paths = [p for p in paths if isinstance(p, str) and p and os.path.isfile(p)]
    if not paths:
        return 0, []
    if os.name != "nt":
        return 0, [(p, "recycle_unavailable") for p in paths]
    try:
        shell32 = ctypes.windll.shell32
    except Exception:
        return 0, [(p, "recycle_unavailable") for p in paths]

    class SHFILEOPSTRUCT(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT),
                    ("pFrom", wintypes.LPCWSTR), ("pTo", wintypes.LPCWSTR),
                    ("fFlags", wintypes.UINT), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]

    op = SHFILEOPSTRUCT()
    op.hwnd = None
    op.wFunc = 3  # FO_DELETE
    op.pFrom = "\0".join(paths) + "\0\0"
    op.pTo = None
    op.fFlags = 0x40 | 0x10 | 0x0400 | 0x0004  # FOF_ALLOWUNDO 必置位
    rc = shell32.SHFileOperationW(ctypes.byref(op))
    if rc == 0 and not op.fAnyOperationsAborted:
        return len(paths), []
    fails = [(p, "shell_rc_%d" % rc) for p in paths if os.path.exists(p)]
    return len(paths) - len(fails), fails


def recycle(keys, token, m=None):
    """执行清理：重新复核候选、验证一次性令牌与源目录守卫，再移入回收站。"""
    m = m or _module()
    ready = _ready_map(m)
    chosen = sorted(set(k for k in keys if isinstance(k, str) and k in ready))
    if not chosen:
        return {"ok": False, "error": "no_ready_source", "recycled": 0, "failed": []}
    if not m.verify_danger_confirm(token, "space_recycle", chosen):
        return {"ok": False, "error": "invalid_confirm", "recycled": 0, "failed": []}
    import pathguard
    src_roots = m._authorized_source_roots()
    app_roots = m._app_roots()
    allowed, denied = [], []
    for k in chosen:
        src = ready[k]["src"]
        ok, _reason = pathguard.guard_delete_target(src, src_roots, app_roots)
        if ok and _source_authorized(m, src):
            allowed.append(src)
        else:
            denied.append(src)
    n, fails = recycle_sources(allowed)
    return {"ok": not fails and not denied, "recycled": n,
            "failed": fails + [(p, "unauthorized") for p in denied]}
