"""Open ports and their services."""

from __future__ import annotations

import ipaddress
import itertools
import re
import time
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path
from xml.etree import ElementTree

from kudo.attempts import Attempt
from kudo.results import Results
from kudo.run import Run, commands_of

NAME = "nmap"
ALL_PORTS = 65_535
QUICK = "21,22,25,53,80,443,445,1433,2375,2379,3306,3389,5432,6379,6443,8080,8443,9200,11211,27017"
UDP = (
    "53,67,69,111,123,137,138,177,389,427,443,500,514,520,623,1194,1434,1604,1645,1701,1812,1900,2049,3283,3391,"
    "3478,3702,4500,5060,5093,5351,5353,5683,10001,10161,11211,17185,30718,47808,51820"
)
# Only the discovery message of SNMPv3. A normal scan of port 161 would try the password "public".
SNMP = (
    "303a020103300f02024a69020300ffe30401040201030410300e0400020100020100040004000400301204000400a00c020237f0020100"
    "0201003000"
)
SCRIPTS = (
    "banner,ssl-cert,redis-info,memcached-info,mongodb-info,mysql-info,ms-sql-info,cassandra-info,"
    "couchdb-databases,oracle-tns-version,db2-das-info,smb-protocols,smb2-security-mode,rdp-ntlm-info,rdp-enum-encryption,vnc-info,"
    "nfs-showmount,rpcinfo,ntp-info,dns-recursion,ipmi-version,telnet-encryption,ldap-rootdse,rsync-list-modules,"
    "iscsi-info,amqp-info,epmd-info"
)
SMB_SCRIPTS = "smb-protocols,smb2-security-mode"
SMB_PORTS = (445, 139)
PRINTERS = range(9100, 9108)  # a printer prints what it receives, so nothing is sent to these ports
COMMON = ["-Pn", "-n", "-v", "--reason"]
AGAIN = "again"  # the report about one port that is checked again
REST = 60  # seconds without probes, so that the connection table of a firewall can empty
MOST_OPEN = 1_000  # more open ports than that is a trap, or a firewall that answers for everybody
ANSWERS = ("open", "closed")
LOST = re.compile(r"^Warning: (\S+) giving up on port because retransmission cap hit", re.M)
PROOFS = {"rdp-enum-encryption": "SUCCESS"}  # what a script says if its service really answered
# What the scripts for Windows sharing say if the server answered. Everything else is an error
SMB_ANSWERS = {"smb-protocols": re.compile(r"\b[23][:.]\d|SMBv1"), "smb2-security-mode": re.compile(r"Message signing")}
Ranges = list[tuple[int, int]]


@dataclass
class Port:
    address: str
    number: int
    transport: str
    state: str  # open, closed, filtered or open|filtered
    name: str = ""  # only a guess from the port number, unless named is true
    probed: bool = False  # the service answered, and Nmap knows it
    tls: bool = False
    product: str = ""
    version: str = ""
    extra: str = ""
    cpes: tuple[str, ...] = ()
    scripts: dict[str, str] = field(default_factory=dict)
    disputed: bool = False  # open in the port scan, but silent in the service scan
    report: str = ""  # name of the report that shows the port, without its ending
    folder: Path | None = None  # of an earlier attempt, if only that one saw the port open

    @property
    def named(self) -> bool:
        return (self.probed and self.name not in ("", "tcpwrapped", "ssl")) or any(
            word in self.scripts.get(script, "") for script, word in PROOFS.items()
        )

    @property
    def text(self) -> str:
        return f"{self.number}/{self.transport}"

    def answer(self, script: str) -> str:
        """What a script for Windows sharing found out. An error text is no answer."""
        text = self.scripts.get(script, "")
        return text if SMB_ANSWERS[script].search(text) else ""


@dataclass
class Host:
    address: str
    folder: Path | None = None  # of the attempt with the reports
    status: dict[str, str] = field(default_factory=lambda: {"tcp": "missing", "udp": "missing"})
    ports: dict[tuple[str, int], Port] = field(default_factory=dict)
    counts: dict[str, Counter] = field(default_factory=lambda: {"tcp": Counter(), "udp": Counter()})
    asked: dict[str, int] = field(default_factory=lambda: {"tcp": 0, "udp": 0})  # number of ports
    rest: list[tuple[str, str, Ranges]] = field(default_factory=list)  # transport, state: ports that are not listed
    lost: bool = False  # many probes got no answer, and the slow recheck did not run
    blocked: bool = False  # ports that had answered are silent when they are asked again
    elsewhere: set[int] = field(default_factory=set)  # TCP ports that another tool could name
    websites: set[int] = field(default_factory=set)  # TCP ports that Nmap could not name, and that speak HTTP

    def open(self, transport: str) -> Iterable[Port]:
        """In order. Of a host that answers on every port, only the well-known ones."""
        ports = [port for key, port in sorted(self.ports.items()) if key[0] == transport and port.state == "open"]
        return (port for port in ports if len(ports) <= MOST_OPEN or str(port.number) in QUICK.split(","))

    def state(self, transport: str, number: int) -> str:
        """What Nmap said about one port. Empty: nobody asked."""
        if port := self.ports.get((transport, number)):
            return port.state
        for kind, state, ranges in self.rest:
            if kind == transport and any(first <= number <= last for first, last in ranges):
                return state
        return ""

    def silent(self, transport: str) -> int:
        """The number of ports without an answer."""
        return sum(number for state, number in self.counts[transport].items() if state not in ANSWERS)

    def some(self, states: Iterable[str], most: int) -> list[int]:
        """Some TCP ports with one of these states, spread over all of them."""
        ranges = [(n, n) for (kind, n), port in sorted(self.ports.items()) if kind == "tcp" and port.state in states]
        ranges += [one for kind, state, rest in self.rest if kind == "tcp" and state in states for one in rest]
        total, found, before = sum(last - first + 1 for first, last in ranges), [], 0
        number = min(most, total)
        wanted = {round(place * (total - 1) / max(1, number - 1)) for place in range(number)}
        for first, last in ranges:
            found += [first + place - before for place in wanted if before <= place <= before + last - first]
            before += last - first + 1
        return sorted(found)

    def compare(self, again: Host) -> None:
        """again: what some of the ports said when they were asked a second time."""
        asked = [number for kind, number in again.ports if kind == "tcp"]
        asked += [number for _, _, ranges in again.rest for first, last in ranges for number in range(first, last + 1)]
        answered = [number for number in asked if self.state("tcp", number) in ANSWERS]
        self.blocked = bool(answered) and not any(again.state("tcp", number) in ANSWERS for number in answered)
        self.lost |= any(again.state("tcp", number) in ANSWERS for number in asked if number not in answered)

    def unnamed(self) -> list[Port]:
        return [port for port in self.open("tcp") if not port.named and port.number not in self.elsewhere]

    def open_question(self) -> str:
        """Why another service could still be there. Empty if everything is known."""
        if self.status["tcp"] != "assessed":
            return {
                "no-answer": "The host gave no answer on any port.",
                "unreachable": "The host was not reachable.",
                "timed-out": "Nmap gave up on the host.",
            }.get(self.status["tcp"], "The port scan has no result.")
        if self.asked["tcp"] < ALL_PORTS:
            return f"Only {self.asked['tcp']:,} of {ALL_PORTS:,} ports were scanned."
        if self.blocked:
            return f"The host stopped answering during the scan, so {self.silent('tcp'):,} ports are not known."
        if self.lost:
            return "Many probes were lost, and the slow repetition did not finish."
        if (number := self.counts["tcp"]["open"]) > MOST_OPEN:
            return f"The host shows {number:,} open ports, so something answers for all of them. Only some were tested."
        unnamed = self.unnamed()
        names = ", ".join(port.text for port in unnamed if port.number not in self.websites)
        web = ", ".join(port.text for port in unnamed if port.number in self.websites)
        texts = [f"The service behind {names} is not known."] if names else []
        texts += [f"The program behind {web} is not known, only that it speaks HTTP."] if web else []
        return " ".join(texts)


# --- commands


def collect(run: Run) -> None:
    attempt = run.attempt(NAME)
    for version in (4, 6):
        networks = [network for network in run.scope.networks() if network.version == version]
        if networks and not run.stop.is_set():
            scan(run, attempt, version, networks)
    run.finish(attempt, version_of(attempt.folder))


def judge(run: Run, facts: object) -> None:
    """The checks for ports and services need the other tools too. They are in services.py."""


def scan(run: Run, attempt: Attempt, version: int, networks: list) -> None:
    prefix, family = ("v6-", ["-6"]) if version == 6 else ("", [])
    hosts = sum(network.num_addresses for network in networks)
    exclusions = [network for network in run.scope.exclusions if network.version == version]
    attempt.write(f"{prefix}targets.txt", "".join(f"{network}\n" for network in networks))
    attempt.write(f"{prefix}exclude.txt", "".join(f"{network}\n" for network in exclusions))
    left_out = ["--excludefile", f"{prefix}exclude.txt"]
    targets = ["--unique", "-iL", f"{prefix}targets.txt"]

    def nmap(name: str, options: list[str], timeout: float) -> None:
        """File names are relative, so that the command in the report shows no folder of this machine."""
        run.command(
            attempt,
            prefix + name,
            ["nmap", *family, *options, *left_out, "-oA", prefix + name],
            timeout,
            env={"NMAP_PRIVILEGED": "1"},
            cwd=attempt.restricted,
        )

    ports = 20 if run.settings.quick else ALL_PORTS
    nmap(
        "tcp",
        [
            "-sS",
            *COMMON,
            "-p",
            QUICK if run.settings.quick else "-",
            "--min-rate",
            "2000",
            "--stats-every",
            "60s",
            *targets,
        ],
        900 + 10 * hosts * ports / 2_000,
    )
    if f"{prefix}tcp" not in attempt.taken_over:  # these results belong to the port scan before
        later = ("tcp-recheck-", "tcp-control", "services", "smb")
        run.give_back(
            attempt, [name for name in attempt.taken_over if name.startswith(tuple(prefix + x for x in later))]
        )

    def ask_again(name: str, hosts: Iterable[Host]) -> None:
        """A host that has stopped answering looks like one with a firewall. So some ports are asked again, slowly."""

        def ask(host: Host) -> None:
            numbers = {*host.some(("open",), 2), *host.some(("closed",), 3)}
            numbers |= {*host.some({kind for kind in host.counts["tcp"] if kind not in ANSWERS}, 25)}
            options = ["-sS", *COMMON, "--max-rate", "20", "-p", ",".join(map(str, sorted(numbers))), host.address]
            nmap(f"{name}-{host.address.replace(':', '_')}", options, 300)

        run.parallel(ask, [one for one in hosts if one.status["tcp"] == "assessed" and one.silent("tcp")], workers=8)

    ask_again("tcp-control", read_reports(attempt.folder, prefix).values())
    ended = time.monotonic()
    # One probe in 1.1 seconds for each host, because targets limit their answers
    nmap(
        "udp",
        [
            "-sU",
            "-sV",
            "--version-intensity",
            "0",
            *COMMON,
            "--scan-delay",
            "1100ms",
            "--stats-every",
            "60s",
            "-p",
            UDP,
            *targets,
        ],
        1_800 + 30 * hosts,
    )
    nmap("snmp", ["-sU", *COMMON, "-p", "161", "--script", "snmp-info", "--data", SNMP, *targets], 600 + 10 * hosts)

    found = read_reports(attempt.folder, prefix)
    lost = [host for host in found.values() if host.lost or host.blocked]
    if lost:
        run.pause(REST - (time.monotonic() - ended), "the target may have dropped probes", NAME)
    for number, host in enumerate(lost, start=1):
        again = filtered_ports(attempt, prefix, host)
        nmap(
            f"tcp-recheck-{number}",
            ["-sS", *COMMON, "--max-rate", "200", "-p", again, host.address],
            900 + ports / 200 * 10,
        )
    if lost:
        ask_again("tcp-control2", [host for host in read_reports(attempt.folder, prefix).values() if host in lost])
        ended = time.monotonic()

    found = read_reports(attempt.folder, prefix)
    open_ports = sorted({port.number for host in found.values() for port in host.open("tcp")})
    addresses = [address for address, host in found.items() if any(host.open("tcp"))]
    if not open_ports or run.stop.is_set():
        return
    if ports == ALL_PORTS:
        run.pause(REST - (time.monotonic() - ended), "the port scan is over", NAME)
    attempt.write(f"{prefix}open-hosts.txt", "".join(f"{address}\n" for address in addresses))
    nmap(
        "services",
        [
            "-sS",
            "-sV",
            *COMMON,
            "--open",
            "-p",
            shortened(open_ports),
            "--exclude-ports",
            "9100-9107",
            "--script-timeout",
            "2m",
            "--script",
            SCRIPTS,
            "-iL",
            f"{prefix}open-hosts.txt",
        ],
        900 + 60 * len(open_ports) + 60 * len(addresses),
    )
    silent = [
        host.address
        for host in read_reports(attempt.folder, prefix).values()
        if (port := sharing_port(host)) and not all(map(port.answer, SMB_ANSWERS))
    ]
    if silent:
        nmap(
            "smb",
            ["-sS", "-sV", *COMMON, "--open", "-p", "139,445", "--script", SMB_SCRIPTS, *silent],
            300 + 60 * len(silent),
        )


def check_again(run: Run) -> Host:
    """One port, with everything that the service scan asks. A printer port is only looked at."""
    place, attempt = run.only, run.attempt(NAME)
    family = ["-6"] if ":" in place.address else []
    options = ["-sU", "-sV", "--version-intensity", "0"] if place.transport == "udp" else ["-sS", "-sV"]
    options += ["--script-timeout", "2m", "--script", SCRIPTS]
    if place.transport == "udp" and place.port == 161:  # a normal probe would send the password "public"
        options = ["-sU", "--script", "snmp-info", "--data", SNMP]
    if place.transport == "tcp" and place.port in PRINTERS:
        options = ["-sS"]
    argv = ["nmap", *family, *options, *COMMON, "-p", str(place.port), place.address, "-oA", AGAIN]
    run.command(attempt, AGAIN, argv, 900, env={"NMAP_PRIVILEGED": "1"}, cwd=attempt.restricted)
    run.finish(attempt, version_of(attempt.folder))
    host = Host(place.address, attempt.folder)
    for element in hosts_in(attempt.restricted / f"{AGAIN}.xml"):
        read_ports(host, element, place.transport, AGAIN)
        if place.transport == "tcp":
            add_services(host, element, AGAIN)
        host.asked[place.transport] = 1
        host.status[place.transport] = status_of(element, host.counts[place.transport])
    return host


def ranges_of(text: str) -> Ranges:
    """1-20,80 as pairs of the first and the last port."""
    pairs = [part.partition("-") for part in text.split(",") if part]
    return [(int(first), int(last or first)) for first, _, last in pairs]


def shortened(numbers: Iterable[int]) -> str:
    """1,2,3,80 as 1-3,80. Linux refuses an argument with more than 131,072 characters."""
    groups: list[list[int]] = []
    for number in sorted(numbers):
        if groups and number == groups[-1][1] + 1:
            groups[-1][1] = number
        else:
            groups.append([number, number])
    return ",".join(str(first) if first == last else f"{first}-{last}" for first, last in groups)


def filtered_ports(attempt: Attempt, prefix: str, host: Host) -> str:
    """The ports without an answer, as Nmap lists them."""
    for element in hosts_in(attempt.restricted / f"{prefix}tcp.xml"):
        if address_of(element) == host.address:
            rows = element.iterfind("ports/extraports[@state='filtered']/extrareasons")
            single = [
                port.get("portid")
                for port in element.iterfind("ports/port")
                if port.find("state").get("state") == "filtered"
            ]
            return ",".join([row.get("ports") for row in rows if row.get("ports")] + single)
    return "-"


def version_of(folder: Path) -> str:
    for path in sorted((folder / "restricted").glob("*.xml")):
        start = path.read_text(encoding="utf-8", errors="replace")[:4_000]
        if found := re.search(r'<nmaprun [^>]*\bversion="([^"]+)"', start):
            return found[1]
    return ""


# --- reading


def read(folders: list[Path], addresses: list[str]) -> dict[str, Host]:
    """All hosts that should be there. The newest attempt with a result for a host counts. A port that an earlier one
    saw open stays, until a later one sees it closed."""
    hosts = {address: Host(address) for address in addresses}
    for folder in folders:
        for prefix in ("", "v6-"):
            for address, host in read_reports(folder, prefix).items():
                better = host.status["tcp"] == "assessed" or hosts.get(address, host).status["tcp"] != "assessed"
                if address in hosts and better:
                    for port in [*hosts[address].open("tcp"), *hosts[address].open("udp")]:
                        if host.state(port.transport, port.number) not in ANSWERS:
                            earlier = port.folder or hosts[address].folder
                            host.ports[port.transport, port.number] = replace(port, folder=earlier, disputed=True)
                    hosts[address] = host
    return hosts


def read_reports(folder: Path, prefix: str) -> dict[str, Host]:
    """The hosts of one attempt, for IPv4 without a prefix or for IPv6 with it."""
    restricted = folder / "restricted"
    hosts: dict[str, Host] = {}
    for name, transport in (("tcp", "tcp"), ("udp", "udp"), ("snmp", "udp")):
        path = restricted / f"{prefix}{name}.xml"
        number = ports_asked(path)
        for element in hosts_in(path):
            address = address_of(element)
            host = hosts.setdefault(address, Host(address, folder))
            read_ports(host, element, transport, prefix + name)
            host.asked[transport] += number
            if name != "snmp" or host.status["udp"] == "missing":
                host.status[transport] = status_of(element, host.counts[transport])

    log = restricted / f"{prefix}tcp.out"
    for address in set(LOST.findall(log.read_text(encoding="utf-8", errors="replace"))) if log.is_file() else ():
        if address in hosts:
            hosts[address].lost = True
    controls(hosts, restricted, f"{prefix}tcp-control-")
    for path in sorted(restricted.glob(f"{prefix}tcp-recheck-*.xml")):
        for element in hosts_in(path):
            if host := hosts.get(address_of(element)):
                before = host.counts["tcp"]
                host.counts["tcp"] = Counter({state: number for state, number in before.items() if state != "filtered"})
                host.rest = [one for one in host.rest if one[:2] != ("tcp", "filtered")]
                read_ports(host, element, "tcp", path.stem)
                host.lost = False
    controls(hosts, restricted, f"{prefix}tcp-control2-")

    seen_again: set[tuple[str, int]] = set()
    for name in ("services", "smb"):
        for element in hosts_in(restricted / f"{prefix}{name}.xml"):
            if host := hosts.get(address_of(element)):
                seen_again |= {(host.address, port.number) for port in add_services(host, element, prefix + name)}
    if (restricted / f"{prefix}services.xml").is_file():
        for host in hosts.values():
            for port in host.open("tcp"):
                port.disputed = (host.address, port.number) not in seen_again and port.number not in PRINTERS
    return hosts


def controls(hosts: dict[str, Host], restricted: Path, name: str) -> None:
    for path in sorted(restricted.glob(f"{name}*.xml")):
        for element in hosts_in(path):
            if host := hosts.get(address_of(element)):
                again = Host(host.address)
                read_ports(again, element, "tcp", path.stem)
                host.compare(again)


def hosts_in(path: Path) -> Iterable[ElementTree.Element]:
    """Every complete host of a report. A report that was cut off keeps the hosts before the cut."""
    if not path.is_file() or b"<!ENTITY" in path.read_bytes():  # Nmap writes none, and they could fill the memory
        return
    try:
        for _, element in ElementTree.iterparse(path):  # noqa: S314 - entities are refused above
            if element.tag == "host" and element.find("address") is not None:
                yield element
                element.clear()
    except ElementTree.ParseError:
        return


def ports_asked(path: Path) -> int:
    found = re.search(rb'<scaninfo [^>]*numservices="(\d+)"', path.read_bytes()[:20_000]) if path.is_file() else None
    return int(found[1]) if found else 0


def address_of(element: ElementTree.Element) -> str:
    address = next(entry.get("addr") for entry in element.iterfind("address") if entry.get("addrtype") != "mac")
    return str(ipaddress.ip_address(address))


def status_of(element: ElementTree.Element, counts: Counter) -> str:
    if element.get("timedout") == "true":
        return "timed-out"
    if element.find("status").get("state") != "up":
        return "unreachable"
    return "assessed" if counts["open"] + counts["closed"] else "no-answer"


def read_ports(host: Host, element: ElementTree.Element, transport: str, report: str) -> None:
    for rest in element.iterfind("ports/extraports"):
        host.counts[transport][rest.get("state")] += int(rest.get("count"))
        listed = [one for reason in rest.iterfind("extrareasons") for one in ranges_of(reason.get("ports") or "")]
        host.rest.append((transport, rest.get("state"), listed))
    for entry in element.iterfind("ports/port"):
        port = port_of(host.address, entry, report)
        host.counts[transport][port.state] += 1
        if port.state == "open" or (transport, port.number) not in host.ports:
            host.ports[transport, port.number] = port


# The script mongodb-info writes the version behind the name. The field for it still has the guess from before, such as
# 6.1 or later. For Cassandra, a script writes the version of its interface there, which is another number
VERSION_IN_THE_NAME = re.compile(r"(MongoDB) (\d[\w.+-]*)")


def port_of(address: str, entry: ElementTree.Element, report: str) -> Port:
    service = entry.find("service")
    about = service.attrib if service is not None else {}
    name, product, version = (about.get(key, "") for key in ("name", "product", "version"))
    if match := VERSION_IN_THE_NAME.fullmatch(product):
        product, version = match.groups()
    return Port(
        address,
        int(entry.get("portid")),
        entry.get("protocol"),
        entry.find("state").get("state"),
        name.removeprefix("ssl/"),
        about.get("method") == "probed",
        about.get("tunnel") == "ssl" or name.startswith("ssl/"),
        product,
        version,
        about.get("extrainfo", ""),
        tuple(cpe.text for cpe in service.iterfind("cpe")) if service is not None else (),
        {script.get("id"): script.get("output", "") for script in entry.iterfind("script")},
        report=report,
    )


def add_services(host: Host, element: ElementTree.Element, report: str) -> list[Port]:
    """Adds what the service scan found out. Returns the ports that answered it."""
    answered = []
    for entry in element.iterfind("ports/port"):
        port, before = port_of(host.address, entry, report), host.ports.get(("tcp", int(entry.get("portid"))))
        if port.state != "open":
            continue
        if before and before.named and not port.named:
            port = replace(before, scripts={**before.scripts, **port.scripts})
        elif before:
            port.scripts = {**before.scripts, **port.scripts}
        host.ports["tcp", port.number] = port
        answered.append(port)
    whole = {script.get("id"): script.get("output", "") for script in element.iterfind("hostscript/script")}
    if whole and (port := sharing_port(host)):
        port.scripts.update(whole)
    return answered


def sharing_port(host: Host) -> Port | None:
    return next(
        (
            host.ports["tcp", number]
            for number in SMB_PORTS
            if ("tcp", number) in host.ports and host.ports["tcp", number].state == "open"
        ),
        None,
    )


# --- evidence


class Proofs:
    """Finds the lines of Nmap's own report that show something."""

    def __init__(self, results: Results, folder: Path):
        self.results, self.folder, self.source = results, folder / "restricted", f"{NAME}/{folder.name}"
        self.commands = {command.name: command for command in commands_of(folder)}
        self.pages: dict[str, dict[str, tuple[int, list[str]]]] = {}

    def port(self, port: Port) -> str:
        """The row of the port, with what the scripts said about it."""
        first, lines = self.section(port.report, port.address)
        for index, line in enumerate(lines):
            if line.startswith(f"{port.text} "):
                rest = [text for text in lines[index + 1 :] if not text.startswith("| -----BEGIN")]
                block = [line, *list(itertools.takewhile(lambda text: text.startswith("|"), rest))[:25]]
                if "smb" in "".join(port.scripts):  # Nmap prints these below all ports
                    block += [text for text in lines[index:] if text.startswith("|") and text not in block][:25]
                return self.save(port.report, ".nmap", first + index, "\n".join(block))
        return self.from_xml(port.report, port.address, f'portid="{port.number}"')

    def host(self, host: Host, transport: str = "tcp") -> str:
        """The head of the host's section, with the number of ports that are not listed."""
        report = ("v6-" if ":" in host.address else "") + transport
        if (self.folder / f"{AGAIN}.xml").is_file():
            report = AGAIN
        first, lines = self.section(report, host.address)
        if lines:
            return self.save(report, ".nmap", first, "\n".join(lines[:4]))
        return self.from_xml(report, host.address, "<address")

    def section(self, report: str, address: str) -> tuple[int, list[str]]:
        """The number of the first line, and all lines about one host."""
        if report not in self.pages:
            pages, current = {}, None
            path = self.folder / f"{report}.nmap"
            text = path.read_text(encoding="utf-8", errors="backslashreplace") if path.is_file() else ""
            for number, line in enumerate(text.split("\n"), start=1):
                if line.startswith("Nmap scan report for "):
                    current = pages.setdefault(line.split()[4].strip("()"), (number, []))
                if current:
                    current[1].append(line)
            self.pages[report] = pages
        return self.pages[report].get(address, (0, []))

    def from_xml(self, report: str, address: str, word: str) -> str:
        path, here = self.folder / f"{report}.xml", False
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").split("\n"), start=1):
            here = here or f'addr="{address}"' in line
            if here and word in line:
                return self.save(report, ".xml", number, line)
        return self.save(report, ".xml", 0, "")

    def save(self, report: str, ending: str, line: int, output: str) -> str:
        command = self.commands.get(report)
        return self.results.evidence(
            self.source,
            self.folder / f"{report}{ending}",
            line,
            output,
            command=command.argv if command else [],
            time=command.started if command else "",
        )
