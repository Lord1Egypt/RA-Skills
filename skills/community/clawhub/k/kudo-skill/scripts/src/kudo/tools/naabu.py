"""A second opinion about ports on which Nmap contradicts itself."""

from __future__ import annotations

from pathlib import Path

from kudo.facts import Facts
from kudo.results import Endpoint
from kudo.run import Run, SavedCommand, rows
from kudo.tools import nmap

NAME = "naabu"
NEEDS = ("nmap",)  # if one of these steps finds something new, this one is done again
VERSION = "2.8.0"
LIMIT = 300


def disputed(hosts: dict[str, nmap.Host]) -> dict[str, list[int]]:
    """Ports that were open in the port scan and silent in the service scan."""
    found = {host.address: [port.number for port in host.open("tcp") if port.disputed] for host in hosts.values()}
    return {address: ports for address, ports in found.items() if ports and ":" not in address}


def collect(run: Run) -> None:
    hosts = nmap.read(run.attempts(nmap.NAME), run.scope.addresses())
    if all(host.status["tcp"] == "missing" for host in hosts.values()):
        run.skip(NAME, "The port scan has no result, so there is nothing to compare.", "incomplete")
        return
    todo = disputed(hosts)
    if not todo:
        six = any(port.disputed for host in hosts.values() if ":" in host.address for port in host.open("tcp"))
        why = "Naabu asks only IPv4 addresses." if six else "The two scans of Nmap do not contradict each other."
        run.skip(NAME, f"{why} There is nothing to compare.")
        return
    attempt = run.attempt(NAME)
    for address, ports in todo.items():
        listed, about = ",".join(map(str, ports)), {"address": address, "ports": ",".join(map(str, ports))}
        argv = [
            "naabu",
            "-host",
            address,
            "-p",
            listed,
            "-s",
            "s",
            "-Pn",
            "-port-state",
            "-json",
            "-o",
            f"naabu-{address}.json",
            "-no-stdin",
            "-duc",
            "-nc",
        ]
        run.command(attempt, f"naabu-{address}", argv, LIMIT, about=about, cwd=attempt.restricted)
        argv = ["nmap", "-sS", *nmap.COMMON, "-p", listed, address, "-oA", f"nmap-{address}"]
        run.command(attempt, f"nmap-{address}", argv, LIMIT, about=about, cwd=attempt.restricted)
    run.finish(attempt, VERSION)


def judge(run: Run, facts: Facts) -> None:
    for folder, command in run.commands():
        if command.name.startswith("naabu-"):
            compare(facts, folder, command)


def compare(facts: Facts, folder: Path, command: SavedCommand) -> None:
    address, restricted = command.about["address"], folder / "restricted"
    says = {row.get("port"): str(row.get("state") or "open") for _, _, row in rows(restricted / f"{command.name}.json")}
    again = {
        int(entry.get("portid")): entry.find("state").get("state")
        for host in nmap.hosts_in(restricted / f"nmap-{address}.xml")
        for entry in host.iterfind("ports/port")
    }
    for number in map(int, command.about["ports"].split(",")):
        text = (
            f"{number}/tcp was open in the port scan and silent in the service scan. Asked again: Naabu says "
            f"{says.get(number, 'nothing')}, Nmap says {again.get(number, 'nothing')}."
        )
        about = {"naabu": says.get(number), "nmap": again.get(number)}
        source = [f"{NAME}/{folder.name}"]
        facts.results.observe(Endpoint(address, number), "disputed port", text, source, [], about)
