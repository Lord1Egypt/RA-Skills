"""Starts one tool, watches it, and saves everything it prints.

A tool never gets a shell, an input or a secret from the environment. When it takes too long, or when the engineer stops
the run, it ends together with every process that it started.
"""

from __future__ import annotations

import contextlib
import os
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from types import FrameType
from typing import IO

from kudo.folders import make_private
from kudo.logs import KEPT, EventLog

MOST_LINES = 100_000  # of one stream in File B. The original file holds all of them
START_OF_LINE = KEPT  # bytes of one line that are kept for File B
PASSED_ON = ("PATH", "HOME")  # the only variables that a tool gets from the environment of kudo


@dataclass(frozen=True)
class Command:
    tool: str
    attempt_id: str
    argv: list[str]
    folder: Path  # for the output files
    timeout: float  # seconds. There is no default on purpose: every step needs its own limit
    name: str = ""  # of the output files, without a value the name of the tool
    target_id: str = ""
    check_id: str = ""
    env: dict[str, str] = field(default_factory=dict)
    cwd: Path | None = None
    log_stdout: bool = True  # False if the output is a report, not a log


@dataclass(frozen=True)
class Result:
    outcome: str  # finished, time limit, stopped, not started or could not be stopped
    exit_code: int | None
    started: datetime
    ended: datetime
    stdout: Path
    stderr: Path

    @property
    def seconds(self) -> float:
        return round((self.ended - self.started).total_seconds(), 3)


class Stop:
    """Set when the engineer presses Ctrl+C or the approved time ends. A second request does not wait any more."""

    def __init__(self) -> None:
        self.event = threading.Event()
        self.reason = ""
        self.at_once = False

    def request(self, reason: str) -> None:
        if self.event.is_set():
            self.at_once = True
        else:
            self.reason = reason
            self.event.set()

    def is_set(self) -> bool:
        return self.event.is_set()

    def listen(self) -> None:
        def handle(number: int, _: FrameType | None) -> None:
            self.request("Ctrl+C" if number == signal.SIGINT else "the machine asked kudo to end")

        signal.signal(signal.SIGINT, handle)
        signal.signal(signal.SIGTERM, handle)


class Runner:
    def __init__(self, log: EventLog, stop: Stop, grace: float = 10):
        self.log, self.stop, self.grace = log, stop, grace
        self.max_lines = MOST_LINES
        self.lock = threading.Lock()

    def run(self, command: Command) -> Result:
        about = {
            "tool": command.tool,
            "attempt_id": command.attempt_id,
            "target_id": command.target_id,
            "check_id": command.check_id,
        }
        out, err = self.new_files(command)
        place = self.log.pointer(out, 1)  # tells apart commands that run at the same time
        self.log.add("command-start", level="info", command=command.argv, raw=place, **about)
        started = datetime.now(UTC)

        def result(outcome: str, exit_code: int | None = None) -> Result:
            done = Result(outcome, exit_code, started, datetime.now(UTC), out, err)
            self.log.add(
                "command-end",
                outcome,
                level="info" if outcome == "finished" else "error",
                exit_code=exit_code,
                duration=done.seconds,
                raw=place,
                **about,
            )
            return done

        if self.stop.is_set():
            self.log.add(
                "skipped", f"Not started, because the run was stopped: {self.stop.reason}", level="warning", **about
            )
            return result("not started")
        environment = {name: os.environ[name] for name in PASSED_ON if name in os.environ}
        environment |= {"LANG": "C.UTF-8", "TZ": "UTC", "TERM": "dumb", "NO_COLOR": "1", **command.env}
        try:
            process = subprocess.Popen(
                command.argv,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
                env=environment,
                cwd=command.cwd,
                start_new_session=True,
                umask=0o077,
            )
        except (OSError, ValueError) as error:
            self.log.add("note", f"{command.argv[0]} cannot start: {error}", level="error", **about)
            return result("not started")

        pumps = [
            threading.Thread(target=self.save, args=(stream, path, logged, about), daemon=True)
            for stream, path, logged in ((process.stdout, out, command.log_stdout), (process.stderr, err, True))
        ]
        for pump in pumps:
            pump.start()
        outcome = self.watch(process, time.monotonic() + command.timeout)
        if outcome == "time limit":
            self.log.add("time-limit", f"Stopped after {command.timeout:g} seconds.", level="error", **about)
        elif outcome == "stopped":
            self.log.add("stopped", f"Stopped: {self.stop.reason}", level="warning", **about)
        try:
            if self.end_group(process) and outcome == "finished":
                self.log.add("note", "The tool left processes behind. They were stopped.", level="warning", **about)
        except PermissionError:
            outcome = "could not be stopped"
            self.log.add("note", "The tool is still running, because kudo may not stop it.", level="error", **about)
            self.stop.request("a tool could not be stopped")
        deadline = time.monotonic() + 5
        for pump in pumps:
            pump.join(timeout=max(0.1, deadline - time.monotonic()))
        if any(pump.is_alive() for pump in pumps):
            self.log.add(
                "note", "A process that kudo cannot stop still holds the output of the tool.", level="error", **about
            )
        return result(outcome, process.returncode)

    def new_files(self, command: Command) -> tuple[Path, Path]:
        """Two new empty files, so that no command overwrites the output of another one."""
        make_private(command.folder)
        name = command.name or command.tool
        with self.lock:
            for number in range(1, 1_000_000):
                out = command.folder / f"{name}{'' if number == 1 else f'-{number}'}.out"
                with contextlib.suppress(FileExistsError):
                    out.touch(mode=0o600, exist_ok=False)
                    err = out.with_suffix(".err")
                    err.touch(mode=0o600)
                    return out, err
        raise OSError(f"no free name for {name}")

    def watch(self, process: subprocess.Popen, deadline: float) -> str:
        while True:
            with contextlib.suppress(subprocess.TimeoutExpired):
                process.wait(timeout=0.1)
                return "finished"
            if self.stop.is_set():
                return "stopped"
            if time.monotonic() >= deadline:
                return "time limit"

    def end_group(self, process: subprocess.Popen) -> bool:
        """Ends the tool and all its children, first politely. Returns whether anything was still running.
        Raises PermissionError if a process belongs to another user."""
        if not signal_group(process, signal.SIGTERM):
            return False
        deadline = time.monotonic() + self.grace
        while time.monotonic() < deadline and not self.stop.at_once:
            process.poll()
            if not signal_group(process, 0):
                return True
            time.sleep(0.05)
        signal_group(process, signal.SIGKILL)
        process.wait()
        return True

    def save(self, stream: IO[bytes], path: Path, logged: bool, about: dict[str, str]) -> None:
        """Writes every byte to the original file, and every line to File B."""
        number, length, start = 0, 0, b""

        def end_of_line() -> None:
            nonlocal number, length, start
            number += 1
            if number <= self.max_lines:
                self.log.add(
                    "output",
                    start.decode("utf-8", errors="backslashreplace").rstrip("\r"),
                    length=length,
                    stream=str(path),
                    raw=self.log.pointer(path, number),
                    **about,
                )
            elif number == self.max_lines + 1:
                place = self.log.pointer(path, number)
                self.log.add(
                    "note", f"More than {self.max_lines:,} lines. The rest is only in {place}", level="warning", **about
                )
            length, start = 0, b""

        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as original:
            while chunk := stream.read(65_536):
                original.write(chunk)
                original.flush()
                if not logged:
                    continue
                *complete, rest = chunk.split(b"\n")
                for piece in complete:
                    length, start = length + len(piece), start + piece[: START_OF_LINE - len(start)]
                    end_of_line()
                length, start = length + len(rest), start + rest[: START_OF_LINE - len(start)]
            if length:
                end_of_line()


def signal_group(process: subprocess.Popen, number: int) -> bool:
    """Returns whether a process of the group was still there. The group has the number of its first process."""
    try:
        os.killpg(process.pid, number)
    except ProcessLookupError:
        return False
    except PermissionError:
        if sys.platform == "darwin" and process.poll() is not None:  # macOS also refuses if only ended ones are left
            return False
        raise
    return True
