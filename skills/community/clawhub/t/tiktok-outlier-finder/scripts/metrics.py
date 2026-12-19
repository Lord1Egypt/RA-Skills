#!/usr/bin/env python3
"""Compute TikTok research metrics from DataForTok results. Python 3.9+, standard library only.

    python3 metrics.py <file> [<file> ...] [--target USERNAME] [--threshold 3] [--thirds FIELD]
                       [--csv videos.csv]
    python3 dft.py video <url> <url> ... | python3 metrics.py -

Reads what dft.py prints (one JSON object per line), saved DataForTok jobs ({"results": [...]}),
saved MCP tool answers, or bare profile and video results. Profiles and videos can be mixed in
one input; profiles are matched to videos by username. This script makes no network calls and
costs no credits: it only does the arithmetic, so no number in a report has to be worked out
by hand.

Prints one JSON object:
    meta     counts, sampleData flag (any mode "test" result), unavailable and failed inputs,
             credits charged (when the input says), fetch window
    videos   one row per unique video: stats, rates per play, age, plays per day, format,
             caption features, plays as % of the author's followers, and the video vs. the
             author's own baseline (median of the author's OTHER videos in the input)
    authors  per author: profile numbers, size band, medians over their videos in the input,
             content mix, hashtags, hook styles, posting days and hours (UTC), and posts per
             week (meaningful only when the videos are the author's latest in a row)
    pool     medians and percentiles over all videos and over author medians
    target   with --target: that account vs. the other accounts in the input
    thirds   with --thirds FIELD (a video field such as playsVsBaseline, playsPctOfFollowers,
             engagementRatePct, saveRatePct): top vs. bottom third of the videos by that field,
             how many in each have every caption and format feature, and caption medians
A field is null when the input does not hold the data for it. Rates are percentages of plays.
Counts are TikTok's own and rounded by TikTok once large, so the rates are approximate.
This file is identical in every DataForTok skill that ships it.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from datetime import datetime, timezone
from statistics import median

STATS = ("plays", "likes", "comments", "shares", "saves")
BANDS = ((10_000, "nano (<10k)"), (100_000, "micro (10k-100k)"), (1_000_000, "mid (100k-1M)"))
MIN_BASELINE_VIDEOS = 3  # other videos by the same author needed for a baseline

HASHTAG = re.compile(r"#[^\s#@]+")
MENTION = re.compile(r"@[\w.]+")
SENTENCE_END = re.compile(r"[.!?…](\s|$)")
EMOJI = re.compile("[\U0001F1E6-\U0001F1FF\U0001F300-\U0001FAFF☀-➿⭐⭕]")
HOOK_PATTERNS = {
    "question": re.compile(r"\?"),
    "number": re.compile(r"\d"),
    "pov": re.compile(r"^\W*pov\b", re.I),
    "howTo": re.compile(r"\bhow (to|i|we|you)\b", re.I),
    "secondPerson": re.compile(r"\byou(r|'re|rs)?\b", re.I),
    "firstPerson": re.compile(r"\b(i|i'm|i've|my|me|we|our)\b", re.I),
    "negative": re.compile(r"\b(stop|don'?t|never|mistakes?|wrong|worst|avoid|nobody|no one)\b", re.I),
    "curiosity": re.compile(r"\b(secret|nobody tells|wait (for|till|until)|you won'?t believe|the reason|here'?s why|this is why)\b", re.I),
}
BRAND_POST = re.compile(r"(#(ad|ads|sponsored|partner|paidpartnership|gifted|werbung|anzeige)\b|\bpaid partnership\b|\bgifted\b)", re.I)
HIGH_PLAYS_NO_COMMENTS = 10_000
CTA_PATTERNS = {
    "follow": re.compile(r"\bfollow (for|me)\b", re.I),
    "save": re.compile(r"\bsave (this|for later)\b", re.I),
    "comment": re.compile(r"\b(comment|tell me|let me know)\b", re.I),
    "share": re.compile(r"\b(share this|send this|tag (a|someone|your))\b", re.I),
    "linkInBio": re.compile(r"\blink in (my )?bio\b", re.I),
    "series": re.compile(r"\b(part|pt\.?) ?\d+\b", re.I),
}


def _time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _pct(part, whole, digits: int = 2):
    if part is None or not whole:
        return None
    return round(100 * part / whole, digits)


def _ratio(part, whole, digits: int = 3):
    if part is None or not whole:
        return None
    return round(part / whole, digits)


def _median(values):
    values = [v for v in values if v is not None]
    return round(median(values), 4) if values else None


def _percentile(values, q: float):
    values = sorted(v for v in values if v is not None)
    if not values:
        return None
    position = (len(values) - 1) * q
    low, high = int(position), min(int(position) + 1, len(values) - 1)
    return round(values[low] + (values[high] - values[low]) * (position - low), 4)


def _rank(value, others):
    """Percentile rank of value among others: % below plus half of % equal."""
    others = [v for v in others if v is not None]
    if value is None or not others:
        return None
    below = sum(1 for v in others if v < value)
    equal = sum(1 for v in others if v == value)
    return round(100 * (below + equal / 2) / len(others), 1)


def _counts(values, top: int | None = None) -> dict:
    tally: dict = {}
    for value in values:
        if value is not None:
            tally[value] = tally.get(value, 0) + 1
    ranked = sorted(tally.items(), key=lambda item: (-item[1], str(item[0])))
    return {str(key): count for key, count in ranked[:top]}


def band(followers):
    if followers is None:
        return None
    for limit, name in BANDS:
        if followers < limit:
            return name
    return "macro (>1M)"


class Collector:
    def __init__(self) -> None:
        self.videos: dict[str, dict] = {}
        self.profiles: dict[str, dict] = {}
        self.unavailable: list[dict] = []
        self.errors: list[dict] = []
        self.modes: set[str] = set()
        self.credits = 0
        self.credits_known = False

    def add(self, item, mode=None, fetched_at=None, source=None) -> None:
        if isinstance(item, list):
            for entry in item:
                self.add(entry, mode, fetched_at, source)
            return
        if not isinstance(item, dict):
            return
        if "structuredContent" in item:
            return self.add(item["structuredContent"], mode, fetched_at, source)
        if isinstance(item.get("content"), list) and "stats" not in item:
            for block in item["content"]:
                if isinstance(block, dict) and block.get("type") == "text":
                    try:
                        self.add(json.loads(block.get("text") or ""), mode, fetched_at, source)
                    except ValueError:
                        pass
            return
        if isinstance(item.get("creditsCharged"), (int, float)):
            self.credits += item["creditsCharged"]
            self.credits_known = True
        mode = item.get("mode") or mode
        if mode:
            self.modes.add(mode)
        source = item.get("input", source)
        if "status" in item and item["status"] in ("ok", "unavailable", "error"):  # dft.py line
            if item["status"] == "ok":
                return self.add(item.get("result"), mode, item.get("fetchedAt"), source)
            target = self.unavailable if item["status"] == "unavailable" else self.errors
            target.append({k: item.get(k) for k in ("input", "reason", "code", "message") if item.get(k) is not None})
            return
        if item.get("status") in ("queued", "running") and item.get("id"):  # job not finished yet
            self.errors.append({"input": source or item.get("input"), "code": "still_running", "jobId": item["id"]})
            return
        if isinstance(item.get("results"), list):  # a DataForTok job
            fetched_at = item.get("finishedAt") or fetched_at
            if item.get("status") == "failed":
                self.errors.append({"input": source or item.get("input"), "code": (item.get("error") or {}).get("code")})
                return
            if not item["results"] and item.get("unavailable"):
                self.unavailable.append({"input": source or item.get("input"), "reason": item["unavailable"].get("reason")})
            for result in item["results"]:
                self.add(result, mode, fetched_at, source)
            return
        if isinstance(item.get("stats"), dict) and item.get("id"):
            self._keep(self.videos, str(item["id"]), item, mode, fetched_at)
        elif "followers" in item and item.get("username"):
            self._keep(self.profiles, str(item["username"]).lower(), item, mode, fetched_at)

    @staticmethod
    def _keep(store: dict, key: str, item: dict, mode, fetched_at) -> None:
        entry = {"data": item, "mode": mode, "fetchedAt": fetched_at}
        old = store.get(key)
        if old is None or (fetched_at or "") >= (old["fetchedAt"] or ""):
            store[key] = entry


def caption_features(description: str | None, hashtags, mentions) -> dict:
    text = description or ""
    plain = MENTION.sub("", HASHTAG.sub("", text))
    lines = [line.strip() for line in plain.splitlines() if line.strip()]
    hook = lines[0] if lines else ""
    end = SENTENCE_END.search(hook)
    if end and end.end() <= 150:
        hook = hook[: end.end()].strip()
    hook = re.sub(r"\s+", " ", hook)[:150].strip()
    words = re.findall(r"[^\W_]+(?:'[^\W_]+)?", plain)
    return {
        "hook": hook or None,
        "captionChars": len(text),
        "captionWords": len(words),
        "noCaptionText": not words,
        "hashtagCount": len(hashtags) if isinstance(hashtags, list) else len(HASHTAG.findall(text)),
        "mentionCount": len(mentions) if isinstance(mentions, list) else len(MENTION.findall(text)),
        "emojiCount": len(EMOJI.findall(text)),
        "hookFeatures": sorted(name for name, pattern in HOOK_PATTERNS.items() if hook and pattern.search(hook)),
        "callsToAction": sorted(name for name, pattern in CTA_PATTERNS.items() if pattern.search(text)),
    }


def video_row(entry: dict, profiles: dict, now: datetime) -> dict:
    video = entry["data"]
    stats = video.get("stats") or {}
    plays = stats.get("plays")
    counts = {k: stats.get(k) for k in STATS}
    interactions = None
    if all(isinstance(counts[k], (int, float)) for k in STATS[1:]):
        interactions = sum(counts[k] for k in STATS[1:])
    author = (video.get("author") or {}).get("username")
    author = author.lower() if author else None
    profile = (profiles.get(author) or {}).get("data") if author else None
    followers = profile.get("followers") if profile else None
    created = _time(video.get("createdAt"))
    fetched = _time(entry.get("fetchedAt")) or now
    age_hours = round((fetched - created).total_seconds() / 3600, 1) if created else None
    music = video.get("music") or {}
    row = {
        "id": str(video.get("id")),
        "url": video.get("url"),
        "author": author,
        "createdAt": video.get("createdAt"),
        "postedWeekdayUtc": created.strftime("%A") if created else None,
        "postedHourUtc": created.hour if created else None,
        "fetchedAt": entry.get("fetchedAt"),
        "ageDays": round(age_hours / 24, 1) if age_hours is not None else None,
        "fresh": age_hours < 48 if age_hours is not None else None,
        **counts,
        "interactions": interactions,
        "engagementRatePct": _pct(interactions, plays),
        "likeRatePct": _pct(counts["likes"], plays),
        "commentRatePct": _pct(counts["comments"], plays, 3),
        "shareRatePct": _pct(counts["shares"], plays, 3),
        "saveRatePct": _pct(counts["saves"], plays, 3),
        "savesPerLike": _ratio(counts["saves"], counts["likes"]),
        "sharesPerLike": _ratio(counts["shares"], counts["likes"]),
        "commentsPerLike": _ratio(counts["comments"], counts["likes"]),
        "playsPerDay": round(plays / age_hours * 24) if plays is not None and age_hours and age_hours >= 1 else None,
        "authorFollowers": followers,
        "playsPctOfFollowers": _pct(plays, followers, 1),
        "type": video.get("type"),
        "durationSeconds": video.get("durationSeconds"),
        "originalSound": music.get("original"),
        "soundTitle": music.get("title"),
        "hashtags": video.get("hashtags") or [],
        "adAuthorized": video.get("adAuthorized"),
        "brandPostCaption": bool(BRAND_POST.search(video.get("description") or "")),
        "warnings": [w for w, hit in (
            ("likesExceedPlays", plays is not None and (counts["likes"] or 0) > plays),
            ("noCommentsHighPlays", counts["comments"] == 0 and (plays or 0) >= HIGH_PLAYS_NO_COMMENTS),
        ) if hit],
        "description": video.get("description"),
        "mode": entry.get("mode"),
    }
    row.update(caption_features(video.get("description"), video.get("hashtags"), video.get("mentions")))
    return row


def add_baselines(rows: list[dict], threshold: float) -> None:
    by_author: dict[str, list[dict]] = {}
    for row in rows:
        by_author.setdefault(row["author"] or "?", []).append(row)
    for group in by_author.values():
        for row in group:
            others = [r for r in group if r is not row]
            row["baselineVideos"] = len(others)
            if len(others) < MIN_BASELINE_VIDEOS:
                row.update(baselinePlays=None, playsVsBaseline=None, engagementVsBaseline=None, outlier=None)
                continue
            base_plays = _median(r["plays"] for r in others)
            base_er = _median(r["engagementRatePct"] for r in others)
            row["baselinePlays"] = base_plays
            row["playsVsBaseline"] = _ratio(row["plays"], base_plays, 2)
            row["engagementVsBaseline"] = _ratio(row["engagementRatePct"], base_er, 2)
            ratio = row["playsVsBaseline"]
            row["outlier"] = None if ratio is None else "over" if ratio >= threshold else "under" if ratio <= 1 / threshold else None


def author_rows(rows: list[dict], profiles: dict, now: datetime) -> list[dict]:
    names = sorted({r["author"] for r in rows if r["author"]} | set(profiles))
    out = []
    for name in names:
        group = [r for r in rows if r["author"] == name]
        profile = (profiles.get(name) or {}).get("data") or {}
        plays = [r["plays"] for r in group if r["plays"] is not None]
        mid = _median(plays)
        created = sorted(r["createdAt"] for r in group if r["createdAt"])
        span = None
        if len(created) >= 2:
            span = round((_time(created[-1]) - _time(created[0])).total_seconds() / 86400, 1)
        followers = profile.get("followers")
        out.append({
            "username": name,
            "nickname": profile.get("nickname"),
            "followers": followers,
            "following": profile.get("following"),
            "profileLikes": profile.get("likes"),
            "profileVideos": profile.get("videos"),
            "verified": profile.get("verified"),
            "private": profile.get("private"),
            "band": band(followers),
            "likesPerVideoLifetime": round(profile["likes"] / profile["videos"]) if profile.get("likes") is not None and profile.get("videos") else None,
            "followersPerFollowing": _ratio(followers, profile.get("following"), 1),
            "videosInInput": len(group),
            "firstPosted": created[0] if created else None,
            "lastPosted": created[-1] if created else None,
            "postingSpanDays": span,
            "postsPerWeek": round((len(created) - 1) / span * 7, 1) if span else None,
            "postingWeekdaysUtc": _counts(r["postedWeekdayUtc"] for r in group),
            "postingHoursUtc": _counts(r["postedHourUtc"] for r in group),
            "topHashtags": _counts((str(tag).lower() for r in group for tag in r["hashtags"]), 8),
            "hookFeatureCounts": _counts(name for r in group for name in r["hookFeatures"]),
            "callToActionCounts": _counts(name for r in group for name in r["callsToAction"]),
            "medianCaptionWords": _median(r["captionWords"] for r in group),
            "medianHashtagCount": _median(r["hashtagCount"] for r in group),
            "medianPlays": mid,
            "medianLikes": _median(r["likes"] for r in group),
            "recentLikesPctOfLifetimeAverage": _pct(_median(r["likes"] for r in group), profile["likes"] / profile["videos"], 1) if profile.get("likes") is not None and profile.get("videos") else None,
            "followingPctOfFollowers": _pct(profile.get("following"), followers, 1),
            "daysSinceLastPost": round((now - _time(created[-1])).total_seconds() / 86400, 1) if created else None,
            "brandPostCaptions": sum(1 for r in group if r["brandPostCaption"]),
            "adAuthorizedVideos": sum(1 for r in group if r["adAuthorized"] is True),
            "videosWithWarnings": sum(1 for r in group if r["warnings"]),
            "medianEngagementRatePct": _median(r["engagementRatePct"] for r in group),
            "medianLikeRatePct": _median(r["likeRatePct"] for r in group),
            "medianCommentRatePct": _median(r["commentRatePct"] for r in group),
            "medianShareRatePct": _median(r["shareRatePct"] for r in group),
            "medianSaveRatePct": _median(r["saveRatePct"] for r in group),
            "medianSavesPerLike": _median(r["savesPerLike"] for r in group),
            "medianPlaysPctOfFollowers": _pct(mid, followers, 1),
            "minPlays": min(plays) if plays else None,
            "maxPlays": max(plays) if plays else None,
            "topVideoShareOfPlaysPct": _pct(max(plays), sum(plays), 1) if plays and sum(plays) else None,
            "videosWithinHalfToDoubleMedianPct": _pct(sum(1 for p in plays if mid and mid / 2 <= p <= mid * 2), len(plays), 1) if plays else None,
            "medianDurationSeconds": _median(r["durationSeconds"] for r in group),
            "originalSoundPct": _pct(sum(1 for r in group if r["originalSound"] is True), len(group), 1) if group else None,
            "photoPostPct": _pct(sum(1 for r in group if r["type"] == "photo"), len(group), 1) if group else None,
        })
    return out


def distribution(values) -> dict:
    values = [v for v in values if v is not None]
    return {"n": len(values), "p25": _percentile(values, 0.25), "median": _percentile(values, 0.5),
            "p75": _percentile(values, 0.75), "p90": _percentile(values, 0.9)}


POOL_FIELDS = ("plays", "engagementRatePct", "likeRatePct", "commentRatePct", "shareRatePct", "saveRatePct",
               "savesPerLike", "playsPctOfFollowers", "playsPerDay")
AUTHOR_FIELDS = ("medianPlays", "medianEngagementRatePct", "medianLikeRatePct", "medianSaveRatePct", "medianShareRatePct",
                 "medianCommentRatePct", "medianPlaysPctOfFollowers", "likesPerVideoLifetime",
                 "videosWithinHalfToDoubleMedianPct")


def target_block(name: str, rows: list[dict], authors: list[dict]) -> dict:
    name = name.lstrip("@").lower()
    me = next((a for a in authors if a["username"] == name), None)
    if me is None:
        return {"username": name, "error": "no profile or video by this account in the input"}
    others = [a for a in authors if a["username"] != name]
    same_band = [a for a in others if me["band"] and a["band"] == me["band"]]
    other_videos = [r for r in rows if r["author"] != name]
    block = {"username": name, "band": me["band"], "otherAccounts": len(others),
             "otherAccountsSameBand": len(same_band), "otherVideos": len(other_videos), "vsOtherAccounts": {},
             "vsSameBandAccounts": {}, "vsOtherVideos": {}}
    for field in AUTHOR_FIELDS:
        block["vsOtherAccounts"][field] = {"value": me[field], "peerMedian": _median(a[field] for a in others),
                                           "percentileRank": _rank(me[field], [a[field] for a in others])}
        block["vsSameBandAccounts"][field] = {"value": me[field], "peerMedian": _median(a[field] for a in same_band),
                                              "percentileRank": _rank(me[field], [a[field] for a in same_band])}
    video_fields = {"plays": "medianPlays", "engagementRatePct": "medianEngagementRatePct", "likeRatePct": "medianLikeRatePct",
                    "saveRatePct": "medianSaveRatePct", "shareRatePct": "medianShareRatePct",
                    "commentRatePct": "medianCommentRatePct", "playsPctOfFollowers": "medianPlaysPctOfFollowers"}
    for field, author_field in video_fields.items():
        block["vsOtherVideos"][field] = {"value": me[author_field], "peerVideoMedian": _median(r[field] for r in other_videos),
                                         "percentileRank": _rank(me[author_field], [r[field] for r in other_videos])}
    return block


def thirds_block(field: str, rows: list[dict]) -> dict:
    ranked = sorted((r for r in rows if isinstance(r.get(field), (int, float))), key=lambda r: r[field], reverse=True)
    size = len(ranked) // 3
    block = {"field": field, "videosRanked": len(ranked), "videosWithoutValue": len(rows) - len(ranked), "thirdSize": size,
             "patternRule": "in 3+ top-third videos and at least twice as common as in the bottom third (or absent there)"}
    if size == 0:
        block["error"] = "fewer than 3 videos have this field"
        return block
    top, bottom = ranked[:size], ranked[-size:]

    def features(row: dict) -> set:
        found = {f"hook:{name}" for name in row["hookFeatures"]} | {f"cta:{name}" for name in row["callsToAction"]}
        if row["noCaptionText"]:
            found.add("noCaptionText")
        if row["type"] == "photo":
            found.add("photoPost")
        if row["originalSound"] is True:
            found.add("originalSound")
        if row["originalSound"] is False:
            found.add("libraryTrack")
        return found

    top_sets, bottom_sets = [features(r) for r in top], [features(r) for r in bottom]
    table = []
    for name in sorted(set().union(*top_sets, *bottom_sets)):
        in_top, in_bottom = sum(name in f for f in top_sets), sum(name in f for f in bottom_sets)
        table.append({"feature": name, "top": in_top, "bottom": in_bottom,
                      "pattern": in_top >= 3 and (in_bottom == 0 or in_top >= 2 * in_bottom)})
    block["features"] = sorted(table, key=lambda t: (not t["pattern"], -(t["top"] - t["bottom"])))
    block["medians"] = {key: {"top": _median(r[key] for r in top), "bottom": _median(r[key] for r in bottom)}
                        for key in ("captionWords", "captionChars", "hashtagCount", "emojiCount", "durationSeconds", "ageDays")}
    block["top"] = [{"id": r["id"], "author": r["author"], "url": r["url"], field: r[field], "hook": r["hook"]} for r in top]
    block["bottom"] = [{"id": r["id"], "author": r["author"], "url": r["url"], field: r[field], "hook": r["hook"]} for r in bottom]
    return block


def read_inputs(paths: list[str], collector: Collector) -> None:
    for path in paths:
        raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        try:
            collector.add(json.loads(raw))
            continue
        except ValueError:
            pass
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                collector.add(json.loads(line))
            except ValueError:
                collector.errors.append({"input": line[:120], "code": "not_json"})


def main(argv: list[str]) -> int:
    paths, target, threshold, csv_path, thirds = [], None, 3.0, None, None
    args = iter(argv)
    for arg in args:
        if arg == "--target":
            target = next(args, None)
        elif arg == "--threshold":
            threshold = float(next(args, "3"))
        elif arg == "--thirds":
            thirds = next(args, None)
        elif arg == "--csv":
            csv_path = next(args, None)
        elif arg in ("-h", "--help"):
            print(__doc__)
            return 0
        else:
            paths.append(arg)
    if not paths or threshold <= 1:
        print(__doc__)
        return 2
    collector = Collector()
    read_inputs(paths, collector)
    now = datetime.now(timezone.utc)
    rows = [video_row(entry, collector.profiles, now) for entry in collector.videos.values()]
    add_baselines(rows, threshold)
    authors = author_rows(rows, collector.profiles, now)
    fetched = sorted(e["fetchedAt"] for e in list(collector.videos.values()) + list(collector.profiles.values()) if e["fetchedAt"])
    output = {
        "meta": {
            "videos": len(rows), "profiles": len(collector.profiles), "authors": len(authors),
            "sampleData": "test" in collector.modes,
            "unavailable": collector.unavailable, "errors": collector.errors,
            "creditsCharged": collector.credits if collector.credits_known else None,
            "fetchedFrom": fetched[0] if fetched else None, "fetchedTo": fetched[-1] if fetched else None,
            "outlierThreshold": threshold,
            "baselineRule": f"median plays of the author's other videos in the input; needs {MIN_BASELINE_VIDEOS}+ other videos",
            "computedAt": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
        "videos": rows,
        "authors": authors,
        "pool": {
            "videos": {field: distribution(r[field] for r in rows) for field in POOL_FIELDS},
            "authorMedians": {field: distribution(a[field] for a in authors) for field in AUTHOR_FIELDS},
        },
    }
    if target:
        output["target"] = target_block(target, rows, authors)
    if thirds:
        output["thirds"] = thirds_block(thirds, rows)
    if csv_path and rows:
        columns = [k for k in rows[0] if k not in ("description",)]
        with open(csv_path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow({k: "|".join(v) if isinstance(v, list) else v for k, v in row.items()})
        output["meta"]["csv"] = csv_path
    print(json.dumps(output, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
