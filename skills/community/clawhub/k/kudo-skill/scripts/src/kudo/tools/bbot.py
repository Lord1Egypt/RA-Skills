"""A second look at every website. It uses the ports that Nmap found."""

from __future__ import annotations

import json
import re
from pathlib import Path

from kudo.facts import Facts
from kudo.results import Endpoint
from kudo.run import Run, rows
from kudo.targets import Sites
from kudo.tools import nmap
from kudo.tools.baddns import prepare_home

NAME = "bbot"
NEEDS = ("nmap",)  # if one of these steps finds something new, this one is done again
VERSION = "3.1.1"
MARK = Path("/opt/bbot/installed-mark")
# DNS is left to BadDNS: the DNS modules of BBOT also ask name servers that are excluded
MODULES = (
    "http",
    "wafw00f",
    "badsecrets",
    "git",
    "gitlab_onprem",
    "ntlm",
    "aspnet_bin_exposure",
    "ajaxpro",
    "iis_shortnames",
)
SETTINGS = (
    "interactsh_disable=true",
    "modules.speculate.essential_only=true",
    "dns.threads=50",
    "web.http_retries=1",
    "modules.http.threads=100",
    "modules.iis_shortnames.detect_only=true",
)
FILES = ("git",)
ONLY_INFORM = ("ntlm", "gitlab_onprem")  # the name of a machine, and that there is a GitLab
KEPT = ("name", "severity", "confidence", "url", "full_url", "cves")  # the other fields can repeat a secret
SECRET = re.compile(r"\bSecret: \[(.*?)\](?= Product Type: \[|\s*$)")


def collect(run: Run) -> None:
    hosts = nmap.read(run.attempts(nmap.NAME), run.scope.addresses())
    if all(host.status["tcp"] == "missing" for host in hosts.values()):
        run.skip(NAME, "The port scan has no result, so there is nothing to test.", "incomplete")
        return
    sites = Sites(run.scope)
    targets = [
        f"{name or (f'[{host.address}]' if ':' in host.address else host.address)}:{port.number}"
        for host in hosts.values()
        for port in host.open("tcp")
        if port.number not in nmap.PRINTERS
        for name in sites.of(host.address)
        if run.wants(Endpoint(host.address, port.number, name=name))
    ]
    if not targets:
        run.skip(NAME, "No open port was found.")
        return
    prepare_home()
    if MARK.is_file():  # nothing has to be installed for these modules
        cache = Path.home() / ".bbot" / "cache"
        cache.mkdir(parents=True, exist_ok=True)
        (cache / MARK.read_text(encoding="utf-8").strip()).touch()
    attempt = run.attempt(NAME, lambda command: not finished(command.stdout.parent.parent))
    attempt.write("targets.txt", "".join(f"{target}\n" for target in targets))
    excluded = [str(network) for network in run.scope.exclusions]
    excluded += [row.value for row in run.scope.rows if row.rule == "exclude" and row.is_name]
    attempt.write("exclude.txt", "".join(f"{entry}\n" for entry in excluded))
    argv = [
        "bbot",
        "-t",
        "./targets.txt",
        *(["-b", "./exclude.txt"] if excluded else []),
        "--strict-scope",
        "-m",
        *MODULES,
        "-em",
        "excavate",
        "-om",
        "json",
        "csv",
        "txt",
        "-n",
        "scan",
        "-o",
        ".",
        "-y",
        "-d",
        "--no-color",
        "--no-deps",
        "-c",
        *SETTINGS,
    ]
    run.command(attempt, "bbot", argv, 1_800 + 60 * len(targets), cwd=attempt.restricted, outputs=["scan"])
    run.finish(attempt, VERSION)


def finished(folder: Path) -> bool:
    """Its exit code is 0 even after a stop. Only its last record tells."""
    states = [
        row.get("data_json", {}).get("status")
        for _, _, row in rows(folder / "restricted" / "scan" / "output.json")
        if row.get("type") == "SCAN"
    ]
    return bool(states) and states[-1] == "FINISHED"


def judge(run: Run, facts: Facts) -> None:
    for folder, command in run.commands():
        path = folder / "restricted" / "scan" / "output.json"
        for number, _, row in rows(path):
            places = places_of(run, facts, str(row.get("netloc") or ""))
            if not places or row.get("type") not in ("FINDING", "WAF", "TECHNOLOGY", "URL_HINT", "CODE_REPOSITORY"):
                continue
            source, data = f"{NAME}/{folder.name}", row.get("data_json") or {}
            module, text = str(row.get("module", "")), str(data.get("description") or row.get("data") or data)
            for secret in SECRET.findall(text):
                for word in secret.split():
                    if not word.endswith(":"):  # so that it is masked in the results of every other tool too
                        run.redactor.learn(word)
            text = SECRET.sub("Secret: [not shown]", text)
            about = {name: row.get(name) for name in ("type", "module", "host", "netloc", "timestamp")}
            view = json.dumps(
                {**about, **{name: data.get(name) for name in KEPT if data.get(name)}, "description": text}
            )
            evidence = [facts.results.evidence(source, path, number, view, command=command.argv, time=command.started)]
            endpoint, others = places[0], [place.address for place in places[1:]]
            text += f" (or at {', '.join(others)}, BBOT does not say)" if others else ""
            level = str(data.get("severity", "")).upper()
            if row["type"] != "FINDING" or module in ONLY_INFORM or level == "INFO":
                facts.results.observe(endpoint, f"bbot {row['type'].lower()}", f"{module}: {text}", [source], evidence)
                continue
            check_id = "INF.FILES" if module in FILES else "CVE.CHECK"
            where = str(data.get("url") or data.get("full_url") or "")
            path_of_file = "/" + where.split("://", 1)[-1].partition("/")[2] if "://" in where else ""
            # One module can find several problems on one website. Each has its own name
            condition = f"{module} {data.get('name') or ''}".strip()
            condition = f"file {path_of_file}" if check_id == "INF.FILES" and path_of_file != "/" else condition
            facts.results.issue(
                check_id,
                endpoint,
                [source],
                str(data.get("name") or f"{module} matches"),
                text,
                "not readable without a login" if check_id == "INF.FILES" else "a version without this hole",
                evidence,
                condition=condition,
                cves=[str(cve).upper() for cve in data.get("cves") or []],
                tool_severity=str(data.get("severity", "")),
            )


def places_of(run: Run, facts: Facts, netloc: str) -> list[Endpoint]:
    """example.org:8080 is this port on one of the addresses of the name. BBOT does not say on which one."""
    name, _, port = netloc.rpartition(":")
    if not port.isdigit():
        return []
    name = name.strip("[]")
    if name in facts.hosts:
        return [Endpoint(name, int(port))]
    sites = Sites(run.scope)
    return [
        Endpoint(address, int(port), name=name)
        for address, host in facts.hosts.items()
        if ("tcp", int(port)) in host.ports and name in sites.of(address)
    ]
