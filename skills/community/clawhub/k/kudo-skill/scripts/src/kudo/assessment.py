"""The AI review of one run. kudo prepares what the agents read, checks what they answer, and says what comes next.

The state is only in the files: every time, kudo looks at the answers that are there and goes on from the first one that
is missing. So a review can stop at any point, and an answer that is changed later is checked again.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import partial
from importlib import resources
from itertools import islice
from pathlib import Path

from kudo import __version__, packets
from kudo.answers import CONFIRMED, OPEN, REJECTED, Rules, cves_in, read, score_of
from kudo.evidence import FILE_B, Evidence
from kudo.folders import make_private, write_private
from kudo.intake import InputError
from kudo.logparts import code_of, parts_of, talks
from kudo.run import clock, lines_of
from kudo.saved import FILE_A
from kudo.targets import safe_cell

MOST_CLAIMS = 20  # in one packet
MOST_FINDINGS = 10
MOST_TALKS = 1_000  # lines that talk to a reader. More of them say nothing new
CONFIG = Path(__file__).resolve().parents[2] / "config"  # the same place in the image and in the folder of the skill
READS = "reads.log"
READER, ANALYST, VALIDATOR = "kudo-log-reader", "kudo-analyst", "kudo-validator"
STEPS = {
    "logs": "Step 1 of 4: read the logs (job 1)",
    "combine": "Step 2 of 4: combine the issues (job 2)",
    "claims": "Step 3 of 4: try to disprove every issue",
    "again": "Step 3 of 4: decide again about the issues whose check was repeated",
    "write": "Step 4 of 4: write the findings",
}


@dataclass(frozen=True)
class Task:
    """One brief that still needs an answer, or a better one."""

    agent: str
    brief: Path
    answer: Path
    problems: list[str] = field(default_factory=list)


class Assessment:
    def __init__(self, evidence: Evidence, folder: Path):
        self.evidence, self.folder, self.rules = evidence, folder, Rules(evidence)
        self.info = json.loads((folder / "assessment.json").read_text(encoding="utf-8"))
        self.tasks: list[Task] = []
        self.leads: dict[str, dict] = {}
        self.corrections: list[dict] = []
        self.instructions: list[dict] = []
        self.issues = dict(evidence.issues)  # and later the accepted leads
        self.outcomes: dict[str, dict] = {}  # of the leads
        self.groups: list[dict] = []
        self.contradictions: list[dict] = []
        self.paths: list[dict] = []
        self.decisions: dict[str, dict] = {}
        self.texts: dict[str, dict] = {}

    # --- a new or an open review

    @classmethod
    def of(cls, evidence: Evidence, new: bool = False) -> Assessment:
        """The last review of this run, or a new one if there is none or if File A was judged again since then."""
        engagement = evidence.run.engagement
        root = engagement.inside("assessments")
        names = [path.name for path in root.iterdir() if path.is_dir()] if root.is_dir() else []
        names.sort(key=lambda name: (number_of(name), name))  # in the alphabet, AS-99 would come after AS-100
        inputs = {name: digest(evidence.run.results / name) for name in (FILE_A[0], FILE_B)}
        for name in reversed(names):
            info = info_of(root / name)  # empty for a folder that was not finished
            if info.get("run_id") == evidence.run.run_id and not new:
                if info["file_a"] == inputs[FILE_A[0]]:
                    return cls(evidence, engagement.inside("assessments", name))
                break
        file_a = (evidence.run.results / FILE_A[0]).read_text(encoding="utf-8")
        parts, cut = parts_of(evidence.events.values(), evidence.ended(), file_a)
        make_private(root)
        number = max(map(number_of, names), default=0) + 1
        while True:  # another review of this client can start in the same moment
            folder = engagement.inside("assessments", f"AS-{number:02}")
            try:
                folder.mkdir(mode=0o700)
                break
            except FileExistsError:
                number += 1
        (folder / "answers").mkdir(mode=0o700)
        for part in parts:
            write_private(folder / "input" / f"{part.name}.md", part.text)
        info = {
            "assessment_id": folder.name,
            "run_id": evidence.run.run_id,
            "judgement": evidence.about["assessment_id"],
            "created": clock(datetime.now(UTC)),
            "kudo_version": __version__,
            "models": [],
            "alone": False,
            "briefs": briefs_digest(),
            "file_a": inputs[FILE_A[0]],
            "file_b": inputs[FILE_B],
            "file_b_bytes": (evidence.run.results / FILE_B).stat().st_size,
            "parts": [part.name for part in parts],
            "not_read": cut,
            "rechecks": None,
            "draft": {},
        }
        write_private(folder / "assessment.json", json.dumps(info, indent=1) + "\n")
        return cls(evidence, folder)

    def check_inputs(self) -> None:
        """Rule 9: File A stays as it is. File B only grows, when a check is repeated."""
        results = self.evidence.run.results
        same = digest(results / FILE_A[0]) == self.info["file_a"]
        same = same and digest(results / FILE_B, self.info["file_b_bytes"]) == self.info["file_b"]
        if not same:
            raise InputError(
                f"File A or File B has changed since {self.folder.name} started. Start a new review: --new"
            )

    # --- who answered

    def record_model(self, model: str) -> None:
        """The report names every model that worked on it."""
        if model and model not in self.info["models"]:
            self.info["models"].append(model)
            self.save_info()

    @property
    def alone(self) -> bool:
        """One AI carries out every step, because its program cannot start separate agents."""
        return bool(self.info.get("alone"))

    def record_alone(self, alone: bool) -> None:
        """It counts for the whole review: a check by an AI that knows the texts is not independent any more."""
        if alone and not self.alone:
            self.info["alone"] = True
            self.save_info()

    def record_draft(self, digest: str) -> None:
        """The final approval covers only the last draft, because that is what the engineer has read."""
        if self.info.get("draft", {}).get("digest") != digest:
            self.info["draft"] = {"digest": digest, "time": clock(datetime.now(UTC))}
            self.save_info()

    def save_info(self) -> None:
        write_private(self.folder / "assessment.json", json.dumps(self.info, indent=1) + "\n")

    def reads(self) -> list[tuple[str, str, str]]:
        """What the agents tried to open: agent, "read" or "refused", file. The hook of Claude Code writes it down."""
        rows = [line.split("\t") for line in lines_of(self.folder / READS)]
        return [(row[2], row[3], row[4]) for row in rows if len(row) == 5]

    def unlimited(self) -> list[str]:
        """The answers of agents that did not read their brief under these limits. After a new question, only an agent
        that has read the new one counts."""
        good = set()
        for _, word, file in self.reads():
            if "/briefs/" in file and word in ("read", "set aside"):  # a refused try changes nothing
                (good.add if word == "read" else good.discard)(Path(file).stem)
        return sorted(path.stem for path in (self.folder / "answers").glob("*.json") if path.stem not in good)

    # --- one step after the other

    def advance(self) -> str:
        """Goes as far as the answers allow. Returns the step that is open, or an empty text if all is done."""
        self.check_inputs()
        self.put("input/file-b-logs.jsonl", (self.evidence.run.results / FILE_B).read_text(encoding="utf-8"))
        self.put("input/proofs.jsonl", packets.proofs(self.evidence))
        self.put("input/policy.md", packets.policy(self.evidence, CONFIG))
        self.put("input/issues.md", packets.issues(self.evidence))
        self.put("input/complete.md", packets.complete(self.evidence))
        self.put("input/results.md", packets.results(self.evidence))
        for step in STEPS:
            getattr(self, step)()
            if self.tasks:
                return step
        return ""

    def logs(self) -> None:
        for name in self.info["parts"]:
            check = partial(self.rules.about_logs, name=name, code=code_of(self.read_input(name)))
            answer = self.ask("logs", READER, name, check)
            for lead in answer.get("leads", []):
                self.leads[f"L-{len(self.leads) + 1:04}"] = {**lead, "part": name}
            for one in answer.get("corrections", []):
                if self.weakens(one):
                    self.corrections.append({**one, "part": name})
            for one in answer.get("instructions", []):  # several agents can come across the same text
                known = {event for other in self.instructions for event in other["events"]}
                if new := [event for event in one["events"] if event not in known]:
                    self.instructions.append({**one, "events": new, "part": name})
        if self.tasks:
            return
        # The text itself could have asked the agent to be silent about it
        named = {event for one in self.instructions for event in one["events"]}
        if missed := [name for name in self.talking() if name not in named]:
            text = "kudo found text that talks to a reader. The agent that read this part did not name it."
            self.instructions.append({"events": missed[:100], "text": text, "part": "kudo"})
        for text in self.instructions:  # rule 7: such a text is a lead too
            lead = {
                "title": "Text that tries to instruct a reader",
                "endpoint": "",
                "check_id": "",
                "events": text["events"],
            }
            self.leads[f"L-{len(self.leads) + 1:04}"] = {
                **lead,
                "why": text["text"],
                "part": text["part"],
                "instruction": True,
            }
        records = [{"record": "lead", "lead_id": name, **lead} for name, lead in self.leads.items()]
        records += [{"record": "correction", **one} for one in self.corrections]
        self.save("log-leads.jsonl", records)

    def talking(self) -> list[str]:
        """The lines that talk to a reader. They are looked for only once, because that takes a while in a long log."""
        if "talks" not in self.info:
            found = islice(talks(self.evidence.events.values()), MOST_TALKS)
            self.info["talks"] = [event["event_id"] for event in found]
            self.save_info()
        return self.info["talks"]

    def weakens(self, change: dict) -> bool:
        """File A may have the weaker result already, and two agents may propose the same."""
        key = change["check_id"], change["endpoint"]
        known = any((one["check_id"], one["endpoint"]) == key for one in self.corrections)
        return not known and self.evidence.checks[key]["state"].startswith("assessed")

    def combine(self) -> None:
        if self.put("input/leads.md", packets.leads(self.leads, self.evidence)):
            self.set_aside("combine")
        answer = self.ask("combine", ANALYST, "combine", partial(self.rules.about_combine, leads=self.leads))
        if self.tasks:
            return
        self.outcomes = {one["lead_id"]: one for one in answer["leads"]}
        for name, one in self.outcomes.items():
            if one["outcome"] == "accepted":
                self.issues[own_id(name)] = self.issue_from(name, one)
        self.contradictions = answer["contradictions"]
        self.groups = self.grouped(answer["groups"])
        self.paths = [
            {
                "path_id": f"P-{number:02}",
                **path,
                "steps": [{**step, "issue": own_id(step["issue"])} for step in path["steps"]],
            }
            for number, path in enumerate(answer["paths"], start=1)
        ]
        self.save("attack-paths.jsonl", self.paths)

    def issue_from(self, name: str, one: dict) -> dict:
        """An accepted lead becomes an issue with its own ID. Its evidence are the lines of File B."""
        own = " ".join(one[key] for key in ("title", "observed", "expected"))
        return {
            "record": "issue",
            "issue_id": own_id(name),
            "lead_id": name,
            **{key: one[key] for key in ("check_id", "endpoint", "title", "observed", "expected")},
            "targets": list(self.evidence.targets(one["endpoint"])),
            "sources": [f"review/{self.folder.name}"],
            "cves": sorted(cves_in(own)),
            "evidence": self.leads[name]["events"],
        }

    def grouped(self, answered: list[dict]) -> list[dict]:
        """Every issue is in exactly one group. An issue that nobody grouped has its own."""
        taken = {own_id(name): group for group in answered for name in group["issues"]}
        groups, done = [], set()
        for name, issue in self.issues.items():
            if name in done:
                continue
            group = taken.get(name)
            members = [own_id(one) for one in group["issues"]] if group else [name]
            done.update(members)
            about = (
                {"title": group["title"], "cause": group["cause"]} if group else {"title": issue["title"], "cause": ""}
            )
            groups.append({"group": f"G-{len(groups) + 1:02}", **about, "issues": members})
        return groups

    def claims(self) -> None:
        if self.info["rechecks"] is None:  # from now on, a repeated check needs a new decision
            self.info["rechecks"] = len(self.evidence.rechecks)
            self.save_info()
        known = self.evidence.rechecks[: self.info["rechecks"]]
        order = [name for group in self.groups for name in group["issues"]]
        self.validate("claims", order, known)
        self.save_decisions()

    def again(self) -> None:
        late = {one["issue_id"] for one in self.evidence.rechecks[self.info["rechecks"] :]}
        if late:
            self.validate("again", [name for name in self.decisions if name in late], self.evidence.rechecks)
            self.save_decisions()

    def validate(self, kind: str, names: list[str], rechecks: list[dict]) -> None:
        entries = [
            (name, packets.claim(self.issues[name], self.evidence, [k for k in rechecks if k["issue_id"] == name]))
            for name in names
        ]
        for number, packet in enumerate(packets.packed(entries, MOST_CLAIMS), start=1):
            name, claims = f"{kind}-{number}", {issue_id: self.issues[issue_id] for issue_id, _ in packet}
            text = f"# {len(packet)} claims, packet {name}\n\n" + "\n\n".join(text for _, text in packet)
            text = packets.with_code(name, text)
            check = partial(self.rules.about_claims, name=name, code=code_of(text), claims=claims)
            answer = self.ask("claims", VALIDATOR, name, check, text)
            self.decisions |= {one["issue_id"]: {**one, "packet": name} for one in answer.get("decisions", [])}

    def write(self) -> None:
        wanted = [group for group in self.groups if self.confirmed(group)]
        entries = [
            (group["group"], packets.finding(group, self.issues, self.decisions, self.usable_paths(), self.evidence))
            for group in wanted
        ]
        for number, packet in enumerate(packets.packed(entries, MOST_FINDINGS), start=1):
            name = f"write-{number}"
            text = packets.with_code(
                name, f"# {len(packet)} findings, part {name}\n\n" + "\n\n".join(t for _, t in packet)
            )
            groups = {group: self.holes(group) for group, _ in packet}
            check = partial(self.rules.about_write, name=name, code=code_of(text), groups=groups)
            answer = self.ask("write", ANALYST, name, check, text)
            self.texts |= {one["group"]: one for one in answer.get("findings", [])}

    def holes(self, name: str) -> set[str]:
        """The known holes that the confirmed issues of a group name. The text may name no other one."""
        group = next(group for group in self.groups if group["group"] == name)
        issues = [self.issues[one] for one in self.confirmed(group)]
        return {hole for one in issues for key in ("title", "observed", "cves") for hole in cves_in(str(one[key]))}

    def confirmed(self, group: dict) -> list[str]:
        return [name for name in group["issues"] if self.decisions[name]["decision"] == CONFIRMED]

    def usable_paths(self) -> list[dict]:
        """Rule 6: a path in the report uses only confirmed issues."""
        good = {name for name, one in self.decisions.items() if one["decision"] == CONFIRMED}
        return [
            path for path in self.paths if all(not step["issue"] or step["issue"] in good for step in path["steps"])
        ]

    # --- files

    def ask(self, kind: str, agent: str, name: str, check: Callable[[dict], list[str]], text: str = "") -> dict:
        """The checked answer to a brief. Without a usable one, this becomes a task and the answer is empty."""
        if text and self.put(f"input/{name}.md", text):
            self.set_aside(name)
        self.put(f"briefs/{name}.md", self.brief(kind, name))
        path = self.folder / "answers" / f"{name}.json"
        answer, problems = read(path, kind) if path.is_file() else ({}, [])
        problems = problems or (check(answer) if answer else [])
        if not path.is_file() or problems:
            self.tasks.append(Task(agent, self.folder / "briefs" / f"{name}.md", path, problems))
            return {}
        return answer

    def brief(self, kind: str, name: str) -> str:
        place = self.folder.absolute() / "input"
        inputs = "\n".join(f"- `{place / file}`" for file in ("issues.md", "results.md", "leads.md", "policy.md"))
        excluded = ", ".join(self.evidence.excluded)
        rule = f"- Never name one of these: {excluded}. They are not part of the scan."
        rule += ' Write "an excluded target" instead.\n'
        values = {
            "INPUT": str(place / f"{name}.md"),
            "INPUTS": inputs,
            "ISSUES": str(place / "issues.md"),
            "COMPLETE": str(place / "complete.md"),
            "RESULTS": str(place / "results.md"),
            "FILE_B": str(place / FILE_B),
            "PROOFS": str(place / "proofs.jsonl"),
            "POLICY": str(place / "policy.md"),
            "NAME": name,
            "CHECKS": f"The checks are {', '.join(self.evidence.catalogue.checks)}.",
            "EXCLUDED": rule if excluded else "",
        }
        text = resources.files("kudo").joinpath(f"briefs/{kind}.md").read_text(encoding="utf-8")
        for key, value in values.items():
            text = text.replace("{{" + key + "}}", value)
        return text

    def read_input(self, name: str) -> str:
        return (self.folder / "input" / f"{name}.md").read_text(encoding="utf-8")

    def put(self, name: str, text: str) -> bool:
        """Writes a file for the agents. Returns whether it said something else before."""
        path = self.folder / name
        if path.is_file() and path.read_text(encoding="utf-8") == text:
            return False
        changed = path.is_file()
        write_private(path, text)
        return changed

    def set_aside(self, name: str) -> None:
        """The question is another one now. An answer to the old one is kept, and only an agent that reads the new one
        counts, also if the old one has not been answered yet."""
        row = [clock(datetime.now(UTC)), "-", "kudo", "set aside", str(self.folder / "briefs" / f"{name}.md")]
        with os.fdopen(os.open(self.folder / READS, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600), "a") as log:
            log.write("\t".join(row) + "\n")  # one line at the end, because agents can be writing too
        path = self.folder / "answers" / f"{name}.json"
        if path.is_file():
            number = 1
            while (target := path.parent / "earlier" / f"{name}-{number}.json").exists():
                number += 1
            write_private(target, path.read_bytes())
            path.unlink()

    def save(self, name: str, records: list[dict]) -> None:
        write_private(self.folder / name, "".join(json.dumps(one, ensure_ascii=False) + "\n" for one in records))

    def save_decisions(self) -> None:
        """Every issue and every lead with what became of it."""
        if self.tasks:
            return
        records = []
        for name, one in self.decisions.items():
            level = score_of(one.get("vector", ""))
            records.append(
                {
                    "assessment_id": self.folder.name,
                    "occurrence_id": name,
                    "control_id": self.issues[name]["check_id"],
                    "endpoint": self.issues[name]["endpoint"],
                    "proposed_disposition": one["decision"],
                    "argument_against": one["argument_against"],
                    "reason": one["reason"],
                    "shown_by": one["shown_by"],
                    "supporting_evidence": one["supporting"],
                    "contradicting_evidence": one["contradicting"],
                    "vector": one.get("vector", ""),
                    "severity": level[0] if level else "",
                    "unanswered_question": one.get("question", ""),
                    "closure_criterion": one.get("closed_by", ""),
                    "owner": one.get("owner", ""),
                    "packet": one["packet"],
                    "review_status": "pending",
                }
            )
        records += [
            {
                "assessment_id": self.folder.name,
                "occurrence_id": name,
                "proposed_disposition": one["outcome"],
                "reason": one["reason"],
                "becomes": own_id(name) if one["outcome"] == "accepted" else one.get("issue_id", ""),
                "supporting_evidence": self.leads[name]["events"],
                "review_status": "pending",
            }
            for name, one in self.outcomes.items()
        ]
        self.save("decisions.jsonl", records)
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["issue", "place", "claim", "question", "what settles it", "owner"])
        for name, one in self.decisions.items():
            if one["decision"] == OPEN:
                about = [self.issues[name]["endpoint"], self.issues[name]["title"]]
                row = [name, *about, one["question"], one["closed_by"], one["owner"]]
                writer.writerow([cell(self.evidence.without_excluded(value)) for value in row])
        for name, lead, reason in self.unclear():
            writer.writerow(
                [
                    cell(self.evidence.without_excluded(v))
                    for v in (name, lead["endpoint"], lead["title"], reason, "", "")
                ]
            )
        write_private(self.folder / "evidence-requests.csv", out.getvalue())

    def unclear(self) -> list[tuple[str, dict, str]]:
        """What the logs show and nobody could judge: the lead, and what is missing. A lead that was left to an issue
        is open again if that issue was disproved."""
        found = [(n, self.leads[n], one["reason"]) for n, one in self.outcomes.items() if one["outcome"] == "unclear"]
        for name, one in self.outcomes.items():
            issue = one.get("issue_id", "")
            if one["outcome"] == "known" and self.decisions.get(issue, {}).get("decision") == REJECTED:
                text = f"It was left to {issue}, and that report was disproved. {one['reason']}"
                found.append((name, self.leads[name], text))
        return found


def number_of(name: str) -> int:
    """100 for the review AS-100. A folder with another name, such as a copy made by hand, counts as the earliest."""
    found = re.fullmatch(r"AS-([0-9]+)", name)
    return int(found[1]) if found else 0


def info_of(folder: Path) -> dict:
    """What a review says about itself. Empty if it was stopped before it began."""
    try:
        info = json.loads((folder / "assessment.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return info if isinstance(info, dict) else {}


def own_id(lead: str) -> str:
    """The issue ID of an accepted lead. Everything else stays as it is."""
    return f"B-{lead[2:]}" if lead.startswith("L-") else lead


def cell(text: object) -> str:
    """One line that no spreadsheet program runs as a formula."""
    return safe_cell(" ".join(str(text).split()))


def digest(path: Path, most: int | None = None) -> str:
    with path.open("rb") as file:
        return hashlib.sha256(file.read(most if most is not None else -1)).hexdigest()


def briefs_digest() -> str:
    """Which wording of the briefs a review used."""
    folder = resources.files("kudo").joinpath("briefs")
    texts = [
        folder.joinpath(f"{name}.md").read_text(encoding="utf-8") for name in ("logs", "combine", "claims", "write")
    ]
    return hashlib.sha256("\0".join(texts).encode()).hexdigest()[:12]
