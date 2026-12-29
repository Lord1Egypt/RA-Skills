"""Known vulnerabilities and support dates for the versions that Nmap saw. Nothing is sent to anybody.

A version is only a hint, because vendors fix flaws without changing it. So a match never counts as confirmed, and an
empty answer never counts as clean.
"""

from __future__ import annotations

import json
import re
import subprocess
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from kudo.facts import Facts
from kudo.results import INCONCLUSIVE, NOT_APPLICABLE, PARTIAL, Endpoint
from kudo.run import Run, SavedCommand, text_of
from kudo.tools import nmap

NAME = "versions"
NEEDS = ("nmap",)  # if one of these steps finds something new, this one is done again
VERSION = "grype 0.124.0"
CACHE = Path("/cache")
DATABASE, DATES = CACHE / "grype" / "6" / "vulnerability.db", CACHE / "endoflife.json"
DATES_FROM = "https://endoflife.date/api/v1/products/full"
OLD = 14  # days after which the data should be renewed
SETTINGS = {
    "GRYPE_DB_CACHE_DIR": str(CACHE / "grype"),
    "GRYPE_DB_AUTO_UPDATE": "false",
    "GRYPE_DB_VALIDATE_AGE": "false",
    "GRYPE_CHECK_FOR_APP_UPDATE": "false",
}
# Nmap and the vulnerability data use other names for these products. Without them, the answer is empty
OTHER_NAMES = {
    "mysql:mysql": "oracle:mysql",
    "igor_sysoev:nginx": "f5:nginx",
    "vsftpd:vsftpd": "vsftpd_project:vsftpd",
    "redislabs:redis": "redis:redis",
    "isc:bind": "isc:bind",
}
# Nmap knows their version, but gives them no official name, or one without the version
WITHOUT_NAME = {"Docker": ("docker", "docker"), "MongoDB": ("mongodb", "mongodb")}


@dataclass(frozen=True)
class Product:
    vendor: str
    name: str
    version: str

    @property
    def cpe(self) -> str:
        return f"cpe:/a:{self.vendor}:{self.name}:{self.version}"

    @property
    def text(self) -> str:
        return f"{self.name} {self.version}"

    @property
    def file(self) -> str:
        return re.sub(r"[^A-Za-z0-9.-]", "_", f"{self.vendor}_{self.name}_{self.version}")


def product_of(port: nmap.Port) -> Product | None:
    """The product with its version, under the name that the vulnerability data uses."""
    for cpe in port.cpes:
        parts = cpe.removeprefix("cpe:/").split(":")
        if len(parts) >= 4 and parts[0] == "a" and parts[3]:
            vendor, _, name = OTHER_NAMES.get(f"{parts[1]}:{parts[2]}", f"{parts[1]}:{parts[2]}").partition(":")
            # Newer MariaDB servers greet with 5.5.5-10.11.6-MariaDB, so that old programs talk to them
            version = re.match(r"(?:5\.5\.5-(?=1\d\.))?(\w[\w.+]*(?:-P\d+)?)", parts[3].replace("%2b", "+"))
            return Product(vendor, name, version[1]) if version else None
    version = re.match(r"\d[\w.+]*+(?! or | after )", port.version)  # "6.1 or later" is no version
    return Product(*WITHOUT_NAME[port.product], version[0]) if version and port.product in WITHOUT_NAME else None


# --- the data


def update(say: Callable[[str], None], run: Callable = subprocess.run) -> bool:
    """Downloads the current data. This is the only moment when this step uses the internet."""
    say("The list of known vulnerabilities is being downloaded. It needs about 4 GB of space and some minutes.")
    done = run(
        ["grype", "db", "update"],
        env={"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp", **SETTINGS},  # noqa: S108
        stdin=subprocess.DEVNULL,
        check=False,
    )
    if done.returncode != 0:
        say("The download failed. The old data, if there is any, is still in use.")
        return False
    request = urllib.request.Request(DATES_FROM, headers={"User-Agent": "curl/8"})  # noqa: S310 - a fixed address
    with urllib.request.urlopen(request, timeout=60) as reply:  # noqa: S310
        content = reply.read(50_000_000)
    json.loads(content)
    DATES.write_bytes(content)
    say(f"The data is ready: {state_of_data()}")
    return True


def state_of_data() -> str:
    """The dates of both lists, or an empty text if one is missing."""
    if not DATABASE.is_file() or not DATES.is_file():
        return ""
    dates = json.loads(DATES.read_text(encoding="utf-8")).get("generated_at", "")[:10]
    built = datetime.fromtimestamp(DATABASE.stat().st_mtime, UTC).date()
    return f"known vulnerabilities from {built}, support dates from {dates}"


def age_of_data(today: date) -> int:
    return (today - datetime.fromtimestamp(DATABASE.stat().st_mtime, UTC).date()).days


# --- commands


def collect(run: Run) -> None:
    hosts = nmap.read(run.attempts(nmap.NAME), run.scope.addresses())
    if all(host.status["tcp"] == "missing" for host in hosts.values()):
        run.skip(NAME, "The port scan has no result, so no version is known.", "incomplete")
        return
    products = sorted(
        {product for host in hosts.values() for port in host.open("tcp") if (product := product_of(port))},
        key=lambda product: product.text,
    )
    if not products:
        run.skip(NAME, "No service told its version.")
        return
    if not state_of_data():
        reason = "The data about known vulnerabilities is missing. The command kudo update downloads it."
        run.skip(NAME, reason, "incomplete")
        return
    attempt = run.attempt(NAME)
    attempt.write("data.txt", state_of_data() + "\n")
    everything = json.loads(DATES.read_text(encoding="utf-8"))["result"]
    for product in products:
        found = support_entry(everything, product)
        if found:
            attempt.write(f"{product.file}.support.json", json.dumps(found, indent=1) + "\n")
        argv = ["grype", product.cpe, "-o", "json", "--by-cve"]
        run.command(
            attempt,
            product.file,
            argv,
            300,
            env=SETTINGS,
            log_stdout=False,
            about={"vendor": product.vendor, "name": product.name, "version": product.version},
        )
    run.finish(attempt, VERSION)


def support_entry(products: list[dict], product: Product) -> dict | None:
    """The product in the list of support dates, by its ID or by its name."""
    wanted = f":{product.vendor}:{product.name}"
    for entry in products:
        if any(
            item.get("type") == "cpe" and item.get("id", "").endswith(wanted) for item in entry.get("identifiers", [])
        ):
            return entry
    return next((entry for entry in products if product.name in (entry.get("name"), *entry.get("aliases", []))), None)


# --- judging


def judge(run: Run, facts: Facts) -> None:
    """Every address gets an answer, even if there was nothing to look up. An answer of an earlier attempt counts, if a
    later one has none for the same product."""
    commands: dict[str, tuple[Path, SavedCommand]] = {}
    for folder, command in run.commands():
        if command.outcome == "finished" or command.name not in commands:
            commands[command.name] = folder, command
    if not commands and run.steps().get(NAME, {}).get("outcome") == "incomplete":
        return  # the checks stay missing, with the reason of this step
    last = next(iter(commands.values()), (None, None))[0]
    general = f"{NAME}/{last.name}" if last else NAME
    for host in facts.hosts.values():
        whole, known, unknown, open_dates = Endpoint(host.address), [], [], []
        if host.status["tcp"] != "assessed":
            for check_id in ("CVE.VERSION", "SVC.SUPPORT"):
                facts.results.judge(check_id, whole, [general], INCONCLUSIVE, host.open_question())
            continue
        for port in host.open("tcp"):
            product = product_of(port)
            folder, command = commands.get(product.file, (None, None)) if product else (None, None)
            source, restricted = f"{NAME}/{folder.name}" if folder else NAME, (folder or Path()) / "restricted"
            day = date.fromisoformat(command.started[:10]) if command else datetime.now(UTC).date()
            data = text_of(restricted / "data.txt").strip()
            matches, vague = matches_of(command.stdout) if command and command.outcome == "finished" else (None, [])
            place = Endpoint(host.address, port.number)
            if matches is None:
                unknown.append(port.text)
            else:
                known.append(f"{product.text} on {port.text}")
                rest = left_out(vague)
                known[-1] += f" ({rest})" if rest and not matches else ""
                if matches:
                    text = summary(matches) + (f". {rest[0].upper()}{rest[1:]}." if rest else "")
                    proof = facts.results.evidence(
                        source,
                        command.stdout,
                        1,
                        f"{product.cpe}: {text} ({data})",
                        command=command.argv,
                        time=command.started,
                    )
                    facts.results.issue(
                        "CVE.VERSION",
                        whole,
                        [source],
                        f"{product.text} has known vulnerabilities",
                        text,
                        "a version without known vulnerabilities, or proof that the vendor has fixed them",
                        [proof],
                        cves=[match[0] for match in matches],
                        place=place,
                        condition=product.name,
                    )
            path = restricted / f"{product.file}.support.json" if product and folder else None
            cycle = (
                cycle_of(json.loads(path.read_text(encoding="utf-8")), product.version)
                if path and path.is_file()
                else None
            )
            if not cycle:
                open_dates.append(port.text)
            elif ended(cycle, day):
                proof = facts.results.evidence(
                    source, path, 0, json.dumps(cycle), command=["curl", DATES_FROM], time=f"{day}T00:00:00Z"
                )
                facts.results.issue(
                    "SVC.SUPPORT",
                    whole,
                    [source],
                    f"{product.text} gets no updates any more",
                    f"support for version {cycle.get('name')} ended on {cycle.get('eolFrom') or 'an unknown date'}",
                    "a version that still gets security updates",
                    [proof],
                    place=place,
                    condition=product.name,
                )
        ports = list(host.open("tcp"))
        if not ports:
            for check_id in ("CVE.VERSION", "SVC.SUPPORT"):
                state = NOT_APPLICABLE if not host.open_question() else PARTIAL
                facts.results.judge(check_id, whole, [general], state, "No port is open.")
            continue
        rest = f" Nmap saw no version for {', '.join(unknown)}." if unknown else ""
        facts.results.judge(
            "CVE.VERSION",
            whole,
            [general],
            INCONCLUSIVE if not known else PARTIAL if unknown or host.open_question() else "complete",
            (f"Looked up: {', '.join(known)}." if known else "") + rest,
        )
        rest = (
            f"No support date is known for {', '.join(open_dates)}." if open_dates else "Every version was looked up."
        )
        facts.results.judge(
            "SVC.SUPPORT",
            whole,
            [general],
            "complete"
            if not open_dates and not host.open_question()
            else PARTIAL
            if len(open_dates) < len(ports)
            else INCONCLUSIVE,
            rest,
        )


def matches_of(path: Path) -> tuple[list[tuple[str, float, bool]] | None, list[str]]:
    """Number, score and "known to be exploited" for each match. None: the answer cannot be read. The second part:
    entries that fit every version, because they name none. They say nothing about this one, so they do not count."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, []
    found: dict[str, tuple[str, float, bool]] = {}
    vague = {}
    for match in data.get("matches") or []:
        about = match.get("vulnerability") or {}
        number, exploited = str(about.get("id", "")), bool(about.get("knownExploited"))
        limits = [str((one.get("found") or {}).get("versionConstraint", "")) for one in match.get("matchDetails") or []]
        if not re.fullmatch(r"CVE-\d{4}-\d{4,}", number):
            continue
        if limits and all(limit.startswith("none") for limit in limits):
            vague[number] = f"{number} (known to be exploited)" if exploited else number
            continue
        scores = [entry.get("metrics", {}).get("baseScore") or 0 for entry in about.get("cvss") or []]
        found[number] = (number, max(scores, default=0), exploited)
    return sorted(found.values(), key=lambda match: (not match[2], -match[1], match[0])), list(vague.values())


def summary(matches: list[tuple[str, float, bool]]) -> str:
    exploited = sum(match[2] for match in matches)
    top = ", ".join(f"{number} ({score})" for number, score, _ in matches[:3])
    return (
        f"{len(matches)} known CVE{'' if len(matches) == 1 else 's'}, {exploited} of them known to be exploited. "
        f"First: {top}"
    )


def left_out(vague: list[str]) -> str:
    """What is said about the entries that name no version. A person can look them up."""
    if not vague:
        return ""
    rest = "it does not count" if len(vague) == 1 else "they do not count"
    return f"for {', '.join(sorted(vague))}, the data names no version, so {rest}"


def cycle_of(entry: dict, version: str) -> dict | None:
    """The release line of a version, such as 7.0 for 7.0.15. The longest name that fits counts."""
    fits = [
        cycle
        for cycle in entry.get("releases", [])
        if version == cycle.get("name")
        or version.startswith(f"{cycle.get('name')}.")
        or re.match(rf"{re.escape(str(cycle.get('name')))}(?!\d)", version)
    ]
    return max(fits, key=lambda cycle: len(str(cycle.get("name"))), default=None)


def ended(cycle: dict, day: date) -> bool:
    date_text = cycle.get("eolFrom")
    return date.fromisoformat(date_text) <= day if date_text else bool(cycle.get("isEol"))
