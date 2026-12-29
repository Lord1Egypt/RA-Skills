"""Questions to DNS servers and registries. Every answer is saved, so that it can be judged again without asking."""

from __future__ import annotations

import ipaddress
import json
import re
import subprocess
import threading
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from publicsuffixlist import PublicSuffixList

from kudo.lookup import REAL_ANSWERS, Answer, Dig, Resolver, parse_dig
from kudo.targets import Scope, why_not

FILE = "answers.txt"
MARK = "#? "  # starts a new answer in the file
RDAP = "https://rdap.org/domain/"
LONGEST_BODY = 1_000_000


class Source(Protocol):
    def ask(
        self, name: str, rtype: str, server: str | None = None, recurse: bool = True, whole: bool = False
    ) -> Answer: ...

    def validate(self, name: str) -> Answer: ...

    def registry(self, domain: str) -> Answer: ...


def key_of(kind: str, name: str, rtype: str = "", server: str | None = None, recurse: bool = True, whole: bool = False):
    return json.dumps([kind, name, rtype, server or "", recurse, whole])


class Live:
    """Asks, and writes every answer to the file before it is used."""

    def __init__(self, path: Path, dns: Resolver, resolver: str = "", run: Callable = subprocess.run):
        self.path, self.dns, self.resolver, self.run = path, dns, resolver, run
        self.lock, self.seen = threading.Lock(), {}

    def once(self, key: str, get: Callable[[], tuple[Answer, list[str]]]) -> Answer:
        with self.lock:
            if key in self.seen:
                return self.seen[key]
        answer, argv = get()
        text = "\n".join(" " + line if line.startswith(MARK) else line for line in answer.raw.splitlines())
        head = {"key": key, "argv": argv, "time": answer.time, "status": answer.status}
        with self.lock:
            self.seen[key] = answer
            with self.path.open("a", encoding="utf-8") as file:
                file.write(f"{MARK}{json.dumps(head)}\n{text}\n")
        return answer

    def ask(
        self, name: str, rtype: str, server: str | None = None, recurse: bool = True, whole: bool = False
    ) -> Answer:
        def get() -> tuple[Answer, list[str]]:
            answer = self.dns.ask(name, rtype, server, recurse, whole)
            return answer, Dig().argv(name, rtype, server, recurse, whole)

        return self.once(key_of("dns", name, rtype, server, recurse, whole), get)

    def validate(self, name: str) -> Answer:
        """Checks the signatures from the root down, with the program delv."""
        argv = ["delv", *([f"@{self.resolver}"] if self.resolver else []), "-t", "SOA", "-q", name]
        return self.once(key_of("delv", name), lambda: (program(self.run, argv, name), argv))

    def registry(self, domain: str) -> Answer:
        """The public data of a domain. Only its name is sent."""
        argv = ["curl", "-sL", RDAP + domain]
        return self.once(key_of("rdap", domain), lambda: (fetch(domain), argv))


class Saved:
    """The answers of a file. A question that is not in it has no answer."""

    def __init__(self, path: Path):
        self.path, self.heads, self.texts, self.lines = path, {}, {}, {}
        key = ""
        for number, line in enumerate(path.read_text(encoding="utf-8").split("\n") if path.is_file() else [], start=1):
            if line.startswith(MARK):
                head = json.loads(line.removeprefix(MARK))
                key = head["key"]
                self.heads[key], self.texts[key], self.lines[key] = head, [], number + 1
            elif key:
                self.texts[key].append(line)

    def everything(self) -> list[Answer]:
        """All saved DNS answers."""
        keys = [(key, *json.loads(key)[:3]) for key in self.heads]
        return [self.get(key, name, rtype) for key, kind, name, rtype in keys if kind == "dns"]

    def get(self, key: str, name: str, rtype: str) -> Answer:
        head = self.heads.get(key)
        if not head:
            return Answer(name, rtype, "NO-ANSWER", (), frozenset())
        text = "\n".join(self.texts[key]).rstrip("\n")
        if rtype in ("DELV", "RDAP"):
            return Answer(name, rtype, head["status"], (), frozenset(), text, head["time"])
        return parse_dig(name, rtype, text, head["time"])

    def ask(
        self, name: str, rtype: str, server: str | None = None, recurse: bool = True, whole: bool = False
    ) -> Answer:
        return self.get(key_of("dns", name, rtype, server, recurse, whole), name, rtype)

    def validate(self, name: str) -> Answer:
        return self.get(key_of("delv", name), name, "DELV")

    def registry(self, domain: str) -> Answer:
        return self.get(key_of("rdap", domain), domain, "RDAP")

    def place(self, answer: Answer) -> tuple[int, list[str], str]:
        """Line, command and text of a saved answer, for the evidence."""
        for key, head in self.heads.items():
            if head["time"] == answer.time and "\n".join(self.texts[key]).rstrip("\n") == answer.raw.rstrip("\n"):
                return self.lines[key], head["argv"], answer.raw
        return 0, [], answer.raw


def program(run: Callable, argv: list[str], name: str) -> Answer:
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        done = run(argv, capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return Answer(name, "DELV", "NO-ANSWER", (), frozenset(), f";; {error}", now)
    return Answer(name, "DELV", "done", (), frozenset(), (done.stdout + done.stderr).strip(), now)


def fetch(domain: str) -> Answer:
    """The status is the number of the HTTP answer and the address that gave it."""
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    headers = {"User-Agent": "curl/8", "Accept": "application/rdap+json"}
    request = urllib.request.Request(RDAP + domain, headers=headers)  # noqa: S310 - it starts with https://rdap.org
    try:
        with urllib.request.urlopen(request, timeout=20) as reply:  # noqa: S310
            status, where, body = reply.status, reply.url, reply.read(LONGEST_BODY)
    except urllib.error.HTTPError as error:
        status, where, body = error.code, error.url, error.read(LONGEST_BODY)
    except (OSError, ValueError) as error:
        return Answer(domain, "RDAP", "NO-ANSWER", (), frozenset(), f"{error}", now)
    try:
        text = json.dumps(json.loads(body))
    except ValueError:
        text = f"HTTP {status} from {where}"
    return Answer(domain, "RDAP", f"{status} {where}", (), frozenset(), text, now)


def first_resolver(path: Path = Path("/etc/resolv.conf")) -> str:
    """The first IPv4 DNS server of this machine."""
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    return next((found for found in re.findall(r"^nameserver\s+(\S+)", text, re.M) if ":" not in found), "")


def main_domain(name: str, suffixes: PublicSuffixList | None = None) -> str:
    """The part of a name that is registered, such as example.co.uk for www.example.co.uk."""
    return (suffixes or PublicSuffixList()).privatesuffix(name) or name


def forbidden_servers(source: Source, scope: Scope, name: str) -> list[str]:
    """Why a tool that asks name servers by itself must not run. It can ask those of every zone above the name."""
    top, zones = main_domain(name), [name]
    while zones[-1] != top:
        zones.append(zones[-1].partition(".")[2])
    found = []
    for zone in reversed(zones):
        servers = NameServers(source, scope, zone)
        if zone == top or not servers.is_no_zone:
            found += servers.forbidden
    return list(dict.fromkeys(found))


class NameServers:
    """The servers that a domain is delegated to, with the address of each. Excluded ones are never asked."""

    def __init__(self, source: Source, scope: Scope, domain: str):
        self.source, self.scope, self.domain = source, scope, domain
        parent = source.ask(domain.partition(".")[2], "SOA", whole=True)
        zone = next((record.owner for record in parent.records if record.rtype == "SOA"), "")
        self.referral = self.from_parent(zone) if zone else None
        own = source.ask(domain, "NS")
        self.complete, self.empty = own.status in REAL_ANSWERS, not own.records
        names = {
            record.value
            for record in (*(self.referral.records if self.referral else ()), *own.records)
            if record.rtype == "NS" and record.owner == domain
        }
        self.names = sorted(name.rstrip(".").lower() for name in names)
        self.unknown: list[str] = []  # servers of which not all addresses are known
        self.all = {name: self.lookup(name) for name in self.names}
        self.allowed = [  # each address can belong to another machine, with other rules
            (name if len(found) == 1 else f"{name} ({address})", address)
            for name, found in self.all.items()
            if not self.why_not(name)
            for address in sorted(found, key=lambda one: ":" in one)
        ]

    def from_parent(self, zone: str) -> Answer | None:
        """What the parent zone says. The zone itself may list other servers."""
        for server in self.source.ask(zone, "NS").values("NS")[:3]:
            for address in self.source.ask(server.rstrip(".").lower(), "A").values("A")[:1]:
                if not self.reason(address):
                    answer = self.source.ask(self.domain, "NS", server=address, recurse=False, whole=True)
                    if answer.status in REAL_ANSWERS:
                        return answer
        return None

    @property
    def is_no_zone(self) -> bool:
        """Only if the zone above says so too, and if the name is no alias, because an alias leads to other servers."""
        return self.complete and self.empty and self.referral is not None and not self.names

    def lookup(self, name: str) -> list[str]:
        """All addresses of a server, from the parent zone and from its own name."""
        glue = [
            record.value
            for record in (self.referral.records if self.referral else ())
            if record.rtype in ("A", "AAAA") and record.owner == name
        ]
        answers = [self.source.ask(name, rtype) for rtype in ("A", "AAAA")]
        if any(answer.status not in REAL_ANSWERS for answer in answers):
            self.unknown.append(name)  # it can have more addresses than the parent zone says
        return list(dict.fromkeys(glue + [value for answer in answers for value in answer.values(answer.rtype)]))

    def why_not(self, name: str) -> str:
        """Why a server must not be asked. Empty if it may. One forbidden address is enough."""
        return next(filter(None, map(self.reason, self.all[name])), "")

    def reason(self, address: str) -> str:
        if self.scope.is_excluded(address):
            return "is excluded"
        return why_not(ipaddress.ip_network(address), self.scope.viewpoint)

    @property
    def forbidden(self) -> list[str]:
        """Servers that a tool must not reach. Such tools ask every server by themselves, so every doubt counts."""
        doubts = [] if self.complete and self.names else ["the name servers are not known"]
        doubts += [f"{name} has unknown addresses" for name in self.unknown]
        return doubts + [f"{name} {why}" for name in self.names if (why := self.why_not(name))]
