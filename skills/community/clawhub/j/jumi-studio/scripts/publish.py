#!/usr/bin/env python3
"""Publish a single-file HTML game straight to the Jumi player factory.

Skill-side direct API publishing: no browser, no copy-paste. This is the
path Claude/Codex (and any agent that can run scripts) should use. Gemini
Skills are text-only and cannot call this — they hand the human a prefilled
deep link instead (see SKILL.md).

Usage:
  python3 publish.py game.html --author <nick> --rights
  python3 publish.py game.html --author <nick> --title "接罐頭" --rights
  JUMI_AUTHOR_KEY=jumi_live_... python3 publish.py game.html --author <nick> --rights
  python3 publish.py --status <id> --claim-token <token>

--rights is required: only pass it after the human confirms they have the
right to publish the game. The submission enters a human review queue
(pending); it is not live until approved. The claim_token is shown once —
hand it to the human to store; lost = unrecoverable.

Limits (server-enforced): HTML <= 200KB, self-contained (external
resources + network calls are rejected), 3 submissions/IP/day.
Standard library only. The only network call is to jumi-games.pages.dev
(override with JUMI_API_BASE for testing).
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("JUMI_API_BASE", "https://jumi-games.pages.dev").rstrip("/")
SOURCES = ("claude-skill", "codex", "gemini-skill", "other")


def post(path, payload):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "User-Agent": "jumi-studio-publish/1.0 (+https://jumi-games.pages.dev/developers/)"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {"ok": False, "error": "http_%d" % e.code}


def title_from_html(html):
    m = re.search(r"<title[^>]*>([^<]{1,80})</title>", html, re.I)
    return m.group(1).strip() if m else None


def publish(args):
    if not args.rights:
        sys.exit("refusing: pass --rights only after the human confirms "
                 "they have the right to publish this game.")
    with open(args.file, encoding="utf-8") as f:
        html = f.read()
    if len(html.encode("utf-8")) > 200_000:
        sys.exit("refusing: HTML over 200KB server limit.")
    title = args.title or title_from_html(html)
    if not title:
        sys.exit("refusing: no --title and no <title> in the file.")
    payload = {
        "title": title,
        "author": args.author,
        "source": args.source,
        "html": html,
        "rights_declared": True,
    }
    key = os.environ.get("JUMI_AUTHOR_KEY")
    if key:
        payload["author_key"] = key
    if args.dry_run:
        print(json.dumps({k: (v[:60] + "…" if k == "html" else v)
                          for k, v in payload.items()}, ensure_ascii=False))
        print("dry-run: nothing sent.")
        return
    status, body = post("/api/ugc/submit", payload)
    if not body.get("ok"):
        sys.exit("submit failed (%d): %s" % (status, body.get("message") or body))
    print("submitted: id=%s status=%s" % (body["id"], body["status"]))
    print("claim_token (shown once, hand to human, lost=unrecoverable): %s"
          % body["claim_token"])
    if body.get("author_code"):
        print("author_code: %s" % body["author_code"])
        print("author page: %s/factory/author/%s/" % (BASE, body["author_code"]))
    print("check status: python3 publish.py --status %s --claim-token %s"
          % (body["id"], body["claim_token"]))
    print("after approval it plays at: %s/factory/?game=%s" % (BASE, body["id"]))


def check_status(args):
    payload = {"id": args.status}
    if args.claim_token:
        payload["claim_token"] = args.claim_token
    key = os.environ.get("JUMI_AUTHOR_KEY")
    if key:
        payload["author_key"] = key
    status, body = post("/api/ugc/status", payload)
    if not body.get("ok"):
        sys.exit("status failed (%d): %s" % (status, body.get("message") or body))
    print(json.dumps(body, ensure_ascii=False, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("file", nargs="?", help="single-file HTML game to publish")
    p.add_argument("--author", help="author nickname (max 20 chars)")
    p.add_argument("--title", help="game title (default: <title> in file)")
    p.add_argument("--source", choices=SOURCES, default="claude-skill")
    p.add_argument("--rights", action="store_true",
                   help="human confirmed they may publish this game")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--status", metavar="ID", help="check a submission instead")
    p.add_argument("--claim-token", help="claim token for --status")
    args = p.parse_args()
    if args.status:
        check_status(args)
    elif args.file and args.author:
        publish(args)
    else:
        p.error("give a file + --author, or --status <id>")


if __name__ == "__main__":
    main()
