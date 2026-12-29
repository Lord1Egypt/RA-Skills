"""Everything that a review can refer to: the records of File A, the lines of File B and the repeated checks."""

from __future__ import annotations

import ipaddress
import json
import re
import shlex
from collections.abc import Iterable, Iterator
from datetime import datetime
from functools import cached_property
from pathlib import Path

from kudo.controls import load
from kudo.intake import InputError
from kudo.logparts import Ended
from kudo.pipeline import TOOLS
from kudo.recheck import AGAIN, NOT_SEEN
from kudo.recheck import FILE as RECHECKS
from kudo.results import Endpoint, Results
from kudo.run import COMMANDS, ENDINGS, Run, SavedCommand, commands_of, manifest_of, rows
from kudo.saved import INCOMPLETE, records_of
from kudo.summary import MEANING

FILE_B = "file-b-logs.jsonl"
HIDDEN = "(excluded target)"  # no brackets, because a link could begin with them
# Whatever stands around an address must not hide it: a port, a label such as IPv6:, a colon or a dot
IPV4 = re.compile(r"(?<!\d)(?=((?:\d{1,3}\.){3}\d{1,3})(?!\d))")
WITH_COLONS = re.compile(r"[0-9a-f:.]+", re.I)
SIZE = re.compile(r"/\d{1,3}(?![\w.])")  # of a network, such as 192.0.2.0/24
# kudo's own words about a name server. Every repetition has a limit, because a server can write a very long line
NOT_ASKED = re.compile(r"\b([\w.-]{1,253}\.[\w-]{1,63})(?: \([^)]{0,300}\))? is excluded")
HOST_OF_NMAP = re.compile(r"Nmap scan report for (?:\S+ \()?([^\s()]+)\)?")
# Lines that stand below the name of a host. All other lines are about the whole scan
BELOW_A_HOST = re.compile(
    r"Nmap scan report|\d+/(?:tcp|udp|sctp)\s|\||PORT\s|Host is up|Not shown|All \d+ scanned|Service Info|Some closed"
    r"|MAC Address|rDNS record|Other addresses|Host script results|Too many fingerprints"
)
# BBOT begins with its own words and the host of the event. Whatever comes later, and every other line, can be the text
# of a server
EVENT_OF_BBOT = r"(?:OPEN_TCP_PORT|IP_ADDRESS|DNS_NAME|URL|HTTP_RESPONSE)"
VERB_OF_BBOT = r"(?:Intercepting|Handling|Finished handling|Making|Not queueing|Not forwarding)"
HOST_OF_BBOT = re.compile(
    rf"(?:\[{EVENT_OF_BBOT}\]\s+(?:\[\d{{3}}\] )?"
    rf"|\[DBUG\] [\w.]{{1,60}}: {VERB_OF_BBOT} {EVENT_OF_BBOT}\(\"(?:\{{'url': ')?)(?:https?://)?([^/\"'\s]+)"
)
ENDS = "ends.json"  # in a packed job: the ends of the files that were left out
COMPARED = 200  # characters of a line that decide whether it is the one that was cut off
LONGEST_END = 200_000  # bytes at the end of a file in which we look for its last line
CARRIERS = [ipaddress.ip_network(text) for text in ("::/96", "::ffff:0:0/96", "64:ff9b::/96")]


def check_commands(run: Run) -> None:
    """Without the list of commands, nobody can say which evidence was cut off. A copy of a job can lack it."""
    for tool in TOOLS:
        for folder in (*run.attempts(tool.NAME), *run.attempts(tool.NAME, "C")):
            path = folder / "restricted" / COMMANDS
            saved = {entry["path"] for entry in manifest_of(folder).get("artifacts", [])}
            if str(path.relative_to(folder)) in saved and not path.is_file():
                raise InputError(f"{path} is missing, and the review needs it. {INCOMPLETE}")


class Evidence:
    def __init__(self, run: Run):
        self.run, self.folder = run, run.engagement.folder
        self.ends: dict[str, tuple[int, str | None]] = {}
        self.records = records_of(run.results)
        self.about = self.records[0]
        self.rechecks = [row for _, _, row in rows(run.results / RECHECKS)]
        self.repeated = {row["recheck_id"]: [row] for row in self.rechecks}
        self.proofs = {row["evidence_id"]: row for row in self.of("evidence")}
        for row in self.rechecks:  # evidence that only a repeated check has seen counts like the check itself
            for proof in row["evidence"]:
                if proof["evidence_id"] not in self.proofs or proof["evidence_id"] in self.repeated:
                    self.proofs[proof["evidence_id"]] = proof
                    self.repeated.setdefault(proof["evidence_id"], []).append(row)
        self.events = {row["event_id"]: row for _, _, row in rows(run.results / FILE_B)}
        self.issues = {row["issue_id"]: row for row in self.of("issue")}
        self.checks = {(row["check_id"], row["endpoint"]): row for row in self.of("check")}
        self.catalogue = load()
        self.scope = Results(run.scope, run.engagement.name, self.catalogue, run.redactor, self.folder)
        # A row of the target list can be excluded too: by its name, or because its address is
        excluded = [row for row in run.scope.rows if row.value and (row.rule == "exclude" or row.outcome == "excluded")]
        assigned = [row for row in run.scope.rows if row.outcome == "assigned"]
        self.excluded = list(dict.fromkeys(row.value for row in excluded))
        self.targets_by_name = {row.value for row in assigned if row.is_name}
        texts = [str(check.get("detail", "")) for check in self.checks.values()]
        names = {row.value for row in excluded if row.is_name} | {
            n for text in texts if " is excluded" in text for n in NOT_ASKED.findall(text)
        }
        names = "|".join(spelled(name) for name in sorted(names, key=len, reverse=True))
        # With the names below it, because they belong to the same owner
        below = r"(?<![\w-])(?:[\w\\-]{1,70}\.){0,10}"
        self.excluded_names = re.compile(rf"{below}(?:{names or '(?!)'})(?!-|\w|\.\w)", re.I)
        self.networks = {row.value for row in assigned if "/" in row.value}

    def of(self, kind: str) -> list[dict]:
        return [record for record in self.records if record["record"] == kind]

    def exists(self, name: str) -> bool:
        """Whether an ID belongs to a record of File A or File B, or to a repeated check."""
        return name in self.issues or self.is_proof(name)

    def is_proof(self, name: str) -> bool:
        """An issue proves nothing by itself. Evidence, a line of File B or a repeated check can."""
        return name in self.proofs or name in self.events or name in self.repeated

    def fits(self, name: str, issue_id: str, supporting: bool) -> bool:
        """Whether a repeated check says what it is named for. One without a clear answer says nothing."""
        wanted = issue_id, AGAIN if supporting else NOT_SEEN
        return name not in self.repeated or any((r["issue_id"], r["outcome"]) == wanted for r in self.repeated[name])

    def shows(self, name: str, issue: dict) -> bool:
        """Whether a record can show a step with this issue: what a tool or a server wrote about its place, a repeated
        check of the issue that saw it again, or evidence of the issue itself."""
        if name in self.repeated:
            return self.fits(name, issue["issue_id"], True)
        return name in issue["evidence"] or (name in self.events and self.belongs(name, issue))

    def targets(self, endpoint: str) -> tuple[str, ...]:
        """The entries of the target list that a place belongs to. Empty: it is not in the scope."""
        try:
            return self.scope.targets(Endpoint.parse(endpoint))
        except ValueError:  # an agent can write anything
            return ()

    # --- which record says something about which place

    def is_own(self, name: str, issue: dict) -> bool:
        """Evidence of the issue itself, also as the same line of the log, or a repeated check of it."""
        again = any(row["issue_id"] == issue["issue_id"] for row in self.repeated.get(name, []))
        return again or name in issue["evidence"] or bool(self.same_line(name, issue))

    def same_line(self, name: str, issue: dict) -> list[str]:
        """The evidence of an issue that shows the same line as this line of File B."""
        event = self.events.get(name, {"message": ""})
        text, file = event["message"], str(event.get("raw", "")).rpartition(":")[0]
        proofs = {one: self.proofs[one] for one in issue["evidence"] if one in self.proofs}
        return [one for one, proof in proofs.items() if text and file == proof["file"] and text in proof["output"]]

    def was_seen(self, name: str) -> bool:
        """Whether a record holds what a tool or a server said. A command and a note of kudo show nothing."""
        return self.events[name]["event_type"] == "output" if name in self.events else self.is_proof(name)

    def belongs(self, name: str, issue: dict) -> bool:
        """Whether a record can decide about an issue alone: its own evidence, or what was seen at the same place. A
        text that another host has sent cannot, even if it names this place."""
        if self.is_own(name, issue):
            return True
        hosts = hosts_of(issue["endpoint"])
        if name in self.events:
            return self.was_seen(name) and self.is_about(name, hosts)
        return related(hosts, self.seen_at.get(name, set()))

    def concerns(self, name: str, check: dict) -> bool:
        """Whether a line of File B can weaken a result: it comes from a tool of this check, and it is not about another
        place."""
        event, tools = self.events.get(name, {}), {source.partition("/")[0] for source in check["sources"]}
        if event.get("event_type") in (None, "command-start") or (tools and event.get("tool") not in tools):
            return False
        if event["tool"] == "versions":  # it looks up products and knows no host
            return True
        general = event["event_type"] != "output" and not self.place_of(name)
        return general or self.is_about(name, hosts_of(check["endpoint"]))

    @cached_property
    def seen_at(self) -> dict[str, set[str]]:
        """The hosts and names about which File A uses a piece of evidence."""
        found: dict[str, set[str]] = {}
        for record in self.records:
            for name in record.get("evidence", []) if record["record"] in ("check", "observation", "issue") else ():
                found.setdefault(name, set()).update(hosts_of(record["endpoint"]))
        return found

    @cached_property
    def under(self) -> dict[str, str]:
        """The host to which a line of a tool belongs that tests many hosts with one command. Nmap names it only once,
        above all its lines, and BBOT at the start of an event."""
        found, now = {}, {}
        for name, event in self.events.items():
            if event["event_type"] != "output":
                continue
            text, file = event["message"], str(event.get("raw", "")).rpartition(":")[0]
            if event.get("tool") == "nmap" and BELOW_A_HOST.match(text):
                if match := HOST_OF_NMAP.match(text):
                    now[file] = match[1]
                if file in now:
                    found[name] = now[file]
            elif event.get("tool") == "bbot" and (match := HOST_OF_BBOT.match(text)):
                found[name] = without_port(match[1])
        return found

    def place_of(self, name: str) -> set[str]:
        """The host and the name that the command behind a line has tested, if it was only one."""
        if self.events[name].get("tool") == "versions":  # there, the name is a product
            return set()
        command = self.command_of(str(self.events[name].get("raw", "")).rpartition(":")[0])
        about = command.about if command else {}
        return {str(about[key]) for key in ("address", "name") if about.get(key)}

    def is_about(self, name: str, hosts: set[str]) -> bool:
        """Where the line comes from decides. Only a tool that tests many hosts at once must name them in its lines."""
        seen_at = self.place_of(name) | ({self.under[name]} if name in self.under else set())
        if seen_at or self.events[name].get("tool") == "bbot":  # its lines hold texts of all websites
            return related(hosts, seen_at)
        return names_one(self.events[name]["message"], hosts)

    # --- commands

    def ended(self) -> list[Ended]:
        """Every command that really ran, with its result."""
        found = []
        for tool in TOOLS:
            for folder in self.run.attempts(tool.NAME):
                for command in commands_of(folder):
                    if not command.origin:
                        found.append(self.describe(f"{tool.NAME}/{folder.name}", command))
        return found

    def describe(self, source: str, command: SavedCommand) -> Ended:
        try:
            seconds = datetime.fromisoformat(command.ended) - datetime.fromisoformat(command.started)
        except ValueError:
            seconds = None
        place = ", ".join(f"{name} {value}" for name, value in command.about.items() if value)
        words = shlex.join(self.run.redactor.mask_command(command.argv))
        spent = round(seconds.total_seconds(), 1) if seconds is not None else 0
        return Ended(source, command.name, words, command.outcome, command.exit_code, spent, place)

    def command_of(self, file: str) -> SavedCommand | None:
        """The command that wrote a file, such as runs/nmap/R-20261228-01/A1/restricted/tcp.xml."""
        parts = Path(file).parts
        if len(parts) < 6 or ".." in parts:
            return None
        for command in commands_of(self.folder.joinpath(*parts[:4])):
            if parts[5] in {*(f"{command.name}{ending}" for ending in ENDINGS), *command.outputs}:
                return command
        return None

    def was_complete(self, file: str, line: int, output: str = "") -> bool:
        """Whether a line, and everything that a proof shows, was on the disk before its command was stopped. The last
        line can be cut off."""
        command = self.command_of(file)
        if command and command.outcome == "finished":
            return True
        attempt = self.folder.joinpath(*Path(file).parts[:4])
        if command is None and (attempt / "manifest.json").is_file():  # kudo itself wrote this file
            return True
        complete, last = self.end_of(file)
        if not 1 <= line <= complete or last is None:  # None: it is so long that nobody can say what belongs to it
            return False
        ends = [text for text in (last, self.run.redactor.mask(last)) if text]
        return not any(
            row.strip() and end.startswith(row.strip()[:COMPARED]) for end in ends for row in output.split("\n")
        )

    def end_of(self, file: str) -> tuple[int, str | None]:
        """How many complete lines a file has, and what stands behind them. A packed job has only this."""
        if file not in self.ends:
            path, parts = self.folder / file, Path(file).parts
            packed = self.folder.joinpath(*parts[:4], "restricted", ENDS)
            saved = json.loads(packed.read_text(encoding="utf-8")) if packed.is_file() else {}
            self.ends[file] = end_of(path) if path.is_file() else tuple(saved.get("/".join(parts[4:]), (0, None)))
        return self.ends[file]

    def lines_were_complete(self, names: Iterable[str]) -> bool:
        """The same for evidence, for lines of File B, and for everything that a repeated check has seen."""
        parts = []
        for name in names:
            seen = [proof["evidence_id"] for row in self.repeated.get(name, []) for proof in row["evidence"]]
            parts += [name] if name in self.proofs or name not in self.repeated else seen or ["nothing"]
        for name in parts:
            if not self.exists(name):
                return False
            if name in self.proofs:
                file, line, output = (self.proofs[name][key] for key in ("file", "line", "output"))
            else:
                file, _, number = str(self.events.get(name, {}).get("raw", "")).rpartition(":")
                line, output = int(number or 0), ""
            if file and not self.was_complete(file, line, output):
                return False
        return True

    # --- what must not be in a report

    def excluded_in(self, text: str) -> list[str]:
        """Excluded names and addresses that a text mentions."""
        return list(dict.fromkeys(text[first:last] for first, last in self.spans(text)))

    def spans(self, text: str) -> list[tuple[int, int]]:
        """Where they stand. A name below an excluded one counts too, if it is no target itself."""
        found = [
            match.span()
            for match in self.excluded_names.finditer(text)
            if match.group().replace("\\", "").lower() not in self.targets_by_name
        ]
        for match in IPV4.finditer(text):
            first, last = match.span(1)
            size = SIZE.match(text, last)
            if self.is_excluded(match[1], size.group() if size else ""):
                found.append((first, last))
        for run in WITH_COLONS.finditer(text):
            if run.group().rstrip(".") in self.approved_addresses:  # its first part can look like another address
                continue
            for first, last in with_colons(run.group()):
                size = SIZE.match(text, run.end()) if last == len(run.group()) else None
                if self.is_excluded(run.group()[first:last], size.group() if size else ""):
                    found.append((run.start() + first, run.start() + last))
        return sorted(found)

    @cached_property
    def approved_addresses(self) -> set[str]:
        return set(map(str, self.run.scope.addresses()))

    def is_excluded(self, text: str, size: str = "") -> bool:
        """size: what follows after an address, such as /24. A network of the target list can begin with an excluded
        address, and still it is a target."""
        try:
            address = ipaddress.ip_address(text)
        except ValueError:
            return False
        if size and text + size in self.networks:
            return False
        inside = [address]
        if address.version == 6:  # ::ffff:192.0.2.1 is 192.0.2.1
            carried = any(address in network for network in CARRIERS)
            inside += [ipaddress.ip_address(int(address) & 0xFFFFFFFF)] if carried else []
            inside += [address.sixtofour] if address.sixtofour else []
        return any(self.run.scope.is_excluded(str(one)) for one in inside)

    def without_excluded(self, text: str) -> str:
        parts, end = [], 0
        for first, last in self.spans(text):
            if first >= end:
                parts += [text[end:first], HIDDEN]
            end = max(end, last)
        return "".join([*parts, text[end:]])

    # --- a proof for the report

    def pocs_of(self, issue: dict) -> list[dict[str, str]]:
        """Each command with its recorded output. An issue that started as a lead shows its lines of File B."""
        if "poc" in issue:
            return [issue["poc"]]
        files: dict[str, list[dict]] = {}
        for name in issue["evidence"]:
            if name in self.events:
                files.setdefault(str(self.events[name].get("raw", "")).rpartition(":")[0], []).append(self.events[name])
        return [self.poc_from(file, events) for file, events in files.items()]

    def poc_from(self, file: str, events: list[dict]) -> dict[str, str]:
        command = self.command_of(file)
        return {
            "command": shlex.join(self.run.redactor.mask_command(command.argv)) if command else "",
            "time": events[0]["time"],
            "viewpoint": self.about["viewpoint"],
            # Masked again, because a secret can stand on the line after its name
            "output": self.run.redactor.mask("\n".join(event["message"] for event in events)),
        }


def hosts_of(endpoint: str) -> set[str]:
    """The address and the name of a place."""
    try:
        place = Endpoint.parse(endpoint)
    except ValueError:
        return set()
    return {part for part in (place.address, place.name) if part}


def names_one(text: str, hosts: set[str]) -> bool:
    """Whether a text names one of these hosts."""
    return any(re.search(rf"(?<![\w.-]){re.escape(host)}(?![\w-]|\.\w)", text, re.I) for host in hosts)


def related(some: set[str], others: set[str]) -> bool:
    """Whether two places share an address or a name, or one name is below the other."""
    pairs = ((one, other) for one in some for other in others if one and other)
    return any(one == other or one.endswith(f".{other}") or other.endswith(f".{one}") for one, other in pairs)


def end_of(path: Path) -> tuple[int, str | None]:
    """The number of complete lines of a file, which can be larger than the memory, and the rest behind them."""
    with path.open("rb") as file:
        complete = sum(block.count(b"\n") for block in iter(lambda: file.read(1 << 20), b""))
    return complete, unfinished(path)


def unfinished(path: Path) -> str | None:
    """What stands behind the last line break of a file. None: more than we look at."""
    size = path.stat().st_size
    with path.open("rb") as file:
        file.seek(max(0, size - LONGEST_END))
        before, line_break, last = file.read().rpartition(b"\n")
    if not line_break and size > LONGEST_END:
        return None
    return (last if line_break else before or last).decode("utf-8", "replace").strip()


def without_port(text: str) -> str:
    """example.org:80, [2001:db8::1]:80 or 2001:db8::1"""
    if text.startswith("["):
        return text[1:].partition("]")[0]
    return text if text.count(":") > 1 else text.partition(":")[0]


def with_colons(run: str) -> Iterator[tuple[int, int]]:
    """Where every part of a run of such characters stands that could be an IPv6 address."""
    parts, begins = run.split(":"), [0, *(match.end() for match in re.finditer(":", run))]
    for first in range(len(parts) - 2):
        start = begins[first] + parts[first].rfind(".") + 1
        for last in range(first + 2, min(first + 9, len(parts))):
            if any(len(part) > 4 or "." in part for part in parts[first + 1 : last]):
                break
            tail = parts[last]  # with an IPv4 address, or with the end of a sentence
            for length in {len(tail.rstrip(".")), len(tail.partition(".")[0])}:
                if ":::" not in run[start : begins[last] + length]:
                    yield start, begins[last] + length


def spelled(name: str) -> str:
    """A pattern that also finds a name whose characters were changed for Markdown, such as old\\_server."""
    parts = (
        f"(?:{re.escape(one)}|{re.escape(MEANING[ord(one)])})" if ord(one) in MEANING else re.escape(one)
        for one in name
    )
    return "".join(parts)
