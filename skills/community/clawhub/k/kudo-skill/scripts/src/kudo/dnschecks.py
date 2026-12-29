"""The verdicts about names, domains and mail.

Each check runs twice: once live, so that every question it needs is asked and saved, and once from the saved answers.
Only the second time counts.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from publicsuffixlist import PublicSuffixList

from kudo.lookup import REAL_ANSWERS, Answer
from kudo.questions import NameServers, Source, main_domain
from kudo.results import INCONCLUSIVE, NOT_APPLICABLE, PARTIAL, Endpoint, Results
from kudo.targets import PRIVATE, Row, Scope

SERVICES = (
    "_sip._tls",
    "_sip._tcp",
    "_sipfederationtls._tcp",
    "_autodiscover._tcp",
    "_ldap._tcp",
    "_kerberos._tcp",
    "_xmpp-client._tcp",
    "_xmpp-server._tcp",
    "_imaps._tcp",
    "_submission._tcp",
    "_caldavs._tcp",
    "_carddavs._tcp",
)
REFUSALS = ("REFUSED", "NOTAUTH", "NOTIMP")
# Resolvers that check signatures give no answer about such a domain, so its users cannot reach it
UNREACHABLE = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H"
INTERNAL = [
    *PRIVATE,
    *map(ipaddress.ip_network, ("169.254.0.0/16", "fe80::/10", "127.0.0.0/8", "::1/128", "0.0.0.0/8")),
]
OTHER_DOMAIN = "example.com"  # a question that no name server of a client should answer


@dataclass(frozen=True)
class Hit:
    """One result of BadDNS."""

    module: str
    signature: str
    confidence: str
    indicator: str
    trigger: str
    evidence: str = ""


@dataclass
class BadDns:
    """What BadDNS said about one name, and which of its modules finished."""

    hits: list[Hit] = field(default_factory=list)
    done: set[str] = field(default_factory=set)
    referenced: list[str] = field(default_factory=list)  # outside domains that a record names

    def of(self, *modules: str) -> list[Hit]:
        return [hit for hit in self.hits if hit.module in modules]


class Verdicts:
    """Passes verdicts on to File A, with the saved answers as evidence. In the live round nothing is passed on."""

    def __init__(self, source: Source, scope: Scope, results: Results | None, tool: str):
        self.source, self.scope, self.results, self.tool = source, scope, results, tool

    def proof(self, answer: Answer, lines: int = 40) -> str:
        """Only in the second round, when the source holds saved answers and there are results."""
        line, argv, text = self.source.place(answer)
        if answer.rtype == "AXFR":  # a zone can name excluded targets, so only its frame is shown
            frame = [f"{one.owner} {one.ttl} IN SOA {one.value}" for one in answer.records if one.rtype == "SOA"]
            note = f"[{len(answer.records)} records in all. Only the first and the last one are shown here]"
            text = "\n".join([f";; status: {answer.status}", *frame[:2], note])
        shown = "\n".join(text.splitlines()[:lines]) or answer.status
        return self.results.evidence(self.tool, self.source.path, line, shown, command=argv, time=answer.time)

    def judge(self, check_id: str, name: str, how_far: str, detail: str, answers: Iterable[Answer] = ()) -> None:
        if self.results:
            evidence = [self.proof(answer) for answer in answers if answer.raw]
            self.results.judge(check_id, Endpoint(name=name), [self.tool], how_far, detail, evidence)

    def issue(
        self,
        check_id: str,
        name: str,
        title: str,
        observed: str,
        expected: str,
        answers: Iterable[Answer] = (),
        *,
        evidence: Iterable[str] = (),
        condition: str = "",
        soon: bool = False,
        lines: int = 40,
        vector: str = "",
    ) -> None:
        if self.results:
            answers = list(answers)
            proofs = [*evidence, *(self.proof(answer, lines) for answer in answers if answer.raw)]
            proofs = proofs or [self.proof(answer) for answer in answers[:1]]  # the status alone is a proof too
            self.results.issue(
                check_id,
                Endpoint(name=name),
                [self.tool],
                title,
                observed,
                expected,
                proofs,
                condition=condition,
                soon=soon,
                vector=vector,
            )


def label(name: str) -> str:
    """A name that nobody has, and the same one when the saved answers are judged."""
    return f"kudo-{hashlib.sha256(name.encode()).hexdigest()[:12]}.{name}"


def host(value: str) -> str:
    return value.rstrip(".").lower()


def end_of_alias(answer: Answer) -> str:
    aliases = answer.values("CNAME")
    return host(aliases[-1]) if aliases else ""


def is_internal(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    return any(ip.version == network.version and ip in network for network in INTERNAL)


def no_answer(answer: Answer) -> str:
    return f"The DNS server gave no usable answer: {answer.status}."


# --- first step: names, aliases, delegation, mail, registration


def check_names(verdicts: Verdicts, names: list[Row], found: Callable[[str], BadDns], warning_days: int) -> None:
    wild = wildcards(names, found)
    for row in names:
        Name(verdicts, row, found(row.value), wild.get(row.value, [])).run()
        if row.kind == "domain":
            Domain(verdicts, row, found(row.value)).run()
    check_registrations(verdicts, names, found, warning_days)


def wildcards(names: list[Row], found: Callable[[str], BadDns]) -> dict[str, list[Hit]]:
    """BadDNS reports a dead *.example.org at every name below it. Here it belongs to one name: the one above, or the
    first one below if that is not on the list."""
    listed, places = {row.value for row in names}, {}
    for row in sorted(names, key=lambda row: row.value):
        for hit in found(row.value).of("WILDCARD"):
            above = hit.trigger.removeprefix("*.")
            holder = above if above in listed else places.setdefault(("first", above), row.value)
            places.setdefault(holder, {}).setdefault((hit.trigger, hit.signature), hit)
    return {name: list(hits.values()) for name, hits in places.items() if isinstance(hits, dict)}


class Name:
    def __init__(self, verdicts: Verdicts, row: Row, baddns: BadDns, wild: list[Hit]):
        """wild: dead wildcards that are reported at this name."""
        self.verdicts, self.row, self.name, self.baddns, self.wild = verdicts, row, row.value, baddns, wild
        self.source = verdicts.source

    def run(self) -> None:
        answer, six = (self.source.ask(self.name, rtype) for rtype in ("A", "AAAA"))
        target = end_of_alias(answer) or end_of_alias(self.source.ask(self.name, "CNAME"))
        self.exists(answer, target)
        self.moved(answer, six)
        self.alias(answer, six, target)
        self.takeover(answer, six, target)
        self.wildcard()

    def exists(self, answer: Answer, target: str) -> None:
        if answer.status == "NOERROR" or (answer.status == "NXDOMAIN" and target):
            self.verdicts.judge("DNS.NAME", self.name, "complete", "The name exists.", [answer])
        elif answer.status == "NXDOMAIN":
            self.verdicts.issue(
                "DNS.NAME",
                self.name,
                "The listed name does not exist",
                "no such name",
                "an existing name. Check the target list for a typing error",
                [answer],
            )
            self.verdicts.judge("DNS.NAME", self.name, "complete", "The DNS server says that there is no such name.")
        else:
            self.verdicts.judge("DNS.NAME", self.name, INCONCLUSIVE, no_answer(answer), [answer])

    def moved(self, answer: Answer, six: Answer) -> None:
        """Every tool stays with the approved addresses, so a name that has others now is only reported."""
        if self.verdicts.results and answer.status in REAL_ANSWERS and six.status in REAL_ANSWERS:
            before = sorted({*self.row.addresses, *self.row.unscanned})
            now = sorted({str(ipaddress.ip_address(value)) for one in (answer, six) for value in one.values(one.rtype)})
            if now != before:
                text = f"approved and scanned: {', '.join(before) or 'none'}. Now: {', '.join(now) or 'none'}"
                proofs = [self.verdicts.proof(one) for one in (answer, six)]
                self.verdicts.results.observe(
                    Endpoint(name=self.name), "address changed", text, [self.verdicts.tool], proofs
                )

    def alias(self, answer: Answer, six: Answer, target: str) -> None:
        if not target:
            state = NOT_APPLICABLE if answer.status in REAL_ANSWERS else INCONCLUSIVE
            detail = "The name is no alias." if state == NOT_APPLICABLE else no_answer(answer)
            self.verdicts.judge("DNS.ALIAS", self.name, state, detail, [answer])
            return
        hits = self.baddns.of("CNAME")
        observed = ""
        if hits:
            observed = f"{target}: " + "; ".join(f"{hit.signature} ({hit.confidence})" for hit in hits)
        elif answer.status == "NXDOMAIN":
            observed = f"{target} does not exist"
        elif answer.status == "NOERROR" and six.status == "NOERROR" and not (answer.values("A") or six.values("AAAA")):
            observed = f"{target} has no address"
        if observed:
            lives = answer.values("A") or six.values("AAAA")  # the provider answers, but the resource is gone
            self.verdicts.issue(
                "DNS.ALIAS",
                self.name,
                "The alias leads to a resource that does not exist any more" if lives else "The alias leads to nothing",
                observed,
                "a live address, or no alias",
                [answer],
                evidence=[hit.evidence for hit in hits if hit.evidence],
            )
        leads_on = bool(answer.values("A")) or six.status in REAL_ANSWERS
        real = answer.status in REAL_ANSWERS and leads_on and "CNAME" in self.baddns.done
        self.verdicts.judge(
            "DNS.ALIAS",
            self.name,
            "complete" if real or observed else PARTIAL if answer.status in REAL_ANSWERS else INCONCLUSIVE,
            f"The alias leads to {target}.",
            [answer],
        )

    def takeover(self, answer: Answer, six: Answer, target: str) -> None:
        for hit in [*self.baddns.of("CNAME", "MX", "TXT"), *self.wild]:
            condition = "" if hit.module == "CNAME" else hit.signature  # Nuclei can report the name itself too
            self.verdicts.issue(
                "CLD.TAKEOVER",
                self.name,
                "Somebody else may be able to take over this name",
                f"{hit.signature}: {hit.indicator} at {hit.trigger} ({hit.confidence} confidence)",
                "a resource that the client still owns, or no record",
                [answer],
                evidence=[hit.evidence] if hit.evidence else [],
                condition=f"{hit.signature} {hit.trigger}" if hit in self.wild else condition,
            )
        self.below()
        state, detail = "complete", f"The alias leads to {target}." if target else "The name is no alias."
        detail += " Dead name servers are a result of DNS.DELEGATION."
        if answer.status not in REAL_ANSWERS:  # for BadDNS, a dead DNS server is the same as a missing record
            state, detail = INCONCLUSIVE, no_answer(answer)
        elif not {"CNAME", "MX"} <= self.baddns.done:
            state, detail = INCONCLUSIVE, "BadDNS did not finish."
        elif target and not (answer.values("A") or six.values("AAAA")):
            what = f"{target} {'does not exist' if answer.status == 'NXDOMAIN' else 'has no address'}"
            if self.baddns.of("CNAME"):
                detail = f"{what}, and BadDNS recognised the provider."
            else:
                state = PARTIAL
                detail = f"{what}. BadDNS knows only some providers, so find out who can create this name."
        elif target and not self.row.addresses:
            state = PARTIAL
            detail = "The website was not requested, because no address of the name is approved. Look at it yourself."
        elif answer.status == "NXDOMAIN":
            state, detail = NOT_APPLICABLE, "The name does not exist."
        self.verdicts.judge("CLD.TAKEOVER", self.name, state, detail, [answer])

    def below(self) -> None:
        """BadDNS looks up names for certificates and mail keys. A dead wildcard answers for all of them."""
        probe = self.source.ask(label(self.name), "A")
        dead = end_of_alias(probe) if probe.status == "NXDOMAIN" else ""
        hits = [hit for hit in self.baddns.of("DELEGATION") if dead and hit.signature != "GENERIC"]
        if hits and not any(hit.trigger == f"*.{self.name}" for hit in self.wild):
            self.verdicts.issue(
                "CLD.TAKEOVER",
                self.name,
                "Somebody else may be able to take over every name below this one",
                f"{hits[0].signature}: *.{self.name} leads to {dead}, which does not exist ({hits[0].confidence} "
                "confidence). This includes the names for certificates and mail keys",
                "a resource that the client still owns, or no wildcard",
                [probe],
                evidence=[hit.evidence for hit in hits[:3] if hit.evidence],
                condition="wildcard",
            )

    def wildcard(self) -> None:
        answer = self.source.ask(label(self.name), "A")
        target = end_of_alias(answer)
        if answer.status not in REAL_ANSWERS:
            self.verdicts.judge("DNS.WILDCARD", self.name, INCONCLUSIVE, no_answer(answer), [answer])
        elif answer.status == "NXDOMAIN" and target:
            self.verdicts.issue(
                "DNS.WILDCARD",
                self.name,
                "A wildcard leads to nothing",
                f"*.{self.name} leads to {target}, which does not exist",
                "a live name, or no wildcard",
                [answer],
            )
            self.verdicts.judge("DNS.WILDCARD", self.name, "complete", "A name that nobody has was looked up.")
        elif answer.status == "NOERROR":  # a name that nobody has exists
            six = self.source.ask(label(self.name), "AAAA") if not answer.values("A") else answer
            where = target or ", ".join([*answer.values("A"), *six.values("AAAA")]) or "records without an address"
            dead = target and six is not answer and six.status in REAL_ANSWERS and not six.values("AAAA")
            if dead:
                self.verdicts.issue(
                    "DNS.WILDCARD",
                    self.name,
                    "A wildcard leads to nothing",
                    f"*.{self.name} leads to {where}, which has no address",
                    "a live name, or no wildcard",
                    [answer, six],
                )
            state = "complete" if six.status in REAL_ANSWERS else PARTIAL
            self.verdicts.judge("DNS.WILDCARD", self.name, state, f"The wildcard leads to {where}.", [answer])
        else:
            self.verdicts.judge(
                "DNS.WILDCARD", self.name, NOT_APPLICABLE, "There is no wildcard below this name.", [answer]
            )


class Domain:
    def __init__(self, verdicts: Verdicts, row: Row, baddns: BadDns):
        self.verdicts, self.name, self.baddns, self.source = verdicts, row.value, baddns, verdicts.source
        self.servers = NameServers(self.source, verdicts.scope, self.name)
        self.skipped = [f"{name} {why}" for name in self.servers.names if (why := self.servers.why_not(name))]
        self.allowed = self.servers.allowed

    def run(self) -> None:
        self.delegation()
        self.transfer()
        self.labels()
        self.signature()
        self.mail()

    def rest(self) -> str:
        return f" Not asked: {', '.join(self.skipped)}." if self.skipped else ""

    def delegation(self) -> None:
        unknown = [name for name in self.servers.unknown if not self.servers.all[name]]
        bad = [
            f"{name} has no address" for name, found in self.servers.all.items() if not found and name not in unknown
        ]
        silent, answers = unknown, []
        for name, address in self.allowed:
            answer = self.source.ask(self.name, "SOA", server=address, recurse=False)
            answers.append(answer)
            if answer.status == "NO-ANSWER":
                silent.append(name)
            elif answer.status != "NOERROR":
                bad.append(f"{name} answers {answer.status}")
            elif "aa" not in answer.flags:
                bad.append(f"{name} is not responsible for the domain")
        if bad:
            self.verdicts.issue(
                "DNS.DELEGATION",
                self.name,
                "A listed name server does not answer for the domain",
                "; ".join(bad),
                "every listed name server answers for the domain",
                answers or [self.source.ask(self.name, "NS")],
            )
        told = self.servers.referral is not None  # the parent zone can list other servers than the zone itself
        known = bool(self.servers.names) and told and not silent and not self.skipped
        some = any(answer.status != "NO-ANSWER" for answer in answers)
        detail = (
            f"{len(self.servers.names)} name servers are listed." if self.servers.names else "No name server was found."
        )
        detail += f" No answer: {', '.join(silent)}." if silent else ""
        detail += "" if told else " The parent zone did not tell its list."
        self.verdicts.judge(
            "DNS.DELEGATION",
            self.name,
            "complete" if known else PARTIAL if some else INCONCLUSIVE,
            detail + self.rest(),
            answers,
        )

    def transfer(self) -> None:
        unclear, answers = [], []
        for name, address in self.allowed:
            answer = self.source.ask(self.name, "AXFR", server=address)
            answers.append(answer)
            if answer.status == "NOERROR" and len(answer.records) > 1:
                self.verdicts.issue(
                    "DNS.TRANSFER",
                    self.name,
                    "A name server gives out the whole zone",
                    f"{name} gave out {len(answer.records)} records",
                    "refused",
                    [answer],
                    condition=name,
                    lines=12,
                )  # the records themselves stay in the restricted file
                self.leaked(name, answer)
            elif answer.status not in REFUSALS:
                unclear.append(f"{name} ({answer.status})")
        known = bool(self.allowed) and not unclear and not self.skipped
        detail = f"{len(answers)} addresses of name servers were asked." + (
            f" No clear refusal: {', '.join(unclear)}." if unclear else ""
        )
        self.verdicts.judge(
            "DNS.TRANSFER",
            self.name,
            "complete" if known else PARTIAL if len(unclear) < len(answers) else INCONCLUSIVE,
            detail + self.rest(),
        )

    def leaked(self, server: str, answer: Answer) -> None:
        """Names of the zone that are not on the target list. The client may have forgotten them."""
        listed = {row.value for row in self.verdicts.scope.rows if row.rule == "include"}
        excluded = [row.value for row in self.verdicts.scope.rows if row.rule == "exclude"]

        def allowed(name: str) -> bool:
            return not any(name == one or name.endswith(f".{one}") for one in excluded)

        rows = [(host(r.owner), r.rtype, host(r.value)) for r in answer.records if r.rtype in ("A", "AAAA", "CNAME")]
        hidden = {owner for owner, rtype, value in rows if rtype != "CNAME" and self.verdicts.scope.is_excluded(value)}
        hidden |= {name for owner, _, value in rows for name in (owner, value) if not allowed(name)}
        for _ in rows:  # an alias of an excluded name, and an alias of that one
            more = {owner for owner, rtype, value in rows if rtype == "CNAME" and value in hidden} - hidden
            if not more:
                break
            hidden |= more
        found: dict[str, str] = {}
        for owner, _, value in rows:
            if owner not in listed and owner[:1] not in "_*" and not {owner, value} & hidden:
                found.setdefault(owner, value)
        names = [f"{owner} ({value})" for owner, value in sorted(found.items())]
        if names and self.verdicts.results:
            more = f" and {len(names) - 50} more" if len(names) > 50 else ""
            self.verdicts.results.observe(
                Endpoint(name=self.name),
                "names in the open zone that are not on the target list",
                ", ".join(names[:50]) + more,
                [self.verdicts.tool],
                [self.verdicts.proof(answer, 12)],
            )

    def labels(self) -> None:
        probe = self.source.ask(label(self.name), "A")
        wildcard = end_of_alias(probe)
        real = [
            hit
            for hit in self.baddns.of("DELEGATION")
            if not wildcard or end_of_alias(self.source.ask(hit.trigger, "CNAME")) != wildcard
        ]
        if real:
            names = ", ".join(f"{hit.trigger} ({hit.signature})" for hit in real)
            self.verdicts.issue(
                "DNS.LABELS",
                self.name,
                "A name for certificates or mail keys leads to nothing",
                names,
                "a resource of the client, or no record",
                [self.source.ask(real[0].trigger, "CNAME")],
                evidence=[hit.evidence for hit in real if hit.evidence],
            )
        detail = "The usual names for certificates and mail keys were looked up."
        if probe.status not in REAL_ANSWERS:  # BadDNS cannot tell this from a missing record
            detail = no_answer(probe)
        elif "DELEGATION" not in self.baddns.done:
            detail = "BadDNS did not finish."
        done = detail.startswith("The usual")
        self.verdicts.judge("DNS.LABELS", self.name, "complete" if done else INCONCLUSIVE, detail, [probe])

    def signature(self) -> None:
        answer = self.source.validate(self.name)
        broken = re.search(r"broken trust chain|no valid", answer.raw)
        why = re.search(r"RRSIG has expired|RRSIG validity period has not begun|verify failed[^\n]{0,120}", answer.raw)
        observed = "not signed" if "; unsigned answer" in answer.raw else ""
        if broken:
            observed = f"the check of the signature failed{f': {why.group()}' if why else ''}"
        valid = "; fully validated" in answer.raw
        if observed:
            self.verdicts.issue(
                "DNS.DNSSEC",
                self.name,
                "The DNSSEC signature is not valid, so many DNS servers refuse the whole domain"
                if broken
                else "The domain is not protected with DNSSEC",
                observed,
                "signed, with a valid signature",
                [answer],
                vector=UNREACHABLE if broken else "",
            )
        self.verdicts.judge(
            "DNS.DNSSEC",
            self.name,
            "complete" if observed or valid else INCONCLUSIVE,
            "The signatures were checked from the root down."
            if observed or valid
            else "The check of the signatures gave no clear answer.",
            [answer],
        )

    def mail(self) -> None:
        for kind, name, title in (
            ("SPF", self.name, "It is not limited who may send mail for the domain"),
            ("DMARC", f"_dmarc.{self.name}", "Receivers are not told to refuse fake mail"),
        ):
            answer = self.source.ask(name, "TXT")
            hits = [hit for hit in self.baddns.of(kind) if hit.indicator != "No rua tag"]
            if answer.status not in REAL_ANSWERS or kind not in self.baddns.done:
                why = no_answer(answer) if answer.status not in REAL_ANSWERS else "BadDNS did not finish."
                self.verdicts.judge(f"MAIL.{kind}", self.name, INCONCLUSIVE, why, [answer])
                continue
            if hits:
                self.verdicts.issue(
                    f"MAIL.{kind}",
                    self.name,
                    title,
                    "; ".join(hit.indicator for hit in hits),
                    "v=spf1 ... -all" if kind == "SPF" else "p=quarantine or p=reject",
                    [answer],
                    evidence=[hit.evidence for hit in hits if hit.evidence],
                )
            self.verdicts.judge(f"MAIL.{kind}", self.name, "complete", "The record was read.", [answer])


def check_registrations(
    verdicts: Verdicts, names: list[Row], found: Callable[[str], BadDns], warning_days: int
) -> None:
    """One issue for each domain, at the shortest name that belongs to it."""
    suffixes = PublicSuffixList()
    holders: dict[str, str] = {}
    for row in sorted(names, key=lambda row: (row.value.count("."), row.value)):
        holders.setdefault(main_domain(row.value, suffixes), row.value)
    for row in names:
        domain = main_domain(row.value, suffixes)
        if holders[domain] != row.value:
            verdicts.judge("DOM.REGISTERED", row.value, NOT_APPLICABLE, f"This is checked at {holders[domain]}.")
            continue
        state, known = registration(verdicts, row.value, domain, "", warning_days)
        outside = {
            main_domain(other, suffixes)
            for name in names
            for other in found(name.value).referenced
            if holders.get(domain) == holders.get(main_domain(name.value, suffixes))
        }
        silent = []
        for other in sorted(outside - set(holders)):
            result, _ = registration(verdicts, row.value, other, "a record of this domain refers to it: ", 0)
            if result == INCONCLUSIVE:
                silent.append(f"{other} ({verdicts.source.registry(other).status.partition(' ')[0]})")
        if silent:
            state = PARTIAL if state == "complete" else state
            known += f" No clear answer about domains in the records: {', '.join(silent[:10])}."
        verdicts.judge("DOM.REGISTERED", row.value, state, known, [verdicts.source.registry(domain)])


def registration(verdicts: Verdicts, name: str, domain: str, why: str, warning_days: int) -> tuple[str, str]:
    """Reports a domain that is not registered, has expired or expires soon. Returns how much is known, and what."""
    answer, unclear = verdicts.source.registry(domain), (INCONCLUSIVE, "The registry gave no clear answer.")
    try:
        today = datetime.fromisoformat(answer.time)  # the day of the answer, because it can be judged again much later
    except ValueError:
        today = datetime.now(UTC)
    status, _, where = answer.status.partition(" ")
    if status == "404" and not where.startswith("https://rdap.org/"):  # that one only means: no such service
        verdicts.issue(
            "DOM.REGISTERED",
            name,
            "A domain is not registered",
            f"{why}{domain} is not registered",
            "registered by the client",
            [answer],
            condition=domain,
        )
        return "complete", f"{domain} is not registered."
    if status != "200":
        return unclear
    try:
        events = json.loads(answer.raw).get("events") or []
        text = next((event["eventDate"] for event in events if event.get("eventAction") == "expiration"), "")
        date = datetime.fromisoformat(text.replace("Z", "+00:00")) if text else None
    except (ValueError, AttributeError, TypeError, KeyError):
        return unclear
    if not date:
        return PARTIAL, f"{domain} is registered. The registry shows no expiry date."
    date = date if date.tzinfo else date.replace(tzinfo=UTC)
    if date <= today:
        verdicts.issue(
            "DOM.REGISTERED",
            name,
            "A domain has expired",
            f"{why}{domain} expired on {date:%Y-%m-%d}",
            "renewed in time",
            [answer],
            condition=domain,
        )
    elif date <= today + timedelta(days=warning_days):
        verdicts.issue(
            "DOM.REGISTERED",
            name,
            "A domain expires soon",
            f"{why}{domain} expires on {date:%Y-%m-%d}",
            f"registered for at least {warning_days} more days",
            [answer],
            condition=domain,
            soon=True,
        )
    return "complete", f"{domain} is registered until {date:%Y-%m-%d}."


# --- second step: the records themselves and the name servers


def check_records(verdicts: Verdicts, names: list[Row]) -> None:
    for row in names:
        Records(verdicts, row).run()


class Records:
    def __init__(self, verdicts: Verdicts, row: Row):
        self.verdicts, self.row, self.name, self.source = verdicts, row, row.value, verdicts.source

    def run(self) -> None:
        first = self.source.ask(self.name, "SOA")
        if first.status not in REAL_ANSWERS:
            for check_id in ("DNS.LOOKUPS", "DNS.PRIVATE") + (
                ("DNS.TARGETS", "DNS.CAA", "DNS.WALK", "DNS.RECURSION", "DNS.SYNC") if self.row.kind == "domain" else ()
            ):
                self.verdicts.judge(
                    check_id, self.name, INCONCLUSIVE, no_answer(first) + " Nothing else was asked.", [first]
                )
            return
        questions = [(self.name, rtype) for rtype in ("A", "AAAA", "CNAME")]
        if self.row.kind == "domain":
            questions += [(self.name, rtype) for rtype in ("NS", "MX", "TXT", "CAA", "DS", "DNSKEY")]
            questions += [(f"_dmarc.{self.name}", "TXT"), (f"_mta-sts.{self.name}", "TXT")]
            questions += [(f"{service}.{self.name}", "SRV") for service in SERVICES]
        answers = {question: self.source.ask(*question) for question in questions}
        self.lookups([first, *answers.values()])
        self.private(answers)
        if self.row.kind == "domain":
            self.targets(answers)
            self.authorities(answers[self.name, "CAA"])
            self.walk(answers[self.name, "DNSKEY"])
            self.servers()

    def lookups(self, answers: list[Answer]) -> None:
        silent = [f"{answer.name} {answer.rtype}" for answer in answers if answer.status not in REAL_ANSWERS]
        self.verdicts.judge(
            "DNS.LOOKUPS",
            self.name,
            PARTIAL if silent else "complete",
            f"{len(answers) - len(silent)} of {len(answers)} questions got an answer."
            + (f" Open: {', '.join(silent[:10])}." if silent else ""),
        )
        if self.verdicts.results:
            for answer in answers:
                for record in answer.records:
                    text = f"{record.owner} {record.rtype} {record.value}"
                    self.verdicts.results.observe(
                        Endpoint(name=self.name),
                        "DNS record",
                        text,
                        [self.verdicts.tool],
                        [],
                        {"owner": record.owner, "type": record.rtype, "value": record.value},
                    )

    def private(self, answers: dict[tuple[str, str], Answer]) -> None:
        both = [answers[self.name, rtype] for rtype in ("A", "AAAA")]
        for answer in both:
            for value in filter(is_internal, answer.values(answer.rtype)):
                self.internal(value, answer)
        known = all(answer.status in REAL_ANSWERS for answer in both)
        some = any(answer.values(answer.rtype) for answer in both)
        state = "complete" if some else NOT_APPLICABLE
        detail = "The addresses of the name were read." if some else "The name has no address."
        self.verdicts.judge(
            "DNS.PRIVATE",
            self.name,
            state if known else INCONCLUSIVE,
            detail if known else "Not every question got an answer.",
        )

    def internal(self, address: str, answer: Answer, owner: str = "") -> None:
        self.verdicts.issue(
            "DNS.PRIVATE",
            self.name,
            "A public record shows an internal address",
            f"{address} for {owner}" if owner else address,
            "no internal address in public DNS",
            [answer],
            condition=f"{owner} {address}".strip(),
        )

    def targets(self, answers: dict[tuple[str, str], Answer]) -> None:
        found = {
            host(record.value.split()[-1]): answer
            for answer in answers.values()
            for record in answer.records
            if record.rtype in ("MX", "SRV") and record.value.split()[-1] != "."
        }
        dead, silent, proofs = [], [], []
        for name in sorted(found):
            pair = [self.source.ask(name, rtype) for rtype in ("A", "AAAA")]
            for answer in pair if name.endswith(f".{self.name}") else ():
                for value in filter(is_internal, answer.values(answer.rtype)):
                    self.internal(value, answer, name)
            if any(answer.status not in REAL_ANSWERS for answer in pair):
                silent.append(name)
            elif not any(answer.values(answer.rtype) for answer in pair):
                dead.append(f"{name} {'does not exist' if pair[0].status == 'NXDOMAIN' else 'has no address'}")
                proofs += [found[name], pair[0]]
        if dead:
            self.verdicts.issue(
                "DNS.TARGETS",
                self.name,
                "Mail or service records name a host that does not exist",
                "; ".join(dead),
                "existing hosts only",
                proofs,
            )
        known = not silent and all(
            answer.status in REAL_ANSWERS for (_, rtype), answer in answers.items() if rtype in ("MX", "SRV")
        )
        self.verdicts.judge(
            "DNS.TARGETS",
            self.name,
            "complete" if known else PARTIAL,
            f"{len(found)} hosts are named in mail and service records."
            + (f" No answer: {', '.join(silent)}." if silent else ""),
        )

    def authorities(self, answer: Answer) -> None:
        if answer.status not in REAL_ANSWERS:
            self.verdicts.judge("DNS.CAA", self.name, INCONCLUSIVE, no_answer(answer), [answer])
            return
        values, where, top = answer.values("CAA"), self.name, main_domain(self.name)
        while not values and where != top:  # without a record of its own, the one of the zone above counts
            where = where.partition(".")[2]
            above = self.source.ask(where, "CAA")
            if above.status not in REAL_ANSWERS:
                self.verdicts.judge("DNS.CAA", self.name, INCONCLUSIVE, f"{where}: {no_answer(above)}", [above])
                return
            values = above.values("CAA")
        if not values:
            self.verdicts.issue(
                "DNS.CAA",
                self.name,
                "Any authority may issue certificates for the domain",
                "no CAA record",
                "CAA records that name the authorities of the client",
                [answer],
            )
        text = (
            f"{'; '.join(values)}{f' at {where}' if where != self.name else ''}"
            if values
            else "There is no CAA record."
        )
        self.verdicts.judge("DNS.CAA", self.name, "complete", text, [answer])

    def walk(self, keys: Answer) -> None:
        if keys.status not in REAL_ANSWERS:
            self.verdicts.judge("DNS.WALK", self.name, INCONCLUSIVE, no_answer(keys), [keys])
            return
        if not keys.values("DNSKEY"):
            self.verdicts.judge(
                "DNS.WALK", self.name, "complete", "The domain is not signed, so it has no such list.", [keys]
            )
            return
        answer = self.source.ask(label(self.name), "A", whole=True)
        kinds = {record.rtype for record in answer.records}
        if "NSEC" in kinds:
            self.verdicts.issue(
                "DNS.WALK",
                self.name,
                "Everybody can read all names of the domain one by one",
                "the domain uses NSEC",
                "NSEC3",
                [answer],
            )
        self.verdicts.judge(
            "DNS.WALK",
            self.name,
            "complete" if kinds & {"NSEC", "NSEC3"} else INCONCLUSIVE,
            "A name that nobody has was looked up.",
            [answer],
        )

    def servers(self) -> None:
        found = NameServers(self.source, self.verdicts.scope, self.name)
        allowed = found.allowed
        left_out = [f"{name} {why}" for name in found.names if (why := found.why_not(name))]
        rest = f" Not asked: {', '.join(left_out)}." if left_out else ""
        unclear, serials, no_serial, proofs = [], {}, [], []
        for name, address in allowed:
            other = self.source.ask(OTHER_DOMAIN, "A", server=address)
            if other.status == "NO-ANSWER":
                unclear.append(name)
            elif "ra" in other.flags and other.status != "REFUSED":
                self.verdicts.issue(
                    "DNS.RECURSION",
                    self.name,
                    "A name server answers for other domains",
                    f"{name} answered a question about {OTHER_DOMAIN}",
                    "refused",
                    [other],
                    condition=name,
                )
            zone = self.source.ask(self.name, "SOA", server=address, recurse=False)
            serial = next((value.split()[2] for value in zone.values("SOA") if len(value.split()) > 2), "")
            if serial:
                serials[name] = serial
                proofs.append(zone)
            else:
                no_serial.append(f"{name} ({zone.status})")
        known = bool(allowed) and not left_out
        self.verdicts.judge(
            "DNS.RECURSION",
            self.name,
            "complete" if known and not unclear else PARTIAL if len(unclear) < len(allowed) else INCONCLUSIVE,
            f"{len(allowed)} addresses of name servers were asked."
            + (f" No answer: {', '.join(unclear)}." if unclear else "")
            + rest,
        )
        if len(set(serials.values())) > 1:
            newest = max(serials.values(), key=lambda serial: (len(serial), serial))
            old = ", ".join(f"{name} has {serial}" for name, serial in serials.items() if serial != newest)
            self.verdicts.issue(
                "DNS.SYNC",
                self.name,
                "The name servers have different versions of the zone",
                f"{old} instead of {newest}",
                "the same version everywhere",
                proofs,
            )
        self.verdicts.judge(
            "DNS.SYNC",
            self.name,
            "complete" if known and serials and not no_serial else PARTIAL if serials else INCONCLUSIVE,
            f"{len(serials)} name servers told their version."
            + (f" No version: {', '.join(no_serial)}." if no_serial else "")
            + rest,
        )
