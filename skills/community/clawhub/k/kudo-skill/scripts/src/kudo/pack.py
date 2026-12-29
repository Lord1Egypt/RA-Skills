"""A finished scan in one file, for a review in a place without Docker, such as Claude in the browser.

The original output of the tools is not in it, because it can hold passwords, and neither are the files of the client.
What the review needs of the closed folders is only the list of commands, and for a command that was stopped, how far
its output was complete. Then the answers of that review count here too.
"""

from __future__ import annotations

import json
import os
import tempfile
import zipfile
from collections.abc import Callable, Iterator
from dataclasses import asdict, replace
from pathlib import Path

from kudo.attempts import FINDER, files_of
from kudo.command import FOLDER
from kudo.evidence import COMPARED, ENDS, end_of
from kudo.intake import InputError
from kudo.run import COMMANDS, Run, commands_of, lines_of
from kudo.runner import Stop
from kudo.saved import only_one, open_run

MARKS = {".gitignore": b"*\n", ".ignore": b"restricted/\n"}  # as the start command writes them


def pack(name: str, folder: str, say: Callable[[str], None]) -> int:
    run, _ = open_run(name, folder, Stop(), say, None)
    if not run.approval.ai_review_allowed:
        raise InputError("The approval does not allow that the client's data goes to the AI service.")
    base = run.engagement.folder
    target = base / f"{run.engagement.name}-{run.run_id}.zip"
    with only_one(run.results):
        handle, temporary = tempfile.mkstemp(dir=base, prefix=".new-")  # private, and not there before it is complete
        try:
            with os.fdopen(handle, "wb") as file, zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as content:
                for path, text in contents(run, base):
                    content.writestr(f"{FOLDER}/{run.engagement.name}/{path.relative_to(base)}", text)
            Path(temporary).replace(target)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
    say(f"{target} has everything that a review needs. The original output of the tools is not in it.")
    return 0


def contents(run: Run, base: Path) -> Iterator[tuple[Path, bytes]]:
    approval = run.engagement.scope(run.approval.scope_revision) / "approval.json"
    yield approval, approval.read_bytes()
    for path in sorted(run.results.iterdir()):
        if path.is_file() and path.name not in (".lock", FINDER):
            yield path, path.read_bytes()
    settings = replace(run.settings, zone_files={}, company_ca="")
    yield run.results / "restricted" / "settings.json", json.dumps(asdict(settings), indent=1).encode()
    for attempt in sorted((base / "runs").glob(f"*/{run.run_id}/*/")):
        manifest, commands = attempt / "manifest.json", attempt / "restricted" / COMMANDS
        if manifest.is_file():
            yield manifest, manifest.read_bytes()
        if commands.is_file():
            yield commands, "".join(masked(line, run) for line in lines_of(commands)).encode()
        if ends := {
            name: (lines, last and run.redactor.mask(last)[:COMPARED]) for name, (lines, last) in ends_in(attempt)
        }:
            yield attempt / "restricted" / ENDS, json.dumps(ends, ensure_ascii=False).encode()
    for name in (".gitignore", ".ignore"):  # so that Git does not take the copy along, wherever it is unpacked
        yield base / name, MARKS[name]


def ends_in(attempt: Path) -> Iterator[tuple[str, tuple[int, str | None]]]:
    """If every command has ended by itself, everything is complete, and nobody asks."""
    ended = commands_of(attempt)
    if (attempt / "manifest.json").is_file() and all(command.outcome == "finished" for command in ended):
        return
    for path in files_of(attempt):
        if path.name != COMMANDS:
            yield str(path.relative_to(attempt)), end_of(path)


def masked(line: str, run: Run) -> str:
    """A command without the secrets that stand in it."""
    try:
        record = json.loads(line)
    except ValueError:  # cut off by a crash
        return ""
    return json.dumps({**record, "argv": run.redactor.mask_command(record["argv"])}, ensure_ascii=False) + "\n"
