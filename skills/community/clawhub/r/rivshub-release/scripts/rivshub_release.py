#!/usr/bin/env python3
"""RivsHub release installer / upgrader / downgrader for Enrigin machines.

Drives `rivshub update` on a target machine over SSH. See SKILL.md for usage.
"""

from __future__ import annotations

import argparse
import base64
import getpass
import json
import os
import pty
import re
import select
import shlex
import shutil
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

SERVER = "https://rivshub.enrigin.com.cn"
INSTALL_SH_URL = f"{SERVER}/install.sh"
APPLY_LOG = "/tmp/rivshub-apply.log"
APPLY_ERR = "/tmp/rivshub-apply.err"
APPLY_RC = "/tmp/rivshub-apply.rc"
APPLY_PID = "/tmp/rivshub-apply.pid"

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_USAGE = 2
EXIT_REBOOT_REQUIRED = 3
EXIT_PREFLIGHT = 4
EXIT_CONFIRM = 5
EXIT_TIMEOUT = 6


class SkillError(Exception):
    def __init__(self, message: str, code: int = EXIT_FAIL):
        super().__init__(message)
        self.code = code


class DownloadTimeout(SkillError):
    def __init__(self, message: str):
        super().__init__(message, EXIT_TIMEOUT)


# ---------------------------------------------------------------------------
# JSON / version helpers
# ---------------------------------------------------------------------------

def extract_json(text: str) -> Any:
    """Pull the first JSON value out of CLI output that may have warning prefixes."""
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch in "{[":
            try:
                value, _ = dec.raw_decode(text[i:])
                return value
            except json.JSONDecodeError:
                continue
    raise ValueError(f"no JSON found in output: {text[:300]!r}")


def version_key(version: str) -> Tuple[int, ...]:
    base = version.split("-", 1)[0]
    parts = []
    for piece in re.split(r"[._]", base):
        m = re.match(r"\d+", piece)
        parts.append(int(m.group(0)) if m else 0)
    return tuple(parts)


def compare_versions(a: str, b: str) -> int:
    ka, kb = version_key(a), version_key(b)
    width = max(len(ka), len(kb))
    ka += (0,) * (width - len(ka))
    kb += (0,) * (width - len(kb))
    return (ka > kb) - (ka < kb)


def satisfies(version: str, constraint: str) -> bool:
    """Very small subset of Debian version constraints: >=, >, <=, <, =, ==."""
    m = re.match(r"\s*(>=|<=|==|=|>|<)\s*(\S+)\s*$", constraint)
    if not m:
        return True
    op, want = m.groups()
    cmp = compare_versions(version, want)
    return {
        ">=": cmp >= 0,
        ">": cmp > 0,
        "<=": cmp <= 0,
        "<": cmp < 0,
        "=": cmp == 0,
        "==": cmp == 0,
    }[op]


def human_bytes(num: Optional[int]) -> str:
    if not num:
        return "unknown"
    units = ["B", "KiB", "MiB", "GiB", "TiB"]
    value = float(num)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.2f} {unit}"
        value /= 1024
    return f"{num} B"


def format_duration(seconds: float) -> str:
    total = int(seconds)
    if total < 60:
        return f"{total}s"
    if total < 3600:
        return f"{total // 60}m{total % 60:02d}s"
    return f"{total // 3600}h{(total % 3600) // 60:02d}m"


def arch_to_deb(arch: str) -> str:
    return {"x86_64": "amd64", "aarch64": "arm64", "arm64": "arm64", "amd64": "amd64"}.get(arch, arch)


class Progress:
    """Numbered phases plus a rate-limited live detail line.

    Phases go to stderr so stdout stays clean for the report. On a terminal the
    detail line is rewritten in place; when the output is captured it degrades to
    at most one plain line every few seconds so logs stay readable.
    """

    def __init__(self, total: int):
        self.total = max(1, total)
        self.index = 0
        self.stream = sys.stderr
        self.tty = bool(getattr(self.stream, "isatty", lambda: False)())
        self.phase = ""
        self.detail = ""
        self.fraction: Optional[float] = None
        self.started = time.time()
        self.phase_started = time.time()
        self.last_render = 0.0
        self._wide = 0

    def _clear(self) -> None:
        if self.tty and self._wide:
            self.stream.write("\r" + " " * self._wide + "\r")
            self._wide = 0

    def step(self, title: str) -> None:
        self.index = min(self.index + 1, self.total)
        self._clear()
        self.phase = title
        self.detail = ""
        self.fraction = None
        self.phase_started = time.time()
        self.stream.write(f"\n[{self.index}/{self.total}] {title}\n")
        self.stream.flush()
        self.last_render = time.time()

    def update(self, detail: Optional[str] = None, fraction: Optional[float] = None,
               force: bool = False) -> None:
        if detail is not None:
            self.detail = detail
            self.fraction = None
        if fraction is not None:
            self.fraction = max(0.0, min(1.0, fraction))
        now = time.time()
        gap = 0.8 if self.tty else 4.0
        if not force and now - self.last_render < gap:
            return
        line = self.detail
        if self.fraction is not None:
            line += f"  {self.fraction * 100:5.1f}%"
        line += f"  ({format_duration(now - self.phase_started)})"
        if not self.detail:
            return
        if self.tty:
            self.stream.write("\r" + line + " " * max(0, self._wide - len(line)) + "\r")
            self._wide = max(len(line), self._wide)
        else:
            self.stream.write(f"      {line}\n")
        self.stream.flush()
        self.last_render = now

    def note(self, text: str) -> None:
        self._clear()
        self.stream.write(f"      {text}\n")
        self.stream.flush()
        self.last_render = time.time()

    def finish_phase(self) -> None:
        if self.tty:
            self._clear()
            self.stream.write(f"      {self.detail}\n" if self.detail else "")
            self.stream.flush()



# ---------------------------------------------------------------------------
# SSH transport
# ---------------------------------------------------------------------------

class Remote:
    def __init__(
        self,
        host: str,
        user: str,
        port: int = 22,
        password: Optional[str] = None,
        identity: Optional[str] = None,
    ):
        self.host = host
        self.user = user
        self.port = port
        self.password = password
        self.identity = identity
        if password and not shutil.which("sshpass"):
            raise SkillError("sshpass is required for password authentication on the controller")

    def _argv(self, tty: bool = False) -> List[str]:
        argv: List[str] = []
        if self.password:
            argv += ["sshpass", "-e"]
        argv += [
            "ssh",
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", "ConnectTimeout=15",
            "-o", "ServerAliveInterval=30",
            "-o", "ServerAliveCountMax=4",
            "-o", "LogLevel=ERROR",
            "-p", str(self.port),
        ]
        if not self.password and not self.identity:
            # Let agent/config keys work, but never hang waiting for a password prompt.
            argv += ["-o", "BatchMode=yes"]
        if tty:
            argv.append("-tt")
        if self.identity:
            argv += ["-i", self.identity]
        argv.append(f"{self.user}@{self.host}")
        return argv

    def _env(self) -> Dict[str, str]:
        # Only pass what ssh/sshpass need; never snapshot the full environment.
        keep = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "SSH_AUTH_SOCK", "TERM")
        env = {k: os.environ[k] for k in keep if k in os.environ}
        env.setdefault("PATH", "/usr/local/bin:/usr/bin:/bin")
        if self.password:
            env["SSHPASS"] = self.password
        return env

    def run_script(self, script: str, timeout: int = 120) -> subprocess.CompletedProcess:
        argv = self._argv() + ["bash -s"]
        try:
            return subprocess.run(
                argv, input=script, capture_output=True, text=True,
                timeout=timeout, env=self._env(),
            )
        except subprocess.TimeoutExpired as exc:
            raise DownloadTimeout(f"remote command timed out after {timeout}s") from exc

    def run(self, command: str, timeout: int = 120) -> subprocess.CompletedProcess:
        return self.run_script("set -o pipefail\n" + command + "\n", timeout=timeout)

    def run_tty(self, command: str, secret: Optional[str], timeout: int,
                echo: bool = True) -> Tuple[int, str]:
        """Run a command on a pty, answering sudo/password prompts with `secret`."""
        argv = self._argv(tty=True) + ["bash -lc " + shlex.quote(command)]
        proc = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, env=self._env(), bufsize=0,
        )
        assert proc.stdin and proc.stdout
        output: List[str] = []
        sent = 0
        last_sent = 0.0
        deadline = time.time() + timeout
        prompt_re = re.compile(r"\[sudo\] password|sudo.*password|密码|Password:", re.I)
        while True:
            if time.time() > deadline:
                proc.kill()
                raise DownloadTimeout(f"tty command timed out after {timeout}s")
            chunk = proc.stdout.read1(4096) if hasattr(proc.stdout, "read1") else proc.stdout.read(4096)
            if not chunk:
                break
            text = chunk.decode("utf-8", "replace")
            output.append(text)
            if echo:
                sys.stderr.write(text)
                sys.stderr.flush()
            now = time.time()
            # A driver apply can invoke sudo more than once (module unload,
            # package install); answer each prompt, but not output that merely
            # mentions "password".
            if (secret and sent < 5 and prompt_re.search(text[-400:])
                    and now - last_sent > 1.0):
                proc.stdin.write((secret + "\n").encode())
                proc.stdin.flush()
                sent += 1
                last_sent = now
        rc = proc.wait()
        return rc, "".join(output)

    def stream(self, command: str, on_line, timeout: int = 21600,
               prefix: str = "", on_tick=None) -> int:
        """Run a command, feeding stdout+stderr lines to `on_line` as they arrive."""
        argv = self._argv() + ["bash -s"]
        script = ("set -o pipefail\n" + (prefix + "\n" if prefix else "") + command + "\n").encode()
        proc = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, env=self._env(),
            start_new_session=True, bufsize=0,
        )
        return _stream_process(proc, script, on_line, timeout, on_tick)

    def upload(self, local_path: str, remote_path: str, progress: Optional[Progress] = None,
               timeout: int = 21600) -> None:
        """Copy a local file to the target over ssh, reporting byte progress."""
        size = os.path.getsize(local_path)
        argv = self._argv() + ["cat > " + shlex.quote(remote_path)]
        proc = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, env=self._env(),
        )
        assert proc.stdin and proc.stderr
        sent = 0
        try:
            with open(local_path, "rb") as fh:
                while True:
                    chunk = fh.read(4 * 1024 * 1024)
                    if not chunk:
                        break
                    proc.stdin.write(chunk)
                    sent += len(chunk)
                    if progress:
                        progress.update(
                            f"uploading {human_bytes(sent)} / {human_bytes(size)}",
                            sent / size if size else None,
                        )
            proc.stdin.close()
            rc = proc.wait(timeout=timeout)
        except (BrokenPipeError, OSError) as exc:
            _terminate(proc)
            raise SkillError(f"upload to {remote_path} failed: {exc}") from exc
        except subprocess.TimeoutExpired:
            _terminate(proc)
            raise DownloadTimeout(f"upload timed out after {timeout}s")
        if rc != 0:
            err = proc.stderr.read().decode("utf-8", "replace")
            raise SkillError(f"upload to {remote_path} failed (rc={rc}):\n{err[-2000:]}")


def _terminate(proc: subprocess.Popen) -> None:
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    try:
        proc.wait(timeout=10)
    except Exception:
        pass


def _stream_process(proc: subprocess.Popen, script: bytes, on_line, timeout: int,
                    on_tick=None) -> int:
    """Feed process output lines to `on_line` until EOF or timeout; return the rc."""
    assert proc.stdin and proc.stdout
    try:
        proc.stdin.write(script)
        proc.stdin.close()
    except (BrokenPipeError, OSError):
        pass
    fd = proc.stdout.fileno()
    buf = b""
    deadline = time.time() + timeout
    last_tick = time.time()
    try:
        while True:
            remaining = deadline - time.time()
            if remaining <= 0:
                raise DownloadTimeout(f"command is still running after {timeout}s")
            ready, _, _ = select.select([fd], [], [], min(1.0, remaining))
            if not ready:
                if on_tick and time.time() - last_tick >= 20:
                    on_tick()
                    last_tick = time.time()
                continue
            last_tick = time.time()
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            buf += chunk
            # Docker/rivshub draw progress bars with bare \r; split on either
            # so those updates reach the progress line instead of piling up.
            while True:
                m = re.search(rb"[\r\n]", buf)
                if not m:
                    break
                raw, buf = buf[:m.start()], buf[m.end():]
                text = raw.decode("utf-8", "replace").rstrip("\r")
                if text:
                    on_line(text)
        if buf:
            on_line(buf.decode("utf-8", "replace").rstrip())
        return proc.wait(timeout=10)
    except BaseException:
        _terminate(proc)
        raise


class LocalRemote:
    """Same transport surface as Remote, for `--host local`."""

    def __init__(self, user: str):
        self.host = "local"
        self.user = user or "local"
        self.password = None
        self.identity = None

    def _env(self) -> Dict[str, str]:
        keep = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "SSH_AUTH_SOCK", "TERM")
        env = {k: os.environ[k] for k in keep if k in os.environ}
        env.setdefault("PATH", "/usr/local/bin:/usr/bin:/bin")
        return env

    def run_script(self, script: str, timeout: int = 120) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(
                ["bash", "-s"], input=script, capture_output=True, text=True,
                timeout=timeout, env=self._env(),
            )
        except subprocess.TimeoutExpired as exc:
            raise DownloadTimeout(f"command timed out after {timeout}s") from exc

    def run(self, command: str, timeout: int = 120) -> subprocess.CompletedProcess:
        return self.run_script("set -o pipefail\n" + command + "\n", timeout=timeout)

    def stream(self, command: str, on_line, timeout: int = 21600,
               prefix: str = "", on_tick=None) -> int:
        script = ("set -o pipefail\n" + (prefix + "\n" if prefix else "") + command + "\n").encode()
        proc = subprocess.Popen(
            ["bash", "-s"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, env=self._env(),
            start_new_session=True, bufsize=0,
        )
        return _stream_process(proc, script, on_line, timeout, on_tick)

    def upload(self, local_path: str, remote_path: str, progress: Optional[Progress] = None,
               timeout: int = 21600) -> None:
        size = os.path.getsize(local_path)
        sent = 0
        with open(local_path, "rb") as src, open(remote_path, "wb") as dst:
            while True:
                chunk = src.read(4 * 1024 * 1024)
                if not chunk:
                    break
                dst.write(chunk)
                sent += len(chunk)
                if progress:
                    progress.update(
                        f"copying {human_bytes(sent)} / {human_bytes(size)}",
                        sent / size if size else None,
                    )

    def run_tty(self, command: str, secret: Optional[str], timeout: int,
                echo: bool = True) -> Tuple[int, str]:
        """Run `command` on a pty locally and answer password prompts on it."""
        master, slave = pty.openpty()
        proc = subprocess.Popen(
            ["bash", "-lc", command], stdin=slave, stdout=slave, stderr=slave,
            env=self._env(), close_fds=True,
        )
        os.close(slave)
        output: List[str] = []
        sent = 0
        last_sent = 0.0
        deadline = time.time() + timeout
        prompt_re = re.compile(r"\[sudo\] password|sudo.*password|密码|Password:", re.I)
        try:
            while True:
                remaining = deadline - time.time()
                if remaining <= 0:
                    raise DownloadTimeout(f"tty command timed out after {timeout}s")
                ready, _, _ = select.select([master], [], [], min(1.0, remaining))
                if not ready:
                    if proc.poll() is not None:
                        break
                    continue
                try:
                    chunk = os.read(master, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                text = chunk.decode("utf-8", "replace")
                output.append(text)
                if echo:
                    sys.stderr.write(text)
                    sys.stderr.flush()
                now = time.time()
                if (secret and sent < 5 and prompt_re.search(text[-400:])
                        and now - last_sent > 1.0):
                    os.write(master, (secret + "\n").encode())
                    sent += 1
                    last_sent = now
        finally:
            try:
                os.close(master)
            except OSError:
                pass
        rc = proc.wait()
        return rc, "".join(output)


# ---------------------------------------------------------------------------
# Planning model
# ---------------------------------------------------------------------------

@dataclass
class Preflight:
    raw: Dict[str, Any] = field(default_factory=dict)
    os_id: str = ""
    os_version: str = ""
    os_name: str = ""
    arch: str = ""
    kernel: str = ""
    accelerators: int = 0
    ecu_nodes: List[str] = field(default_factory=list)
    rivshub_path: str = ""
    rivshub_version: str = ""
    docker_path: str = ""
    docker_version: str = ""
    docker_root: str = ""
    docker_free: Optional[int] = None
    docker_accessible: bool = False
    is_root: bool = False
    sudo_passwordless: bool = False
    sudo_path: str = ""
    has_dpkg_apt: bool = False
    http_code: str = ""
    packages: Dict[str, str] = field(default_factory=dict)
    images: List[str] = field(default_factory=list)

    @property
    def os_supported(self) -> bool:
        if self.os_id in ("ubuntu", "debian", "uos", "kylin", "neokylin", "deepin"):
            return True
        # install.sh only needs a Debian-family userland (dpkg + apt-get).
        return self.has_dpkg_apt


@dataclass
class Plan:
    component: str
    current: Optional[str]
    target: str
    relation: str
    size: Optional[int]
    restart: str
    requires: Dict[str, str]
    blockers: List[str]
    notes: str
    image: Dict[str, Any] = field(default_factory=dict)
    local_version_meta: Dict[str, Any] = field(default_factory=dict)
    needs_downgrade_flag: bool = False
    free_bytes: Optional[int] = None
    warnings: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Skill runner
# ---------------------------------------------------------------------------

class RivsHubRelease:
    def __init__(self, remote: Remote, args: argparse.Namespace):
        self.r = remote
        self.args = args
        self.report: Dict[str, Any] = {
            "host": f"{remote.user}@{remote.host}",
            "component": args.component,
            "requestedVersion": args.version,
            "startedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        self.pre: Optional[Preflight] = None
        self.check: Optional[Dict[str, Any]] = None
        self.plan: Optional[Plan] = None
        self.catalogs: Dict[str, Any] = {}
        self.raw_catalogs: Dict[str, Any] = {}
        self.p = Progress(4)
        self.force_apply = False
        self._layers_done: set = set()
        self._layers_total = 0

    # -- logging ------------------------------------------------------------

    def info(self, msg: str) -> None:
        print(msg, flush=True)

    def warn(self, msg: str) -> None:
        print(f"WARN: {msg}", file=sys.stderr, flush=True)

    def step(self, title: str) -> None:
        self.p.step(title)

    # -- sudo credentials ---------------------------------------------------

    def sudo_password(self, reason: str) -> str:
        """Return the sudo password, prompting the operator when it is missing.

        Only called once preflight has established that sudo is needed (the user
        is neither root nor passwordless). Running the tool in a terminal asks
        for the password on the controlling TTY; in a captured/non-interactive
        session there is nothing to ask on, so fail instead of letting sudo
        hang on its prompt.
        """
        if self.args.sudo_password:
            return self.args.sudo_password
        target = f"{self.args.user}@{self.r.host}"
        if not sys.stdin.isatty():
            raise SkillError(
                f"{reason} needs sudo, but no password was supplied and this is not "
                "an interactive terminal. Set RIVSHUB_SUDO_PASSWORD or pass "
                "--sudo-password (an empty password is not accepted).",
                EXIT_PREFLIGHT,
            )
        try:
            pw = getpass.getpass(f"sudo password for {target} ({reason}): ")
        except (EOFError, KeyboardInterrupt, OSError):
            pw = ""
        if not pw:
            raise SkillError(
                f"{reason} needs sudo, but no password was supplied and no terminal "
                "is available. Set RIVSHUB_SUDO_PASSWORD or pass --sudo-password "
                "(an empty password is not accepted).",
                EXIT_PREFLIGHT,
            )
        self.args.sudo_password = pw
        return pw

    # -- 1. discovery -------------------------------------------------------

    def discover(self, need_network: bool = True, require_accel: bool = True) -> Preflight:
        self.step("Environment discovery")
        net_probe = (
            "echo \"http_code=$(curl -sS -m 12 -o /dev/null -w '%{http_code}' "
            f"{SERVER}/api/public/downloads 2>/dev/null)\""
            if need_network else 'echo "http_code=skipped"'
        )
        script = r"""
set +e
echo "uname=$(uname -s 2>/dev/null)"
echo "arch=$(uname -m 2>/dev/null)"
echo "kernel=$(uname -r 2>/dev/null)"
if [ -r /etc/os-release ]; then . /etc/os-release; fi
echo "os_id=${ID:-}"
echo "os_version=${VERSION_ID:-}"
echo "os_name=${PRETTY_NAME:-}"
echo "rivshub_path=$(command -v rivshub 2>/dev/null)"
echo "rivshub_version=$(rivshub --version 2>/dev/null | head -1)"
echo "docker_path=$(command -v docker 2>/dev/null)"
echo "docker_version=$(docker info --format '{{.ServerVersion}}' 2>/dev/null)"
echo "docker_root=$(docker info --format '{{.DockerRootDir}}' 2>/dev/null)"
echo "is_root=$([ "$(id -u)" = 0 ] && echo 1 || echo 0)"
echo "sudo_path=$(command -v sudo 2>/dev/null)"
echo "has_dpkg_apt=$([ -n "$(command -v dpkg 2>/dev/null)" ] && [ -n "$(command -v apt-get 2>/dev/null)" ] && echo 1 || echo 0)"
sudo -n true >/dev/null 2>&1 && echo "sudo_nopass=1" || echo "sudo_nopass=0"
@@NET@@
echo "accelerators=$(lspci -nn 2>/dev/null | grep -ci '1fbd:')"
echo "ecu_nodes=$(ls -1 /dev/ecu* 2>/dev/null | tr '\n' ',')"
echo "packages_begin"
dpkg-query -W -f='${Package}=${Version}\n' erml ersmi hlsmi rivshub-cli 2>/dev/null
echo "packages_end"
echo "images_begin"
docker images --format '{{.Repository}}:{{.Tag}}|{{.ID}}' 2>/dev/null | grep -i all_in_one
echo "images_end"
""".replace("@@NET@@", net_probe)
        cp = self.r.run_script(script, timeout=90)
        lines = cp.stdout.splitlines()
        pre = Preflight()
        packages: Dict[str, str] = {}
        images: List[str] = []
        section = ""
        for line in lines:
            if line == "packages_begin":
                section = "packages"; continue
            if line == "packages_end":
                section = ""; continue
            if line == "images_begin":
                section = "images"; continue
            if line == "images_end":
                section = ""; continue
            if section == "packages" and "=" in line:
                name, ver = line.split("=", 1)
                packages[name] = ver
                continue
            if section == "images" and line.strip():
                images.append(line.strip())
                continue
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key == "uname" and value != "Linux":
                raise SkillError(f"target is not Linux ({value})", EXIT_PREFLIGHT)
            if key in {
                "os_id", "os_version", "os_name", "arch", "kernel",
                "rivshub_path", "rivshub_version", "docker_path",
                "docker_version", "docker_root", "http_code",
            }:
                setattr(pre, key, value)
            elif key == "accelerators":
                try:
                    pre.accelerators = int(value or 0)
                except ValueError:
                    pre.accelerators = 0
            elif key == "is_root":
                pre.is_root = value == "1"
            elif key == "sudo_path":
                pre.sudo_path = value
            elif key == "has_dpkg_apt":
                pre.has_dpkg_apt = value == "1"
            elif key == "sudo_nopass":
                pre.sudo_passwordless = value == "1"
            elif key == "ecu_nodes":
                pre.ecu_nodes = [x for x in value.split(",") if x]
        pre.packages = packages
        pre.images = images
        pre.docker_accessible = bool(pre.docker_version)
        if pre.docker_root:
            df = self.r.run(
                f"df -B1 --output=avail {shlex.quote(pre.docker_root)} 2>/dev/null | tail -1"
            )
            try:
                pre.docker_free = int(df.stdout.strip())
            except ValueError:
                pre.docker_free = None
        pre.raw = {
            "os": pre.os_name, "arch": pre.arch, "kernel": pre.kernel,
            "accelerators": pre.accelerators, "ecuNodes": pre.ecu_nodes,
            "rivshub": pre.rivshub_version or None,
            "docker": pre.docker_version or None, "dockerRoot": pre.docker_root,
            "dockerFree": pre.docker_free, "packages": pre.packages,
            "images": pre.images, "networkHttp": pre.http_code,
            "sudoPasswordless": pre.sudo_passwordless, "isRoot": pre.is_root,
            "sudoPath": pre.sudo_path, "debianFamily": pre.has_dpkg_apt,
        }
        self.pre = pre
        self.report["environment"] = pre.raw

        accel_note = pre.accelerators or len(pre.ecu_nodes)
        self.info(f"target      : {self.r.user}@{self.r.host}")
        self.info(f"os          : {pre.os_name or pre.os_id} {pre.os_version} ({pre.arch}, kernel {pre.kernel})")
        self.info(f"accelerator : {pre.accelerators} PCI device(s) 1fbd, {len(pre.ecu_nodes)} /dev/ecu node(s)")
        self.info(f"rivshub     : {pre.rivshub_version or 'NOT INSTALLED'}")
        self.info(f"docker      : {pre.docker_version or 'NOT FOUND'}  root={pre.docker_root or '-'}  free={human_bytes(pre.docker_free)}")
        for name, ver in sorted(pre.packages.items()):
            self.info(f"package     : {name} {ver}")
        for img in pre.images:
            self.info(f"image       : {img}")

        if not pre.os_supported:
            raise SkillError(
                f"unsupported OS '{pre.os_id} {pre.os_version}': rivshub install needs a "
                "Debian-family userland (dpkg + apt-get) or Ubuntu/Debian",
                EXIT_PREFLIGHT,
            )
        if pre.os_id not in ("ubuntu", "debian"):
            self.warn(
                f"OS '{pre.os_id} {pre.os_version}' is not Ubuntu/Debian; proceeding as a "
                "Debian-family system (dpkg + apt-get detected)"
            )
        if pre.arch not in ("x86_64", "aarch64"):
            raise SkillError(f"unsupported architecture {pre.arch}", EXIT_PREFLIGHT)
        if require_accel and not accel_note:
            raise SkillError(
                "no Enrigin accelerator found (PCI vendor 1fbd / /dev/ecu*); "
                "online updates require a card — use an offline bundle via "
                "`rivshub update import <bundle.tar>` or --mode import",
                EXIT_PREFLIGHT,
            )
        if not require_accel and not accel_note:
            self.warn("no Enrigin accelerator detected; offline import will proceed "
                      "(the image loads without one, but it cannot run here)")
        if need_network and pre.http_code != "200":
            raise SkillError(
                f"target cannot reach {SERVER} (HTTP {pre.http_code})", EXIT_PREFLIGHT
            )
        if self.args.component == "rivs-sdk":
            if not pre.docker_path:
                raise SkillError("docker is required for rivs-sdk but was not found", EXIT_PREFLIGHT)
            if not pre.docker_accessible:
                raise SkillError(
                    "cannot talk to the docker daemon as this user "
                    "(add the user to the docker group and re-login)", EXIT_PREFLIGHT
                )
        return pre

    # -- 2. rivshub CLI -----------------------------------------------------

    def ensure_rivshub(self) -> None:
        pre = self.pre
        assert pre
        self.step("Rivshub CLI")
        if pre.rivshub_path:
            self.p.note(f"rivshub {pre.rivshub_version} already installed at {pre.rivshub_path}")
            return
        if self.args.no_install:
            raise SkillError("rivshub is not installed and --no-install was given", EXIT_PREFLIGHT)
        if not (pre.is_root or pre.sudo_passwordless):
            if not pre.sudo_path:
                raise SkillError(
                    "rivshub is missing and installing it needs sudo, but sudo is "
                    "not installed on the target",
                    EXIT_PREFLIGHT,
                )
            sudo_pw = self.sudo_password("install the rivshub CLI")
        else:
            sudo_pw = self.args.sudo_password
        self.p.update("downloading the rivshub installer", force=True)
        download = f"""
set -e
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a
curl -fsSL --retry 3 --connect-timeout 20 -o /tmp/rivshub-install.sh {INSTALL_SH_URL}
"""
        dl = self.r.run_script(download, timeout=120)
        if dl.returncode != 0:
            raise SkillError(
                "failed to download the rivshub installer:\n" + (dl.stderr or dl.stdout)[-3000:],
                EXIT_PREFLIGHT,
            )
        self.p.update("installing the rivshub CLI package", force=True)
        env_prefix = "DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a "
        if pre.is_root:
            cp = self.r.run_script(env_prefix + "bash /tmp/rivshub-install.sh cli", timeout=420)
            rc, out = cp.returncode, (cp.stderr or cp.stdout)
        elif pre.sudo_passwordless:
            cp = self.r.run_script(env_prefix + "sudo -n bash /tmp/rivshub-install.sh cli", timeout=420)
            rc, out = cp.returncode, (cp.stderr or cp.stdout)
        else:
            # Answer the sudo prompt on a pty instead of piping the password to sudo.
            rc, out = self.r.run_tty(
                env_prefix + "sudo bash /tmp/rivshub-install.sh cli", sudo_pw, 420
            )
        if rc != 0:
            raise SkillError(
                "rivshub CLI installation failed:\n" + (out or "")[-3000:],
                EXIT_PREFLIGHT,
            )
        self._refresh_rivshub()
        self.p.note(f"installed rivshub {pre.rivshub_version} at {pre.rivshub_path}")

    def _refresh_rivshub(self) -> None:
        assert self.pre
        verify = self.r.run("command -v rivshub && rivshub --version", timeout=30)
        if verify.returncode != 0:
            raise SkillError("rivshub installation did not produce a working CLI", EXIT_PREFLIGHT)
        self.pre.rivshub_path = verify.stdout.splitlines()[0].strip()
        self.pre.rivshub_version = verify.stdout.splitlines()[-1].strip()

    def install_cli_deb(self, deb_path: str) -> None:
        """Install a RivsHub CLI .deb that is already on the target."""
        assert self.pre
        pre = self.pre
        if pre.is_root:
            cmd = "dpkg -i " + shlex.quote(deb_path)
        elif pre.sudo_passwordless:
            cmd = "sudo -n env DEBIAN_FRONTEND=noninteractive dpkg -i " + shlex.quote(deb_path)
        else:
            self.sudo_password("install the rivshub CLI package")
            cmd = "sudo env DEBIAN_FRONTEND=noninteractive dpkg -i " + shlex.quote(deb_path)
        env_prefix = "export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a\n"
        needs_tty = not pre.is_root and not pre.sudo_passwordless
        if needs_tty:
            rc, out = self.r.run_tty(env_prefix + cmd, self.args.sudo_password, 420, echo=False)
        else:
            cp = self.r.run_script(env_prefix + "set -e\n" + cmd, timeout=420)
            rc, out = cp.returncode, (cp.stderr or cp.stdout)
        if rc != 0:
            raise SkillError(
                f"installing {deb_path} failed (rc={rc}):\n{(out or '')[-2000:]}",
                EXIT_PREFLIGHT,
            )
        self._refresh_rivshub()
        self.p.note(f"installed rivshub {pre.rivshub_version}")

    # -- 3. registration / check -------------------------------------------

    def run_check(self) -> Dict[str, Any]:
        self.step("Registration and release check")
        cp = self.r.run("rivshub update check --json", timeout=240)
        combined = (cp.stdout or "") + "\n" + (cp.stderr or "")
        # `check` drops version lists it cannot verify; keep the warnings so a
        # failed `update versions` can explain why (driver "bad downloads").
        self.check_text = combined
        try:
            data = extract_json(combined)
        except ValueError:
            raise SkillError(
                "`rivshub update check --json` returned no JSON:\n" + combined[-3000:]
            )
        if not isinstance(data, dict):
            raise SkillError(f"unexpected check output: {data!r}")
        self.check = data
        self.report["check"] = {
            "activated": data.get("activated"),
            "revoked": data.get("revoked"),
            "deviceId": (data.get("device") or {}).get("deviceId"),
            "channel": (data.get("device") or {}).get("channel"),
            "releaseId": (data.get("release") or {}).get("releaseId"),
            "checkedAt": data.get("checkedAt"),
        }
        online = data.get("onlineAccess") or {}
        if data.get("revoked"):
            raise SkillError("this machine's device registration is revoked", EXIT_PREFLIGHT)
        if data.get("activated") is not True:
            raise SkillError(
                "device could not be activated for online updates (no eligible accelerator?)",
                EXIT_PREFLIGHT,
            )
        if online.get("eligible") is False:
            raise SkillError(
                "onlineAccess.eligible=false: online updates are not available on this machine",
                EXIT_PREFLIGHT,
            )
        device = data.get("device") or {}
        self.info(f"device      : {device.get('deviceId')} channel={device.get('channel')} (auto-registered)")
        release = data.get("release") or {}
        self.info(f"release     : {release.get('releaseId')} {release.get('notes', '')}")
        self.load_state_catalogs()
        return data

    def load_state(self) -> Dict[str, Any]:
        """Read the raw rivshub state (used for progress and offline bundles)."""
        cp = self.r.run(
            "cat ~/.config/RivsHub/update/state.json 2>/dev/null || true", timeout=60
        )
        try:
            state = extract_json(cp.stdout)
        except ValueError:
            return {}
        return state if isinstance(state, dict) else {}

    def load_state_catalogs(self) -> None:
        """Read the richer catalog (image ids, requires, sizes) from rivshub state."""
        state = self.load_state()
        catalogs = state.get("catalogs") or {}
        parsed: Dict[str, Any] = {}
        raw: Dict[str, Any] = {}
        for name, entry in catalogs.items():
            if not isinstance(entry, dict):
                continue
            raw[name] = entry
            manifest = entry.get("manifest")
            if isinstance(manifest, str):
                try:
                    manifest = json.loads(manifest)
                except json.JSONDecodeError:
                    continue
            if isinstance(manifest, dict):
                parsed[name] = manifest
        self.catalogs = parsed
        self.raw_catalogs = raw

    # -- 4. plan ------------------------------------------------------------

    def _component_entry(self) -> Optional[Dict[str, Any]]:
        assert self.check
        for comp in self.check.get("components") or []:
            if comp.get("id") == self.args.component:
                return comp
        return None

    def _version_list(self) -> List[Dict[str, Any]]:
        comp = self._component_entry()
        if comp and comp.get("versions"):
            return comp["versions"]
        cp = self.r.run(
            f"rivshub update versions {shlex.quote(self.args.component)} --json", timeout=120
        )
        if cp.returncode != 0 or "no version list" in (cp.stdout + cp.stderr):
            lines = [
                line.strip() for line in (cp.stderr + "\n" + cp.stdout).splitlines()
                if line.strip()
            ]
            interesting = [
                line for line in lines
                if "version list" in line.lower() or "bad downloads" in line.lower()
            ]
            detail = interesting[0] if interesting else (lines[0] if lines else "")
            combined = (cp.stdout + "\n" + cp.stderr).lower()
            check_text = (getattr(self, "check_text", "") or "").lower()
            if "bad downloads" in combined or "bad downloads" in check_text:
                known = next(
                    (line.strip() for line in (getattr(self, "check_text", "") or "").splitlines()
                     if "bad downloads" in line.lower()),
                    "",
                )
                if known:
                    detail = known
                # The driver catalog was fixed server-side on 2026-12-10; this
                # error means the server regressed to the schema CLI 1.0.2
                # rejects (version-level `downloads` with format "run").
                raise SkillError(
                    f"{self.args.component} is published, but this rivshub CLI cannot "
                    f"parse its version list"
                    + (f": {detail}" if detail else "")
                    + "\nThe server's rivs-driver catalog has regressed to a schema "
                      "RivsHub CLI 1.0.2 rejects (version-level `downloads` with format "
                      "`run`); `update versions`, `update download`, `update apply` and "
                      "`update import` all fail on it. Do not retry. Install the driver "
                      "from its RivsDriver_<version>_deb_amd64.run package manually "
                      "(see references/rivshub-notes.md) and report the regression."
                )
            raise SkillError(
                f"{self.args.component} has no installable version list on this machine"
                + (f": {detail}" if detail else "")
                + "\n(the external channel may not publish this component; use rivs-sdk "
                  "or an offline bundle)"
            )
        try:
            data = extract_json(cp.stdout)
        except ValueError:
            raise SkillError("could not parse `rivshub update versions` output")
        if not isinstance(data, list):
            raise SkillError(f"unexpected versions output: {data!r}")
        return data

    def _catalog_meta(self, version: str) -> Dict[str, Any]:
        manifest = self.catalogs.get(self.args.component) or {}
        for entry in manifest.get("versions") or []:
            comp = entry.get("component") or {}
            if comp.get("version") == version:
                return comp
        return {}

    def build_plan(self) -> Plan:
        self.step("Resolving release")
        assert self.check
        comp = self._component_entry()
        if comp is None:
            raise SkillError(f"component {self.args.component} is unknown to this release")
        current = comp.get("current")
        versions = self._version_list()
        if not versions:
            raise SkillError("version catalog is empty")

        requested = self.args.version
        newer_blocked: List[Dict[str, Any]] = []
        if requested:
            exact = [v for v in versions if v.get("version") == requested]
            if not exact:
                base = [v for v in versions
                        if v.get("version", "").split("-")[0] == requested.split("-")[0]]
                if len(base) == 1:
                    exact = base
            if not exact:
                available = ", ".join(v.get("version", "?") for v in versions)
                raise SkillError(
                    f"version {requested} is not published for {self.args.component}; "
                    f"available: {available}"
                )
            chosen = exact[0]
        else:
            # Default to the newest published version this machine can actually
            # install (no blockers). The catalog's own "recommended" flag is
            # still not trusted (it can lag behind a newly published release),
            # but a blocked version is machine-specific: prefer the newest that
            # is installable, and fall back to the newest overall when every
            # release is blocked so the error can explain why.
            pool = [v for v in versions
                    if str(v.get("status") or "published") == "published"] or versions
            installable = [v for v in pool if not (v.get("blockers") or [])]
            if installable:
                pool = installable
            chosen = max(pool, key=lambda v: (
                version_key(v.get("version", "0")),
                str(v.get("publishedAt") or ""),
            ))
            newer_blocked = [v for v in versions
                             if compare_versions(v.get("version", "0"),
                                                 chosen.get("version", "0")) > 0
                             and (v.get("blockers") or [])]
        target = chosen["version"]
        meta = self._catalog_meta(target)

        relation = chosen.get("relation")
        local_present = relation == "installed"
        if relation == "installed":
            # rivshub means "these image layers are present locally but not
            # active". Applying still tags/activates it, so classify by version
            # direction instead of pretending it is already current.
            relation = ""
        if not relation:
            if not current:
                relation = "install"
            elif current == target:
                relation = "current"
            elif compare_versions(target, current) > 0:
                relation = "upgrade"
            else:
                relation = "downgrade"
        direction = compare_versions(target, current) if current else 1
        if current and direction < 0 and relation not in ("current", "downgrade"):
            relation = "downgrade"

        blockers = chosen.get("blockers") or []
        requires = meta.get("requires") or {}
        compat = meta.get("compat") or {}
        image = meta.get("image") or {}
        install = meta.get("install") or {}
        restart = install.get("restart") or comp.get("restart") or "none"

        size = image.get("size")
        if size is None:
            downloads = meta.get("downloads") or []
            if downloads:
                size = sum(int(d.get("size") or 0) for d in downloads)
            elif isinstance(meta.get("artifacts"), dict):
                # Driver catalogs nest the package under artifacts.any.
                size = sum(int(a.get("size") or 0)
                           for a in meta["artifacts"].values() if isinstance(a, dict))
        free = self.pre.docker_free if self.args.component == "rivs-sdk" else None

        warnings: List[str] = []
        if newer_blocked:
            why = []
            for v in newer_blocked:
                for b in v.get("blockers") or []:
                    why.append(b.get("message") if isinstance(b, dict) else str(b))
            warnings.append(
                "using the newest installable version; newer "
                + ", ".join(v.get("version", "?") for v in newer_blocked)
                + " cannot be installed here"
                + (": " + "; ".join(filter(None, why)) if why else "")
            )
        if blockers:
            raise SkillError(
                f"{target} cannot be installed on this machine: " + "; ".join(map(str, blockers))
            )
        arch = compat.get("arch")
        if arch and self.pre.arch not in arch:
            raise SkillError(
                f"{target} does not support architecture {self.pre.arch} (supported: {', '.join(arch)})"
            )
        current_map = {c.get("id"): c.get("current") for c in self.check.get("components") or []}
        local_driver = current_map.get("rivs-driver") or self.pre.packages.get("erml")
        for dep, constraint in requires.items():
            have = current_map.get(dep)
            if not have:
                raise SkillError(f"{target} requires {dep} {constraint}, but {dep} is not installed")
            if not satisfies(have, constraint):
                raise SkillError(f"{target} requires {dep} {constraint}; this machine has {have}")
        if size and free is not None and free < size * 1.1 and self.args.mode not in ("fetch", "import"):
            raise SkillError(
                f"insufficient space on docker root {self.pre.docker_root}: "
                f"need ~{human_bytes(int(size * 1.1))}, have {human_bytes(free)}"
            )
        if self.args.component == "rivs-driver" and restart in ("reboot", "system"):
            warnings.append("driver update requires a reboot; the component stays awaiting-restart until then")
        if relation == "downgrade" and not self.args.allow_downgrade:
            warnings.append(
                f"{target} is older than the installed {current}; apply will refuse "
                "without --allow-downgrade"
            )

        plan = Plan(
            component=self.args.component,
            current=current,
            target=target,
            relation=relation,
            size=size,
            restart=restart,
            requires=requires,
            blockers=blockers,
            notes=chosen.get("notes") or "",
            image=image,
            local_version_meta=meta,
            needs_downgrade_flag=(relation == "downgrade"),
            free_bytes=free,
            warnings=warnings,
        )
        self.plan = plan
        self._layers_done = set()
        self._layers_total = len(image.get("diffIds") or [])
        self.report["plan"] = {
            "component": plan.component,
            "current": plan.current,
            "target": plan.target,
            "relation": plan.relation,
            "size": plan.size,
            "sizeHuman": human_bytes(plan.size),
            "restart": plan.restart,
            "requires": plan.requires,
            "image": {
                "localName": plan.image.get("localName"),
                "imageId": plan.image.get("imageId"),
                "repository": plan.image.get("repository"),
            } if plan.image else {},
            "warnings": plan.warnings,
        }

        self.info(f"component   : {plan.component}")
        self.info(f"installed   : {plan.current or 'not installed'}")
        self.info(f"target      : {plan.target}  ({plan.relation})")
        if plan.relation == "current":
            self.info("download    : not needed (already present locally)")
        elif local_present:
            self.info("download    : not needed (image layers already present; "
                      "apply will activate it)")
        elif plan.size:
            self.info(f"download    : {human_bytes(plan.size)}")
        if plan.requires:
            self.info(f"requires    : " + ", ".join(f"{k} {v}" for k, v in plan.requires.items()))
        self.info(f"restart     : {plan.restart}")
        if self.args.component == "rivs-driver":
            if self.pre and self.pre.is_root:
                self.info("sudo        : not needed (user is root)")
            elif self.pre and self.pre.sudo_passwordless:
                self.info("sudo        : passwordless")
            else:
                self.info("sudo        : password required (prompted, or via "
                          "RIVSHUB_SUDO_PASSWORD)")
        if plan.image:
            self.info(f"image       : {plan.image.get('localName')}  {plan.image.get('imageId')}")
        for w in plan.warnings:
            self.warn(w)
        return plan

    def _consume_progress(self, line: str) -> None:
        """Turn rivshub's progress lines into phase/detail updates."""
        s = line.strip()
        if not s:
            return
        m = re.search(r"\bpulling (\S+) \(([\d.]+) GB\)", s)
        if m:
            self.p.update(f"downloading image {m.group(1)} ({m.group(2)} GB)", force=True)
            return
        m = re.match(r"^\S+:\s+(\S+):\s+(?:Pull complete|Download complete|Already exists)\s*$", s)
        if m:
            self._layers_done.add(m.group(1))
            total = self._layers_total or 0
            frac = (len(self._layers_done) / total) if total else None
            self.p.update(
                f"downloaded layers {len(self._layers_done)}/{total or '?'}", fraction=frac
            )
            return
        m = re.match(r"^\S+:\s+(\d+)%\s*$", s)
        if m:
            pct = int(m.group(1))
            self.p.update(f"downloading {pct}%", fraction=pct / 100.0)
            return
        if "loading image" in s:
            self.p.update("installing image into docker", force=True)
            return
        if s.startswith("extracting "):
            self.p.update("unpacking bundle", force=True)
            return
        if re.search(r": installing ", s):
            self.p.update("installing package", force=True)
            return
        if "updated to" in s:
            self.p.update(s, force=True)
            return
        if "verified" in s or "Imported " in s:
            self.p.update(s, force=True)

    # -- 5. apply -----------------------------------------------------------

    def _apply_command(self) -> str:
        assert self.plan
        parts = [
            "rivshub", "update", "apply",
            "--component", self.plan.component,
            "--version", self.plan.target,
            "--json",
        ]
        if self.args.allow_downgrade or self.plan.needs_downgrade_flag:
            parts.append("--allow-downgrade")
        if self.args.component == "rivs-driver" and self.args.stop_workloads:
            parts.append("--stop-workloads")
        return " ".join(shlex.quote(p) for p in parts)

    def apply(self) -> Dict[str, Any]:
        assert self.plan and self.pre
        if not self.args.yes:
            raise SkillError(
                "refusing to modify the machine without --yes (run --mode plan first, "
                "show it to the user, then apply)",
                EXIT_CONFIRM,
            )
        if self.plan.relation == "current" and not self.force_apply:
            self.info("target version is already installed; apply is a no-op")
            self.p.note("already installed; nothing to apply")
            self.report["apply"] = {"skipped": True, "reason": "already current"}
            return {"skipped": True}
        if self.plan.relation == "downgrade" and not self.args.allow_downgrade:
            raise SkillError("downgrade requires --allow-downgrade", EXIT_CONFIRM)
        if self.args.component == "rivs-driver" and not self.args.allow_reboot:
            raise SkillError(
                "driver updates need a reboot; re-run with --allow-reboot "
                "(nothing is rebooted automatically)",
                EXIT_CONFIRM,
            )

        self.step("Applying release")
        cmd = self._apply_command()
        self.info(f"command     : {cmd}")
        use_tty = (
            self.args.component == "rivs-driver"
            and not self.pre.is_root
            and not self.pre.sudo_passwordless
        )
        if use_tty and not self.args.sudo_password:
            # rivshub escalates itself to install the driver package; answer its
            # sudo prompt with a password from the operator or the environment.
            self.sudo_password(f"apply {self.plan.component} {self.plan.target}")
        if use_tty:
            rc, out = self.r.run_tty(cmd, self.args.sudo_password, self.args.timeout)
            self.report["apply"] = {"rc": rc, "outputTail": out[-4000:]}
            if rc != 0:
                raise SkillError(f"apply failed (rc={rc}):\n{out[-3000:]}")
            return {"rc": rc}

        inner = f"{cmd}; echo $? > {APPLY_RC}"
        script = f"""
set +e
rm -f {APPLY_LOG} {APPLY_ERR} {APPLY_RC} {APPLY_PID}
setsid nohup bash -c {shlex.quote(inner)} > {APPLY_LOG} 2> {APPLY_ERR} < /dev/null &
echo $! > {APPLY_PID}
echo STARTED
"""
        cp = self.r.run_script(script, timeout=60)
        if "STARTED" not in cp.stdout:
            raise SkillError("could not start the apply job:\n" + (cp.stderr or cp.stdout)[-2000:])
        return self._poll_apply()

    def _poll_apply(self) -> Dict[str, Any]:
        assert self.plan
        deadline = time.time() + self.args.timeout
        last_tick = 0.0
        start = time.time()
        err_offset = 0
        self.p.update("starting the apply job", force=True)
        while True:
            probe = f"""
if [ -f {APPLY_RC} ]; then echo "RC=$(cat {APPLY_RC})"; else echo "RC=RUNNING"; fi
echo "PID=$(cat {APPLY_PID} 2>/dev/null)"
echo "FREE=$(df -B1 --output=avail {shlex.quote(self.pre.docker_root or '/')} 2>/dev/null | tail -1)"
echo "TAIL_BEGIN"
if [ -f {APPLY_ERR} ]; then tail -c +{err_offset + 1} {APPLY_ERR}; fi
echo "TAIL_END"
"""
            cp = self.r.run_script(probe, timeout=30)
            text = cp.stdout
            rc = None
            pid = ""
            free = None
            chunk = ""
            if "TAIL_BEGIN" in text and "TAIL_END" in text:
                head, _, rest = text.partition("TAIL_BEGIN")
                chunk = rest.split("TAIL_END", 1)[0]
                if chunk.startswith("\n"):
                    chunk = chunk[1:]
                for line in head.splitlines():
                    if line.startswith("RC="):
                        val = line[3:].strip()
                        rc = None if val == "RUNNING" else int(val)
                    elif line.startswith("PID="):
                        pid = line[4:].strip()
                    elif line.startswith("FREE="):
                        try:
                            free = int(line[5:].strip())
                        except ValueError:
                            free = None
            err_offset += len(chunk.encode("utf-8"))
            for line in chunk.splitlines():
                self._consume_progress(line)

            elapsed = int(time.time() - start)
            if time.time() - last_tick > 30:
                self.p.update(
                    f"apply running (pid {pid}, free {human_bytes(free)})", force=True
                )
                last_tick = time.time()

            if rc is not None:
                self.p.finish_phase()
                log = self.r.run(f"cat {APPLY_LOG} 2>/dev/null || true", timeout=60).stdout
                err = self.r.run(f"tail -n 80 {APPLY_ERR} 2>/dev/null || true", timeout=60).stdout
                result: Dict[str, Any] = {"rc": rc, "stdout": log[-4000:], "stderrTail": err[-4000:]}
                self.report["apply"] = result
                if rc != 0:
                    raise SkillError(
                        f"apply failed (rc={rc}). Last output:\n{(err or log)[-3000:]}"
                    )
                try:
                    parsed = extract_json(log)
                    self.info(f"result      : {json.dumps(parsed, ensure_ascii=False)[:500]}")
                except ValueError:
                    pass
                return result
            if time.time() > deadline:
                raise DownloadTimeout(
                    f"apply is still running after {self.args.timeout}s on the target "
                    f"(pid {pid}); it keeps running detached. Progress: {APPLY_ERR}"
                )
            time.sleep(self.args.poll_interval)

    # -- 6. verify ----------------------------------------------------------

    def verify(self) -> Dict[str, Any]:
        self.step("Verification")
        status_cp = self.r.run("rivshub update status --json", timeout=120)
        try:
            status = extract_json(status_cp.stdout + "\n" + status_cp.stderr)
        except ValueError:
            raise SkillError("could not parse `rivshub update status --json`")
        comp = next((c for c in status.get("components") or []
                     if c.get("id") == self.args.component), None)
        if comp is None:
            raise SkillError(f"component {self.args.component} missing from status")
        current = comp.get("current")
        action = comp.get("action")
        target = self.plan.target if self.plan else self.args.version
        if not target:
            raise SkillError("no target version to verify")

        history: List[Dict[str, Any]] = []
        hist_cp = self.r.run("rivshub update history --json", timeout=60)
        try:
            parsed_hist = extract_json(hist_cp.stdout)
            if isinstance(parsed_hist, list):
                history = parsed_hist
        except ValueError:
            pass
        job = comp.get("job") or {}
        job_ok = job.get("state") == "done" and job.get("version") == target
        history_ok = any(
            h.get("component") == self.args.component
            and h.get("to") == target
            and h.get("result") == "success"
            for h in history
        )
        status_matches = current == target
        # An SDK "downgrade" installs the older image alongside the newest one, so
        # status.current keeps reporting the newest local image. The applied result is
        # recorded in job/history and, above all, in the docker image itself.
        installed_target = status_matches or job_ok or history_ok
        result: Dict[str, Any] = {
            "component": self.args.component,
            "current": current,
            "target": target,
            "action": action,
            "jobState": job.get("state"),
            "jobVersion": job.get("version"),
            "historySuccess": history_ok,
            "versionMatches": installed_target,
        }
        self.info(f"status      : current(newest local)={current} target={target} action={action}")
        if current and target and current != target:
            self.info(f"job/history : {job.get('state')}/{job.get('version')} "
                      f"historySuccess={history_ok}")

        if self.args.component == "rivs-sdk":
            result.update(self._verify_image(target))
            result["imageVerified"] = True
        else:
            result.update(self._verify_driver(current, action))
        self.report["verify"] = result

        if self.args.component == "rivs-sdk":
            if not installed_target and not result.get("imageVerified"):
                raise SkillError(
                    f"verification failed: {target} is neither reported installed nor "
                    f"present as an image (status current={current})"
                )
        elif not status_matches and action != "awaiting-restart":
            raise SkillError(
                f"verification failed: expected {target}, machine reports {current} ({action})"
            )
        return result

    def _image_meta(self, version: str) -> Dict[str, Any]:
        meta = self._catalog_meta(version)
        return meta.get("image") or {}

    def _verify_image(self, version: str) -> Dict[str, Any]:
        img = self._image_meta(version)
        local = img.get("localName") or (
            "all_in_one_x86_image_riversyncle_" + version.split("-")[0].replace(".", "_") + ":v1"
        )
        expected_id = img.get("imageId")
        inspect = self.r.run(
            f"docker image inspect {shlex.quote(local)} "
            "--format '{{.Id}}|{{json .RepoTags}}|{{.Size}}'", timeout=60
        )
        if inspect.returncode != 0:
            raise SkillError(
                f"docker image {local} is not present after apply:\n{inspect.stderr[-2000:]}"
            )
        image_id, tags, size = (inspect.stdout.strip().split("|", 2) + ["", "", ""])[:3]
        id_ok = (image_id == expected_id) if expected_id else True
        self.info(f"image       : {local} id={image_id[:19]}... tags={tags}")
        self.info(f"image id    : {'matches published catalog' if id_ok else 'MISMATCH'}")

        result: Dict[str, Any] = {
            "image": local,
            "imageId": image_id,
            "expectedImageId": expected_id,
            "imageIdMatches": id_ok,
            "repoTags": tags,
        }
        if not id_ok:
            raise SkillError(
                f"local image id {image_id} does not match published {expected_id}"
            )
        if not self.args.skip_smoke_test:
            smoke = self.r.run(
                "docker run --rm --entrypoint bash " + shlex.quote(local) +
                " -lc 'test -x /opt/rivs/bin/rivsexec && "
                "/opt/rivs/bin/rivsexec --help 2>&1 | grep -q \"Help Messages\" "
                "&& echo RIVS_SMOKE_OK'",
                timeout=180,
            )
            smoke_ok = "RIVS_SMOKE_OK" in smoke.stdout
            self.info(f"smoke       : {'OK (rivsexec present and responding)' if smoke_ok else 'FAILED'}")
            result["smokeTest"] = smoke_ok
            if not smoke_ok:
                raise SkillError(
                    "smoke test failed inside the image:\n"
                    + (smoke.stdout + smoke.stderr)[-2000:]
                )
        return result

    def _verify_driver(self, current: Optional[str], action: Optional[str]) -> Dict[str, Any]:
        result: Dict[str, Any] = {"awaitingReboot": action == "awaiting-restart"}
        ersmi = self.r.run("ersmi -q -d DRIVER 2>&1 | head -40", timeout=60)
        result["ersmi"] = ersmi.stdout.strip()[:1000]
        modinfo = self.r.run("modinfo enrigin 2>/dev/null | grep -E '^(version|filename):'", timeout=30)
        result["modinfo"] = modinfo.stdout.strip()[:500]
        devices = self.r.run("ls -1 /dev/ecu* 2>/dev/null | head -20", timeout=20)
        result["devices"] = devices.stdout.split()
        self.info(f"driver      : ersmi says {result['ersmi'].splitlines()[-1] if result['ersmi'] else 'n/a'}")
        if action == "awaiting-restart":
            self.warn("driver is installed but awaiting a reboot; reboot then run "
                      "`rivshub update apply --component rivs-driver --json` to finalize")
        if self.args.reboot and action == "awaiting-restart":
            result["rebooted"] = self._reboot_and_wait()
            if result["rebooted"]:
                self.info("finalizing driver update after reboot")
                fin = self.r.run(
                    "rivshub update apply --component rivs-driver --json", timeout=600
                )
                result["finalizeRc"] = fin.returncode
                result["finalizeOutput"] = (fin.stdout + fin.stderr)[-1000:]
                status2 = self.r.run("rivshub update status --json", timeout=120)
                try:
                    st2 = extract_json(status2.stdout + "\n" + status2.stderr)
                    comp2 = next((c for c in st2.get("components") or []
                                  if c.get("id") == "rivs-driver"), None)
                    if comp2:
                        result["currentAfterReboot"] = comp2.get("current")
                        result["awaitingReboot"] = comp2.get("action") == "awaiting-restart"
                except ValueError:
                    pass
        return result

    def _reboot_and_wait(self, timeout: int = 900) -> bool:
        assert self.pre
        boot_id = self.r.run("cat /proc/sys/kernel/random/boot_id 2>/dev/null", timeout=20).stdout.strip()
        if not (self.pre.is_root or self.pre.sudo_passwordless):
            self.sudo_password("reboot the target")
        self.warn("rebooting the target now")
        if self.pre.is_root:
            self.r.run_script(
                "nohup bash -c 'sleep 2; systemctl reboot' >/dev/null 2>&1 & echo ok",
                timeout=30,
            )
        else:
            # Interactive sudo over a pty; the ssh session ends when the host reboots.
            try:
                self.r.run_tty("sudo systemctl reboot", self.args.sudo_password, 60, echo=False)
            except Exception:
                pass
        deadline = time.time() + timeout
        while time.time() < deadline:
            time.sleep(10)
            cp = self.r.run("cat /proc/sys/kernel/random/boot_id 2>/dev/null", timeout=10)
            new_id = cp.stdout.strip()
            if cp.returncode == 0 and new_id and new_id != boot_id:
                time.sleep(15)
                self.info("target is back online after reboot")
                return True
        raise SkillError("target did not come back after reboot", EXIT_TIMEOUT)

    # -- offline staging ----------------------------------------------------

    def discover_minimal(self) -> Preflight:
        """OS/arch/userland only: no card, no rivshub, no docker, no network."""
        self.step("Environment discovery")
        script = r"""
set +e
echo "uname=$(uname -s 2>/dev/null)"
echo "arch=$(uname -m 2>/dev/null)"
if [ -r /etc/os-release ]; then . /etc/os-release; fi
echo "os_id=${ID:-}"
echo "os_version=${VERSION_ID:-}"
echo "os_name=${PRETTY_NAME:-}"
echo "is_root=$([ "$(id -u)" = 0 ] && echo 1 || echo 0)"
echo "sudo_path=$(command -v sudo 2>/dev/null)"
echo "has_dpkg_apt=$([ -n "$(command -v dpkg 2>/dev/null)" ] && [ -n "$(command -v apt-get 2>/dev/null)" ] && echo 1 || echo 0)"
"""
        cp = self.r.run_script(script, timeout=60)
        pre = Preflight()
        for line in cp.stdout.splitlines():
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key == "uname" and value and value != "Linux":
                raise SkillError(f"target is not Linux ({value})", EXIT_PREFLIGHT)
            if key in ("os_id", "os_version", "os_name", "arch"):
                setattr(pre, key, value)
            elif key == "is_root":
                pre.is_root = value == "1"
            elif key == "sudo_path":
                pre.sudo_path = value
            elif key == "has_dpkg_apt":
                pre.has_dpkg_apt = value == "1"
        self.pre = pre
        self.info(f"target      : {self.r.user}@{self.r.host}")
        self.info(f"os          : {pre.os_name or pre.os_id} {pre.os_version} ({pre.arch})")
        if not pre.os_supported:
            raise SkillError(
                f"unsupported OS '{pre.os_id} {pre.os_version}': the RivsHub CLI package "
                "needs a Debian-family userland (dpkg)",
                EXIT_PREFLIGHT,
            )
        if pre.arch not in ("x86_64", "aarch64"):
            raise SkillError(f"unsupported architecture {pre.arch}", EXIT_PREFLIGHT)
        return pre

    def _free_bytes(self, path: str) -> Optional[int]:
        cp = self.r.run(
            f"df -B1 --output=avail {shlex.quote(path)} 2>/dev/null | tail -1", timeout=30
        )
        try:
            return int(cp.stdout.strip())
        except ValueError:
            return None

    def _write_text(self, path: str, text: str) -> None:
        payload = base64.b64encode(text.encode("utf-8")).decode()
        cp = self.r.run_script(
            f"printf '%s' {shlex.quote(payload)} | base64 -d > {shlex.quote(path)}", timeout=60
        )
        if cp.returncode != 0:
            raise SkillError(f"could not write {path}: {(cp.stderr or cp.stdout)[-1000:]}")

    def _sha256(self, path: str) -> str:
        cp = self.r.run(f"sha256sum {shlex.quote(path)} 2>/dev/null | awk '{{print $1}}'", timeout=1800)
        return cp.stdout.strip()

    def _public_downloads(self) -> Dict[str, Any]:
        cp = self.r.run(f"curl -fsSL --retry 3 -m 60 {SERVER}/api/public/downloads", timeout=120)
        if cp.returncode != 0:
            raise SkillError(
                "cannot read the public download list; this machine must reach "
                f"{SERVER} (use --host local on a networked machine, or copy a bundle "
                f"downloaded elsewhere):\n{(cp.stderr or cp.stdout)[-1500:]}",
                EXIT_PREFLIGHT,
            )
        try:
            data = extract_json(cp.stdout)
        except ValueError:
            raise SkillError("the public download list did not return JSON")
        if not isinstance(data, dict):
            raise SkillError(f"unexpected public download list: {data!r}")
        return data

    def _download_public(self, outdir: str, copy_dir: Optional[str] = None) -> List[str]:
        """Fetch the public RivsHub CLI (and optionally desktop) .deb packages."""
        assert self.pre
        catalog = self._public_downloads()
        wanted = ["cli"] + (["desktop"] if self.args.with_desktop else [])
        packages = catalog.get("packages") or []
        selected: List[Dict[str, Any]] = []
        for name in wanted:
            matches = [
                p for p in packages
                if p.get("component") == name and p.get("format") == "deb"
                and p.get("arch") == self.pre.arch
            ]
            if not matches:
                self.warn(f"the public download list has no {name} .deb for {self.pre.arch}")
                continue
            selected.append(matches[0])
        if not selected:
            raise SkillError(
                f"the public download list has no .deb package for {self.pre.arch}; "
                "copy the RivsHub CLI package manually or install rivshub first",
                EXIT_PREFLIGHT,
            )
        self.r.run(f"mkdir -p {shlex.quote(outdir)}", timeout=30)
        if copy_dir:
            self.r.run(f"mkdir -p {shlex.quote(copy_dir)}", timeout=30)
        paths: List[str] = []
        for pkg in selected:
            filename = str(pkg.get("filename") or "")
            url = str(pkg.get("url") or "")
            size = int(pkg.get("size") or 0)
            sha = str(pkg.get("sha256") or "")
            if not filename or not url.startswith("/"):
                raise SkillError(f"malformed public package entry: {pkg!r}")
            dest = f"{outdir.rstrip('/')}/{filename}"
            have = self.r.run(f"test -f {shlex.quote(dest)} && sha256sum {shlex.quote(dest)} | awk '{{print $1}}'", timeout=120)
            if sha and have.stdout.strip() == sha:
                self.p.note(f"{filename} already downloaded and verified")
            else:
                self.p.update(f"downloading {filename} ({human_bytes(size)})", force=True)
                tmp = dest + ".part"
                cp = self.r.run(
                    "curl -fSL --retry 3 --connect-timeout 20 -o "
                    + shlex.quote(tmp) + " " + shlex.quote(SERVER + url),
                    timeout=1800,
                )
                if cp.returncode != 0:
                    self.r.run(f"rm -f {shlex.quote(tmp)}", timeout=30)
                    raise SkillError(
                        f"downloading {filename} failed:\n{(cp.stderr or cp.stdout)[-1500:]}"
                    )
                got = self._sha256(tmp)
                if sha and got != sha:
                    self.r.run(f"rm -f {shlex.quote(tmp)}", timeout=30)
                    raise SkillError(f"{filename} checksum mismatch: {got} != {sha}")
                self.r.run(f"mv {shlex.quote(tmp)} {shlex.quote(dest)}", timeout=30)
                self.p.note(f"{filename}: sha256 {got[:16]}... OK")
            if copy_dir:
                self.r.run(
                    f"cp {shlex.quote(dest)} {shlex.quote(copy_dir.rstrip('/') + '/' + filename)}",
                    timeout=60,
                )
            paths.append(dest)
        return paths

    def _digest_ref(self, image: Dict[str, Any]) -> str:
        device = (self.check or {}).get("device") or {}
        server = device.get("server") or SERVER
        host = urlparse(server).netloc or urlparse(SERVER).netloc
        return f"{host}/{image.get('repository')}@{image.get('digest')}"

    def _image_state(self, ref: str) -> Optional[Tuple[str, List[str]]]:
        fmt = "--format '{{.Id}}|{{json .RootFS.Layers}}'"
        cp = self.r.run(f"docker image inspect {shlex.quote(ref)} {fmt} 2>/dev/null", timeout=60)
        if cp.returncode != 0 or "|" not in cp.stdout:
            return None
        image_id, layers = cp.stdout.strip().split("|", 1)
        try:
            parsed = json.loads(layers)
        except json.JSONDecodeError:
            parsed = []
        return image_id.strip(), [str(x) for x in parsed]

    def _background(self, command: str, watch: str, total: Optional[int],
                    phase: str, timeout: int, runtime: str) -> int:
        """Run a long, quiet command detached and report growth of `watch`."""
        rcfile = f"{runtime}.rc"
        logfile = f"{runtime}.log"
        inner = "set -o pipefail; " + command + f"; echo $? > {shlex.quote(rcfile)}"
        script = f"""
set +e
rm -f {shlex.quote(rcfile)} {shlex.quote(logfile)}
setsid nohup bash -c {shlex.quote(inner)} > {shlex.quote(logfile)} 2>&1 < /dev/null &
echo STARTED
"""
        cp = self.r.run_script(script, timeout=60)
        if "STARTED" not in cp.stdout:
            raise SkillError("could not start a background step:\n" + (cp.stderr or cp.stdout)[-1500:])
        deadline = time.time() + timeout
        while True:
            time.sleep(10)
            rc_cp = self.r.run(f"cat {shlex.quote(rcfile)} 2>/dev/null", timeout=30)
            size_cp = self.r.run(
                f"du -sb {shlex.quote(watch)} 2>/dev/null | cut -f1", timeout=60
            )
            try:
                produced = int(size_cp.stdout.strip() or 0)
            except ValueError:
                produced = 0
            frac = (min(1.0, produced / total) if total else None)
            detail = f"{phase}: starting" if produced <= 0 else f"{phase}: {human_bytes(produced)}"
            if produced > 0 and total:
                detail += f" / {human_bytes(total)}"
            self.p.update(detail, fraction=frac, force=(not total))
            rc_text = rc_cp.stdout.strip()
            if rc_text:
                rc = int(rc_text) if re.fullmatch(r"-?\d+", rc_text) else 1
                if rc != 0:
                    log = self.r.run(f"tail -n 40 {shlex.quote(logfile)} 2>/dev/null", timeout=30)
                    raise SkillError(
                        f"{phase} failed (rc={rc}):\n{(log.stdout or '')[-2500:]}"
                    )
                return rc
            if time.time() > deadline:
                raise DownloadTimeout(f"{phase} is still running after {timeout}s")

    def fetch_bundle(self) -> Dict[str, Any]:
        assert self.plan and self.pre
        plan = self.plan
        pre = self.pre
        comp = plan.component
        version = plan.target
        args = self.args
        image = plan.image or {}
        kind = (plan.local_version_meta.get("install") or {}).get("kind") or ("image" if image else "")
        if kind not in ("image", "deb", "run"):
            raise SkillError(f"{comp} has an unsupported install kind: {kind!r}")
        if kind != "image" and not (plan.local_version_meta.get("artifacts")):
            raise SkillError(
                f"{version} has no downloadable artifacts in the catalog this machine sees"
            )

        self.step("Downloading release")
        if kind == "image":
            local_name = image.get("localName")
            image_id = image.get("imageId")
            expected_layers = image.get("diffIds") or []
            if not local_name or not image_id:
                raise SkillError(f"{version} has no image metadata in the signed catalog")
            self._layers_done = set()
            self._layers_total = len(expected_layers)
            state = self._image_state(local_name)
            if state and state[0] == image_id:
                self.p.note(f"{local_name} is already present; no pull needed")
            else:
                digest_ref = self._digest_ref(image)
                pulled = self._image_state(digest_ref)
                if pulled and pulled[0] == image_id:
                    self.p.update(f"tagging the pulled image as {local_name}", force=True)
                    self.r.run(
                        f"docker tag {shlex.quote(digest_ref)} {shlex.quote(local_name)}", timeout=120
                    )
                else:
                    parts = ["rivshub", "update", "download", "--component", comp, "--version", version]
                    if plan.relation == "downgrade" or args.allow_downgrade:
                        parts.append("--allow-downgrade")
                    cmd = " ".join(shlex.quote(p) for p in parts)
                    self.p.update(
                        f"downloading image {image.get('localName')} "
                        f"({human_bytes(image.get('size'))})", force=True
                    )
                    rc = self.r.stream(cmd, self._consume_progress,
                                       timeout=args.download_timeout,
                                       on_tick=lambda: self.p.update(force=True))
                    if rc != 0:
                        raise SkillError(f"`{cmd}` failed (rc={rc})")
                    state = self._image_state(digest_ref)
                    source = digest_ref
                    if not (state and state[0] == image_id):
                        state = self._image_state(image_id)
                        source = image_id
                    if not (state and state[0] == image_id):
                        raise SkillError(
                            f"the download finished but {local_name} ({image_id}) is not present"
                        )
                    self.p.update(f"tagging the image as {local_name}", force=True)
                    self.r.run(
                        f"docker tag {shlex.quote(source)} {shlex.quote(local_name)}", timeout=120
                    )
                state = self._image_state(local_name)
            if not state or state[0] != image_id:
                raise SkillError(f"image {local_name} does not match the signed image id {image_id}")
            if expected_layers and state[1] != expected_layers:
                raise SkillError(
                    f"image layers do not match the signed catalog "
                    f"({len(state[1])} local vs {len(expected_layers)} signed)"
                )
            self.p.note(f"image ready: {local_name} ({image_id[:19]}...)")
        else:
            artifact = (plan.local_version_meta.get("artifacts") or {}).get("external") \
                or (plan.local_version_meta.get("artifacts") or {}).get("any")
            if not artifact:
                raise SkillError(f"{version} has no external artifact in the catalog")
            parts = ["rivshub", "update", "download", "--component", comp, "--version", version]
            if plan.relation == "downgrade" or args.allow_downgrade:
                parts.append("--allow-downgrade")
            cmd = " ".join(shlex.quote(p) for p in parts)
            self.p.update(f"downloading {artifact.get('path')} ({human_bytes(artifact.get('size'))})",
                          force=True)
            rc = self.r.stream(cmd, self._consume_progress,
                               timeout=args.download_timeout,
                               on_tick=lambda: self.p.update(force=True))
            if rc != 0:
                raise SkillError(f"`{cmd}` failed (rc={rc})")
            self.p.note(f"artifact ready: {artifact.get('path')}")

        # ---- pack ---------------------------------------------------------
        self.step("Packing offline bundle")
        outdir = args.output or "rivshub-offline"
        self.r.run(f"mkdir -p {shlex.quote(outdir)}", timeout=60)
        base = f"rivshub-update-{comp}-{version}-{pre.arch}"
        # Image layers are already compressed (gzip); re-compressing 30 GB gains
        # almost nothing and costs ~25 minutes, so image bundles stay plain tar.
        compress = kind != "image" or bool(getattr(args, "compress", False))
        bundle_name = f"{base}.tar.gz" if compress else f"{base}.tar"
        final = f"{outdir.rstrip('/')}/{bundle_name}"
        exists = self.r.run(f"test -e {shlex.quote(final)} && echo yes", timeout=30)
        if exists.stdout.strip():
            if not args.force:
                raise SkillError(f"{final} already exists (use --force to replace it)")
            self.r.run(f"rm -f {shlex.quote(final)} {shlex.quote(final)}.sha256", timeout=30)
        size = plan.size or 0
        free = self._free_bytes(outdir)
        if free is not None and size and free < size * 2.2:
            raise SkillError(
                f"not enough space in {outdir} to save and pack the image: "
                f"need ~{human_bytes(int(size * 2.2))}, have {human_bytes(free)}"
            )
        tmp_cp = self.r.run("mktemp -d /tmp/rivshub-offline.XXXXXX", timeout=30)
        tmp = tmp_cp.stdout.strip()
        if not tmp:
            raise SkillError("could not create a staging directory on the target")
        top = f"{tmp}/{base}"
        self.r.run(f"mkdir -p {shlex.quote(top)}", timeout=30)
        try:
            if kind == "image":
                images_dir = f"{top}/images/{comp}"
                self.r.run(f"mkdir -p {shlex.quote(images_dir)}", timeout=30)
                self.p.update("saving the docker image", force=True)
                rc = self._background(
                    f"docker save {shlex.quote(image['localName'])} | tar -x -C {shlex.quote(images_dir)}",
                    images_dir, image.get("size"), "saving image",
                    args.download_timeout, f"{tmp}/save.progress",
                )
                if rc != 0:
                    raise SkillError("docker save failed")
                bundle: Dict[str, Any] = {
                    "format": 1, "kind": "catalog", "releaseId": "catalog",
                    "component": comp, "components": [comp], "version": version,
                    "images": {comp: f"images/{comp}"},
                }
            else:
                artifact = (plan.local_version_meta.get("artifacts") or {}).get("external") \
                    or (plan.local_version_meta.get("artifacts") or {}).get("any")
                rel = str(artifact.get("path"))
                dest = f"{top}/files/{rel}"
                self.r.run(f"mkdir -p {shlex.quote(dest.rsplit('/', 1)[0])}", timeout=30)
                cache = f"$HOME/.config/RivsHub/update/cache/{artifact.get('sha256')}.{kind}"
                self.p.update(f"copying {rel} into the bundle", force=True)
                cp = self.r.run(
                    f"cp {cache} {shlex.quote(dest)} && sha256sum {shlex.quote(dest)} | awk '{{print $1}}'",
                    timeout=600,
                )
                if cp.returncode != 0:
                    raise SkillError(
                        f"could not copy {rel} from the rivshub cache:\n"
                        f"{(cp.stderr or cp.stdout)[-1500:]}"
                    )
                if artifact.get("sha256") and cp.stdout.strip() != artifact.get("sha256"):
                    raise SkillError(f"{rel} does not match the signed sha256")
                bundle = {
                    "format": 1, "kind": "catalog", "releaseId": "catalog",
                    "component": comp, "components": [comp], "version": version,
                }

            raw_catalog = self.raw_catalogs.get(comp)
            if not raw_catalog:
                raise SkillError(
                    "the signed catalog for this component is missing from the rivshub "
                    "state; run `rivshub update check` first"
                )
            self._write_text(f"{top}/catalog.json",
                             json.dumps(raw_catalog, ensure_ascii=False, indent=2))
            self._write_text(f"{top}/bundle.json",
                             json.dumps(bundle, ensure_ascii=False, indent=2))

            cli_paths: List[str] = []
            if not args.no_cli_deb:
                self.p.update("downloading the RivsHub CLI installer", force=True)
                try:
                    cli_paths = self._download_public(outdir, copy_dir=f"{top}/installer")
                except SkillError as exc:
                    self.warn(f"continuing without the CLI installer: {exc}")

            readme_lines = [
                "RivsHub offline bundle",
                f"component : {comp}",
                f"version   : {version}",
                f"arch      : {pre.arch}",
                f"built     : {time.strftime('%Y-%m-%d %H:%M:%S%z')}",
                "",
                "Install on an offline machine (no network needed):",
            ]
            if kind == "image":
                readme_lines += [
                    f"  image     : {image.get('localName')} ({human_bytes(image.get('size'))})",
                    f"  image id  : {image.get('imageId')}",
                    "",
                    "  sudo dpkg -i RivsHub-CLI_*.deb        # skip if rivshub is installed",
                    f"  rivshub update import {bundle_name}",
                    f"  rivshub update apply --component {comp} --version {version} --allow-downgrade",
                    f"  docker image inspect {image.get('localName')} --format '{{{{.Id}}}}'",
                ]
            else:
                readme_lines += [
                    "  sudo dpkg -i RivsHub-CLI_*.deb        # skip if rivshub is installed",
                    f"  rivshub update import {bundle_name}",
                    f"  rivshub update apply --component {comp} --version {version}",
                ]
            readme_lines += [
                "",
                "Or use the rivshub-release skill:",
                f"  rivshub_release.py --host <ip> --mode import --bundle {bundle_name} --yes",
            ]
            self._write_text(f"{top}/README.txt", "\n".join(readme_lines) + "\n")
            self._write_text(f"{outdir.rstrip('/')}/README.txt", "\n".join(readme_lines) + "\n")

            tmp_tar = f"{tmp}/{bundle_name}"
            if compress:
                self.p.update("compressing the bundle", force=True)
                self._background(
                    f"tar -czf {shlex.quote(tmp_tar)} -C {shlex.quote(tmp)} {shlex.quote(base)}",
                    tmp_tar, None, "compressing bundle", args.download_timeout,
                    f"{tmp}/tar.progress",
                )
            else:
                total_cp = self.r.run(
                    f"du -sb {shlex.quote(top)} | awk '{{print $1}}'", timeout=300
                )
                total_text = total_cp.stdout.strip()
                total_bytes = int(total_text) if total_text.isdigit() else None
                self.p.update("packing the bundle (layers are already compressed)",
                              force=True)
                self._background(
                    f"tar -cf {shlex.quote(tmp_tar)} -C {shlex.quote(tmp)} {shlex.quote(base)}",
                    tmp_tar, total_bytes, "packing bundle", args.download_timeout,
                    f"{tmp}/tar.progress",
                )
            self.r.run(f"mv {shlex.quote(tmp_tar)} {shlex.quote(final)}", timeout=600)
        finally:
            self.r.run(f"rm -rf {shlex.quote(tmp)}", timeout=300)

        self.p.update("computing the bundle checksum", force=True)
        sha = self._sha256(final)
        self._write_text(f"{final}.sha256", f"{sha}  {bundle_name}\n")
        total_size = self.r.run(f"stat -c %s {shlex.quote(final)}", timeout=30).stdout.strip()
        result = {
            "component": comp,
            "version": version,
            "bundle": final,
            "sha256": sha,
            "bytes": int(total_size) if total_size.isdigit() else None,
            "cliPackages": cli_paths,
            "output": outdir,
        }
        self.report["fetch"] = result
        self.p.note(f"bundle ready: {final}")
        self.p.note(f"sha256      : {sha}")
        self.p.note(f"copy the {bundle_name} to the offline machine, then run --mode import")
        return result

    def build_installer_packages(self) -> Dict[str, Any]:
        assert self.pre
        self.step("Resolving public packages")
        paths = self._download_public(self.args.output or "rivshub-offline")
        result = {"packages": paths, "arch": self.pre.arch}
        self.report["installer"] = result
        self.p.note("download complete")
        return result

    # -- offline import -----------------------------------------------------

    def _read_bundle_json(self, bundle: str) -> Dict[str, Any]:
        cp = self.r.run(
            f"tar -xOf {shlex.quote(bundle)} --wildcards '*/bundle.json' 2>/dev/null",
            timeout=180,
        )
        try:
            data = extract_json(cp.stdout)
        except ValueError:
            raise SkillError(
                f"{bundle} is not a RivsHub offline bundle (no readable bundle.json)"
            )
        if not isinstance(data, dict) or data.get("format") != 1:
            raise SkillError(f"unsupported bundle format in {bundle}")
        return data

    def _find_cli_deb(self, bundle: str, target_dir: str) -> str:
        args = self.args
        if args.cli_deb:
            cp = self.r.run(f"test -f {shlex.quote(args.cli_deb)} && echo yes", timeout=30)
            if cp.stdout.strip() != "yes":
                raise SkillError(f"--cli-deb {args.cli_deb} does not exist on the target")
            return args.cli_deb
        parent = bundle.rsplit("/", 1)[0] or "."
        cp = self.r.run(
            f"ls -1 {shlex.quote(parent)}/RivsHub-CLI_*.deb 2>/dev/null | head -1", timeout=30
        )
        if cp.stdout.strip():
            return cp.stdout.strip().splitlines()[0]
        extract = f"{target_dir.rstrip('/')}/rivshub-cli-extract"
        self.r.run(
            f"rm -rf {shlex.quote(extract)} && mkdir -p {shlex.quote(extract)} && "
            f"tar -xf {shlex.quote(bundle)} -C {shlex.quote(extract)} "
            "--wildcards 'rivshub-update-*/installer/*.deb' 2>/dev/null || true",
            timeout=300,
        )
        cp = self.r.run(
            f"find {shlex.quote(extract)} -name 'RivsHub-CLI_*.deb' 2>/dev/null | head -1",
            timeout=60,
        )
        return cp.stdout.strip().splitlines()[0] if cp.stdout.strip() else ""

    def import_bundle(self) -> Dict[str, Any]:
        assert self.pre
        args = self.args
        if bool(args.bundle) == bool(args.bundle_on_target):
            raise SkillError(
                "--mode import needs exactly one of --bundle (a file on this machine) "
                "or --bundle-on-target (a path already on the target)",
                EXIT_USAGE,
            )
        target_dir = args.target_dir or "/tmp"
        self.r.run(f"mkdir -p {shlex.quote(target_dir)}", timeout=30)
        uploaded = False
        sibling_deb = ""

        if args.bundle:
            self.step("Uploading offline bundle")
            local = os.path.abspath(args.bundle)
            if not os.path.isfile(local):
                raise SkillError(f"bundle not found: {local}")
            size = os.path.getsize(local)
            free = self._free_bytes(target_dir)
            if free is not None and size and free < size * 1.2:
                raise SkillError(
                    f"not enough space in {target_dir} on the target: need "
                    f"~{human_bytes(int(size * 1.2))}, have {human_bytes(free)}"
                )
            bundle = f"{target_dir.rstrip('/')}/{os.path.basename(local)}"
            same = self.r.run(
                f"test -f {shlex.quote(bundle)} && stat -c %s {shlex.quote(bundle)}", timeout=30
            )
            if same.stdout.strip() == str(size):
                self.p.note(f"{bundle} is already on the target with the same size; skipping upload")
            else:
                self.p.update(f"uploading {os.path.basename(local)} ({human_bytes(size)})",
                              force=True)
                self.r.upload(local, bundle, self.p)
                uploaded = True
            if not args.no_install:
                local_dir = os.path.dirname(local)
                try:
                    names = sorted(
                        n for n in os.listdir(local_dir)
                        if n.startswith("RivsHub-CLI_") and n.endswith(".deb")
                    )
                except OSError:
                    names = []
                if names:
                    sibling = os.path.join(local_dir, names[0])
                    sibling_deb = f"{target_dir.rstrip('/')}/{names[0]}"
                    if os.path.getsize(sibling) != int(
                        self.r.run(f"stat -c %s {shlex.quote(sibling_deb)} 2>/dev/null", timeout=30).stdout.strip() or 0
                    ):
                        self.p.update(f"uploading {names[0]}", force=True)
                        self.r.upload(sibling, sibling_deb)
        else:
            self.step("Using the bundle already on the target")
            bundle = args.bundle_on_target
            if not bundle:
                raise SkillError("--bundle-on-target needs a path")
            cp = self.r.run(f"test -f {shlex.quote(bundle)} && stat -c %s {shlex.quote(bundle)}",
                            timeout=30)
            if cp.returncode != 0:
                raise SkillError(f"bundle not found on the target: {bundle}")
            self.p.note(f"{bundle} ({human_bytes(int(cp.stdout.strip() or 0))})")

        info = self._read_bundle_json(bundle)
        comps = [str(c) for c in (info.get("components") or [])]
        if args.component not in comps:
            raise SkillError(
                f"the bundle contains {', '.join(comps) or 'no components'}, not {args.component}"
            )
        bundle_version = str(info.get("version") or "")
        if args.version and args.version != bundle_version:
            raise SkillError(
                f"the bundle carries {args.component} {bundle_version}, not {args.version}"
            )
        if bundle_version:
            args.version = bundle_version
        self.report["bundle"] = {
            "path": bundle, "component": args.component, "version": bundle_version,
        }

        self.step("Preparing the rivshub CLI")
        if self.pre.rivshub_path:
            self.p.note(f"rivshub {self.pre.rivshub_version} already installed")
        else:
            if args.no_install:
                raise SkillError("rivshub is not installed and --no-install was given",
                                 EXIT_PREFLIGHT)
            deb = sibling_deb or self._find_cli_deb(bundle, target_dir)
            if not deb:
                raise SkillError(
                    "rivshub is not installed and no RivsHub-CLI_*.deb was found next to "
                    "the bundle or inside it; pass --cli-deb <path on target>"
                )
            self.p.update(f"installing {deb.rsplit('/', 1)[-1]}", force=True)
            pkg_arch = self.r.run(
                f"dpkg-deb -f {shlex.quote(deb)} Architecture 2>/dev/null", timeout=60
            ).stdout.strip()
            sys_arch = self.r.run("dpkg --print-architecture 2>/dev/null", timeout=30).stdout.strip()
            if pkg_arch and sys_arch and pkg_arch != sys_arch:
                raise SkillError(
                    f"the bundled CLI package is {pkg_arch} but the target is {sys_arch}; "
                    "fetch again for this architecture"
                )
            self.install_cli_deb(deb)

        self.step("Importing offline bundle")
        self.p.update("verifying and loading the bundle (this can take a while)", force=True)
        sink: List[str] = []

        def feed(line: str) -> None:
            sink.append(line)
            self._consume_progress(line)

        rc = self.r.stream(
            "rivshub update import " + shlex.quote(bundle),
            feed, timeout=args.download_timeout,
            on_tick=lambda: self.p.update(force=True),
        )
        if rc != 0:
            tail = "\n".join(sink[-30:])
            if "bad downloads" in tail.lower():
                raise SkillError(
                    "`rivshub update import` rejected the bundle: the server's "
                    "rivs-driver version list regressed to a schema this CLI (1.0.2) "
                    "cannot parse (`invalid version list: rivs-driver: bad downloads`). "
                    "Install the driver from its RivsDriver_<version>_deb_amd64.run "
                    "package manually instead and report the server regression.\n"
                    + tail[-2000:]
                )
            raise SkillError(
                f"`rivshub update import` failed (rc={rc}); the bundle is kept at {bundle}\n"
                + tail[-3000:]
            )
        self.p.note("bundle imported and staged")

        self.load_state_catalogs()
        status_cp = self.r.run("rivshub update status --json", timeout=180)
        try:
            self.check = extract_json(status_cp.stdout + "\n" + status_cp.stderr)
        except ValueError:
            raise SkillError("could not read `rivshub update status --json` after import")
        if not isinstance(self.check, dict):
            raise SkillError("unexpected status output after import")
        self.force_apply = True

        if uploaded and not args.keep_bundle:
            self.r.run(f"rm -f {shlex.quote(bundle)}", timeout=300)
            self.p.note("removed the uploaded bundle (use --keep-bundle to keep it)")
        result = {"bundle": bundle, "version": bundle_version, "imported": True}
        self.report["import"] = result
        return result

    # -- orchestration ------------------------------------------------------

    def run(self, mode: str) -> int:
        verify_result: Dict[str, Any] = {}
        try:
            if mode == "installer":
                self.p = Progress(2)
                self.discover_minimal()
                self.build_installer_packages()
                self.report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                self.report["ok"] = True
                self.info("")
                self.info(
                    f"RESULT: PACKAGES READY — copy the .deb files from "
                    f"{self.args.output or 'rivshub-offline'} to the offline machine, "
                    "install with `sudo dpkg -i RivsHub-CLI_*.deb`, then import an "
                    "offline bundle"
                )
                return EXIT_OK
            if mode == "fetch":
                self.p = Progress(6)
                self.discover()
                self.ensure_rivshub()
                self.run_check()
                self.build_plan()
                result = self.fetch_bundle()
                self.report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                self.report["ok"] = True
                self.info("")
                self.info(f"RESULT: BUNDLE READY — {result['bundle']}")
                self.info(f"        sha256 {result['sha256']}")
                self.info(f"        next: copy {os.path.basename(result['bundle'])} to the "
                          "offline machine and run --mode import --bundle <file> --yes")
                return EXIT_OK
            if mode == "import":
                self.p = Progress(7 if self.args.yes else 5)
                self.discover(need_network=False, require_accel=False)
                self.import_bundle()
                self.build_plan()
                if self.args.yes:
                    self.apply()
                    verify_result = self.verify()
                self.report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                if verify_result.get("awaitingReboot"):
                    self.report["ok"] = False
                    self.report["rebootRequired"] = True
                    self.info("")
                    self.info(
                        f"RESULT: REBOOT REQUIRED — {self.plan.component} {self.plan.target} is "
                        "installed but needs a reboot; re-run --mode verify after rebooting"
                    )
                    return EXIT_REBOOT_REQUIRED
                self.report["ok"] = True
                self.info("")
                if self.args.yes:
                    self.info(
                        f"RESULT: OK — offline {self.plan.component} {self.plan.target} "
                        "imported, applied and verified"
                    )
                else:
                    self.info(
                        f"RESULT: IMPORTED — {self.plan.component} {self.plan.target} is staged; "
                        "re-run with --yes to apply it (add --allow-downgrade if this is older "
                        "than the installed version)"
                    )
                return EXIT_OK

            extra = (1 if mode in ("apply", "all") else 0) + (1 if mode in ("verify", "all") else 0)
            self.p = Progress(4 + extra)
            self.discover()
            self.ensure_rivshub()
            self.run_check()
            self.build_plan()
            if mode in ("apply", "all"):
                self.apply()
            if mode in ("verify", "all"):
                verify_result = self.verify()
            self.report["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
            if verify_result.get("awaitingReboot"):
                self.report["ok"] = False
                self.report["rebootRequired"] = True
                self.info("")
                self.info(
                    f"RESULT: REBOOT REQUIRED — {self.plan.component} {self.plan.target} is "
                    "installed but needs a reboot; re-run --mode verify after rebooting"
                )
                return EXIT_REBOOT_REQUIRED
            self.report["ok"] = True
            self.info("")
            if mode == "verify":
                self.info(
                    f"RESULT: OK — {self.plan.component} {self.plan.target} verified "
                    f"(newest local image/version: {self.plan.current})"
                )
            elif mode == "plan":
                self.info(
                    f"RESULT: PLAN OK — {self.plan.component} {self.plan.current} -> "
                    f"{self.plan.target} ({self.plan.relation})"
                )
            else:
                self.info(
                    f"RESULT: OK — {self.plan.component} {self.plan.current} -> "
                    f"{self.plan.target}"
                )
            return EXIT_OK
        except SkillError as exc:
            self.report["ok"] = False
            self.report["error"] = str(exc)
            print(f"ERROR: {exc}", file=sys.stderr)
            return exc.code
        finally:
            if self.args.json_out:
                with open(self.args.json_out, "w", encoding="utf-8") as fh:
                    json.dump(self.report, fh, ensure_ascii=False, indent=2)
                print(f"report written to {self.args.json_out}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Upgrade/downgrade an Enrigin machine via RivsHub, or stage an "
                    "offline bundle on a networked machine and import it on an offline one.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
               "  %(prog)s --host 192.0.2.10 --user ubuntu --component rivs-sdk "
               "--version 1.0.5.2-v1 --mode plan\n"
               "  %(prog)s --host local --component rivs-sdk --version 1.0.5.2-v1 "
               "--mode fetch --output ./offline\n"
               "  %(prog)s --host 192.0.2.20 --mode import --bundle ./offline/"
               "rivshub-update-rivs-sdk-1.0.5.2-v1-x86_64.tar --yes\n",
    )
    p.add_argument("--host", required=True,
                   help="target IP/hostname, or 'local' to operate on this machine")
    p.add_argument("--user", default=os.environ.get("USER", "root"), help="SSH user")
    p.add_argument("--port", type=int, default=22)
    p.add_argument("--identity", help="SSH private key")
    p.add_argument("--password", help="SSH password (prefer RIVSHUB_SSH_PASSWORD)")
    p.add_argument("--sudo-password", help="sudo password (prefer RIVSHUB_SUDO_PASSWORD)")
    p.add_argument("--component", default="rivs-sdk", choices=["rivs-sdk", "rivs-driver"])
    p.add_argument("--version",
                   help="target release version, e.g. 1.0.6.0-v1 (default: the newest "
                        "published version; with --mode import: must match the bundle)")
    p.add_argument("--mode", default="plan",
                   choices=["plan", "apply", "verify", "all", "fetch", "import", "installer"],
                   help="plan/apply/verify/all = online; fetch = build an offline bundle; "
                        "import = load a bundle on the target; installer = download only "
                        "the public CLI/desktop packages")
    p.add_argument("--allow-downgrade", action="store_true", help="permit installing an older version")
    p.add_argument("--allow-reboot", action="store_true", help="acknowledge that a driver update needs a reboot")
    p.add_argument("--reboot", action="store_true", help="actually reboot the target and wait for it")
    p.add_argument("--stop-workloads", action="store_true", help="let rivshub stop ModelHub instances for a driver update")
    p.add_argument("--yes", action="store_true", help="confirm the modifying action")
    p.add_argument("--no-install", action="store_true", help="never install the rivshub CLI")
    p.add_argument("--skip-smoke-test", action="store_true")
    p.add_argument("--timeout", type=int, default=7200, help="apply timeout in seconds (default 2h)")
    p.add_argument("--poll-interval", type=int, default=10)
    p.add_argument("--json-out", help="write a machine-readable report to this path")
    p.add_argument("--output", default="rivshub-offline",
                   help="fetch/installer output directory (on the machine given by --host)")
    p.add_argument("--bundle", help="--mode import: offline bundle on this machine (uploaded)")
    p.add_argument("--bundle-on-target", help="--mode import: bundle path already on the target")
    p.add_argument("--target-dir", default="/tmp", help="--mode import: upload destination on the target")
    p.add_argument("--cli-deb", help="--mode import: RivsHub CLI .deb path already on the target")
    p.add_argument("--no-cli-deb", action="store_true", help="do not download the CLI .deb for the bundle")
    p.add_argument("--with-desktop", action="store_true", help="also download the RivsHub desktop .deb")
    p.add_argument("--keep-bundle", action="store_true", help="keep the uploaded bundle after import")
    p.add_argument("--force", action="store_true", help="overwrite an existing bundle in --output")
    p.add_argument("--compress", action="store_true",
                   help="gzip the bundle even for images (slow; layers are already compressed)")
    p.add_argument("--download-timeout", type=int, default=21600,
                   help="download/import/upload timeout in seconds (default 6h)")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    password = args.password or os.environ.get("RIVSHUB_SSH_PASSWORD")
    sudo_password = args.sudo_password or os.environ.get("RIVSHUB_SUDO_PASSWORD")
    args.sudo_password = sudo_password
    try:
        if args.host.strip().lower() == "local":
            remote = LocalRemote(args.user)
        else:
            remote = Remote(args.host, args.user, args.port, password, args.identity)
    except SkillError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return exc.code
    runner = RivsHubRelease(remote, args)
    return runner.run(args.mode)


if __name__ == "__main__":
    sys.exit(main())
