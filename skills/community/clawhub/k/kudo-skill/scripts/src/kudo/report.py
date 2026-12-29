"""The report of a review: findings.json, report.md, and findings.csv, in which the engineer approves every finding.

The numbers, the places and the proof of concept come from the records. The AI only wrote the texts, and the engineer
can change a severity or leave a finding out, with a reason.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime

from kudo.answers import OPEN, REJECTED, score_of
from kudo.assessment import Assessment, cell
from kudo.command import kudo
from kudo.controls import SCALE
from kudo.folders import write_private
from kudo.intake import InputError
from kudo.results import STATES, Endpoint, Results
from kudo.run import clock
from kudo.summary import MEANING, coverage, fenced, gaps, plain, table
from kudo.targets import decode

LEVELS = [level for _, level in SCALE]  # the worst one first
COLUMNS = "finding,approved,severity,score,reviewers said,title,places,vector,new vector,new severity,note,key"
HEADER = COLUMNS.split(",")
REPAIR = (
    "Import the file again with the comma as separator and every column as text. If that does not help, delete it and"
    f" run {kudo('report')} again: then kudo writes a new one, without your decisions."
)
ALONE = "One AI did every step of the review, so nobody has checked these findings independently."
OURS = ("severity", "title", "vector")  # columns that the engineer must not change, because kudo would not notice it
MOST_PROOFS = 3  # in the report. findings.json has all
REASON = 1_500  # characters of a reason. Its last sentence can hold the warning
HOW = (
    'Open findings.csv, for example in Excel. Write "yes" into the column "approved" for every finding whose severity'
    ' and text you agree with. To change a severity, give another vector in "new vector" and the reason in "note". To'
    ' leave a finding out, write "drop" and the reason in "note". Rows with the severity "rejected" are reports that'
    ' the AI has disproved: write "yes" if you agree, or "no" and the reason in "note". Then run this command again.'
)


def source(text: str) -> str:
    """An address becomes a link that shows where it leads. Between < and >, no character has another meaning."""
    whole = text.isascii() and re.fullmatch(r"https?://[^\s<>\"'`|\\]+", text)
    return f"<{text}>" if whole else plain(text)


def prose(text: str) -> str:
    """A text of the AI. Lists, paragraphs and short code stay, and no other character has a meaning for Markdown or
    HTML. Inside of code, nothing has one anyway."""
    lines = []
    for one in text.strip().split("\n"):
        mark = re.match(r"\s*(?:[-*]|\d{1,2}\.)\s+", one)
        start = f"{mark.group().strip().replace('*', '-')} " if mark else ""
        parts = re.split(r"((?<!`)`[^`]{1,300}`(?!`))", " ".join(one[mark.end() if mark else 0 :].split()))
        rest = "".join(p if n % 2 else p.translate(MEANING) for n, p in enumerate(parts))
        # At the start of a line, these make a heading or a list
        lines.append(start + re.sub(r"^([#=+-])", r"\\\1", rest))
    return "\n".join(lines)


class Report:
    def __init__(self, review: Assessment):
        self.review, self.evidence = review, review.evidence
        self.wishes = self.read_wishes()
        self.changes: list[str] = []
        self.dropped: list[dict] = []
        self.known: set[str] = set()  # keys of the rows that still belong to something
        self.findings = self.build()
        self.rejected = self.disproved()
        self.outdated = self.old_wishes()
        # Rule 6. A finding that the engineer left out takes its paths along
        kept = {issue for one in self.findings for issue in one["kudo"]["issues"]}
        self.paths = [
            path for path in review.paths if (used := {s["issue"] for s in path["steps"]} - {""}) and used <= kept
        ]

    # --- findings

    def build(self) -> list[dict]:
        found = [self.finding(group) for group in self.review.groups if self.review.confirmed(group)]
        kept = []
        for one in found:
            wish = self.wish(one["kudo"]["key"], one["severity"], one["title"], one["cvssv3"])
            one["kudo"]["approved"] = wish.get("approved", "")
            if wish.get("approved") == "drop":
                self.dropped.append({**one, "reason": wish["note"]})
                continue
            if wish.get("new vector"):
                level, score = score_of(wish["new vector"])
                text = f"{one['severity']} {one['cvssv3_score']} ({one['cvssv3']}) to {level} {score}"
                self.changes.append(
                    f'The engineer changed the severity of "{one["title"]}" from {text}: {wish["note"]}'
                )
                one["kudo"]["proposed"] = {name: one[name] for name in ("severity", "cvssv3", "cvssv3_score")}
                one |= {"severity": level, "cvssv3": wish["new vector"], "cvssv3_score": score}
                one["severity_justification"] = wish["note"]
            kept.append(one)
        kept.sort(key=lambda one: (-one["cvssv3_score"], -len(one["endpoints"]), one["kudo"]["group"]))
        for number, one in enumerate(kept, start=1):
            one["id"] = f"F-{number:02}"
        return [{"id": one.pop("id"), **one} for one in kept]

    def finding(self, group: dict) -> dict:
        """The names of the fields are those of the generic import of DefectDojo. Only id and kudo are our own."""
        text, names = self.review.texts[group["group"]], self.review.confirmed(group)
        issues = [self.review.issues[name] for name in names]
        level, score = score_of(text["vector"])
        proofs = [proof for issue in issues for proof in self.proofs(issue)]
        about = {
            "title": text["title"],
            "severity": level,
            "severity_justification": text["severity_reason"],
            "cvssv3": text["vector"],
            "cvssv3_score": score,
            "description": text["details"],
            "impact": text["impact"],
            "mitigation": text["remediation"],
            "steps_to_reproduce": f"{proofs[0]['command']}\n\n{proofs[0]['output']}",
            "references": "\n".join(text.get("references", [])),
            "vulnerability_ids": sorted({cve for issue in issues for cve in issue["cves"]}),
            "date": self.evidence.about["ended"][:10],
            "endpoints": list(dict.fromkeys(issue["endpoint"] for issue in issues)),
            "unique_id_from_tool": min(names),
        }
        opinions = {name: self.review.decisions[name] for name in names}
        more = {
            "group": group["group"],
            "issues": names,
            "checks": sorted({issue["check_id"] for issue in issues}),
            "targets": sorted({target for issue in issues for target in issue["targets"]}),
            "evidence": list(dict.fromkeys(name for issue in issues for name in issue["evidence"])),
            "sources": sorted({source for issue in issues for source in issue["sources"]}),
            "owner": text["owner"],
            "retest": text["retest"],
            "reasons": {name: one["reason"] for name, one in opinions.items()},
            "reviewer_severity": sorted({score_of(one["vector"])[0] for one in opinions.values()}, key=LEVELS.index),
            "proofs": proofs,
        }
        more["key"] = key_of(about, more)
        return {**about, "kudo": more}

    def proofs(self, issue: dict) -> list[dict[str, str]]:
        """Rule 3: exactly what the record says. Only the name of an excluded target is taken out (rule 8)."""
        return [
            {
                "issue_id": issue["issue_id"],
                "endpoint": issue["endpoint"],
                **{name: self.evidence.without_excluded(str(poc[name])) for name in poc},
            }
            for poc in self.evidence.pocs_of(issue)
        ]

    def disproved(self) -> list[dict]:
        """What the AI rejected. A real problem must not disappear because a text has talked an agent into it, so the
        engineer decides about each of them."""
        rows = []
        for name, one in self.review.decisions.items():
            if one["decision"] != REJECTED:
                continue
            issue = self.review.issues[name]
            about = {key: issue[key] for key in ("issue_id", "endpoint", "title")}
            about |= {"reason": one["reason"], "evidence": one["contradicting"]}
            about |= {"severity": issue.get("suggested_severity", ""), "score": issue.get("suggested_score", "")}
            key = key_of(about)
            wish = self.wish(key, "rejected", issue["title"], "")
            if wish.get("approved") == "drop":
                raise InputError(f'findings.csv, line {wish["line"]}: write "yes" or "no" for a rejected report.')
            if wish.get("approved") == "no" and not wish.get("note"):
                raise InputError(f'findings.csv, line {wish["line"]}: give the reason in the column "note".')
            if wish.get("new vector"):
                raise InputError(
                    f'findings.csv, line {wish["line"]}: a rejected report has no severity. Write "no" and the reason'
                    " in the column \"note\", and it becomes an open question."
                )
            rows.append({**about, "key": key, "approved": wish.get("approved", ""), "note": wish.get("note", "")})
        rows.sort(key=lambda row: (-(row["score"] or 0), row["issue_id"]))
        return [{"id": f"R-{number:02}", **row} for number, row in enumerate(rows, start=1)]

    # --- what the engineer decided

    def read_wishes(self) -> dict[str, dict[str, str]]:
        """The rows of findings.csv by the key of the finding. A text that has changed since then has another key."""
        path, self.separator = self.review.folder / "findings.csv", ","
        if not path.is_file():
            return {}
        # Programs save the file with other separators and line ends, and in some countries with semicolons
        text = decode(path.read_bytes()).replace("\r\n", "\n").replace("\r", "\n")
        first = text.partition("\n")[0].lower()
        self.separator = max(",;\t", key=first.count)
        rows, wishes = csv.reader(io.StringIO(text), delimiter=self.separator), {}
        try:
            header, *rows = [[one.strip() for one in row] for row in rows]
        except (csv.Error, ValueError) as error:
            raise InputError(f"findings.csv cannot be read: {error}. {REPAIR}") from error
        if missing := [
            name for name in ("approved", "new vector", "note", "key", *OURS) if name not in map(str.lower, header)
        ]:
            raise InputError(f"findings.csv has no column {', '.join(missing)}. {REPAIR}")
        for number, values in enumerate(rows, start=2):
            row = {name.lower(): cell(value) for name, value in zip(header, values, strict=False)}
            place = f"findings.csv, line {number}"
            if not any(values):
                continue
            if any(values[len(header) :]) or not re.fullmatch(r"K[0-9a-f]{12}", row.get("key", "")):
                raise InputError(f"{place}: its key or its columns are damaged. {REPAIR}")
            answer = row.get("approved", "").lower()
            if answer not in ("", "yes", "no", "drop"):
                raise InputError(
                    f'{place}: write "yes", "no" or "drop" into the column "approved", not "{answer[:40]}".'
                )
            if (answer == "drop" or row.get("new vector")) and not row.get("note"):
                raise InputError(f'{place}: give the reason in the column "note".')
            if row.get("new vector") and not score_of(row["new vector"]):
                raise InputError(f"{place}: the new vector is not a valid CVSS 3.1 vector.")
            wishes[row["key"]] = {**row, "approved": answer, "line": str(number)}
        return wishes

    def wish(self, key: str, *ours: str) -> dict[str, str]:
        """The decision of the engineer about one row. ours: what kudo wrote into its own columns."""
        self.known.add(key)
        wish = self.wishes.get(key, {})
        for name, value in zip(OURS, ours, strict=True):
            if wish and " ".join(wish[name].split()) != cell(value):
                raise InputError(
                    f'findings.csv, line {wish["line"]}: the column "{name}" was changed, but kudo does not take that'
                    ' over. Write another vector into "new vector" and the reason into "note". A text is changed by a'
                    " new answer of the review."
                )
        return wish

    def old_wishes(self) -> list[str]:
        """Decisions about a text that has changed since then. They do not count any more."""
        return [
            f"line {wish['line']}, {json.dumps(wish.get('title', '')[:80])}"
            for key, wish in self.wishes.items()
            if key not in self.known and (wish["approved"] or wish.get("note"))
        ]

    def open_findings(self) -> list[str]:
        waiting = [one["id"] for one in self.findings if one["kudo"]["approved"] != "yes"]
        return waiting + [row["id"] for row in self.rejected if not row["approved"]]

    def save_wishes(self) -> None:
        """In the columns of kudo stands what kudo has proposed. The changed severity has a column of its own."""
        out = io.StringIO()
        writer = csv.DictWriter(out, HEADER, lineterminator="\n", delimiter=self.separator)
        writer.writeheader()
        for one in [*self.findings, *self.dropped]:
            key, first = one["kudo"]["key"], {**one, **one["kudo"].get("proposed", {})}
            wish, changed = self.wishes.get(key, {}), "proposed" in one["kudo"]
            row = {
                "finding": one.get("id", "left out"),
                "approved": wish.get("approved", ""),
                "severity": first["severity"],
                "score": first["cvssv3_score"],
                "reviewers said": ", ".join(one["kudo"]["reviewer_severity"]),
                "title": one["title"],
                "places": len(one["endpoints"]),
                "vector": first["cvssv3"],
                "new vector": wish.get("new vector", ""),
                "new severity": f"{one['severity']} {one['cvssv3_score']}" if changed else "",
                "note": wish.get("note", ""),
                "key": key,
            }
            writer.writerow({name: cell(value) for name, value in row.items()})
        for one in self.rejected:
            row = {
                "finding": one["id"],
                "severity": "rejected",
                "reviewers said": f"{one['severity']} before",
                "places": 1,
            }
            row |= {name: one[name] for name in ("approved", "score", "title", "note", "key")}
            writer.writerow({name: cell(value) for name, value in row.items()})
        path = self.review.folder / "findings.csv"
        if self.outdated:  # nothing that a person wrote gets lost
            number = 1
            while (old := path.with_name(f"findings-before-{number}.csv")).exists():
                number += 1
            write_private(old, path.read_bytes())
            self.outdated = []
        write_private(path, "\ufeff" + out.getvalue())  # Excel needs the mark for UTF-8

    # --- the files

    def digest(self) -> str:
        """Changes with everything that the engineer can read, so that an approval belongs to exactly this report."""
        whole = [
            self.findings,
            self.dropped,
            self.rejected,
            self.markdown(None),
            self.coverage_csv(),
            self.change_log(),
        ]
        return hashlib.sha256(json.dumps(whole, sort_keys=True).encode()).hexdigest()

    def save(self, final: dict | None) -> None:
        folder = self.review.folder
        about = {name: self.evidence.about[name] for name in ("engagement", "run_id", "viewpoint", "started", "ended")}
        data = {"about": {**about, "assessment_id": folder.name, "approved": final or {}}, "findings": self.findings}
        write_private(folder / "findings.json", json.dumps(data, indent=1, ensure_ascii=False) + "\n")
        write_private(folder / "report.md", self.markdown(final))
        write_private(folder / "coverage.csv", self.coverage_csv())
        write_private(folder / "change-log.md", self.change_log())
        self.save_wishes()

    def checks(self) -> list[dict]:
        """The results of File A, with the corrections. A correction only makes a result weaker."""
        weaker = {(one["check_id"], one["endpoint"]): one for one in self.review.corrections}
        checks = []
        for key, check in self.evidence.checks.items():
            one = weaker.get(key)
            checks.append(
                {**check, "before": check["state"], **({"state": one["state"], "detail": one["why"]} if one else {})}
            )
        return checks

    def coverage_csv(self) -> str:
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["check", "place", "targets", "state", "state in File A", "detail", "issues", "evidence"])
        for check in self.checks():
            row = [check["check_id"], check["endpoint"], " ".join(check["targets"]), check["state"], check["before"]]
            row += [check["detail"], " ".join(check["issues"]), " ".join(check["evidence"])]
            writer.writerow([cell(self.evidence.without_excluded(str(value))) for value in row])
        return out.getvalue()

    # --- report.md

    def markdown(self, final: dict | None) -> str:
        about = self.evidence.about
        if final:
            state = f"Approved by {plain(final['by'])} on {plain(final['time'])}."
        elif left := len(self.open_findings()):
            what = f"findings{' and rejected reports' if self.rejected else ''} are"
            total = len(self.findings) + len(self.rejected)
            state = f"**DRAFT. {left} of {total} {what} not approved by an engineer yet.**"
        else:
            state = "**DRAFT. Every finding is approved, but the report as a whole is not.**"
        parts = [
            f"# Infrastructure assessment of {plain(about['engagement'])}",
            state,
            *self.summary(),
            *self.scope(),
            *self.method(),
        ]
        parts += ["## 4. Findings", *map(self.describe, self.findings)]
        if not self.findings:
            parts.append(
                "No issue was confirmed. This does not mean that nothing is there: section 3 shows what was not"
                " assessed."
            )
        parts += [*self.attack_paths(), *self.pending(), *self.retest(), *self.appendix()]
        return self.evidence.without_excluded("\n\n".join(parts)) + "\n"

    def summary(self) -> list[str]:
        about, levels = self.evidence.about, Counter(one["severity"] for one in self.findings)
        counted = ", ".join(f"{levels[level]} {level}" for level in LEVELS if levels[level]) or "none"
        places = {Endpoint.parse(place) for one in self.findings for place in one["endpoints"]}
        places = len({place.address or place.name for place in places})
        waiting, clues = len(self.questions()), len(self.review.unclear())
        weak = [
            f"{family} ({numbers['percent'] or 0:g}%)"
            for family, numbers in self.coverage().items()
            if numbers["percent"] is not None and numbers["percent"] < 100
        ]
        when = f"from {plain(about['started'])} to {plain(about['ended'])}"
        text = (
            f"The systems of {plain(about['engagement'])} were tested {when} from the {plain(about['viewpoint'])}"
            f" viewpoint, with checks that only read. **Confirmed findings: {len(self.findings)} ({counted}).** They"
            f" affect {places} system{'' if places == 1 else 's'} or names. Reports that still need evidence from the"
            f" owner: {waiting}. Clues in the logs that nobody could settle: {clues}. Section 6 has both."
        )
        parts = ["## 1. Summary", text]
        if self.findings:
            rows = [[one["id"], one["severity"], one["title"], one["kudo"]["owner"]] for one in self.findings[:5]]
            parts += ["What to do first:", table(["Finding", "Severity", "What", "Who"], rows)]
        if weak:
            parts.append(
                f"Limits: these groups of checks are not complete: {', '.join(weak)}. Section 3 has the reasons."
            )
        if self.review.alone:
            parts.append(ALONE)
        return parts

    def scope(self) -> list[str]:
        outcomes = Counter(row["outcome"] for row in self.evidence.of("target"))
        rows = [[outcome, number] for outcome, number in sorted(outcomes.items())]
        names = [
            [row["target_id"], row["value"], row["owner"], ", ".join(row["addresses"])]
            for row in self.evidence.of("target")
            if row["outcome"] == "assigned"
        ]
        revision = plain(self.evidence.about["scope_revision"])
        return [
            "## 2. Scope",
            f"Scope revision {revision}, approved by {plain(self.evidence.about['approved_by'])}.",
            table(["Outcome of an entry", "Number"], rows),
            table(["ID", "Target", "Owner", "Addresses"], names),
        ]

    def coverage(self) -> dict[str, dict]:
        """The table of File A, with the corrections."""
        states: dict[str, list[str]] = {}
        for check in self.checks():
            states.setdefault(check["check_id"].partition(".")[0], []).append(check["state"])
        return {
            family: {**{state: found.count(state) for state in STATES}, "percent": Results.percent(found)}
            for family, found in states.items()
        }

    def method(self) -> list[str]:
        about, corrected = self.evidence.about, self.review.corrections
        versions = ", ".join(f"{tool} {version}" for tool, version in about["tool_versions"].items())
        models = plain(", ".join(self.review.info["models"]))
        second = " A second AI agent, which did not get these texts, tried to disprove every issue."
        if self.review.alone:
            second = " The same AI also tried to disprove every issue, so this was no independent check."
        elif any(name.startswith(("claims", "again")) for name in self.review.unlimited()):
            second = (
                " The program that led the review says that another AI agent, which did not get these texts, tried to"
                " disprove every issue. kudo cannot prove it."
            )
        parts = [
            "## 3. Method and coverage",
            f"kudo {plain(about['kudo_version'])} ran these tools: {plain(versions, 600)}. Nobody tried a password, a"
            " login or an exploit.",
            f"An AI{f' ({models})' if models else ''} then read the logs, combined the issues and wrote the texts."
            f"{second} An engineer approves every finding, and every report that was rejected.",
            "Complete means that a check got its full answer, with or without an issue. A gap says nothing about a"
            " system.",
            coverage(self.coverage()),
        ]
        if (names := self.review.unlimited()) and not self.review.alone:
            many = "1 answer" if len(names) == 1 else f"{len(names)} answers"
            parts.append(f"For {many} of the AI, kudo has no record that the agent read only its own files.")
        parts += map(plain, self.review.info.get("not_read", []))
        if corrected:
            many = "1 result was" if len(corrected) == 1 else f"{len(corrected)} results were"
            parts.append(f"{many} lowered after the logs were read. coverage.csv shows both states.")
        parts += ["Checks without a clear answer:", gaps(self.checks()) or "Every check that applies is complete."]
        return parts

    def describe(self, one: dict) -> str:
        more = one["kudo"]
        rows = [
            ["Severity", f"{one['severity']}, {one['cvssv3_score']} ({one['cvssv3']})"],
            ["Reason", one["severity_justification"]],
            [
                "Where",
                ", ".join(one["endpoints"][:20])
                + (f" and {len(one['endpoints']) - 20} more" if len(one["endpoints"]) > 20 else ""),
            ],
            ["CVE", ", ".join(one["vulnerability_ids"])],
            ["Who", more["owner"]],
            ["Issues", ", ".join(more["issues"][:20])],
            ["Evidence", ", ".join(more["evidence"][:20])],
        ]
        lines = [f"| {name} | {plain(value, 1_500)} |" for name, value in rows if value]
        used = [
            path["path_id"] for path in self.paths if any(step["issue"] in more["issues"] for step in path["steps"])
        ]
        parts = [
            f"### {one['id']} · {plain(one['title'])}",
            "\n".join(["| Field | Content |", "|---|---|", *lines]),
            f"**Issue details.** {prose(one['description'])}",
            f"**Impact.** {prose(one['impact'])}" + (f"\n\nAttack paths: {', '.join(used)}." if used else ""),
            f"**Remediation.** {prose(one['mitigation'])}\n\nHow to confirm the fix: {prose(more['retest'])}",
        ]
        if one["references"]:
            parts.append("References:\n\n" + "\n".join(f"- {source(link)}" for link in one["references"].split("\n")))
        parts.append("**POC.** These commands only read.")
        for proof in more["proofs"][:MOST_PROOFS]:
            head = f"{plain(proof['endpoint'])}, {plain(proof['time'])}, {plain(proof['viewpoint'])} viewpoint"
            text = fenced(f"{proof['command']}\n\n{proof['output']}")
            parts.append(f"{head}, {proof['issue_id']}:\n\n{text}")
        if len(more["proofs"]) > MOST_PROOFS:
            parts.append(f"findings.json has the other {len(more['proofs']) - MOST_PROOFS} proofs.")
        return "\n\n".join(parts)

    def attack_paths(self) -> list[str]:
        """Rule 6: only confirmed issues, and every step says whether it was shown."""
        parts = ["## 5. Attack paths", "How somebody could combine the findings. Nobody tried it."]
        for path in self.paths:
            shown = all(step["state"] == "shown" for step in path["steps"])
            rows = [
                [
                    number,
                    step["text"],
                    self.found_in(step["issue"]),
                    step["state"],
                    ". ".join(filter(None, [", ".join(step["evidence"]), step.get("needs", "")])),
                ]
                for number, step in enumerate(path["steps"], start=1)
            ]
            kind = "Every step was shown" if shown else "Possible path: at least one step is an assumption"
            parts += [
                f"### {path['path_id']} · {plain(path['title'])}",
                f"{kind}. Start: {plain(path['start'], 500)}. Goal: {plain(path['goal'], 500)}.",
                table(["Step", "What", "Finding", "State", "Evidence, or what must be true"], rows),
            ]
        return parts if self.paths else [parts[0], "No path was found that uses only confirmed findings."]

    def found_in(self, issue_id: str) -> str:
        for one in self.findings:
            if issue_id and issue_id in one["kudo"]["issues"]:
                return one["id"]
        return ""

    def questions(self) -> list[list[str]]:
        rows = []
        for name, one in self.review.decisions.items():
            if one["decision"] == OPEN:
                issue = self.review.issues[name]
                rows.append([name, issue["endpoint"], issue["title"], one["question"], one["closed_by"], one["owner"]])
        doubts = [row for row in self.rejected if row["approved"] == "no"]
        text = "The AI called this disproved, and the engineer does not agree:"
        rows += [[row["issue_id"], row["endpoint"], row["title"], f"{text} {row['note']}", "", ""] for row in doubts]
        return rows

    def pending(self) -> list[str]:
        rows = self.questions()
        clues = [[name, lead["endpoint"], lead["title"], reason] for name, lead, reason in self.review.unclear()]
        parts = ["## 6. Open questions"]
        if rows:
            header = ["Issue", "Where", "Claim", "Question", "What settles it", "Who"]
            parts += [
                "These reports are neither confirmed nor disproved. They have no severity.",
                table(header, rows, REASON),
            ]
        if clues:
            header = ["Clue", "Where", "What the logs show", "What is missing"]
            parts += [
                "These clues from the logs could matter, but the logs alone cannot tell:",
                table(header, clues, REASON),
            ]
        return parts if rows or clues else [*parts, "No question is open."]

    def retest(self) -> list[str]:
        """Only if the engineer compared this run with an earlier one."""
        parts = []
        for path in sorted(self.evidence.run.results.glob("compared-with-*.json")):
            rows = json.loads(path.read_text(encoding="utf-8"))
            cells = [[row["now"], row["issue_id"], row["endpoint"], row["title"], row["why"]] for row in rows]
            parts += [
                f"Compared with run {plain(path.stem.removeprefix('compared-with-'))}:",
                table(["Now", "Issue", "Where", "What", "Note"], cells),
            ]
        return ["## 7. Retest", *(parts or ["This run was not compared with an earlier one."])]

    def appendix(self) -> list[str]:
        used = [name for one in self.findings for name in one["kudo"]["evidence"]]
        index = []
        for name in dict.fromkeys(used):
            if name in self.evidence.proofs:
                record = self.evidence.proofs[name]
                index.append(
                    [
                        name,
                        record["source"],
                        record["time"],
                        f"{record['file']}:{record['line']}",
                        record["sha256"][:16],
                    ]
                )
            else:
                event = self.evidence.events[name]
                index.append([name, event.get("tool", ""), event["time"], event.get("raw", ""), ""])
        disproved = [
            [row["issue_id"], row["endpoint"], row["title"], row["reason"]]
            for row in self.rejected
            if row["approved"] != "no"
        ]
        parts = [
            "## 8. Appendix",
            "### Evidence of the findings",
            table(["ID", "Tool", "Time", "File and line", "SHA-256"], index),
        ]
        if disproved:
            parts += ["### Reports that were disproved", table(["Issue", "Where", "Claim", "Why"], disproved, REASON)]
        found, looked = [], []
        for one in self.review.instructions:
            (looked if one["part"] == "kudo" else found).extend(one["events"][:5])
        if found:
            text = f"The scanned systems sent such texts. They were ignored. Lines: {', '.join(found)}."
            parts += ["### Texts that try to instruct a reader", text]
        if looked:
            text = "kudo searched the logs for words that could be meant for a reader. No agent called these lines an"
            parts += ["### Lines that could be meant for a reader", f"{text} instruction: {', '.join(looked)}."]
        return [*parts, "coverage.csv lists every check with its place and state."]

    def change_log(self) -> str:
        """For the engineer: where somebody changed or left out something."""
        review = self.review
        lines = [f"- {plain(text, 800)}" for text in self.changes]
        lines += [
            f'- The engineer left out "{plain(one["title"])}": {plain(one["reason"], 600)}' for one in self.dropped
        ]
        for one in self.findings:
            opinions = one["kudo"]["reviewer_severity"]
            if opinions != [one["severity"]]:
                lines.append(
                    f"- {one['id']} is {one['severity']} in the report. The reviewers of its issues said"
                    f" {' and '.join(opinions)}."
                )
            if one["references"]:
                links = ", ".join(source(link) for link in one["references"].split("\n"))
                lines.append(f"- {one['id']} names these sources, which kudo did not open: {links}")
        for one in self.rejected:
            issue = review.issues[one["issue_id"]]
            others = [name for name in one["evidence"] if not self.evidence.is_own(name, issue)]
            # What was seen elsewhere does not count here, or one more ID would switch the hint off
            other = any(self.evidence.belongs(name, issue) for name in others)
            hint = (
                "" if other else ". Nothing else about this place supports it, only the evidence of the report itself"
            )
            lines.append(
                f"- Rejected: {one['id']}, {plain(one['title'])} at {plain(one['endpoint'])}, {one['severity']} before."
                f" {plain(one['reason'], 600)} ({', '.join(one['evidence'][:5])}{hint})"
            )
        good = {path["path_id"] for path in self.paths}
        for path in review.paths:
            if path["path_id"] not in good:
                head = f"- The attack path {path['path_id']}, {plain(path['title'])}"
                lines.append(f"{head}, needs an issue that is not in the report. It is left out.")
        for one in review.corrections:
            head = f"{one['check_id']} at {plain(one['endpoint'])} was lowered to {one['state']}"
            lines.append(f"- {head}: {plain(one['why'], 600)} ({', '.join(one['events'][:5])})")
        lines += [
            f"- Contradiction: {plain(one['text'], 600)} ({', '.join(one['records'][:8])})"
            for one in review.contradictions
        ]
        lines += [
            f"- Lead {name}, {plain(review.leads[name]['title'])}: {one['outcome']}. {plain(one['reason'], 600)}"
            for name, one in review.outcomes.items()
        ]
        lines += [
            f"- Refused: {agent} tried to open {plain(file, 300)}, which its brief does not name."
            for agent, word, file in dict.fromkeys(review.reads())
            if word == "refused"
        ]
        if review.alone:
            lines.append(f"- {ALONE}")
        elif names := review.unlimited():
            lines.append(f"- The agents behind these answers were not limited to their files: {', '.join(names)}.")
        text = "\n".join(lines) or "Nothing was changed or left out."
        return self.evidence.without_excluded(f"# What the review of {review.folder.name} changed\n\n{text}") + "\n"


# --- the command


def approve(report: Report, ask: Callable[[str], str], is_terminal: bool, draft: dict[str, str]) -> dict:
    """Only a person at a terminal can approve, and only if every finding has its own decision. draft: the digest and
    the time of the last one. Whatever has changed since then, nobody has read."""
    waiting = report.open_findings()
    if waiting:
        raise InputError(f"{len(waiting)} rows are not approved: {', '.join(waiting[:10])}. {HOW}")
    if not is_terminal:
        raise InputError(
            "Only an engineer can approve the report. Run this command yourself, in a terminal that no AI program has"
            " started."
        )
    if draft.get("digest") != report.digest():
        raise InputError(
            "The report has changed since the last draft, for example by your decisions. It is written again now. Read"
            " it, and then run this command again."
        )
    levels = Counter(one["severity"] for one in report.findings)
    counted = ", ".join(f"{levels[level]} {level}" for level in LEVELS if levels[level]) or "no finding"
    text = f"You approve the draft of {draft['time']}: {counted}, and {len(report.rejected)} rejected reports."
    name = ask(f"{text}\nYour name: ").strip()
    if not name:
        raise InputError("Nobody approved the report. It stays a draft.")
    return {"by": name, "time": clock(datetime.now(UTC)), "digest": report.digest()}


def key_of(*about: dict) -> str:
    """Changes with every word of a row, so that a decision belongs to exactly this text. It begins with a letter,
    because a spreadsheet program would turn 539294000000 or 5e9294000000 into another number."""
    return "K" + hashlib.sha256(json.dumps(about, sort_keys=True).encode()).hexdigest()[:12]
