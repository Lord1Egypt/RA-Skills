"""The yes to a list of targets if nobody is at a terminal, for example when an AI runs kudo.

kudo shows the list, saves it and gives out a code. The code stands for exactly this list, with the addresses that the
user has seen, the options and the network. It works once, for an hour, and only until another list is shown. kudo
cannot see who says yes, so the program that runs it has to ask the user.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
from collections.abc import Callable
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from kudo.approval import Approval, check_network
from kudo.command import kudo
from kudo.folders import Engagement, write_private
from kudo.intake import NO_DATE, InputError, Intake, UnconfirmedError, keep, operator, pick_revision, show
from kudo.run import Run, Settings
from kudo.runner import Stop
from kudo.saved import check, open_run
from kudo.targets import Scope, shown

LASTS = timedelta(hours=1)  # names can have other addresses later
AGAIN = "Show the list again with the first command."
COPY = "shown.txt"  # a program can cut off a long output, and the user must see every target


def now() -> datetime:
    return datetime.now(UTC)


def zone() -> timezone:
    """The time zone of the user. The start command passes it on, such as +0700, because a container has its own."""
    match = re.fullmatch(r"([+-])(\d\d)(\d\d)", os.environ.get("KUDO_ZONE", ""))
    if not match or int(match[2]) > 14 or int(match[3]) > 59:
        return UTC
    return timezone((-1 if match[1] == "-" else 1) * timedelta(hours=int(match[2]), minutes=int(match[3])))


def code_of(content: bytes) -> str:
    """128 bits, so that nobody who can write into the job finds another list with the same code in time."""
    return f"C-{hashlib.sha256(content).hexdigest()[:32]}"


def waiting(engagement: Engagement) -> Path:
    """A restricted folder, because the list can come with a zone or a certificate of the client."""
    return engagement.inside("scope", "restricted")


def forget(engagement: Engagement) -> None:
    place = waiting(engagement)
    for path in place.glob("C-*.json") if place.is_dir() else ():
        path.unlink()
    (engagement.inside("scope") / COPY).unlink(missing_ok=True)


# --- showing


def propose(
    asked: UnconfirmedError, settings: Settings, command: str, folder: str, lines: list[str], say: Callable[[str], None]
) -> None:
    """Saves the list that was shown, and says how to go on. lines: what the user has seen of it so far."""
    intake = asked.intake
    say = both(lines, say)
    if not intake.scope.doubts and all(row.outcome == "assigned" and not row.reason for row in intake.scope.rows):
        say("Nothing is left out or in doubt.")  # a reason can also be about one address of a name
    options(settings, say)
    say(f"Engagement {intake.engagement.name}, valid until {intake.approval.valid_until}.")
    say(f"The results may go to the AI service: {'yes' if intake.approval.ai_review_allowed else 'no'}.")
    delete_after = intake.approval.delete_after
    say(f"The data is to be deleted after {delete_after}." if delete_after else NO_DATE)
    data = {
        "wanted": asked.wanted,
        "approval": asdict(intake.approval),
        "scope": intake.scope.to_dict(),
        "settings": asdict(settings),
        "files": {
            name: base64.b64encode(content.encode() if isinstance(content, str) else content).decode()
            for name, content in asked.files.items()
        },
    }
    offer(intake.engagement, data, command, folder, lines, say)


def propose_run(name: str, folder: str, lines: list[str], say: Callable[[str], None]) -> None:
    """The same for a run that goes on. Its folder can come from somebody else, so the user has to see the targets."""
    say = both(lines, say)
    run = run_to_go_on(name, folder, say)
    describe_run(run, say)
    offer(run.engagement, {"run": name, "state": state_of(run)}, "scan", folder, lines, say)


def describe_run(run: Run, say: Callable[[str], None]) -> None:
    say(f"The run {run.engagement.name}/{run.run_id} goes on with its own targets and options.")
    show(run.scope, say)
    options(run.settings, say)
    approval = run.approval
    by = shown(approval.confirmed_by)
    say(f"Approved by {by} until {shown(approval.valid_until)}. Scope revision {shown(approval.scope_revision)}.")


def options(settings: Settings, say: Callable[[str], None]) -> None:
    if chosen := settings.describe():
        say(f"Options: {'; '.join(chosen)}.")


def both(lines: list[str], say: Callable[[str], None]) -> Callable[[str], None]:
    def tell(text: str) -> None:
        lines.append(text)
        say(text)

    return tell


def offer(
    engagement: Engagement, data: dict, command: str, folder: str, lines: list[str], say: Callable[[str], None]
) -> None:
    """Gives out the code. An earlier list of this engagement is forgotten."""
    started = now()
    content = json.dumps({"created": started.isoformat(), "command": command, **data}, indent=1, ensure_ascii=False)
    code, copy = code_of(content.encode()), engagement.inside("scope") / COPY
    forget(engagement)
    write_private(waiting(engagement) / f"{code}.json", content.encode())
    write_private(copy, "\n".join(lines) + "\n")
    say(f"This list is also in {copy}.")
    say("")
    say("Nothing is scanned yet, because nobody is at a terminal. Show the user this complete list, with everything")
    say("that is left out or in doubt. The owner must have authorised the scan in writing. After a clear yes of the")
    say(f"user, and within one hour, until {(started + LASTS).astimezone(zone()):%H:%M (%Z)}:")
    say(f"  {kudo(command, '--confirm', f'{engagement.name}/{code}', folder=folder)}")


# --- after the yes


def confirmed(text: str, command: str, folder: str) -> tuple[Engagement, dict]:
    """What a code stands for. It is still valid until somebody accepts it."""
    name, _, code = text.partition("/")
    if not re.fullmatch(r"C-[0-9a-f]{32}", code):
        raise InputError("Give the code after --confirm as kudo has shown it: LAB-01/C- and 32 digits and letters.")
    engagement = Engagement(Path(folder), name)
    path = waiting(engagement) / f"{code}.json"
    if not path.is_file():
        raise InputError(f"The code {code} is not valid any more, or never was. {AGAIN}")
    content = path.read_bytes()
    if code_of(content) != code:
        raise InputError(f"The list behind {code} was changed after it was shown. {AGAIN}")
    data = json.loads(content)
    if not timedelta(0) <= now() - datetime.fromisoformat(data["created"]) <= LASTS:
        raise InputError(f"The code {code} is older than an hour. {AGAIN}")
    if data["command"] != command:
        raise InputError(f"The user has said yes to kudo {data['command']}, not to kudo {command}. {AGAIN}")
    return engagement, {**data, "code": code}


def accept(engagement: Engagement, data: dict, say: Callable[[str], None]) -> tuple[Intake, Settings]:
    """The list, now approved. No name is looked up again: what the user has seen is what counts."""
    scope, settings = Scope.from_dict(data["scope"]), Settings(**data["settings"])
    check_network(settings.network)
    approval = replace(
        Approval(**data["approval"]),
        scope_revision=pick_revision(engagement, data["wanted"], scope),
        confirmed_by=f"{operator()}, with the code {data['code']}",
        confirmed_at=now().strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    check(approval, scope, engagement, now().date())
    intake = Intake(scope, engagement, approval)
    forget(engagement)
    keep(intake, {name: base64.b64decode(text) for name, text in data["files"].items()}, say)
    return intake, settings


def accept_run(engagement: Engagement, data: dict, folder: str) -> str:
    """The name of the run, if it is still the one that the user has seen."""
    run = run_to_go_on(data["run"], folder, lambda _: None)
    if state_of(run) != data["state"]:
        raise InputError(f"The run was changed after it was shown. {AGAIN}")
    forget(engagement)
    return data["run"]


def run_to_go_on(name: str, folder: str, say: Callable[[str], None]) -> Run:
    """Only read, so that nothing is written before the yes. But everything must be as it is needed for a scan."""
    run, _ = open_run(name, folder, Stop(), say, None)
    check(run.approval, run.scope, run.engagement, now().date())
    check_network(run.settings.network)
    return run


def state_of(run: Run) -> str:
    """Changes with every target, exclusion, option and word of the approval."""
    parts = [run.approval.to_json(), json.dumps(run.scope.to_dict()), json.dumps(asdict(run.settings))]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()
