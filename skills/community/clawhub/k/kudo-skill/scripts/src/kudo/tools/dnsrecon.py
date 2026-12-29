"""DNS records and name servers."""

from __future__ import annotations

import json
from pathlib import Path

from kudo.dnschecks import Verdicts, check_records
from kudo.facts import Facts
from kudo.lookup import REAL_ANSWERS, Answer, Dig, Record, parse_dig
from kudo.questions import FILE, Live, Saved, first_resolver, forbidden_servers
from kudo.results import Endpoint
from kudo.run import Run, SavedCommand, commands_of, lines_of
from kudo.targets import Row
from kudo.tools.baddns import names_in, needed

NAME = "dnsrecon"
VERSION = "1.7.0"
LIMIT = 300
COMPILE = "named-compilezone -q -i none -k ignore -n ignore -m ignore -f text -F text -s full".split()
SIGNATURES = ("SOA", "RRSIG", "NSEC", "NSEC3", "NSEC3PARAM", "DNSKEY", "DS", "CDS", "CDNSKEY")  # the server makes them
VALUES = {"NS": "target", "MX": "exchange", "CNAME": "target", "TXT": "strings", "SPF": "strings", "SRV": "target"}


def collect(run: Run) -> None:
    if not needed(run, NAME):
        return
    attempt = run.attempt(NAME)
    resolver, names = first_resolver(), names_in(run)
    live = Live(attempt.restricted / FILE, Dig(), resolver)

    def test(row: Row) -> None:
        forbidden = forbidden_servers(live, run.scope, row.value)
        if forbidden:  # DNSRecon asks every name server of the domain
            reason = f"DNSRecon did not run for {row.value}, because {', '.join(forbidden)}."
            run.log.add("skipped", reason, level="warning", tool=NAME, target_id=row.target_id)
            return
        argv = [
            "dnsrecon",
            "-d",
            row.value,
            *(["-n", resolver] if resolver else []),
            "-t",
            "std,caa",
            "--disable_check_recursion",
            "--disable_check_bindversion",
        ]  # kudo asks the name servers itself, except the excluded ones
        run.command(
            attempt,
            row.value,
            [*argv, "-j", f"{row.value}.json"],
            LIMIT,
            target_id=row.target_id,
            about={"name": row.value},
            cwd=attempt.restricted,
            env={"HOME": str(attempt.restricted.absolute())},  # its log would mix all clients in one file
        )

    run.parallel(test, [row for row in names if row.kind == "domain"], workers=4)
    if not run.stop.is_set():
        check_records(Verdicts(live, run.scope, None, ""), names)
    for domain, text in run.settings.zone_files.items():
        attempt.write(f"{domain}.zone", text)
        argv = [*COMPILE, "-o", f"{domain}.export", domain, f"{domain}.zone"]
        run.command(
            attempt,
            f"zone-{domain}",
            argv,
            60,
            about={"zone": domain},
            cwd=attempt.restricted,
            outputs=[f"{domain}.export"],
        )
    run.finish(attempt, VERSION, stopped=run.stop.is_set())


def judge(run: Run, facts: Facts) -> None:
    if not run.trusted:
        return
    folder = run.best()
    source = f"{NAME}/{folder.name}"
    saved = Saved(folder / "restricted" / FILE)
    check_records(Verdicts(saved, run.scope, facts.results, source), names_in(run))
    for command in commands_of(folder):
        if "zone" in command.about:
            compare_export(facts, source, command, saved.everything())
        else:
            records(facts, source, command)


def records(facts: Facts, source: str, command: SavedCommand) -> None:
    """The records that DNSRecon found, as a second source for the ones that kudo asked for."""
    path: Path = command.stdout.parent / f"{command.name}.json"
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    for row in rows if isinstance(rows, list) else []:
        kind = str(row.get("type", ""))
        if kind in ("ScanInfo", "info", "SOA", "") or row.get("zone_server"):
            continue  # names from an open zone transfer stay in the restricted file
        owner = str(row.get("name") or row.get("domain") or command.name).lower()
        value = str(row.get(VALUES.get(kind, "address")) or row.get("address") or "")
        about = {"owner": owner, "type": kind, "value": value, "by": "DNSRecon"}
        facts.results.observe(
            Endpoint(name=command.name), "DNS record", f"{owner} {kind} {value}", [source, "DNSRecon"], [], about
        )


def compare_export(facts: Facts, source: str, command: SavedCommand, answers: list[Answer]) -> None:
    """The differences between the client's zone export and the answers."""
    domain = command.about["zone"]
    path = command.stdout.parent / f"{domain}.export"

    def key(record: Record) -> tuple[str, str, str]:
        return record.owner, record.rtype, record.value if record.rtype == "TXT" else record.value.lower()

    def inside(name: str) -> bool:
        return name == domain or name.endswith("." + domain)

    export = {}  # record: its line
    for number, line in enumerate(lines_of(path), start=1):
        for record in parse_dig(domain, "", line).records:
            if record.rtype not in SIGNATURES:
                export.setdefault(key(record), (record, number, line))
    if not export:
        return
    cuts = [owner for owner, rtype, _ in export if rtype == "NS" and owner != domain]
    asked = {(answer.name, answer.rtype) for answer in answers if answer.status in REAL_ANSWERS}
    names = {name for name, _ in asked}
    seen = {}
    for answer in answers:
        for record in answer.records:
            below_a_cut = any(record.owner == cut or record.owner.endswith("." + cut) for cut in cuts)
            if inside(record.owner) and record.rtype not in SIGNATURES and not below_a_cut:
                seen.setdefault(key(record), (record, answer))

    def report(record: Record, text: str, evidence: str) -> None:
        about = {"owner": record.owner, "type": record.rtype, "value": record.value}
        value = f"{record.owner} {record.rtype} {record.value} {text}"
        facts.results.observe(Endpoint(name=domain), "zone export", value, [source], [evidence], about)

    for place, (record, number, line) in export.items():
        if place in seen:
            continue
        if (record.owner, record.rtype) in asked:
            text = "is in the export, but the name servers do not give it out"
        else:
            nobody = "Nobody asked for this name" if record.owner not in names else "Nobody asked for this type"
            text = f"is only in the export. {nobody}"
        report(
            record, text, facts.results.evidence(source, path, number, line, command=command.argv, time=command.started)
        )
    for (owner, rtype, value), (record, answer) in seen.items():
        above = owner.split(".")
        wildcards = [("*." + ".".join(above[start:]), rtype, value) for start in range(1, len(above))]
        if (owner, rtype, value) not in export and not any(place in export for place in wildcards):
            proof = facts.results.evidence(
                source,
                command.stdout.parent / FILE,
                0,
                answer.raw,
                command=["dig", answer.name, answer.rtype],
                time=answer.time,
            )
            report(record, "is given out by the name servers, but is not in the export", proof)
