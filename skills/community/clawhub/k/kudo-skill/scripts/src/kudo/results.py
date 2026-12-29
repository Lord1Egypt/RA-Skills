"""File A: every check with its state, everything that was seen, and every reported issue with its evidence.

Nothing here starts a tool. The tool files read saved output and report it here. A check without a report stays
"missing", so a tool that fails can never look like a clean result.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import re
import shlex
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

import fastjsonschema
from cvss.exceptions import CVSSError

from kudo import __version__
from kudo.controls import Catalogue, Check, severity_of
from kudo.folders import write_private
from kudo.logs import KEPT, MARGIN, visible
from kudo.redact import Redactor
from kudo.summary import markdown
from kudo.targets import Network, Scope

WITH, WITHOUT, PARTIAL, INCONCLUSIVE, MISSING, NOT_APPLICABLE = STATES = (
    "assessed with issue",
    "assessed without issue",
    "partial",
    "inconclusive",
    "missing",
    "not applicable",
)
HOW_FAR = ("complete", PARTIAL, INCONCLUSIVE, NOT_APPLICABLE)  # what a tool can say about a check, best first
PORTS = ("tls", "ssh", "web", "service")  # checks that apply once for each such port
SHORT = 8  # digits of an ID. More if two of them would be equal
NO_SUCH_SERVICE = "All ports were assessed, every open one has a name, and none is such a service."
LONGEST_OUTPUT = 4_000  # characters of one piece of evidence. The original file has all


ONLY_IF_ASKED = "nerva"  # it looks only at ports about which Nmap leaves a question open


@dataclass(frozen=True)
class Endpoint:
    """An address, a name, or a port on an address, perhaps reached through a name."""

    address: str = ""
    port: int = 0
    transport: str = "tcp"
    name: str = ""

    def __str__(self) -> str:
        host = f"[{self.address}]" if ":" in self.address and self.port else self.address
        place = f"{host}:{self.port}/{self.transport}" if self.port else host
        return f"{self.name}@{place}" if self.name and place else self.name or place

    @classmethod
    def parse(cls, text: str) -> Endpoint:
        """From the text in File A, such as www.example.org@[2001:db8::10]:443/tcp, 192.0.2.10 or example.org."""
        found = re.fullmatch(
            r"(?:(?P<name>[^@]+)@)?\[?(?P<address>[0-9a-f.:]+?)\]?:(?P<port>\d+)/(?P<kind>tcp|udp)", text
        )
        if found:
            return cls(found["address"], int(found["port"]), found["kind"], found["name"] or "")
        try:
            return cls(str(ipaddress.ip_address(text.strip("[]"))))
        except ValueError:
            return cls(name=text)

    @property
    def order(self) -> tuple:
        ip = ipaddress.ip_address(self.address) if self.address else None
        return (ip is None, ip.version if ip else 0, int(ip) if ip else 0, self.name, self.transport, self.port)


@dataclass(frozen=True, order=True)
class Judgement:
    """How far a check came. sources: the tool and its attempt, such as nmap/A1."""

    sources: tuple[str, ...]
    how_far: str
    detail: str
    evidence: tuple[str, ...]
    done: bool = False  # everything that the check can do was done, also if the check never covers everything


@dataclass(frozen=True, order=True)
class Report:
    """One problem as one tool describes it."""

    rank: int  # place of the tool in the list of checks. The first tool gives the title
    sources: tuple[str, ...]
    title: str
    observed: str
    expected: str
    evidence: tuple[str, ...]
    cves: tuple[str, ...]
    tool_severity: str
    vector: str
    soon: bool


def is_vector(vector: str) -> bool:
    """Whether a published vector is complete. Some checks of Nuclei have one without its last part."""
    try:
        return bool(vector) and bool(severity_of(vector))
    except CVSSError:
        return False


def tools_of(sources: Iterable[str]) -> list[str]:
    return [source.partition("/")[0] for source in sources]


def merged(lists: Iterable[Iterable[str]]) -> list[str]:
    """All values once, in their order."""
    return list(dict.fromkeys(value for values in lists for value in values))


def identity(*parts: object) -> str:
    return hashlib.sha256("\0".join(map(str, parts)).encode("utf-8", "backslashreplace")).hexdigest()


class Results:
    def __init__(self, scope: Scope, engagement: str, catalogue: Catalogue, redactor: Redactor, base: Path):
        """base: the folder of the engagement. Files are named from there."""
        self.scope, self.engagement, self.catalogue, self.redactor, self.base = (
            scope,
            engagement,
            catalogue,
            redactor,
            base,
        )
        self.run: dict[str, object] = {}
        self.tools: list[dict[str, object]] = []
        self.pairs: dict[tuple[Endpoint, str], list[Judgement]] = {}
        self.issues: dict[tuple[Endpoint, str, Endpoint, str], list[Report]] = {}  # pair, place and condition
        self.seen: dict[tuple, tuple[Endpoint, str, str, tuple[str, ...], tuple[str, ...], dict | None]] = {}
        self.proofs: dict[str, dict[str, object]] = {}
        self.digests: dict[Path, str] = {}
        self.known: dict[Endpoint, tuple[str, ...]] = {}
        self.rows = [(row, scope.parts_of(row)) for row in scope.rows if row.outcome == "assigned"]
        for address in scope.addresses():
            for kind in ("address", *PORTS):
                self.expect(kind, Endpoint(address))
        for row, _ in self.rows:
            if row.is_name:
                for kind in ("name", "domain") if row.kind == "domain" else ("name",):
                    self.expect(kind, Endpoint(name=row.value))

    # --- what the tool files report

    def targets(self, endpoint: Endpoint) -> tuple[str, ...]:
        """The IDs of the entries that cover an endpoint. Empty: it is not in the scope."""
        if endpoint not in self.known:
            ip = ipaddress.ip_address(endpoint.address) if endpoint.address else None

            def covers(is_name: bool, value: str, parts: list[Network]) -> bool:
                if is_name and endpoint.name and endpoint.name != value:
                    return False
                if ip is None:
                    return is_name
                return any(ip in part for part in parts)

            found = [row.target_id for row, parts in self.rows if covers(row.is_name, row.value, parts)]
            named = not endpoint.name or any(row.is_name and row.value == endpoint.name for row, _ in self.rows)
            self.known[endpoint] = tuple(merged([found])) if named else ()
        return self.known[endpoint]

    def expect(self, kind: str, endpoint: Endpoint) -> None:
        """Every check of this kind gets a record for the endpoint, also when nothing runs."""
        if self.targets(endpoint):
            for check in self.catalogue.checks.values():
                if check.applies == kind:
                    self.pairs.setdefault((endpoint, check.id), [])

    def judge(
        self,
        check_id: str,
        endpoint: Endpoint,
        sources: Iterable[str],
        how_far: str,
        detail: str,
        evidence: Iterable[str] = (),
    ) -> None:
        check, sources = self.catalogue.checks[check_id], tuple(sources)
        if how_far not in HOW_FAR:
            raise ValueError(f"{how_far} is not one of {', '.join(HOW_FAR)}")
        if not self.targets(endpoint):
            self.observe(endpoint, "outside the scope", f"{check_id}: {detail}", sources, evidence)
            return
        done = how_far == "complete" and check.tools[0] in tools_of(sources)
        if how_far == "complete" and check.at_most:
            detail = f"{detail} {check.limit}"
        if how_far == "complete" and (check.at_most or not done):
            how_far = check.at_most or PARTIAL  # only the first tool in the list can complete a check
        judgement = Judgement(sources, how_far, detail, tuple(evidence), done)
        self.pairs.setdefault((endpoint, check_id), []).append(judgement)

    def services(
        self,
        address: str,
        found: dict[str, list[Endpoint]],
        open_question: str,
        sources: Iterable[str],
        evidence: Iterable[str],
    ) -> None:
        """Called once for each address, with its ports by kind. open_question: why there could be more, or empty."""
        whole, sources, evidence = Endpoint(address), tuple(sources), tuple(evidence)
        for kind in PORTS:
            for endpoint in found.get(kind, []):
                self.expect(kind, endpoint)
            for check in self.catalogue.checks.values():
                if check.applies != kind:
                    continue
                if open_question:
                    self.judge(check.id, whole, sources, INCONCLUSIVE, open_question, evidence)
                elif not found.get(kind):
                    self.judge(check.id, whole, sources, NOT_APPLICABLE, NO_SUCH_SERVICE, evidence)
                elif not self.pairs.get((whole, check.id)):
                    self.pairs.pop((whole, check.id), None)  # the checks of the single ports replace it

    def issue(
        self,
        check_id: str,
        endpoint: Endpoint,
        sources: Iterable[str],
        title: str,
        observed: str,
        expected: str,
        evidence: Iterable[str],
        *,
        condition: str = "",
        cves: Iterable[str] = (),
        tool_severity: str = "",
        vector: str = "",
        soon: bool = False,
        place: Endpoint | None = None,
    ) -> None:
        """endpoint: what was checked. place: where the issue is, for example one port of a checked address.
        condition: tells several issues at the same place apart. vector: a published CVSS vector."""
        check, sources, evidence = self.catalogue.checks[check_id], tuple(sources), tuple(evidence)
        if not evidence:
            raise ValueError(f"an issue of {check_id} needs evidence")
        place = place or endpoint
        if not self.targets(place):
            self.observe(place, "outside the scope", f"{check_id}: {title}", sources, evidence)
            return
        rank = min(check.tools.index(tool) if tool in check.tools else len(check.tools) for tool in tools_of(sources))
        report = Report(
            rank, sources, title, observed, expected, evidence, tuple(sorted(set(cves))), tool_severity, vector, soon
        )
        self.issues.setdefault((endpoint, check_id, place, condition), []).append(report)

    def observe(
        self,
        endpoint: Endpoint,
        kind: str,
        value: str,
        sources: Iterable[str],
        evidence: Iterable[str] = (),
        data: dict[str, object] | None = None,
    ) -> None:
        """Something that was seen, without a judgement."""
        entry = (endpoint, kind, value, tuple(sources), tuple(evidence), data)
        self.seen[(endpoint, kind, value, tuple(sources))] = entry

    def tool(
        self,
        tool: str,
        attempt_id: str,
        outcome: str,
        reason: str = "",
        version: str = "",
        started: str = "",
        seconds: float = 0,
    ) -> None:
        self.tools.append(
            {
                "record": "tool",
                "tool": tool,
                "attempt_id": attempt_id,
                "outcome": outcome,
                "reason": reason,
                "version": version,
                "started": started,
                "seconds": seconds,
            }
        )

    def evidence(self, source: str, file: Path, line: int, output: str, *, command: list[str], time: str) -> str:
        """A place in a saved original file, and what stands there. Returns its ID."""
        if file not in self.digests:
            self.digests[file] = hashlib.sha256(file.read_bytes()).hexdigest()
        if len(output) > LONGEST_OUTPUT:
            # Masked before the cut, because half of a secret does not look like one. The end could hold such a half too
            start = self.redactor.mask(output[:KEPT])[: -MARGIN if len(output) > KEPT else None]
            output = f"{start[:LONGEST_OUTPUT]} [{len(output) - LONGEST_OUTPUT:,} characters more in the original]"
        record = {
            "record": "evidence",
            "source": source,
            "file": str(file.relative_to(self.base)),
            "line": line,
            "sha256": self.digests[file],
            "command": shlex.join(self.redactor.mask_command(command)),
            "time": time,
            "output": output,
        }
        digest, length = identity(*record.values()), SHORT
        while self.proofs.get(f"E-{digest[:length]}", record) != record:
            length += 1
        self.proofs[f"E-{digest[:length]}"] = record
        return f"E-{digest[:length]}"

    # --- what goes into File A

    def state(self, judgements: list[Judgement], has_issue: bool) -> str:
        best = min((HOW_FAR.index(judgement.how_far) for judgement in judgements), default=None)
        if best == 0:
            return WITH if has_issue else WITHOUT
        return PARTIAL if has_issue else MISSING if best is None else HOW_FAR[best]

    def records(self) -> Iterator[dict[str, object]]:
        """In a fixed order that does not depend on the order of the reports."""
        order = {check_id: number for number, check_id in enumerate(self.catalogue.checks)}
        issues = list(self.issue_records(order))
        checks = list(self.check_records(order, issues))
        versions = {tool["tool"]: tool["version"] for tool in self.sorted_tools() if tool["version"]}
        run = {
            "record": "run",
            **self.run,
            "kudo_version": __version__,
            "rules": self.catalogue.digest,
            "tool_versions": versions,
            "coverage": self.coverage(checks),
        }
        for record in [
            run,
            *self.target_records(),
            *self.sorted_tools(),
            *checks,
            *self.observations(),
            *issues,
            *({"evidence_id": name, **self.proofs[name]} for name in sorted(self.proofs)),
        ]:
            yield self.clean(record)

    def clean(self, value: object) -> object:
        """Without secrets, and with hidden characters made visible. Only line ends stay."""
        if isinstance(value, str):
            return "\n".join(visible(line) for line in self.redactor.mask(value).split("\n"))
        if isinstance(value, dict):
            return {name: self.clean(one) for name, one in value.items()}
        if isinstance(value, list | tuple):
            return [self.clean(one) for one in value]
        return value

    def sorted_tools(self) -> list[dict[str, object]]:
        return sorted(
            self.tools, key=lambda tool: (tool["started"] == "", tool["started"], tool["tool"], tool["attempt_id"])
        )

    def target_records(self) -> Iterator[dict[str, object]]:
        for row in self.scope.rows:
            names = (
                "line",
                "text",
                "target_id",
                "rule",
                "kind",
                "value",
                "owner",
                "viewpoint",
                "outcome",
                "reason",
                "provider",
                "addresses",
                "unscanned",
            )
            yield {"record": "target", **{name: getattr(row, name) for name in names}}

    def issue_keys(self, order: dict[str, int]) -> list[tuple[Endpoint, str, Endpoint, str]]:
        return sorted(self.issues, key=lambda key: (order[key[1]], key[2].order, key[3], key[0].order))

    def issue_records(self, order: dict[str, int]) -> Iterator[dict[str, object]]:
        used: set[str] = set()
        for key in self.issue_keys(order):
            endpoint, check_id, place, condition = key
            check, reports = self.catalogue.checks[check_id], sorted(set(self.issues[key]))
            digest, length = identity(self.engagement, check_id, place, condition), SHORT
            while digest[:length] in used:
                length += 1
            used.add(digest[:length])
            vectors = [report.vector for report in reports if is_vector(report.vector)]
            vector = max(vectors, key=lambda one: severity_of(one)[1], default="")
            vector = vector or (check.warning if all(r.soon for r in reports) and check.warning else check.vector)
            vector = vector if vector.startswith("CVSS:") else f"CVSS:3.1/{vector}"
            severity, score = severity_of(vector)
            sources, evidence = merged(r.sources for r in reports), merged(r.evidence for r in reports)
            proof = self.proofs[evidence[0]]
            passed = merged(
                judgement.sources
                for judgement in sorted(self.pairs.get((endpoint, check_id), []))
                if judgement.how_far == "complete"
            )
            said = {
                tool: report.tool_severity
                for report in reversed(reports)
                if report.tool_severity
                for tool in tools_of(report.sources)
            }
            yield {
                "record": "issue",
                "issue_id": f"A-{digest[:length]}",
                "check_id": check_id,
                "endpoint": str(place),
                "targets": list(self.targets(place)),
                "title": reports[0].title,
                "observed": reports[0].observed,
                "expected": reports[0].expected,
                "cves": sorted(set(merged(r.cves for r in reports))),
                "sources": sources,
                "not_seen_by": [
                    source for source in passed if source not in sources and source.partition("/")[0] != ONLY_IF_ASKED
                ],
                "tool_severity": dict(sorted(said.items())),
                "suggested_severity": severity,
                "suggested_score": score,
                "suggested_vector": vector,
                "evidence": evidence,
                "poc": {
                    "command": proof["command"],
                    "time": proof["time"],
                    "viewpoint": self.scope.viewpoint,
                    "output": proof["output"],
                },
            }

    def check_records(self, order: dict[str, int], issues: list[dict[str, object]]) -> Iterator[dict[str, object]]:
        by_pair: dict[tuple[Endpoint, str], list[str]] = {}
        for (endpoint, check_id, *_), record in zip(self.issue_keys(order), issues, strict=True):
            by_pair.setdefault((endpoint, check_id), []).append(record["issue_id"])
        pairs = self.pairs.keys() | by_pair.keys()
        for endpoint, check_id in sorted(pairs, key=lambda key: (key[0].order, order[key[1]])):
            judgements = sorted(set(self.pairs.get((endpoint, check_id), [])))
            found = by_pair.get((endpoint, check_id), [])
            details = {", ".join(judgement.sources): judgement.detail for judgement in judgements}
            detail = (
                "; ".join(f"{sources}: {text}" for sources, text in details.items())
                if len(details) > 1
                else (next(iter(details.values())) if details else self.why_missing(self.catalogue.checks[check_id]))
            )
            yield {
                "record": "check",
                "check_id": check_id,
                "endpoint": str(endpoint),
                "targets": list(self.targets(endpoint)),
                "state": self.state(judgements, bool(found)),
                "detail": detail,
                "done": any(judgement.done for judgement in judgements),
                "sources": merged(judgement.sources for judgement in judgements),
                "issues": found,
                "evidence": merged(judgement.evidence for judgement in judgements),
            }

    def why_missing(self, check: Check) -> str:
        reasons = [
            f"{tool['tool']}: {tool['reason'] or tool['outcome']}"
            for tool in self.sorted_tools()
            if tool["tool"] in check.tools and tool["outcome"] != "completed"
        ]
        return "; ".join(dict.fromkeys(reasons)) or "No tool has a result for this."

    def observations(self) -> Iterator[dict[str, object]]:
        for endpoint, kind, value, sources, evidence, data in sorted(
            self.seen.values(), key=lambda entry: (entry[0].order, entry[1], entry[2], entry[3])
        ):
            record = {
                "record": "observation",
                "kind": kind,
                "endpoint": str(endpoint),
                "targets": list(self.targets(endpoint)),
                "value": value,
                "sources": sources,
                "evidence": evidence,
            }
            yield record | ({"data": data} if data else {})

    @staticmethod
    def percent(states: Iterable[str]) -> float | None:
        """Complete checks of all that apply. None if there are none. Never 100 while one is open."""
        applicable = [state for state in states if state != NOT_APPLICABLE]
        done = sum(state in (WITH, WITHOUT) for state in applicable)
        if not applicable:
            return None
        return min(round(100 * done / len(applicable), 1), 100.0 if done == len(applicable) else 99.9)

    def coverage(self, checks: list[dict[str, object]] | None = None) -> dict[str, dict[str, object]]:
        """For each family. A good result in one family says nothing about another."""
        if checks is None:
            order = {check_id: number for number, check_id in enumerate(self.catalogue.checks)}
            checks = list(self.check_records(order, list(self.issue_records(order))))
        states: dict[str, list[str]] = {check.family: [] for check in self.catalogue.checks.values()}
        for record in checks:
            states[record["check_id"].partition(".")[0]].append(record["state"])
        return {
            family: {**{state: Counter(found)[state] for state in STATES}, "percent": self.percent(found)}
            for family, found in states.items()
            if found
        }

    def save(self, folder: Path, before: Callable[[], object] = lambda: None) -> list[str]:
        """Writes both files, also after a stopped run. Returns every record that does not follow the format.
        before: called when everything is built, so that no fault costs the files of an earlier judgement."""
        records, check, problems = list(self.records()), validators(), []
        for number, record in enumerate(records, start=1):
            try:
                check[record["record"]](record)
            except fastjsonschema.JsonSchemaValueException as error:
                problems.append(f"Line {number} of File A, {record['record']}: {error.message}")
        lines, readable = [json.dumps(record, ensure_ascii=False) + "\n" for record in records], markdown(records)
        before()
        write_private(folder / "file-a-results.jsonl", "".join(lines))
        write_private(folder / "file-a-results.md", readable)
        return problems


def validators() -> dict[str, Callable]:
    """One check of the format for each kind of record, so that an error names the field and not the whole file."""
    schema = json.loads(resources.files("kudo").joinpath("schema/file-a.json").read_text(encoding="utf-8"))
    parts = schema["definitions"]
    return {
        kind: fastjsonschema.compile(
            {"$schema": schema["$schema"], "definitions": parts, "$ref": f"#/definitions/{kind}"}
        )
        for kind in ("run", "target", "tool", "check", "observation", "issue", "evidence")
    }
