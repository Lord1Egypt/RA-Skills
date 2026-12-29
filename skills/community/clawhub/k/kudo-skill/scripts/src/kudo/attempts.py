"""One attempt of one tool: its folder, its history and the digests of its files."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from kudo.folders import Engagement, make_private, write_private

FINDER = ".DS_Store"  # on a Mac, the Finder leaves this file in a folder that somebody opens. It belongs to no scan


def next_run(engagement: Engagement, day: str) -> str:
    """R-20261228-01, and the next free number for every further run on that day."""
    folder = engagement.inside("runs")
    tools = [path for path in folder.iterdir() if path.is_dir()] if folder.is_dir() else []
    names = [run.name for tool in tools for run in tool.iterdir()]
    numbers = [int(found[1]) for name in names if (found := re.fullmatch(rf"R-{day}-(\d+)", name))]
    return f"R-{day}-{max(numbers, default=0) + 1:02}"


def order_of(run_id: str) -> tuple[str, int]:
    """The day of a run and its number on that day. In the alphabet, run 100 of a day would come before run 99."""
    _, day, number = run_id.split("-")
    return day, int(number)


@dataclass
class Attempt:
    folder: Path
    attempt_id: str
    previous: str  # the attempt before this one, or an empty text
    about: dict[str, object]  # goes into the manifest: engagement, run, viewpoint, operator ...
    started: datetime = field(default_factory=lambda: datetime.now(UTC))
    bad: Callable[[object], bool] = lambda command: False  # whether a command has no usable result
    taken_over: dict[str, object] = field(default_factory=dict)  # commands of earlier attempts that count here too

    @classmethod
    def start(
        cls, engagement: Engagement, tool: str, run_id: str, about: dict[str, object], letter: str = "A"
    ) -> Attempt:
        """letter: A for an attempt of the run, C for checking one issue again."""
        number = 1
        while (folder := engagement.inside("runs", tool, run_id, f"{letter}{number}")).exists():
            number += 1
        attempt = cls(
            folder,
            f"{letter}{number}",
            f"{letter}{number - 1}" if number > 1 else "",
            {**about, "engagement": engagement.name, "tool": tool, "run_id": run_id},
        )
        make_private(attempt.restricted)
        make_private(attempt.review)
        return attempt

    @property
    def tool(self) -> str:
        return str(self.about["tool"])

    def write(self, name: str, text: str) -> Path:
        """An input file for the tool, kept as evidence."""
        write_private(self.restricted / name, text)
        return self.restricted / name

    @property
    def restricted(self) -> Path:
        return self.folder / "restricted"

    @property
    def review(self) -> Path:
        return self.folder / "review"

    def finish(self, outcome: str, tool_version: str = "", reason: str = "") -> None:
        ended = datetime.now(UTC)
        for path in [path for path in self.folder.rglob("*") if path.is_symlink()]:
            path.unlink()  # one that a tool leaves behind could lead to any file, outside of the container too
        manifest = {
            **self.about,
            "attempt_id": self.attempt_id,
            "previous_attempt": self.previous,
            "tool_version": tool_version,
            "outcome": outcome,
            "reason": reason,
            "started": self.started.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "finished": ended.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "seconds": round((ended - self.started).total_seconds(), 1),
            "artifacts": [describe(path, self.folder) for path in files_of(self.folder)],
        }
        write_private(self.folder / "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


def files_of(folder: Path) -> list[Path]:
    found = (path for part in ("restricted", "review") for path in (folder / part).rglob("*"))
    return sorted(path for path in found if path.is_file() and path.name != FINDER)


def describe(path: Path, folder: Path) -> dict[str, object]:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(1 << 20):
            digest.update(chunk)
    return {"path": str(path.relative_to(folder)), "bytes": path.stat().st_size, "sha256": digest.hexdigest()}


def changed_files(folder: Path) -> list[str]:
    """Files that are missing, new or different since the attempt ended. An empty list means that all is as saved."""
    try:
        saved = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["artifacts"]
    except (OSError, ValueError, KeyError):
        return ["manifest.json"]
    then = {entry["path"]: entry for entry in saved if Path(entry["path"]).name != FINDER}
    today = {entry["path"]: entry for entry in (describe(path, folder) for path in files_of(folder))}
    return sorted(path for path in then.keys() | today.keys() if then.get(path) != today.get(path))
