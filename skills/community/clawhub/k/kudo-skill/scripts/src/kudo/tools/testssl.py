"""TLS protocols, ciphers and certificates.

Versions and ciphers need two tools. testssl.sh stops its list without a word when a server breaks off a handshake.
"""

from __future__ import annotations

import ipaddress
import json
import re
from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path

from kudo.facts import Facts
from kudo.names import STARTTLS
from kudo.results import INCONCLUSIVE, PARTIAL, Endpoint
from kudo.run import Run, SavedCommand, commands_of, lines_of
from kudo.services import Label
from kudo.targets import Scope, Sites
from kudo.tools import nerva, nmap

NAME = "testssl"
NEEDS = ("nmap", "nerva")  # if one of these steps finds something new, this one is done again
BASELINE = Path("/opt/kudo/config/tls-baseline.json")
LIMIT = 1_200  # seconds for one endpoint. In the lab it took one to two minutes
WITH_TLS = re.compile(r"https|ssl|imaps|pop3s|smtps|ldapssl|ftps")
VERSIONS = {
    "SSLv2": "SSLv2",
    "SSLv3": "SSLv3",
    "TLS1": "TLSv1",
    "TLS1_1": "TLSv1.1",
    "TLS1_2": "TLSv1.2",
    "TLS1_3": "TLSv1.3",
}
NMAP_VERSIONS = {"SSLv3": "SSLv3", "TLSv1": "TLSv1.0", "TLSv1.1": "TLSv1.1", "TLSv1.2": "TLSv1.2", "TLSv1.3": "TLSv1.3"}
# What testssl.sh calls the service behind the TLS, and the usual name of both together
BEHIND = {"http": "https", "imap": "imaps", "pop": "pop3s", "pop3": "pop3s", "smtp": "smtps", "ftp": "ftps"}
CHECKS = ("TLS.PROTOCOL", "TLS.CIPHER", "TLS.NAME", "TLS.CHAIN", "TLS.EXPIRY", "TLS.KEY")
NO_BASELINE = "the baseline of the client, see config/tls-baseline.json"


# --- commands


def endpoints(
    scope: Scope, hosts: dict[str, nmap.Host], labels: dict[tuple[str, int], Label]
) -> list[tuple[Endpoint, str]]:
    """Every name on every port with TLS, and how the TLS starts. testssl.sh does not know Remote Desktop."""
    found, sites = [], Sites(scope)
    for host in hosts.values():
        for port in host.open("tcp"):
            label = labels.get((host.address, port.number))
            name = label.name if label else port.name
            mode = "tls" if port.tls or (label and label.tls) or WITH_TLS.match(name) else STARTTLS.get(name, "")
            if mode:
                found += [(Endpoint(host.address, port.number, name=one), mode) for one in sites.of(host.address)]
    return sorted(found, key=lambda entry: entry[0].order)


def argv(endpoint: Endpoint, mode: str, file: str, company_ca: str) -> list[str]:
    six = ":" in endpoint.address
    host = endpoint.name or (f"[{endpoint.address}]" if six else endpoint.address)
    # With -6, testssl.sh also tests the IPv6 address of the name, although --ip names one IPv4 address
    options = ["--quiet", "--color", "0", "--warnings", "batch", "--connect-timeout", "10", "--openssl-timeout", "10"]
    options += [*(["-6"] if six else []), "--ids-friendly", "-p", "-s", "-f", "-P", "-S", "-U"]
    options += [] if mode == "tls" else ["--starttls", mode]
    options += ["--add-ca", company_ca] if company_ca else []
    options += ["--ip", endpoint.address, "--jsonfile-pretty", f"{file}.json", "--csvfile", f"{file}.csv"]
    return ["testssl.sh", *options, f"{host}:{endpoint.port}"]


def second_opinion(endpoint: Endpoint, file: str) -> list[str]:
    six = ["-6"] if ":" in endpoint.address else []
    name = ["--script-args", f"tls.servername={endpoint.name}"] if endpoint.name else []
    options = [
        "-sT",
        "-Pn",
        "-n",
        "-sV",
        "--version-light",
        "--script",
        "+ssl-enum-ciphers",
        *name,
        "-oX",
        f"{file}.xml",
    ]
    return ["nmap", *six, *options, "-p", str(endpoint.port), endpoint.address]


def collect(run: Run) -> None:
    hosts = nmap.read(run.attempts(nmap.NAME), run.scope.addresses())
    if all(host.status["tcp"] == "missing" for host in hosts.values()):
        run.skip(NAME, "The port scan has no result, so the TLS ports are not known.", "incomplete")
        return
    todo = [entry for entry in endpoints(run.scope, hosts, nerva.labels(run)) if run.wants(entry[0])]
    if not todo:
        run.skip(NAME, "No port with TLS was found.")
        return
    attempt = run.attempt(NAME, lambda command: command.outcome != "finished")  # its exit code counts problems
    company_ca = attempt.write("company-ca.pem", run.settings.company_ca).name if run.settings.company_ca else ""

    def test(entry: tuple[Endpoint, str]) -> None:
        endpoint, mode = entry
        address = endpoint.address.replace(":", "_")
        file = f"{endpoint.name or address}_{address}_{endpoint.port}"
        about = {"name": endpoint.name, "address": endpoint.address, "port": str(endpoint.port), "mode": mode}
        run.command(
            attempt,
            file,
            argv(endpoint, mode, file, company_ca),
            LIMIT,
            cwd=attempt.restricted,
            target_id=", ".join(run_targets(run.scope, endpoint)),
            about=about,
        )
        words = second_opinion(endpoint, f"{file}-ciphers")
        run.command(attempt, f"{file}-ciphers", words, 300, cwd=attempt.restricted, about=about)

    run.parallel(test, todo, workers=4)
    run.finish(attempt, "3.2.5")


def run_targets(scope: Scope, endpoint: Endpoint) -> list[str]:
    return [
        row.target_id
        for row in scope.rows
        if row.outcome == "assigned" and endpoint.name and row.value == endpoint.name
    ]


# --- judging


def judge(run: Run, facts: Facts) -> None:
    path = BASELINE if BASELINE.is_file() else Path("config/tls-baseline.json")  # the second one in the tests
    baseline = json.loads(path.read_text(encoding="utf-8"))
    reports = []
    for folder, command in run.commands():
        if not command.name.endswith("-ciphers"):
            second = next((other for other in commands_of(folder) if other.name == f"{command.name}-ciphers"), None)
            reports.append(Report(facts, folder, command, second, baseline["configurations"]["intermediate"]))
    without_tls = {report.endpoint for report in reports if report.status == "no STARTTLS"}
    for report in reports:  # an attempt that was stopped before it knew that does not leave an open question
        if report.status in ("complete", "no STARTTLS") or report.endpoint not in without_tls or report.has_seen_tls():
            report.judge()
    for host in facts.hosts.values():
        for port in host.open("tcp"):
            if port.name == "ms-wbt-server":
                place, why = Endpoint(host.address, port.number), "testssl.sh cannot test the TLS of Remote Desktop."
                facts.found("tls", place)
                for check_id in CHECKS:
                    facts.results.judge(check_id, place, [f"{nmap.NAME}/{host.folder.name}"], INCONCLUSIVE, why)


class Report:
    """One endpoint in one attempt."""

    def __init__(self, facts: Facts, folder: Path, command: SavedCommand, second: SavedCommand | None, allowed: dict):
        self.facts, self.results, self.command, self.allowed = facts, facts.results, command, allowed
        self.second, self.lists = second, lists_of_nmap(second)
        about = command.about
        self.endpoint = Endpoint(about["address"], int(about["port"]), name=about["name"])
        self.sources = [f"{NAME}/{folder.name}"]
        self.json, self.csv = (folder / "restricted" / f"{command.name}.{ending}" for ending in ("json", "csv"))
        self.behind = ""
        self.rows, self.status, self.why = self.read()
        self.scanned = datetime.fromisoformat(command.started)

    def read(self) -> tuple[list[dict], str, str]:
        """All rows of the report, whether it is complete, and otherwise why not."""
        try:
            data = json.loads(self.json.read_text(encoding="utf-8", errors="replace"))
        except (OSError, ValueError):
            return [], "no report", "testssl.sh left no usable report."
        results = [result for result in data.get("scanResult", []) if isinstance(result, dict)]
        other = [str(result["ip"]) for result in results if result.get("ip") and not self.same_address(result["ip"])]
        if other:
            return [], "another address", f"testssl.sh tested {', '.join(other)} instead of the approved address."
        rows = list(rows_in(data))
        self.behind = next((str(result.get("service") or "") for result in results), "")
        problem = "; ".join(
            row["finding"]
            for row in rows
            if (row["id"] == "scanProblem" or row["severity"] == "WARN")
            and row["id"] not in ("engine_problem", "cmdline_ip-target")
        )
        if isinstance(data.get("scanTime"), int | float):
            return rows, "complete", ""
        status = "no STARTTLS" if "No STARTTLS" in problem else "interrupted"
        return rows, status, f"testssl.sh did not finish: {problem or 'the connection failed on the way'}"

    def same_address(self, text: str) -> bool:
        try:
            return ipaddress.ip_address(text.strip("[]")) == ipaddress.ip_address(self.endpoint.address)
        except ValueError:
            return False

    def found(self, name: str) -> list[dict]:
        """The rows of one check. With several certificates, each has its own row."""
        return [
            row
            for row in self.rows
            if (row["id"] == name or re.fullmatch(rf"{name} <[^>]*>", row["id"])) and row["severity"] != "WARN"
        ]

    def offered(self) -> list[str]:
        return [
            name
            for key, name in VERSIONS.items()
            if any(re.match("offered|vulnerable", row["finding"]) for row in self.found(key))
        ]

    def has_seen_tls(self) -> bool:
        return bool(self.lists or self.offered())

    def judge(self) -> None:
        place = (self.endpoint.address, self.endpoint.port)
        if self.status == "no STARTTLS":
            self.facts.tls.setdefault(place, "none")
            return
        offered = self.offered()
        if offered or self.lists:
            self.facts.tls[place] = "tls" if self.command.about["mode"] == "tls" else "starttls"
        self.facts.found("tls", self.endpoint)
        self.service()
        for check in (self.protocol, self.cipher, self.name, self.chain, self.expiry, self.key):
            check(offered) if check == self.protocol else check()

    def say(self, check_id: str, seen: bool, detail: str, doubt: str = "", rows: Iterable[str] = ()) -> None:
        """seen: whether the report has everything that this check needs. doubt: why the answer is not complete.
        rows: the lines of testssl.sh that show it."""
        wanted = [row["id"].partition(" <")[0] for row in self.rows if row["id"].partition(" <")[0] in {*rows}]
        how_far = INCONCLUSIVE if not seen else PARTIAL if doubt else "complete"
        self.results.judge(
            check_id,
            self.endpoint,
            self.sources,
            how_far,
            " ".join(filter(None, [detail, doubt])) if seen else self.why or "testssl.sh gave no answer.",
            [self.proof(wanted)] if wanted and self.csv.is_file() else [],
        )

    def issue(
        self,
        check_id: str,
        title: str,
        observed: str,
        expected: str,
        rows: list[str],
        soon: bool = False,
        words: Iterable[str] = (),
        vector: str = "",
    ) -> None:
        """rows: the lines of testssl.sh that show it. words: the lines of Nmap that show it."""
        proofs = [self.proof(rows)] if rows else []
        proofs += [self.proof_of_nmap(words)] if words else []
        said = {row["severity"].lower() for row in self.rows if row["id"].partition(" <")[0] in rows}
        level = next((one for one in ("critical", "high", "medium", "low") if one in said), "")
        self.results.issue(
            check_id,
            self.endpoint,
            self.sources,
            title,
            observed,
            expected,
            proofs,
            soon=soon,
            tool_severity=level,
            vector=vector,
        )

    def proof_of_nmap(self, words: Iterable[str]) -> str:
        lines = enumerate(lines_of(self.second.stdout), start=1)
        wanted = [(number, line) for number, line in lines if {*words} & {*re.split(r"[\s:|]+", line)}]
        text = "\n".join(line for _, line in wanted[:25])
        number = wanted[0][0] if wanted else 0
        return self.results.evidence(
            self.sources[0], self.second.stdout, number, text, command=self.second.argv, time=self.second.started
        )

    def doubt(self, more: Iterable[str], fewer: Iterable[str], what: str) -> str:
        """Why the lists of both tools together may still be too short. Empty if both tools found the same."""
        if not self.lists:
            return "This comes from only one tool, because Nmap got no list."
        more, fewer = len(list(more)), len(list(fewer))
        if not more and not fewer:
            return ""
        parts = [f"Nmap found {more} more {what}"] if more else []
        parts += [f"testssl.sh found {fewer} more {what}"] if fewer else []
        return f"{' and '.join(parts)}. The server breaks off some handshakes, so there may be others."

    def proof(self, names: list[str]) -> str:
        """The lines of the CSV report for these checks, in the order of the names."""
        order = {name: place for place, name in reversed([*enumerate(names)])}
        lines = [(line[1:].partition('"')[0].partition(" <")[0], line) for line in lines_of(self.csv)]
        wanted = [(number, line) for number, (name, line) in enumerate(lines, start=1) if name in order]
        wanted.sort(key=lambda entry: order[lines[entry[0] - 1][0]])
        text = "\n".join(line for _, line in wanted[:25])
        return self.results.evidence(
            self.sources[0],
            self.csv,
            wanted[0][0] if wanted else 0,
            text,
            command=self.command.argv,
            time=self.command.started,
        )

    def service(self) -> None:
        """What answers behind the TLS. Nmap sometimes cannot tell."""
        name = BEHIND.get(self.behind.partition(",")[0].strip().lower())
        if name and self.command.about["mode"] == "tls":
            proof = self.proof(["service"]) if self.csv.is_file() else ""
            label = Label(name, self.sources[0], None, True, proof)
            self.facts.named(self.endpoint.address, self.endpoint.port, label)

    # --- the six checks

    def protocol(self, offered: list[str]) -> None:
        by_nmap = [name for name, key in NMAP_VERSIONS.items() if key in self.lists]
        more = [name for name in by_nmap if name not in offered]
        fewer = [name for name in offered if name in NMAP_VERSIONS and name not in by_nmap]
        found = [name for name in VERSIONS.values() if name in (*offered, *by_nmap)]
        bad = [name for name in found if name not in self.allowed["tls_versions"]]
        if bad:
            self.issue(
                "TLS.PROTOCOL",
                "Old TLS versions are offered",
                f"offers {', '.join(bad)}",
                f"only {', '.join(self.allowed['tls_versions'])}",
                [key for key, name in VERSIONS.items() if name in bad and name in offered],
                words=[NMAP_VERSIONS[name] for name in bad if name in more],
            )
        seen = bool(self.lists) or all(self.found(key) for key in VERSIONS)
        doubt = self.doubt(more, fewer, "versions")
        untested = [
            name for key, name in VERSIONS.items() if not self.found(key) and not (self.lists and name in NMAP_VERSIONS)
        ]
        doubt = f"No tool tested {', '.join(untested)}. {doubt}".strip() if untested else doubt
        self.say("TLS.PROTOCOL", seen, f"Offers {', '.join(found) or 'nothing'}.", doubt, VERSIONS)

    def cipher(self) -> None:
        rows = [row for row in self.rows if row["id"].startswith("cipher-") and row["severity"] != "WARN"]
        parts = [(row["finding"].split(), row["id"]) for row in rows]
        by_testssl = {words[-1]: (words[2], place) for words, place in parts if len(words) > 2}  # official name first
        by_nmap = {name for names in self.lists.values() for name in names}
        more = sorted(by_nmap - {*by_testssl})
        ciphers = {official: name for official, (name, _) in by_testssl.items()} | {name: name for name in more}
        allowed = {name for names in self.allowed["ciphers"].values() for name in names} | {
            *self.allowed["ciphersuites"]
        }
        bad = [official for official, name in ciphers.items() if not {official, name} & allowed]
        if bad:
            # Without a certificate, anybody can pose as the server. That is as bad as a certificate that nobody trusts
            bare = [official for official in bad if re.search(r"_anon_|_NULL_", official)]
            rest = [ciphers[official] for official in bad if official not in bare]
            start = f"{len(bad)} of {len(ciphers)} ciphers"
            if bare:
                start += f", {len(bare)} of them without a certificate or without encryption: "
                start += ", ".join(ciphers[official] for official in bare)
            joined = f"{'; the others' if bare else ''}: {', '.join(rest)}" if rest else ""
            self.issue(
                "TLS.CIPHER",
                "Ciphers are offered that the baseline does not allow",
                start + joined,
                f"only ciphers from {NO_BASELINE}",
                [by_testssl[official][1] for official in [*bare, *bad] if official in by_testssl],
                words=[official for official in bad if official in more],
                vector=f"CVSS:3.1/{self.results.catalogue.checks['TLS.CHAIN'].vector}" if bare else "",
            )
        doubt = self.doubt(more, by_testssl.keys() - by_nmap, "ciphers")
        if ciphers and self.status != "complete":  # the list grows during the scan
            doubt = f"{self.why}. {doubt}".strip()
        shown = [place for _, place in by_testssl.values()]
        self.say("TLS.CIPHER", bool(ciphers), f"{len(ciphers)} ciphers were found.", doubt, shown)

    def name(self) -> None:
        if not self.endpoint.name:
            self.results.judge(
                "TLS.NAME", self.endpoint, self.sources, INCONCLUSIVE, "No host name was tested, only the address."
            )
            return
        rows = self.found("cert_trust")
        bad = [row["finding"] for row in rows if row["severity"] != "OK"]
        if bad:
            self.issue(
                "TLS.NAME",
                "The certificate is for another name",
                "; ".join(bad),
                f"a certificate for {self.endpoint.name}",
                ["cert_trust", "cert_commonName", "cert_subjectAltName"],
            )
        names = ["cert_trust", "cert_commonName", "cert_subjectAltName"]
        self.say("TLS.NAME", bool(rows), "The name was compared with the certificate.", rows=names)

    def chain(self) -> None:
        rows, ends = self.found("cert_chain_of_trust"), filter(None, map(date_in, self.found("cert_notAfter")))
        failed = [row["finding"] for row in rows if not row["finding"].startswith("passed")]
        own = any(end <= self.scanned for end in ends)  # otherwise a certificate between it and the authority expired
        bad = [text for text in failed if "expired" not in text or not own]
        if bad:
            between = [date for date in map(date_in, self.found("intermediate_cert_notAfter")) if date]
            late = [f"an intermediate certificate expired on {end:%Y-%m-%d}" for end in between if end <= self.scanned]
            self.issue(
                "TLS.CHAIN",
                "The certificate is not trusted",
                "; ".join(bad + late),
                "a certificate from an authority that clients trust",
                ["cert_chain_of_trust", "cert_caIssuers", "intermediate_cert_notAfter"],
            )
        elif failed:  # an expired certificate is one problem, not two
            self.results.judge(
                "TLS.CHAIN",
                self.endpoint,
                self.sources,
                INCONCLUSIVE,
                "Whether the authority is trusted cannot be said, because the certificate has expired. See TLS.EXPIRY.",
            )
            return
        issuer = ", ".join(dict.fromkeys(row["finding"] for row in self.found("cert_caIssuers")))
        text = "The chain of certificates was checked against five lists of trusted authorities."
        text += f" It comes from {issuer}." if issuer else ""
        if "--add-ca" in self.command.argv:
            text += " The company's own authority was on the lists too. If the certificate comes from there, it is good"
            text += " only for clients that trust the company's own authority."
        self.say("TLS.CHAIN", bool(rows), text, rows=["cert_chain_of_trust", "cert_caIssuers"])

    def expiry(self) -> None:
        ends, begins = (
            sorted(filter(None, map(date_in, self.found(name)))) for name in ("cert_notAfter", "cert_notBefore")
        )
        rows, days = ["cert_notBefore", "cert_notAfter", "cert_expirationStatus"], self.results.catalogue.warning_days
        if ends and begins:
            left = (ends[0] - self.scanned).days
            if ends[0] <= self.scanned:
                self.issue(
                    "TLS.EXPIRY",
                    "The certificate has expired",
                    f"expired on {ends[0]:%Y-%m-%d}",
                    "a valid certificate",
                    rows,
                )
            elif begins[-1] > self.scanned:
                self.issue(
                    "TLS.EXPIRY",
                    "The certificate is not valid yet",
                    f"not valid before {begins[-1]:%Y-%m-%d}",
                    "a valid certificate",
                    rows,
                )
            elif left < days:
                self.issue(
                    "TLS.EXPIRY",
                    "The certificate expires soon",
                    f"expires in {left + 1} days, on {ends[0]:%Y-%m-%d}",
                    f"valid for at least {days} days",
                    rows,
                    soon=True,
                )
        self.say("TLS.EXPIRY", bool(ends and begins), f"Valid until {ends[0]:%Y-%m-%d}." if ends else "", rows=rows)

    def key(self) -> None:
        rows, bad, strange = self.found("cert_keySize"), [], []
        for row in rows:
            found = re.match(r"([A-Z]+)[^0-9]*([0-9]+)", row["finding"])
            least = {"RSA": self.allowed["rsa_key_size"], "EC": self.allowed["ecdh_param_size"], "DSA": 99_999}
            if not found or found[1] not in least:
                strange.append(row["finding"])
            elif int(found[2]) < least[found[1]]:  # DSA is never good enough
                bad.append(row["finding"])
        if bad:
            self.issue(
                "TLS.KEY",
                "The key of the certificate is too short",
                "; ".join(bad),
                f"RSA with {self.allowed['rsa_key_size']} bits or more",
                ["cert_keySize"],
            )
        doubt = f"The baseline has no rule for {'; '.join(strange)}." if strange else ""
        self.say("TLS.KEY", bool(rows), "; ".join(row["finding"] for row in rows), doubt, ["cert_keySize"])


def lists_of_nmap(command: SavedCommand | None) -> dict[str, list[str]]:
    """The ciphers of each TLS version. Empty if Nmap got no list."""
    found = {}
    for host in nmap.hosts_in(command.stdout.with_suffix(".xml")) if command else ():
        for table in host.iterfind(".//script[@id='ssl-enum-ciphers']/table"):
            names = [name.text or "" for name in table.iterfind("table[@key='ciphers']/table/elem[@key='name']")]
            found[table.get("key", "")] = [name.replace("TLS_AKE_WITH_", "TLS_") for name in names]  # only in TLS 1.3
    return found


def rows_in(data: object) -> Iterator[dict]:
    """Every entry with a severity, wherever it stands in the report."""
    if isinstance(data, dict):
        if isinstance(data.get("severity"), str) and isinstance(data.get("id"), str):
            yield {"finding": "", **data}
        for value in data.values():
            yield from rows_in(value)
    elif isinstance(data, list):
        for value in data:
            yield from rows_in(value)


def date_in(row: dict) -> datetime | None:
    try:
        return datetime.fromisoformat(f"{row['finding'].strip()}:00+00:00")
    except ValueError:
        return None
