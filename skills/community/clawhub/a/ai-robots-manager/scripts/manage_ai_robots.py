#!/usr/bin/env python3
"""Generate or merge AI-crawler rules in a robots.txt file.

Presets:
  open        Allow all 9 known AI bots (search/user + training).
  search-only Allow AI search/user bots (so AI answers can cite you),
              Disallow training bots.
  closed      Disallow all 9 known AI bots.

Existing rules for other crawlers (Googlebot, Bingbot, *, ...) and
non-group directives (Sitemap:, Host:, Crawl-delay:, comments) are
preserved. Running twice with the same preset produces identical output.

Python 3 standard library only. Examples:
  python3 manage_ai_robots.py --preset search-only --url https://YOUR-SITE-URL
  python3 manage_ai_robots.py --preset closed --file robots.txt --out robots.txt
  python3 manage_ai_robots.py --preset open            # fresh file to stdout

On Windows, use `py -3` instead of `python3`.
"""
import argparse
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

# Bots that fetch pages to answer a user's question right now. Blocking
# these removes the site from AI answers / citations.
SEARCH_BOTS = ["OAI-SearchBot", "ChatGPT-User", "Claude-User", "PerplexityBot"]
# Bots that collect pages to train models. Blocking these is a policy
# choice about training data; it does not by itself remove AI citations.
TRAINING_BOTS = ["GPTBot", "ClaudeBot", "Google-Extended", "CCBot", "Bytespider"]
ALL_BOTS = SEARCH_BOTS + TRAINING_BOTS

PRESETS = ("open", "search-only", "closed")
HEADER_RE = re.compile(
    r"^#\s*AI crawler rules managed by ai-robots-manager \(preset: [^)]*\)\s*$")
DIRECTIVE_RE = re.compile(r"^([A-Za-z][A-Za-z0-9-]*)\s*:\s*(.*)$")


def preset_rules(preset):
    """Return {bot: 'Allow'|'Disallow'} for a preset."""
    if preset == "open":
        return {bot: "Allow" for bot in ALL_BOTS}
    if preset == "closed":
        return {bot: "Disallow" for bot in ALL_BOTS}
    if preset == "search-only":
        rules = {bot: "Allow" for bot in SEARCH_BOTS}
        rules.update({bot: "Disallow" for bot in TRAINING_BOTS})
        return rules
    raise ValueError(f"unknown preset: {preset!r} (choose from {PRESETS})")


# ---------------------------------------------------------------- parsing
# A parsed file is a list of blocks:
#   {"type": "group", "agents": [...], "items": [...]}
#       items are ("directive", key, value) or ("comment", raw_line)
#   {"type": "raw", "lines": [...]}   Sitemap lines, stray comments, etc.
# Blank lines are separators only; rendering re-joins blocks with one
# blank line, which is what makes the output idempotent.

def parse_blocks(text):
    blocks = []
    group = None          # group currently being built
    pending = []          # comment lines waiting for the next block

    def flush_group():
        nonlocal group
        if group is not None:
            blocks.append(group)
            group = None

    def flush_pending_as_raw():
        nonlocal pending
        if pending:
            blocks.append({"type": "raw", "lines": pending})
            pending = []

    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw_line.strip()
        if not line:
            flush_group()
            continue
        if HEADER_RE.match(line):
            continue  # our own header; re-added fresh on render
        if line.startswith("#"):
            if group is not None:
                group["items"].append(("comment", line))
            else:
                pending.append(line)
            continue
        match = DIRECTIVE_RE.match(line)
        if not match:
            # Unrecognised line: keep it verbatim rather than dropping it.
            flush_group()
            pending.append(line)
            continue
        key, value = match.group(1), match.group(2).strip()
        lowered = key.lower()
        if lowered == "user-agent":
            if group is not None and any(
                    item[0] == "directive" for item in group["items"]):
                flush_group()  # rules already seen: a new group starts
            if group is None:
                flush_pending_as_raw()
                group = {"type": "group", "agents": [], "items": []}
            group["agents"].append(value)
        elif lowered == "sitemap" or group is None:
            # Sitemap/Host/etc. never belong to a group.
            flush_group()
            pending.append(f"{key}: {value}" if value else f"{key}:")
        else:
            group["items"].append(("directive", key, value))
    flush_group()
    flush_pending_as_raw()
    return blocks


def render_blocks(blocks, preset):
    parts = [f"# AI crawler rules managed by ai-robots-manager (preset: {preset})"]
    for block in blocks:
        if block["type"] == "raw":
            parts.append("\n".join(block["lines"]))
        else:
            lines = [f"User-agent: {agent}" for agent in block["agents"]]
            for item in block["items"]:
                if item[0] == "comment":
                    lines.append(item[1])
                else:
                    _, key, value = item
                    lines.append(f"{key}: {value}" if value else f"{key}:")
            parts.append("\n".join(lines))
    return "\n\n".join(parts) + "\n"


# ---------------------------------------------------------------- merging

def _group_rules(block):
    return [(item[1].lower(), item[2]) for item in block["items"]
            if item[0] == "directive" and item[1].lower() in ("allow", "disallow")]


def _set_group_rule(block, action):
    """Replace Allow/Disallow directives with `action: /`, keeping the rest."""
    items, inserted = [], False
    for item in block["items"]:
        if item[0] == "directive" and item[1].lower() in ("allow", "disallow"):
            if not inserted:
                items.append(("directive", action, "/"))
                inserted = True
            continue
        items.append(item)
    if not inserted:
        items.insert(0, ("directive", action, "/"))
    block["items"] = items


def apply_preset(text, preset):
    """Merge preset rules into existing robots.txt text.

    Returns (new_text, summary) where summary is a list of dicts with
    bot / action / status ('added'|'changed'|'unchanged') / note.
    """
    rules = preset_rules(preset)
    blocks = parse_blocks(text or "")
    summary = []

    for bot in ALL_BOTS:
        action = rules[bot]
        wanted = [(action.lower(), "/")]
        exact = [b for b in blocks if b["type"] == "group"
                 and [a.lower() for a in b["agents"]] == [bot.lower()]]
        shared = [b for b in blocks if b["type"] == "group"
                  and len(b["agents"]) > 1
                  and bot.lower() in [a.lower() for a in b["agents"]]]
        notes = []

        # An AI bot sharing a group with other agents gets its own group,
        # so the other agents' rules stay exactly as they were.
        for block in shared:
            block["agents"] = [a for a in block["agents"]
                               if a.lower() != bot.lower()]
            notes.append("split out of a shared group")
        # Duplicate groups for the same bot: keep the first, drop the rest.
        for duplicate in exact[1:]:
            blocks.remove(duplicate)
            notes.append("removed a duplicate group")

        if exact:
            block = exact[0]
            before = _group_rules(block)
            _set_group_rule(block, action)
            status = "unchanged" if before == wanted and not notes else "changed"
        else:
            block = {"type": "group", "agents": [bot],
                     "items": [("directive", action, "/")]}
            blocks.append(block)
            status = "added"
        summary.append({"bot": bot, "action": action, "status": status,
                        "note": "; ".join(notes)})
    return render_blocks(blocks, preset), summary


# ---------------------------------------------------------------- fetching

def robots_url(site):
    if "://" not in site:
        site = "https://" + site
    parts = urllib.parse.urlsplit(site)
    if not parts.netloc:
        raise ValueError(f"cannot parse site URL: {site!r}")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, "/robots.txt", "", ""))


def fetch_robots(site, timeout=15.0):
    """Return (text, note). A 404 means 'no robots.txt yet' -> empty text."""
    url = robots_url(site)
    request = urllib.request.Request(
        url, headers={"User-Agent": "ai-robots-manager/1.0 (+robots.txt merge tool)"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
            return body, f"fetched existing {url} (HTTP {response.status})"
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return "", f"no robots.txt at {url} (HTTP 404); starting from empty"
        raise RuntimeError(f"fetching {url} failed: HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"fetching {url} failed: {exc}") from exc


# ---------------------------------------------------------------- CLI

def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate or merge AI-crawler rules in robots.txt. "
                    "Presets: open (allow all AI bots), search-only (allow AI "
                    "search/user bots, block training bots), closed (block all).")
    parser.add_argument("--preset", required=True, choices=PRESETS)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--url", metavar="SITE",
                        help="fetch the site's existing /robots.txt and merge into it")
    source.add_argument("--file", metavar="PATH",
                        help="merge into a local robots.txt file")
    parser.add_argument("--out", metavar="FILE",
                        help="write result to FILE instead of stdout")
    parser.add_argument("--timeout", type=float, default=15.0,
                        help="fetch timeout in seconds (default 15)")
    args = parser.parse_args(argv)

    try:
        if args.url:
            existing, note = fetch_robots(args.url, timeout=args.timeout)
        elif args.file:
            with open(args.file, "r", encoding="utf-8", errors="replace") as handle:
                existing = handle.read()
            note = f"merged into local file {args.file}"
        else:
            existing, note = "", "generated fresh (no existing robots.txt given)"
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    new_text, summary = apply_preset(existing, args.preset)

    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(new_text)
        except OSError as exc:
            print(f"error: cannot write {args.out}: {exc}", file=sys.stderr)
            return 2
    else:
        sys.stdout.write(new_text)

    # Change summary goes to stderr so stdout stays a clean robots.txt.
    print(f"ai-robots-manager: preset={args.preset}; {note}", file=sys.stderr)
    for entry in summary:
        line = (f"  {entry['bot']:<18} {entry['status']:<10} "
                f"{entry['action']}: /")
        if entry["note"]:
            line += f"  ({entry['note']})"
        print(line, file=sys.stderr)
    counts = {status: sum(1 for e in summary if e["status"] == status)
              for status in ("added", "changed", "unchanged")}
    print(f"  total: {counts['added']} added, {counts['changed']} changed, "
          f"{counts['unchanged']} unchanged"
          + (f"; wrote {args.out}" if args.out else ""), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
