"""统一外部进程封装（唯一允许直接调用 subprocess 的模块）。"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO, cast

from .errors import SegError


def _creation_flags() -> int:
    if os.name == "nt":
        return int(getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return 0


def run_text(
    cmd: Sequence[str], *, timeout: float | None = None, cwd: str | Path | None = None
) -> subprocess.CompletedProcess[str]:
    """执行命令并以 UTF-8 文本返回 stdout/stderr，失败不抛异常。"""
    try:
        return subprocess.run(
            list(cmd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
            cwd=str(cwd) if cwd is not None else None,
            creationflags=_creation_flags(),
        )
    except FileNotFoundError as exc:
        raise SegError(
            "DEPENDENCY_MISSING",
            f"找不到可执行文件：{cmd[0]}",
            hint="确认已安装并加入 PATH，或设置对应路径环境变量",
            details={"command": str(cmd[0])},
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise SegError(
            "INTERNAL_ERROR",
            f"外部命令执行超时：{cmd[0]}",
            hint="缩小处理范围后重试",
            details={"command": str(cmd[0])},
        ) from exc


def run_bytes(cmd: Sequence[str], *, timeout: float | None = None) -> subprocess.CompletedProcess[bytes]:
    """执行命令并以字节返回 stdout/stderr，用于图像管道。"""
    try:
        return subprocess.run(
            list(cmd),
            capture_output=True,
            text=False,
            timeout=timeout,
            check=False,
            creationflags=_creation_flags(),
        )
    except FileNotFoundError as exc:
        raise SegError(
            "DEPENDENCY_MISSING",
            f"找不到可执行文件：{cmd[0]}",
            hint="确认已安装并加入 PATH，或设置对应路径环境变量",
            details={"command": str(cmd[0])},
        ) from exc


class BinaryProcess:
    """可流式读取 stdout 的子进程封装（stderr 落临时文件，避免管道死锁）。"""

    def __init__(self, cmd: Sequence[str]) -> None:
        self._stderr_file: BinaryIO = cast(BinaryIO, tempfile.TemporaryFile())
        try:
            self._proc: subprocess.Popen[bytes] = subprocess.Popen(
                list(cmd),
                stdout=subprocess.PIPE,
                stderr=self._stderr_file,
                creationflags=_creation_flags(),
            )
        except FileNotFoundError as exc:
            self._stderr_file.close()
            raise SegError(
                "DEPENDENCY_MISSING",
                f"找不到可执行文件：{cmd[0]}",
                hint="确认已安装并加入 PATH，或设置对应路径环境变量",
                details={"command": str(cmd[0])},
            ) from exc
        self._finished = False

    def read_exact(self, size: int) -> bytes:
        """读取指定字节；到 EOF 提前返回剩余字节。"""
        stdout = self._proc.stdout
        if stdout is None or size <= 0:
            return b""
        chunks: list[bytes] = []
        remaining = size
        while remaining > 0:
            chunk = stdout.read(remaining)
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    def finish(self) -> tuple[int, str]:
        """等待进程结束并返回 (退出码, stderr文本)。"""
        if self._finished:
            return self._returncode, self._stderr_text
        if self._proc.stdout is not None:
            self._proc.stdout.close()
        self._returncode = self._proc.wait()
        self._stderr_file.seek(0)
        raw = self._stderr_file.read()
        self._stderr_text = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else str(raw)
        self._stderr_file.close()
        self._finished = True
        return self._returncode, self._stderr_text

    def close(self) -> None:
        """终止未结束的子进程并释放资源。"""
        if not self._finished:
            if self._proc.poll() is None:
                self._proc.kill()
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            if self._proc.stdout is not None:
                self._proc.stdout.close()
            self._stderr_file.close()
            self._finished = True

    _returncode = 0
    _stderr_text = ""


@contextmanager
def binary_process_stream(cmd: Sequence[str]) -> Iterator[BinaryProcess]:
    stream = BinaryProcess(cmd)
    try:
        yield stream
    finally:
        stream.close()


def resolve_tool(env_name: str, binary: str) -> str:
    """优先环境变量指定路径，其次 PATH。"""
    configured = os.environ.get(env_name)
    if configured:
        return configured
    found = shutil.which(binary)
    if found:
        return found
    raise SegError(
        "DEPENDENCY_MISSING",
        f"缺少外部程序 {binary}",
        hint=f"安装 FFmpeg/ffprobe 并加入 PATH，或设置环境变量 {env_name}",
        details={"binary": binary, "env": env_name},
    )
