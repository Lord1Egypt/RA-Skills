"""Names, aliases, delegation, mail and registration."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from kudo.dnschecks import BadDns, Hit, Verdicts, check_names
from kudo.facts import Facts
from kudo.lookup import Dig
from kudo.questions import FILE, Live, Saved, first_resolver
from kudo.results import INCONCLUSIVE, Endpoint
from kudo.run import Run, commands_of, lines_of, text_of
from kudo.targets import Row

NAME = "baddns"
VERSION = "2.5.0"
PROVIDERS = Path("/opt/providers/cloud_providers_v3.json")
# Zone transfers and the module NS are left out, because BadDNS then asks name servers by itself, also excluded ones.
# kudo tests both itself. BadDNS is changed in the image: it requests only the website of the name in KUDO_NAME, and
# follows no redirect. Without that, a record of the name could lead it to any other host.
MODULES = ("CNAME", "SPF", "DMARC", "MX", "WILDCARD", "DELEGATION", "TXT")
LIMIT = 300  # seconds. An alias that leads to itself makes BadDNS run forever
COLOUR = re.compile(r"\x1b\[[0-9;]*m")
FAILED = re.compile(
    r"DNS error|resolver error|No result returned|Max retries reached|TXT lookup failed"
    r"|Skipping (?:cloud provider|SRV-style) target|Skipping email checks"
)
REDIRECTED = "This network answers DNS questions itself, so nothing about DNS can be said from here."


def names_in(run: Run) -> list[Row]:
    rows = [row for row in run.scope.rows if row.outcome == "assigned" and row.is_name]
    return [row for row in rows if run.wants(Endpoint(name=row.value))]


def prepare_home() -> None:
    """The list of cloud providers, so that no tool has to download it. Without it, BadDNS and BBOT stop."""
    target = Path.home() / ".cache" / "cloudcheck" / PROVIDERS.name
    if PROVIDERS.is_file() and not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(PROVIDERS, target)


def needed(run: Run, tool: str) -> bool:
    """Says why, if a DNS tool has nothing to do."""
    if not names_in(run):
        run.skip(tool, "The targets have no names, only addresses.")
    elif run.scope.dns_state != "direct":
        run.skip(tool, REDIRECTED, "incomplete")
    else:
        return True
    return False


def collect(run: Run) -> None:
    if not needed(run, NAME):
        return
    prepare_home()
    attempt = run.attempt(NAME)
    resolver, names = first_resolver(), names_in(run)
    live = Live(attempt.restricted / FILE, Dig(), resolver)

    def test(row: Row) -> None:
        argv = ["baddns", "-d", *(["-n", resolver] if resolver else []), "-m", ",".join(MODULES)]
        argv += ["--disable-mx-gate", "--disable-negative-signatures", row.value]
        env = {"KUDO_NAME": row.value}
        run.command(attempt, row.value, argv, LIMIT, target_id=row.target_id, about={"name": row.value}, env=env)

    run.parallel(test, names, workers=4)
    if not run.stop.is_set():  # the live round: every question of the checks is asked and saved
        check_names(Verdicts(live, run.scope, None, ""), names, lambda name: read(attempt.folder, name, None), 0)
    run.finish(attempt, VERSION, stopped=run.stop.is_set())


def judge(run: Run, facts: Facts) -> None:
    names = names_in(run)
    if not run.trusted:
        return
    folder = run.best()
    source = f"{NAME}/{folder.name}"
    if not (folder / "restricted" / FILE).is_file():
        for row in names:
            facts.results.judge("DNS.NAME", Endpoint(name=row.value), [source], INCONCLUSIVE, "No answer was saved.")
        return
    verdicts = Verdicts(Saved(folder / "restricted" / FILE), run.scope, facts.results, source)
    check_names(verdicts, names, lambda name: read(folder, name, (facts, source)), facts.results.catalogue.warning_days)


def read(folder: Path, name: str, proof: tuple[Facts, str] | None) -> BadDns:
    """What BadDNS said about a name. proof: where the evidence goes, or None in the live round."""
    found = BadDns()
    command = next((command for command in commands_of(folder) if command.name == name), None)
    if not command:
        return found
    log = COLOUR.sub("", text_of(command.stderr))
    parts = re.split(r"^Starting \[([\w-]+)\] module", log, flags=re.M)
    sections = dict(zip(parts[1::2], parts[2::2], strict=True))
    finished = command.outcome == "finished" and command.exit_code == 0
    for index, (module, text) in enumerate(sections.items(), start=1):
        if not FAILED.search(text) and (finished or index < len(sections)):
            found.done.add(module)
    found.referenced = re.findall(r"Submitting WHOIS query for (\S+)", log)
    for number, line in enumerate(lines_of(command.stdout), start=1):
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
        except ValueError:
            continue
        evidence = ""
        if proof:
            facts, source = proof
            evidence = facts.results.evidence(
                source, command.stdout, number, line, command=command.argv, time=command.started
            )
        fields = [str(data.get(key) or "") for key in ("module", "signature", "confidence", "indicator", "trigger")]
        found.hits.append(Hit(*fields, evidence=evidence))
    return found
