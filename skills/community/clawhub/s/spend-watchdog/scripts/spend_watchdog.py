#!/usr/bin/env python3
"""Spend Watchdog: find wasted AI-agent spend in session logs.

Reads Claude Code transcripts, Codex CLI sessions, or a generic JSONL export,
and writes a short report: tokens and estimated cost by model and by day, plus
the top waste findings, each with "what to change".

Privacy: runs fully offline. Prompt and response text is never stored or
printed. Tool inputs are reduced to a short hash on read, so the report only
shows tool names, counts, times, shortened session ids and a project folder name.
All dollar figures are ESTIMATES from list prices in references/pricing.json.

Python 3.9+ standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import statistics
import sys
from collections import defaultdict
from dataclasses import dataclass, field, asdict
from pathlib import Path

VERSION = "0.1.4"
MILLION = 1_000_000.0

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_PRICES = SKILL_DIR / "references" / "pricing.json"

EDIT_TOOLS = {"edit", "multiedit", "write", "notebookedit", "str_replace_editor",
              "str_replace_based_edit_tool", "apply_patch"}
# Tools whose repeated use is normal (polling, bookkeeping).
DEFAULT_IGNORE_TOOLS = {"taskoutput", "bashoutput", "todowrite", "wait", "sleep",
                        "taskupdate", "tasklist", "taskget", "process", "sessions_yield",
                        "sessions_list", "subagents", "agents_wait", "next_task", "heartbeat"}
SIMPLE_TOOLS = {"read", "ls", "grep", "glob", "cat", "find", "list", "view",
                "list_dir", "read_file", "search", "toolsearch"}
SIMPLE_BASH_FIRST = {"ls", "cat", "head", "tail", "grep", "rg", "find", "wc", "pwd",
                     "echo", "stat", "file", "which", "tree", "du", "df", "date"}
SIMPLE_GIT = {"status", "diff", "log", "show", "branch", "ls-files", "rev-parse"}


# --------------------------------------------------------------------------- settings

@dataclass
class Settings:
    loop_min: int = 3                # same normalized tool input this many times
    retry_min: int = 2               # repeats after an errored identical call
    edit_revert_min: int = 2         # edits that undo an earlier edit on one file
    edit_churn_min: int = 10         # same file edited this many times
    cache_run_min: int = 4           # consecutive turns with a rebuilt cache
    cache_min_write: int = 20000     # cache_creation tokens for a turn to count
    cache_max_read_ratio: float = 0.2
    cache_ttl_sec: int = 270         # a gap longer than this is a normal cache expiry
    small_out_tokens: int = 400      # "tiny output"
    small_work_min_turns: int = 10
    min_price_ratio: float = 4.0     # expensive model must cost >= this x the cheap tier
    runaway_factor: float = 5.0
    runaway_min_sessions: int = 5
    runaway_min_cost: float = 2.0
    runaway_min_turns: int = 200
    runaway_baseline_min_turns: int = 5
    bloat_min_turns: int = 30
    bloat_growth: float = 3.0
    bloat_min_ctx: int = 150000
    bloat_free_ctx: int = 100000     # context below this is not counted as waste
    min_waste_usd: float = 0.25      # hide findings that waste less (when price is known)
    ignore_tools: set = field(default_factory=lambda: set(DEFAULT_IGNORE_TOOLS))


# --------------------------------------------------------------------------- data model

class Turn:
    __slots__ = ("session", "project", "ts", "model", "inp", "out", "cw", "cw1h", "cr",
                 "calls", "source", "msg_id")

    def __init__(self, session, project, ts, model, inp, out, cw, cr, source,
                 cw1h=0, msg_id=None):
        self.session = session
        self.project = project
        self.ts = ts
        self.model = model
        self.inp = inp
        self.out = out
        self.cw = cw
        self.cw1h = cw1h
        self.cr = cr
        self.calls = []   # list of Call
        self.source = source
        self.msg_id = msg_id

    @property
    def ctx(self):
        return self.inp + self.cw + self.cr

    @property
    def total(self):
        return self.inp + self.out + self.cw + self.cr


class Call:
    __slots__ = ("id", "name", "key", "simple", "edit")

    def __init__(self, id_, name, key, simple=False, edit=None):
        self.id = id_
        self.name = name
        self.key = key        # short hash of the normalized input, or None if unknown
        self.simple = simple  # a cheap read-only lookup
        self.edit = edit      # (path_hash, old_hash, new_hash) for edit tools


@dataclass
class Finding:
    kind: str
    session: str
    project: str
    first_ts: str
    last_ts: str
    evidence: str
    waste_usd: object   # float or None (unknown price)
    waste_tokens: int
    fix: str


# --------------------------------------------------------------------------- helpers

def h(text):
    return hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()[:10]


def parse_ts(value):
    """ISO-8601 string or epoch number -> aware UTC datetime, or None."""
    if value is None:
        return None
    try:
        if isinstance(value, (int, float)):
            v = float(value)
            if v > 1e12:
                v /= 1000.0
            return dt.datetime.fromtimestamp(v, tz=dt.timezone.utc)
        s = str(value).strip()
        if not s:
            return None
        if re.fullmatch(r"\d+(\.\d+)?", s):
            return parse_ts(float(s))
        s = s.replace("Z", "+00:00").replace("z", "+00:00")
        m = re.match(r"^(.*?\.\d{1,6})\d*(.*)$", s)
        if m:  # trim >6 fractional digits, pad to 6 for old Pythons
            head, tail = m.group(1), m.group(2)
            base, frac = head.split(".")
            s = base + "." + frac.ljust(6, "0") + tail
        d = dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(dt.timezone.utc)
    except Exception:
        return None


def to_int(v):
    try:
        if isinstance(v, bool):
            return 0
        return max(0, int(v))
    except Exception:
        return 0


def norm_model(name):
    n = (name or "").strip().lower()
    if "/" in n:
        n = n.rsplit("/", 1)[1]
    return n


def normalize_input(name, inp):
    """Stable short hash of a tool input. Content is never kept."""
    try:
        if isinstance(inp, dict):
            drop = {"description", "timeout", "run_in_background", "id", "tool_use_id"}
            inp = {k: v for k, v in inp.items() if k not in drop}
        text = json.dumps(inp, sort_keys=True, default=str, ensure_ascii=False)
    except Exception:
        text = str(inp)
    text = re.sub(r"\s+", " ", text).strip()
    return h(name.lower() + "|" + text)


def is_simple_call(name, inp):
    n = (name or "").lower()
    n = n.rsplit("__", 1)[-1]
    if n in SIMPLE_TOOLS:
        return True
    if n in ("bash", "exec", "shell", "run_command", "local_shell"):
        cmd = ""
        if isinstance(inp, dict):
            cmd = inp.get("command") or inp.get("cmd") or ""
            if isinstance(cmd, list):
                cmd = " ".join(str(c) for c in cmd)
        if not isinstance(cmd, str):
            return False
        cmd = cmd.strip()
        if not cmd or re.search(r"[>;&`$]|\|\s*(tee|sh|bash|xargs)|&&|\bsed\s+-i", cmd):
            return False
        parts = cmd.split()
        first = os.path.basename(parts[0])
        if first == "git":
            return len(parts) > 1 and parts[1] in SIMPLE_GIT
        return first in SIMPLE_BASH_FIRST
    return False


def edit_info(name, inp):
    n = (name or "").lower().rsplit("__", 1)[-1]
    if n not in EDIT_TOOLS or not isinstance(inp, dict):
        return None
    path = inp.get("file_path") or inp.get("path") or inp.get("notebook_path")
    if not isinstance(path, str) or not path:
        return None
    old = inp.get("old_string")
    new = inp.get("new_string")
    if new is None:
        new = inp.get("content")
    return (h(path),
            h(old) if isinstance(old, str) and old else None,
            h(new) if isinstance(new, str) else None)


# --------------------------------------------------------------------------- pricing

class Pricing:
    def __init__(self, data):
        self.prices_as_of = data.get("prices_as_of", "unknown")
        self.note = data.get("_note", "")
        self.models = {k.lower(): v for k, v in data.get("models", {}).items()}
        self.downgrade = data.get("downgrade_to", {})
        self._keys = sorted(self.models, key=len, reverse=True)
        self._cache = {}

    @classmethod
    def load(cls, path=None, override=None):
        data = json.loads(Path(path or DEFAULT_PRICES).read_text())
        if override:
            extra = json.loads(Path(override).read_text())
            data.setdefault("models", {}).update(extra.get("models", extra if "models" not in extra else {}))
            for k in ("prices_as_of", "downgrade_to"):
                if k in extra:
                    data[k] = extra[k]
        return cls(data)

    def lookup(self, model):
        n = norm_model(model)
        if n in self._cache:
            return self._cache[n]
        found = None
        for k in self._keys:
            if n.startswith(k):
                found = self.models[k]
                break
        self._cache[n] = found
        return found

    @staticmethod
    def cost_tokens(p, inp, out, cw, cr, cw1h=0):
        cw5 = max(0, cw - cw1h)
        w1h = p.get("cache_write_1h", p["input"] * 2.0)
        return (inp * p["input"] + out * p["output"] + cw5 * p.get("cache_write", p["input"])
                + cw1h * w1h + cr * p.get("cache_read", p["input"])) / MILLION

    def turn_cost(self, t):
        p = self.lookup(t.model)
        if not p:
            return None
        return self.cost_tokens(p, t.inp, t.out, t.cw, t.cr, t.cw1h)

    def cheap_for(self, model):
        p = self.lookup(model)
        if not p:
            return None
        key = self.downgrade.get(p.get("vendor"))
        return self.models.get((key or "").lower())


# --------------------------------------------------------------------------- parsers

class Parsed:
    def __init__(self):
        self.turns = {}      # dedupe key -> Turn
        self.order = []      # turns in discovery order
        self.results = {}    # tool call id -> is_error
        self.skipped = 0
        self.files = 0
        self.notes = []

    def add(self, key, turn):
        if key is not None:
            old = self.turns.get(key)
            if old is not None:
                old.inp = max(old.inp, turn.inp)
                old.out = max(old.out, turn.out)
                old.cw = max(old.cw, turn.cw)
                old.cw1h = max(old.cw1h, turn.cw1h)
                old.cr = max(old.cr, turn.cr)
                have = {c.id for c in old.calls}
                old.calls.extend(c for c in turn.calls if c.id not in have)
                return old
            self.turns[key] = turn
        self.order.append(turn)
        return turn


_HOME_PREFIX = re.compile(r"^-(?:Users|home)-[^-]+(?:-|$)")


def clean_project_name(name):
    """Claude folder names encode the path ("-Users-alice-code-shop"): drop the
    "-Users-<name>-" / "-home-<name>-" prefix so reports don't show a username."""
    stripped = _HOME_PREFIX.sub("", name, count=1)
    return (stripped or "home")[:48]


def project_from_claude_path(path):
    parts = path.parts
    if "projects" in parts:
        i = len(parts) - 1 - parts[::-1].index("projects")
        if i + 1 < len(parts) - 1:
            return clean_project_name(parts[i + 1])
    return clean_project_name(path.parent.name)


def parse_claude_line(o, ctx, out):
    typ = o.get("type")
    msg = o.get("message")
    if not isinstance(msg, dict):
        return False
    if typ == "assistant":
        usage = msg.get("usage")
        model = msg.get("model")
        if not isinstance(usage, dict) or not isinstance(model, str) or model.startswith("<"):
            return True
        ts = parse_ts(o.get("timestamp"))
        if ts is None:
            return True
        sid = str(o.get("sessionId") or ctx["stem"])
        if ctx["sub"]:
            sid = sid + ":" + ctx["sub"]
        elif o.get("isSidechain"):
            sid = sid + ":side"
        cc = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else {}
        cw = to_int(usage.get("cache_creation_input_tokens"))
        cw1h = min(cw, to_int(cc.get("ephemeral_1h_input_tokens")))
        t = Turn(sid, ctx["project"], ts, model, to_int(usage.get("input_tokens")),
                 to_int(usage.get("output_tokens")), cw, to_int(usage.get("cache_read_input_tokens")),
                 "claude", cw1h=cw1h, msg_id=msg.get("id"))
        content = msg.get("content")
        if isinstance(content, list):
            for b in content:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    name = str(b.get("name") or "tool")
                    inp = b.get("input")
                    t.calls.append(Call(b.get("id") or h(name + str(len(t.calls)) + str(ts)), name,
                                        normalize_input(name, inp), is_simple_call(name, inp),
                                        edit_info(name, inp)))
        key = msg.get("id") or o.get("uuid")
        key = ("c", key) if key else None
        out.add(key, t)
        return True
    if typ == "user":
        content = msg.get("content")
        if isinstance(content, list):
            for b in content:
                if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id"):
                    out.results[b["tool_use_id"]] = bool(b.get("is_error"))
        return True
    return False


def parse_codex_line(o, ctx, out):
    p = o.get("payload")
    if not isinstance(p, dict):
        return False
    typ = o.get("type")
    pt = p.get("type")
    st = ctx.setdefault("codex", {"model": None, "pending": [], "last_total": None,
                                  "session": ctx["stem"], "project": ctx["project"]})
    if typ == "session_meta":
        st["session"] = str(p.get("id") or ctx["stem"])
        cwd = p.get("cwd")
        if isinstance(cwd, str) and cwd:
            st["project"] = os.path.basename(cwd.rstrip("/"))[:48] or ctx["project"]
        if isinstance(p.get("model"), str):
            st["model"] = p["model"]
        return True
    if typ == "turn_context":
        if isinstance(p.get("model"), str):
            st["model"] = p["model"]
        cwd = p.get("cwd")
        if isinstance(cwd, str) and cwd and st["project"] == ctx["project"]:
            st["project"] = os.path.basename(cwd.rstrip("/"))[:48] or st["project"]
        return True
    if typ == "response_item":
        if pt in ("function_call", "custom_tool_call", "local_shell_call"):
            name = str(p.get("name") or ("shell" if pt == "local_shell_call" else "tool"))
            args = p.get("arguments")
            if args is None:
                args = p.get("input") if p.get("input") is not None else p.get("action")
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    pass
            cid = str(p.get("call_id") or p.get("id") or h(name + str(len(st["pending"]))))
            st["pending"].append(Call(cid, name, normalize_input(name, args),
                                      is_simple_call(name, args), edit_info(name, args)))
            return True
        if pt in ("function_call_output", "custom_tool_call_output"):
            cid = p.get("call_id")
            outp = p.get("output")
            err = None
            if isinstance(outp, str) and outp.startswith("{"):
                try:
                    meta = json.loads(outp).get("metadata", {})
                    if isinstance(meta, dict) and "exit_code" in meta:
                        err = meta["exit_code"] != 0
                except Exception:
                    pass
            if cid and err is not None:
                out.results[str(cid)] = err
            return True
        return True
    if typ == "event_msg" and pt == "token_count":
        info = p.get("info")
        if not isinstance(info, dict):
            return True
        last = info.get("last_token_usage")
        tot = info.get("total_token_usage")
        if not isinstance(last, dict):
            return True
        marker = json.dumps(tot, sort_keys=True) if isinstance(tot, dict) else None
        if marker is not None and marker == st["last_total"]:
            return True   # repeated event
        st["last_total"] = marker
        ts = parse_ts(o.get("timestamp"))
        if ts is None or not st["model"]:
            st["pending"] = []
            return True
        cached = to_int(last.get("cached_input_tokens"))
        inp_all = to_int(last.get("input_tokens"))
        t = Turn(st["session"], st["project"], ts, st["model"], max(0, inp_all - cached),
                 to_int(last.get("output_tokens")), to_int(last.get("cache_write_input_tokens")),
                 cached, "codex")
        t.calls = st["pending"]
        st["pending"] = []
        out.add(None, t)
        return True
    return typ in ("event_msg", "world_state")


def parse_generic_line(o, ctx, out):
    if not (("model" in o) and any(k in o for k in ("input_tokens", "output_tokens"))):
        return False
    ts = parse_ts(o.get("timestamp", o.get("time", o.get("ts"))))
    model = o.get("model")
    if ts is None or not isinstance(model, str):
        return True
    sid = str(o.get("session") or o.get("session_id") or ctx["stem"])
    t = Turn(sid, str(o.get("project") or ctx["project"])[:48], ts, model,
             to_int(o.get("input_tokens")), to_int(o.get("output_tokens")),
             to_int(o.get("cache_write_tokens")), to_int(o.get("cache_read_tokens")), "generic")
    tool = o.get("tool")
    if isinstance(tool, str) and tool:
        tin = o.get("tool_input")
        key = normalize_input(tool, tin) if tin is not None else None
        cid = "g%s-%d" % (h(sid), len(out.order))
        edit = edit_info(tool, tin) if isinstance(tin, dict) else None
        t.calls.append(Call(cid, tool, key, is_simple_call(tool, tin) if tin is not None
                            else tool.lower() in SIMPLE_TOOLS, edit))
        if "is_error" in o:
            out.results[cid] = bool(o.get("is_error"))
    out.add(None, t)
    return True


def parse_file(path, out, since_utc=None):
    ctx = {"stem": path.stem, "project": project_from_claude_path(path),
           "sub": path.stem if "subagents" in path.parts else None}
    out.files += 1
    try:
        fh = open(path, "r", encoding="utf-8", errors="replace")
    except OSError:
        out.skipped += 1
        return
    with fh:
        for line in fh:
            if len(line) < 20 or line[0] != "{":
                out.skipped += 1
                continue
            # cheap pre-filter: avoid json-parsing huge irrelevant lines
            if ('"assistant"' not in line and '"tool_result"' not in line
                    and '"token_count"' not in line and '"function_call' not in line
                    and '"custom_tool_call' not in line and '"local_shell_call"' not in line
                    and '"turn_context"' not in line and '"session_meta"' not in line
                    and '"input_tokens"' not in line):
                continue
            try:
                o = json.loads(line)
            except Exception:
                out.skipped += 1
                continue
            if not isinstance(o, dict):
                out.skipped += 1
                continue
            try:
                ok = (parse_claude_line(o, ctx, out) if "message" in o
                      else parse_codex_line(o, ctx, out) if "payload" in o
                      else parse_generic_line(o, ctx, out))
            except Exception:
                ok = False
            if not ok:
                out.skipped += 1


def discover(paths, since_utc):
    files = []
    cutoff = since_utc.timestamp() - 86400 if since_utc else 0
    for p in paths:
        p = Path(p).expanduser()
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            for f in p.rglob("*.jsonl"):
                try:
                    if f.stat().st_mtime >= cutoff:
                        files.append(f)
                except OSError:
                    pass
    return sorted(set(files))


def default_paths():
    cands = []
    cfg = os.environ.get("CLAUDE_CONFIG_DIR")
    if cfg:
        cands.append(Path(cfg).expanduser() / "projects")
    cands += [Path.home() / ".claude" / "projects", Path.home() / ".codex" / "sessions"]
    return [c for c in cands if c.is_dir()]


# --------------------------------------------------------------------------- analysis

def short(sid):
    return re.sub(r"[^A-Za-z0-9]", "", sid.split(":")[0])[:8] + (
        "+" + sid.split(":", 1)[1][:6] if ":" in sid else "")


def fmt_ts(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%d %H:%MZ")


class Analysis:
    def __init__(self, turns, results, pricing, cfg):
        self.turns = turns
        self.results = results
        self.pricing = pricing
        self.cfg = cfg
        self.cost = {}
        for t in turns:
            self.cost[id(t)] = pricing.turn_cost(t)
        self.sessions = defaultdict(list)
        for t in turns:
            self.sessions[t.session].append(t)
        for v in self.sessions.values():
            v.sort(key=lambda x: x.ts)

    def tc(self, t):
        return self.cost.get(id(t))

    def session_cost(self, turns):
        known = [self.tc(t) for t in turns if self.tc(t) is not None]
        return sum(known) if known else None

    def mk(self, kind, turns, evidence, waste, waste_tokens, fix):
        return Finding(kind, short(turns[0].session), turns[0].project,
                       fmt_ts(min(t.ts for t in turns)), fmt_ts(max(t.ts for t in turns)),
                       evidence, None if waste is None else round(waste, 4), int(waste_tokens), fix)

    @staticmethod
    def sum_waste(parts):
        known = [p for p in parts if p is not None]
        return sum(known) if known else None

    # ---- detectors
    def loops_and_retries(self, sid, turns):
        cfg = self.cfg
        by_key = defaultdict(list)   # key -> [(turn, call)]
        for t in turns:
            for c in t.calls:
                if c.key is None or c.name.lower().rsplit("__", 1)[-1] in cfg.ignore_tools:
                    continue
                by_key[(c.name, c.key)].append((t, c))
        out = []
        for (name, key), items in by_key.items():
            n = len(items)
            retries = []
            for i in range(1, n):
                prev = items[i - 1][1]
                if self.results.get(prev.id) is True:
                    retries.append(items[i])
            if len(retries) >= cfg.retry_min:
                parts = [(self.tc(t) / max(1, len(t.calls))) if self.tc(t) is not None else None
                         for t, _ in retries]
                tok = sum(t.total // max(1, len(t.calls)) for t, _ in retries)
                out.append(self.mk(
                    "retry-after-error", [t for t, _ in items],
                    "`%s` was re-run with the same input %d times right after it returned an error "
                    "(%d calls in total)." % (name, len(retries), n),
                    self.sum_waste(parts), tok,
                    "After an error, read it and change something before re-running. In your agent "
                    "instructions add: \"If a command fails, do not repeat it unchanged; diagnose first, "
                    "and stop after 2 failed attempts and ask.\""))
            elif n >= cfg.loop_min:
                rep = items[1:]
                parts = [(self.tc(t) / max(1, len(t.calls))) if self.tc(t) is not None else None
                         for t, _ in rep]
                tok = sum(t.total // max(1, len(t.calls)) for t, _ in rep)
                out.append(self.mk(
                    "loop", [t for t, _ in items],
                    "`%s` was called %d times with the same input in one session." % (name, n),
                    self.sum_waste(parts), tok,
                    "Keep the result instead of re-running. If it is a polling loop, add a limit; if the "
                    "agent forgot the result, save it to a notes file or compact earlier."))
        # edits going back and forth on one file
        edits = defaultdict(list)
        for t in turns:
            for c in t.calls:
                if c.edit:
                    edits[c.edit[0]].append((t, c))
        for path_hash, items in edits.items():
            reverts = 0
            seen_old, seen_new = [], []
            for _, c in items:
                _, old, new = c.edit
                if new is not None and new in seen_old and old is not None and new != old:
                    reverts += 1
                seen_old.append(old)
                seen_new.append(new)
            n = len(items)
            if reverts >= self.cfg.edit_revert_min or n >= self.cfg.edit_churn_min:
                rep = items[1:]
                parts = [(self.tc(t) / max(1, len(t.calls))) if self.tc(t) is not None else None
                         for t, _ in rep]
                tok = sum(t.total // max(1, len(t.calls)) for t, _ in rep)
                what = ("%d edits undid an earlier edit" % reverts) if reverts >= self.cfg.edit_revert_min \
                    else "edited %d times" % n
                out.append(self.mk(
                    "loop", [t for t, _ in items],
                    "One file (id %s, path hidden) was %s; %d edits in total." % (path_hash[:6], what, n),
                    self.sum_waste(parts), tok,
                    "The agent is flip-flopping. Tell it to write down the goal and the failing check, "
                    "change one thing at a time, and run the test between edits. If it keeps going, "
                    "stop and re-plan."))
        return out

    def cache_misses(self, sid, turns):
        cfg = self.cfg
        out = []
        run = []
        prev = None

        def flush():
            if len(run) >= cfg.cache_run_min:
                parts = []
                tok = 0
                for t in run[1:]:
                    p = self.pricing.lookup(t.model)
                    tok += t.cw
                    parts.append(None if not p else t.cw * (p.get("cache_write", p["input"])
                                                            - p.get("cache_read", p["input"])) / MILLION)
                out.append(self.mk(
                    "cache-miss", run,
                    "%d turns in a row rebuilt most of the prompt cache (about %s tokens written per turn, "
                    "almost nothing read back)." % (len(run), "{:,}".format(
                        int(statistics.mean(t.cw for t in run)))),
                    self.sum_waste(parts), tok,
                    "Something at the START of the prompt changes every turn (a timestamp, a rotating tool "
                    "list, an edited CLAUDE.md, a model or effort switch). Keep the prefix stable and put "
                    "changing text at the end."))

        for t in turns:
            miss = (t.cw >= cfg.cache_min_write
                    and t.cr < cfg.cache_max_read_ratio * (t.cr + t.cw)
                    and (prev is None or (t.ts - prev.ts).total_seconds() <= cfg.cache_ttl_sec))
            if miss and (not run or run[-1] is prev):
                run.append(t)
            else:
                flush()
                run = [t] if miss else []
            prev = t
        flush()
        return out

    def small_work(self, sid, turns):
        cfg = self.cfg
        groups = defaultdict(list)
        for t in turns:
            if t.calls and t.out <= cfg.small_out_tokens and all(c.simple for c in t.calls):
                groups[t.model].append(t)
        out = []
        for model, ts in groups.items():
            p = self.pricing.lookup(model)
            cheap = self.pricing.cheap_for(model)
            if not p or not cheap or len(ts) < cfg.small_work_min_turns:
                continue
            if p["input"] < cfg.min_price_ratio * cheap["input"]:
                continue
            saved = 0.0
            tok = 0
            for t in ts:
                saved += self.tc(t) - Pricing.cost_tokens(cheap, t.inp, t.out, t.cw, t.cr, t.cw1h)
                tok += t.total
            names = defaultdict(int)
            for t in ts:
                for c in t.calls:
                    names[c.name] += 1
            top = ", ".join("%s x%d" % kv for kv in sorted(names.items(), key=lambda kv: -kv[1])[:3])
            out.append(self.mk(
                "big-model-small-work", ts,
                "%d turns on `%s` produced under %d output tokens and only ran simple lookups (%s)."
                % (len(ts), norm_model(model), cfg.small_out_tokens, top),
                saved, tok,
                "Send search and read-only exploration to a small-model helper (a Haiku/mini/flash class "
                "subagent) and keep the big model for the plan and the final edit. Switching models inside "
                "one session rebuilds the cache, so delegate instead of switching."))
        return out

    def bloat(self, sid, turns):
        cfg = self.cfg
        if len(turns) < cfg.bloat_min_turns:
            return []
        segs, cur = [], [turns[0]]
        for t in turns[1:]:
            if t.ctx < 0.5 * cur[-1].ctx:
                segs.append(cur)
                cur = [t]
            else:
                cur.append(t)
        segs.append(cur)
        out = []
        for seg in segs:
            if len(seg) < cfg.bloat_min_turns:
                continue
            q = max(1, len(seg) // 4)
            q1 = statistics.median(t.ctx for t in seg[:q])
            q4 = statistics.median(t.ctx for t in seg[-q:])
            ups = sum(1 for a, b in zip(seg, seg[1:]) if b.ctx >= a.ctx)
            if q4 < cfg.bloat_min_ctx or q4 < cfg.bloat_growth * max(1, q1) or ups < 0.6 * (len(seg) - 1):
                continue
            parts, tok = [], 0
            for t in seg:
                excess = max(0, t.ctx - cfg.bloat_free_ctx)
                tok += excess
                p = self.pricing.lookup(t.model)
                parts.append(None if not p else excess * p.get("cache_read", p["input"]) / MILLION)
            out.append(self.mk(
                "bloated-context", seg,
                "Context grew from about %s to %s tokens per turn over %d turns without a reset."
                % ("{:,}".format(int(q1)), "{:,}".format(int(q4)), len(seg)),
                self.sum_waste(parts), tok,
                "Compact or start a fresh session at a natural break (about %dk tokens). Send big file "
                "reads and searches to a subagent so they do not stay in the main context, and trim "
                "command output with head/grep." % (cfg.bloat_free_ctx // 1000)))
        return out

    def runaway(self):
        cfg = self.cfg
        rows = [(sid, ts, self.session_cost(ts)) for sid, ts in self.sessions.items()]
        if len(rows) < cfg.runaway_min_sessions:
            return []
        # Baseline = "normal" sessions: ignore tiny ones (a few turns), which would drag the median to ~0.
        real = [r for r in rows if len(r[1]) >= cfg.runaway_baseline_min_turns] or rows
        med_turns = statistics.median(len(ts) for _, ts, _ in real)
        costs = [c for _, _, c in real if c is not None]
        med_cost = statistics.median(costs) if costs else None
        # Only the heaviest few percent of sessions can be "runaway", however low the median is.
        all_costs = sorted(c for _, _, c in rows if c is not None)
        p95 = all_costs[int(0.95 * (len(all_costs) - 1))] if all_costs else None
        all_turns = sorted(len(ts) for _, ts, _ in rows)
        p95_turns = all_turns[int(0.95 * (len(all_turns) - 1))]
        out = []
        for sid, ts, c in rows:
            by_cost = (c is not None and med_cost and c >= cfg.runaway_factor * med_cost
                       and c >= cfg.runaway_min_cost and c >= p95)
            by_turns = (len(ts) >= cfg.runaway_factor * max(1, med_turns)
                        and len(ts) >= cfg.runaway_min_turns and len(ts) >= p95_turns)
            if not (by_cost or by_turns):
                continue
            why = []
            if by_cost:
                why.append("cost about $%.2f vs a typical session of $%.2f" % (c, med_cost))
            if by_turns:
                why.append("%d turns vs a typical %d" % (len(ts), med_turns))
            waste = max(0.0, c - 3 * med_cost) if (by_cost and med_cost is not None) else None
            tok = sum(t.total for t in ts)
            out.append(self.mk(
                "runaway-session", ts, "This session ran far longer than your usual: " + "; ".join(why) + ".",
                waste, tok,
                "Split big jobs into separate, smaller tasks with a clear done-check, and set a turn or "
                "budget cap. Check this session for loops or bloated context (see the other findings)."))
        return out

    def findings(self):
        found = []
        for sid, ts in self.sessions.items():
            found += self.loops_and_retries(sid, ts)
            found += self.cache_misses(sid, ts)
            found += self.small_work(sid, ts)
            found += self.bloat(sid, ts)
        # A runaway session is usually explained by loops or bloat in the same session:
        # only report the part those findings do not already account for.
        explained = defaultdict(float)
        has_other = set()
        for f in found:
            has_other.add(f.session)
            explained[f.session] += f.waste_usd or 0.0
        for f in self.runaway():
            if f.session in has_other and f.waste_usd is not None:
                net = f.waste_usd - explained[f.session]
                if net < self.cfg.min_waste_usd:
                    continue
                f.waste_usd = round(net, 4)
                f.evidence += " (waste already counted in the findings for this session is excluded)"
            found.append(f)
        keep = [f for f in found if f.waste_usd is None or f.waste_usd >= self.cfg.min_waste_usd]
        keep = [f for f in keep if f.kind != "runaway-session"] + sorted(
            [f for f in keep if f.kind == "runaway-session"], key=lambda f: -(f.waste_usd or 0))
        # priced findings first (largest waste first); unknown-price ones follow, by tokens
        keep.sort(key=lambda f: (f.kind == "runaway-session", f.waste_usd is None,
                                 -(f.waste_usd or 0), -f.waste_tokens))
        return keep

    # ---- tables
    def table(self, keyf):
        rows = defaultdict(lambda: {"turns": 0, "input": 0, "cache_write": 0, "cache_read": 0,
                                    "output": 0, "usd": 0.0, "unknown_tokens": 0})
        for t in self.turns:
            r = rows[keyf(t)]
            r["turns"] += 1
            r["input"] += t.inp
            r["cache_write"] += t.cw
            r["cache_read"] += t.cr
            r["output"] += t.out
            c = self.tc(t)
            if c is None:
                r["unknown_tokens"] += t.total
            else:
                r["usd"] += c
        for r in rows.values():
            r["usd"] = round(r["usd"], 4)
            r["total_tokens"] = r["input"] + r["cache_write"] + r["cache_read"] + r["output"]
        return rows


def build_data(an, tz, period, sources, files, skipped):
    by_model = an.table(lambda t: norm_model(t.model))
    by_day = an.table(lambda t: t.ts.astimezone(tz).strftime("%Y-%m-%d"))
    by_project = an.table(lambda t: t.project)
    findings = an.findings()
    sess = []
    for sid, ts in an.sessions.items():
        sess.append({"session": short(sid), "project": ts[0].project, "turns": len(ts),
                     "usd": None if an.session_cost(ts) is None else round(an.session_cost(ts), 4),
                     "tokens": sum(t.total for t in ts), "start": fmt_ts(ts[0].ts)})
    sess.sort(key=lambda s: -(s["usd"] or 0))
    total = {k: sum(r[k] for r in by_model.values()) for k in
             ("turns", "input", "cache_write", "cache_read", "output", "total_tokens", "unknown_tokens")}
    total["usd"] = round(sum(r["usd"] for r in by_model.values()), 4)
    known = [f.waste_usd for f in findings if f.waste_usd is not None and f.kind != "runaway-session"]
    unpriced_models = sorted(m for m, r in by_model.items() if r["unknown_tokens"])
    return {
        "tool": "istep-spend-watchdog", "version": VERSION,
        "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%MZ"),
        "period": period, "sources": sources, "files_scanned": files, "lines_skipped": skipped,
        "sessions": len(an.sessions), "prices_as_of": an.pricing.prices_as_of,
        "totals": total, "unpriced_models": unpriced_models,
        "flagged_waste_usd_upper_bound": round(sum(known), 4),
        "findings": [asdict(f) for f in findings],
        "by_model": dict(sorted(by_model.items(), key=lambda kv: -kv[1]["usd"])),
        "by_day": dict(sorted(by_day.items())),
        "by_project": dict(sorted(by_project.items(), key=lambda kv: -kv[1]["usd"])),
        "top_sessions": sess[:10],
    }


# --------------------------------------------------------------------------- report

def n(x):
    return "{:,}".format(int(x))


def usd(v, unknown_tokens=0):
    if unknown_tokens and not v:
        return "unknown price"
    s = "${:,.2f}".format(v) if v >= 0.01 or v == 0 else "$%.3f" % v
    return s + (" + unknown price" if unknown_tokens else "")


KIND_TITLE = {
    "loop": "Loop", "retry-after-error": "Retried a known error", "cache-miss": "Cache rebuilt every turn",
    "big-model-small-work": "Big model on small work", "runaway-session": "Runaway session",
    "bloated-context": "Bloated context",
}


def render_md(d, top=5, max_findings=15):
    L = []
    t = d["totals"]
    L.append("# Spend Watchdog report")
    L.append("")
    L.append("Period: %s. Sources: %s. %s sessions, %s turns, %s log files read." % (
        d["period"], ", ".join(d["sources"]) or "none", n(d["sessions"]), n(t["turns"]), n(d["files_scanned"])))
    L.append("")
    L.append("**All dollar figures are estimates** from public list prices (as of %s). Check current prices; "
             "your plan may bill differently (subscriptions, discounts)." % d["prices_as_of"])
    L.append("")
    L.append("## In short")
    L.append("")
    line = "- You used **%s tokens** for an estimated **%s**." % (n(t["total_tokens"]), usd(t["usd"]))
    if t["unknown_tokens"]:
        line += " (%s tokens are on models with no price: %s. Add them with --prices.)" % (
            n(t["unknown_tokens"]), ", ".join(d["unpriced_models"]))
    L.append(line)
    allf = d["findings"]
    fs = [f for f in allf if f["kind"] != "runaway-session"]
    runs = [f for f in allf if f["kind"] == "runaway-session"]
    if fs:
        L.append("- Found **%d waste findings**. Flagged waste is up to **%s** (findings can overlap, so do "
                 "not add them up)." % (len(fs), usd(d["flagged_waste_usd_upper_bound"])))
    else:
        L.append("- No waste patterns found at the current thresholds. Nice.")
    if runs:
        L.append("- **%d sessions** ran far above your normal size (listed after the findings)." % len(runs))
    L.append("")
    L.append("## Top %d findings" % min(top, len(fs)) if fs else "## Findings")
    L.append("")
    if not fs:
        L.append("Nothing flagged.")
    for i, f in enumerate(fs[:top], 1):
        w = "unknown price" if f["waste_usd"] is None else "about $%.2f" % f["waste_usd"]
        L.append("%d. **%s**: %s" % (i, KIND_TITLE.get(f["kind"], f["kind"]), f["evidence"]))
        L.append("   - Where: project `%s`, session `%s`, %s to %s." % (
            f["project"], f["session"], f["first_ts"], f["last_ts"]))
        L.append("   - Estimated waste: %s (%s tokens)." % (w, n(f["waste_tokens"])))
        L.append("   - What to change: %s" % f["fix"])
        L.append("")
    if len(fs) > top:
        L.append("### More findings")
        L.append("")
        L.append("| # | Type | Project | Session | Est. waste | Evidence |")
        L.append("|---|---|---|---|---|---|")
        for i, f in enumerate(fs[top:max_findings], top + 1):
            w = "unknown" if f["waste_usd"] is None else "$%.2f" % f["waste_usd"]
            L.append("| %d | %s | %s | %s | %s | %s |" % (
                i, KIND_TITLE.get(f["kind"], f["kind"]), f["project"], f["session"], w,
                f["evidence"].replace("|", "/")))
        if len(fs) > max_findings:
            L.append("")
            L.append("%d more findings are in the --json output." % (len(fs) - max_findings))
        L.append("")

    def table(title, rows, label, limit=None):
        L.append("## " + title)
        L.append("")
        L.append("| %s | Turns | Input | Cache write | Cache read | Output | Est. cost |" % label)
        L.append("|---|---:|---:|---:|---:|---:|---:|")
        items = list(rows.items())[:limit] if limit else list(rows.items())
        for k, r in items:
            L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                k, n(r["turns"]), n(r["input"]), n(r["cache_write"]), n(r["cache_read"]),
                n(r["output"]), usd(r["usd"], r["unknown_tokens"])))
        L.append("")

    if runs:
        L.append("## Sessions far above your normal")
        L.append("")
        L.append("Big is not always waste: check these for the patterns above. Waste figures here are what "
                 "is left after the findings above are subtracted.")
        L.append("")
        L.append("| Session | Project | When | Why flagged | Est. excess |")
        L.append("|---|---|---|---|---:|")
        for f in runs[:top]:
            why = f["evidence"].replace("This session ran far longer than your usual: ", "")
            why = why.split(" (waste already")[0].rstrip(".")
            L.append("| %s | %s | %s | %s | %s |" % (
                f["session"], f["project"], f["first_ts"], why.replace("|", "/"),
                "unknown" if f["waste_usd"] is None else "$%.2f" % f["waste_usd"]))
        if len(runs) > top:
            L.append("")
            L.append("%d more are in the --json output." % (len(runs) - top))
        L.append("")
        L.append("What to change: split big jobs into smaller tasks with a clear done-check, and set a turn "
                 "or budget cap.")
        L.append("")

    table("Spend by model", d["by_model"], "Model")
    table("Spend by day", d["by_day"], "Day")
    table("Spend by project (top 10)", d["by_project"], "Project", 10)
    L.append("## Most expensive sessions")
    L.append("")
    L.append("| Session | Project | Started | Turns | Tokens | Est. cost |")
    L.append("|---|---|---|---:|---:|---:|")
    for s in d["top_sessions"]:
        L.append("| %s | %s | %s | %s | %s | %s |" % (
            s["session"], s["project"], s["start"], n(s["turns"]), n(s["tokens"]),
            "unknown price" if s["usd"] is None else "$%.2f" % s["usd"]))
    L.append("")
    L.append("---")
    L.append("Nothing from your prompts, replies or files is in this report: only tool names, counts, "
             "times, shortened session ids and project folder names. Input tokens exclude cached tokens. "
             "Days are in %s." % d.get("tz_label", "your local time"))
    return "\n".join(L) + "\n"


def render_html(d, top=5):
    def e(x):
        return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(str(x)))

    t = d["totals"]
    fs = [f for f in d["findings"] if f["kind"] != "runaway-session"]
    css = ("body{font:15px/1.5 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#1c2330;background:#f5f7fb;"
           "margin:0;padding:28px}.w{max-width:980px;margin:auto;background:#fff;border-radius:14px;"
           "padding:30px 36px;box-shadow:0 2px 14px rgba(20,30,60,.08)}h1{margin:0 0 4px;font-size:26px}"
           "h2{margin:26px 0 10px;font-size:18px;border-bottom:1px solid #e6eaf2;padding-bottom:6px}"
           ".sub{color:#5b667a}.kpi{display:flex;gap:14px;margin:18px 0}.k{flex:1;background:#f0f4ff;"
           "border-radius:10px;padding:12px 16px}.k b{display:block;font-size:24px}"
           ".f{border-left:4px solid #e5484d;background:#fff6f6;border-radius:6px;padding:10px 14px;margin:10px 0}"
           ".f small{color:#5b667a;display:block}.fix{color:#0a6b3c}table{border-collapse:collapse;width:100%;"
           "font-size:13.5px}th,td{padding:6px 8px;border-bottom:1px solid #edf0f6;text-align:right}"
           "th:first-child,td:first-child{text-align:left}th{background:#f7f9fd}code{background:#eef1f7;padding:1px 5px;border-radius:4px;font-size:13px}"
           "")
    o = ["<!doctype html><meta charset=utf-8><title>Spend Watchdog report</title><style>%s</style>" % css,
         "<div class=w><h1>Spend Watchdog report</h1>",
         "<div class=sub>%s &middot; %s sessions &middot; %s turns &middot; estimates, list prices as of %s</div>"
         % (e(d["period"]), n(d["sessions"]), n(t["turns"]), e(d["prices_as_of"])),
         "<div class=kpi><div class=k><span class=sub>Tokens</span><b>%s</b></div>"
         "<div class=k><span class=sub>Estimated cost</span><b>%s</b></div>"
         "<div class=k><span class=sub>Flagged waste (up to)</span><b>%s</b></div></div>"
         % (n(t["total_tokens"]), e(usd(t["usd"])), e(usd(d["flagged_waste_usd_upper_bound"])))]
    o.append("<h2>Top %d findings</h2>" % min(top, len(fs)))
    for i, f in enumerate(fs[:top], 1):
        w = "unknown price" if f["waste_usd"] is None else "~$%.2f" % f["waste_usd"]
        o.append("<div class=f><b>%d. %s</b> &middot; %s<br>%s<small>project %s &middot; session %s &middot; %s "
                 "to %s</small><span class=fix>What to change: %s</span></div>" % (
                     i, e(KIND_TITLE.get(f["kind"], f["kind"])), e(w), e(f["evidence"]),
                     e(f["project"]), e(f["session"]), e(f["first_ts"]), e(f["last_ts"]), e(f["fix"])))

    def tbl(title, rows, label, limit=None):
        o.append("<h2>%s</h2><table><tr><th>%s<th>Turns<th>Input<th>Cache write<th>Cache read<th>Output"
                 "<th>Est. cost</tr>" % (e(title), e(label)))
        for k, r in list(rows.items())[:limit]:
            o.append("<tr><td>%s<td>%s<td>%s<td>%s<td>%s<td>%s<td>%s</tr>" % (
                e(k), n(r["turns"]), n(r["input"]), n(r["cache_write"]), n(r["cache_read"]),
                n(r["output"]), e(usd(r["usd"], r["unknown_tokens"]))))
        o.append("</table>")

    tbl("Spend by model", d["by_model"], "Model")
    tbl("Spend by day", d["by_day"], "Day")
    o.append("</div>")
    return "".join(o)


# --------------------------------------------------------------------------- main

def run(paths, since_utc, until_utc, pricing, cfg, tz, source_filter="all"):
    files = discover(paths, since_utc)
    parsed = Parsed()
    for f in files:
        parse_file(f, parsed, since_utc)
    turns = [t for t in parsed.order
             if (since_utc is None or t.ts >= since_utc) and (until_utc is None or t.ts < until_utc)
             and (source_filter == "all" or t.source == source_filter)]
    an = Analysis(turns, parsed.results, pricing, cfg)
    sources = sorted({t.source for t in turns})
    lo = since_utc.astimezone(tz).strftime("%Y-%m-%d") if since_utc else "start"
    hi = (until_utc.astimezone(tz) - dt.timedelta(seconds=1)).strftime("%Y-%m-%d") if until_utc \
        else dt.datetime.now(tz).strftime("%Y-%m-%d")
    d = build_data(an, tz, "%s to %s" % (lo, hi), sources, parsed.files, parsed.skipped)
    d["tz_label"] = "UTC" if tz == dt.timezone.utc else "your local time"
    return d


def build_parser():
    ap = argparse.ArgumentParser(
        prog="spend_watchdog.py",
        description="Find wasted AI-agent spend in session logs (Claude Code, Codex CLI, or generic JSONL). "
                    "Offline; never prints prompt or file content. Dollar figures are estimates.",
        epilog="Generic JSONL: one turn per line with timestamp, model, input_tokens, output_tokens; "
               "optional session, project, cache_read_tokens, cache_write_tokens, tool, tool_input, is_error.")
    ap.add_argument("--path", action="append", default=[],
                    help="file or folder of .jsonl logs (repeatable). Default: auto-detect "
                         "~/.claude/projects and ~/.codex/sessions")
    ap.add_argument("--days", type=int, default=7, help="look back this many days (default 7)")
    ap.add_argument("--since", help="start date YYYY-MM-DD (overrides --days)")
    ap.add_argument("--until", help="end date YYYY-MM-DD, inclusive")
    ap.add_argument("--source", choices=["all", "claude", "codex", "generic"], default="all")
    ap.add_argument("--out", default="report.md", help="markdown report path (default report.md; '-' = stdout)")
    ap.add_argument("--json", dest="json_out", help="also write the findings and tables as JSON")
    ap.add_argument("--html", dest="html_out", help="also write a standalone HTML report")
    ap.add_argument("--prices", help="JSON file that adds or overrides model prices")
    ap.add_argument("--utc", action="store_true", help="group days in UTC instead of local time")
    ap.add_argument("--top", type=int, default=5, help="findings shown in full (default 5)")
    ap.add_argument("--fail-over", type=float, metavar="USD",
                    help="exit 3 if flagged waste is above this many dollars (for CI or cron)")
    g = ap.add_argument_group("detector thresholds")
    g.add_argument("--loop-min", type=int, help="same tool input this many times (default 3)")
    g.add_argument("--retry-min", type=int, help="repeats after an error (default 2)")
    g.add_argument("--cache-run-min", type=int, help="consecutive cache-rebuild turns (default 4)")
    g.add_argument("--small-work-min-turns", type=int, help="turns before big-model-small-work flags (default 10)")
    g.add_argument("--runaway-factor", type=float, help="x the median session (default 5)")
    g.add_argument("--bloat-min-ctx", type=int, help="context tokens before bloat flags (default 150000)")
    g.add_argument("--min-waste", type=float, help="hide findings wasting less than this many USD (default 0.25)")
    ap.add_argument("--version", action="version", version="spend_watchdog " + VERSION)
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    cfg = Settings()
    for flag, attr in (("loop_min", "loop_min"), ("retry_min", "retry_min"),
                       ("cache_run_min", "cache_run_min"),
                       ("small_work_min_turns", "small_work_min_turns"),
                       ("runaway_factor", "runaway_factor"), ("bloat_min_ctx", "bloat_min_ctx"),
                       ("min_waste", "min_waste_usd")):
        v = getattr(args, flag)
        if v is not None:
            setattr(cfg, attr, v)
    tz = dt.timezone.utc if args.utc else (dt.datetime.now().astimezone().tzinfo or dt.timezone.utc)
    try:
        if args.since:
            since = dt.datetime.strptime(args.since, "%Y-%m-%d").replace(tzinfo=tz).astimezone(dt.timezone.utc)
        else:
            since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=max(1, args.days))
        until = None
        if args.until:
            until = (dt.datetime.strptime(args.until, "%Y-%m-%d").replace(tzinfo=tz)
                     + dt.timedelta(days=1)).astimezone(dt.timezone.utc)
        pricing = Pricing.load(override=args.prices)
    except (ValueError, OSError) as ex:
        print("error: %s" % ex, file=sys.stderr)
        return 2
    paths = args.path or [str(p) for p in default_paths()]
    if not paths:
        print("error: no logs found. Pass --path to a folder or file of .jsonl session logs "
              "(Claude Code keeps them in ~/.claude/projects).", file=sys.stderr)
        return 2
    d = run(paths, since, until, pricing, cfg, tz, args.source)
    if d["totals"]["turns"] == 0:
        print("error: no usable turns found in the chosen period (%s files read, %d lines skipped). "
              "Try --days 30 or --path." % (d["files_scanned"], d["lines_skipped"]), file=sys.stderr)
        return 2
    md = render_md(d, top=args.top)
    if args.out == "-":
        sys.stdout.write(md)
    else:
        Path(args.out).write_text(md)
        print("wrote %s" % args.out)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(d, indent=2))
        print("wrote %s" % args.json_out)
    if args.html_out:
        Path(args.html_out).write_text(render_html(d, top=args.top))
        print("wrote %s" % args.html_out)
    t = d["totals"]
    print("summary: %s tokens, est. %s, %d findings, flagged waste up to %s" % (
        n(t["total_tokens"]), usd(t["usd"], t["unknown_tokens"]), len(d["findings"]),
        usd(d["flagged_waste_usd_upper_bound"])))
    if args.fail_over is not None and d["flagged_waste_usd_upper_bound"] > args.fail_over:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
