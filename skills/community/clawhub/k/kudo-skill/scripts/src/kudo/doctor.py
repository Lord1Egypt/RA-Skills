"""Checks before a scan: are all tools there in the tested version, and can this network be trusted?"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from kudo import __version__
from kudo.command import kudo
from kudo.lookup import Providers, Resolver, dns_state
from kudo.tools import versions

SELECTED = Path("/opt/kudo/config/nuclei-selected.txt")
REVIEWED = 6_414  # checks of the safe Nuclei profile with templates 10.5.4
LOGIN_CHECKS = re.compile(r"\b(?:ssh|ldap|smpp|clickhouse|sccp|neo4j)\b", re.I)
RAW_PACKETS = ("nmap", "-sS", "-n", "-Pn", "-p", "1", "127.0.0.1")


@dataclass(frozen=True)
class Tool:
    name: str
    version: str
    command: tuple[str, ...]
    pattern: str = r"(\d+\.\d+(?:\.\d+)?)"


def package(tool: str) -> tuple[str, ...]:
    """For tools that do not print their version."""
    return f"/opt/{tool}/bin/python", "-I", "-c", f"import importlib.metadata as m; print(m.version('{tool}'))"


TOOLS = (
    Tool("nmap", "7.993", ("nmap", "--version"), r"Nmap version (\S+)"),
    Tool("bbot", "3.1.1", package("bbot")),
    Tool("testssl.sh", "3.2.5", ("testssl.sh", "--version"), r"version (\d+\.\d+\.\d+)"),
    Tool("nuclei", "3.11.1", ("nuclei", "-version"), r"Version: v(\S+)"),
    Tool("ssh-audit", "4.0.0", package("ssh-audit")),
    Tool("baddns", "2.5.0", package("baddns")),
    Tool("dnsrecon", "1.7.0", package("dnsrecon")),
    Tool("naabu", "2.8.0", ("naabu", "-version"), r"Version: v?(\S+)"),
    Tool("grype", "0.124.0", ("grype", "version"), r"Version:\s+(\S+)"),
)


def count_selected() -> int:
    return len(SELECTED.read_text().splitlines()) if SELECTED.is_file() else 0


def output_of(run: Callable, argv: tuple[str, ...]) -> str:
    try:
        done = run(list(argv), capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"cannot start: {error}"
    return re.sub(r"\x1b\[[0-9;]*m", "", done.stdout + done.stderr)


def examine(
    run: Callable,
    dns: Resolver,
    say: Callable[[str], None],
    providers: Providers,
    count_checks: Callable[[], int] = count_selected,
    data: str | None = None,
    age: int | None = None,
) -> bool:
    """Says one line for each check. Returns whether kudo can scan."""
    good = True
    data = versions.state_of_data() if data is None else data
    age = (versions.age_of_data(datetime.now(UTC).date()) if data else 0) if age is None else age

    def line(state: str, name: str, text: str) -> None:
        nonlocal good
        good = good and state != "problem"
        say(f"{state:<8} {name:<14} {text}")

    line("ok", "kudo", __version__)
    for tool in TOOLS:
        output = output_of(run, tool.command)
        found = re.search(tool.pattern, output)
        version = found[1] if found else output.strip().splitlines()[-1][:80] if output.strip() else "no answer"
        same = bool(found) and version == tool.version
        line("ok" if same else "problem", tool.name, version if same else f"{version}, expected {tool.version}")

    nerva = output_of(run, ("nerva-db", "-c")).partition("Detection Plugins")[2]
    logins = sorted({name.lower() for name in LOGIN_CHECKS.findall(nerva)})
    line(
        "problem" if logins or not nerva.strip() else "ok",
        "nerva-db",
        f"has checks that try a login: {', '.join(logins)}"
        if logins
        else "without the checks that try a login"
        if nerva.strip()
        else "cannot list its checks",
    )
    selected = count_checks()
    line(
        "ok" if selected == REVIEWED else "problem",
        "nuclei checks",
        f"{selected:,}" if selected == REVIEWED else f"{selected:,}, but {REVIEWED:,} were reviewed",
    )
    line(
        "ok" if len(providers) else "problem",
        "providers",
        f"{len(providers):,} address ranges of CDN and cloud providers"
        if len(providers)
        else "the list of CDN and cloud providers is missing, so nobody is warned about their addresses",
    )
    if not data:
        line(
            "warning",
            "versions",
            f"the lists of known vulnerabilities and support dates are missing. Get them: {kudo('update')}",
        )
    elif age > versions.OLD:
        line("warning", "versions", f"{data}. That is {age} days ago. Renew them with: {kudo('update')}")
    else:
        line("ok", "versions", data)
    raw = output_of(run, RAW_PACKETS)
    line(
        "ok" if "Nmap done: 1 IP" in raw else "problem",
        "raw packets",
        "allowed" if "Nmap done: 1 IP" in raw else "not allowed. Nmap needs them for its port scan",
    )
    state = dns_state(dns)
    line(
        "ok" if state == "direct" else "warning",
        "DNS",
        {
            "direct": "real DNS servers answer",
            "redirected": "this network redirects DNS questions. kudo asks you to confirm the address of every name",
            "invents": "this network answers for names that do not exist. Names cannot be scanned from here",
        }[state],
    )
    return good
