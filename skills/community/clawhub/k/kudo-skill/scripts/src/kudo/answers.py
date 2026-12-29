"""What the agents of an AI review answered, and the ten rules that it must follow.

Every function returns the problems in plain words, so that the agent can correct its answer. An empty list means that
the answer can be used.
"""

from __future__ import annotations

import ipaddress
import json
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Iterator
from functools import cache
from importlib import resources
from pathlib import Path

import fastjsonschema
from cvss.exceptions import CVSSError
from publicsuffixlist import PublicSuffixList

from kudo.controls import severity_of
from kudo.evidence import Evidence
from kudo.redact import MASK

CONFIRMED, OPEN, REJECTED = "confirmed", "needs evidence", "rejected"
VERSION_ONLY = "CVE.VERSION"  # a check that knows nothing but a version number
BY_VERSION = ("SVC.SUPPORT", "TLS.", "SSH.")  # what a version can show: no updates any more, or an old protocol
CVE = re.compile(r"\bCVE[\W_]{1,3}(\d{4})[\W_]{1,3}(\d{4,})", re.I)
# Every place where a link can begin, also inside of a word or of another link: with https://, or a name or an address
# with a path. A name in the DNS has at most 127 parts, and it can have letters of every script
TOP = r"(?:xn--[a-z0-9-]{1,59}|[^\W\d_]{2,24})"
NAME = rf"(?:[\w-]{{1,63}}\.){{1,126}}{TOP}"
PLACE = rf"(?:{NAME}|(?:\d{{1,3}}\.){{3}}\d{{1,3}}|\[[0-9a-f:.]{{2,45}}\])"
LINK = re.compile(
    rf"(?=((?:https?|ftp)://[^\s<>\"'`]*|(?<![\w@/-])(?<!\w\.){PLACE}(?::\d{{1,5}})?/[^\s<>\"'`]*))", re.I
)
# The host of a link, up to its port or path. Anything else behind the host, such as @ or \\, can hide where it leads
HOST = re.compile(r"(?:(?:https?|ftp)://)?(?:\[([0-9a-f:.]+)\]|([\w.-]+))(?::\d+)?(?:[/?#].*)?", re.I | re.S)
LOADS = re.compile(r"\b(?:curl|wget|fetch|iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b((?:\\\n|[^\n])*)", re.I)
MAIL = re.compile(rf"[\w.+-]{{1,64}}@({NAME})", re.I)
# Accents, symbols and signs such as the middle dot can be a part of a name. Quotes, brackets and dashes cannot
IN_A_NAME = ("M", "S", "Po")  # categories of Unicode
FULL_STOP = re.compile(r"\S[\u3002\uff61]\w")  # of other scripts. A browser takes them as dots
# What a person reads. Everything else in an answer is an ID, a place or a word from a list
PROSE = set(
    "title why reason observed expected cause text start goal needs argument_against vector_reason question closed_by"
    " owner severity_reason details impact remediation retest".split()
)
# Characters that nobody sees, although they count as letters or marks
UNSEEN = {
    0x034F,
    0x115F,
    0x1160,
    0x17B4,
    0x17B5,
    0x3164,
    0xFFA0,
    *range(0x180B, 0x1810),
    *range(0xFE00, 0xFE10),
    *range(0xE0100, 0xE01F0),
}
LONGEST_ANSWER = 5_000_000  # bytes


@cache
def format_of(kind: str):
    schema = json.loads(resources.files("kudo").joinpath("schema/review.json").read_text(encoding="utf-8"))
    parts = {"$schema": schema["$schema"], "definitions": schema["definitions"]}
    return fastjsonschema.compile({**parts, "$ref": f"#/definitions/{kind}"})


def read(path: Path, kind: str) -> tuple[dict, list[str]]:
    """The answer in a file. An agent may put it into a code block."""
    if path.stat().st_size > LONGEST_ANSWER:
        return {}, ["This answer is much too long"]
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    block = re.fullmatch(r"```(?:json)?\n(.*)\n```", text, re.S)
    try:
        answer = json.loads(block[1] if block else text)
        format_of(kind)(answer)
    except RecursionError:
        return {}, ["This is not one JSON object: it has too many brackets inside of each other"]
    except json.JSONDecodeError as error:
        return {}, [f"This is not one JSON object: {error}"]
    except fastjsonschema.JsonSchemaValueException as error:
        return {}, [f"The format is wrong: {error.message.replace('data', 'answer', 1)}"]
    return answer, []


def said(value: object) -> str:
    """A part of an answer inside of a problem, so that nobody takes it for words of kudo."""
    return json.dumps(str(value)[:80])


def cves_in(text: str) -> set[str]:
    return {f"CVE-{year}-{number}" for year, number in CVE.findall(text)}


def field_of(place: str) -> str:
    """The name of the field, such as why for "leads 1 why" and references for "references 2"."""
    return next((word for word in reversed(place.split()) if not word.isdigit()), "")


def is_network(text: str) -> bool:
    try:
        return "/" in text and bool(ipaddress.ip_network(text.rstrip(".,;:)").replace("[", "").replace("]", "")))
    except ValueError:  # also for 203.0.113.9/7, because that is no beginning of a network
        return False


def readings(text: str) -> tuple[str, str]:
    """A text as it is, and with every accent, symbol and sign as a part of the name beside it. Otherwise a name with a
    symbol in it would look like the name behind the symbol. The letter for them is one that no target has."""
    parts = (not one.isascii() and unicodedata.category(one).startswith(IN_A_NAME) for one in text)
    return text, "".join("\u00e6" if part else one for one, part in zip(text, parts, strict=True))


def invisible(text: str) -> bool:
    """Whether a character changes a text without being seen, such as one that divides a name."""
    return any((unicodedata.category(one)[0] == "C" and one not in "\n\r\t") or ord(one) in UNSEEN for one in text)


def disguised(text: str) -> str:
    """The first character or word with another form of an ordinary letter, such as a wide letter or a small digit. A
    program or a person can read it as the ordinary one, and then a name, a link or a secret is there that no check has
    seen."""
    for one in dict.fromkeys(text):
        plain = unicodedata.normalize("NFKC", one)
        if plain != one and one != "\u2026" and re.search(r"[!-~]", plain):
            return one
    if match := FULL_STOP.search(text):
        return match.group()
    # A Latin word with a Cyrillic or Greek letter in it, such as CVE with another C
    return next((word for word in re.findall(r"[^\W\d_]{2,}", text) if len(scripts_of(word)) > 1), "")


def scripts_of(word: str) -> set[str]:
    """LATIN, CYRILLIC or GREEK. Other alphabets do not look like these."""
    names = {unicodedata.name(one, "").partition(" ")[0] for one in word if not one.isascii()}
    return (names & {"LATIN", "CYRILLIC", "GREEK"}) | ({"LATIN"} if re.search("[A-Za-z]", word) else set())


def score_of(vector: str) -> tuple[str, float] | None:
    """The level and the score, or None if this is no base vector of CVSS 3."""
    try:
        return severity_of(vector) if re.match(r"CVSS:3\.[01]/", vector) else None
    except CVSSError:
        return None


def texts_in(value: object, place: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(value, str):
        yield place, value
    elif isinstance(value, dict):
        for name, one in value.items():
            yield from texts_in(one, f"{place} {name}".strip())
    elif isinstance(value, list):
        for number, one in enumerate(value, start=1):
            yield from texts_in(one, f"{place} {number}")


class Rules:
    def __init__(self, evidence: Evidence):
        self.evidence, self.suffixes = evidence, PublicSuffixList()

    # --- for every answer

    def about_words(self, answer: dict) -> list[str]:
        """Rule 8: no excluded target and no secret."""
        problems = []
        for place, text in texts_in(answer):
            if invisible(text):
                problems.append(f"{place}: has an invisible character. Write the text without it")
            if other := disguised(text):
                problems.append(f"{place}: write {said(other)} with ordinary letters, digits and signs")
            found = self.evidence.excluded_in(text)
            if found:
                problems.append(f'{place}: names {", ".join(found)}. Write "an excluded target" instead')
            if field_of(place) in PROSE and (link := self.foreign_link(text)):
                problems.append(
                    f"{place}: {said(link)} leads to a system that is no target. Write only its name, without https://"
                    " and without a path. In a finding, a page of a vendor or a standard belongs into references"
                )
            masked = self.evidence.run.redactor.mask(text)
            if masked != text:
                at = max(0, masked.find(MASK) - 60)
                problems.append(
                    f"{place}: looks like it holds a secret. Leave the value out. If it is none, write this place in"
                    f" another way, for example without a colon or an equals sign: {said(masked[at : at + 120])}"
                )
        return problems

    def about_ids(self, place: str, names: Iterable[str]) -> list[str]:
        """Rule 1: only records that exist."""
        missing = [name for name in names if not self.evidence.exists(name)]
        return [f"{place}: {', '.join(missing[:5])} does not exist"] if missing else []

    # --- job 1

    def about_logs(self, answer: dict, name: str, code: str) -> list[str]:
        problems = about_part(answer["part"], answer["code"], name, code)
        for number, lead in enumerate(answer["leads"], start=1):
            place = f"lead {number}"
            problems += self.about_ids(place, lead["events"])
            problems += self.about_check(place, lead["check_id"])
            if lead["endpoint"] and not self.evidence.targets(lead["endpoint"]):
                problems.append(
                    f"{place}: {said(lead['endpoint'])} is not a target. Give the target where it was seen, written as"
                    " in the logs, such as 192.0.2.10:443/tcp or www.example.org, or leave it empty"
                )
        for number, change in enumerate(answer["corrections"], start=1):
            place = f"correction {number}"
            problems += self.about_ids(place, change["events"])
            check = self.evidence.checks.get((change["check_id"], change["endpoint"]))
            if not check:
                problems.append(
                    f"{place}: File A has no result for {change['check_id']} at {said(change['endpoint'])}. Search"
                    " complete.md for the place, or leave this correction out"
                )
            elif not any(self.evidence.concerns(name, check) for name in change["events"]):
                problems.append(
                    f"{place}: none of these lines comes from this check and this place. Name lines that show the gap,"
                    " or leave this correction out"
                )
        for number, text in enumerate(answer["instructions"], start=1):
            problems += self.about_ids(f"instruction {number}", text["events"])
        return problems + self.about_words(answer)

    def about_check(self, place: str, check_id: str) -> list[str]:
        known = not check_id or check_id in self.evidence.catalogue.checks
        return [] if known else [f"{place}: there is no check {check_id}"]

    # --- job 2

    def about_combine(self, answer: dict, leads: dict[str, dict]) -> list[str]:
        """leads: every lead of job 1 by its ID. Rule 2: each of them needs an outcome."""
        problems = once("lead", [lead["lead_id"] for lead in answer["leads"]], leads)
        accepted = {
            lead["lead_id"]: {
                "issue_id": lead["lead_id"],
                "endpoint": lead.get("endpoint", ""),
                "evidence": leads.get(lead["lead_id"], {}).get("events", []),
            }
            for lead in answer["leads"]
            if lead["outcome"] == "accepted"
        }
        for lead in answer["leads"]:
            place = f"lead {lead['lead_id']}"
            if lead["outcome"] == "known" and lead.get("issue_id") not in self.evidence.issues:
                problems.append(f"{place}: a known lead needs the issue_id of the issue in File A that covers it")
            if lead["outcome"] == "accepted":
                missing = [
                    name for name in ("title", "check_id", "endpoint", "observed", "expected") if not lead.get(name)
                ]
                if missing:
                    problems.append(f"{place}: an accepted lead needs {', '.join(missing)}")
                    continue
                problems += self.about_check(place, lead["check_id"])
                if not self.evidence.targets(lead["endpoint"]):
                    problems.append(f"{place}: {said(lead['endpoint'])} is not a target")
                elif lead["lead_id"] in leads and not any(
                    self.evidence.belongs(event, {**accepted[lead["lead_id"]], "evidence": []})
                    for event in leads[lead["lead_id"]]["events"]
                ):
                    problems.append(
                        f"{place}: none of its lines comes from {said(lead['endpoint'])}. Give the place where it was"
                        " seen, or another outcome"
                    )
        grouped = Counter(name for group in answer["groups"] for name in group["issues"])
        problems += [f"{name} is in more than one group" for name, number in grouped.items() if number > 1]
        for name in grouped:
            problems += self.about_issue("groups", name, accepted)
        for number, text in enumerate(answer["contradictions"], start=1):
            names = [name for name in text["records"] if name not in leads]
            problems += self.about_ids(f"contradiction {number}", names)
        for number, path in enumerate(answer["paths"], start=1):
            for place, step in enumerate(path["steps"], start=1):
                problems += self.about_step(f"path {number}, step {place}", step, accepted)
        return problems + self.about_words(answer)

    def about_issue(self, place: str, name: str, accepted: dict[str, dict]) -> list[str]:
        if name in self.evidence.issues or name in accepted:
            return []
        return [f"{place}: {name} is neither an issue of File A nor an accepted lead"]

    def about_step(self, place: str, step: dict, accepted: dict[str, dict]) -> list[str]:
        """Rule 6: a step is shown by evidence, or it says what must be true."""
        problems = self.about_issue(place, step["issue"], accepted) if step["issue"] else []
        problems += self.about_ids(place, step["evidence"])
        if step["state"] == "shown" and not (step["evidence"] and step["issue"]):
            problems.append(f"{place}: a step that is shown needs its issue and evidence. Otherwise it is assumed")
        elif step["state"] == "shown" and not problems:
            issue = accepted.get(step["issue"]) or self.evidence.issues[step["issue"]]
            problems += [
                f"{place}: {name} does not show this step. Name evidence of this issue, or lines of the logs about its"
                " place"
                for name in step["evidence"]
                if not self.evidence.shows(name, issue)
            ]
        if step["state"] == "assumed" and not step.get("needs"):
            problems.append(f"{place}: an assumed step needs in needs what would have to be true")
        return problems

    # --- validation

    def about_claims(self, answer: dict, name: str, code: str, claims: dict[str, dict]) -> list[str]:
        """claims: the issues of this packet."""
        problems = about_part(answer["packet"], answer["code"], name, code)
        problems += once("claim", [one["issue_id"] for one in answer["decisions"]], claims)
        for one in answer["decisions"]:
            if one["issue_id"] in claims:
                problems += [f"{one['issue_id']}: {text}" for text in self.about_decision(one, claims[one["issue_id"]])]
        return problems + self.about_words(answer)

    def about_decision(self, one: dict, claim: dict) -> list[str]:
        problems = [
            f"{name} is no evidence. Name lines of the logs, evidence or repeated checks (EV-, E- or K-)"
            for name in [*one["supporting"], *one["contradicting"]]
            if self.evidence.exists(name) and not self.evidence.is_proof(name)
        ]
        problems += [
            f"the repeated check {name} is about another issue or had another result, so it does not show this"
            for kind in ("supporting", "contradicting")
            for name in one[kind]
            if not self.evidence.fits(name, claim["issue_id"], kind == "supporting")
        ]
        problems += self.about_ids("evidence", [*one["supporting"], *one["contradicting"]])
        problems = problems or [
            f"{name} is a command or a note of kudo, so it shows nothing. Name evidence or lines that a tool wrote"
            for name in [*one["supporting"], *one["contradicting"]]
            if not self.evidence.was_seen(name)
        ]
        if one["decision"] == CONFIRMED:
            if not one["supporting"]:
                problems.append("a confirmed claim needs supporting evidence")
            elif not problems and not any(self.evidence.is_own(name, claim) for name in one["supporting"]):
                problems.append("a confirmed claim needs its own evidence or a repeated check of it in supporting")
            elif not problems and not self.evidence.lines_were_complete(  # rule 4
                [
                    *one["supporting"],
                    *(own for name in one["supporting"] for own in self.evidence.same_line(name, claim)),
                ]
            ):
                problems.append("the check was stopped while this evidence was written. Say needs evidence")
            if one["shown_by"] == "nothing":
                problems.append("a confirmed claim needs in shown_by what shows it")
            about_cve = claim.get("cves") or claim["check_id"].startswith("CVE.")
            enough = BY_VERSION[:1] if claim.get("lead_id") else BY_VERSION  # a lead was never tested by a tool
            if claim["check_id"] == VERSION_ONLY or (about_cve and one["shown_by"] == "version"):  # rule 10
                problems.append("a version number alone never confirms a CVE. Say needs evidence")
            elif about_cve and claim.get("lead_id"):
                problems.append("no tool has tested for this hole, only the logs name it. Say needs evidence")
            elif one["shown_by"] == "version" and not claim["check_id"].startswith(enough):
                problems.append("a version number alone does not show this. Say needs evidence")
            if not score_of(one.get("vector", "")):
                problems.append(
                    "a confirmed claim needs a valid vector, such as CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N"
                )
            if not one.get("vector_reason"):
                problems.append("a confirmed claim needs in vector_reason why the vector fits")
            return problems
        if one.get("vector"):  # rule 5
            problems.append("only a confirmed claim gets a vector")
        if one["decision"] == REJECTED and not one["contradicting"]:
            problems.append(
                "a claim is rejected only if evidence disproves it. Name it in contradicting, or say needs evidence"
            )
        elif one["decision"] == REJECTED and not problems:
            if not any(self.evidence.belongs(name, claim) for name in one["contradicting"]):
                problems.append(
                    "nothing in contradicting is about the place of this claim. Name its own evidence, or lines of the"
                    " logs about the same host or name"
                )
        if one["decision"] == OPEN:
            missing = [name for name in ("question", "closed_by", "owner") if not one.get(name)]
            if missing:
                problems.append(f"an open claim needs {', '.join(missing)}")
        return problems

    # --- the texts

    def about_write(self, answer: dict, name: str, code: str, groups: dict[str, set[str]]) -> list[str]:
        """groups: for each finding, the known holes that its confirmed issues name."""
        problems = about_part(answer["part"], answer["code"], name, code)
        problems += once("finding", [one["group"] for one in answer["findings"]], groups)
        for one in answer["findings"]:
            if not score_of(one["vector"]):
                problems.append(f"{one['group']}: the vector is not a valid CVSS 3.1 vector")
            for place, text in texts_in({key: value for key, value in one.items() if key != "group"}):
                if more := sorted(cves_in(text) - groups.get(one["group"], set())):
                    problems.append(f"{one['group']} {place}: {', '.join(more)} is in none of its confirmed issues")
        return problems + self.about_words(answer)

    def foreign_link(self, text: str) -> str:
        """The first link in a text that does not lead to a target: a page, a download or a mail address."""
        links = [match[1] for one in readings(text) for match in LINK.finditer(one)]
        loaded = [one for rest in LOADS.findall(text) for one in readings(rest)]
        links += [name for one in loaded for name in re.findall(PLACE, one, re.I)]
        for link in links:
            found = HOST.fullmatch(link.rstrip(".,;:!?)"))
            host = (found[1] or found[2]).lower().rstrip(".") if found else ""
            # A file such as nginx.conf, a folder, or a network such as 192.0.2.0/24
            if "://" not in link and (is_network(link) or not self.is_public(host)):
                continue
            if not host or not self.evidence.targets(host):
                return link
        mails = (match for one in readings(text) for match in MAIL.finditer(one))
        return next((match.group() for match in mails if not self.is_known(match[1].lower())), "")

    def is_public(self, host: str) -> bool:
        """Whether it could be reached: an address, or a name whose end really exists."""
        end = host.rpartition(".")[2]
        if ":" in host or host.replace(".", "").isdigit() or not end.isascii():
            return True
        return self.suffixes.publicsuffix(end, accept_unknown=False) is not None

    def is_known(self, domain: str) -> bool:
        """Whether a mail address belongs to the client: to a target, or to the domain of one."""
        names = self.evidence.targets_by_name
        return any(name == domain or name.endswith(f".{domain}") or domain.endswith(f".{name}") for name in names)


def about_part(name: str, code: str, wanted: str, right: str) -> list[str]:
    problems = [] if name == wanted else [f"This is the answer for {said(name)}, not for {wanted}"]
    return problems + (
        [] if code == right else ["The code is not the one at the end of the file. Read it to its last line"]
    )


def once(what: str, names: list[str], wanted: Iterable[str]) -> list[str]:
    """Rule 2: everything gets exactly one answer."""
    counted, wanted = Counter(names), list(wanted)
    problems = [f"There is no {what} {name}" for name in counted if name not in wanted]
    problems += [f"The {what} {name} is there {number} times" for name, number in counted.items() if number > 1]
    missing = [name for name in wanted if name not in counted]
    more = f" and {len(missing) - 10} more" if len(missing) > 10 else ""
    return problems + ([f"No answer for {what} {', '.join(missing[:10])}{more}"] if missing else [])
