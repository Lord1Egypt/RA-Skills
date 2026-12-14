"""Forward arguments to an explicitly configured audio workstation over SSH."""

import os
import shlex
import sys


def command(host, workdir, executable, args):
    if not host or host.startswith("-") or any(c.isspace() for c in host):
        raise ValueError("MUSIC_REMOTE must name one SSH host")
    if not executable.startswith("/") or not workdir.startswith("/"):
        raise ValueError("Use absolute paths for MUSIC_REMOTE_BIN and MUSIC_REMOTE_DIR")
    remote = (
        "cd "
        + shlex.quote(workdir)
        + " && unset MUSIC_REMOTE && exec "
        + shlex.join([executable, *args])
    )
    return [
        "ssh",
        "-nT",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=8",
        host,
        remote,
    ]


if __name__ == "__main__":
    try:
        cmd = command(
            os.environ["MUSIC_REMOTE"],
            os.getenv("MUSIC_REMOTE_DIR", ""),
            os.getenv("MUSIC_REMOTE_BIN", ""),
            sys.argv[1:],
        )
    except ValueError as exc:
        sys.exit(str(exc))
    os.execvp(cmd[0], cmd)
