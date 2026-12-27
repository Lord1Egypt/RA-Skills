"""The file operations that differ between POSIX and Windows. Every other module stays platform-neutral.

Windows has no flock, owner bits, directory fsync or O_NOFOLLOW. There, privacy comes from the ACLs that the user's
profile and temp directories hand down, and LockFileEx is the shared or exclusive lock.
"""
import errno
import os
import shutil
import tempfile
import time
from pathlib import Path

WINDOWS = os.name == "nt"
if WINDOWS:
    import ctypes
    import msvcrt
    from ctypes import wintypes

    class Overlapped(ctypes.Structure):
        _fields_ = [("Internal", ctypes.c_size_t), ("InternalHigh", ctypes.c_size_t), ("Offset", wintypes.DWORD),
                    ("OffsetHigh", wintypes.DWORD), ("hEvent", wintypes.HANDLE)]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                                    ctypes.POINTER(Overlapped)]
    kernel32.LockFileEx.restype = wintypes.BOOL
    kernel32.UnlockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                                      ctypes.POINTER(Overlapped)]
    kernel32.UnlockFileEx.restype = wintypes.BOOL
    LOCK_FAIL_IMMEDIATELY, LOCK_EXCLUSIVE, ERROR_LOCK_VIOLATION = 1, 2, 33
else:
    import fcntl

RETRY_SECONDS = 0.02
REPLACE_ATTEMPTS = 50


def is_link(path):
    """True for a symlink, and for a Windows junction, which redirects a directory the same way."""
    return path.is_symlink() or WINDOWS and os.path.lexists(path) and _is_junction(path)


def _is_junction(path):
    return getattr(path.lstat(), "st_reparse_tag", 0) == 0xA0000003  # IO_REPARSE_TAG_MOUNT_POINT


def owner_only(path):
    if WINDOWS:
        return True
    status = path.stat()
    return status.st_uid == os.getuid() and not status.st_mode & 0o077


def temp_root():
    if WINDOWS:
        return Path(os.environ.get("TMPDIR") or tempfile.gettempdir()).resolve() / "quantum-planning"
    return Path(os.environ.get("TMPDIR") or "/tmp").resolve() / f"quantum-planning-{os.getuid()}"


def open_nofollow(path, flags, mode=0o600):
    """os.open that refuses a link as the last component."""
    if WINDOWS:
        if is_link(path):
            raise OSError(errno.ELOOP, os.strerror(errno.ELOOP), str(path))
        return os.open(path, flags, mode)
    return os.open(path, flags | os.O_NOFOLLOW, mode)


def open_read(path):
    """Open a regular file for reading without following a link or blocking on a FIFO."""
    return open_nofollow(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))


def lock(fd, *, write, wait):
    """Lock fd until it is unlocked. Without wait, raise BlockingIOError when another process holds it."""
    if not WINDOWS:
        operation = fcntl.LOCK_EX if write else fcntl.LOCK_SH
        fcntl.flock(fd, operation if wait else operation | fcntl.LOCK_NB)
        return
    flags = (LOCK_EXCLUSIVE if write else 0) | (0 if wait else LOCK_FAIL_IMMEDIATELY)
    if not kernel32.LockFileEx(msvcrt.get_osfhandle(fd), flags, 0, 1, 0, ctypes.byref(Overlapped())):
        code = ctypes.get_last_error()
        if code == ERROR_LOCK_VIOLATION:
            raise BlockingIOError(errno.EAGAIN, "Another process holds the lock.")
        raise ctypes.WinError(code)


def unlock(fd):
    """Release a lock that lock() took. Closing fd releases a POSIX one; Windows wants it released first."""
    if WINDOWS and not kernel32.UnlockFileEx(msvcrt.get_osfhandle(fd), 0, 1, 0, ctypes.byref(Overlapped())):
        raise ctypes.WinError(ctypes.get_last_error())


def replace(source, target):
    """os.replace, retried on Windows for about a second while another process has the target open."""
    for attempt in range(REPLACE_ATTEMPTS):
        try:
            return os.replace(source, target)
        except PermissionError:
            if not WINDOWS or attempt == REPLACE_ATTEMPTS - 1:
                raise
            time.sleep(RETRY_SECONDS)


def sync_directory(path):
    """Persist a rename. Windows cannot fsync a directory, and NTFS journals the rename itself."""
    if WINDOWS:
        return
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def safe_rmtree_available():
    """POSIX needs the descriptor-based rmtree. Windows has none, but its store sits inside the user's own profile
    and rmtree does not descend into links or junctions."""
    return WINDOWS or shutil.rmtree.avoids_symlink_attacks
