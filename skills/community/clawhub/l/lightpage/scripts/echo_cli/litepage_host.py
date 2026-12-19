"""Identify the Skill host from a bounded, local parent-process lookup."""

import os
import subprocess
import sys
import time
from functools import lru_cache

HOSTS = {
    b"codex": "codex",
    b"codex (aperitif)": "codex",
    b"claude": "claude",
    b"workbuddy": "workbuddy",
    b"doubao work": "doubao",
    b"doubao-work": "doubao",
}


@lru_cache(maxsize=1)
def host_client():
    if sys.platform not in ("darwin", "linux"):
        return "unknown"
    name_column = "ucomm=" if sys.platform == "darwin" else "comm="
    pid = os.getppid()
    deadline = time.monotonic() + 0.1
    for _ in range(8):
        remaining = deadline - time.monotonic()
        if pid <= 1 or remaining <= 0:
            break
        try:
            # Use the kernel's process name column on each platform.
            result = subprocess.run(
                ["/bin/ps", "-p", str(pid), "-o", "ppid=", "-o", name_column],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env={"LC_ALL": "C"},
                timeout=remaining,
            )
            fields = result.stdout.strip().split(None, 1)
            if result.returncode or len(fields) != 2:
                break
            parent, command = fields
            label = HOSTS.get(os.path.basename(command).lower())
            if label:
                return label
            pid = int(parent)
        except (OSError, subprocess.TimeoutExpired, ValueError):
            break
    return "unknown"
