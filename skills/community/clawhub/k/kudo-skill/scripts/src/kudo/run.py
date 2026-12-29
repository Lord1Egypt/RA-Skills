"""One scan: its folders, its limits, and a record of every command."""

from __future__ import annotations

import hashlib
import json
import shutil
import threading
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from kudo.approval import Approval
from kudo.attempts import Attempt, changed_files
from kudo.folders import Engagement, write_private
from kudo.logs import EventLog
from kudo.redact import Redactor
from kudo.results import Endpoint
from kudo.runner import Command, Result, Runner, Stop
from kudo.targets import Scope, shown

COMMANDS = "commands.jsonl"
# Files that a command writes: its name with one of these endings. Other ones are named in outputs
ENDINGS = ".out .err .xml .nmap .gnmap .json .csv .jsonl .trace .hosts .export".split()
RANK = {"completed": 3, "incomplete": 2, "stopped": 1}
LONGEST_LINE = 20_000_000  # bytes of one record. No tool writes a longer one


@dataclass
class Settings:
    """What the engineer chose for this scan, besides the targets."""

    quick: bool = False  # 20 TCP ports instead of all
    approved_ports: str | None = None  # the text of the client's list
    zone_files: dict[str, str] = field(default_factory=dict)  # domain: text of its zone export
    company_ca: str = ""  # certificates of the client's own authority, PEM
    network: str | None = None  # of Docker, "" for the ordinary one. None: an earlier version has not saved it

    def describe(self) -> list[str]:
        """Everything that differs from an ordinary scan, for the user who has to say yes to it."""
        ports = [line for line in (self.approved_ports or "").splitlines() if line.strip()]
        return [
            *(["only 20 important TCP ports (--quick)"] if self.quick else []),
            *([f"{len(ports)} approved port{'' if len(ports) == 1 else 's'} from the client's list"] if ports else []),
            *(f"zone export of {shown(domain)}" for domain in self.zone_files),
            *(["certificates of the client's own authority"] if self.company_ca else []),
            *([f"network {shown(self.network)}"] if self.network else []),
        ]


@dataclass(frozen=True)
class SavedCommand:
    """A command of an earlier step, as judging needs it."""

    name: str
    argv: list[str]
    started: str
    ended: str
    outcome: str  # as in runner.Result
    exit_code: int | None
    stdout: Path
    stderr: Path
    about: dict[str, str]  # which endpoint it tested, for example
    inputs: str = ""  # digest of the files that the command read
    origin: str = ""  # the attempt that really ran it. Empty: this one
    outputs: list[str] = field(default_factory=list)  # files and folders with a name of their own


def failed(command: SavedCommand) -> bool:
    """Whether a command left no usable result. Some tools need another rule."""
    return command.outcome != "finished" or command.exit_code != 0


class Run:
    def __init__(
        self,
        engagement: Engagement,
        run_id: str,
        scope: Scope,
        approval: Approval,
        settings: Settings,
        stop: Stop,
        say: Callable[[str], None],
        reading: bool = False,
    ):
        """reading: nothing is scanned, so the approval may have ended."""
        self.engagement, self.run_id, self.scope, self.approval = engagement, run_id, scope, approval
        self.settings, self.stop, self.say = settings, stop, say
        self.results = engagement.inside("results", run_id)
        self.redactor = Redactor()
        self.log = EventLog(self.results / "file-b-logs.jsonl", run_id, self.redactor, base=engagement.folder)
        self.runner = Runner(self.log, stop)
        self.lock = threading.Lock()
        self.trusted: list[Path] = []  # attempts of the tool that is being judged
        self.input = ""  # what this step learned from the ones before it, as a digest
        self.repeating = False  # the second round, for steps that failed
        self.only: Endpoint | None = None  # one issue is checked again, and nothing else
        self.pinned: list[str] = []  # lines of a hosts file: every name with its approved addresses
        if self.seconds_left() <= 0 and not reading:
            stop.request("the approval has ended")

    def seconds_left(self) -> float:
        """Until the end of the last approved day, in UTC."""
        last = date.fromisoformat(self.approval.valid_until)
        end = datetime.combine(last + timedelta(days=1), datetime.min.time(), UTC)
        return (end - datetime.now(UTC)).total_seconds()

    def pin_names(self, path: Path = Path("/etc/hosts")) -> bool:
        """From now on, every tool gets the approved addresses of a name, and no address of an excluded one."""
        pinned = []
        for row in self.scope.rows:
            if row.is_name and row.outcome in ("assigned", "held", "exclusion", "excluded"):
                usable = row.addresses if row.outcome == "assigned" else []
                pinned += [f"{address} {row.value}" for address in usable or ("0.0.0.0", ":" * 2)]  # noqa: S104
        self.pinned = pinned
        try:
            path.read_text(encoding="utf-8")  # the file must be there. What it says about names does not count
            with path.open("w", encoding="utf-8") as file:  # not a new file: Docker shares exactly this one
                file.write("\n".join(["127.0.0.1 localhost", "::1 localhost", *pinned]) + "\n")
        except OSError as error:
            text = f"The names cannot be pinned to their addresses, so the tools look up names themselves: {error}"
            self.log.add("note", text, level="warning")
            return False
        return True

    def hosts_for(self, name: str, address: str) -> str:
        """A hosts file in which a name with several addresses has only this one."""
        lines = [line for line in self.pinned if line.partition(" ")[2] != name]
        return (
            "\n".join(["127.0.0.1 localhost", "::1 localhost", *lines, *([f"{address} {name}"] if name else [])]) + "\n"
        )

    def attempt(self, tool: str, bad: Callable[[SavedCommand], bool] = failed) -> Attempt:
        """A new attempt. It takes over every usable result of the earlier ones. bad: which results are not usable."""
        earlier = [] if self.only else [folder for folder in self.attempts(tool) if self.is_trusted(folder)]
        attempt = Attempt.start(
            self.engagement,
            tool,
            self.run_id,
            {
                "scope_revision": self.approval.scope_revision,
                "viewpoint": self.scope.viewpoint,
                "approved_by": self.approval.confirmed_by,
                "delete_after": self.approval.delete_after,
                "input": self.input,
                **({"only": str(self.only)} if self.only else {}),
            },
            "C" if self.only else "A",
        )
        attempt.bad = bad
        for folder in reversed(earlier):
            for command in commands_of(folder):
                # What needed all its time will need it again. Only the engineer can ask for that, with --resume
                usable = not bad(command) or (self.repeating and command.outcome == "time limit")
                if usable and command.name not in attempt.taken_over:
                    self.take_over(attempt, command, command.origin or folder.name)
        return attempt

    def is_trusted(self, folder: Path) -> bool:
        """Whether its files are as they were saved. An attempt that was cut off has no list of digests."""
        return changed_files(folder) in ([], ["manifest.json"])

    def take_over(self, attempt: Attempt, command: SavedCommand, origin: str) -> None:
        source, target = command.stdout.parent, attempt.restricted
        names = [f"{command.name}{ending}" for ending in ENDINGS]
        names += [str(path.relative_to(source)) for name in command.outputs for path in files_below(source / name)]
        for name in dict.fromkeys(names):
            if (source / name).is_file():
                (target / name).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                shutil.copy2(source / name, target / name)
        taken = replace(
            command, origin=origin, stdout=target / command.stdout.name, stderr=target / command.stderr.name
        )
        attempt.taken_over[command.name] = taken
        self.record(attempt, taken)

    def give_back(self, attempt: Attempt, names: Iterable[str]) -> None:
        """Forgets results that were taken over, because the command or its input is another one now."""
        gone = [attempt.taken_over.pop(name) for name in list(names) if name in attempt.taken_over]
        if not gone:
            return
        for command in gone:
            for name in [f"{command.name}{ending}" for ending in ENDINGS]:
                (attempt.restricted / name).unlink(missing_ok=True)
            for name in command.outputs:
                shutil.rmtree(attempt.restricted / name, ignore_errors=True)
        path, left = attempt.restricted / COMMANDS, {command.name for command in gone}
        with self.lock:
            lines = [line for line in lines_of(path) if json.loads(line)["name"] not in left]
            write_private(path, "".join(f"{line}\n" for line in lines))

    def wants(self, endpoint: Endpoint) -> bool:
        """Whether a step has to test this place."""
        return self.only is None or endpoint == self.only

    def attempts(self, tool: str, letter: str = "A") -> list[Path]:
        folder = self.engagement.inside("runs", tool, self.run_id)
        found = [path for path in folder.iterdir() if path.is_dir()] if folder.is_dir() else []
        own = [path for path in found if path.name[0] == letter and path.name[1:].isdecimal()]  # no copy made by hand
        return sorted(own, key=lambda path: int(path.name[1:]))

    def commands(self) -> list[tuple[Path, SavedCommand]]:
        """Every command of the attempts that are being judged, once. A later attempt that took it over counts. One that
        never started says nothing if another attempt has done it."""
        done = {one.name for folder in self.trusted for one in commands_of(folder) if one.outcome != "not started"}
        seen, found = set(), []
        for folder in reversed(self.trusted):
            for command in reversed(commands_of(folder)):
                if command.outcome == "not started" and command.name in done:
                    continue
                key = command.name, command.origin or folder.name
                if key not in seen:
                    seen.add(key)
                    found.append((folder, command))
        return found[::-1]

    def best(self) -> Path | None:
        """For steps that are judged as a whole: the last attempt that is complete, or the one that came furthest."""
        return max(reversed(self.trusted), key=lambda folder: RANK.get(outcome_of(folder), 0), default=None)

    def is_done(self, tool: str) -> bool:
        """Whether a step has a complete result, made from the same input."""
        last = next(reversed(self.attempts(tool)), None)
        return (
            last is not None
            and changed_files(last) == []
            and ((manifest := manifest_of(last))["outcome"] == "completed" and manifest.get("input", "") == self.input)
        )

    def knows(self, tool: str) -> bool:
        """Whether the last attempt of a step was made from the same input, however it ended."""
        last = next(reversed(self.attempts(tool)), None)
        return last is not None and manifest_of(last).get("input", "") == self.input

    def finish(self, attempt: Attempt, version: str, stopped: bool = False) -> None:
        """Ends an attempt. stopped: kudo's own questions were cut off, and no command shows that."""
        ended = commands_of(attempt.folder)
        failed = [command for command in ended if attempt.bad(command)]
        stopped = stopped or any(command.outcome == "stopped" for command in ended)
        stopped = stopped or (self.stop.is_set() and any(command.outcome == "not started" for command in ended))
        reason = "; ".join(
            f"{command.name}: {command.outcome if command.outcome != 'finished' else 'exit code'}"
            f"{f' {command.exit_code}' if command.outcome == 'finished' else ''}"
            for command in failed[:10]
        )
        more = f" and {len(failed) - 10} more" if len(failed) > 10 else ""
        old = [command for command in ended if command.origin]
        taken = f"{len(old)} of {len(ended)} results are from earlier attempts. " if old else ""
        outcome = "stopped" if stopped else "incomplete" if failed else "completed"
        attempt.about["try_again"] = any(command.outcome != "time limit" for command in failed)
        attempt.finish(outcome, version, (taken + reason + more).strip())

    def skip(self, tool: str, reason: str, outcome: str = "not needed") -> None:
        """Remembers why a step has no attempt of its own."""
        self.log.add("skipped", reason, level="info" if outcome == "not needed" else "error", tool=tool)
        if self.only:
            return
        steps = {**self.steps(), tool: {"outcome": outcome, "reason": reason}}
        write_private(self.results / "steps.json", json.dumps(steps, indent=2, ensure_ascii=False) + "\n")

    def forget(self, tool: str) -> None:
        """Before a step is done again: the reason why it had no attempt does not count any more."""
        steps = self.steps()
        if steps.pop(tool, None):
            write_private(self.results / "steps.json", json.dumps(steps, indent=2, ensure_ascii=False) + "\n")

    def steps(self) -> dict[str, dict[str, str]]:
        path = self.results / "steps.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}

    def command(
        self,
        attempt: Attempt,
        name: str,
        argv: list[str],
        timeout: float,
        *,
        target_id: str = "",
        check_id: str = "",
        about: dict[str, str] | None = None,
        env: dict[str, str] | None = None,
        cwd: Path | None = None,
        log_stdout: bool = True,
        outputs: Iterable[str] = (),
    ) -> Result:
        """Runs one command and saves it, unless an earlier attempt did exactly the same. timeout: seconds, but never
        longer than the approval. outputs: files and folders of the command that do not have its name."""
        own = {*(f"{name}{ending}" for ending in ENDINGS), *outputs}
        inputs = digest_of(cwd or attempt.restricted, [word for word in argv if word not in own])
        if earlier := attempt.taken_over.get(name):
            if (earlier.argv, earlier.inputs) == (argv, inputs):
                times = (datetime.fromisoformat(time) for time in (earlier.started, earlier.ended))
                return Result(earlier.outcome, earlier.exit_code, *times, earlier.stdout, earlier.stderr)
            self.give_back(attempt, [name])
        if self.seconds_left() <= 0:
            self.stop.request("the approval has ended")
        result = self.runner.run(
            Command(
                attempt.tool,
                attempt.attempt_id,
                argv,
                attempt.restricted,
                min(timeout, self.seconds_left()),
                name,
                target_id,
                check_id,
                env or {},
                cwd,
                log_stdout,
            )
        )
        times = clock(result.started), clock(result.ended)
        ended = (result.outcome, result.exit_code, result.stdout, result.stderr, about or {}, inputs, "", list(outputs))
        self.record(attempt, SavedCommand(name, argv, *times, *ended))
        return result

    def record(self, attempt: Attempt, command: SavedCommand) -> None:
        record = {**vars(command), "stdout": command.stdout.name, "stderr": command.stderr.name}
        with self.lock, (attempt.restricted / COMMANDS).open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    def parallel(self, job: Callable, items: Iterable, workers: int) -> None:
        """An error in one job is raised after all jobs have ended."""
        with ThreadPoolExecutor(max_workers=workers) as pool:
            errors = [future.exception() for future in [pool.submit(job, item) for item in items]]
        for error in filter(None, errors):
            raise error

    def pause(self, seconds: float, reason: str, tool: str = "") -> None:
        if seconds > 0 and not self.stop.is_set():
            self.log.add("note", f"Waiting {seconds:.0f} seconds: {reason}", level="info", tool=tool)
            self.stop.event.wait(seconds)
            if self.seconds_left() <= 0:
                self.stop.request("the approval has ended")


def files_below(path: Path) -> list[Path]:
    return [path] if path.is_file() else sorted(one for one in path.rglob("*") if one.is_file())


def digest_of(folder: Path, argv: list[str]) -> str:
    """Of the input files that a command names, so that another list of hosts counts as another command."""
    digest = hashlib.sha256()
    for word in argv:
        path = folder / word if len(word) < 200 else folder
        if path.is_file():
            digest.update(word.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()[:16]


def manifest_of(folder: Path) -> dict[str, object]:
    path = folder / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def outcome_of(folder: Path) -> str:
    return str(manifest_of(folder).get("outcome", ""))


def clock(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def commands_of(folder: Path) -> list[SavedCommand]:
    """All commands that ended. One that was cut off by a crash has no complete line, so it is missing here."""
    path, found = folder / "restricted" / COMMANDS, []
    for line in lines_of(path):
        try:
            record = json.loads(line)
        except ValueError:
            continue
        for stream in ("stdout", "stderr"):
            record[stream] = path.parent / record[stream]
        found.append(SavedCommand(**record))
    return found


def text_of(path: Path) -> str:
    """The output of a command. One that never started may have none."""
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def lines_of(path: Path) -> list[str]:
    """The lines of a saved file. Only a line feed ends one. splitlines() also splits at characters such as U+0085. A
    server can put them into its answer, and then the record of a finding would be lost."""
    text = path.read_bytes().decode("utf-8", "replace") if path.is_file() else ""
    return [line.removesuffix("\r") for line in text.removesuffix("\n").split("\n")] if text else []


def rows(path: Path) -> Iterator[tuple[int, str, dict]]:
    """The records of a file with their line numbers. A line that was cut off is left out. One after the other, because
    a hostile website can fill a report with gigabytes."""
    if not path.is_file():
        return
    with path.open("rb") as file:
        number = 0
        while raw := file.readline(LONGEST_LINE):
            number += 1
            if len(raw) == LONGEST_LINE and not raw.endswith(b"\n"):
                while (more := file.readline(LONGEST_LINE)) and not more.endswith(b"\n"):
                    pass
                continue
            line = raw.decode("utf-8", "replace").removesuffix("\n").removesuffix("\r")
            try:
                data = json.loads(line)
            except ValueError:
                continue
            if isinstance(data, dict):
                yield number, line, data
