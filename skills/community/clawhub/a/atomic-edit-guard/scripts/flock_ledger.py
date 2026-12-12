"""Cross-platform exclusive file lock & SQLite WAL optimistic-concurrency lease ledger."""

from __future__ import annotations

import hashlib
import os
import sqlite3
import time
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Union

try:
    import fcntl  # type: ignore[import-not-found]
except ImportError:
    fcntl = None  # type: ignore[assignment]

try:
    import msvcrt  # type: ignore[import-not-found]
except ImportError:
    msvcrt = None  # type: ignore[assignment]

HARDFENCE_DIR_NAME = ".hardfence"
LEDGER_DB_NAME = "ledger.db"
BLOBS_DIR_NAME = "blobs"
LOCK_FILE_NAME = "cas.lock"


class LockTimeoutError(TimeoutError):
    """Raised when ExclusiveFileLock cannot be acquired within the timeout."""


class ExclusiveFileLock:
    """Cross-platform exclusive file lock context manager (POSIX fcntl / Windows msvcrt)."""

    def __init__(
        self,
        lock_path: Union[str, Path],
        timeout: float = 5.0,
        poll_interval: float = 0.01,
    ) -> None:
        self.lock_path = Path(lock_path)
        self.timeout = max(0.0, float(timeout))
        self.poll_interval = max(0.001, float(poll_interval))
        self._fd: Optional[int] = None
        self._locked: bool = False

    def acquire(self) -> "ExclusiveFileLock":
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.lock_path), os.O_CREAT | os.O_RDWR, 0o644)
        self._fd = fd

        # Ensure at least 1 byte exists for Windows msvcrt.locking region
        try:
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"\x00")
        except OSError:
            pass

        deadline = time.monotonic() + self.timeout
        while True:
            try:
                if fcntl is not None:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self._locked = True
                    return self
                if msvcrt is not None:
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    self._locked = True
                    return self
                # Fallback if neither locking primitive exists
                self._locked = True
                return self
            except (BlockingIOError, PermissionError, OSError):
                if time.monotonic() >= deadline:
                    self._close_fd()
                    raise LockTimeoutError(
                        f"Timed out after {self.timeout:.2f}s waiting for lock {self.lock_path}"
                    )
                time.sleep(self.poll_interval)

    def release(self) -> None:
        if self._fd is None:
            return
        try:
            if self._locked:
                if fcntl is not None:
                    fcntl.flock(self._fd, fcntl.LOCK_UN)
                elif msvcrt is not None:
                    os.lseek(self._fd, 0, os.SEEK_SET)
                    msvcrt.locking(self._fd, msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        finally:
            self._locked = False
            self._close_fd()

    def _close_fd(self) -> None:
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None

    def __enter__(self) -> "ExclusiveFileLock":
        return self.acquire()

    def __exit__(self, _exc_type: Any, _exc: Any, _tb: Any) -> None:
        self.release()


@dataclass
class CasCheckResult:
    """Outcome of a CAS lease verification against current disk content."""

    stale: bool
    has_lease: bool
    file_path: str
    agent_id: str
    expected_sha256: Optional[str]
    current_disk_sha256: str
    last_writer: str
    elapsed_seconds: Optional[float]
    read_at: Optional[float] = None
    updated_at: Optional[float] = None
    committed_sha256: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def normalize_file_path(file_path: Union[str, Path]) -> str:
    """Resolve symlinks / relative segments to a canonical absolute path string."""
    p = Path(file_path)
    try:
        return str(p.resolve())
    except OSError:
        return str(p.absolute())


def resolve_workspace(
    workspace: Optional[Union[str, Path]] = None,
    file_path: Optional[Union[str, Path]] = None,
) -> Path:
    """Determine the workspace directory that hosts `.hardfence/`."""
    if workspace is not None:
        return Path(workspace).resolve()
    env_ws = os.environ.get("HARDFENCE_WORKSPACE", "").strip()
    if env_ws:
        return Path(env_ws).resolve()
    if file_path is not None:
        fp = Path(file_path)
        start = fp.parent if fp.suffix or not fp.is_dir() else fp
        try:
            cur = start.resolve()
        except OSError:
            cur = Path.cwd().resolve()
        for candidate in (cur, *cur.parents):
            if (candidate / HARDFENCE_DIR_NAME).is_dir() or (candidate / ".git").exists():
                return candidate
        return cur
    return Path.cwd().resolve()


def hardfence_dir(workspace: Union[str, Path]) -> Path:
    d = Path(workspace).resolve() / HARDFENCE_DIR_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def compute_bytes_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def compute_file_sha256(file_path: Union[str, Path]) -> Optional[str]:
    p = Path(file_path)
    if not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def store_blob(workspace: Union[str, Path], content: bytes, sha256_hex: Optional[str] = None) -> str:
    """Atomically store zlib-compressed bytes under `.hardfence/blobs/<sha256>.zlib`."""
    digest = sha256_hex or compute_bytes_sha256(content)
    blobs_dir = hardfence_dir(workspace) / BLOBS_DIR_NAME
    blobs_dir.mkdir(parents=True, exist_ok=True)
    target = blobs_dir / f"{digest}.zlib"
    if target.exists():
        return digest
    compressed = zlib.compress(content, level=6)
    tmp_path = blobs_dir / f".{digest}.{os.getpid()}.{time.time_ns()}.tmp"
    try:
        with tmp_path.open("wb") as fh:
            fh.write(compressed)
        os.replace(str(tmp_path), str(target))
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
    return digest


def load_blob_bytes(workspace: Union[str, Path], sha256_hex: Optional[str]) -> Optional[bytes]:
    if not sha256_hex:
        return None
    target = hardfence_dir(workspace) / BLOBS_DIR_NAME / f"{sha256_hex}.zlib"
    if not target.is_file():
        return None
    try:
        return zlib.decompress(target.read_bytes())
    except (OSError, zlib.error):
        return None


def load_blob_text(workspace: Union[str, Path], sha256_hex: Optional[str]) -> Optional[str]:
    raw = load_blob_bytes(workspace, sha256_hex)
    if raw is None:
        return None
    return raw.decode("utf-8", errors="replace")


class LeaseLedger:
    """SQLite WAL-backed optimistic concurrency lease store."""

    def __init__(self, workspace: Union[str, Path]) -> None:
        self.workspace = Path(workspace).resolve()
        self.state_dir = hardfence_dir(self.workspace)
        self.db_path = self.state_dir / LEDGER_DB_NAME
        self.lock_path = self.state_dir / LOCK_FILE_NAME
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=5.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=2000;")
        return conn

    def _init_db(self) -> None:
        with ExclusiveFileLock(self.lock_path):
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS read_leases (
                        agent_id TEXT NOT NULL,
                        file_path TEXT NOT NULL,
                        sha256 TEXT NOT NULL,
                        read_at REAL NOT NULL,
                        PRIMARY KEY (agent_id, file_path)
                    );
                    CREATE TABLE IF NOT EXISTS file_state (
                        file_path TEXT PRIMARY KEY,
                        last_sha256 TEXT NOT NULL,
                        last_writer TEXT NOT NULL,
                        updated_at REAL NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS lease_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ts REAL NOT NULL,
                        event_type TEXT NOT NULL,
                        agent_id TEXT NOT NULL,
                        file_path TEXT NOT NULL,
                        expected_sha256 TEXT,
                        disk_sha256 TEXT,
                        note TEXT
                    );
                    """
                )
            finally:
                conn.close()

    def get_journal_mode(self) -> str:
        conn = self._connect()
        try:
            row = conn.execute("PRAGMA journal_mode;").fetchone()
            return str(row[0]).lower() if row else ""
        finally:
            conn.close()

    def record_read_lease(
        self,
        agent_id: str,
        file_path: Union[str, Path],
        sha256_hex: str,
        base_bytes: Optional[bytes] = None,
    ) -> Dict[str, Any]:
        norm_path = normalize_file_path(file_path)
        now = time.time()
        if base_bytes is not None:
            store_blob(self.workspace, base_bytes, sha256_hex=sha256_hex)

        with ExclusiveFileLock(self.lock_path):
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE;")
                conn.execute(
                    """
                    INSERT INTO read_leases (agent_id, file_path, sha256, read_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(agent_id, file_path) DO UPDATE SET
                        sha256 = excluded.sha256,
                        read_at = excluded.read_at
                    """,
                    (agent_id, norm_path, sha256_hex, now),
                )
                conn.execute(
                    """
                    INSERT INTO lease_events (ts, event_type, agent_id, file_path, expected_sha256, disk_sha256, note)
                    VALUES (?, 'read_lease', ?, ?, ?, ?, '')
                    """,
                    (now, agent_id, norm_path, sha256_hex, sha256_hex),
                )
                conn.execute("COMMIT;")
            except Exception:
                conn.execute("ROLLBACK;")
                raise
            finally:
                conn.close()

        return {
            "agent_id": agent_id,
            "file_path": norm_path,
            "sha256": sha256_hex,
            "read_at": now,
        }

    def get_read_lease(
        self, agent_id: str, file_path: Union[str, Path]
    ) -> Optional[Dict[str, Any]]:
        norm_path = normalize_file_path(file_path)
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT agent_id, file_path, sha256, read_at FROM read_leases WHERE agent_id = ? AND file_path = ?",
                (agent_id, norm_path),
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def check_and_update_lease(
        self,
        agent_id: str,
        file_path: Union[str, Path],
        current_disk_sha256: str,
        new_sha256: Optional[str] = None,
        commit: bool = True,
        new_bytes: Optional[bytes] = None,
    ) -> CasCheckResult:
        """Verify agent's read lease against current disk hash; optionally commit new lease."""
        norm_path = normalize_file_path(file_path)
        now = time.time()

        with ExclusiveFileLock(self.lock_path):
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE;")
                lease = conn.execute(
                    "SELECT sha256, read_at FROM read_leases WHERE agent_id = ? AND file_path = ?",
                    (agent_id, norm_path),
                ).fetchone()
                state = conn.execute(
                    "SELECT last_sha256, last_writer, updated_at FROM file_state WHERE file_path = ?",
                    (norm_path,),
                ).fetchone()

                expected_sha: Optional[str] = str(lease["sha256"]) if lease else None
                read_at: Optional[float] = float(lease["read_at"]) if lease else None
                has_lease = lease is not None

                last_writer = "external/unknown"
                updated_at: Optional[float] = None
                elapsed: Optional[float] = None
                if state is not None:
                    if str(state["last_sha256"]) == current_disk_sha256:
                        last_writer = str(state["last_writer"])
                        updated_at = float(state["updated_at"])
                        elapsed = max(0.0, now - updated_at)
                    else:
                        last_writer = "external/unknown"
                        updated_at = float(state["updated_at"])
                        elapsed = max(0.0, now - updated_at)

                stale = has_lease and expected_sha != current_disk_sha256

                if stale:
                    conn.execute(
                        """
                        INSERT INTO lease_events (ts, event_type, agent_id, file_path, expected_sha256, disk_sha256, note)
                        VALUES (?, 'cas_conflict', ?, ?, ?, ?, ?)
                        """,
                        (now, agent_id, norm_path, expected_sha, current_disk_sha256, f"last_writer={last_writer}"),
                    )
                    conn.execute("COMMIT;")
                    return CasCheckResult(
                        stale=True,
                        has_lease=True,
                        file_path=norm_path,
                        agent_id=agent_id,
                        expected_sha256=expected_sha,
                        current_disk_sha256=current_disk_sha256,
                        last_writer=last_writer,
                        elapsed_seconds=elapsed,
                        read_at=read_at,
                        updated_at=updated_at,
                        committed_sha256=None,
                    )

                effective_sha = new_sha256 or current_disk_sha256
                if commit:
                    if new_bytes is not None and effective_sha:
                        store_blob(self.workspace, new_bytes, sha256_hex=effective_sha)
                    conn.execute(
                        """
                        INSERT INTO file_state (file_path, last_sha256, last_writer, updated_at)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(file_path) DO UPDATE SET
                            last_sha256 = excluded.last_sha256,
                            last_writer = excluded.last_writer,
                            updated_at = excluded.updated_at
                        """,
                        (norm_path, effective_sha, agent_id, now),
                    )
                    conn.execute(
                        """
                        INSERT INTO read_leases (agent_id, file_path, sha256, read_at)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(agent_id, file_path) DO UPDATE SET
                            sha256 = excluded.sha256,
                            read_at = excluded.read_at
                        """,
                        (agent_id, norm_path, effective_sha, now),
                    )
                    conn.execute(
                        """
                        INSERT INTO lease_events (ts, event_type, agent_id, file_path, expected_sha256, disk_sha256, note)
                        VALUES (?, 'write_allow', ?, ?, ?, ?, ?)
                        """,
                        (now, agent_id, norm_path, expected_sha, current_disk_sha256, f"new={effective_sha[:12]}"),
                    )
                conn.execute("COMMIT;")
                return CasCheckResult(
                    stale=False,
                    has_lease=has_lease,
                    file_path=norm_path,
                    agent_id=agent_id,
                    expected_sha256=expected_sha,
                    current_disk_sha256=current_disk_sha256,
                    last_writer=agent_id if commit else last_writer,
                    elapsed_seconds=0.0 if commit else elapsed,
                    read_at=read_at,
                    updated_at=now if commit else updated_at,
                    committed_sha256=effective_sha if commit else None,
                )
            except Exception:
                conn.execute("ROLLBACK;")
                raise
            finally:
                conn.close()

    def active_blob_hashes(self) -> set[str]:
        """Return blob hashes referenced by active read leases (safe from GC)."""
        conn = self._connect()
        try:
            rows = conn.execute("SELECT DISTINCT sha256 FROM read_leases").fetchall()
            return {str(r["sha256"]) for r in rows if r["sha256"]}
        finally:
            conn.close()


def record_read_lease(
    agent_id: str,
    file_path: Union[str, Path],
    sha256_hex: str,
    workspace: Optional[Union[str, Path]] = None,
    base_bytes: Optional[bytes] = None,
) -> Dict[str, Any]:
    ws = resolve_workspace(workspace=workspace, file_path=file_path)
    return LeaseLedger(ws).record_read_lease(
        agent_id=agent_id,
        file_path=file_path,
        sha256_hex=sha256_hex,
        base_bytes=base_bytes,
    )


def check_and_update_lease(
    agent_id: str,
    file_path: Union[str, Path],
    current_disk_sha256: str,
    new_sha256: Optional[str] = None,
    workspace: Optional[Union[str, Path]] = None,
    commit: bool = True,
    new_bytes: Optional[bytes] = None,
) -> CasCheckResult:
    ws = resolve_workspace(workspace=workspace, file_path=file_path)
    return LeaseLedger(ws).check_and_update_lease(
        agent_id=agent_id,
        file_path=file_path,
        current_disk_sha256=current_disk_sha256,
        new_sha256=new_sha256,
        commit=commit,
        new_bytes=new_bytes,
    )
