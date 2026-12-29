# -*- coding: utf-8 -*-
"""实现级路径边界守卫（纯标准库；只读元数据，不修改任何文件）。

除路径规范化与前后缀比较外，本地卷判定会只读查询文件系统元数据
（statvfs / GetDiskFreeSpaceExW）与系统挂载表（/proc/mounts 或 /etc/mtab），
用于区分本地固定卷与网络/可移动卷；本模块从不写入或修改磁盘文件。

设计目标：把「只允许操作应用自有副本、绝不触碰微信源文件」从调用方约定
下沉到文件操作本身。所有解析均使用 realpath，能穿透 symlink / junction，
比较使用 normcase 以兼容 Windows 大小写不敏感文件系统。

用法：由调用方（wechat_manager）在每次操作时动态构造 roots 传入，不缓存
模块级路径，确保测试沙箱重定向目录后立即生效。
"""
import os
import sys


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
    # allowed_roots 通常为目录根，也可为精确文件根（如本应用生成的 ZIP）；
    # c 已确认是普通文件，因此 is_same_or_within 对目录根与 is_within 等价。
    if not any(is_same_or_within(c, a) for a in allowed_roots or ()):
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


# 仅接受明确为本地固定存储的卷类型；其余（远程/可移动/未知/无法分类）一律拒绝。
_WIN_DRIVE_FIXED = 3
# 常见网络/虚拟文件系统魔数（Linux/BSD statvfs.f_type）；命中即拒绝。
_NET_FS_TYPES = frozenset((
    0x6969,       # NFS
    0x517B,       # SMB
    0xFF534D42,   # CIFS
    0xFE7374BE,   # SMB2
    0x61756673,   # AFP
    0x65735546,   # FUSE
))
# 明确可判定为本地文件系统的类型白名单（/proc/mounts fstype）。
# 注意：fstype 仅证明本地而非网络，固定/可移动另由平台原生设备元数据正向证明。
_LOCAL_FSTYPES = frozenset((
    "ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "f2fs",
    "ntfs", "ntfs3", "exfat", "fat", "vfat", "msdos",
    "apfs", "hfs", "hfsplus", "tmpfs", "overlay",
))
# macOS mount.h: MNT_LOCAL / MNT_REMOVABLE 标志位
_MNT_LOCAL = 0x00000100
_MNT_REMOVABLE = 0x00000004
_KCFSTRINGENCODING_UTF8 = 0x08000100


def _read_sysfs(path, limit=64):
    """只读小文件（如 /sys/block/<disk>/removable），失败返回空串。"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit).strip()
    except OSError:
        return ""


def _sysfs_removable(disk):
    """读 /sys/block/<disk>/removable：'0'=固定，'1'=可移动，其余=未知。"""
    if not disk or not all(c.isalnum() or c in "_.-" for c in disk):
        return None
    val = _read_sysfs("/sys/block/%s/removable" % disk, 16)
    return val if val in ("0", "1") else None


def _linux_fixed_device(device, opts):
    """Linux：由 sysfs 设备元数据正向证明 backing device 为固定存储。"""
    if not device.startswith("/dev/") or "removable" in opts:
        return False
    dev = device[len("/dev/"):]
    if dev.startswith("dm-"):
        try:
            slaves = os.listdir("/sys/block/%s/slaves" % dev)
        except OSError:
            return False
        # 逻辑卷只有在其全部底层设备均为固定时才放行
        return bool(slaves) and all(_sysfs_removable(s) == "0" for s in slaves)
    try:
        disks = sorted(os.listdir("/sys/block"), key=len, reverse=True)
    except OSError:
        return False
    for disk in disks:
        if dev == disk:
            return _sysfs_removable(disk) == "0"
        if dev.startswith(disk):
            rest = dev[len(disk):]
            if rest.isdigit() or (rest.startswith("p") and rest[1:].isdigit()):
                return _sysfs_removable(disk) == "0"
    return False


def _macos_fixed_device(mntfrom):
    """macOS：经 IOKit IOMedia 设备树正向证明 backing device 内置且不可移动。

    逐层查 BSD Name 匹配的 IOMedia 及其父节点，要求明确 Removable=False
    或 Internal=True；设备树不可读或分类未知一律 fail-closed。
    """
    dev = str(mntfrom or "")
    if not dev.startswith("/dev/"):
        return False
    bsd = os.path.basename(dev)
    if not bsd:
        return False
    try:
        import ctypes
        iokit = ctypes.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")
        cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        iokit.IOServiceMatching.argtypes = [ctypes.c_char_p]
        iokit.IOServiceMatching.restype = ctypes.c_void_p
        iokit.IOServiceGetMatchingServices.argtypes = [
            ctypes.c_uint32, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
        iokit.IOServiceGetMatchingServices.restype = ctypes.c_int32
        iokit.IOIteratorNext.argtypes = [ctypes.c_uint32]
        iokit.IOIteratorNext.restype = ctypes.c_uint32
        iokit.IOObjectRelease.argtypes = [ctypes.c_uint32]
        iokit.IOObjectRelease.restype = ctypes.c_int32
        iokit.IORegistryEntryCreateCFProperties.argtypes = [
            ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_void_p, ctypes.c_uint32]
        iokit.IORegistryEntryCreateCFProperties.restype = ctypes.c_int32
        iokit.IORegistryEntryGetParentEntry.argtypes = [
            ctypes.c_uint32, ctypes.c_char_p, ctypes.POINTER(ctypes.c_uint32)]
        iokit.IORegistryEntryGetParentEntry.restype = ctypes.c_int32
        cf.CFRelease.argtypes = [ctypes.c_void_p]
        cf.CFStringCreateWithCString.argtypes = [
            ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
        cf.CFStringCreateWithCString.restype = ctypes.c_void_p
        cf.CFStringGetCStringPtr.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        cf.CFStringGetCStringPtr.restype = ctypes.c_char_p
        cf.CFStringGetCString.argtypes = [
            ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
        cf.CFStringGetCString.restype = ctypes.c_bool
        cf.CFDictionaryGetValue.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        cf.CFDictionaryGetValue.restype = ctypes.c_void_p
        cf.CFGetTypeID.argtypes = [ctypes.c_void_p]
        cf.CFGetTypeID.restype = ctypes.c_ulong
        cf.CFBooleanGetTypeID.restype = ctypes.c_ulong
        cf.CFStringGetTypeID.restype = ctypes.c_ulong
        cf.CFBooleanGetValue.argtypes = [ctypes.c_void_p]
        cf.CFBooleanGetValue.restype = ctypes.c_bool

        def prop(props, name):
            key = cf.CFStringCreateWithCString(
                None, name.encode("utf-8"), _KCFSTRINGENCODING_UTF8)
            if not key:
                return None
            try:
                val = cf.CFDictionaryGetValue(props, key)
                if not val:
                    return None
                tid = cf.CFGetTypeID(val)
                if tid == cf.CFBooleanGetTypeID():
                    return bool(cf.CFBooleanGetValue(val))
                if tid == cf.CFStringGetTypeID():
                    ptr = cf.CFStringGetCStringPtr(val, _KCFSTRINGENCODING_UTF8)
                    if ptr:
                        return ptr.decode("utf-8", "replace")
                    buf = ctypes.create_string_buffer(256)
                    if cf.CFStringGetCString(val, buf, len(buf), _KCFSTRINGENCODING_UTF8):
                        return buf.value.decode("utf-8", "replace")
                return None
            finally:
                cf.CFRelease(key)

        def prop_from_entry(entry_ref, name):
            p = ctypes.c_void_p()
            if iokit.IORegistryEntryCreateCFProperties(
                    entry_ref, ctypes.byref(p), None, 0) != 0:
                return None
            try:
                return prop(p.value, name)
            finally:
                if p.value:
                    cf.CFRelease(p.value)

        matching = iokit.IOServiceMatching(b"IOMedia")
        if not matching:
            return False
        iterator = ctypes.c_uint32()
        if iokit.IOServiceGetMatchingServices(0, matching, ctypes.byref(iterator)) != 0:
            return False
        try:
            entry = iokit.IOIteratorNext(iterator.value)
            while entry:
                try:
                    name = prop_from_entry(entry, "BSD Name") or prop_from_entry(entry, "bsd-name")
                    if name != bsd:
                        continue
                    cur, cur_props = entry, None
                    for _depth in range(8):
                        cur_props = ctypes.c_void_p()
                        if iokit.IORegistryEntryCreateCFProperties(
                                cur, ctypes.byref(cur_props), None, 0) != 0:
                            break
                        try:
                            removable = prop(cur_props.value, "Removable")
                            internal = prop(cur_props.value, "Internal")
                            if removable is True:
                                return False
                            if removable is False or internal is True:
                                return True
                        finally:
                            if cur_props.value:
                                cf.CFRelease(cur_props.value)
                        parent = ctypes.c_uint32()
                        if iokit.IORegistryEntryGetParentEntry(
                                cur, b"IOService", ctypes.byref(parent)) != 0:
                            break
                        if cur != entry:
                            iokit.IOObjectRelease(cur)
                        cur = parent.value
                    if cur != entry:
                        iokit.IOObjectRelease(cur)
                finally:
                    iokit.IOObjectRelease(entry)
                entry = iokit.IOIteratorNext(iterator.value)
            return False
        finally:
            iokit.IOObjectRelease(iterator.value)
    except Exception:
        return False


def _win_fixed_volume(path):
    """Windows：解析路径实际归属卷并正向证明为固定盘（非目录挂载点/重解析点）。"""
    try:
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetVolumePathNameW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR,
                                           wintypes.DWORD]
        k32.GetVolumePathNameW.restype = wintypes.BOOL
        k32.GetVolumeNameForVolumeMountPointW.argtypes = [
            wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
        k32.GetVolumeNameForVolumeMountPointW.restype = wintypes.BOOL
        k32.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
        k32.GetDriveTypeW.restype = wintypes.UINT
        k32.GetFileAttributesW.argtypes = [wintypes.LPCWSTR]
        k32.GetFileAttributesW.restype = wintypes.DWORD

        src = os.path.abspath(path)
        prefix = os.path.splitdrive(src)[0]
        if not prefix:
            return False
        root = prefix + os.sep
        rel = os.path.relpath(src, root)
        parts = [] if rel == os.curdir else rel.split(os.sep)
        cur = root
        for part in parts:
            cur = os.path.join(cur, part)
            if not os.path.lexists(cur):
                break  # 尚不存在的未来子段无需校验，卷由其已存在祖先决定
            attrs = k32.GetFileAttributesW(cur)
            if attrs == 0xFFFFFFFF or (attrs & 0x400):
                return False
        vol_buf = ctypes.create_unicode_buffer(1024)
        if not k32.GetVolumePathNameW(src, vol_buf, len(vol_buf)):
            return False
        vol = vol_buf.value
        if len(vol) != 3 or vol[1:3] != ":\\":
            return False
        guid_buf = ctypes.create_unicode_buffer(512)
        if not k32.GetVolumeNameForVolumeMountPointW(vol, guid_buf, len(guid_buf)):
            return False
        if not guid_buf.value.lower().startswith("\\\\?\\volume{"):
            return False
        return k32.GetDriveTypeW(vol) == _WIN_DRIVE_FIXED
    except Exception:
        return False


def _nearest_existing(path):
    """返回 path 自身或最近的已存在祖先，用于新目标路径的卷判定。"""
    cur = os.path.abspath(path)
    while True:
        if os.path.exists(cur):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return ""
        cur = parent


def _posix_local_volume(path):
    """POSIX 侧正向证明固定存储卷：网络/可移动/判不准一律返回 False。

    只查只读元数据（statvfs、/proc/mounts、/sys/block 或 IOKit），不修改磁盘。
    本地文件系统白名单与 ST_LOCAL 只用于排除网络卷，固定性另由平台原生设备
    元数据正向证明：
    - Linux：/sys/block/<disk>/removable == '0'（逻辑卷要求全部 slave 固定）；
      tmpfs 作为内存固定卷单独放行；无 sysfs 证据则 fail-closed。
    - macOS：IOKit IOMedia 设备树明确 Removable=False 或 Internal=True。
    """
    try:
        target = _nearest_existing(path)
        if not target:
            return False
        st = os.statvfs(target)
        flags = getattr(st, "f_flags", 0)
        if hasattr(st, "f_flags"):
            if hasattr(os, "ST_LOCAL") and not (flags & os.ST_LOCAL):
                return False
            if hasattr(os, "ST_RDONLY") and (flags & os.ST_RDONLY):
                return False
            if sys.platform == "darwin" and (flags & _MNT_REMOVABLE):
                return False
        if getattr(st, "f_type", 0) in _NET_FS_TYPES:
            return False
        mounts = ""
        for m in ("/proc/mounts", "/etc/mtab"):
            try:
                with open(m, encoding="utf-8", errors="replace") as f:
                    mounts = f.read()
                break
            except OSError:
                continue
        if not mounts:
            return False
        best_len, device, fstype, opts = -1, "", "", ""
        nc = os.path.normcase(os.path.realpath(target))
        for line in mounts.splitlines():
            parts = line.split()
            if len(parts) < 4:
                continue
            mp = os.path.normcase(parts[1])
            if (nc == mp or nc.startswith(mp.rstrip("/") + "/")) and len(mp) > best_len:
                best_len, device, fstype, opts = (
                    len(mp), parts[0], parts[2].lower(), parts[3].lower())
        if fstype not in _LOCAL_FSTYPES or "removable" in opts:
            return False
        low_dev = device.lower()
        if any(k in low_dev for k in ("network", "afp", "nfs", "smb", "cifs",
                                      "ftp", "diskimg", "cd9660")):
            return False
        # tmpfs 为内存卷，无外部可移动介质
        if fstype == "tmpfs" and low_dev in ("tmpfs", "none"):
            return True
        if sys.platform == "darwin":
            if os.path.realpath(target).startswith("/Volumes/"):
                return False
            return _macos_fixed_device(getattr(st, "f_mntfromname", ""))
        if os.path.isdir("/sys/block"):
            return _linux_fixed_device(device, opts)
        return False
    except (OSError, ValueError):
        return False


def is_network_path(path):
    """识别 UNC / 网络挂载 / 可移动或未知存储（fail-closed：判不准即拒绝）。"""
    p = str(path or "")
    if not p or "\x00" in p:
        return True
    if p.startswith("\\\\") or p.startswith("//"):
        return True
    if os.name == "nt":
        return not _win_fixed_volume(p)
    return not _posix_local_volume(p)


def guard_delete_target(path, allowed_roots, denied_roots=()):
    """校验移入系统回收站/永久删除的目标（文件或目录）。

    必须在允许根之内且不等于根本身，绝不可落在微信源目录或网络路径。
    """
    c = canonical(path)
    if not c:
        return False, "invalid_path"
    if not os.path.exists(c):
        return False, "not_found"
    if is_network_path(path):
        return False, "network_path"
    roots = [canonical(x) for x in allowed_roots or ()]
    roots = [x for x in roots if x]
    if os.path.normcase(c) in [os.path.normcase(x) for x in roots]:
        return False, "root_itself_protected"
    for d in denied_roots or ():
        if is_same_or_within(c, d):
            return False, "source_file_protected"
    if not any(is_within(c, a) for a in roots):
        return False, "outside_authorized_root"
    return True, ""


def guard_output_dir(path, allowed_roots, denied_roots=()):
    """校验写入目标目录：必须在已授权根内（或等于根），非网络路径、非源目录。"""
    c = canonical(path)
    if not c or os.path.isfile(c):
        return False, "invalid_dir"
    if is_network_path(path):
        return False, "network_path"
    for d in denied_roots or ():
        if is_same_or_within(c, d):
            return False, "source_file_protected"
    roots = [canonical(x) for x in allowed_roots or ()]
    roots = [x for x in roots if x]
    if not any(os.path.normcase(c) == os.path.normcase(a) or is_within(c, a)
               for a in roots):
        return False, "outside_authorized_root"
    return True, ""


# POSIX 系统自身提供的规范路径别名；仅豁免这些固定映射，用户创建的链接一律拒绝。
_POSIX_SYS_LINK_ALIASES = frozenset((
    ("/var", "/private/var"),
    ("/tmp", "/private/tmp"),
))


def _has_reparse_segment(path, root=None):
    """逐级检查 root 到 path 之间已存在的目录段是否为符号链接/junction。

    root 为 None 时从文件系统根逐级检查到 path（含 path 自身及其全部上层目录），
    用于拒绝「表面符合微信接收目录结构、但上层链接将其重定向到别处」的授权逃逸；
    仅豁免 _POSIX_SYS_LINK_ALIASES 中操作系统自身的规范路径映射。
    """
    try:
        p = os.path.abspath(path)
        if root is None:
            if os.name == "nt":
                drive = os.path.splitdrive(p)[0]
                cur = (drive + os.sep) if drive else os.sep
                rest = p[len(cur):]
            else:
                cur = os.sep
                rest = p.lstrip(os.sep)
            parts = [x for x in rest.split(os.sep) if x and x != os.curdir]
        else:
            r = canonical(root)
            if not r:
                return True
            rel = os.path.relpath(p, r)
            if rel == ".":
                return False
            if rel == ".." or rel.startswith(".." + os.sep):
                return True
            cur = r
            parts = [x for x in rel.split(os.sep) if x and x != os.curdir]
        missing = False
        for part in parts:
            cur = os.path.join(cur, part)
            if not os.path.lexists(cur):
                missing = True
                continue
            if missing:
                # 不存在的祖先段之后又出现已存在段，属异常/竞态，保守拒绝
                return True
            is_link = os.path.islink(cur)
            is_reparse = False
            if os.name == "nt":
                import ctypes
                attrs = ctypes.WinDLL("kernel32").GetFileAttributesW(cur)
                if attrs == 0xFFFFFFFF:
                    return True
                is_reparse = bool(attrs & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT
            if is_link or is_reparse:
                if os.name != "nt":
                    real = os.path.normcase(os.path.realpath(cur))
                    if any(os.path.normcase(a) == os.path.normcase(cur)
                           and real == os.path.normcase(b)
                           for a, b in _POSIX_SYS_LINK_ALIASES):
                        continue
                return True
        return False
    except (OSError, ValueError):
        return True


def guard_new_dir(path, allowed_roots, denied_roots=()):
    """创建目录前的授权校验：先确认落在授权根内，再逐级排除重解析点。

    与 guard_output_dir 的创建后复核配合，消除「先 mkdir 再校验」的时间窗。
    """
    ok, reason = guard_output_dir(path, allowed_roots, denied_roots)
    if not ok:
        return False, reason
    for a in allowed_roots or ():
        ac = canonical(a)
        if ac and is_same_or_within(path, ac) and not _has_reparse_segment(path, ac):
            return True, ""
    return False, "reparse_segment"


def guard_manifest_rel(rel, root):
    """校验备份清单中的相对路径，拒绝绝对路径、盘符、.. 与逃逸符号链接。

    返回 (ok, 解析后的真实路径)。
    """
    if not isinstance(rel, str) or not rel or "\x00" in rel:
        return False, ""
    if os.path.isabs(rel) or (len(rel) > 1 and rel[1] == ":"):
        return False, ""
    parts = [x for x in rel.replace("\\", "/").split("/") if x != "."]
    if not parts or any(x in ("..", "") for x in parts):
        return False, ""
    p = os.path.join(root, *parts)
    c = canonical(p)
    return bool(c and is_within(c, root)), c
