"""
ledger.py - the ledger's operations ("owns what and why")
========================================================

    python ledger.py read              [args.json]   {"ids": ["D-0042"]} or {} for all active
    python ledger.py write_directives  args.json     {"directives": [ {...}, ... ]}
    python ledger.py apply                           applies every pending auditor verdict
    python ledger.py close             args.json     {"directive_id": "D-0042", "reason": "...", "evidence": "<msg id>"}

The ledger never decides whether a directive is true: it applies the
auditor's verdicts as they stand. Agent-authored directives always start
"reversible-only" (draft, never send); wider authority comes from the user.
Output: one line of JSON.
"""

from ledger_common import *  # noqa: F401,F403  (format, replay, read, P, out, ...)
from ledger_common import LEDGER, NOW, TODAY, STAMP, DAY, P, out


def build_live(ds):
    rows = sorted((d for d in ds.values() if d["status"] in ("active", "stale")), key=lambda d: d["id"])
    lines = ["# LIVE",
             "Active directives, one line each. Rewritten by Close the Loop's ledger after every change; "
             "the dated files are the record.",
             "Updated " + NOW.strftime("%Y-%m-%d %H:%M"), ""]
    for d in rows:
        last = d["last_verdict"] or ("checked " + d["last_checked"] if d["last_checked"] else "never checked")
        parts = [d["id"], d["type"] or "?", "due " + (d["due"] or "-"), "expiry " + (d["expiry"] or "-"),
                 d["author"] or "agent", d["authority"] or "-", "last: " + last]
        if d["status"] == "stale":
            parts.append("STALE: awaiting correction")
        if d["pending"]:
            parts.append("%d verdict(s) to apply" % len(d["pending"]))
        if not d["why"]:
            parts.append("SUSPECT: no why")
        parts.append(d["file"])
        lines.append(" | ".join(parts))
    if not rows:
        lines.append("(no active directives)")
    LEDGER.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines) + "\n"
    (LEDGER / "LIVE.md").write_text(text, encoding="utf-8")
    return text


def op_write_directives():
    ds, max_id = replay()
    written, rejected, blocks = [], [], []
    next_id = max_id + 1
    for item in P.get("directives") or []:
        if not isinstance(item, dict):
            rejected.append({"item": str(item)[:200], "reason": "not an object"})
            continue
        what = one_line(item.get("what"))
        dtype = one_line(item.get("type")).capitalize()
        checks = [c.upper() for c in re.split(r"[,;\s]+", one_line(item.get("checks"))) if c]
        bad_checks = [c for c in checks if c not in CHECKS]
        supersedes = one_line(item.get("supersedes"))
        reason = ""
        if not what:
            reason = "missing 'what'"
        elif dtype not in TYPES:
            reason = "'type' must be one of " + ", ".join(TYPES)
        elif bad_checks:
            reason = "unknown checks " + ", ".join(bad_checks) + "; use " + ", ".join(CHECKS)
        elif supersedes and supersedes not in ds:
            reason = "supersedes unknown directive " + supersedes
        if reason:
            rejected.append({"what": what, "reason": reason})
            continue
        author = "human" if one_line(item.get("author")).lower() == "human" else "agent"
        # Agent-authored directives always start reversible-only; wider authority comes from the user.
        authority = "full" if author == "human" else "reversible-only"
        due = parse_date(item.get("due"))
        expiry = parse_date(item.get("expiry")) or ((due + DAY) if due else TODAY + DEFAULT_DAYS[dtype] * DAY)
        did = "D-%04d" % next_id
        next_id += 1
        rec = {"author": author, "type": dtype, "what": what, "why": one_line(item.get("why")),
               "checks": ", ".join(checks), "due": due.isoformat() if due else "", "expiry": expiry.isoformat(),
               "authority": authority, "created": STAMP, "supersedes": supersedes,
               "source": one_line(item.get("source"))}
        blocks.append("\n".join(["## " + did] + ["%s: %s" % (k, rec[k]) for k in FIELDS if rec[k] or k == "why"]))
        written.append(dict(rec, id=did, suspect=not rec["why"]))
    if not blocks:
        out({"ok": False, "error": "No valid directive to write", "rejected": rejected})
        return
    name = write_blocks("ledger", blocks)
    ds, _ = replay()
    out({"ok": True, "op": "write_directives", "file": name, "written": written, "rejected": rejected,
         "live": build_live(ds), "today_local": TODAY.isoformat()})


def op_apply():
    ds, _ = replay()
    blocks, applied, needs_correction, ask_counterpart, expired = [], [], [], [], []
    for did in sorted(ds):
        d = ds[did]
        if d["status"] == "closed":
            continue
        upd = None
        if d["pending"]:
            v = d["pending"][-1]
            verdict = v["verdict"]
            short = "%s %s" % (verdict, NOW.strftime("%m-%d"))
            if verdict == "confirmed":
                upd = {"status": "active", "last_checked": TODAY.isoformat(), "last_verdict": short}
            elif verdict == "stale":
                upd = {"status": "stale", "last_checked": TODAY.isoformat(), "last_verdict": short}
                needs_correction.append(dict(view(d), verdict_note=v["note"], verdict_evidence=v["evidence"]))
            elif verdict == "contradicted":
                upd = {"status": "closed", "last_checked": TODAY.isoformat(), "last_verdict": short,
                       "closed_reason": "contradicted: " + (v["note"] or v["evidence"])[:200]}
            elif verdict == "unverifiable":
                upd = {"status": "active", "authority": "reversible-only", "last_checked": TODAY.isoformat(),
                       "last_verdict": short}
                due = parse_date(d["due"])
                if due and due <= TODAY + 2 * DAY:
                    ask_counterpart.append(view(d))
            applied.append({"directive_id": did, "verdict": verdict})
        exp = parse_date((upd or {}).get("expiry") or d["expiry"])
        confirmed_now = bool(upd and upd.get("last_verdict", "").startswith("confirmed"))
        if confirmed_now and exp and exp <= TODAY:
            upd["expiry"] = (TODAY + DEFAULT_DAYS.get(d["type"], 7) * DAY).isoformat()
        elif d["author"] != "human" and exp and exp < TODAY and not (upd and upd["status"] == "closed"):
            upd = dict(upd or {}, status="closed",
                       closed_reason="expired %s without re-confirmation" % exp.isoformat())
            expired.append(did)
        if upd:
            blocks.append("\n".join(["## UPDATE " + did] + ["%s: %s" % (k, one_line(v)) for k, v in upd.items()]
                                    + ["applied: " + STAMP]))
    name = write_blocks("ledger", blocks) if blocks else ""
    ds, _ = replay()
    out({"ok": True, "op": "apply", "file": name, "applied": applied, "needs_correction": needs_correction,
         "ask_counterpart": ask_counterpart, "expired": expired, "live": build_live(ds),
         "today_local": TODAY.isoformat()})


def op_close():
    ds, _ = replay()
    items = P.get("closures") or ([{"directive_id": P.get("directive_id"), "reason": P.get("reason"),
                                     "evidence": P.get("evidence")}] if P.get("directive_id") else [])
    closed, rejected, blocks = [], [], []
    for item in items:
        did = one_line(item.get("directive_id"))
        reason = one_line(item.get("reason"))
        if did not in ds or ds[did]["status"] == "closed":
            rejected.append({"directive_id": did, "reason": "no such open directive"})
            continue
        if not reason:
            rejected.append({"directive_id": did, "reason": "a closing reason is required"})
            continue
        evidence = one_line(item.get("evidence"))
        text = "fulfilled: " + reason + ((" (" + evidence + ")") if evidence else "")
        blocks.append("\n".join(["## UPDATE " + did, "status: closed", "closed_reason: " + text,
                                 "applied: " + STAMP]))
        closed.append(did)
    if not blocks:
        out({"ok": False, "error": "Nothing closed", "rejected": rejected})
        return
    name = write_blocks("ledger", blocks)
    ds, _ = replay()
    out({"ok": True, "op": "close", "file": name, "closed": closed, "rejected": rejected, "live": build_live(ds)})


if __name__ == "__main__":
    dispatch({"read": op_read, "write_directives": op_write_directives, "apply": op_apply, "close": op_close})
