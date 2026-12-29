"""DNS questions through dig, and the owner of an address range.

A failed question is never the same as "no such name". Every answer keeps the text of dig, so that it can be saved.
"""

from __future__ import annotations

import ipaddress
import json
import re
import secrets
import subprocess
from bisect import bisect_right
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple, Protocol

ROOT_SERVER = "198.41.0.4"  # a.root-servers.net
REAL_ANSWERS = ("NOERROR", "NXDOMAIN")


class Record(NamedTuple):
    owner: str
    ttl: int
    rtype: str
    value: str


@dataclass(frozen=True)
class Answer:
    name: str
    rtype: str
    status: str  # NOERROR, NXDOMAIN, SERVFAIL, REFUSED ... or NO-ANSWER
    records: tuple[Record, ...]
    flags: frozenset[str]
    raw: str = ""
    time: str = ""

    def values(self, rtype: str) -> list[str]:
        return [record.value for record in self.records if record.rtype == rtype]


class Resolver(Protocol):
    def ask(
        self, name: str, rtype: str, server: str | None = None, recurse: bool = True, whole: bool = False
    ) -> Answer: ...


def parse_dig(name: str, rtype: str, text: str, time: str = "") -> Answer:
    status = re.search(r"status: ([A-Z0-9]+)", text)
    flags = re.search(r"flags: ([a-z ]*);", text)
    records = []
    for line in text.splitlines():
        found = re.fullmatch(r"(\S+)\s+(\d+)\s+IN\s+(\S+)\s+(.+)", line.strip())
        if found:
            owner, ttl, kind, value = found.groups()
            records.append(Record(owner.rstrip(".").lower() or ".", int(ttl), kind, value))
    return Answer(
        name,
        rtype,
        status[1] if status else "NO-ANSWER",
        tuple(records),
        frozenset(flags[1].split()) if flags else frozenset(),
        text,
        time,
    )


class Dig:
    """Asks with the program dig. The name is always a value, never an option."""

    def __init__(self, timeout: int = 4, tries: int = 2, run: Callable = subprocess.run):
        self.timeout, self.tries, self.run = timeout, tries, run

    def argv(
        self, name: str, rtype: str, server: str | None = None, recurse: bool = True, whole: bool = False
    ) -> list[str]:
        """whole: also the parts of the answer that name other servers and signatures."""
        options = ["+noall", "+comments", "+answer", *(["+authority", "+additional", "+dnssec"] if whole else [])]
        options += [f"+time={self.timeout}", f"+tries={self.tries}", "+recurse" if recurse else "+norecurse"]
        return ["dig", *options, *([f"@{server}"] if server else []), "-t", rtype, "-q", name]

    def ask(
        self, name: str, rtype: str, server: str | None = None, recurse: bool = True, whole: bool = False
    ) -> Answer:
        argv = self.argv(name, rtype, server, recurse, whole)
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            done = self.run(
                argv,
                capture_output=True,
                text=True,
                errors="replace",
                stdin=subprocess.DEVNULL,
                timeout=self.timeout * self.tries * 4,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired) as error:
            return Answer(name, rtype, "NO-ANSWER", (), frozenset(), f";; {error}", now)
        return parse_dig(name, rtype, done.stdout, now)


def addresses_of(name: str, dns: Resolver) -> tuple[str, list[str]]:
    """All addresses. The state is found, no-address, or dns-failed if at least one question has no answer."""
    answers = [dns.ask(name, rtype) for rtype in ("A", "AAAA")]
    found = {ipaddress.ip_address(value) for answer in answers for value in answer.values(answer.rtype)}
    found = {getattr(address, "ipv4_mapped", None) or address for address in found}  # ::ffff:192.0.2.1 is IPv4
    addresses = [str(address) for address in sorted(found, key=lambda a: (a.version, a))]
    if any(answer.status not in REAL_ANSWERS for answer in answers):
        return "dns-failed", addresses
    return ("found", addresses) if addresses else ("no-address", [])


def ask_many(function: Callable, names: list[str]) -> dict[str, object]:
    with ThreadPoolExecutor(max_workers=16) as pool:
        return dict(zip(names, pool.map(function, names), strict=True))


def dns_state(dns: Resolver) -> str:
    """direct: the real servers answer. redirected: another one does. invents: it also answers for unknown names."""
    unknown = [f"kudo-{secrets.token_hex(8)}{ending}" for ending in (".com", ".org")]
    if any(addresses_of(name, dns)[1] for name in unknown):
        return "invents"
    return "direct" if "aa" in dns.ask(".", "NS", server=ROOT_SERVER, recurse=False).flags else "redirected"


class Providers:
    """Address ranges of CDN and cloud providers, from the list that BadDNS downloads."""

    def __init__(self, data: dict[str, dict]):
        ranges = {4: [], 6: []}
        for name, provider in data.items():
            label = f"{name} ({', '.join(provider.get('tags') or ['provider'])})"
            for text in provider.get("cidrs") or []:
                try:
                    network = ipaddress.ip_network(text)
                except ValueError:
                    continue
                ranges[network.version].append((int(network.network_address), int(network.broadcast_address), label))
        self.ranges = {version: sorted(found) for version, found in ranges.items()}
        self.longest = {
            version: max((end - start for start, end, _ in found), default=0) for version, found in self.ranges.items()
        }

    @classmethod
    def load(cls, path: Path) -> Providers:
        try:
            return cls(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return cls({})

    def __len__(self) -> int:
        return sum(map(len, self.ranges.values()))

    def find(self, address: str) -> str:
        """The provider with the smallest range that holds the address, or an empty text."""
        ip = ipaddress.ip_address(address)
        ranges, number = self.ranges[ip.version], int(ip)
        best: tuple[int, str] | None = None
        for start, end, label in reversed(ranges[: bisect_right(ranges, (number, float("inf")))]):
            if number - start > self.longest[ip.version] or (best and number - start > best[0]):
                break  # every range further away is too short, or larger than the best one
            if end >= number and (best is None or end - start < best[0]):
                best = (end - start, label)
        return best[1] if best else ""
