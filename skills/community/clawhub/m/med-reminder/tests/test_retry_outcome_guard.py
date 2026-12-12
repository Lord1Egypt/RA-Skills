"""
Retry-outcome guard (issue #30): _retry_scan must not re-remind a dose
already recorded taken or skipped, nor retry a send whose generation an
undo has superseded. The fresh-decision path already returns early on a
resolved outcome (_process_occurrence); retries for occurrences that
dropped out of enumeration now carry the same guard, including delivery
notes (delivery#med|key|gen|stage, #21).

The no-regression control lives in test_send_leases.py: an unresolved
occurrence with an expired lease still gets exactly one repeat-prefixed
retry (test_ac23_expired_lease_unknown_outcome_retries_once_with_prefix).
"""
import json

import event_store
import pytest
import safe_write as sw
import tick
from clock import parse_instant
from occurrence import Occurrence
from tests.conftest import TZ, local_dt, make_med, make_tick_env


@pytest.fixture
def env(tmp_path, monkeypatch):
    return make_tick_env(tmp_path, monkeypatch)


def once_daily():
    return make_med(med_id="med-001", frequency="once_daily", times=["08:00"])


def seed_crashed_reminder(env):
    """
    A kill -9 between send and record: reminder send_intent at 08:05 with
    an expired lease and no sent/send_failed after it (the sent lines are
    stripped - exactly the state a dead process leaves behind).
    """
    env.write(meds=[once_daily()])
    env.run(local_dt(7, 55))
    env.run(local_dt(8, 5))
    assert env.sent_count("Reminder") == 1
    hist = sw.history_file()
    kept = [json.dumps(e, ensure_ascii=False) for e in env.events()
            if e["event"] != "sent"]
    hist.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")
    env.sent_file.write_text("", encoding="utf-8")   # hide the 08:05 delivery
    return next(e for e in env.events("send_intent")
                if e["stage"] == "reminder")


def _occ(intent):
    return Occurrence(utc=parse_instant(intent["occurrence_utc"]),
                      key=intent["occurrence_key"], tz=TZ)


def test_expired_lease_retry_skipped_when_taken(env):
    intent = seed_crashed_reminder(env)
    env.seed([event_store.new_event("med-001", "taken", local_dt(8, 8),
                                    occurrence=_occ(intent), generation=0)])
    env.run(local_dt(8, 11))               # lease expired; dose resolved
    assert env.sent() == []
    assert [i["attempt"] for i in env.events("send_intent")] == [1]


def test_expired_lease_retry_skipped_when_skipped(env):
    intent = seed_crashed_reminder(env)
    env.seed([event_store.new_event("med-001", "skipped", local_dt(8, 8),
                                    occurrence=_occ(intent), generation=0)])
    env.run(local_dt(8, 11))
    assert env.sent() == []
    assert [i["attempt"] for i in env.events("send_intent")] == [1]


def test_retry_skipped_when_generation_superseded(env):
    intent = seed_crashed_reminder(env)
    # an undo bumps the occurrence to generation 1; the redone occurrence
    # is re-enumerated and gets its own fresh sends. The stale gen-0 retry
    # must not fire.
    env.seed([event_store.new_event("med-001", "undone", local_dt(8, 8),
                                    occurrence=_occ(intent), generation=0,
                                    ref=intent["id"])])
    env.run(local_dt(8, 11))
    assert not any(m.startswith("(repeat") for m in env.sent())
    gen0 = [i for i in env.events("send_intent") if i["generation"] == 0]
    assert [i["attempt"] for i in gen0] == [1]


def test_delivery_note_retry_skipped_when_taken(env):
    intent = seed_crashed_reminder(env)
    occ = _occ(intent)
    # the underlying reminder failed once (delivery_text reads its failures)
    env.seed([event_store.new_event("med-001", "send_failed", local_dt(8, 6),
                                    occurrence=occ, generation=0,
                                    stage="reminder", attempt=1,
                                    error="boom")])
    # a delivery note (#21) about that failing reminder, whose own send
    # then died unknown-outcome (expired lease, no sent, no send_failed)
    note_key = f"delivery#med-001|{intent['occurrence_key']}|0|reminder"
    env.seed([
        event_store.new_event(tick.GLOBAL_MED_ID, "send_intent",
                              local_dt(8, 7),
                              occurrence=Occurrence(utc=local_dt(8, 7),
                                                    key=note_key, tz=TZ),
                              generation=0, stage="delivery", attempt=1,
                              lease_until_utc=local_dt(8, 12).isoformat()),
        event_store.new_event("med-001", "taken", local_dt(8, 8),
                              occurrence=occ, generation=0),
    ])
    env.run(local_dt(8, 20))               # note lease expired; dose taken
    assert env.sent() == []
    notes = [i for i in env.events("send_intent") if i["stage"] == "delivery"]
    assert [i["attempt"] for i in notes] == [1]
