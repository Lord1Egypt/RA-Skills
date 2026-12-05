#!/usr/bin/env python3
"""Summarise what the top-engaging X posts in a niche have in common.

Usage:
    python scripts/analyze_posts.py response1.json [response2.json ...]
        [--min-likes 700] [--top 15] [--json]

Each input file holds one X API v2 response (search_posts_all, get_users_posts, ...) saved with
post.fields created_at, public_metrics, attachments, text, note_post and expansions author_id and
attachments.media_keys, so `includes.users` and `includes.media` are present. Text before the first
"{" in a file is ignored, and a long post's `note_tweet.text` is used when there is one.

Prints: sample size, the high-engagement cut, median length, share with media, share with a
question, share over 500 characters, bookmarks per like for long versus short posts, the UTC hour
histogram, how "offer" posts (DM me, taking clients) did against the rest, and the top posts.
It reports counts and medians only. It does not say why a post worked. Standard library only.
"""
import argparse
import collections
import json
import statistics
import sys

OFFER_WORDS = ("dm me", "taking 2", "taking two", "open for", "opening up for", "i build ai agents",
               "freelance", "hire me", "available for")
ROLL_CALL = ("#connect", "let's connect", "lets connect", "looking to connect", "always happy to connect")


def load(path):
    raw = open(path, encoding="utf-8", errors="replace").read()
    i = raw.find("{")
    if i < 0:
        return {}
    obj, _ = json.JSONDecoder(strict=False).raw_decode(raw[i:])
    return obj


def posts_from(paths):
    rows, seen = [], set()
    for path in paths:
        d = load(path)
        users = {u["id"]: u for u in d.get("includes", {}).get("users", [])}
        media = {m["media_key"]: m for m in d.get("includes", {}).get("media", [])}
        for p in d.get("data", []):
            if p["id"] in seen or "public_metrics" not in p:
                continue
            seen.add(p["id"])
            u = users.get(p.get("author_id"), {})
            text = (p.get("note_tweet") or {}).get("text") or p.get("text", "")
            pm = p["public_metrics"]
            kinds = [media[k]["type"] for k in p.get("attachments", {}).get("media_keys", []) if k in media]
            rows.append({
                "id": p["id"], "user": u.get("username", "?"),
                "followers": (u.get("public_metrics") or {}).get("followers_count"),
                "likes": pm.get("like_count", 0), "replies": pm.get("reply_count", 0),
                "reposts": pm.get("retweet_count", pm.get("repost_count", 0)),
                "bookmarks": pm.get("bookmark_count", 0), "impressions": pm.get("impression_count", 0),
                "hour_utc": int(p["created_at"][11:13]) if p.get("created_at") else None,
                "media": kinds, "len": len(text), "text": text,
                "offer": any(w in text.lower() for w in OFFER_WORDS),
                "roll_call": any(w in text.lower() for w in ROLL_CALL),
            })
    return rows


def med(xs):
    return statistics.median(xs) if xs else None


def ratio(rows, key):
    xs = [r[key] / r["likes"] for r in rows if r["likes"]]
    return round(statistics.mean(xs), 2) if xs else None


def summarise(rows, min_likes=700, top=15):
    hi = [r for r in rows if r["likes"] >= min_likes]
    long_ = [r for r in hi if r["len"] > 500]
    short = [r for r in hi if r["len"] <= 300]
    offers = [r for r in rows if r["offer"] and not r["roll_call"]]
    roll = [r for r in rows if r["roll_call"]]
    hours = collections.Counter(r["hour_utc"] for r in hi if r["hour_utc"] is not None)
    return {
        "posts": len(rows), "min_likes": min_likes, "high_engagement": len(hi),
        "median_len_high": med([r["len"] for r in hi]),
        "median_len_high_over_40": med([r["len"] for r in hi if r["len"] >= 40]),
        "link_only_high": sum(1 for r in hi if r["len"] < 40),
        "with_media_high": sum(1 for r in hi if r["media"]),
        "with_video_high": sum(1 for r in hi if "video" in r["media"]),
        "with_photo_high": sum(1 for r in hi if "photo" in r["media"]),
        "with_question_high": sum(1 for r in hi if "?" in r["text"]),
        "over_500_high": len(long_),
        "bookmarks_per_like_long": ratio(long_, "bookmarks"),
        "bookmarks_per_like_short": ratio(short, "bookmarks"),
        "utc_hours_high": dict(sorted(hours.items())),
        "offer_posts": {"n": len(offers), "median_likes": med([r["likes"] for r in offers]),
                        "median_impressions": med([r["impressions"] for r in offers])},
        "roll_call_posts": {"n": len(roll), "median_replies": med([r["replies"] for r in roll])},
        "top": [{k: r[k] for k in ("user", "followers", "likes", "replies", "bookmarks", "impressions",
                                   "media", "len", "id")} | {"start": r["text"][:110].replace("\n", " / ")}
                for r in sorted(rows, key=lambda r: -r["likes"])[:top]],
    }


def render(s):
    out = ["Sample: %d posts, %d with %d+ likes" % (s["posts"], s["high_engagement"], s["min_likes"]),
           "Median length of the high-engagement posts: %s characters (%s excluding the %d posts under 40 characters, which are mostly a link or media alone)" % (
               s["median_len_high"], s["median_len_high_over_40"], s["link_only_high"]),
           "Media on high-engagement posts: %d (video %d, photo %d)" % (
               s["with_media_high"], s["with_video_high"], s["with_photo_high"]),
           "Question marks: %d. Over 500 characters: %d" % (s["with_question_high"], s["over_500_high"]),
           "Bookmarks per like, long (500+) vs short (300 or less): %s vs %s" % (
               s["bookmarks_per_like_long"], s["bookmarks_per_like_short"]),
           "UTC hours of high-engagement posts: %s" % s["utc_hours_high"],
           "Offer posts: %(n)d, median likes %(median_likes)s, median impressions %(median_impressions)s" % s["offer_posts"],
           "Roll-call posts: %(n)d, median replies %(median_replies)s" % s["roll_call_posts"],
           "", "Top posts by likes:"]
    for t in s["top"]:
        out.append("  %6d likes %5d bkm %7d imp  @%s (%s followers) %s len %d  %s" % (
            t["likes"], t["bookmarks"], t["impressions"], t["user"], t["followers"], t["media"] or "", t["len"], t["start"]))
    out.append("")
    out.append("Small samples: report counts, name the accounts' sizes, and do not call a pattern a rule.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Summarise top-engaging X posts.")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--min-likes", type=int, default=700)
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rows = posts_from(a.files)
    if not rows:
        print("No posts found in the input files.", file=sys.stderr)
        return 1
    s = summarise(rows, a.min_likes, a.top)
    print(json.dumps(s, indent=1) if a.json else render(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
