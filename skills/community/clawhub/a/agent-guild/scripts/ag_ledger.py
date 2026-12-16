"""Learning ledger and explicit rotation of work logs."""
from __future__ import annotations

import os
import re
import shutil
import sys
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path

# Learning ledger: kind -> (file, ID prefix). Protocol 3.1+.
LEDGERS = {
    "learning": ("learnings/LEARNINGS.md", "LRN"),
    "error": ("learnings/ERRORS.md", "ERR"),
    "featreq": ("learnings/FEATURE_REQUESTS.md", "FEAT"),
}
LEDGER_ALIASES = {
    "learn": "learning", "insight": "learning",
    "err": "error", "bug": "error",
    "feat": "featreq", "feature": "featreq", "fr": "featreq",
}


# --------------------------------------------------------------- learnings ---

# Entry header pattern: "## [LRN-20260818-003] category"
_ENTRY_RE = re.compile(r"^## \[((?:LRN|ERR|FEAT)-\d{8}-[A-Za-z0-9]{3})\]\s*(.*)$", re.M)


# current-focus blocks are opened by an `ag focus`-style marker line.
# The timestamp is captured leniently up to " by <agent>": agents have been
# observed writing "2026-08-03 11:47" (space, no tz) instead of strict ISO.
_FOCUS_TS_RE = re.compile(r"^> Last updated: (.+?) by \S+(?:\s+@\S+)?\s*$", re.M)
_FOCUS_SEP = "\n---\n"


class Ledger:
    def __init__(self, api):
        self.api = api

    def _ledger_files(self) -> list:
        return [self.api.CENTRAL / rel for rel, _ in LEDGERS.values()]


    def _parse_entries(self, text: str) -> list:
        """Split a ledger file into structured entries (id, category, block)."""
        out = []
        matches = list(_ENTRY_RE.finditer(text))
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            block = text[m.start():end]
            out.append({"id": m.group(1), "category": m.group(2).strip(), "block": block})
        return out


    def _field(self, entry: dict, name: str) -> str:
        m = re.search(rf"^\*\*{re.escape(name)}\*\*:\s*(.+)$", entry["block"], re.M)
        return m.group(1).strip() if m else ""


    def _summary_of(self, entry: dict) -> str:
        m = re.search(r"^### Summary\s*\n+\s*(.+)$", entry["block"], re.M)
        return m.group(1).strip() if m else "(no summary)"


    def _next_id(self, path: Path, prefix: str) -> str:
        day = datetime.now().strftime("%Y%m%d")
        used = set()
        if path.exists():
            for e in self._parse_entries(path.read_text(encoding="utf-8")):
                if e["id"].startswith(f"{prefix}-{day}-"):
                    used.add(e["id"].rsplit("-", 1)[-1])
        n = 1
        while f"{n:03d}" in used:
            n += 1
        return f"{prefix}-{day}-{n:03d}"


    def _opt(self, args: list, name: str, default: str = "") -> str:
        """Extract --name VALUE from args (and remove both from the list)."""
        if name in args:
            i = args.index(name)
            if i + 1 < len(args):
                val = args[i + 1]
                del args[i:i + 2]
                return val
            args.remove(name)
        return default


    def cmd_learn(self, args: list) -> int:
        """Append a structured entry to a learning ledger (details from stdin)."""
        area = self._opt(args, "--area", "")
        priority = self._opt(args, "--priority", "medium")
        category = self._opt(args, "--category", "")
        pattern_key = self._opt(args, "--pattern-key", "")
        rest = [a for a in args if not a.startswith("-")]
        if len(rest) < 3:
            print('usage: ag learn <agent> <learning|error|featreq> "<summary>" '
                  "[--area A] [--priority low|medium|high|critical] "
                  "[--category C] [--pattern-key K]  (details from stdin)",
                  file=sys.stderr)
            return 2
        agent, kind, summary = rest[0], rest[1].lower(), rest[2]
        kind = LEDGER_ALIASES.get(kind, kind)
        if kind not in LEDGERS:
            print(f"unknown kind '{kind}' — use learning | error | featreq", file=sys.stderr)
            return 2
        if not self.api.CENTRAL.exists():
            print(f"{self.api.CENTRAL} missing — run `ag init` first", file=sys.stderr)
            return 1

        body = self.api.read_stdin() or "(no details provided)"
        if kind == "error":
            detail = f"### Error\n```\n{body}\n```"
        elif kind == "featreq":
            detail = f"### Requested Capability\n{summary}\n\n### User Context\n{body}"
        else:
            detail = f"### Details\n{body}"
            if not category:
                category = "insight"

        if kind == "learning":
            heading_cat = category or "insight"
        elif kind == "error":
            heading_cat = category or "error"
        else:
            heading_cat = category or "request"
        rel, prefix = LEDGERS[kind]
        path = self.api.CENTRAL / rel
        with self.api._append_lock(path):
            if not path.exists():  # older central dir — back-fill header
                self.api._atomic_write_text(path, self.api.PLACEHOLDERS.get(rel, "# ledger\n\n---\n"))

            # Allocate the ID from the same snapshot that this append updates.
            # Locking only the final append allows concurrent callers to reuse it.
            entry_id = self._next_id(path, prefix)
            see_also = ""
            if pattern_key:
                prior = [e["id"] for e in self._parse_entries(path.read_text(encoding="utf-8"))
                         if re.search(rf"Pattern-Key:\s*{re.escape(pattern_key)}\s*$",
                                      e["block"], re.M)]
                if prior:
                    see_also = ", ".join(prior)
                    print(f"recurrence: Pattern-Key '{pattern_key}' seen in {see_also} "
                          f"— linking via See Also; promotion threshold may now be met (ag review).")

            meta = ["- Source: conversation", "- Related Files: ", "- Tags: "]
            if see_also:
                meta.append(f"- See Also: {see_also}")
            if pattern_key:
                meta.append(f"- Pattern-Key: {pattern_key}")
            entry = (
                f"\n## [{entry_id}] {heading_cat}\n\n"
                f"**Logged**: {self.api.now_iso()}\n"
                f"**By**: {agent}\n"
                f"**Host**: {self.api.host_id()}\n"
                f"**Priority**: {priority}\n"
                f"**Status**: pending\n"
                f"**Area**: {area or 'unspecified'}\n\n"
                f"### Summary\n{summary}\n\n"
                f"{detail}\n\n"
                f"### Suggested Action\n(none yet)\n\n"
                f"### Metadata\n" + "\n".join(meta) + "\n\n---\n"
            )
            self.api._append_unlocked(path, entry)
        self.api.audit("learn", {"agent": agent, "id": entry_id, "kind": kind,
                        "pattern_key": pattern_key or None})
        print(f"logged {entry_id} -> {rel} (by {agent}, priority={priority})")
        print("next: fix it later with `ag resolve " + entry_id + "`, "
              "or distill recurring ones via `ag review`.")
        return 0


    def cmd_resolve(self, args: list) -> int:
        """Set an entry's Status to resolved + append a Resolution block."""
        if not args:
            print("usage: ag resolve <ENTRY-ID> [note ...]", file=sys.stderr)
            return 2
        entry_id = args[0].strip("[]")
        note = " ".join(args[1:]).strip() or "resolved"
        agent = os.environ.get("AG_AGENT") or "unknown"

        for path in self._ledger_files():
            with self.api._append_lock(path):
                if not path.exists():
                    continue
                text = path.read_text(encoding="utf-8")
                entries = self._parse_entries(text)
                for e in entries:
                    if e["id"] != entry_id:
                        continue
                    block = e["block"]
                    if "**Status**: resolved" in block:
                        print(f"{entry_id} is already resolved")
                        return 0
                    new_block, n = re.subn(r"^\*\*Status\*\*:\s*\S+",
                                           "**Status**: resolved", block, count=1, flags=re.M)
                    if n == 0:
                        new_block = block.replace("### Summary",
                                                  "**Status**: resolved\n\n### Summary", 1)
                    new_block = new_block.rstrip("\n") + (
                        f"\n\n### Resolution\n- **Resolved**: {self.api.now_iso()}\n"
                        f"- **By**: {agent}\n- **Notes**: {note}\n\n---\n")
                    new_text = text.replace(block, new_block, 1)
                    self.api._atomic_write_text(path, new_text)
                    self.api.audit("resolve", {"agent": agent, "id": entry_id})
                    print(f"resolved {entry_id} in {path.relative_to(self.api.CENTRAL)}")
                    return 0
        print(f"entry '{entry_id}' not found in any ledger "
              f"(searched learnings/*.md)", file=sys.stderr)
        return 1


    def cmd_review(self, args: list) -> int:
        """Ledger overview: pending stats, high-priority items, promotion candidates."""
        any_file = False
        for path in self._ledger_files():
            if not path.exists():
                continue
            any_file = True
            entries = self._parse_entries(path.read_text(encoding="utf-8"))
            if not entries:
                continue
            open_items = [e for e in entries
                          if self._field(e, "Status") in ("", "pending", "in_progress")]
            print(f"== {path.relative_to(self.api.CENTRAL)} — {len(entries)} entries, "
                  f"{len(open_items)} open ==")
            hot = [e for e in open_items if self._field(e, "Priority") in ("high", "critical")]
            for e in hot:
                print(f"  [{self._field(e, 'Priority'):<8}] {e['id']}  {self._summary_of(e)}"
                      f"  (by {self._field(e, 'By') or '?'})")
            if not hot and open_items:
                print(f"  ({len(open_items)} open, none high/critical)")
            if not open_items:
                print("  (all resolved/promoted)")

            # Pattern-Key recurrence groups -> promotion candidates
            groups = {}
            for e in entries:
                m = re.search(r"^- Pattern-Key:\s*(\S+)\s*$", e["block"], re.M)
                if m:
                    groups.setdefault(m.group(1), []).append(e)
            for key, es in sorted(groups.items()):
                hits, agents = len(es), {self._field(e, "By") for e in es}
                if hits >= 3 or (hits >= 2 and len(agents) >= 2):
                    print(f"  PROMOTION CANDIDATE: Pattern-Key '{key}' — "
                          f"{hits} hits by {len(agents)} agents "
                          f"({', '.join(sorted(a or '?' for a in agents))})")
                    print("    -> distill into rules/ / toolchain/ / memory/shared/, "
                          "or extract a skill onto skills/ (references/LEARNINGS.md)")
            print()

        if not any_file:
            print("no ledgers found — run `ag init` to create learnings/")
            return 1
        return 0


    def _split_focus(self, text: str):
        """Split current-focus.md into (header, blocks). Each block carries a
        'Last updated:' marker (ag focus style) plus any hand-written fragment
        that trails it before the next marker. Fragments without their own
        marker are never rotated — they always stay in the live file."""
        matches = list(_FOCUS_TS_RE.finditer(text))
        if not matches:
            return text, []
        header = text[:matches[0].start()]
        blocks = []
        for i, m in enumerate(matches):
            seg_end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            seg = text[m.start():seg_end]
            sep = seg.find(_FOCUS_SEP)
            if sep != -1:
                end = sep + len(_FOCUS_SEP)
                blocks.append({"ts": self.api._parse_iso(m.group(1)), "text": seg[:end], "tail": seg[end:]})
            else:
                blocks.append({"ts": self.api._parse_iso(m.group(1)), "text": seg, "tail": ""})
        return header, blocks


    def _groom(self, cfg: dict, dry_run: bool = False):
        """Detect + fix data degradation. Returns (actions, notes).
        Actions mutate (archive / trash — never delete); notes are report-only."""
        now = datetime.now(timezone.utc)
        acts, notes = [], []

        # -- 1. rotate old daily logs -> log/archive/ --------------------------
        log_archive = self.api.CENTRAL / "log" / "archive"
        rotated = []
        if self.api.DAILY.is_dir():
            for f in sorted(self.api.DAILY.iterdir()):
                m = re.match(r"^(\d{4}-\d{2}-\d{2})-", f.name)
                if not f.is_file() or not m:
                    continue
                d = self.api._parse_iso(m.group(1))
                if d and (now - d).days > cfg["daily_log_days"]:
                    rotated.append(f)
        if rotated:
            span = f"({rotated[0].name[:10]} .. {rotated[-1].name[:10]})"
            if dry_run:
                acts.append(f"would rotate {len(rotated)} daily log(s) -> log/archive/ {span}")
            else:
                log_archive.mkdir(parents=True, exist_ok=True)
                for f in rotated:
                    dest = log_archive / f.name
                    if dest.exists():
                        dest = log_archive / f"{f.stem}-{now:%Y%m%d%H%M%S}{f.suffix}"
                    shutil.move(str(f), str(dest))
                acts.append(f"rotated {len(rotated)} daily log(s) -> log/archive/ {span}")

        # -- 2. rotate stale current-focus blocks -> shared-state/archive/ -----
        if self.api.FOCUS.is_file():
            with self.api._append_lock(self.api.FOCUS) if not dry_run else nullcontext():
                text = self.api.FOCUS.read_text(encoding="utf-8")
                header, blocks = self._split_focus(text)
                cutoff = now.timestamp() - cfg["focus_days"] * 86400
                keep_idx, drop_idx = [], []
                for i, b in enumerate(blocks):
                    if b["ts"] and b["ts"].timestamp() < cutoff:
                        drop_idx.append(i)
                    else:
                        keep_idx.append(i)
                # count cap: beyond focus_blocks live blocks, rotate the OLDEST
                # timestamped ones (tail of the list); timestamp-less blocks never move
                if len(keep_idx) > cfg["focus_blocks"]:
                    excess = len(keep_idx) - cfg["focus_blocks"]
                    moved = []
                    for i in reversed(keep_idx):
                        if excess <= 0:
                            break
                        if blocks[i]["ts"]:
                            moved.append(i)
                            excess -= 1
                    if moved:
                        drop_idx += moved
                        drop_idx.sort()
                        moved_set = set(moved)
                        keep_idx = [i for i in keep_idx if i not in moved_set]
                if drop_idx:
                    bucket = (self.api.CENTRAL / "handoff" / "shared-state" / "archive"
                              / f"current-focus-{now:%Y-%m}.md")
                    drop_set = set(drop_idx)
                    arch_body = "".join(blocks[i]["text"] for i in drop_idx)
                    kept_text = header
                    for i, b in enumerate(blocks):
                        if i in drop_set:
                            kept_text += b.get("tail", "")  # hand-written tail stays live
                        else:
                            kept_text += b["text"] + b.get("tail", "")
                    span = f"({len(keep_idx)} kept)"
                    if dry_run:
                        acts.append(f"would archive {len(drop_idx)} focus block(s) -> "
                                    f"shared-state/archive/ {span}")
                    else:
                        self.api.atomic_append(bucket, arch_body)
                        self.api._atomic_write_text(self.api.FOCUS, kept_text)
                        acts.append(f"archived {len(drop_idx)} focus block(s) -> "
                                    f"handoff/shared-state/archive/current-focus-{now:%Y-%m}.md {span}")

        # -- 3. compact resolved ledger entries -> learnings/archive/ ----------
        for path in self._ledger_files():
            with self.api._append_lock(path) if not dry_run else nullcontext():
                if not path.exists():
                    continue
                text = path.read_text(encoding="utf-8")
                entries = self._parse_entries(text)
                if not entries:
                    continue
                keep_e, drop_e = [], []
                for e in entries:
                    st = self._field(e, "Status")
                    logged = self.api._parse_iso(self._field(e, "Logged"))
                    if (st in ("resolved", "wont_fix", "promoted", "promoted_to_skill")
                            and logged and (now - logged).days > cfg["ledger_resolved_days"]):
                        drop_e.append(e)
                    else:
                        keep_e.append(e)
                if drop_e:
                    if dry_run:
                        acts.append(f"would compact {len(drop_e)} resolved entrie(s) "
                                    f"from {path.name} -> learnings/archive/")
                    else:
                        arcdir = self.api.LEARNINGS / "archive"
                        arcdir.mkdir(parents=True, exist_ok=True)
                        self.api.atomic_append(arcdir / path.name,
                                      "\n".join(e["block"].rstrip("\n") for e in drop_e) + "\n")
                        first = _ENTRY_RE.search(text)
                        prefix = text[:first.start()] if first else text
                        self.api._atomic_write_text(path, prefix + "".join(e["block"] for e in keep_e))
                        acts.append(f"compacted {len(drop_e)} resolved entrie(s) from "
                                    f"{path.name} -> learnings/archive/{path.name} "
                                    f"({len(keep_e)} live)")

        # -- 4. rotate the audit trail ------------------------------------------
        if self.api.AUDIT.exists():
            with self.api._append_lock(self.api.AUDIT) if not dry_run else nullcontext():
                lines = [l for l in self.api.AUDIT.read_text(encoding="utf-8").splitlines() if l.strip()]
                if len(lines) > cfg["audit_max_lines"]:
                    keep_n = min(cfg["audit_keep_lines"], len(lines) - 1)
                    head, tail = lines[:-keep_n] if keep_n else lines, lines[-keep_n:] if keep_n else []
                    if head:
                        if dry_run:
                            acts.append(f"would rotate audit.jsonl: {len(head)} old line(s) -> log/archive/")
                        else:
                            log_archive.mkdir(parents=True, exist_ok=True)
                            stem = f"audit-{now:%Y%m%d-%H%M%S}"
                            dest = log_archive / f"{stem}.jsonl"
                            collision = 1
                            while dest.exists():
                                dest = log_archive / f"{stem}-{collision}.jsonl"
                                collision += 1
                            self.api._atomic_write_text(dest, "\n".join(head) + "\n")
                            self.api._atomic_write_text(self.api.AUDIT, "\n".join(tail) + "\n")
                            acts.append(f"rotated audit.jsonl: {len(head)} old line(s) -> "
                                        f"log/archive/, {len(tail)} kept")

        # -- 5. report old messages; retirement needs an explicit reviewed plan --
        h_archive = self.api.CENTRAL / "messages" / "archive"
        expired = []
        if h_archive.is_dir() and not h_archive.is_symlink():
            for f in sorted(h_archive.iterdir()):
                if (not f.is_symlink() and f.is_file() and f.suffix == ".md"
                        and not f.name.startswith(".")
                        and (now.timestamp() - f.stat().st_mtime) > cfg["inbox_archive_days"] * 86400):
                    expired.append(f)
        if expired:
            notes.append(f"{len(expired)} processed message(s) need retention review; "
                         "use `ag history plan` (no automatic removal)")

        # -- 6. report-only findings (never auto-fixed) --------------------------
        if self.api.INBOX.is_dir():
            try:
                stale_unread = [f for f in self.api.INBOX.iterdir()
                                if f.is_file() and f.suffix == ".md" and not f.name.startswith(".")
                                and (now.timestamp() - f.stat().st_mtime) > cfg["inbox_archive_days"] * 86400]
            except OSError:
                stale_unread = []
            if stale_unread:
                notes.append(f"{len(stale_unread)} unread inbox message(s) older than "
                             f"{cfg['inbox_archive_days']}d — never auto-moved (unprocessed)")
        trash_dir = self.api.CENTRAL / ".trash"
        if trash_dir.is_dir():
            try:
                old_trash = [d for d in trash_dir.iterdir()
                             if (now.timestamp() - d.stat().st_mtime) > cfg["trash_days"] * 86400]
            except OSError:
                old_trash = []
            if old_trash:
                notes.append(f".trash/ holds {len(old_trash)} item(s) older than "
                             f"{cfg['trash_days']}d — safe to empty by hand")
        cache_hits = []
        for root_name in ("skills", "skills_data", "mcp", "plugins", "tools"):
            base = self.api.CENTRAL / root_name
            if not base.is_dir():
                continue
            for cur, dirs, _files in os.walk(base):
                for d in list(dirs):
                    if d in ("node_modules", ".venv", "venv", "__pycache__", ".cache"):
                        cache_hits.append(Path(cur) / d)
                        dirs.remove(d)
        if cache_hits:
            notes.append(f"{len(cache_hits)} rebuildable cache dir(s) inside the guild "
                         f"(node_modules/.venv/__pycache__) — bloat backups; clean or rebuild outside")
        return acts, notes


    def _record_groom(self, acts: list, notes: list) -> None:
        self.api.atomic_write_json(self.api.groom_state_write(), {
            "host_id": self.api.host_id(),
            "last_run": self.api.now_iso(),
            "last_actions": acts,
            "last_notes": notes,
        })


    def cmd_groom(self, args: list) -> int:
        """Explicit legacy rotations; --dry-run reports only. No hard deletion.
        Task archive retirement is handled by reviewed `history` plans."""
        if not self.api.CENTRAL.exists():
            print(f"{self.api.CENTRAL} missing — run `ag init` first", file=sys.stderr)
            return 1
        dry = "--dry-run" in args
        agent = os.environ.get("AG_AGENT") or "unknown"
        acts, notes = self._groom(self.api.load_retention(), dry)
        print(f"== groom {'(DRY-RUN) ' if dry else ''}— {self.api.CENTRAL} ==")
        for a in acts:
            print(f"  {'→' if dry else '✓'} {a}")
        if not acts:
            print("  ok — nothing past retention (policy: RETENTION.md)")
        for n in notes:
            print(f"  ! {n}")
        if not dry:
            self._record_groom(acts, notes)
            self.api.audit("groom", {"agent": agent, "actions": len(acts), "notes": len(notes)})
        return 0
