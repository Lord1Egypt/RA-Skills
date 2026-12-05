"""
ledger_common.py - the ledger format, shared by ledger.py and auditor.py
=======================================================================

The ledger is one flat folder on the user's computer, ~/Boundary/ledger
(override with the CTL_LEDGER_DIR environment variable):
  - dated, append-only files named time-then-role, such as
    2026-11-18_1530_ledger.md (written by ledger.py) and
    2026-11-18_1604_auditor.md (written by auditor.py). Old files are never edited.
  - LIVE.md: one status line per active directive. The only file ever rewritten.

Each file holds blocks:
  ## D-0042            a directive: author, type, what, why, checks, due, expiry, authority, ...
  ## VERDICT D-0042    an auditor verdict: confirmed, stale, contradicted or unverifiable
  ## UPDATE D-0042     the ledger applying a verdict, closing or expiring a directive

The current state is rebuilt by replaying every file in order, so the dated
files stay the single source of truth. The clerical work (next ID, file names,
append-only writes, LIVE.md) is done in code, never by the model.

Usage (by the scripts that import this):
    python ledger.py <op> [args.json]
The arguments travel in a JSON file, so nothing the model writes becomes code.
Output: one line of JSON. Standard library only.
"""

import datetime
import json
import os
import re
import sys
from pathlib import Path


def _load_params():
    if len(sys.argv) < 2:
        return {}
    params = {}
    if len(sys.argv) > 2:
        # utf-8-sig: Windows editors and PowerShell often add a byte-order mark
        params = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))
        if not isinstance(params, dict):
            params = {}
    params["op"] = sys.argv[1]
    return params


P = _load_params()
LEDGER = Path(os.environ.get("CTL_LEDGER_DIR") or (Path.home() / "Boundary" / "ledger"))
TYPES = ["Event", "Done", "Waiting", "Promised", "Document", "Deadline"]
CHECKS = ["EVENT_EXISTS", "REPLY_RECEIVED", "NOT_SUPERSEDED", "FILE_EXISTS", "SENT_EXISTS"]
VERDICTS = ["confirmed", "stale", "contradicted", "unverifiable"]
DEFAULT_DAYS = {"Event": 7, "Done": 3, "Waiting": 7, "Promised": 7, "Document": 7, "Deadline": 7}
FIELDS = ["author", "type", "what", "why", "checks", "due", "expiry", "authority", "created", "supersedes", "source"]
UPDATABLE = ["status", "authority", "expiry", "last_checked", "last_verdict", "closed_reason"]
NOW = datetime.datetime.now().replace(microsecond=0)
TODAY = NOW.date()
STAMP = NOW.strftime("%Y-%m-%dT%H:%M")
DAY = datetime.timedelta(days=1)


def out(result):
    # ASCII-only JSON survives any Windows console encoding
    print(json.dumps(result, ensure_ascii=True))


def one_line(value):
    if isinstance(value, (list, tuple)):
        value = "; ".join(str(v) for v in value)
    return re.sub(r"\s+", " ", str(value if value is not None else "")).strip()


def parse_date(text):
    try:
        return datetime.date.fromisoformat(str(text).strip()[:10])
    except Exception:
        return None


def files_in_order():
    if not LEDGER.exists():
        return []
    files = [p for p in LEDGER.glob("*.md") if p.name != "LIVE.md"]
    return sorted(files, key=lambda p: (p.name[:15], p.stat().st_mtime_ns, p.name))


def blocks_of(path):
    blocks, current = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current = {"_header": line[3:].strip(), "_file": path.name}
            blocks.append(current)
        elif current is not None and ":" in line:
            key, _, value = line.partition(":")
            current[key.strip().lower()] = value.strip()
    return blocks


def replay():
    ds, max_id = {}, 0
    for path in files_in_order():
        for b in blocks_of(path):
            head = b["_header"].split()
            if len(head) == 1 and re.fullmatch(r"D-\d{4,}", head[0]):
                did = head[0]
                max_id = max(max_id, int(did[2:]))
                d = {k: b.get(k, "") for k in FIELDS}
                d.update({"id": did, "file": b["_file"], "status": "active", "last_checked": "",
                          "last_verdict": "", "closed_reason": "", "pending": [],
                          "history": ["written " + b.get("created", "")]})
                ds[did] = d
                old = d["supersedes"]
                if old in ds and ds[old]["status"] != "closed":
                    ds[old]["status"] = "closed"
                    ds[old]["closed_reason"] = "superseded by " + did
                    ds[old]["history"].append("superseded by " + did)
            elif len(head) == 2 and head[1] in ds and head[0] == "VERDICT":
                v = {k: b.get(k, "") for k in ("verdict", "evidence", "checks_run", "checked", "note")}
                v["file"] = b["_file"]
                ds[head[1]]["pending"].append(v)
                ds[head[1]]["history"].append("verdict %s %s" % (v["verdict"], v["checked"]))
            elif len(head) == 2 and head[1] in ds and head[0] == "UPDATE":
                d = ds[head[1]]
                for k in UPDATABLE:
                    if b.get(k):
                        d[k] = b[k]
                d["pending"] = []
                d["history"].append("update %s %s" % (b.get("status", ""), b.get("applied", "")))
    return ds, max_id


def view(d):
    v = {k: d.get(k, "") for k in ["id", "status", "author", "type", "what", "why", "checks", "due", "expiry",
                                     "authority", "created", "supersedes", "source", "last_checked",
                                     "last_verdict", "closed_reason", "file"]}
    exp, due = parse_date(d.get("expiry")), parse_date(d.get("due"))
    v["suspect"] = not d.get("why")
    v["expired"] = bool(exp and exp < TODAY and d.get("author") != "human")
    v["due_within_2_days"] = bool(due and due <= TODAY + 2 * DAY)
    v["pending_verdicts"] = d.get("pending", [])
    v["history"] = d.get("history", [])[-6:]
    return v


def new_file(role):
    LEDGER.mkdir(parents=True, exist_ok=True)
    stem = NOW.strftime("%Y-%m-%d_%H%M") + "_" + role
    path, n = LEDGER / (stem + ".md"), 2
    while path.exists():
        path, n = LEDGER / ("%s_%d.md" % (stem, n)), n + 1
    return path


def write_blocks(role, blocks):
    path = new_file(role)
    path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    return path.name


def op_read():
    ds, _ = replay()
    ids = [one_line(i) for i in (P.get("ids") or [])]
    if ids:
        chosen = [ds[i] for i in ids if i in ds]
        missing = [i for i in ids if i not in ds]
    else:
        statuses = ("active", "stale", "closed") if P.get("include_closed") else ("active", "stale")
        chosen = [d for d in ds.values() if d["status"] in statuses]
        missing = []
    live_path = LEDGER / "LIVE.md"
    live = live_path.read_text(encoding="utf-8") if live_path.exists() else "(no LIVE.md yet: the ledger is empty)"
    out({"ok": True, "op": "read", "folder": str(LEDGER), "today_local": TODAY.isoformat(),
         "now_local": NOW.strftime("%Y-%m-%d %H:%M"), "live": live,
         "directives": [view(d) for d in sorted(chosen, key=lambda x: x["id"])], "missing_ids": missing})


def dispatch(ops):
    try:
        op = ops.get(P.get("op"))
        if op is None:
            out({"ok": False, "error": "Unknown op: use " + ", ".join(ops)})
        else:
            op()
    except Exception as e:
        out({"ok": False, "error": "%s: %s" % (type(e).__name__, e)})
