"""How the user has started kudo, for messages that name the next command, and for the rules that depend on it."""

from __future__ import annotations

import os
import shlex

FOLDER = "engagements"  # where all jobs are, if the user names no other folder


def kudo(*words: str, folder: str = FOLDER) -> str:
    """The start command passes its own path on: in a skill it is in another folder, and an AI repeats what it reads."""
    where = [] if folder == FOLDER else ["--folder", folder]
    return " ".join([os.environ.get("KUDO_COMMAND") or "./kudo", *map(shlex.quote, [*words, *where])])


def network() -> str:
    """The Docker network that the user has chosen. Empty: the ordinary one."""
    return os.environ.get("KUDO_NETWORK", "")


def agent(name: str) -> str:
    """The name under which the program that has started kudo knows an agent."""
    return os.environ.get("KUDO_AGENTS", "") + name


def is_from_ai() -> bool:
    """The start command looks for the variables that AI programs set."""
    return bool(os.environ.get("KUDO_AI"))
