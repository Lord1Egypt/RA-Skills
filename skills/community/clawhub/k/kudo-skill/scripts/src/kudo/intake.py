"""Everything that happens before the first scan: read the targets, show them, ask, and save the approval."""

from __future__ import annotations

import getpass
import os
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from kudo.approval import Approval, fingerprint
from kudo.folders import Engagement, write_private
from kudo.lookup import Answer, Providers, Resolver
from kudo.targets import ListError, Row, Scope, Submission, decode, read_file, read_lines, read_typed, shown

VIEWPOINTS = ("external", "internal")
DAYS = 7  # how long an approval lasts without --until


class InputError(ValueError):
    """The engineer has to change something. Nothing was scanned."""


@dataclass
class Options:
    """What the engineer gave on the command line. None: kudo asks."""

    targets: str | None = None
    file: str | None = None
    exclude: str = ""
    exclude_file: str | None = None
    engagement: str | None = None
    viewpoint: str | None = None
    until: str | None = None
    ai_review: str | None = None
    delete_after: str | None = None
    approval: str | None = None
    names_checked: bool = False  # somebody has checked the addresses of the names, although this network redirects DNS
    folder: str = "engagements"


@dataclass
class Intake:
    scope: Scope
    engagement: Engagement
    approval: Approval


class UnconfirmedError(Exception):
    """The list is shown, but nobody is at a terminal to say yes. It holds what a yes would save."""

    def __init__(self, intake: Intake, wanted: str, files: dict[str, str | bytes]):
        super().__init__("The list is not confirmed.")
        self.intake, self.wanted, self.files = intake, wanted, files  # wanted: the revision that the file asks for


class Recorder:
    """Passes the DNS questions on and keeps every answer, so that it can be checked later."""

    def __init__(self, dns: Resolver):
        self.dns = dns
        self.answers: list[Answer] = []

    def ask(
        self, name: str, rtype: str, server: str | None = None, recurse: bool = True, whole: bool = False
    ) -> Answer:
        answer = self.dns.ask(name, rtype, server, recurse, whole)
        self.answers.append(answer)
        return answer

    def text(self) -> str:
        answers = sorted(self.answers, key=lambda a: (a.name, a.rtype))
        return "\n".join(f"### {a.name} {a.rtype} {a.status} {a.time}\n{a.raw.strip()}\n" for a in answers)


LARGEST_FILE = 50_000_000  # bytes
NO_DATE = (
    "There is no date for deleting the data. If the client has agreed one, stop here and give it with --delete-after."
)


def read_path(name: str) -> bytes:
    try:
        if Path(name).stat().st_size > LARGEST_FILE:
            raise InputError(f"{shown(name)} is too large. kudo reads files of up to {LARGEST_FILE // 1_000_000} MB.")
        return Path(name).read_bytes()
    except OSError as error:
        raise InputError(f"kudo cannot read {shown(name)}: {error.strerror}.") from None


def read_targets(options: Options, ask: Callable[[str], str]) -> tuple[Submission, str, bytes]:
    """The targets, and the name and content under which they are kept as submitted."""
    if options.targets and options.file:
        raise InputError("Give the targets with -t or with -f, not with both.")
    if options.file:
        content = read_path(options.file)
        submission = read_file(content)
        return submission, "targets.csv" if submission.engagement or submission.revision else "targets.txt", content
    typed = options.targets or ask("Targets, separated by commas: ")
    refuse_files(typed, "-f")
    return Submission(read_typed(typed)), "targets.txt", typed.encode()


def read_exclusions(options: Options) -> tuple[Submission, bytes]:
    """What is left out, as typed and from a file with one entry per line."""
    refuse_files(options.exclude, "--exclude-file")
    typed, content = Submission(read_typed(options.exclude, rule="exclude")), options.exclude.encode()
    if options.exclude_file is None:
        return typed, content
    in_file = read_path(options.exclude_file)
    more = read_lines(decode(in_file), rule="exclude")
    if not more.rows:
        raise ListError(f"The file {shown(options.exclude_file)} contains no exclusion.")
    return Submission(typed.rows + more.rows, mentions=more.mentions), content + b"\n" + in_file if content else in_file


def refuse_files(typed: str, option: str) -> None:
    """targets.txt is also a valid host name, so a file in the wrong option would be lost without a message. The start
    command passes the names of the files on, because the container cannot see them."""
    names = os.environ.get("KUDO_FILES", "").split("\n")
    for part in typed.split(","):
        if part.strip() and (part.strip() in names or Path(part.strip()).is_file()):
            raise InputError(f"{shown(part.strip())} is a file. Give files with {option}.")


def date_of(option: str, text: str, today: date) -> date:
    try:
        day = date.fromisoformat(text)
    except ValueError:
        raise InputError(f"{option} needs a date such as 2026-12-31.") from None
    if day < today:
        raise InputError(f"The date after {option} is in the past.")
    return day


def ask_viewpoint(given: str | None, ask: Callable[[str], str]) -> str:
    question = "Where does this scan run from, external or internal (inside the client's network)? "
    viewpoint = (given or ask(question)).strip().lower()
    if viewpoint not in VIEWPOINTS:
        raise InputError("The viewpoint is external or internal.")
    return viewpoint


def ask_yes(given: str | None, question: str, ask: Callable[[str], str]) -> bool:
    return (given or ask(question + " yes or no: ")).strip().lower() in ("yes", "y")


def what_is_missing(options: Options, engagement: str) -> list[str]:
    """Everything that kudo would ask a person. engagement: the one that the file names."""
    given = {
        "-t TARGETS or -f FILE": bool(options.targets or options.file),
        "--engagement NAME": bool(options.engagement or engagement),
        "--viewpoint external or internal": (options.viewpoint or "").strip().lower() in VIEWPOINTS,
        "--ai-review yes or no": (options.ai_review or "").strip().lower() in ("yes", "y", "no", "n"),
    }
    return [option for option, is_given in given.items() if not is_given]


def pick_revision(engagement: Engagement, wanted: str, scope: Scope) -> str:
    """The same list keeps its revision, and a changed list gets the next one."""
    known = {}
    for revision in engagement.revisions():
        path = engagement.scope(revision) / "approval.json"
        if path.is_file():
            known[revision] = Approval.from_json(path.read_text(encoding="utf-8")).scope_sha256
    same = [revision for revision, value in known.items() if value == fingerprint(scope)]
    if wanted:
        if wanted in known and wanted not in same:
            raise InputError(f"Scope revision {shown(wanted, 20)} exists with other targets. Raise it in the CSV.")
        return wanted
    return same[-1] if same else str(max((int(name) for name in known if name.isdigit()), default=0) + 1)


def plural(number: int, word: str) -> str:
    return f"{number:,} {word}{'' if number == 1 else 'es' if word.endswith('s') else 's'}"


def estimate(addresses: int) -> str:
    """From the times in the tests: all TCP ports twice, UDP, pauses, and up to one website per address."""
    low, high = 5 + addresses * 1.1, 8 + addresses * 6
    return f"{low:.0f} to {high:.0f} minutes" if high < 120 else f"{low / 60:.0f} to {high / 60:.0f} hours"


def describe(scope: Scope) -> list[str]:
    """The list as the engineer sees it before the confirmation."""
    lines = []
    for row in scope.rows:
        if row.outcome == "assigned":
            size = sum(part.num_addresses for part in scope.parts_of(row))
            where = plural(size, "address") if row.kind == "range" else ", ".join(row.addresses) if row.is_name else ""
            notes = "; ".join(filter(None, [where, row.provider and f"belongs to {row.provider}", row.reason]))
            name, kind = shown(row.target_id, 20), shown(row.kind, 20)
            lines.append(f"  {name:<6} {shown(row.value):<34} {kind:<9} {shown(notes, len(notes))}".rstrip())
    for title, outcomes in (
        ("Left out on purpose:", ("exclusion",)),
        ("Not scanned:", ("excluded", "held", "invalid", "other-viewpoint", "duplicate")),
    ):
        rows = [row for row in scope.rows if row.outcome in outcomes]
        lines += [title] if rows else []
        for row in rows:
            where = f" ({', '.join(row.addresses)})" if row.is_name and row.addresses else ""
            reason = f"{row.outcome}: {row.reason}" if row.outcome != "exclusion" else row.reason
            text = f"  line {row.line:<4} {shown(row.text)}{where}  {reason}"
            lines.append(shown(text, len(text)).rstrip())
    total = sum(network.num_addresses for network in scope.networks())
    count = Counter(row.outcome for row in scope.rows)["assigned"]
    lines.append(f"{plural(count, 'target')}, {plural(total, 'address')} to scan. Expect {estimate(total)}.")
    return lines


def prepare(
    options: Options,
    ask: Callable[[str], str],
    say: Callable[[str], None],
    dns: Resolver,
    providers: Providers,
    person: bool = True,
) -> Intake:
    """Returns only if the engineer, or a saved approval, has confirmed exactly these targets. person: whether somebody
    is at a terminal. If not, everything is shown, and nothing counts as confirmed."""
    today = datetime.now(UTC).date()
    until = date_of("--until", options.until, today) if options.until else today + timedelta(days=DAYS)
    delete_after = date_of("--delete-after", options.delete_after, today).isoformat() if options.delete_after else ""
    saved = Approval.from_json(read_path(options.approval).decode("utf-8", "replace")) if options.approval else None
    alone = not person and not saved
    has_targets = options.targets or options.file or not alone
    submission, name, content = read_targets(options, ask) if has_targets else (Submission([]), "", b"")
    if alone and (missing := what_is_missing(options, submission.engagement)):
        raise InputError(f"Nobody is at a terminal, so give these options too: {', '.join(missing)}.")
    exclusions, excluded = read_exclusions(options)
    given = {text for text in (options.engagement, submission.engagement) if text}
    if len(given) > 1:
        raise InputError(
            f"The file is for the engagement {shown(submission.engagement)}, not for {shown(options.engagement or '')}."
        )
    engagement = Engagement(Path(options.folder), given.pop() if given else ask("Name of the engagement: ").strip())
    viewpoint = saved.viewpoint if saved else ask_viewpoint(options.viewpoint, ask)

    recorder = Recorder(dns)

    def build(names_confirmed: bool) -> Scope:
        return Scope.build(
            copies(submission.rows + exclusions.rows),
            viewpoint,
            recorder,
            providers,
            names_confirmed,
            submission.mentions + exclusions.mentions,
            saved,
        )

    if not len(providers):
        say("The list of CDN and cloud providers is missing. Addresses of other companies are not marked.")
    scope = build(False)
    if saved:
        saved.check(scope, engagement.name, today)
        saved.check_network()
    show(scope, say)
    if scope.dns_state == "redirected" and not saved:
        say("This network answers DNS questions itself. An old name could lead to a stranger's address.")
        if options.names_checked or (
            not alone and ask_yes(None, "Are the addresses behind the names above right?", ask)
        ):
            scope = build(True)
            show(scope, say)
        elif alone:
            say("So the names are not scanned. If the user has checked their addresses, add --names-checked.")
    if scope.blockers:
        raise InputError(" ".join(scope.blockers))
    for doubt in scope.doubts:
        if saved and doubt in saved.accepted:
            continue
        say(f"In doubt: {doubt}" if alone else doubt)
        if saved or (not alone and not ask_yes(None, "Is this right as it is?", ask)):
            raise InputError("Correct the list or the exclusions first. Nothing was scanned.")
    revision = pick_revision(engagement, submission.revision, scope)
    if saved:
        say(f"Approved by {shown(saved.confirmed_by)} until {saved.valid_until}. Scope revision {revision}.")
        return Intake(scope, engagement, saved)

    ai_review = ask_yes(options.ai_review, "May the client's data go to the AI service for the review?", ask)
    approval = Approval.give(scope, engagement.name, revision, operator(), until, ai_review, delete_after)
    intake = Intake(scope, engagement, approval)
    files = {
        name: content,
        "exclusions.txt": excluded,
        "register.csv": scope.register_csv(),
        "dns-answers.txt": recorder.text(),
    }
    if alone:
        raise UnconfirmedError(intake, submission.revision, files)
    if not delete_after:
        say(NO_DATE)
    say("Scan these targets only if the owner has authorised it in writing.")
    answer = ask(f"Type {engagement.name} to confirm: ")
    if answer.strip() != engagement.name:
        raise InputError("The list was not confirmed. Nothing was saved or scanned.")
    keep(intake, files, say)
    return intake


def keep(intake: Intake, files: dict[str, str | bytes], say: Callable[[str], None]) -> None:
    """Saves a confirmed list with its approval."""
    approval = intake.approval
    folder = intake.engagement.scope(approval.scope_revision)
    save(folder, {**files, "approval.json": approval.to_json()})
    say(
        f"Saved as scope revision {approval.scope_revision} of {approval.engagement}, valid until"
        f" {approval.valid_until}."
    )


def copies(rows: list[Row]) -> list[Row]:
    """Fresh rows, because deciding changes them."""
    return [Row(**{**vars(row), "addresses": [], "unscanned": []}) for row in rows]


def operator() -> str:
    """The user who started kudo. In a container the start command passes the name on."""
    try:
        return os.environ.get("KUDO_OPERATOR") or getpass.getuser()
    except (KeyError, OSError):
        return f"user number {os.getuid()}"


def show(scope: Scope, say: Callable[[str], None]) -> None:
    say(f"Targets, seen from {shown(scope.viewpoint)}:")
    for line in describe(scope):
        say(line)


def save(folder: Path, files: dict[str, str | bytes]) -> None:
    for name, content in files.items():
        write_private(folder / name, content)
