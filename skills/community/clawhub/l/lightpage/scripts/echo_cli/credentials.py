import contextlib
import errno
import fcntl
import hashlib
import json
import os
import stat
import tempfile
import time
from pathlib import Path

from echo_cli.compat import unlink


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def config_dir():
    path = Path(os.getenv("ECHO_CONFIG_DIR", "~/.config/echo")).expanduser()
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.is_symlink():
        raise RuntimeError("Credential directory must not be a symlink")
    path.chmod(0o700)
    return path


def atomic_json(path, value):
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".echo-")
    try:
        with os.fdopen(fd, "w") as output:
            json.dump(value, output, ensure_ascii=False)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@contextlib.contextmanager
def file_lock(lock_path, resource):
    if lock_path.is_symlink():
        raise RuntimeError(f"Lock for {resource} must not be a symlink")
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        deadline = time.monotonic() + 30
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise RuntimeError(
                        f"Another CLI process is updating {resource}; retry"
                    ) from None
                time.sleep(0.1)
        yield
    finally:
        os.close(fd)


class CredentialStore:
    backend = "file"

    def __init__(self, server, backend="file", *, directory=None):
        if backend != "file":
            raise ValueError("CredentialStore supports file credentials")
        self.account = digest(server)
        root = Path(directory).expanduser() if directory is not None else config_dir()
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.is_symlink():
            raise RuntimeError("Credential directory must not be a symlink")
        root.chmod(0o700)
        self.path = root / f"credentials-{self.account}.json"
        self.pending_path = root / f"login-{self.account}.json"
        self.login_lock_path = root / f"login-{self.account}.lock"
        self.lock_path = root / f"credentials-{self.account}.lock"

    def lock(self, *, login=False):
        return file_lock(self.login_lock_path if login else self.lock_path, "credentials")

    def preflight(self):
        fd, probe = tempfile.mkstemp(dir=self.path.parent, prefix=".echo-check-")
        os.close(fd)
        os.unlink(probe)

    def pending(self):
        path = self.pending_path
        if not path.exists():
            return None
        if path.is_symlink() or path.stat().st_mode & 0o077:
            raise RuntimeError("Pending login must have mode 0600 and not be a symlink")
        return json.loads(path.read_text())

    def load(self):
        # Atomic replacement lets readers use one complete version without the writer lock.
        error = "Credential file must be a regular file with mode 0600 and not be a symlink"
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise RuntimeError(error) from None
            raise
        with os.fdopen(fd) as stream:
            mode = os.fstat(stream.fileno()).st_mode
            if not stat.S_ISREG(mode) or mode & 0o077:
                raise RuntimeError(error)
            return json.load(stream)

    def save(self, value):
        atomic_json(self.path, value)

    def delete(self):
        unlink(self.pending_path)
        unlink(self.path)
