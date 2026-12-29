"""Reads the targets, checks every entry and decides what may be scanned.

Every submitted entry gets exactly one outcome. Nothing is guessed: if the scan would be wider than what was typed, as
with the host of a URL, the entry is rejected with a hint.
"""

from __future__ import annotations

import contextlib
import csv
import io
import ipaddress
import re
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from typing import Protocol

from kudo.lookup import Providers, Resolver, addresses_of, ask_many, dns_state

MAX_RANGE = 65_536  # addresses in one range, a /16 in IPv4
NEVER_A_TARGET = [
    (ipaddress.ip_network(network), why)
    for network, why in {
        "0.0.0.0/8": "is not a host address",
        "::/128": "is not a host address",
        "127.0.0.0/8": "is this machine itself",
        "::1/128": "is this machine itself",
        "169.254.0.0/16": "is a link-local address",
        "fe80::/10": "is a link-local address",
        "224.0.0.0/4": "is a multicast address",
        "ff00::/8": "is a multicast address",
        "240.0.0.0/4": "is a reserved address",
        "::/96": "is an IPv4 address in IPv6 form",
        "::ffff:0:0/96": "is an IPv4 address in IPv6 form",
        "64:ff9b::/96": "is an IPv4 address in IPv6 form",
        "2002::/16": "is an IPv4 address in IPv6 form",
    }.items()
]
PRIVATE = [
    ipaddress.ip_network(network)
    for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10", "fc00::/7")
]
ASK_AGAIN = 3  # times that the addresses of an excluded name are asked again
LABEL = re.compile(r"[a-z0-9]([a-z0-9_-]{0,61}[a-z0-9])?")
TOP_LEVEL = re.compile(r"[a-z]{2,63}|xn--[a-z0-9-]+")


LOOKS_LIKE_AN_EXCLUSION = re.compile(r"^[!~^-]|exclu|except|\bnot?\b|without|skip|leave|omit|out of scope", re.I)

COLUMNS = ("engagement_id", "scope_revision", "target_id", "kind", "value", "owner", "viewpoint", "rule")
KINDS = {"ip": "address", "cidr": "range", "domain": "name", "hostname": "name"}  # word in the CSV: kind of entry
WORDS_OF_A_HEADER = {*COLUMNS, "ip", "host", "hostname", "target", "address", "name", "exclude", "include", "action"}
NO_DNS_ANSWER = "its DNS server does not answer"

FOUR = r"\d{1,3}(?:\.\d{1,3}){3}"
IPV4_IN_TEXT = re.compile(rf"(?<![\d.])({FOUR})(?!\.?\d)(?:/(\d{{1,2}})(?!\d)|\s*-\s*({FOUR}|\d{{1,3}})(?!\.?\d))?")
IPV6_IN_TEXT = re.compile(r"(?<![0-9a-f:])[0-9a-f:]*:[0-9a-f:]*:[0-9a-f:]*(?:/\d{1,3})?", re.I)
NAME_IN_TEXT = re.compile(r"[\w-]+(?:\.[\w-]+)+")

Network = ipaddress.IPv4Network | ipaddress.IPv6Network


class ListError(ValueError):
    """The whole list cannot be used."""


class EntryError(ValueError):
    """The entry cannot be used. The text tells the engineer why, and what to write instead."""


@dataclass(frozen=True)
class Target:
    kind: str  # address, range or name
    value: str  # in its one normal form


def shown(text: str, length: int = 80) -> str:
    """Untrusted text for a message: printable and not too long."""
    clean = "".join(c if c.isprintable() else "?" for c in text)
    return clean if len(clean) <= length else clean[:length] + "..."


def check_entry(text: str, rule: str = "include") -> Target:
    text = text.strip(" \t")
    if not text.isprintable():
        raise EntryError("contains invisible or control characters")
    if any(c.isspace() for c in text):
        raise EntryError("contains a space. Separate entries with commas, or write one per line")
    if text.startswith("-"):
        raise EntryError("starts with a dash")
    if "://" in text:
        host = re.split(r"[/?#]", text.split("://", 1)[1])[0].rsplit("@")[-1]
        raise EntryError(f"is a URL. To scan the whole host, write {shown(re.sub(r':[0-9]*$', '', host))}")
    if "@" in text:
        raise EntryError("is an e-mail address")
    if "*" in text:
        raise EntryError("contains a wildcard. List the names, or write a range as 192.0.2.0/24")
    if ":" in text:
        return check_address_with_colon(text, rule)
    if re.fullmatch(r"[0-9./]+", text):
        return check_ip(text, rule) if "/" in text or text.strip(".") else check_name(text)
    if re.fullmatch(r"[0-9.]+-[0-9.]+", text):
        raise EntryError(address_span_hint(text))
    if "/" in text:
        raise EntryError(f"contains a path. To scan the whole host, write {shown(text.split('/')[0])}")
    return check_name(text)


def check_address_with_colon(text: str, rule: str) -> Target:
    host, _, port = text.rpartition(":")
    if text.startswith("[") and text.endswith("]"):
        raise EntryError(f"has brackets. Write {shown(text[1:-1])}")
    if text.count(":") == 1 or text.startswith("["):
        raise EntryError(f"names a port. To scan the whole host, write {shown(host.strip('[]'))}")
    if "%" in text:
        raise EntryError("is a link-local address")
    return check_ip(text, rule)


def check_ip(text: str, rule: str) -> Target:
    if "/" not in text:
        try:
            address = ipaddress.ip_address(text)
        except ValueError:
            raise EntryError(f"is not a valid {'IPv6' if ':' in text else 'IPv4'} address") from None
        network = ipaddress.ip_network(address)
    else:
        network = check_range(text)
        address = network.network_address
    if address.version == 6 and address.ipv4_mapped:
        raise EntryError(f"is an IPv4 address in IPv6 form. Write {address.ipv4_mapped}")
    if network.num_addresses > MAX_RANGE and rule != "exclude":  # leaving out more is never a risk
        raise EntryError(f"covers {network.num_addresses:,} addresses. The largest range is {MAX_RANGE:,} addresses")
    if why := why_never(network):
        raise EntryError(why)
    return Target("address", str(address)) if network.num_addresses == 1 else Target("range", str(network))


def why_never(network: Network) -> str:
    """The reason why nobody may scan these addresses, or an empty text."""
    return next(
        (why for other, why in NEVER_A_TARGET if other.version == network.version and other.overlaps(network)), ""
    )


def why_not(network: Network, viewpoint: str) -> str:
    """Also counts private addresses: from outside they belong to the network of the engineer, not of the client."""
    private = any(other.version == network.version and other.overlaps(network) for other in PRIVATE)
    return why_never(network) or (
        "is a private address, which can only be scanned from inside" if private and viewpoint != "internal" else ""
    )


def check_range(text: str) -> ipaddress.IPv4Network | ipaddress.IPv6Network:
    try:
        return ipaddress.ip_network(text)
    except ValueError:
        pass
    try:
        wider = ipaddress.ip_network(text, strict=False)
    except ValueError:
        raise EntryError("is not a valid address range") from None
    address = text.split("/")[0]
    raise EntryError(f"is unclear. Write {address} for one address, or {wider} for {wider.num_addresses:,} addresses")


def address_span_hint(text: str) -> str:
    first, last = text.split("-")
    if "." not in last:
        last = first.rpartition(".")[0] + "." + last
    try:
        networks = ipaddress.summarize_address_range(ipaddress.IPv4Address(first), ipaddress.IPv4Address(last))
        start = ipaddress.ip_network(f"{first}/24", strict=False)
        return f"is a span. Write it as {', '.join(map(str, networks))}. The whole block is {start}"
    except (ValueError, TypeError):
        return "is not a valid address range"


def check_name(text: str) -> Target:
    if not text.isascii():
        raise EntryError("contains letters outside ASCII. Write the name in its xn-- form")
    name = text.lower().removesuffix(".")
    labels = name.split(".")
    if any(label.startswith("_") for label in labels):
        raise EntryError("is a service name, not a host")
    if len(name) > 253 or not all(LABEL.fullmatch(label) for label in labels):
        raise EntryError("is not a valid address or name")
    if len(labels) < 2:
        raise EntryError("is not a full name. Write it with its domain, such as server.example.org")
    if not TOP_LEVEL.fullmatch(labels[-1]):
        raise EntryError("is not a valid address or name")
    return Target("name", name)


# --- reading a list


@dataclass
class Row:
    """One submitted entry and what became of it."""

    line: int
    text: str  # exactly as submitted
    rule: str = "include"  # include or exclude. Empty: it cannot be read, so it could be an exclusion
    kind: str = ""  # address, range, domain or hostname. A name that was not looked up is "name"
    value: str = ""
    target_id: str = ""
    owner: str = ""
    viewpoint: str = ""  # empty: for every viewpoint
    outcome: str = ""  # assigned, exclusion, excluded, duplicate, invalid, held or other-viewpoint
    reason: str = ""
    addresses: list[str] = field(default_factory=list)
    unscanned: list[str] = field(default_factory=list)  # addresses of a name that must not be contacted
    provider: str = ""

    def settle(self, outcome: str, reason: str = "") -> None:
        self.outcome, self.reason = outcome, reason

    @property
    def is_name(self) -> bool:
        return self.kind in ("name", "domain", "hostname")


@dataclass
class Submission:
    rows: list[Row]
    engagement: str = ""  # only a CSV names them
    revision: str = ""
    mentions: list[Mention] = field(default_factory=list)


@dataclass(frozen=True)
class Mention:
    """A target in a comment. If the list would scan it, the comment could have been meant as an exclusion."""

    line: int
    text: str
    networks: tuple[Network, ...]  # empty for a name, until it is looked up
    in_exclusions: bool = False  # in the file with the exclusions, not in the list of targets
    leaves_out: bool = False  # the comment has a word such as without or skip


def read_entry(line: int, text: str, rule: str) -> Row:
    row = Row(line, text, rule)
    try:
        target = check_entry(text, rule)
        row.kind, row.value = target.kind, target.value
    except EntryError as error:
        row.settle("invalid", str(error))
        if LOOKS_LIKE_AN_EXCLUSION.search(text):
            row.rule = ""
    return row


def lines_of(text: str) -> Iterator[tuple[int, str]]:
    """Only real line ends count. Others, such as a vertical tab, could turn a comment into a target."""
    return enumerate(re.split(r"\r\n|\n|\r", text), start=1)


def decode(content: bytes) -> str:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ListError("The file is not UTF-8 text.") from None
    if "\0" in text:
        raise ListError("The file is not UTF-8 text.")
    return text


def read_typed(text: str, rule: str = "include") -> list[Row]:
    """Targets from the command line or typed in the terminal, separated by commas."""
    return [
        read_entry(number, part.strip(), rule)
        for number, line in lines_of(text)
        for part in line.split(",")
        if part.strip()
    ]


def read_file(content: bytes) -> Submission:
    """A text list with one entry per line, or the CSV with the eight columns."""
    text = decode(content)
    first = next((line for _, line in lines_of(text) if line.strip() and not line.startswith("#")), "")
    words = {word.strip(' "').lower() for word in re.split(r"[,;\t]", first)}
    if words >= {"value", "rule", "kind", "target_id"}:
        submission = read_csv(text)
    elif len(words & WORDS_OF_A_HEADER) > 1:
        raise ListError(f"The file looks like a table with other columns. Use these: {','.join(COLUMNS)}")
    else:
        submission = read_lines(text)
    if not submission.rows:
        raise ListError("The file contains no targets.")
    return submission


def read_lines(text: str, rule: str = "include") -> Submission:
    submission = Submission([])
    for number, line in lines_of(text):
        entry, comment = (re.split(r"(?:^|\s)#", line, maxsplit=1) + [""])[:2]
        rows = [read_entry(number, part.strip(), rule) for part in entry.split(",") if part.strip()]
        mixed = len(rows) > 1 and any(row.outcome for row in rows)
        if mixed or any(";" in row.text or len(row.text.split()) > 1 for row in rows):
            reason = "mixes a target with other words. It could be an exclusion"
            rows = [Row(number, entry.strip(), rule="", outcome="invalid", reason=reason)]
        submission.rows += rows
        submission.mentions += mentions_in(comment, number, rule == "exclude")
    return submission


def mentions_in(comment: str, line: int, in_exclusions: bool = False) -> list[Mention]:
    """Every address, span, range and name in a comment, also in a form that kudo would not accept as an entry."""
    found: dict[str, tuple[Network, ...]] = {}
    for first, prefix, last in IPV4_IN_TEXT.findall(comment):
        text = f"{first}/{prefix}" if prefix else f"{first}-{last}" if last else first
        found[text] = tuple(networks_of(first, prefix, last))
    for run in IPV6_IN_TEXT.findall(comment):
        groups = run.split(":")
        # In vendor:2001:db8::5 the address starts later. It has at most 8 groups, and 9 with an empty one at its end
        for start in range(max(0, len(groups) - 9), len(groups) - 2):
            with contextlib.suppress(ValueError):
                text = ":".join(groups[start:])
                found[text] = (ipaddress.ip_network(text, strict=False),)
    for word in NAME_IN_TEXT.findall(comment):
        with contextlib.suppress(EntryError):
            target = check_entry(word)
            if target.kind == "name":
                found[target.value] = ()
    leaves_out = bool(LOOKS_LIKE_AN_EXCLUSION.search(comment.strip()))
    return [
        Mention(line, text, networks, in_exclusions, leaves_out)
        for text, networks in found.items()
        if networks or "." in text
    ]


def networks_of(first: str, prefix: str, last: str) -> Iterator[Network]:
    with contextlib.suppress(ValueError):
        if last:
            start = ipaddress.IPv4Address(first)
            end = ipaddress.IPv4Address(last if "." in last else f"{first.rpartition('.')[0]}.{last}")
            yield from ipaddress.summarize_address_range(min(start, end), max(start, end))
        else:
            yield ipaddress.ip_network(f"{first}/{prefix or 32}", strict=False)


def read_csv(text: str) -> Submission:
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    rows: list[Row] = []
    header: list[str] = []
    names: dict[str, set[str]] = {"engagement_id": set(), "scope_revision": set()}
    mentions: list[Mention] = []
    end = 0
    try:
        for fields in reader:
            line, end = end + 1, reader.line_num  # a quoted text can go over several lines
            if not any(part.strip() for part in fields):
                continue
            if fields[0].lstrip().startswith("#"):
                mentions += mentions_in(" ".join(fields), line)
                if any(part.strip().lower() == "exclude" for part in fields):
                    reason = "is an exclusion that was switched off. Delete the row, or remove the #"
                    rows.append(Row(line, ",".join(fields), rule="", outcome="invalid", reason=reason))
                continue
            if not header:
                header = [part.strip().lower() for part in fields]
                if sorted(header) != sorted(COLUMNS):
                    raise ListError(f"The table has other columns. Use these: {','.join(COLUMNS)}")
                continue
            if len(fields) != len(header):
                reason = f"has {len(fields)} columns instead of {len(header)}. A text with a comma needs quotes"
                rows.append(Row(line, ",".join(fields), rule="", outcome="invalid", reason=reason))
                continue
            record = {name: " ".join(value.split()) for name, value in zip(header, fields, strict=True)}
            rows.append(read_record(line, record))
            for name, found in names.items():
                found.update(filter(None, [record[name]]))
    except csv.Error as error:
        raise ListError(f"Line {reader.line_num}: a quote is open or in the wrong place ({error}).") from None
    for name, found in names.items():
        if len(found) > 1:
            raise ListError(f"The file names more than one {name.replace('_', ' ')}. Use one file for each.")
    return Submission(rows, *("".join(found) for found in names.values()), mentions)


def read_record(line: int, record: dict[str, str]) -> Row:
    rule, kind = record["rule"].lower(), record["kind"].lower()
    row = Row(
        line,
        record["value"],
        rule if rule in ("include", "exclude") else "",
        target_id=record["target_id"],
        owner=record["owner"],
        viewpoint=record["viewpoint"].lower(),
    )
    try:
        target = check_entry(row.text, row.rule)
        row.kind, row.value = target.kind, target.value
    except EntryError as error:
        row.settle("invalid", str(error))
        return row
    if not row.rule:
        row.settle("invalid", "has a rule that is not include or exclude")
    elif KINDS.get(kind) != row.kind:
        row.settle("invalid", f"does not fit its kind, {shown(kind, 20) or 'which is empty'}")
    elif row.is_name:
        row.kind = kind
    return row


# --- deciding what may be scanned


class Sites:
    """Under which names the services of an address are tested. Each name can have its own certificate and website."""

    def __init__(self, scope: Scope):
        rows = [row for row in scope.rows if row.outcome == "assigned"]
        self.listed = [part for row in rows if not row.is_name for part in scope.parts_of(row)]
        self.names: dict[str, set[str]] = {}
        for row in rows:
            for address in row.addresses if row.is_name else ():
                self.names.setdefault(address, set()).add(row.value)

    def of(self, address: str) -> list[str]:
        """Empty text: the address without a name. It is tested if it is listed itself, or if no name leads to it."""
        ip, names = ipaddress.ip_address(address), sorted(self.names.get(address, ()))
        return ([""] if not names or any(ip in network for network in self.listed) else []) + names


def subtract(network: Network, exclusions: list[Network]) -> list[Network]:
    """The parts of a range that are left without the exclusions."""
    left = [network]
    for exclusion in exclusions:
        if exclusion.version != network.version or not exclusion.overlaps(network):
            continue
        parts: list[Network] = []
        for part in left:
            if exclusion.subnet_of(part):
                parts += part.address_exclude(exclusion)
            elif not part.subnet_of(exclusion):
                parts.append(part)
        left = parts
    return sorted(left)


class SavedApproval(Protocol):
    """The part of an approval that matters here: what each excluded name pointed to when it was confirmed."""

    excluded_names: dict[str, list[str]]


@dataclass
class Scope:
    """All rows with their outcome, and the exclusions. Built once per run, so every tool sees the same addresses."""

    rows: list[Row]
    viewpoint: str
    exclusions: list[Network] = field(default_factory=list)
    dns_state: str = ""  # direct, redirected or invents. Empty: there was no name to look up
    blockers: list[str] = field(default_factory=list)  # reasons why nothing may be scanned
    doubts: list[str] = field(default_factory=list)  # things that the engineer must look at
    mentions: list[Mention] = field(default_factory=list)

    @classmethod
    def build(
        cls,
        rows: list[Row],
        viewpoint: str,
        dns: Resolver,
        providers: Providers,
        names_confirmed: bool = False,
        mentions: list[Mention] | None = None,
        approved: SavedApproval | None = None,
    ) -> Scope:
        scope = cls(rows, viewpoint, mentions=mentions or [])
        if any(row.is_name for row in rows) or any(not mention.networks for mention in scope.mentions):
            scope.dns_state = dns_state(dns)
        trusted = scope.dns_state in ("", "direct") or (
            scope.dns_state == "redirected" and (names_confirmed or approved is not None)
        )
        scope.sort_out()
        scope.look_up_mentions(dns, trusted)
        scope.look_up(dns)
        scope.apply_exclusions(trusted, approved.excluded_names if approved else {})
        for row in rows:
            row.provider = next(filter(None, map(providers.find, row.addresses)), "")
        scope.number()
        scope.find_blockers()
        return scope

    def to_dict(self) -> dict[str, object]:
        """What a later step needs, with the addresses that were found at the start."""
        return {
            "viewpoint": self.viewpoint,
            "dns_state": self.dns_state,
            "exclusions": [str(network) for network in self.exclusions],
            "rows": [vars(row) for row in self.rows],
        }

    @classmethod
    def from_dict(cls, data: dict) -> Scope:
        exclusions = [ipaddress.ip_network(text) for text in data["exclusions"]]
        return cls([Row(**row) for row in data["rows"]], data["viewpoint"], exclusions, data["dns_state"])

    def open_rows(self, rule: str) -> list[Row]:
        return [row for row in self.rows if row.rule == rule and not row.outcome]

    def sort_out(self) -> None:
        """Other viewpoints, duplicates and contradictions within the list. Exclusions count for every viewpoint."""
        for row in self.open_rows("include"):
            if row.viewpoint and row.viewpoint != self.viewpoint:
                row.settle("other-viewpoint", f"is for the viewpoint {shown(row.viewpoint, 20)}")
            elif not row.is_name and (why := why_not(ipaddress.ip_network(row.value), self.viewpoint)):
                row.settle("held", why)
        values_of_id: dict[str, set[str]] = {}
        for row in self.rows:
            if row.target_id and row.value:
                values_of_id.setdefault(row.target_id, set()).add(row.value)
        for row in self.open_rows("include"):
            if len(values_of_id.get(row.target_id, ())) > 1:
                row.settle("held", f"the ID {shown(row.target_id, 20)} is used for different targets")
        first: dict[tuple[str, str], Row] = {}
        for row in self.open_rows("include") + self.open_rows("exclude"):
            other = first.setdefault((row.rule, row.value), row)
            if other is row:
                continue
            if row.rule == "include" and other.owner != row.owner:
                for one in (other, row):
                    one.settle("held", f"has two owners, see lines {other.line} and {row.line}")
            else:
                row.settle("duplicate", f"same as line {other.line}")

    def look_up_mentions(self, dns: Resolver, trusted: bool) -> None:
        names = sorted({mention.text for mention in self.mentions if not mention.networks})
        found = ask_many(lambda name: addresses_of(name, dns), names)
        for index, mention in enumerate(self.mentions):
            if mention.text not in found:
                continue
            state, addresses = found[mention.text]
            self.mentions[index] = replace(mention, networks=tuple(map(ipaddress.ip_network, addresses)))
            if (state == "dns-failed" or not trusted) and not self.target_beside(mention):
                self.doubts.append(
                    f"Line {mention.line} names {mention.text} in a comment. Its address is not "
                    "certain, so it could belong to a target that should be left out."
                )

    def look_up(self, dns: Resolver) -> None:
        wanted = self.open_rows("include") + self.open_rows("exclude")
        found = ask_many(lambda name: addresses_of(name, dns), sorted({row.value for row in wanted if row.is_name}))
        # Some DNS servers give out other addresses every time. For an excluded name, every one of them counts, and so
        # does every question without an answer
        excluded = sorted({row.value for row in wanted if row.is_name and row.rule == "exclude"})
        for _ in range(ASK_AGAIN):
            for name, (state, addresses) in ask_many(lambda name: addresses_of(name, dns), excluded).items():
                every = sorted({*found[name][1], *addresses})
                failed = "dns-failed" in (found[name][0], state)
                found[name] = "dns-failed" if failed else state if addresses else found[name][0], every
        zones = ask_many(lambda name: dns.ask(name, "SOA"), sorted({row.value for row in wanted if row.kind == "name"}))
        for row in wanted:
            if row.kind == "address":
                row.addresses = [row.value]
            if not row.is_name:
                continue
            if row.kind == "name":
                zone = zones[row.value]
                has_a_zone = any(record.rtype == "SOA" and record.owner == row.value for record in zone.records)
                row.kind = "domain" if has_a_zone or zone.status not in ("NOERROR", "NXDOMAIN") else "hostname"
            state, row.addresses = found[row.value]
            row.reason = {"dns-failed": NO_DNS_ANSWER, "no-address": "has no address"}.get(state, "")
            if row.rule == "include":
                whys = {address: why_not(ipaddress.ip_network(address), self.viewpoint) for address in row.addresses}
                row.unscanned = [address for address, why in whys.items() if why]
                row.addresses = [address for address, why in whys.items() if not why]
                if row.unscanned:
                    row.reason = "; ".join(f"{address} is left out: it {whys[address]}" for address in row.unscanned)

    def apply_exclusions(self, trusted: bool, known: dict[str, list[str]]) -> None:
        """trusted: whether the network can be believed about names. known: addresses of excluded names until now."""
        names = [row.value for row in self.open_rows("exclude") if row.is_name]
        for row in self.open_rows("exclude"):
            values = [row.value] if row.kind == "range" else [*row.addresses, *known.get(row.value, [])]
            self.exclusions += map(ipaddress.ip_network, dict.fromkeys(values))
            if row.is_name and not values and row.reason != NO_DNS_ANSWER:
                self.doubts.append(
                    f"The excluded name {row.value} has no address, so nothing is left out for it. It "
                    "could be a typing error."
                )
            if row.is_name and (row.reason == NO_DNS_ANSWER or not trusted):
                why = "this network redirects DNS" if row.reason != NO_DNS_ANSWER else NO_DNS_ANSWER
                self.blockers.append(
                    f"The address of the excluded name {row.value} is not certain, because {why}. "
                    "Confirm it, or add the address to the exclusions."
                )
            row.settle("exclusion", row.reason)
        for row in self.open_rows("include"):
            above = next((name for name in names if row.is_name and row.value.endswith("." + name)), None)
            bad = next(filter(self.is_excluded, row.addresses), None)
            left = sum(part.num_addresses for part in self.parts_of(row))
            if row.value in names or (bad and not row.is_name):
                row.settle("excluded", "is excluded")
            elif bad:
                row.settle("excluded", f"points to the excluded address {bad}")
            elif row.kind == "range" and not left:
                row.settle("excluded", "all its addresses are excluded")
            elif above:
                row.settle("held", f"is below the excluded name {above}. Decide whether it is excluded too")
            elif row.is_name and not trusted:
                row.settle(
                    "held",
                    {
                        "redirected": "this network redirects DNS. Confirm the address of the name first",
                        "invents": "this network answers even for names that do not exist. Use the address instead",
                    }[self.dns_state],
                )
            elif row.kind == "range":
                gone = ipaddress.ip_network(row.value).num_addresses - left
                row.settle("assigned", f"without {gone} excluded address{'' if gone == 1 else 'es'}" if gone else "")
            else:
                row.settle("assigned", row.reason)

    def number(self) -> None:
        taken = {row.target_id for row in self.rows}
        for rule, letter in (("include", "T"), ("exclude", "X")):
            free = (new for number in range(1, 1_000_000) if (new := f"{letter}{number:03}") not in taken)
            given: dict[str, str] = {}
            for row in self.rows:
                if row.rule == rule and row.value and not row.target_id:
                    row.target_id = given.get(row.value) or next(free)
                    given[row.value] = row.target_id

    def find_blockers(self) -> None:
        found = [
            f"An exclusion in line {row.line} cannot be read: {shown(row.text)} {row.reason}."
            for row in self.rows
            if row.outcome == "invalid" and row.rule != "include"
        ]
        if not any(row.outcome == "assigned" for row in self.rows):
            found.append("There is nothing to scan: no entry is assigned.")
        found += [
            f"Line {mention.line} of the {'exclusions' if mention.in_exclusions else 'targets'} names "
            f"{mention.text} in a comment, and this list would scan it. To leave it out, exclude it. Otherwise "
            "delete the comment."
            for mention in self.mentions
            if self.would_scan(mention)
        ]
        self.blockers += [reason for reason in found if reason not in self.blockers]

    def target_beside(self, mention: Mention) -> Row | None:
        """The one target that a comment on the same line describes, as in: 192.0.2.10 # www.example.org"""
        rows = [
            row for row in self.rows if row.line == mention.line and (row.rule == "exclude") == mention.in_exclusions
        ]
        return rows[0] if len(rows) == 1 and rows[0].kind != "range" and not mention.leaves_out else None

    def would_scan(self, mention: Mention) -> bool:
        if beside := self.target_beside(mention):
            known = {beside.value, *beside.addresses}
            single = [str(network.network_address) for network in mention.networks if network.num_addresses == 1]
            if mention.text in known or (single and len(single) == len(mention.networks) and known.issuperset(single)):
                return False
        return any(row.value == mention.text for row in self.rows if row.outcome == "assigned") or any(
            network.version == other.version and network.overlaps(other)
            for network in self.networks()
            for other in mention.networks
        )

    def is_excluded(self, place: str) -> bool:
        """An address, or a range of which nothing is left."""
        if "/" in place:
            return not subtract(ipaddress.ip_network(place), self.exclusions)
        ip = ipaddress.ip_address(place)
        ip = getattr(ip, "ipv4_mapped", None) or ip  # ::ffff:192.0.2.1 is 192.0.2.1
        return any(ip in network for network in self.exclusions if network.version == ip.version)

    def parts_of(self, row: Row) -> list[Network]:
        values = [row.value] if row.kind == "range" else row.addresses
        return [part for value in values for part in subtract(ipaddress.ip_network(value), self.exclusions)]

    def networks(self) -> list[Network]:
        """Everything that may be scanned, without the exclusions and without overlaps."""
        parts = [part for row in self.rows if row.outcome == "assigned" for part in self.parts_of(row)]
        return [
            network
            for version in (4, 6)
            for network in ipaddress.collapse_addresses(part for part in parts if part.version == version)
        ]

    def addresses(self) -> list[str]:
        return [str(address) for network in self.networks() for address in network]

    def register_csv(self) -> str:
        columns = (
            "line",
            "text",
            "target_id",
            "kind",
            "value",
            "owner",
            "viewpoint",
            "rule",
            "outcome",
            "reason",
            "provider",
        )
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow([*columns, "addresses"])
        for row in self.rows:
            writer.writerow([*(safe_cell(str(getattr(row, name))) for name in columns), " ".join(row.addresses)])
        return out.getvalue()


def safe_cell(text: str) -> str:
    """A spreadsheet runs a cell that starts like a formula, so it gets a quote in front. In some countries, a semicolon
    starts a new cell, whatever stands around it. So there is none."""
    clean = "".join(c if c.isprintable() else "?" for c in text).replace(";", ",")
    return f"'{clean}" if clean.lstrip().startswith(("=", "+", "-", "@")) else clean
