"""Names for ports that Nmap could not identify.

It runs the restricted build nerva-db: only databases and message queues, and no check that logs in.
"""

from __future__ import annotations

from pathlib import Path

from kudo.facts import Facts
from kudo.results import Endpoint
from kudo.run import Run, SavedCommand, rows
from kudo.services import Label
from kudo.tools import nmap

NAME = "nerva"
NEEDS = ("nmap",)  # if one of these steps finds something new, this one is done again
VERSION = "1.94.8, restricted build"
LIMIT = 125
# Fragile equipment: a wrong message can stop a machine
INDUSTRIAL = {102, 502, 789, 1911, 1962, 2404, 2455, 4840, 4911, 5007, 9600, 18245, 20000, 20547, 44818, 47808}
MEDICAL = {104, 2761, 2762, 11112}


def plan(hosts: dict[str, nmap.Host]) -> tuple[list[nmap.Port], list[nmap.Port]]:
    """The ports to test, and the ports that are left alone although nobody knows them."""
    unnamed = [port for host in hosts.values() for port in host.open("tcp") if not port.named]
    fragile = {*nmap.PRINTERS, *INDUSTRIAL, *MEDICAL}
    return [port for port in unnamed if port.number not in fragile], [
        port for port in unnamed if port.number in fragile
    ]


def collect(run: Run) -> None:
    hosts = nmap.read(run.attempts(nmap.NAME), run.scope.addresses())
    if all(host.status["tcp"] == "missing" for host in hosts.values()):
        run.skip(NAME, "The port scan has no result, so the unknown ports are not known.", "incomplete")
        return
    todo, left = plan(hosts)
    todo = [port for port in todo if run.wants(Endpoint(port.address, port.number))]
    if not todo:
        alone = (
            f" {', '.join(port.text for port in left)} is left alone, because such equipment is fragile."
            if left
            else ""
        )
        run.skip(
            NAME, "Nmap named the service of every open port." if not left else f"There is no port to test.{alone}"
        )
        return
    attempt = run.attempt(NAME)

    def test(port: nmap.Port) -> None:
        host = f"[{port.address}]" if ":" in port.address else port.address
        name = f"{port.address.replace(':', '_')}_{port.number}"
        argv = ["nerva-db", "--json", "-v", "-w", "1000", "-t", f"{host}:{port.number}"]
        run.command(attempt, name, argv, LIMIT, about={"address": port.address, "port": str(port.number)})

    run.parallel(test, todo, workers=8)
    run.finish(attempt, VERSION)


def labels(run: Run, facts: Facts | None = None) -> dict[tuple[str, int], Label]:
    """What Nerva says about each port. facts: where the evidence goes, or None while the scan is running."""
    found = {}
    if facts is None:
        run.trusted = [folder for folder in run.attempts(NAME) if run.is_trusted(folder)]
    for folder, command in run.commands():
        label = read(folder, command, facts)
        if label:
            found[command.about["address"], int(command.about["port"])] = label
    return found


def read(folder: Path, command: SavedCommand, facts: Facts | None) -> Label | None:
    for number, line, row in rows(command.stdout):
        name = str(row.get("protocol") or "").lower()
        if not name:
            continue
        asks = (row.get("metadata") or {}).get("auth_required")
        source = f"{NAME}/{folder.name}"
        evidence = (
            facts.results.evidence(source, command.stdout, number, line, command=command.argv, time=command.started)
            if facts
            else ""
        )
        return Label(name, source, asks if isinstance(asks, bool) else None, bool(row.get("tls")), evidence)
    return None


def judge(run: Run, facts: Facts) -> None:
    facts.labels = labels(run, facts)
    for address, number in facts.labels:
        facts.hosts[address].elsewhere.add(number)
