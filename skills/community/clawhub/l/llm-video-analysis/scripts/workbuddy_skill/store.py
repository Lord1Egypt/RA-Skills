from __future__ import annotations

import hashlib
import importlib
import json
import os
import sys
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Protocol, cast

from .errors import SkillError


class KeyringBackend(Protocol):
    def get_password(self, service: str, username: str) -> str | None: ...
    def set_password(self, service: str, username: str, password: str) -> None: ...
    def delete_password(self, service: str, username: str) -> None: ...


def identity_key(host: str, subject: str) -> str:
    return hashlib.sha256((host + "\0" + subject).encode()).hexdigest()


def system_backend() -> KeyringBackend:
    # Never use automatic keyring discovery (plugins may include plaintext backends).
    if sys.platform == "darwin":
        from keyring.backends.macOS import Keyring

        constructor = cast(Callable[[], KeyringBackend], Keyring)
        return constructor()
    if sys.platform == "win32":
        from keyring.backends.Windows import WinVaultKeyring

        constructor = cast(Callable[[], KeyringBackend], WinVaultKeyring)
        return constructor()
    raise SkillError(
        "UNSUPPORTED_CREDENTIAL_STORE",
        "This release supports macOS Keychain and Windows Credential Manager.",
        2,
    )


class CredentialStore:
    def __init__(self, backend: KeyringBackend | None = None) -> None:
        self.backend = backend or system_backend()

    def load(self, host: str, subject: str) -> dict[str, Any] | None:
        try:
            raw = self.backend.get_password(
                "LLMAnalyzeVideo.WorkBuddy.v1", identity_key(host, subject)
            )
            result = json.loads(raw) if raw else None
            if result is not None and not isinstance(result, dict):
                raise ValueError
            return result
        except Exception as error:
            if isinstance(error, SkillError):
                raise
            raise SkillError(
                "CREDENTIAL_STORE_UNAVAILABLE",
                "Unlock or enable the supported operating-system credential store.",
                3,
            ) from None

    def save(self, host: str, subject: str, tokens: dict[str, Any]) -> None:
        try:
            self.backend.set_password(
                "LLMAnalyzeVideo.WorkBuddy.v1", identity_key(host, subject), json.dumps(tokens)
            )
        except Exception:  # noqa: BLE001 - sanitize arbitrary native credential errors
            raise SkillError(
                "CREDENTIAL_STORE_UNAVAILABLE",
                "Credentials could not be saved securely; no plaintext fallback is allowed.",
                3,
            ) from None

    def delete(self, host: str, subject: str) -> None:
        try:
            if self.load(host, subject) is not None:
                self.backend.delete_password(
                    "LLMAnalyzeVideo.WorkBuddy.v1", identity_key(host, subject)
                )
        except SkillError:
            raise
        except Exception:  # noqa: BLE001 - sanitize arbitrary native credential errors
            raise SkillError(
                "CREDENTIAL_STORE_UNAVAILABLE", "Local credentials could not be removed.", 3
            ) from None


class StateStore:
    def __init__(self, root: Path) -> None:
        if root.is_symlink():
            raise SkillError("UNSAFE_STATE_PATH", "State directory cannot be a symbolic link.", 2)
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if os.name != "nt":
            root.chmod(0o700)
        self.root = root

    @contextmanager
    def guard(self, name: str = "state", *, timeout: float = 10) -> Iterator[None]:
        path = self.root / (hashlib.sha256(name.encode()).hexdigest() + ".lock")
        if path.is_symlink():
            raise SkillError("UNSAFE_STATE_PATH", "Lock path cannot be a symbolic link.", 2)
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(descriptor, "r+b") as stream:
            started = time.monotonic()
            acquired = False
            try:
                while not acquired:
                    try:
                        if os.name == "nt":
                            msvcrt = importlib.import_module("msvcrt")
                            # Native byte locks may extend beyond EOF. Pre-writing
                            # byte zero would fail while another process owns it.
                            stream.seek(0)
                            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                        else:
                            fcntl = importlib.import_module("fcntl")
                            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        acquired = True
                    except OSError:
                        if time.monotonic() - started >= timeout:
                            raise SkillError(
                                "STATE_LOCK_TIMEOUT",
                                "Another client operation is using this state; retry later.",
                                4,
                            ) from None
                        time.sleep(0.05)
                yield
            finally:
                if acquired:
                    if os.name == "nt":
                        msvcrt = importlib.import_module("msvcrt")
                        stream.seek(0)
                        msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
                    else:
                        fcntl = importlib.import_module("fcntl")
                        fcntl.flock(stream.fileno(), fcntl.LOCK_UN)

    def _read(self, name: str = "state.json") -> dict[str, Any]:
        path = self.root / name
        if path.is_symlink():
            raise SkillError("UNSAFE_STATE_PATH", "State file cannot be a symbolic link.", 2)
        try:
            result = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            if not isinstance(result, dict):
                raise TypeError
            return result
        except (OSError, ValueError, TypeError):
            raise SkillError(
                "STATE_CORRUPT", "State is unreadable; preserve it for submission recovery.", 4
            ) from None

    def _write(self, data: dict[str, Any], name: str = "state.json") -> None:
        path = self.root / name
        temporary = self.root / (uuid.uuid4().hex + ".tmp")
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
            if os.name != "nt":
                directory = os.open(self.root, os.O_RDONLY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
        finally:
            temporary.unlink(missing_ok=True)

    def account(self, host: str) -> str:
        with self.guard():
            result = self._read().get("accounts", {}).get(host)
        if not isinstance(result, str) or not result:
            raise SkillError(
                "LOGIN_REQUIRED", "Log in through the browser before calling the API.", 3
            )
        return result

    def set_account(self, host: str, subject: str | None) -> None:
        with self.guard():
            data = self._read()
            accounts = data.setdefault("accounts", {})
            if subject is None:
                accounts.pop(host, None)
            else:
                accounts[host] = subject
            self._write(data)

    def configure(self, config: dict[str, Any]) -> None:
        with self.guard():
            self._write(config, "config.json")

    def config(self) -> dict[str, Any]:
        with self.guard():
            return self._read("config.json")

    def submission(
        self, host: str, subject: str, source: str, options: dict[str, Any]
    ) -> dict[str, Any]:
        fingerprint = hashlib.sha256(
            json.dumps(
                [host, subject, source, options], sort_keys=True, separators=(",", ":")
            ).encode()
        ).hexdigest()
        with self.guard():
            data = self._read()
            submissions = data.setdefault("submissions", {})
            if fingerprint not in submissions:
                submissions[fingerprint] = {
                    "key": str(uuid.uuid4()),
                    "fingerprint": fingerprint,
                    "result": None,
                }
                self._write(data)
            return dict(submissions[fingerprint])

    def accepted(self, fingerprint: str, result: dict[str, Any]) -> None:
        with self.guard():
            data = self._read()
            data["submissions"][fingerprint]["result"] = result
            self._write(data)
