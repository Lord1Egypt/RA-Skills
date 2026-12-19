#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Consume one currently actionable item from the ordered discovery snapshot."""

import fcntl
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from gitlab_queue import active_items
from gitlab_queue.next_item_context import enrich
from gitlab_queue.next_item_eligibility import build_check


SELECTOR_TIMEOUT_SECONDS = 120


class SelectorDeadlineExceeded(Exception):
    pass


def deadline_expired(_signum, _frame):
    raise SelectorDeadlineExceeded


def make_check():
    return build_check(active_items)


def xdg_state_home():
    configured = Path(os.environ.get("XDG_STATE_HOME", ""))
    return configured if configured.is_absolute() else Path.home() / ".local" / "state"


def save(path, items):
    # Replacing rather than truncating keeps the previous queue intact on error.
    fd, temp_path = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp:
            json.dump(items, tmp)
        os.replace(temp_path, path)
    finally:
        Path(temp_path).unlink(missing_ok=True)


def validate(items):
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ValueError("expected an array of work items")
    return items


def scan(items, check):
    deferred = []
    first_error = None
    for index, item in enumerate(items):
        try:
            eligible = check(item)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            deferred.append(item)
            if first_error is None:
                first_error = error
            continue
        if eligible:
            return (item, eligible), deferred + items[index + 1:], first_error
    return None, deferred, first_error


def next_item(state_home=None, discover=active_items.discover_items, make_check=make_check, prepare=None):
    directory = (state_home if state_home is not None else xdg_state_home()) / "gitlab-agent"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / "queue.json"
    # A separate, stable inode serializes discovery, checks and atomic replacement.
    with (directory / "queue.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            items = validate(json.loads(path.read_text(encoding="utf-8")))
        except FileNotFoundError:
            items = validate(discover())
            if not items:
                return None
            save(path, items)
        else:
            if not items:
                # The last handoff drained this pass. Report its boundary
                # before allowing a subsequent call to discover a fresh pass.
                path.unlink()
                return None

        check = make_check()
        selection, remaining, error = scan(items, check)
        if selection is None:
            if remaining != items:
                save(path, remaining)
            if error is not None:
                # An unreadable item is not an empty queue. Keep it for the next call.
                raise error
            # This call already reports the boundary for an all-skipped tail.
            path.unlink()
            return None

        # Do not consume the selected item before its context is ready.
        item, live = selection
        result = prepare(item, live) if prepare is not None else item
        save(path, remaining)
        return result


def book_queue_time(item, timeout):
    collection = "merge_requests" if item["kind"] == "merge_request" else "issues"
    endpoint = f"projects/{item['project_id']}/{collection}/{item['iid']}/add_spent_time"
    try:
        # The time entry is not idempotent: a timed-out request may have succeeded.
        if timeout <= 0:
            raise subprocess.TimeoutExpired("glab", timeout)
        subprocess.run(
            ["glab", "api", "-X", "POST", "-f", "duration=1m",
             "-f", "summary=Processed in queue", endpoint],
            check=True, timeout=timeout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        print(f"next-item: could not confirm queue time for {endpoint}", file=sys.stderr)


def main():
    deadline = time.monotonic() + SELECTOR_TIMEOUT_SECONDS
    previous = signal.signal(signal.SIGALRM, deadline_expired)
    try:
        signal.setitimer(signal.ITIMER_REAL, SELECTOR_TIMEOUT_SECONDS)
        item = next_item(prepare=enrich)
    except SelectorDeadlineExceeded:
        print(f"next-item: selector deadline exceeded ({SELECTOR_TIMEOUT_SECONDS}s); queue exhaustion unverified", file=sys.stderr)
        return 10
    except (
        OSError, RuntimeError, ValueError, KeyError, TypeError, subprocess.SubprocessError
    ) as error:
        # Discovery wraps failures for dashboard consumers; classify the root cause.
        cause = error.__cause__ or error.__context__ or error
        if isinstance(cause, subprocess.TimeoutExpired):
            status, problem = 11, "GitLab command timed out"
        elif isinstance(cause, subprocess.SubprocessError):
            status, problem = 12, "GitLab command failed"
        elif isinstance(cause, OSError):
            status, problem = 13, "local I/O or executable error"
        elif isinstance(cause, (ValueError, KeyError, TypeError)):
            status, problem = 14, "invalid queue data, GitLab response or configuration"
        else:
            status, problem = 15, "selector operation failed"
        print(f"next-item: {problem}: {error}", file=sys.stderr)
        return status
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    if item is not None:
        # Booking is best effort. Never lose a selected item over a failed booking.
        book_queue_time(item, min(25, deadline - time.monotonic()))
    print(json.dumps(item))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
