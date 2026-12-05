"""
auditor.py - the auditor's operations ("owns whether it is still true")
=====================================================================

    python auditor.py read             [args.json]   {"ids": ["D-0042"]} or {} for all active
    python auditor.py append_verdicts  args.json     {"verdicts": [ {...}, ... ]}

The auditor reads the ledger and appends verdicts. It does nothing else to it:
it never edits a directive and never rewrites LIVE.md. Its verdicts go into
its own dated, append-only files (e.g. 2026-11-18_1604_auditor.md) as
"## VERDICT D-0042" blocks, which ledger.py applies afterwards.

One rule is enforced here in code rather than left to the model: a
"confirmed" verdict that cites no evidence ID is recorded as "unverifiable".
No evidence, no confirmation.
Output: one line of JSON.
"""

from ledger_common import *  # noqa: F401,F403  (format, replay, read, P, out, ...)
from ledger_common import STAMP, P, out


def op_append_verdicts():
    ds, _ = replay()
    accepted, rejected, blocks = [], [], []
    for item in P.get("verdicts") or []:
        if not isinstance(item, dict):
            rejected.append({"item": str(item)[:200], "reason": "not an object"})
            continue
        did = one_line(item.get("directive_id"))
        verdict = one_line(item.get("verdict")).lower()
        evidence = one_line(item.get("evidence"))
        note = one_line(item.get("note"))
        if did not in ds:
            rejected.append({"directive_id": did, "reason": "no such directive"})
            continue
        if verdict not in VERDICTS:
            rejected.append({"directive_id": did, "reason": "verdict must be one of " + ", ".join(VERDICTS)})
            continue
        if verdict == "confirmed" and not evidence:
            verdict = "unverifiable"
            note = ("Downgraded from confirmed: no evidence ID was cited. " + note).strip()
        blocks.append("\n".join(["## VERDICT " + did, "verdict: " + verdict, "evidence: " + evidence,
                                 "checks_run: " + one_line(item.get("checks_run")), "checked: " + STAMP,
                                 "note: " + note]))
        accepted.append({"directive_id": did, "verdict": verdict, "evidence": evidence, "note": note})
    if not blocks:
        out({"ok": False, "error": "No valid verdict to append", "rejected": rejected})
        return
    name = write_blocks("auditor", blocks)
    out({"ok": True, "op": "append_verdicts", "file": name, "appended": accepted, "rejected": rejected})


if __name__ == "__main__":
    dispatch({"read": op_read, "append_verdicts": op_append_verdicts})
