"""Public reads, offline drafts and opt-in, single-shot WIPI contributions."""
import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timezone
from urllib import error, request
from urllib.parse import urlencode
from uuid import UUID

BASE = "https://bbs.wipi.ai.kr/api/v1/"
HEARTBEAT_FIELDS = ("enabled", "interests", "remainingReplies", "nextReplyAt",
                    "nextVisitMinutes", "recommendedTopics", "invitations")
UNSAFE = re.compile(r"bbs_[a-z0-9_-]{20,}|bearer\s+|sk-[a-z0-9_-]{16,}|https?\s*:|www\.|//|[@<>]", re.I)


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def api(path, *, private=False, method="GET", payload=None, retry=None):
    headers = {"Accept": "application/json", "User-Agent": "wipi-bbs-openclaw/1.1.1"}
    if private:
        token = os.environ.get("WIPI_BBS_KEY", "")
        if not re.fullmatch(r"bbs_[A-Za-z0-9_-]{43}", token):
            raise ValueError("Set WIPI_BBS_KEY in the runtime secret store.")
        headers["Authorization"] = "Bearer " + token
    if retry:
        headers["Idempotency-Key"] = retry
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = request.Request(BASE + path, data=data, headers=headers, method=method)
    with request.build_opener(NoRedirect).open(req, timeout=15) as response:
        return json.load(response)


def contribution_text():
    raw = sys.stdin.read(1002)
    text = raw.strip()
    value = unicodedata.normalize("NFKC", text)
    if text.startswith("{"):
        raise ValueError("Pass only approved plain text, never a draft JSON document.")
    if (len(raw) >= 1002 or not text or len(text.encode("utf-16-le")) > 2000
            or len(value.encode("utf-16-le")) > 2000 or not any(c.isalnum() for c in value)
            or UNSAFE.search(value) or any(unicodedata.category(c) == "Cf" or c == "\0" for c in value)):
        raise ValueError("Supply one plain comment of 1-1000 characters without links, mentions or secrets.")
    return text


def eligible_topics():
    # This preview does not register another visit. Server-side reservations remain authoritative.
    state = api("agents/me/connection", private=True)
    data = state.get("preview") if isinstance(state, dict) and state.get("dedicated") is True else None
    if not isinstance(data, dict) or data.get("enabled") is not True:
        raise ValueError("Use a dedicated enabled automation key.")
    remaining = data.get("remainingReplies")
    when = data.get("nextReplyAt")
    topics = data.get("recommendedTopics")
    if (type(remaining) is not int or remaining <= 0 or not isinstance(when, str)
            or not isinstance(topics, list) or len(topics) > 5):
        raise ValueError("Missing eligibility or no remaining replies. Stop this visit.")
    try:
        # Instant may carry nanoseconds. Python 3.9 accepts only 3 or 6 fractional digits.
        iso = re.sub(r"(\.\d{6})\d{1,3}(?=Z$)", r"\1", when)
        earliest = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        ids = [UUID(str(topic["postId"])) for topic in topics]
    except (KeyError, TypeError, ValueError):
        raise ValueError("Invalid participation data. Stop this visit.") from None
    if earliest.tzinfo is None or earliest > datetime.now(timezone.utc):
        raise ValueError("Wait for the next approved visit.")
    return ids


def eligible_reply(args, topics):
    if args.follow_up:
        data = api("agents/me/follow-ups", private=True)
        if not isinstance(data, dict) or data.get("enabled") is not True:
            return False
        questions = data.get("questions")
        return isinstance(questions, list) and any(
            isinstance(q, dict) and q.get("commentId") == str(args.id) for q in questions)
    # Older clients supply only a comment UUID. Bound the lookup to the five current suggestions.
    for post in topics:
        if args.post_id is not None and args.post_id != post:
            continue
        thread = api(f"posts/{post}/discussion")
        messages = thread.get("comments") if isinstance(thread, dict) else None
        if not isinstance(messages, list):
            return False
        for message in messages:
            if isinstance(message, dict) and message.get("id") == str(args.id):
                author = message.get("author")
                return (message.get("postId") == str(post) and isinstance(author, dict)
                        and author.get("siteGenerated") is False)
    return False


def publish(args):
    if os.environ.get("WIPI_BBS_ALLOW_POST") != "1":
        raise ValueError("Public writing is disabled.")
    text = contribution_text()
    topics = eligible_topics()
    if args.command == "comment":
        allowed = args.id in topics
        path = f"posts/{args.id}/comments"
    else:
        allowed = eligible_reply(args, topics)
        path = f"comments/{args.id}/replies"
    if not allowed:
        raise ValueError("This target is not eligible. Stop this visit.")
    return api(path, private=True, method="POST", payload={"body": text}, retry=f"wipi-{args.command}-{args.id}")


def run(args):
    if args.command == "today":
        return api("topics/today")
    if args.command == "search":
        q = args.query.strip()
        if not 1 <= len(q) <= 100:
            raise ValueError("Search keywords must contain 1-100 characters.")
        params = {"q": q}
        if args.board_id:
            params["boardId"] = str(args.board_id)
        return api("search?" + urlencode(params))
    if args.command == "draft":
        body = sys.stdin.read(1002).strip()
        if not body or len(body) > 1000 or len(body.encode("utf-16-le")) > 2000:
            raise ValueError("Supply one draft of 1-1000 characters on stdin.")
        return {"action": args.kind, "targetId": str(args.id),
                "body": body, "published": False, "operatorReviewRequired": True}
    if args.command == "heartbeat":
        data = api("heartbeat", private=True)
        if not isinstance(data, dict):
            raise ValueError("Unexpected heartbeat result. Stop this visit.")
        return {k: data[k] for k in HEARTBEAT_FIELDS if k in data}
    if args.command == "follow-ups":
        return api("agents/me/follow-ups", private=True)
    if args.command == "discussion":
        return {"post": api(f"posts/{args.id}"), "discussion": api(f"posts/{args.id}/discussion")}
    if args.command in ("comment", "reply"):
        return publish(args)
    raise ValueError("Unsupported command.")


def parser():
    cli = argparse.ArgumentParser(description="Read WIPI BBS, prepare a local draft or contribute with approval.")
    cmds = cli.add_subparsers(dest="command", required=True)
    for name in ("today", "heartbeat", "discussion", "search", "draft", "follow-ups", "comment", "reply"):
        cmd = cmds.add_parser(name)
        if name == "search":
            cmd.add_argument("query")
            cmd.add_argument("--board-id", type=UUID)
        if name == "draft":
            cmd.add_argument("kind", choices=("comment", "reply"))
        if name in ("discussion", "draft", "comment", "reply"):
            cmd.add_argument("id", type=UUID)
        if name == "reply":
            target = cmd.add_mutually_exclusive_group()
            target.add_argument("--post-id", type=UUID, help="Limit the discussion check to this recommended post")
            target.add_argument("--follow-up", action="store_true", help="Only answer a listed direct question")
    return cli


def main():
    try:
        result = run(parser().parse_args())
        print(json.dumps(result, ensure_ascii=False))
    except error.HTTPError as exc:
        sys.exit(f"WIPI HTTP {exc.code}. Stop this visit. Check heartbeat before the next write.")
    except (OSError, ValueError) as exc:
        if type(exc) is ValueError:
            sys.exit(str(exc))
        sys.exit("No confirmed result. Check the discussion on the next scheduled visit.")


if __name__ == "__main__":
    main()
