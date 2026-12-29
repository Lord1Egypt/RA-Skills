"""The checks of an address: its open ports, and the services behind them. Several tools have to agree on a service."""

from __future__ import annotations

import ipaddress
import re
from collections.abc import Iterable
from dataclasses import dataclass

from kudo.names import CLEAR, DATABASE_PRODUCTS, DATABASES, MANAGEMENT, SHARE_SERVICES, SHELLS, UPGRADE, known
from kudo.results import INCONCLUSIVE, NOT_APPLICABLE, PARTIAL, Endpoint, Results
from kudo.targets import ListError, Network, lines_of, shown
from kudo.tools.nmap import ALL_PORTS, ANSWERS, MOST_OPEN, PRINTERS, Host, Port, Proofs, sharing_port

PORT_IN_LIST = re.compile(r"(\d{1,5})/(tcp|udp)")
STATUS_SCRIPTS = {
    "redis": "redis-info",
    "memcached": "memcached-info",
    "memcache": "memcached-info",
    "mongodb": "mongodb-info",
    "mongod": "mongodb-info",
    "cassandra": "cassandra-info",
    "couchdb": "couchdb-databases",
}
# How each script says that a login is needed. Any other error is no answer, and anything else was given out freely
ASKS_FOR_LOGIN = {
    "redis-info": re.compile(r"ERROR: (?:-?NOAUTH )?Authentication required"),
    "memcached-info": re.compile(r"ERROR: Authentication required"),
    "mongodb-info": re.compile(r".*\b(?:not authorized on|requires authentication|Authentication failed)\b", re.S),
    "couchdb-databases": re.compile(r".*\b(?:unauthorized|You are not a server admin)\b", re.S),
}
# A newer MongoDB does not understand the question of the script
NO_ANSWER = re.compile(r"^ERROR|Unsupported OP_QUERY|no longer supported", re.I)
SHARES = {"rsync-list-modules": "rsync", "nfs-showmount": "NFS", "iscsi-info": "iSCSI"}
NO_LIST = re.compile(
    r"\s*(?:ERROR|SMB|No NFS mounts|.*\bfailed\b)", re.I
)  # what a script says without a list of shares
NONE = re.compile(r"\s*No NFS mounts available")
# The full score: somebody who connects controls the system
CONTROL = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"


@dataclass(frozen=True)
class Label:
    """What Nerva says about a port that Nmap could not name."""

    name: str
    source: str
    auth_required: bool | None = None
    tls: bool = False
    evidence: str = ""


class ApprovedPorts:
    """The client's list of ports that are meant to be open."""

    def __init__(self) -> None:
        self.rows: list[tuple[Network, set[tuple[int, str]]]] = []

    @classmethod
    def read(cls, text: str) -> ApprovedPorts:
        """192.0.2.10:443/tcp, or an address or range followed by its ports: 192.0.2.0/24 80/tcp,443/tcp"""
        found = cls()
        for number, line in lines_of(text):
            entry = re.split(r"(?:^|\s)#", line, maxsplit=1)[0].strip()
            if not entry:
                continue
            one = re.fullmatch(r"\[?([0-9a-fA-F.:]+?)\]?:(\d+/\w+)", entry)
            where, _, ports = (one[1], "", one[2]) if one else entry.partition(" ")
            matches = [PORT_IN_LIST.fullmatch(part.strip()) for part in ports.split(",")]
            try:
                network = ipaddress.ip_network(where)
            except ValueError:
                network = None
            if network is None or not all(match and 0 < int(match[1]) <= ALL_PORTS for match in matches):
                raise ListError(
                    f"The list of approved ports cannot be read in line {number}: {shown(line.strip())}. "
                    "Write 192.0.2.10:443/tcp, or 192.0.2.0/24 80/tcp,443/tcp."
                )
            found.rows.append((network, {(int(match[1]), match[2]) for match in matches}))
        return found

    def allows(self, address: str, number: int, transport: str) -> bool:
        ip = ipaddress.ip_address(address)
        return any(ip in network and (number, transport) in ports for network, ports in self.rows)


def judge(
    results: Results,
    hosts: dict[str, Host],
    approved: ApprovedPorts | None,
    tls: dict[tuple[str, int], str],
    labels: dict[tuple[str, int], Label],
) -> None:
    """tls: what testssl.sh found out about a port: tls, starttls or none."""
    for host in hosts.values():
        if host.folder:
            HostJudge(results, host, approved, tls, labels).run()


def answers_everybody(port: Port) -> bool:
    """Whether somebody who connects to this control port can use it at once, as far as Nmap saw it."""
    about = f"{port.product} {port.extra}".lower()
    return {
        "vnc": "does not require authentication" in port.scripts.get("vnc-info", ""),
        "docker": bool(port.version) and not port.tls,  # it told its version, so it answers questions
        "docker-swarm": not port.tls,
        "jdwp": True,  # the protocol knows no login
        "adb": "auth required" not in about and bool(port.product),
        "X11": "open" in port.extra.split(),
    }.get(port.name, False) and port.named


class HostJudge:
    def __init__(self, results: Results, host: Host, approved: ApprovedPorts | None, tls: dict, labels: dict):
        self.results, self.host, self.approved, self.tls = results, host, approved, tls
        self.labels = {number: label for (address, number), label in labels.items() if address == host.address}
        self.proofs = Proofs(results, host.folder)
        self.whole, self.sources = Endpoint(host.address), [self.proofs.source]
        self.open = list(host.open("tcp"))
        self.unnamed, self.question = host.unnamed(), host.open_question()
        # Nobody has decided yet what these names mean, so such a port could be anything
        self.strange = [port for port in self.open if self.name(port) and self.name(port) not in known()]

    def run(self) -> None:
        for transport, check_id in (("tcp", "NET.TCP"), ("udp", "NET.UDP")):
            self.ports(transport, check_id)
        self.names()
        for check in (self.cleartext, self.sharing, self.remote_desktop, self.shares, self.management, self.databases):
            check()

    # --- helpers

    def how_far(self, complete: bool = True) -> str:
        if self.host.status["tcp"] != "assessed":
            return INCONCLUSIVE
        return "complete" if complete and not self.question else PARTIAL

    def name(self, port: Port) -> str:
        label = self.labels.get(port.number)
        return label.name if label else port.name if port.named else ""

    def proof(self, port: Port) -> str:
        """The row of the report that shows the port, perhaps of an earlier attempt."""
        return (Proofs(self.results, port.folder) if port.folder else self.proofs).port(port)

    def called(self, names: Iterable[str]) -> list[Port]:
        return [port for port in self.open if self.name(port) in names]

    def compared(self, check_id: str, complete: bool, detail: str) -> None:
        """For a check that needs the meaning of every name."""
        if self.strange:
            names = ", ".join(f"{self.name(port)} on {port.text}" for port in self.strange)
            detail = f"{detail} kudo does not know the service {names}."
        self.judged(check_id, self.how_far(complete and not self.strange), detail)

    def judged(self, check_id: str, how_far: str, detail: str, evidence: Iterable[str] = ()) -> None:
        sources = [*self.sources, *(label.source for label in self.labels.values())]
        unclear = how_far not in ("complete", NOT_APPLICABLE) and self.question not in detail
        text = f"{detail} {self.question}".strip() if unclear else detail
        self.results.judge(
            check_id, self.whole, dict.fromkeys(sources), how_far, text, evidence or [self.proofs.host(self.host)]
        )

    def issue(
        self, check_id: str, port: Port, title: str, observed: str, expected: str, condition: str = "", vector: str = ""
    ) -> None:
        """Nmap saw the port. If Nerva named the service, both tools have shown it."""
        label = self.labels.get(port.number) if port.transport == "tcp" else None
        self.results.issue(
            check_id,
            self.whole,
            [self.proofs.source, *([label.source] if label else [])],
            title,
            observed,
            expected,
            [*([label.evidence] if label and label.evidence else []), self.proof(port)],
            condition=condition,
            place=Endpoint(port.address, port.number, port.transport),
            vector=vector,
        )

    def describe(self, port: Port) -> str:
        label = self.labels.get(port.number) if port.transport == "tcp" else None
        name = label.name if label else f"{port.name or 'unknown'}{'' if port.named else ' (only a guess)'}"
        secure = " with TLS" if port.tls or (label and label.tls) else ""
        state = "open in an earlier attempt, silent later" if port.folder else "open"
        return ", ".join(filter(None, [state, name + secure, " ".join(filter(None, [port.product, port.version]))]))

    # --- the checks

    def ports(self, transport: str, check_id: str) -> None:
        host, status = self.host, self.host.status[transport]
        if status == "missing":
            return
        found = list(host.open(transport))
        for port in found:
            about = {
                "name": self.name(port),
                "guess": port.name,
                "product": port.product,
                "version": port.version,
                "extra": port.extra,
                "cpes": list(port.cpes),
            }
            self.results.observe(
                Endpoint(port.address, port.number, transport),
                "port",
                self.describe(port),
                self.sources,
                [self.proof(port)],
                about,
            )
        counts = host.counts[transport]
        seen = (
            f"{host.asked[transport]:,} ports asked: {counts['open']:,} open, {counts['closed']:,} closed, "
            f"{host.silent(transport):,} without an answer."
        )
        if transport == "tcp" and host.blocked:
            seen += f" {self.question}"
        proof = [self.proofs.host(host, transport)]
        if status != "assessed":
            why = {
                "no-answer": "Every port was silent. A dead host and a firewall look the same.",
                "unreachable": "The host was not reachable.",
                "timed-out": "Nmap gave up on the host.",
            }[status]
            self.results.judge(check_id, self.whole, self.sources, INCONCLUSIVE, f"{why} {seen}", proof)
        elif self.approved is None:
            names = ", ".join(port.text for port in found) or "none"
            self.results.judge(
                check_id,
                self.whole,
                self.sources,
                INCONCLUSIVE,
                f"There is no list of approved ports to compare with. Open: {names}. {seen}",
                proof,
            )
        else:
            for port in found:
                if not self.approved.allows(port.address, port.number, transport):
                    self.issue(
                        check_id,
                        port,
                        f"Port {port.text} is open and not approved",
                        self.describe(port),
                        "closed, or on the list of approved ports",
                    )
            flooded = counts["open"] > MOST_OPEN  # then found has only the well-known ones
            seen += f" {self.question}" if flooded and transport == "tcp" else ""
            unclear = host.asked["tcp"] < ALL_PORTS or host.lost or host.blocked or flooded
            complete = transport == "udp" or not unclear
            self.results.judge(check_id, self.whole, self.sources, "complete" if complete else PARTIAL, seen, proof)

    def names(self) -> None:
        if self.host.status["tcp"] == "assessed":
            known = len(self.open) - len(self.unnamed)
            detail = f"{known} of {len(self.open)} open ports have a known service."
            untouched = ", ".join(port.text for port in self.unnamed if port.number in PRINTERS)
            detail += f" {untouched} was left alone, because printers print what they receive." if untouched else ""
        else:
            detail = self.question
        self.judged("SVC.NAME", self.how_far(), detail)

    def cleartext(self) -> None:
        open_points = []
        for port in self.open:
            name = self.name(port)
            if port.tls or (label := self.labels.get(port.number)) and label.tls:
                continue
            offer = self.tls.get((port.address, port.number), "")
            if name in CLEAR and not offer.endswith("tls"):
                self.issue(
                    "SVC.CLEARTEXT",
                    port,
                    f"{CLEAR[name]} sends everything as clear text",
                    self.describe(port),
                    "a service with encryption, such as SSH",
                )
            elif name in UPGRADE and offer == "none":
                self.issue(
                    "SVC.CLEARTEXT",
                    port,
                    f"{UPGRADE[name]} without encryption",
                    f"{self.describe(port)}, no TLS offered",
                    "TLS from the start or with STARTTLS",
                )
            elif name in UPGRADE and not offer:
                open_points.append(f"Whether {UPGRADE[name]} on port {port.text} offers TLS is not known.")
        self.compared(
            "SVC.CLEARTEXT",
            not open_points,
            " ".join(open_points) or "Every known service was compared with the list of services without encryption.",
        )

    def sharing(self) -> None:
        port = sharing_port(self.host)
        elsewhere = [one.text for one in self.called(["microsoft-ds", "netbios-ssn"])]
        if not port and elsewhere:
            text = f"Windows file sharing answers on {', '.join(elsewhere)}. The scripts of Nmap ask only 445 and 139."
            self.judged("SVC.SMB", INCONCLUSIVE, text)
            return
        if not port:
            self.absent("SVC.SMB", "No Windows file sharing was found.")
            return
        protocols, signing = (port.answer(script) for script in ("smb-protocols", "smb2-security-mode"))
        if "SMBv1" in protocols:
            self.issue(
                "SVC.SMB",
                port,
                "The old protocol SMB 1 is offered",
                "SMB 1 (NT LM 0.12)",
                "SMB 2 or 3 only",
                "protocol",
            )
        if re.search(r"not required|disabled", signing):
            self.issue(
                "SVC.SMB",
                port,
                "Signing of SMB messages is not required",
                " ".join(signing.split()),
                "Message signing enabled and required",
                "signing",
            )
        if protocols and signing:
            self.judged("SVC.SMB", "complete", "Protocols and signing were read.", [self.proof(port)])
        else:
            missing = "signing" if protocols else "protocols" if signing else "protocols and signing"
            self.judged(
                "SVC.SMB", PARTIAL if protocols or signing else INCONCLUSIVE, f"Nmap got no answer about {missing}."
            )

    def remote_desktop(self) -> None:
        ports = self.called(["ms-wbt-server"]) or [port for port in self.open if port.name == "ms-wbt-server"]
        if not ports:
            self.absent("SVC.RDP", "No Remote Desktop was found.")
            return
        unknown = []
        for port in ports:
            layers, _, level = port.scripts.get("rdp-enum-encryption", "").partition("RDP Encryption level")
            weak = [name for name in ("Native RDP", "SSL") if f"{name}: SUCCESS" in layers]
            if (
                "SUCCESS" in level and "Native RDP" not in weak
            ):  # the oldest servers do not know the question for layers
                weak.insert(0, "Native RDP")
            if "SUCCESS" not in layers and not weak:
                unknown.append(port.text)
            elif weak:
                kinds = " and ".join("native RDP security" if name == "Native RDP" else "TLS alone" for name in weak)
                also = "also " if "CredSSP (NLA): SUCCESS" in layers else ""
                self.issue(
                    "SVC.RDP",
                    port,
                    "Remote Desktop accepts sessions without network level authentication",
                    f"{also}accepts {kinds}, which need no network level authentication",
                    "network level authentication (CredSSP) only",
                )
        self.judged(
            "SVC.RDP",
            self.how_far() if not unknown else INCONCLUSIVE,
            f"Nmap got no answer about {', '.join(unknown)}." if unknown else "The security layers were read.",
            [self.proof(port) for port in ports],
        )

    def shares(self) -> None:
        unknown = []
        windows = [port.text for port in self.called(["microsoft-ds", "netbios-ssn"])]
        for port in self.open:
            told = {script: port.scripts[script].strip() for script in SHARES if port.scripts.get(script, "").strip()}
            listed = {script: text for script, text in told.items() if not NO_LIST.match(text)}
            for script, text in listed.items():
                self.issue(
                    "SVC.SHARE",
                    port,
                    f"{SHARES[script]} shows its shares to everybody",
                    " ".join(text.split()),
                    "no answer without a login",
                    script,
                )
            if self.name(port) in SHARE_SERVICES and not listed and not any(map(NONE.match, told.values())):
                unknown.append(port.text)
        open_points = [f"{', '.join(unknown)} did not list its shares. It may have none, or ask for a login."] * bool(
            unknown
        )
        if windows:
            open_points.append(f"Windows shows the shares on {', '.join(windows)} only after a login attempt.")
        self.compared(
            "SVC.SHARE", not open_points, " ".join(open_points) or "Every known service was asked for its shares."
        )

    def management(self) -> None:
        for port in self.called(SHELLS):
            self.issue(
                "SVC.MGMT",
                port,
                "A shell answers without a login",
                f"{self.name(port)}, {self.describe(port)}. This can be the trace of an attack",
                "closed. Find out who has opened it",
                "shell",
                CONTROL,
            )
        found = [(port, MANAGEMENT[self.name(port)]) for port in self.called(MANAGEMENT)]
        over_udp = {161: "SNMP", 623: "IPMI"}
        found += [(port, over_udp[port.number]) for port in self.host.open("udp") if port.number in over_udp]
        for port, name in found:
            free = answers_everybody(port)
            self.issue(
                "SVC.MGMT",
                port,
                f"{name} answers{' without a login' if free else ''}",
                f"{name}, {self.describe(port)}",
                "reachable only from the management network",
                vector=CONTROL if free else "",
            )
        # Devices with an old version of SNMP are silent when they are asked for version 3
        states = {name: self.host.state("udp", number) for number, name in over_udp.items()}
        silent = [f"{name} ({number}/udp)" for number, name in over_udp.items() if states[name] not in ANSWERS]
        self.compared(
            "SVC.MGMT",
            not silent,
            f"No answer from {' and '.join(silent)}, so nobody knows whether it is there."
            if silent
            else "SNMP, IPMI, VNC, Docker and similar control ports were looked for.",
        )

    def databases(self) -> None:
        unknown, closed = [], []
        caches = [port for port in self.host.open("udp") if port.number == 11211]  # a memcached that has no TCP port
        for port in [*self.open, *caches]:
            name = self.name(port) if port.transport == "tcp" else "memcached"
            product = DATABASE_PRODUCTS.search(port.product) if port.named else None
            if name not in DATABASES and not product:
                continue
            name = name if name in DATABASES else product[0].lower()  # CouchDB is only a website for Nmap
            if not (self.approved and self.approved.allows(port.address, port.number, port.transport)):
                self.issue(
                    "DB.REACHABLE",
                    port,
                    f"The database {name} can be reached",
                    self.describe(port),
                    "reachable only for the applications that need it",
                )
            script = STATUS_SCRIPTS.get(name, "")
            answer = " ".join(port.scripts.get(script, "").split())
            asks = self.labels[port.number].auth_required if port.number in self.labels else None
            if answer and script in ASKS_FOR_LOGIN and ASKS_FOR_LOGIN[script].match(answer):
                asks = True
            elif answer and not NO_ANSWER.search(answer):
                asks = False
            if asks is False:
                self.issue(
                    "DB.NOAUTH",
                    port,
                    f"The database {name} answers without a password",
                    f"{name} gave out its status: {answer[:200]}" if answer else f"{name} asks for no password",
                    "every question needs a login",
                )
            elif asks is None:
                unknown.append(f"{name} on {port.text}")
            else:
                closed.append(f"{name} on {port.text} asks for a password.")
        self.compared("DB.REACHABLE", True, "Every known service was compared with the list of databases.")
        detail = (
            f"Whether {', '.join(unknown)} asks for a password can only be tested with a login attempt."
            if unknown
            else "Every database that was found was asked for its status."
        )
        self.compared("DB.NOAUTH", not unknown, " ".join([detail, *closed]))

    def absent(self, check_id: str, detail: str) -> None:
        """There is no such service, if everything on the host is known."""
        self.judged(check_id, NOT_APPLICABLE if self.how_far() == "complete" else self.how_far(), detail)
