#!/usr/bin/env python3
"""Task board shared by a controller agent and its worker agents.

Workers write their own row instead of messaging the controller. The controller
runs `wait`, which ends when something needs it, and answers with `ack --reply`.
A worker reads the answer with `wait-reply`. `gate` is a one-shot check for schedulers.
Usage guide: references/board.md
"""
import argparse
import fcntl
import json
import os
import re
import signal
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

NOTHING_DUE = 75  # The only exit code of `gate` that means "do not wake".
GATE_SECONDS = 20  # Short enough for schedulers that give a check one minute.
TICK_SECONDS = 5  # How soon `wait` notices that it was replaced.
STATES = ("working", "blocked", "ready", "done", "failed")
REPORT_BYTES = 1024
NEED_CHARS = 300
REPLY_CHARS = 1000
TITLE_CHARS = 200
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
TASK = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")


class BoardError(Exception):
    pass


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def parse_due(text):
    match = re.fullmatch(r"([1-9]\d{0,3})([mhd])", text)
    if match:
        unit = {"m": "minutes", "h": "hours", "d": "days"}[match[2]]
        return (now() + timedelta(**{unit: int(match[1])})).isoformat()
    try:
        due = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise BoardError(f"bad due time {text!r}: use 30m, 4h, 2d or ISO 8601 with a timezone")
    if due.tzinfo is None:
        raise BoardError("due time needs a timezone, e.g. 2026-01-31T18:00+08:00")
    if due <= now():
        raise BoardError("due time is in the past")
    return due.astimezone(timezone.utc).isoformat()


def one_line(text):
    return " ".join(text.split())


def read_json(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise BoardError(f"unreadable file {path}: {error}")
    if not isinstance(value, dict):
        raise BoardError(f"unreadable file {path}: not an object")
    return value


def write_json(path, value):
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(value, file, ensure_ascii=False, indent=1)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    except BaseException:
        os.unlink(temp)
        raise


class Board:
    def __init__(self, goal):
        if not NAME.fullmatch(goal):
            raise BoardError(f"bad goal name {goal!r}")
        # A fixed root: agents run in many worktrees and must all reach one board.
        root = os.environ.get("BOARD_ROOT") or "~/.multi-agent-workflow"
        self.goal = goal
        self.dir = Path(root).expanduser() / goal / "board"
        self.meta = self.dir / "board.json"
        self.tasks = self.dir / "tasks"
        self.closed = self.dir / "closed"

    def controller(self):
        if not self.meta.is_file():
            raise BoardError(f"no board at {self.dir}; the controller runs: board.py init {self.goal}")
        return read_json(self.meta)["controller"]

    @contextmanager
    def lock(self, controller=None):
        self.controller()
        with open(self.dir / ".lock", "w") as file:
            fcntl.flock(file, fcntl.LOCK_EX)
            if controller and controller != self.controller():
                raise BoardError("only the controller may do this")
            yield

    def path(self, task):
        if not TASK.fullmatch(task):
            raise BoardError(f"bad task name {task!r}: use lower-case letters, digits, . _ -")
        return self.tasks / f"{task}.json"

    def row(self, task):
        path = self.path(task)
        if not path.is_file():
            raise BoardError(f"no open task {task!r} on board {self.goal!r}")
        return read_json(path)

    def rows(self):
        self.controller()
        found = []
        for name in sorted(os.listdir(self.tasks)):  # glob would hide a missing folder.
            if name.startswith(".") or not name.endswith(".json"):
                continue
            try:
                found.append(read_json(self.tasks / name))
            except FileNotFoundError:
                pass  # Closed between listing and reading.
        return found


def overdue(row):
    return now() >= datetime.fromisoformat(row["due"])


def unhandled(row):
    """Reports the controller has not acked, oldest first. A later post must not hide them."""
    found = list(row.get("earlier", []))  # Rows written before this field existed lack it.
    if row["state"] not in ("open", "working") and row["acked_rev"] != row["rev"]:
        found.append({"rev": row["rev"], "state": row["state"], "report": row["report"]})
    return found


def replaces(report, old):
    """A new report on the same pull request makes the old one out of date."""
    return report == old or ("pr" in report and report["pr"] == old.get("pr"))


def reason(row):
    """Why the controller must look at this row, or None."""
    waiting = unhandled(row)
    if waiting:
        return waiting[-1]["state"]
    if overdue(row):
        return "overdue"
    return None


def identity(args):
    me = args.identity or os.environ.get("BOARD_AGENT") or os.environ.get("T3CODE_THREAD_ID")
    if not me:
        raise BoardError("unknown caller: pass --as <name> or set BOARD_AGENT")
    return me


def cmd_init(board, args):
    me = identity(args)
    board.tasks.mkdir(parents=True, exist_ok=True)
    board.closed.mkdir(exist_ok=True)
    with open(board.dir / ".lock", "w") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        if board.meta.is_file():
            raise BoardError(f"board exists; controller is {board.controller()}")
        write_json(board.meta, {"controller": me, "since": now().isoformat()})
    print(f"board ready: {board.dir}")


def cmd_takeover(board, args):
    me = identity(args)
    with board.lock():
        if board.controller() != args.previous:
            raise BoardError(f"controller is {board.controller()}, not {args.previous}")
        write_json(board.meta, {"controller": me, "since": now().isoformat()})
    print("you are the controller; now run wait yourself, and disable any schedule of the old one")


def cmd_open(board, args):
    me = identity(args)
    title = one_line(args.title)
    if not title or len(title) > TITLE_CHARS:
        raise BoardError(f"title must be 1 to {TITLE_CHARS} characters")
    due = parse_due(args.due)
    with board.lock(controller=me):
        path = board.path(args.task)
        attempt, rev, former = 1, 0, []
        if path.is_file():
            if not args.replace:
                raise BoardError("task is already open; use --replace to hand it to a new worker")
            if args.rev is None:
                raise BoardError("--replace needs --rev, the rev you read in list")
            old = board.row(args.task)
            handled(old, args.rev)
            rev = args.rev + 1  # Never reuse a rev: an old one must not ack a new report.
            attempt = old["attempt"] + 1
            former = old["former_owners"] + ([old["owner"]] if old["owner"] else [])
        elif args.replace:
            raise BoardError("nothing to replace: task is not open")
        elif (board.closed / path.name).exists():
            raise BoardError("this task name was already used and closed; pick a new one")
        write_json(path, {
            "task": args.task, "title": title, "attempt": attempt, "rev": rev, "acked_rev": rev,
            "state": "open", "owner": None, "former_owners": former, "due": due,
            "updated": now().isoformat(), "report": {},
        })
    print(f"opened {args.task} attempt {attempt}, due {local(due)}")


def cmd_post(board, args):
    me = identity(args)
    report = {key: one_line(value) for key, value in
              (("need", args.need), ("pr", args.pr), ("sha", args.sha), ("evidence", args.evidence))
              if value}
    if args.state in ("blocked", "failed") and "need" not in report:
        raise BoardError(f"{args.state} needs --need: what must the controller do?")
    if args.state in ("ready", "done") and not (
            "evidence" in report or ("pr" in report and "sha" in report)):
        raise BoardError(f"{args.state} needs --pr with --sha, or --evidence")
    if len(report.get("need", "")) > NEED_CHARS:
        raise BoardError(f"--need is over {NEED_CHARS} characters; put detail in a file, pass --evidence")
    if "sha" in report and not re.fullmatch(r"[0-9a-f]{40}", report["sha"]):
        raise BoardError("--sha must be the full 40-character commit SHA")
    if "pr" in report and not re.fullmatch(r"https://\S+/pull/\d+", report["pr"]):
        raise BoardError("--pr must be a full pull request URL")
    if "evidence" in report:
        evidence = Path(report["evidence"])
        if not evidence.is_absolute() or not evidence.exists():
            raise BoardError("--evidence must be an absolute path that exists")
    if len(json.dumps(report, ensure_ascii=False).encode()) > REPORT_BYTES:
        raise BoardError(f"report is over {REPORT_BYTES} bytes; put detail in a file")
    if me == board.controller():
        raise BoardError("the controller does not post; the task's worker does")
    with board.lock():
        row = board.row(args.task)
        if me in row["former_owners"]:
            raise BoardError("this task was handed to another worker; stop work on it")
        if row["owner"] not in (None, me):
            raise BoardError(f"task belongs to {row['owner']}")
        # After an ack, the same words are a new report: evidence files get rewritten.
        seen = row["acked_rev"] == row["rev"] and args.state != "working"
        if not seen and (row["owner"], row["state"], row["report"]) == (me, args.state, report):
            print(f"unchanged: {args.task} rev {row['rev']} {row['state']}")
            return
        earlier = [old for old in unhandled(row)
                   if args.state == "working" or not replaces(report, old["report"])]
        row.update(owner=me, state=args.state, report=report, earlier=earlier,
                   rev=row["rev"] + 1, updated=now().isoformat())
        write_json(board.path(args.task), row)
    print(f"posted {args.task} rev {row['rev']} {args.state}; the controller will see it")


def handled(row, rev):
    if row["rev"] != rev:
        raise BoardError(f"row changed: you read rev {rev}, it is now rev {row['rev']}; list again")
    row["acked_rev"] = rev
    row["earlier"] = []


def cmd_ack(board, args):
    me = identity(args)
    due = parse_due(args.due) if args.due else None
    reply = one_line(args.reply or "")
    if len(reply) > REPLY_CHARS:
        raise BoardError(f"--reply is over {REPLY_CHARS} characters; put detail in a file and name it")
    with board.lock(controller=me):
        row = board.row(args.task)
        handled(row, args.rev)
        row["reply"] = reply
        if due:
            row["due"] = due
        elif overdue(row):
            raise BoardError("task is overdue: pass --due with a new time, or close it")
        write_json(board.path(args.task), row)
    print(f"acked {args.task} rev {args.rev}, due {local(row['due'])}")


def cmd_close(board, args):
    with board.lock(controller=identity(args)):
        row = board.row(args.task)
        handled(row, args.rev)
        row["closed"] = now().isoformat()
        path = board.path(args.task)
        write_json(board.closed / path.name, row)
        path.unlink()
    print(f"closed {args.task}")


def local(stamp):
    return datetime.fromisoformat(stamp).astimezone().strftime("%m-%d %H:%M")


def cmd_list(board, args):
    rows = board.rows()
    if args.pending:
        rows = [row for row in rows if reason(row)]
    if args.json:
        print(json.dumps([{**row, "pending": reason(row)} for row in rows], ensure_ascii=False, indent=1))
        return
    gate = board.dir / ".gate"
    checked = datetime.fromtimestamp(gate.stat().st_mtime).strftime("%m-%d %H:%M") if gate.exists() else "never"
    print(f"{board.goal}: {len(rows)} shown, last check {checked}, controller {board.controller()}")
    for row in sorted(rows, key=lambda row: (reason(row) is None, row["due"])):
        if reason(row):
            mark = f"! {reason(row)}"
        else:
            mark = "  -" if row["state"] in ("open", "working") else "handled"
        print(f"{mark:<10} {row['task']} [{row['state']} rev {row['rev']}, attempt {row['attempt']}, "
              f"due {local(row['due'])}] {row['title']}")
        for key, value in row["report"].items():
            print(f"{'':<11}{key}: {value}")
        for old in row.get("earlier", []):
            print(f"{'':<11}also {old['state']} (rev {old['rev']}): "
                  + ", ".join(f"{key}: {value}" for key, value in old["report"].items()))
        if row["owner"]:
            print(f"{'':<11}owner: {row['owner']}")


def cmd_gate(board, args):
    # Fail open: SIGALRM kills a hung check, and any exit but NOTHING_DUE wakes the controller.
    signal.alarm(GATE_SECONDS)
    pending = [row["task"] for row in board.rows() if reason(row)]
    (board.dir / ".gate").touch()
    if not pending:
        return NOTHING_DUE
    print("pending: " + ", ".join(pending))


def seconds(text):
    match = re.fullmatch(r"([1-9]\d{0,3})([smh])", text)
    if not match:
        raise argparse.ArgumentTypeError("use 30s, 15m or 2h")
    return int(match[1]) * {"s": 1, "m": 60, "h": 3600}[match[2]]


def clock():
    # Keeps counting while a Mac sleeps and ignores clock changes; time.monotonic() stops in sleep.
    return time.clock_gettime(time.CLOCK_MONOTONIC)


def cmd_wait(board, args):
    """Every way out, including an error, ends the command and so wakes the controller.

    The newest wait wins. An older one may belong to a dead session, so it must never block a new one.
    """
    me = identity(args)
    end = clock() + args.max
    check = clock()
    current = board.dir / ".wait"
    mine = {"wait": uuid.uuid4().hex}
    with board.lock(controller=me):  # A takeover in between must not lose the new wait.
        write_json(current, mine)
    while True:
        if board.controller() != me:
            raise BoardError("another session is now the controller; you no longer need to wait")
        if read_json(current) != mine:
            print("replaced by a newer wait; ignore this exit and follow the newer one")
            return
        at_end = clock() >= end
        if at_end or clock() >= check:
            pending = [row["task"] for row in board.rows() if reason(row)]
            (board.dir / ".gate").touch()
            if pending:
                print("pending: " + ", ".join(pending) + "; handle them, then run wait again")
                return
            check = clock() + args.every
        if at_end:
            print("nothing pending; run wait again")
            return
        time.sleep(min(TICK_SECONDS, max(0, min(check, end) - clock())))


def cmd_wait_reply(board, args):
    """Worker: block until the controller has acked or closed everything reported so far."""
    me = identity(args)
    end = clock() + args.max
    while True:
        with board.lock():  # A close in progress must not look like a missing task.
            path = board.path(args.task)
            closed = not path.is_file() and (board.closed / path.name).is_file()
            row = None if closed else board.row(args.task)
        if closed:
            print(f"{args.task} is closed; stop work on it")
            return
        if row["owner"] != me:
            raise BoardError(f"task belongs to {row['owner'] or 'nobody yet'}")
        if row["acked_rev"] == row["rev"]:
            print(f"reply: {row.get('reply') or 'none; your report was accepted, the task stays open'}")
            return
        if clock() >= end:
            print("no reply yet; run wait-reply again")
            return
        time.sleep(min(TICK_SECONDS, max(0, end - clock())))


def parser():
    top = argparse.ArgumentParser(prog="board.py", description="Task board for a controller and its workers.")
    commands = top.add_subparsers(dest="command", required=True)

    def add(name, run, text, *options, task=False):
        sub = commands.add_parser(name, help=text, description=text)
        sub.add_argument("goal", help="board name, e.g. csv-export")
        if task:
            sub.add_argument("task")
        for flags, settings in options:
            sub.add_argument(*flags, **settings)
        sub.add_argument("--as", dest="identity", metavar="ID", help="your name on the board, default $BOARD_AGENT")
        sub.set_defaults(run=run)

    rev = (("--rev",), {"type": int, "required": True, "help": "the rev you read in list"})
    add("init", cmd_init, "Create a board; the caller becomes its controller.")
    add("takeover", cmd_takeover, "Become the controller of an existing board.",
        (("--previous",), {"required": True, "metavar": "ID", "help": "the current controller"}))
    add("open", cmd_open, "Controller: open a task before launching its worker.",
        (("--title",), {"required": True}),
        (("--due",), {"required": True, "help": "30m, 4h, 2d or ISO 8601"}),
        (("--replace",), {"action": "store_true", "help": "new attempt for a new worker; needs --rev"}),
        (("--rev",), {"type": int, "help": "with --replace: the rev you read in list"}),
        task=True)
    add("post", cmd_post, "Worker: report your task. The first post claims it.",
        (("--state",), {"required": True, "choices": STATES}),
        (("--need",), {"help": "what the controller must do"}),
        (("--pr",), {"help": "pull request URL"}),
        (("--sha",), {"help": "full commit SHA"}),
        (("--evidence",), {"help": "absolute path to details"}),
        task=True)
    add("ack", cmd_ack, "Controller: mark everything list shows at this rev handled; the task stays open.", rev,
        (("--due",), {"help": "new due time; required when overdue"}),
        (("--reply",), {"help": "your answer; the worker reads it with wait-reply"}), task=True)
    add("wait-reply", cmd_wait_reply, "Worker: block until the controller handled your report.",
        (("--max",), {"type": seconds, "default": "9m", "help": "stop after this, default 9m"}), task=True)
    add("close", cmd_close, "Controller: accept or drop the task and take it off the board.", rev, task=True)
    add("list", cmd_list, "Show open tasks, those needing the controller first.",
        (("--pending",), {"action": "store_true"}), (("--json",), {"action": "store_true"}))
    add("gate", cmd_gate, f"Exit {NOTHING_DUE} when nothing needs the controller, else wake it.")
    add("wait", cmd_wait, "Controller: block until something needs you. Run it in the background.",
        (("--every",), {"type": seconds, "default": "15m", "help": "time between checks, default 15m"}),
        (("--max",), {"type": seconds, "default": "110m", "help": "stop after this, default 110m"}))
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        return args.run(Board(args.goal), args) or 0
    except BoardError as error:
        print(f"board: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
