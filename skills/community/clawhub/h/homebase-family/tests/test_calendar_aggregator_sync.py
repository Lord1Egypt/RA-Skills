"""
test_calendar_aggregator_sync.py — sync_with_google_calendar() event titling.

An event with no `summary` (e.g. a work calendar whose admin policy strips
titles from synced busy blocks) syncs with the literal title "Untitled".
These events are deliberately KEPT in the shared calendar cache — conflict
checks against real busy time (e.g. the morning briefing's schedule view)
still need their time slot to avoid treating a real, if unlabeled, meeting
as free. It's the *display* layers (morning briefing, get_events_for_date,
get_next_event — see their own test files) that filter "Untitled" out
before anything reaches the user.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from features.calendar.calendar_aggregator import FamilyCalendarAggregator


def _mock_google_events(items):
    """Patch the single gog call the aggregator makes, returning `items`.

    One seam since 2026-09-07. This used to need two patches — the credential
    builder and googleapiclient's `build()` — because the aggregator
    constructed its own Google service. It now calls core.gcal.list_events and
    owns no credentials at all.

    `items` are Google-shaped (start/end as {'dateTime'} or {'date'}), which is
    what gog returns verbatim, so the fixtures below did not have to change.
    """
    return patch("core.gcal.list_events", return_value=items)


class TestUntitledEventsKeptInCache:
    def test_event_with_no_summary_syncs_as_untitled(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.config["supported_calendars"] = [
            {"name": "Work Calendar", "type": "google", "id": "work@x.com", "enabled": True}
        ]

        items = [
            {"id": "e1", "start": {"dateTime": "2026-08-01T09:00:00"}, "end": {"dateTime": "2026-08-01T10:00:00"}},
            {"id": "e2", "summary": "", "start": {"dateTime": "2026-08-01T11:00:00"}, "end": {"dateTime": "2026-08-01T12:00:00"}},
            {"id": "e3", "summary": "Board meeting", "start": {"dateTime": "2026-08-01T14:00:00"}, "end": {"dateTime": "2026-08-01T15:00:00"}},
        ]
        with _mock_google_events(items):
            agg.sync_with_google_calendar()

        titles = {e["title"] for e in agg.calendar.values()}
        assert titles == {"Untitled", "Board meeting"}
        # The time slot is still there for busy-block/conflict checks.
        assert agg.calendar["e1"]["time"] == "09:00"
        assert agg.calendar["e2"]["time"] == "11:00"


class TestSyncFreshnessTTL:
    """The TTL short-circuit returns True — the same value a real sync returns
    — without contacting Google at all. Callers cannot tell the two apart, and
    none of it had a test: the marker guard, the force bypass, and the
    detect_restaurants opt-in were all unexercised."""

    def _one_calendar(self, agg):
        agg.config["supported_calendars"] = [
            {"name": "Family Calendar", "type": "google", "id": "f@x.com", "enabled": True}
        ]

    def test_a_fresh_marker_skips_the_api_call(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        self._one_calendar(agg)
        agg._record_sync()
        with _mock_google_events([]) as fetch:
            assert agg.sync_with_google_calendar() is True
        fetch.assert_not_called()

    def test_force_bypasses_a_fresh_marker(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        self._one_calendar(agg)
        agg._record_sync()
        with _mock_google_events([]) as fetch:
            agg.sync_with_google_calendar(force=True)
        fetch.assert_called()

    def test_a_total_outage_does_not_mark_the_sync_fresh(self, tmp_skill_dir):
        """Otherwise one outage suppresses every retry for the whole TTL."""
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        self._one_calendar(agg)
        with patch("core.gcal.list_events", side_effect=Exception("503")):
            agg.sync_with_google_calendar()
        assert not os.path.exists(agg.sync_marker_file)

    def test_an_outage_is_reported_to_the_caller(self, tmp_skill_dir):
        """Returned True whatever happened, so a briefing built on a stale or
        empty cache could not say so — an empty cache read as an empty day."""
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        self._one_calendar(agg)
        with patch("core.gcal.list_events", side_effect=Exception("503")):
            assert agg.sync_with_google_calendar(force=True) is False
        with _mock_google_events([]):
            assert agg.sync_with_google_calendar(force=True) is True

    def test_a_partial_outage_does_not_mark_the_sync_fresh(self, tmp_skill_dir):
        """Freshness has to mean EVERY enabled calendar is fresh. With a
        per-calendar token refresh, one failing while the other succeeds is the
        plausible case, and `any_succeeded` then served a cache holding stale
        data for the failed calendar to every non-forced reader."""
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.config["supported_calendars"] = [
            {"name": "Family Calendar", "type": "google", "id": "f@x.com", "enabled": True},
            {"name": "Work Calendar", "type": "google", "id": "w@x.com", "enabled": True},
        ]
        # First calendar returns cleanly, second raises: the mixed case that
        # `any_succeeded` used to mark fresh.
        with patch("core.gcal.list_events", side_effect=[[], Exception("503")]):
            agg.sync_with_google_calendar()
        assert not os.path.exists(agg.sync_marker_file)

    def test_a_corrupt_marker_falls_open_to_a_real_sync(self, tmp_skill_dir):
        """The marker is a disposable cache. A shape it cannot read must mean
        "sync now", not AttributeError out of every calendar tool."""
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        self._one_calendar(agg)
        with open(agg.sync_marker_file, "w") as f:
            f.write('"not a dict"')
        assert agg._seconds_since_sync() is None
        with _mock_google_events([]) as fetch:
            agg.sync_with_google_calendar()
        fetch.assert_called()


class TestRestaurantDetectionIsOptIn:
    """_detect_restaurant_events is a WRITE. It used to run on every sync, so
    asking "what's on today" appended to restaurants.json."""

    def test_a_read_only_sync_does_not_write_restaurants(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.config["supported_calendars"] = []
        with patch.object(agg, "_detect_restaurant_events") as det:
            agg.sync_with_google_calendar(force=True)
        det.assert_not_called()

    def test_opting_in_runs_detection(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.config["supported_calendars"] = []
        with patch.object(agg, "_detect_restaurant_events") as det:
            agg.sync_with_google_calendar(force=True, detect_restaurants=True)
        det.assert_called_once()


class TestDisabledCalendarsAreEvicted:
    """Disabling a calendar must remove its events, not merely stop refreshing
    them.

    The per-calendar invalidation is deliberately narrow: it drops only events
    from calendars it actually synced, so one calendar failing does not empty
    the briefing. The gap that left was that a DISABLED calendar is never
    synced, so nothing ever dropped its rows. Turning off the work calendar on
    2026-09-07 stopped 225 events being refreshed and removed none of them —
    they would have aged in the cache indefinitely, still visible to every
    reader.
    """

    def test_events_from_a_disabled_calendar_are_dropped(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.config["supported_calendars"] = [
            {"name": "Family Calendar", "type": "google", "id": "f@x.com", "enabled": True},
            {"name": "Work Calendar", "type": "google", "id": "w@x.com", "enabled": False},
        ]
        # A leftover from when Work was enabled.
        agg.calendar["old"] = {
            "id": "old", "title": "Standup", "date": "2026-09-07",
            "calendar_source": "Work Calendar",
        }
        with _mock_google_events([]):
            agg.sync_with_google_calendar(force=True)
        assert "old" not in agg.calendar, "disabled calendar's events survived"

    def test_events_from_an_enabled_calendar_are_untouched_by_eviction(self, tmp_skill_dir):
        """Eviction keys on configuration, not on whether a sync succeeded —
        a calendar that is enabled but failing keeps its cached events."""
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.config["supported_calendars"] = [
            {"name": "Family Calendar", "type": "google", "id": "f@x.com", "enabled": True},
        ]
        agg.calendar["keep"] = {
            "id": "keep", "title": "Dentist", "date": "2026-10-30",   # outside the window
            "calendar_source": "Family Calendar",
        }
        with patch("core.gcal.list_events", side_effect=Exception("503")):
            agg.sync_with_google_calendar(force=True)
        assert "keep" in agg.calendar, "a failing calendar lost its cache"



class TestCancelledOngoingEvents:
    """Eviction matched on START date only, so an event that began before the
    window — a trip already under way — was never dropped, even when Google
    stopped returning it. Travel mode then ran on for a cancelled trip."""

    def _seed_trip(self, agg, start_days_ago, end_days_ahead):
        from datetime import datetime, timedelta
        today = datetime.now().date()
        agg.config["supported_calendars"] = [
            {"name": "Family Calendar", "type": "google", "id": "f@x.com", "enabled": True}
        ]
        agg.calendar["trip"] = {
            "id": "trip", "title": "Trip to Seattle",
            "date": (today - timedelta(days=start_days_ago)).isoformat(),
            "end_date": (today + timedelta(days=end_days_ahead)).isoformat(),
            "calendar_source": "Family Calendar",
        }

    def test_cancelled_trip_already_under_way_is_dropped(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        self._seed_trip(agg, start_days_ago=5, end_days_ahead=2)
        with _mock_google_events([]):
            agg.sync_with_google_calendar(force=True)
        assert "trip" not in agg.calendar

    def test_a_trip_that_ended_before_the_window_is_kept(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        self._seed_trip(agg, start_days_ago=10, end_days_ahead=-5)
        with _mock_google_events([]):
            agg.sync_with_google_calendar(force=True)
        assert "trip" in agg.calendar

    def test_a_failed_sync_keeps_the_trip(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        self._seed_trip(agg, start_days_ago=5, end_days_ahead=2)
        with patch("core.gcal.list_events", side_effect=Exception("503")):
            agg.sync_with_google_calendar(force=True)
        assert "trip" in agg.calendar


# ─── 2026-11-28 audit ─────────────────────────────────────────────────────────

class TestDisablingTheLastCalendar:
    """C1: with every calendar disabled nothing was fetched, so the eviction
    was never saved and the events came back on the next load."""

    def test_eviction_persists_with_no_enabled_calendar(self, tmp_skill_dir):
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.config["supported_calendars"] = [
            {"name": "Work Calendar", "type": "google", "id": "w@x.com", "enabled": True}]
        item = {"id": "w1", "summary": "Standup",
                "start": {"dateTime": "2026-08-01T09:00:00"}, "end": {"dateTime": "2026-08-01T09:15:00"}}
        with _mock_google_events([item]):
            agg.sync_with_google_calendar(force=True)
        assert "w1" in FamilyCalendarAggregator(str(tmp_skill_dir)).calendar

        agg.config["supported_calendars"][0]["enabled"] = False
        with _mock_google_events([]) as fetch:
            agg.sync_with_google_calendar(force=True)
        fetch.assert_not_called()
        assert "w1" not in FamilyCalendarAggregator(str(tmp_skill_dir)).calendar

    def test_eviction_persists_when_the_enabled_calendar_fails(self, tmp_skill_dir):
        """A failed fetch keeps that calendar's cache; the disabled one's
        events still go, and stay gone."""
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.calendar = {
            "w1": {"id": "w1", "date": "2026-08-01", "calendar_source": "Work Calendar"},
            "f1": {"id": "f1", "date": "2026-08-01", "calendar_source": "Family Calendar"},
        }
        agg.save_calendar()
        agg.config["supported_calendars"] = [
            {"name": "Family Calendar", "type": "google", "id": "f@x.com", "enabled": True},
            {"name": "Work Calendar", "type": "google", "id": "w@x.com", "enabled": False}]
        with patch("core.gcal.list_events", side_effect=Exception("503")):
            agg.sync_with_google_calendar(force=True)
        reloaded = FamilyCalendarAggregator(str(tmp_skill_dir)).calendar
        assert "w1" not in reloaded
        assert "f1" in reloaded


class TestSyncWindowCoversWholeDays:
    """C2: at noon the fetch ran from noon yesterday, while replacement
    covered all of yesterday, so a cached 9 AM event yesterday was dropped
    without Google being asked about it."""

    def test_fetch_window_is_local_midnight_to_midnight(self, tmp_skill_dir):
        from datetime import date, datetime, timedelta
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.config["supported_calendars"] = [
            {"name": "Family Calendar", "type": "google", "id": "f@x.com", "enabled": True}]
        with _mock_google_events([]) as fetch:
            agg.sync_with_google_calendar(force=True)
        _, time_min, time_max = fetch.call_args.args[:3]
        t_min, t_max = datetime.fromisoformat(time_min), datetime.fromisoformat(time_max)
        today = date.today()
        assert t_min.tzinfo is not None and t_max.tzinfo is not None
        assert (t_min.date(), t_min.hour, t_min.minute) == (today - timedelta(days=1), 0, 0)
        assert (t_max.date(), t_max.hour, t_max.minute) == (today + timedelta(days=31), 0, 0)

    def test_yesterday_morning_survives_when_google_returns_it(self, tmp_skill_dir):
        from datetime import date, timedelta
        y = (date.today() - timedelta(days=1)).isoformat()
        agg = FamilyCalendarAggregator(str(tmp_skill_dir))
        agg.config["supported_calendars"] = [
            {"name": "Family Calendar", "type": "google", "id": "f@x.com", "enabled": True}]
        item = {"id": "m1", "summary": "Swim",
                "start": {"dateTime": f"{y}T09:00:00"}, "end": {"dateTime": f"{y}T10:00:00"}}
        with _mock_google_events([item]):
            agg.sync_with_google_calendar(force=True)
        assert "m1" in agg.calendar
