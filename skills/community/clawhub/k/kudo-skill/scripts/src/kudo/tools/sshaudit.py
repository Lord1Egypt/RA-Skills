"""SSH settings, compared with a baseline."""

from __future__ import annotations

import json
import re
from pathlib import Path

from kudo.facts import Facts
from kudo.results import INCONCLUSIVE, NOT_APPLICABLE, Endpoint
from kudo.run import Run, SavedCommand, lines_of
from kudo.tools import nmap

NAME = "ssh-audit"
NEEDS = ("nmap",)  # if one of these steps finds something new, this one is done again
BASELINE = Path("/opt/kudo/config/ssh-baseline.txt")
LIMIT = 180  # seconds. Some servers send endless text to hold a scanner
REST = 60  # new OpenSSH versions block an address that connected often without a login
NO_ALGORITHM = {"ext-info-s", "kex-strict-s", "kex-strict-s-v00@openssh.com", "kexguess2@matt.ucc.asn.au"}
FROM_CLIENT = re.compile(r"Client SSH2_KexParty:\nCiphers: ([^\n]*)\nMACs: ([^\n]*)")
GROUP = "diffie-hellman-group-exchange"
NO_KEY = {"47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU"}  # the SHA256 of nothing. ssh-audit writes it without a key


def endpoints(hosts: dict[str, nmap.Host]) -> list[Endpoint]:
    return [
        Endpoint(host.address, port.number)
        for host in hosts.values()
        for port in host.open("tcp")
        if "ssh" in port.name or port.number == 22
    ]


def collect(run: Run) -> None:
    hosts = nmap.read(run.attempts(nmap.NAME), run.scope.addresses())
    if all(host.status["tcp"] == "missing" for host in hosts.values()):
        run.skip(NAME, "The port scan has no result, so the SSH ports are not known.", "incomplete")
        return
    todo = [endpoint for endpoint in endpoints(hosts) if run.wants(endpoint)]
    if not todo:
        run.skip(NAME, "No SSH port was found.")
        return
    run.pause(REST, "new OpenSSH versions block an address that connected often", NAME)
    # Its exit codes 2 and 3 are its own opinion about the algorithms
    attempt = run.attempt(NAME, lambda command: command.outcome != "finished" or command.exit_code not in (0, 2, 3))

    def test(endpoint: Endpoint) -> None:
        name = f"{endpoint.address.replace(':', '_')}_{endpoint.port}"
        options = ["--skip-rate-test", "-n", "-d", "-j", "-t", "10", "-p", str(endpoint.port)]
        about = {"address": endpoint.address, "port": str(endpoint.port)}
        run.command(attempt, name, ["ssh-audit", *options, endpoint.address], LIMIT, about=about)

    run.parallel(test, todo, workers=8)
    run.finish(attempt, "4.0.0")


def read_baseline(text: str) -> dict[str, set[str] | int]:
    values = {}
    for line in text.splitlines():
        name, sign, value = line.partition("=")
        if sign and not name.lstrip().startswith("#"):
            values[name.strip()] = value.strip()

    def names(key: str) -> set[str]:
        return {part.strip() for part in values.get(key, "").split(",") if part.strip()}

    sizes = json.loads(values.get("host_key_sizes", "{}"))
    rsa = min((size["hostkey_size"] for name, size in sizes.items() if "rsa" in name), default=3072)
    group = min(json.loads(values.get("dh_modulus_sizes", "{}")).values(), default=3072)
    return {
        "kex": names("key exchanges"),
        "key": names("host keys") | names("optional host keys"),
        "enc": names("ciphers"),
        "mac": names("macs"),
        "rsa": rsa,
        "group": group,
    }


def judge(run: Run, facts: Facts) -> None:
    path = BASELINE if BASELINE.is_file() else Path("config/ssh-baseline.txt")  # the second one in the tests
    allowed = read_baseline(path.read_text(encoding="utf-8"))
    reports = [Report(facts, folder, command, allowed) for folder, command in run.commands()]
    for one in reports:
        one.judge()
    same_keys(reports)


def same_keys(reports: list[Report]) -> None:
    """The same key on two addresses: one machine with both of them, or a copy of its secret key."""
    owners: dict[tuple[str, str], list[Report]] = {}
    for one in reports:
        for key in one.fingerprints():
            owners.setdefault(key, []).append(one)
    for (kind, digest), group in owners.items():
        for one in group:
            others = sorted({str(o.endpoint) for o in group if o.endpoint.address != one.endpoint.address})
            if others:
                text = f"The {kind} key SHA256:{digest} is also the key of {', '.join(others[:10])}. "
                text += "This is one machine with several addresses, or its secret key was copied."
                one.results.observe(one.endpoint, "same SSH host key", text, one.sources, [one.proof("fingerprints")])


class Report:
    """One server in one attempt."""

    def __init__(self, facts: Facts, folder: Path, command: SavedCommand, allowed: dict):
        self.facts, self.results, self.command, self.allowed = facts, facts.results, command, allowed
        self.endpoint = Endpoint(command.about["address"], int(command.about["port"]))
        self.sources = [f"{NAME}/{folder.name}"]
        self.lines = lines_of(command.stdout)
        self.log = "\n".join(line for line in self.lines if not line.startswith("{"))  # without the report itself
        self.data = self.read()

    def read(self) -> dict:
        """The report is the last JSON line. The lines before it can hold text of the server."""
        for line in reversed(self.lines):
            if line.startswith("{"):
                try:
                    data = json.loads(line)
                except ValueError:
                    return {}
                return data if isinstance(data, dict) else {}
        return {}

    def fingerprints(self) -> set[tuple[str, str]]:
        found = [entry for entry in self.data.get("fingerprints") or [] if entry.get("hash_alg") == "SHA256"]
        return {
            (str(entry.get("hostkey")), str(entry.get("hash"))) for entry in found if entry.get("hash") not in NO_KEY
        }

    def names(self, kind: str) -> list[str]:
        return [entry["algorithm"] for entry in self.data.get(kind) or []]

    def judge(self) -> None:
        self.facts.found("ssh", self.endpoint)
        read = bool(self.data.get("kex"))
        clients = FROM_CLIENT.search(self.log)  # only the log shows what clients may send
        from_client = [part.split(", ") for part in clients.groups()] if clients else [[], []]
        ciphers = dict.fromkeys(self.names("enc") + from_client[0])
        macs = dict.fromkeys(self.names("mac") + from_client[1])
        both = read and bool(clients)

        protocol = (self.data.get("banner") or {}).get("protocol") or ""
        self.compare(
            "SSH.PROTOCOL",
            bool(protocol),
            [] if protocol in ("", "2.0") else [f"offers SSH {protocol}"],
            "The server still accepts SSH 1",
            "SSH 2.0 only",
            "banner",
        )
        self.compare(
            "SSH.KEX",
            read,
            self.not_allowed("kex", self.names("kex")),
            "Old key exchanges are offered",
            "only key exchanges from the baseline",
            "Key exchanges:",
        )
        self.compare(
            "SSH.HOSTKEY",
            read,
            self.not_allowed("key", self.names("key")),
            "Old types of host keys are offered",
            "only host key types from the baseline",
            "Host keys:",
        )
        self.compare(
            "SSH.CIPHER",
            both,
            self.not_allowed("enc", ciphers),
            "Old ciphers are offered",
            "only ciphers from the baseline",
            "Ciphers:",
        )
        self.compare(
            "SSH.MAC",
            both,
            self.not_allowed("mac", macs),
            "Old integrity checks are offered",
            "only MACs from the baseline",
            "MACs:",
        )
        self.key_sizes(read)
        self.group_size(read)
        strict = any(name.startswith("kex-strict-s") for name in self.names("kex"))
        affected = any(name.startswith("chacha20-poly1305") for name in ciphers) or (
            any("-cbc" in name for name in ciphers) and any("-etm@" in name for name in macs)
        )
        missing = both and affected and not strict
        self.compare(
            "SSH.TERRAPIN",
            both,
            ["strict key exchange is missing (CVE-2023-48795)"] if missing else [],
            "No protection against the Terrapin attack",
            "strict key exchange",
            "Key exchanges:",
        )

    def not_allowed(self, kind: str, offered: dict | list) -> list[str]:
        return [name for name in offered if name and name not in self.allowed[kind] | NO_ALGORITHM]

    def key_sizes(self, read: bool) -> None:
        keys = [entry for entry in self.data.get("key") or [] if re.match(r"(ssh-)?rsa", entry["algorithm"])]
        certificates = [entry for entry in self.data.get("key") or [] if "-cert" in entry["algorithm"]]
        sizes = {entry.get("keysize") for entry in keys}
        bad = [f"RSA host key with {size} bits" for size in sorted(filter(None, sizes)) if size < self.allowed["rsa"]]
        for entry in certificates:
            size = entry.get("casize") or 0
            if "rsa" in (entry.get("ca_algorithm") or "") and 0 < size < self.allowed["rsa"]:
                bad.append(f"RSA CA key with {size} bits")
        known = read and all(sizes) and all(entry.get("casize") for entry in certificates)
        self.compare(
            "SSH.KEYSIZE",
            known,
            list(dict.fromkeys(bad)),
            "The RSA key of the server is too short",
            f"{self.allowed['rsa']} bits or more",
            "hostkey size:",
        )

    def group_size(self, read: bool) -> None:
        methods = [entry for entry in self.data.get("kex") or [] if entry["algorithm"].startswith(GROUP)]
        if read and not methods:
            detail = "The server offers no key exchange with a group of variable size. SSH.KEX judges the fixed ones."
            self.results.judge(
                "SSH.DHSIZE", self.endpoint, self.sources, NOT_APPLICABLE, detail, [self.proof("Key exchanges:")]
            )
            return
        sizes = [entry["keysize"] for entry in methods if entry.get("keysize")]
        # Sizes that were really received. The report of ssh-audit can name a larger one after lost connections
        sizes += [size for text in re.findall(r"received modulus size: (\d+)", self.log) if (size := int(text)) < 2048]
        bad = [f"accepts a group of {size} bits" for size in sorted(set(sizes)) if size < self.allowed["group"]]
        lost = "reconnection failed" in self.log
        known = read and not lost and all(entry.get("keysize") for entry in methods)
        self.compare(
            "SSH.DHSIZE",
            known,
            bad,
            "Small groups are accepted for the key exchange",
            f"{self.allowed['group']} bits or more",
            "received modulus size:",
        )

    def compare(self, check_id: str, known: bool, bad: list[str], title: str, expected: str, word: str) -> None:
        evidence = [self.proof(word)] if self.lines else []
        if bad:
            self.results.issue(check_id, self.endpoint, self.sources, title, ", ".join(bad), expected, evidence)
        detail = "The whole answer of the server was read." if known else self.why()
        self.results.judge(
            check_id, self.endpoint, self.sources, "complete" if known else INCONCLUSIVE, detail, evidence
        )

    def why(self) -> str:
        if self.command.outcome != "finished":
            return f"ssh-audit was stopped: {self.command.outcome}."
        if self.data.get("kex"):
            return "The server or a firewall blocked the scanner before everything was read."
        if self.data.get("banner"):
            return "The server named its version but sent no list of algorithms."
        return "The port gave no SSH answer."

    def proof(self, word: str) -> str:
        """The lines of the log with this word. The report itself is one long line, so only its parts are shown."""
        if word in ("banner", "fingerprints"):
            number = next((n for n, line in enumerate(self.lines) if line.startswith("{") and word in line), 0)
            shown = [json.dumps({word: self.data.get(word)}, ensure_ascii=False)] if self.data.get(word) else []
        else:
            found = [(n, line) for n, line in enumerate(self.lines) if word in line and not line.startswith("{")]
            if word == "received modulus size:":  # the smallest one decides
                found.sort(key=lambda entry: int((re.search(r"size: (\d+)", entry[1]) or [0, 0])[1]))
            number, shown = found[0][0] if found else 0, [line[:1_500] for _, line in found[:4]]
        shown = shown or [line[:300] for line in self.lines[:12]]
        output, argv = "\n".join(shown), self.command.argv
        return self.results.evidence(
            self.sources[0], self.command.stdout, number + 1, output, command=argv, time=self.command.started
        )
