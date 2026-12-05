#!/usr/bin/env python3
"""Check drafted X posts before they go to the user.

Usage:
    python scripts/check_posts.py posts.json [--facts facts.json] [--limit 280]

posts.json is a list of objects:
    {"date": "2026-12-07", "weekday": "Mon", "type": "post" | "thread", "text": "..."}
`weekday` is optional. A thread is one text with tweets separated by a blank line before
"2/", "3/" ... and the first tweet starting "1/".
facts.json is an optional list of numbers the user has verified, such as ["13", "42+", "51"].

Checks, per post and per thread tweet:
  FAIL  weighted length over the limit (a URL or a bare domain counts 23)
  FAIL  weekday does not match the date
  FAIL  empty text, or a thread tweet that is empty
  WARN  length over the limit only if names like CLAUDE.md or setup.sh get auto-linked
  WARN  a number that is not in the facts list
  WARN  emoji, more than 2 hashtags, an exclamation mark, or a post that duplicates another
Exit code 1 when any FAIL is printed. Standard library only.
"""
import argparse
import datetime
import json
import re
import sys

URL = re.compile(r"https?://\S+")
DOMAIN = re.compile(r"(?<![\w/.@#])(?:[a-z0-9-]+\.)+(?:com|tech|ai|io|dev|org|net|app|co)(?:/\S*)?", re.I)
FILELIKE = re.compile(r"(?<![\w/.@#])[\w-]+\.(?:md|sh|py|rs|pl|so)\b", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2B06\u2B07]")
NUMBER = re.compile(r"(?<![\w./:-])\d[\d,]*(?:\.\d+)?\+?(?![\w./:-])")
THREAD_SPLIT = re.compile(r"\n\n(?=\d+/ )")


def weighted_len(text, link_filenames=False):
    """Length as X counts it: every URL or bare domain is 23 characters."""
    t = URL.sub("x" * 23, text)
    t = DOMAIN.sub("x" * 23, t)
    if link_filenames:
        t = FILELIKE.sub("x" * 23, t)
    return len(t)


def tweets_of(post):
    text = post.get("text", "")
    if str(post.get("type", "post")).lower() == "thread":
        return THREAD_SPLIT.split(text)
    return [text]


def check(posts, limit=280, facts=None):
    findings = []  # (level, label, message)
    seen = {}
    allowed = {f.strip().lower() for f in (facts or [])}
    for i, p in enumerate(posts):
        label = "%s #%d" % (p.get("date", "?"), i + 1)
        text = p.get("text", "")
        if not text.strip():
            findings.append(("FAIL", label, "empty text"))
            continue
        d, wd = p.get("date"), p.get("weekday")
        if d and wd:
            try:
                real = datetime.date.fromisoformat(d).strftime("%a")
                if real.lower()[:3] != str(wd).lower()[:3]:
                    findings.append(("FAIL", label, "date %s is a %s, not %s" % (d, real, wd)))
            except ValueError:
                findings.append(("FAIL", label, "date %r is not YYYY-MM-DD" % d))
        key = re.sub(r"\s+", " ", text.strip().lower())
        if key in seen:
            findings.append(("WARN", label, "duplicates %s" % seen[key]))
        seen[key] = label
        for n, tw in enumerate(tweets_of(p), 1):
            tl = label if len(tweets_of(p)) == 1 else "%s tweet %d" % (label, n)
            if not tw.strip():
                findings.append(("FAIL", tl, "empty tweet"))
                continue
            n1, n2 = weighted_len(tw), weighted_len(tw, True)
            if n1 > limit:
                findings.append(("FAIL", tl, "%d characters, limit %d" % (n1, limit)))
            elif n2 > limit:
                findings.append(("WARN", tl, "%d characters, but %d if a name like CLAUDE.md is auto-linked" % (n1, n2)))
            if EMOJI.search(tw):
                findings.append(("WARN", tl, "contains an emoji"))
            if len(re.findall(r"(?<!\w)#\w+", tw)) > 2:
                findings.append(("WARN", tl, "more than 2 hashtags"))
            if "!" in tw:
                findings.append(("WARN", tl, "exclamation mark"))
            if facts is not None:
                scrub = DOMAIN.sub(" ", URL.sub(" ", tw))
                scrub = re.sub(r"\b\d+/ ", " ", scrub)  # thread numbering "2/"
                for num in NUMBER.findall(scrub):
                    if num.lower().rstrip("+") not in {a.rstrip("+") for a in allowed}:
                        findings.append(("WARN", tl, "number %s is not in the facts list" % num))
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check drafted X posts.")
    ap.add_argument("posts")
    ap.add_argument("--facts")
    ap.add_argument("--limit", type=int, default=280)
    a = ap.parse_args(argv)
    posts = json.load(open(a.posts, encoding="utf-8"))
    facts = json.load(open(a.facts, encoding="utf-8")) if a.facts else None
    findings = check(posts, a.limit, facts)
    for level, label, msg in findings:
        print("%-5s %s: %s" % (level, label, msg))
    fails = sum(1 for f in findings if f[0] == "FAIL")
    warns = sum(1 for f in findings if f[0] == "WARN")
    print("\n%d posts, %d fail, %d warn" % (len(posts), fails, warns))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
