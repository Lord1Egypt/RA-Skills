"""Organize explicitly logged discussion topics and follow-up states."""

import re

from skills.video_review_runtime.scripts.measurements import bounded, main, one_of
from skills.video_review_runtime.scripts.time_records import ordered_records

EVENTS = ("raised", "acknowledged", "agreed", "reopened")


def topic_label(value):
    if not re.fullmatch("[A-Za-z0-9_-]{1,32}", value):
        raise ValueError("Use a short topic label without names or free text.")
    return value


def summarize(source):
    rows = ordered_records(source, {"time_s": bounded(0, 86400),
                                     "topic": topic_label, "event": one_of(*EVENTS)}, minimum=1)
    latest = {}
    for when, topic, event in rows:
        previous = latest.get(topic)
        if previous is None and event != "raised":
            raise ValueError("Introduce a topic with raised.")
        if previous is not None and (
            (event == "reopened" and previous["status"] != "agreed")
            or (previous["status"] == "agreed" and event != "reopened")
        ):
            raise ValueError("Reopen a topic before changing its agreement state.")
        latest[topic] = {"status": event, "time_s": when}
    return {"topic_states": latest, "needs_follow_up": [topic for topic, state in latest.items()
                                                        if state["status"] != "agreed"]}


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smyx-family-conflict-aftercare-suggest-analysis", lambda: main('Discussion follow-up log', summarize)))
