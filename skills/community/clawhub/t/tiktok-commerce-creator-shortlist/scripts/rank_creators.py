"""Calculate TikTok shortlist metrics from already verified, normalized JSON."""
import argparse
import json
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def is_count(value):
    return type(value) is int and value >= 0


def recent_posts(posts, as_of):
    cutoff = as_of - timedelta(days=30)
    found = {}
    for post in posts:
        date = timestamp(post.get("published_at"))
        if date is not None and cutoff <= date <= as_of:
            post_id = post["id"]
            if not isinstance(post_id, str) or not post_id:
                raise ValueError("post IDs must be nonempty strings")
            found.setdefault(post_id, (date, post))
    ordered = sorted(found.values(), key=lambda pair: (pair[0], pair[1]["id"]), reverse=True)
    return [post for _, post in ordered[:10]]


def summarize(candidate, as_of):
    levels = {key: candidate[key] for key in ("fit", "market", "commerce")}
    if any(type(value) is not int or not 0 <= value <= 2 for value in levels.values()):
        raise ValueError(f"{candidate['id']}: fit, market, commerce must be integers 0–2")
    posts = recent_posts(candidate["posts"], as_of)
    view_counts = [post["views"] for post in posts if is_count(post.get("views"))]
    rates = [
        100 * (post["likes"] + post["comments"]) / post["views"]
        for post in posts
        if is_count(post.get("views")) and post["views"] > 0
        and is_count(post.get("likes")) and is_count(post.get("comments"))
    ]
    typical_views = median(view_counts) if view_counts else None
    matching = [post for post in posts if post.get("product_match") is True and is_count(post.get("views"))]
    representative = max(matching, key=lambda post: post["views"], default=None)
    blockers = [key for key, level in levels.items() if not level]
    if not posts:
        blockers.append("no_recent_posts")
    if not candidate.get("profile_url"):
        blockers.append("no_profile")
    spike = False
    if representative is not None and len(view_counts) >= 3 and typical_views > 0:
        spike = representative["views"] >= 2 * typical_views
    return {
        "id": candidate["id"],
        "handle": candidate.get("handle"),
        "score": 25 * levels["fit"] + 15 * levels["market"] + 10 * levels["commerce"],
        "blockers": blockers,
        "post_count": len(posts),
        "rate_sample_count": len(rates),
        "median_engagement_percent": median(rates) if len(rates) >= 3 else None,
        "median_views": typical_views,
        "representative_post_id": representative["id"] if representative else None,
        "representative_views": representative["views"] if representative else None,
        "is_recent_high_point": spike,
    }


def sort_key(row):
    rate = row["median_engagement_percent"]
    views = row["median_views"]
    return (
        -row["score"], rate is None, -(rate or 0),
        views is None, -(views or 0), row["id"],
    )


def rank(payload):
    as_of = timestamp(payload.get("as_of"))
    if as_of is None:
        raise ValueError("as_of must be an ISO 8601 timestamp with timezone")
    ids = [candidate["id"] for candidate in payload["candidates"]]
    if any(not isinstance(account_id, str) or not account_id for account_id in ids):
        raise ValueError("candidate IDs must be nonempty strings")
    if len(set(ids)) != len(ids):
        raise ValueError("merge duplicate candidate IDs before ranking")
    rows = sorted((summarize(candidate, as_of) for candidate in payload["candidates"]), key=sort_key)
    return {
        "as_of": payload["as_of"],
        "ready": [row for row in rows if not row["blockers"]],
        "verify": [row for row in rows if row["blockers"]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        result = rank(data)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
