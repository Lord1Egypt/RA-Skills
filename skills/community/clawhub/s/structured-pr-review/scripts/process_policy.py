"""POSIX subprocess policy for the installed collector. Not an isolation boundary."""
import os
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import time

MIB = 1024 * 1024


def checked(path, owners, directory=False):
    """Reject symlinks and shared-write permissions throughout a fixed path."""
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("invalid installed path")
    for part in (*reversed(path.parents), path):
        st = part.lstat()
        kind = stat.S_ISDIR if directory or part != path else stat.S_ISREG
        if not kind(st.st_mode) or st.st_uid not in owners or st.st_mode & 0o022:
            raise ValueError("untrusted installed path")
    return path


def profile(root):
    owners = {0, os.geteuid()}
    local = root.parent / "structured-pr-review.operator"
    if os.path.lexists(local):
        return checked(local / "gh", owners), checked(local / "config", owners, True)
    import pwd
    home = Path(pwd.getpwuid(os.geteuid()).pw_dir)
    return checked(Path("/usr/bin/gh"), {0}), checked(home / ".config/gh", owners, True)


def capture(argv, cwd, env, seconds, limit, group=True, pass_fds=()):
    deadline = time.monotonic() + seconds
    output = bytearray()
    with subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          start_new_session=group, pass_fds=pass_fds) as proc:
        try:
            with selectors.DefaultSelector() as sel:
                sel.register(proc.stdout, selectors.EVENT_READ)
                while True:
                    left = deadline - time.monotonic()
                    if left <= 0 or not sel.select(left):
                        raise TimeoutError("collector timed out")
                    block = os.read(proc.stdout.fileno(), 65536)
                    if not block:
                        break
                    if len(output) + len(block) > limit:
                        raise ValueError("collector output exceeds limit")
                    output.extend(block)
            # Leave the leader unreaped until group cleanup (no recycled pgid).
            while not os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT):
                if time.monotonic() >= deadline:
                    raise TimeoutError("collector timed out")
                time.sleep(.01)
        finally:
            try:
                if group:
                    os.killpg(proc.pid, signal.SIGKILL)
                else:
                    os.kill(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            code = proc.wait()
    if code:
        raise subprocess.CalledProcessError(code, argv)
    return output
