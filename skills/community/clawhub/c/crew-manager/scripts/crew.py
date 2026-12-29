#!/usr/bin/env python3
"""crew.py - a small file-based task ledger for a lead agent running several worker agents.

State lives in ./.crew (override with --dir or $CREW_DIR):
  ledger.json   current state of every task
  events.jsonl  append-only history (every start, note, refusal, handoff, spend ...)
  config.json   thresholds (stale minutes, loop threshold, budgets ...)

Typical round:  crew.py sweep   ->  act on every line it prints  ->  crew.py status

Exit codes: 0 ok | 2 refused or bad input | 3 brief gate failed | 4 no ledger (run init)
Python 3.9+, standard library only, no network. Set CREW_NOW=<ISO time> to fake the clock.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shlex
import shutil
import sys
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    import fcntl  # type: ignore
except ImportError:  # Windows
    fcntl = None

DEFAULT_CONFIG = {
    "lead": "lead",               # actor name of the lead: its notes never count toward loop detection
    "stale_minutes": 180,         # in_progress with no activity for this long is stale
    "loop_threshold": 3,          # sessions + notes without evidence before a task counts as looping
    "duplicate_similarity": 0.85, # title similarity (0-1) for duplicate detection
    "budgets": {},                # {"agent": usd_per_day}
}
PRIORITIES = ["urgent", "high", "normal", "low"]
TERMINAL = ("done", "failed")
STOPWORDS = {"the", "a", "an", "for", "to", "of", "in", "on", "and", "with", "from", "into", "up"}
# evidence that is only a claim ("QA passed") is refused
CLAIM_ONLY = re.compile(
    r"^(done|finished|complete[d]?|fixed|works?|working|ok(ay)?|good|lgtm|looks?\s+good|ship\s*it|"
    r"(qa|tests?|review|checks?|build)\s+(passed|pass|green|ok|done)|all\s+(tests\s+)?(pass(ed|ing)?|green|good)|"
    r"verified|tested|reviewed|approved|n/?a|none|trust\s+me|see\s+above)[\s.!]*$",
    re.I,
)
MIN_EVIDENCE_CHARS = 12


# ---------------------------------------------------------------- time
def now() -> datetime:
    env = os.environ.get("CREW_NOW")
    if env:
        return parse_time(env)
    return datetime.now(timezone.utc).astimezone()


def parse_time(s: str, base: datetime | None = None) -> datetime:
    s = s.strip()
    m = re.fullmatch(r"\+(\d+)([mhd])", s)
    if m:
        n, u = int(m.group(1)), m.group(2)
        return (base or now()) + timedelta(**{{"m": "minutes", "h": "hours", "d": "days"}[u]: n})
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        s += "T23:59:59"
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.astimezone()
    return dt


def iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def minutes_between(a: datetime, b: datetime) -> int:
    return int((b - a).total_seconds() // 60)


def human_min(m: int) -> str:
    m = abs(m)
    if m < 60:
        return f"{m}m"
    if m < 60 * 48:
        return f"{m // 60}h{(m % 60):02d}m" if m % 60 and m < 600 else f"{m // 60}h"
    return f"{m // 1440}d"


# ---------------------------------------------------------------- ledger
class CrewError(Exception):
    def __init__(self, msg: str, code: int = 2):
        super().__init__(msg)
        self.code = code


def norm_id(s: str) -> str:
    m = re.fullmatch(r"[Tt]?-?(\d+)", str(s).strip())
    if not m:
        raise CrewError(f"bad task id {s!r} (expected T1, T2, ...)")
    return "T" + str(int(m.group(1)))


class Ledger:
    def __init__(self, directory: str):
        self.dir = Path(directory)
        self.path = self.dir / "ledger.json"
        self.events_path = self.dir / "events.jsonl"
        self.config_path = self.dir / "config.json"
        self.data: dict = {"version": 1, "next_id": 1, "tasks": {}}
        self.config = dict(DEFAULT_CONFIG)

    def exists(self) -> bool:
        return self.path.exists()

    def load(self) -> None:
        if not self.exists():
            raise CrewError(f"no ledger at {self.dir}: run `crew.py init` first", 4)
        self.data = json.loads(self.path.read_text(encoding="utf-8"))
        if self.config_path.exists():
            self.config.update(json.loads(self.config_path.read_text(encoding="utf-8")))

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)

    def log(self, type_: str, task: str | None = None, actor: str | None = None, **kw) -> None:
        ev = {"ts": iso(now()), "type": type_, "task": task, "actor": actor}
        ev.update({k: v for k, v in kw.items() if v is not None})
        with open(self.events_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")

    def events(self, task: str | None = None) -> list:
        if not self.events_path.exists():
            return []
        out = []
        for line in self.events_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            e = json.loads(line)
            if task is None or e.get("task") == task:
                out.append(e)
        return out

    def get(self, tid: str) -> dict:
        tid = norm_id(tid)
        if tid not in self.data["tasks"]:
            raise CrewError(f"no such task {tid}")
        return self.data["tasks"][tid]

    def tasks(self) -> list:
        return sorted(self.data["tasks"].values(), key=lambda t: int(t["id"][1:]))

    def open_tasks(self) -> list:
        return [t for t in self.tasks() if t["status"] not in TERMINAL]

    def children(self, tid: str) -> list:
        return [t for t in self.tasks() if t.get("parent") == tid]


@contextmanager
def locked(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    fh = open(directory / ".lock", "a+")
    try:
        if fcntl:
            fcntl.flock(fh, fcntl.LOCK_EX)
        yield
    finally:
        if fcntl:
            fcntl.flock(fh, fcntl.LOCK_UN)
        fh.close()


# ---------------------------------------------------------------- helpers
def touch(t: dict) -> None:
    t["updated"] = iso(now())


def read_text_arg(value: str | None, file: str | None) -> str:
    if file:
        try:
            return sys.stdin.read() if file == "-" else Path(file).read_text(encoding="utf-8")
        except OSError as e:
            raise CrewError(f"cannot read {file}: {e}")
    return value or ""


def load_brief_check():
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        import brief_check  # bundled next to this file
    except ImportError:
        raise CrewError("brief_check.py not found next to crew.py (needed for --gate)")
    return brief_check


def run_gate(text: str, title: str, repo: str | None = None) -> None:
    bc = load_brief_check()
    res = bc.check(text, repo=repo)
    if not res["pass"]:
        lines = [f"brief gate FAILED for {title!r}: not sent"]
        lines += [f"  x {f['check']}: {f['message']}" for f in res["failures"]]
        raise CrewError("\n".join(lines), 3)
    for w in res["warnings"]:
        print(f"  ! {w['check']}: {w['message']}")


def title_tokens(t: str) -> list:
    return [w for w in re.sub(r"[^a-z0-9]+", " ", t.lower()).split() if w not in STOPWORDS]


def similarity(a: str, b: str) -> float:
    ta, tb = title_tokens(a), title_tokens(b)
    if not ta or not tb:
        return 0.0
    sa, sb = set(ta), set(tb)
    jac = len(sa & sb) / len(sa | sb)
    ratio = difflib.SequenceMatcher(None, " ".join(ta), " ".join(tb)).ratio()
    return max(jac, ratio)


def find_duplicates(L: Ledger) -> list:
    th = float(L.config["duplicate_similarity"])
    open_ = L.open_tasks()
    pairs = []
    for i, a in enumerate(open_):
        for b in open_[i + 1:]:
            if a.get("parent") == b.get("parent") and similarity(a["title"], b["title"]) >= th:
                pairs.append((a, b))
    return pairs


def loop_count(L: Ledger, t: dict) -> int:
    """Sessions (start) + notes by workers since the last piece of evidence / handoff / answer."""
    n = 0
    lead = L.config["lead"]
    for e in L.events(t["id"]):
        ty = e["type"]
        if ty in ("handoff", "answer", "resume", "split"):
            n = 0
        elif ty == "note" and e.get("evidence"):
            n = 0
        elif ty in ("start", "note") and e.get("actor") != lead:
            n += 1
    return n


def last_activity(L: Ledger, t: dict) -> datetime:
    """Latest of the ledger update time and any logged event (a refused close is activity; spend is not)."""
    best = parse_time(t["updated"])
    for e in L.events(t["id"]):
        if e["type"] != "spend":
            best = max(best, parse_time(e["ts"]))
    return best


def siblings_text(L: Ledger, t: dict) -> list:
    if not t.get("parent"):
        return []
    sibs = [c for c in L.children(t["parent"]) if c["id"] != t["id"]]
    return [f"  sibling {c['id']} [{c['status']}] {c['assignee'] or '-'}: {c['title']}" for c in sibs]


# ---------------------------------------------------------------- analysis
def analyze(L: Ledger) -> dict:
    """Return per-task flags and the ordered list of lead actions."""
    cfg = L.config
    n = now()
    flags: dict = {}
    actions: list = []

    def add(tid, kind, flag, msg, cmd=None):
        flags.setdefault(tid, []).append(flag)
        actions.append({"task": tid, "kind": kind, "message": msg, "command": cmd})

    for t in L.open_tasks():
        tid, st = t["id"], t["status"]
        who = t["assignee"] or "unassigned"
        title = f'{tid} ({who}) "{t["title"]}"'

        if st == "escalated":
            esc = t["escalation"]
            age = human_min(minutes_between(parse_time(esc["at"]), n))
            add(tid, "escalation", "ESCALATED", f'{title} asks, {age} ago: "{esc["question"]}"',
                f'crew.py answer {tid} --decision "<your decision>"')
            continue

        if st == "needs_review":
            add(tid, "review", "NEEDS-LEAD-REVIEW",
                f'{title} edited existing tests ({t["review"]["reason"]}): review the test diff before approving',
                "crew.py done %s --evidence \"<what you checked>\" --lead-approved --by %s" % (tid, shlex.quote(str(L.config["lead"]))))
            continue

        refused = [e for e in L.events(tid) if e["type"] == "done_refused"]
        if refused:
            last_ok = [e for e in L.events(tid) if e["type"] == "note" and e.get("evidence")]
            if not last_ok or last_ok[-1]["ts"] < refused[-1]["ts"]:
                age = human_min(minutes_between(parse_time(refused[-1]["ts"]), n))
                add(tid, "unproven", "UNPROVEN-CLAIM",
                    f"{title} tried to close {age} ago without proof (refused): ask for the command output or page it saw",
                    f'crew.py note {tid} --by lead "send the test output / URL you checked"')

        if st == "waiting_human":
            w = t["wait"]
            if not t.get("deadline"):
                add(tid, "wait", "WAIT-NO-DEADLINE",
                    f'{title} waits on {w["on"]} with no deadline: set one, ask once (numbered, with your pick), or fail it',
                    f"crew.py wait {tid} --on {shlex.quote(str(w['on']))} --reason {shlex.quote(str(w['reason']))} --deadline +2d")
            elif parse_time(t["deadline"]) < n:
                late = human_min(minutes_between(parse_time(t["deadline"]), n))
                add(tid, "wait", "LAPSED",
                    f'{title} waited on {w["on"]} and the deadline passed {late} ago: fail it plainly ("lapsed: ...")',
                    "crew.py fail %s --reason %s" % (tid, shlex.quote("lapsed: no answer from %s by %s" % (w["on"], t["deadline"][:10]))))
            else:
                flags.setdefault(tid, []).append("WAITING-ON-HUMAN")
            continue  # waiting tasks are never stale or looping

        lc = loop_count(L, t)
        if lc >= int(cfg["loop_threshold"]):
            add(tid, "loop", "LOOPING",
                f"{title} has {lc} sessions/notes with no evidence: split it, give exact files and the fix, or reassign. "
                "Do not resend it unchanged",
                f'crew.py handoff {tid} --to <agent> --note "<exact files + fix>"')

        if t.get("deadline") and parse_time(t["deadline"]) < n:
            late = human_min(minutes_between(parse_time(t["deadline"]), n))
            add(tid, "overdue", "OVERDUE", f"{title} is {late} past its deadline: re-scope, reassign or fail it plainly")

        if st == "in_progress":
            idle = minutes_between(last_activity(L, t), n)
            if idle >= int(cfg["stale_minutes"]):
                add(tid, "stale", "STALE", f"{title} has had no activity for {human_min(idle)}: check on it or reassign",
                    f'crew.py note {tid} --by lead "status?"')

    for a, b in find_duplicates(L):
        for x in (b,):
            flags.setdefault(x["id"], []).append("DUPLICATE-OF-" + a["id"])
        actions.append({"task": b["id"], "kind": "duplicate", "message":
                        f'{b["id"]} "{b["title"]}" looks like a duplicate of {a["id"]} "{a["title"]}" '
                        f'under the same parent: keep one, fail the other',
                        "command": "crew.py fail %s --reason %s" % (b["id"], shlex.quote("duplicate of %s" % a["id"]))})

    # spend vs budget (today)
    budgets = cfg.get("budgets") or {}
    if budgets:
        for agent, spent in spend_today(L).items():
            lim = budgets.get(agent)
            if lim is not None and spent > float(lim):
                actions.append({"task": None, "kind": "spend", "message":
                                f"{agent} has spent ${spent:.2f} today, budget ${float(lim):.2f}: pause or move work to a cheaper model",
                                "command": None})

    order = {"escalation": 0, "review": 1, "unproven": 2, "loop": 3, "overdue": 4, "wait": 5, "stale": 6,
             "duplicate": 7, "spend": 8}
    actions.sort(key=lambda a: order.get(a["kind"], 9))
    return {"flags": flags, "actions": actions}


def spend_today(L: Ledger) -> dict:
    day = now().date().isoformat()
    out: dict = {}
    for e in L.events():
        if e["type"] == "spend" and e["ts"][:10] == day:
            out[e["actor"]] = out.get(e["actor"], 0.0) + float(e["usd"])
    return out


# ---------------------------------------------------------------- commands
def cmd_init(args, L: Ledger) -> int:
    if L.exists() and not args.force:
        print(f"ledger already exists at {L.dir} (use --force to reset)")
        return 0
    L.dir.mkdir(parents=True, exist_ok=True)
    backup = None
    if args.force and L.events_path.exists():
        # Never destroy the event history: keep a copy before the reset.
        stamp = now().strftime("%Y%m%dT%H%M%S")
        backup = L.events_path.with_name(f"events.jsonl.bak-{stamp}")
        n = 1
        while backup.exists():
            n += 1
            backup = L.events_path.with_name(f"events.jsonl.bak-{stamp}-{n}")
        shutil.copy2(L.events_path, backup)
    L.data = {"version": 1, "next_id": 1, "tasks": {}}
    L.save()
    L.config_path.write_text(json.dumps(DEFAULT_CONFIG, indent=2) + "\n", encoding="utf-8")
    if backup is not None:
        L.events_path.unlink()
        print(f"backed up events to {backup} (restore: copy it back to {L.events_path})")
    L.log("init", actor=L.config["lead"])
    print(f"initialized ledger in {L.dir}")
    return 0


def cmd_add(args, L: Ledger) -> int:
    spec = read_text_arg(args.spec, args.spec_file)
    parent = norm_id(args.parent) if args.parent else None
    if parent:
        L.get(parent)
    if args.gate:
        run_gate(spec, args.title, args.repo)
    tid = f"T{L.data['next_id']}"
    L.data["next_id"] += 1
    ts = iso(now())
    deadline = iso(parse_time(args.deadline)) if args.deadline else None
    t = {"id": tid, "title": args.title, "spec": spec, "assignee": args.assignee, "parent": parent,
         "priority": args.priority, "deadline": deadline, "status": "open", "created": ts, "updated": ts,
         "evidence": [], "escalation": None, "wait": None, "review": None, "result": None}
    L.data["tasks"][tid] = t
    L.log("add", tid, args.by or L.config["lead"], title=args.title, assignee=args.assignee, parent=parent)
    print(f"{tid} added: {args.title} (assignee {args.assignee or '-'}, {args.priority})")
    for c in L.open_tasks():
        if c["id"] != tid and c.get("parent") == parent and similarity(c["title"], args.title) >= float(L.config["duplicate_similarity"]):
            print(f"  warning: looks like a duplicate of {c['id']} \"{c['title']}\" ({c['assignee'] or '-'}, {c['status']})")
    return 0


def _actor(args, t) -> str:
    return args.by or t.get("assignee") or "worker"


def cmd_start(args, L: Ledger) -> int:
    t = L.get(args.id)
    if t["status"] not in ("open", "in_progress"):
        raise CrewError(f"{t['id']} is {t['status']}, cannot start (escalated: answer it; waiting: resume it)")
    t["status"] = "in_progress"
    touch(t)
    L.log("start", t["id"], _actor(args, t))
    print(f"{t['id']} started by {_actor(args, t)}")
    return 0


def cmd_note(args, L: Ledger) -> int:
    t = L.get(args.id)
    if t["status"] in TERMINAL:
        raise CrewError(f"{t['id']} is {t['status']}")
    actor = _actor(args, t)
    L.log("note", t["id"], actor, text=args.text, evidence=args.evidence)
    if args.evidence:
        t["evidence"].append({"ts": iso(now()), "by": actor, "ref": args.evidence})
    touch(t)
    print(f"{t['id']} note recorded" + (" (with evidence)" if args.evidence else ""))
    return 0


def refuse_if_in_review(t) -> None:
    """A task waiting for the lead's test review keeps that status until the lead approves or fails it."""
    if t["status"] == "needs_review":
        raise CrewError(f"REFUSED {t['id']}: it is waiting for the lead to review edited tests. "
                        "The lead approves it (done --lead-approved --by <lead>) or fails it; it cannot be handed off, escalated or parked meanwhile")


def cmd_handoff(args, L: Ledger) -> int:
    t = L.get(args.id)
    if t["status"] in TERMINAL:
        raise CrewError(f"{t['id']} is {t['status']}")
    refuse_if_in_review(t)
    sib = siblings_text(L, t)
    if t.get("parent"):
        print(f"parent {t['parent']} has {len(sib)} other child task(s):")
        for s in sib:
            print(s)
        for c in L.children(t["parent"]):
            if c["id"] != t["id"] and c["status"] not in TERMINAL and similarity(c["title"], t["title"]) >= float(L.config["duplicate_similarity"]):
                print(f"  warning: {c['id']} looks like the same work: check before handing this off")
    spec = read_text_arg(None, args.spec_file) if args.spec_file else t["spec"]
    if args.gate:
        run_gate(spec, t["title"], args.repo)
    prev = t["assignee"]
    t["spec"] = spec
    t["assignee"] = args.to
    t["status"] = "open"
    touch(t)
    L.log("handoff", t["id"], args.by or L.config["lead"], to=args.to, **{"from": prev}, text=args.note)
    print(f"{t['id']} handed from {prev or '-'} to {args.to}")
    return 0


def cmd_escalate(args, L: Ledger) -> int:
    t = L.get(args.id)
    if t["status"] in TERMINAL:
        raise CrewError(f"{t['id']} is {t['status']}")
    refuse_if_in_review(t)
    actor = _actor(args, t)
    t["status"] = "escalated"
    t["escalation"] = {"question": args.question, "by": actor, "at": iso(now()), "answered_at": None, "decision": None}
    touch(t)
    L.log("escalate", t["id"], actor, text=args.question)
    print(f"{t['id']} escalated to the lead: {args.question}")
    return 0


def cmd_answer(args, L: Ledger) -> int:
    t = L.get(args.id)
    if t["status"] != "escalated":
        raise CrewError(f"{t['id']} is {t['status']}, nothing to answer")
    started = any(e["type"] == "start" for e in L.events(t["id"]))
    t["escalation"]["answered_at"] = iso(now())
    t["escalation"]["decision"] = args.decision
    t["status"] = "in_progress" if started else "open"
    touch(t)
    L.log("answer", t["id"], args.by or L.config["lead"], text=args.decision)
    print(f"{t['id']} answered; back to {t['status']} with {t['assignee'] or '-'}")
    return 0


def cmd_wait(args, L: Ledger) -> int:
    t = L.get(args.id)
    if t["status"] in TERMINAL:
        raise CrewError(f"{t['id']} is {t['status']}")
    refuse_if_in_review(t)
    t["status"] = "waiting_human"
    t["wait"] = {"on": args.on, "reason": args.reason, "since": iso(now())}
    if args.deadline:
        t["deadline"] = iso(parse_time(args.deadline))
    touch(t)
    L.log("wait", t["id"], args.by or L.config["lead"], text=f"{args.on}: {args.reason}")
    print(f"{t['id']} is waiting on {args.on}" + (f" until {t['deadline'][:16]}" if t.get("deadline") else " (no deadline: set one)"))
    print("  ask once, numbered questions, each with your pick: see references/ask-the-human.md")
    return 0


def cmd_resume(args, L: Ledger) -> int:
    t = L.get(args.id)
    if t["status"] != "waiting_human":
        raise CrewError(f"{t['id']} is {t['status']}, not waiting")
    t["status"] = "open"
    t["wait"] = None
    touch(t)
    L.log("resume", t["id"], args.by or L.config["lead"], text=args.note)
    print(f"{t['id']} resumed")
    return 0


def evidence_problem(ev: str | None) -> str | None:
    if not ev or not ev.strip():
        return "no evidence given"
    s = ev.strip()
    if CLAIM_ONLY.match(s):
        return f'"{s}" is a claim, not evidence'
    if len(s) < MIN_EVIDENCE_CHARS:
        return f'"{s}" is too short to point at anything (name the command and its output, or the page you opened)'
    return None


def cmd_done(args, L: Ledger) -> int:
    t = L.get(args.id)
    actor = _actor(args, t)
    if t["status"] in TERMINAL:
        raise CrewError(f"{t['id']} is already {t['status']}")
    lead = L.config["lead"]
    if (t["status"] == "needs_review" or t.get("review")) and not args.lead_approved:
        raise CrewError(f"REFUSED {t['id']}: existing tests were edited and the lead has not reviewed them yet. "
                        f"The lead reviews the test diff, then runs done with --lead-approved --by {lead}")
    if args.lead_approved and actor != lead:
        raise CrewError(f"REFUSED {t['id']}: --lead-approved is for the lead ({lead}), not {actor}. Pass --by {lead} only after you reviewed the test diff")
    prob = evidence_problem(args.evidence)
    if prob:
        L.log("done_refused", t["id"], actor, text=prob)
        raise CrewError(f"REFUSED {t['id']}: {prob}. Done means seen working: attach the test output, "
                        'command or page, e.g. --evidence "pytest -q: 14 passed" or "opened /pricing, 3 plans shown"')
    open_kids = [c for c in L.children(t["id"]) if c["status"] not in TERMINAL]
    if open_kids and not args.allow_open_children:
        raise CrewError(f"REFUSED {t['id']}: open child tasks {', '.join(c['id'] for c in open_kids)} "
                        "(finish or fail them, or pass --allow-open-children)")
    t["evidence"].append({"ts": iso(now()), "by": actor, "ref": args.evidence})
    if args.tests_edited and not args.lead_approved:
        t["status"] = "needs_review"
        t["review"] = {"reason": args.tests_edited_reason or "existing tests changed", "by": actor, "at": iso(now())}
        touch(t)
        L.log("review_requested", t["id"], actor, evidence=args.evidence)
        print(f"{t['id']} NOT closed: existing tests were edited, so the lead must review the test diff first")
        return 0
    t["status"] = "done"
    t["result"] = {"evidence": args.evidence, "by": actor, "at": iso(now())}
    t["review"] = None
    touch(t)
    L.log("done", t["id"], actor, evidence=args.evidence)
    print(f"{t['id']} done. evidence: {args.evidence}")
    return 0


def cmd_fail(args, L: Ledger) -> int:
    t = L.get(args.id)
    if t["status"] in TERMINAL:
        raise CrewError(f"{t['id']} is already {t['status']}")
    t["status"] = "failed"
    t["result"] = {"reason": args.reason, "at": iso(now())}
    touch(t)
    L.log("fail", t["id"], args.by or L.config["lead"], text=args.reason)
    print(f"{t['id']} failed: {args.reason}")
    return 0


def cmd_spend(args, L: Ledger) -> int:
    if args.report:
        by_agent: dict = {}
        by_task: dict = {}
        day = now().date().isoformat()
        for e in L.events():
            if e["type"] != "spend" or (not args.all and e["ts"][:10] != day):
                continue
            by_agent[e["actor"]] = by_agent.get(e["actor"], 0.0) + float(e["usd"])
            if e.get("task"):
                by_task[e["task"]] = by_task.get(e["task"], 0.0) + float(e["usd"])
        scope = "all time" if args.all else f"today ({day})"
        print(f"spend {scope}: ${sum(by_agent.values()):.2f}")
        for a, v in sorted(by_agent.items(), key=lambda kv: -kv[1]):
            lim = (L.config.get("budgets") or {}).get(a)
            print(f"  {a:<12} ${v:7.2f}" + (f" / ${float(lim):.2f} budget" + ("  OVER" if v > float(lim) else "") if lim is not None else ""))
        for tk, v in sorted(by_task.items(), key=lambda kv: -kv[1])[:5]:
            print(f"  top task {tk}: ${v:.2f}")
        return 0
    if not args.agent or args.usd is None:
        raise CrewError("usage: crew.py spend AGENT USD [--task T1] [--model NAME]   or   crew.py spend --report")
    if args.task:
        L.get(args.task)
    L.log("spend", norm_id(args.task) if args.task else None, args.agent, usd=args.usd, model=args.model)
    print(f"{args.agent} spend ${args.usd:.2f} recorded" + (f" on {norm_id(args.task)}" if args.task else ""))
    return 0


def fmt_task_line(t: dict, flags: list) -> str:
    fl = (" [" + "] [".join(flags) + "]") if flags else ""
    dl = f" due {t['deadline'][5:16].replace('T', ' ')}" if t.get("deadline") else ""
    par = f" <{t['parent']}" if t.get("parent") else ""
    return f"{t['id']:<4} {t['status']:<13} {(t['assignee'] or '-'):<9} {t['priority']:<7} {t['title']}{par}{dl}{fl}"


def cmd_status(args, L: Ledger) -> int:
    an = analyze(L)
    open_ = L.open_tasks()
    if args.assignee:
        open_ = [t for t in open_ if t["assignee"] == args.assignee]
    open_.sort(key=lambda t: (PRIORITIES.index(t["priority"]), int(t["id"][1:])))
    if args.json:
        print(json.dumps([dict(t, flags=an["flags"].get(t["id"], [])) for t in open_], indent=2))
        return 0
    allt = L.tasks()
    counts = {}
    for t in allt:
        counts[t["status"]] = counts.get(t["status"], 0) + 1
    summary = ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) or "empty"
    print(f"CREW STATUS {iso(now())[:16].replace('T', ' ')}  {len(open_)} open  ({summary})")
    for t in open_:
        print(fmt_task_line(t, an["flags"].get(t["id"], [])))
    if not open_:
        print("(no open tasks)")
    return 0


def cmd_sweep(args, L: Ledger) -> int:
    an = analyze(L)
    acts = an["actions"]
    if args.json:
        print(json.dumps({"now": iso(now()), "actions": acts}, indent=2))
    else:
        stamp = iso(now())[:16].replace("T", " ")
        if not acts:
            print(f"SWEEP {stamp}: nothing to act on.")
        else:
            print(f"SWEEP {stamp}: {len(acts)} thing(s) to act on now")
            label = {"escalation": "ANSWER", "review": "REVIEW", "unproven": "PROOF", "loop": "LOOP", "overdue": "OVERDUE",
                     "wait": "HUMAN", "stale": "STALE", "duplicate": "DUPLICATE", "spend": "SPEND"}
            for i, a in enumerate(acts, 1):
                print(f"{i}. {label.get(a['kind'], a['kind'].upper()):<9} {a['message']}")
                if a.get("command") and args.commands:
                    print(f"             -> {a['command']}")
    return 1 if (acts and args.exit_code) else 0


def cmd_children(args, L: Ledger) -> int:
    t = L.get(args.id)
    kids = L.children(t["id"])
    print(f"{t['id']} {t['title']} [{t['status']}]: {len(kids)} child task(s)")
    for c in kids:
        print(f"  {c['id']:<4} {c['status']:<13} {(c['assignee'] or '-'):<9} {c['title']}")
    return 0


def cmd_show(args, L: Ledger) -> int:
    t = L.get(args.id)
    print(json.dumps(t, indent=2, ensure_ascii=False))
    if args.events:
        for e in L.events(t["id"]):
            print(f"  {e['ts']} {e['type']:<16} {e.get('actor') or '-':<9} {e.get('text') or e.get('evidence') or ''}")
    return 0


# ---------------------------------------------------------------- CLI
def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--dir", default=None, help="ledger folder (default $CREW_DIR or ./.crew)")
    common.add_argument("--by", default=None, help="who is acting (default: the task's assignee, or the lead for lead commands)")

    p = argparse.ArgumentParser(
        prog="crew.py",
        description="File-based task ledger for a lead agent managing worker agents: add, start, note, handoff, "
                    "escalate, answer, wait, done (needs evidence), fail, status, sweep, children, spend.",
        epilog="Start with: crew.py init   then each round: crew.py sweep. "
               "Time values: ISO date/time or +90m / +2h / +1d. Exit codes: 0 ok, 2 refused/bad input, 3 brief gate failed, 4 no ledger.",
    )
    sub = p.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    def sp(name, help_, fn):
        s = sub.add_parser(name, parents=[common], help=help_, description=help_)
        s.set_defaults(fn=fn)
        return s

    s = sp("init", "create .crew/ in the current folder", cmd_init)
    s.add_argument("--force", action="store_true", help="reset an existing ledger")

    s = sp("add", "add a task", cmd_add)
    s.add_argument("--title", required=True)
    s.add_argument("--spec", default="", help="the brief text")
    s.add_argument("--spec-file", help="read the brief from a file (- for stdin)")
    s.add_argument("--assignee")
    s.add_argument("--parent", help="parent task id, e.g. T1")
    s.add_argument("--priority", choices=PRIORITIES, default="normal")
    s.add_argument("--deadline", help="ISO date/time or +2h / +1d")
    s.add_argument("--gate", action="store_true", help="run brief_check on the spec first; refuse (exit 3) if it fails")
    s.add_argument("--repo", help="with --gate: verify the brief's head commit against this git repo")

    s = sp("start", "worker picked the task up (counts as a session)", cmd_start)
    s.add_argument("id")

    s = sp("note", "add a note; --evidence marks real progress (output, commit, page seen)", cmd_note)
    s.add_argument("id")
    s.add_argument("text")
    s.add_argument("--evidence", help="command/output/URL/commit that proves progress")

    s = sp("handoff", "give a task to another agent (prints the parent's other children first)", cmd_handoff)
    s.add_argument("id")
    s.add_argument("--to", required=True)
    s.add_argument("--note")
    s.add_argument("--spec-file", help="replace the spec with this file")
    s.add_argument("--gate", action="store_true", help="run brief_check on the spec first")
    s.add_argument("--repo", help="with --gate: verify the head commit against this git repo")

    s = sp("escalate", "worker asks the lead a question", cmd_escalate)
    s.add_argument("id")
    s.add_argument("--question", required=True)

    s = sp("answer", "lead answers an escalation with a decision", cmd_answer)
    s.add_argument("id")
    s.add_argument("--decision", required=True)

    s = sp("wait", "park a task on a human or a date (not in progress)", cmd_wait)
    s.add_argument("id")
    s.add_argument("--on", required=True, help="who or what we wait for")
    s.add_argument("--reason", required=True)
    s.add_argument("--deadline", help="when to give up and fail it")

    s = sp("resume", "the human answered: reopen a waiting task", cmd_resume)
    s.add_argument("id")
    s.add_argument("--note")

    s = sp("done", "close a task: REFUSED without --evidence", cmd_done)
    s.add_argument("id")
    s.add_argument("--evidence", help='what proves it, e.g. "pytest -q: 14 passed" (a bare claim like "QA passed" is refused)')
    s.add_argument("--tests-edited", action="store_true", help="the change edited existing tests: lead must review first")
    s.add_argument("--tests-edited-reason", help="which tests/why")
    s.add_argument("--lead-approved", action="store_true", help="lead reviewed the edited tests")
    s.add_argument("--allow-open-children", action="store_true")

    s = sp("fail", "close a task as failed, with a plain reason", cmd_fail)
    s.add_argument("id")
    s.add_argument("--reason", required=True)

    s = sp("status", "one line per open task, with flags", cmd_status)
    s.add_argument("--assignee")
    s.add_argument("--json", action="store_true")

    s = sp("sweep", "print exactly what the lead must act on now", cmd_sweep)
    s.add_argument("--json", action="store_true")
    s.add_argument("--commands", action="store_true", help="also print the suggested command for each action")
    s.add_argument("--exit-code", action="store_true", help="exit 1 when there is anything to act on (for schedulers)")

    s = sp("children", "list a task's child tasks", cmd_children)
    s.add_argument("id")

    s = sp("show", "print one task (add --events for its history)", cmd_show)
    s.add_argument("id")
    s.add_argument("--events", action="store_true")

    s = sp("spend", "record or report spend per agent", cmd_spend)
    s.add_argument("agent", nargs="?")
    s.add_argument("usd", nargs="?", type=float)
    s.add_argument("--task")
    s.add_argument("--model")
    s.add_argument("--report", action="store_true")
    s.add_argument("--all", action="store_true", help="report all time, not just today")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    L = Ledger(args.dir or os.environ.get("CREW_DIR") or ".crew")
    try:
        if args.cmd != "init" and not L.exists():
            raise CrewError(f"no ledger at {L.dir}: run `crew.py init` first", 4)
        with locked(L.dir):
            if args.cmd != "init":
                L.load()
            else:
                if L.config_path.exists():
                    L.config.update(json.loads(L.config_path.read_text(encoding="utf-8")))
            rc = args.fn(args, L)
            if rc == 0 and args.cmd not in ("status", "sweep", "children", "show", "init"):
                L.save()
            return rc
    except CrewError as e:
        print(str(e), file=sys.stderr)
        return e.code
    except ValueError as e:
        print(f"bad input: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
