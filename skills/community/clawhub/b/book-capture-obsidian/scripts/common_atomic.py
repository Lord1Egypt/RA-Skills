"""Sibling-temp publication; moves retain the source until publication succeeds.

No cross-path transaction or hostile concurrent-directory sandbox is promised.
"""
from __future__ import annotations

import errno
import os
import stat
import tempfile
from pathlib import Path


# os.link errors that mean "this filesystem has no hard links" (FAT/exFAT, some
# network or FUSE mounts), as opposed to a real publication failure.
_NO_HARD_LINKS = {errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP, errno.ENOSYS, errno.EINVAL}


class PublicationError(OSError):
    def __init__(self, message: str, published: bool, cleanup_pending: list[str]):
        super().__init__(message)
        self.published = published
        self.cleanup_pending = cleanup_pending


def _sync_directory(path: Path) -> None:
    # Windows does not expose directory fsync through this interface.
    if os.name == "nt":
        return
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish_text(path: Path, content: str, *, replace: bool = False,
                 source: Path | None = None) -> None:
    """Publish complete UTF-8 bytes, never clobbering a new/moved destination.

    An error after publication reports the retained destination/source explicitly.
    A hard link publishes a new destination atomically without an exists/rename race.
    Without hard links, an exclusive empty reservation keeps the no-clobber rule and
    the complete file replaces it; readers may briefly see the empty reservation.
    """
    temp = None
    published = False
    reserved = False
    try:
        missing = []
        ancestor = path.parent
        while not ancestor.exists():
            missing.append(ancestor)
            ancestor = ancestor.parent
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".book-capture-", suffix=".tmp", dir=path.parent)
        temp = Path(name)
        mode_source = source or (path if replace else None)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            if mode_source is not None:
                os.chmod(temp, stat.S_IMODE(mode_source.stat().st_mode))
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        if replace:
            os.replace(temp, path)
            temp = None
        else:
            try:
                os.link(temp, path)
            except OSError as exc:
                if exc.errno not in _NO_HARD_LINKS:
                    raise
                os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
                reserved = True
                os.replace(temp, path)
                temp = None
        published = True
        _sync_directory(path.parent)
        # Establish reachability bottom-up before removing any move source.
        # Each new directory entry lives in its parent, not in itself.
        parents_to_sync = [directory.parent for directory in missing]
        if source is not None:
            # Also cover ancestry left by an earlier failed publication attempt.
            common = Path(os.path.commonpath((source.parent.absolute(), path.parent.absolute())))
            ancestor = path.parent.absolute()
            while ancestor != common:
                ancestor = ancestor.parent
                if ancestor not in parents_to_sync:
                    parents_to_sync.append(ancestor)
        for directory in parents_to_sync:
            _sync_directory(directory)
        if temp is not None:
            temp.unlink()
            temp = None
        if source is not None:
            source.unlink()
            _sync_directory(source.parent)
    except (OSError, UnicodeError) as exc:
        pending = []
        if temp is not None:
            try:
                temp.unlink()
            except OSError:
                pending.append(str(temp))
        if reserved and not published:
            try:
                if path.stat().st_size == 0:
                    path.unlink()
            except OSError:
                pending.append(str(path))
        if published and source is not None and source.exists():
            pending.append(str(source))
        raise PublicationError(str(exc), published, pending) from exc
