"""
test_weekly_meal_planner.py — Unit tests for weekly_meal_planner.py

Covers:
  - generate_weekly_plan(): structure, meal-rule compliance, egg-rule
  - save_pending() / load_pending(): round-trip, status filtering
  - lock_plan(): writes locked file, marks pending as approved
  - cmd_approve(): locks pending plan, returns formatted message
  - cmd_revise(): does not apply changes itself; returns a NEEDS_REVISION
    instruction naming save_meal_plan; at MAX_REVISIONS it asks, never locks
  - get_todays_meals_from_locked_plan(): valid week, stale week, missing file
"""
import json
import sys
from datetime import datetime, date, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch


sys.path.insert(0, str(Path(__file__).parent.parent))


with patch("core.config_loader._load_config") as _mc:
    from conftest import MINIMAL_CONFIG
    from core.config_loader import Config
    _mc.return_value = Config(MINIMAL_CONFIG)
    import features.meals.weekly_meal_planner as wmp


DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


# ─── generate_weekly_plan ─────────────────────────────────────────────────────

class TestGenerateWeeklyPlan:
    def _with_empty_tracker(self):
        """
        Return a patch that gives a tracker with empty history but a real
        config-driven resolver. The new ``generate_weekly_plan`` calls
        ``get_weekly_pool`` on the tracker, which needs real menu data —
        the old "mock everything" pattern returns MagicMock objects that
        can't be iterated. We construct a bare MealTracker that has the
        live config singleton plus empty history/learned state, and route
        the relevant methods through it.
        """
        from features.meals.meal_tracker import MealTracker as RealMT
        real = RealMT.__new__(RealMT)
        real.history = {}
        real.learned = {}
        real.config  = wmp.config

        mt = MagicMock()
        mt.get_recent_meals.return_value = []
        mt.get_weekly_pool.side_effect   = lambda days=7: real.get_weekly_pool(days=days)
        return patch("features.meals.weekly_meal_planner.MealTracker", return_value=mt)

    def test_has_all_seven_days(self):
        with self._with_empty_tracker():
            plan = wmp.generate_weekly_plan()
        assert set(plan.keys()) == set(DAYS)

    def test_each_day_has_both_kids(self):
        with self._with_empty_tracker():
            plan = wmp.generate_weekly_plan()
        for day in DAYS:
            assert "ana" in plan[day]
            assert "ben" in plan[day]

    def test_each_kid_has_all_meals(self):
        with self._with_empty_tracker(), \
             patch.object(wmp.config, '_data', {**wmp.config._data, "meals": {"include_dinner": True, "dinner_options": ["Dal rice", "Chapati with dal", "Dosa"]}}):
            plan = wmp.generate_weekly_plan()
        for day in DAYS:
            for kid in ("ana", "ben"):
                assert "breakfast" in plan[day][kid]
                assert "lunch" in plan[day][kid]
                assert "dinner" in plan[day][kid]
                assert "side" in plan[day][kid]

    def test_egg_rule_no_egg_lunch_on_egg_breakfast(self):
        """When Ana has eggs at breakfast, 'Egg bites' must not appear at lunch."""
        # Run many times to catch randomness
        with self._with_empty_tracker():
            for _ in range(30):
                plan = wmp.generate_weekly_plan()
                for day in DAYS:
                    a = plan[day]["ana"]
                    if "egg" in a["breakfast"].lower():
                        assert "egg" not in a["lunch"].lower(), (
                            f"Egg at lunch on day {day} despite egg at breakfast"
                        )

    def test_ben_lunch_is_from_resolved_pool(self):
        """Ben's lunch picks must come from the resolved pool (khichdi
        rotations plus any explicit lunch.options like Dalia)."""
        from features.meals.meal_tracker import MealTracker
        real = MealTracker.__new__(MealTracker)
        real.history = {}
        real.learned = {}
        real.config  = wmp.config
        kid = next(k for k in wmp.config.kids if k.name.lower() == "ben")
        valid = set(real._approved_options_for(kid, "lunch"))
        with self._with_empty_tracker():
            plan = wmp.generate_weekly_plan()
        for day in DAYS:
            assert plan[day]["ben"]["lunch"] in valid, \
                f"Ben lunch on {day} was {plan[day]['ben']['lunch']!r}, not in {valid}"

    def test_meals_from_config_options(self):
        dinner_opts = ["Dal rice", "Chapati with dal", "Dosa"]
        with self._with_empty_tracker(), \
             patch.object(wmp.config, '_data', {**wmp.config._data, "meals": {"include_dinner": True, "dinner_options": dinner_opts}}):
            plan = wmp.generate_weekly_plan()
        for day in DAYS:
            a_b = plan[day]["ana"]["breakfast"]
            assert a_b != "TBD", f"Ana breakfast is TBD on {day}"
            for kid in ("ana", "ben"):
                assert plan[day][kid]["dinner"] in dinner_opts, (
                    f"{kid} dinner {plan[day][kid]['dinner']!r} not from config"
                )

    def test_dinner_absent_when_include_dinner_false(self):
        """When include_dinner is False, plan entries should not have a dinner field."""
        with self._with_empty_tracker(), \
             patch.object(wmp.config, '_data', {**wmp.config._data, "meals": {"include_dinner": False, "dinner_options": []}}):
            plan = wmp.generate_weekly_plan()
        for day in DAYS:
            for kid in ("ana", "ben"):
                assert "dinner" not in plan[day][kid], (
                    f"dinner should be absent for {kid} on {day} when include_dinner=False"
                )


# ─── save_pending / load_pending ─────────────────────────────────────────────

class TestPendingState:
    def test_round_trip(self, tmp_path, monkeypatch, sample_weekly_plan):
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "pending.json"))
        monkeypatch.setattr(wmp, "HOUSEHOLD_DIR", str(tmp_path))
        wmp.save_pending(sample_weekly_plan, revision=0)
        loaded = wmp.load_pending()
        assert loaded is not None
        assert loaded["status"] == "pending"
        assert loaded["revision"] == 0
        assert "monday" in loaded["plan"]

    def test_load_returns_none_when_file_missing(self, tmp_path, monkeypatch):
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "no_file.json"))
        assert wmp.load_pending() is None

    def test_load_returns_none_when_status_not_pending(self, tmp_path, monkeypatch):
        pf = tmp_path / "pending.json"
        pf.write_text(json.dumps({"status": "approved", "plan": {}, "revision": 0}))
        monkeypatch.setattr(wmp, "PENDING_FILE", str(pf))
        assert wmp.load_pending() is None

    def test_revision_increments_correctly(self, tmp_path, monkeypatch, sample_weekly_plan):
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "pending.json"))
        monkeypatch.setattr(wmp, "HOUSEHOLD_DIR", str(tmp_path))
        wmp.save_pending(sample_weekly_plan, revision=1)
        loaded = wmp.load_pending()
        assert loaded["revision"] == 1


# ─── lock_plan ────────────────────────────────────────────────────────────────

class TestLockPlan:
    def test_writes_locked_file(self, tmp_path, monkeypatch, sample_weekly_plan):
        locked_file = tmp_path / "weekly_meal_plan.json"
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(locked_file))
        monkeypatch.setattr(wmp, "HOUSEHOLD_DIR", str(tmp_path))
        wmp.lock_plan(sample_weekly_plan, reason="family_approved")
        assert locked_file.exists()
        data = json.loads(locked_file.read_text())
        assert data["locked_reason"] == "family_approved"
        assert "monday" in data["plan"]

    def test_marks_pending_as_approved(self, tmp_path, monkeypatch, sample_weekly_plan):
        pending_file = tmp_path / "pending.json"
        locked_file  = tmp_path / "weekly_meal_plan.json"
        monkeypatch.setattr(wmp, "PENDING_FILE", str(pending_file))
        monkeypatch.setattr(wmp, "LOCKED_FILE",  str(locked_file))
        monkeypatch.setattr(wmp, "HOUSEHOLD_DIR", str(tmp_path))

        wmp.save_pending(sample_weekly_plan, revision=0)
        wmp.lock_plan(sample_weekly_plan, reason="test")

        pending = json.loads(pending_file.read_text())
        assert pending["status"] == "approved"

    def test_records_week_of_next_monday(self, tmp_path, monkeypatch, sample_weekly_plan):
        locked_file = tmp_path / "weekly_meal_plan.json"
        monkeypatch.setattr(wmp, "LOCKED_FILE",  str(locked_file))
        monkeypatch.setattr(wmp, "HOUSEHOLD_DIR", str(tmp_path))
        wmp.lock_plan(sample_weekly_plan)
        data = json.loads(locked_file.read_text())
        # week_of should be a Monday
        week_of = datetime.strptime(data["week_of"], "%Y-%m-%d").date()
        assert week_of.weekday() == 0  # Monday == 0


# ─── cmd_approve ──────────────────────────────────────────────────────────────

def _frozen_now(monkeypatch, when: datetime):
    class _Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return when
    monkeypatch.setattr(wmp, "datetime", _Frozen)


class TestCmdApprove:
    def test_weekend_draft_approved_monday_is_the_week_it_names(
            self, tmp_path, monkeypatch, sample_weekly_plan):
        """Drafted Sat Oct 17, approved Mon Oct 19: the message said "Week of
        Oct 19" but the plan was stored as Oct 26, so Oct 19 had no plan."""
        pf = tmp_path / "pending.json"
        lf = tmp_path / "weekly_meal_plan.json"
        monkeypatch.setattr(wmp, "PENDING_FILE",  str(pf))
        monkeypatch.setattr(wmp, "LOCKED_FILE",   str(lf))
        monkeypatch.setattr(wmp, "HOUSEHOLD_DIR", str(tmp_path))

        _frozen_now(monkeypatch, datetime(2026, 10, 17, 18, 0))
        draft = wmp.format_plan_for_whatsapp(sample_weekly_plan,
                                             week_of=wmp.save_pending(sample_weekly_plan))
        wmp.save_pending(sample_weekly_plan, revision=1)  # a revision keeps the week
        _frozen_now(monkeypatch, datetime(2026, 10, 19, 9, 0))
        locked = wmp.cmd_approve()

        assert "Oct 19" in draft and "Oct 19" in locked
        assert json.loads(lf.read_text())["week_of"] == "2026-10-19"

    def test_locks_pending_plan(self, tmp_path, monkeypatch, sample_weekly_plan):
        pf = tmp_path / "pending.json"
        lf = tmp_path / "weekly_meal_plan.json"
        monkeypatch.setattr(wmp, "PENDING_FILE",  str(pf))
        monkeypatch.setattr(wmp, "LOCKED_FILE",   str(lf))
        monkeypatch.setattr(wmp, "HOUSEHOLD_DIR", str(tmp_path))

        wmp.save_pending(sample_weekly_plan, revision=0)
        result = wmp.cmd_approve()

        assert lf.exists()
        assert "Locked" in result or "locked" in result.lower()

    def test_returns_message_when_no_pending(self, tmp_path, monkeypatch):
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "no_file.json"))
        result = wmp.cmd_approve()
        assert "No pending" in result


# ─── cmd_revise ───────────────────────────────────────────────────────────────

class TestCmdRevise:
    def test_does_not_modify_pending_and_names_save_meal_plan(self, tmp_path, monkeypatch, sample_weekly_plan):
        """cmd_revise cannot apply a free-text edit itself (no model
        reasoning in this Python layer, CLAUDE.md #2) — it must return an
        instruction for the agent instead of silently no-op'ing while
        claiming success (that was the bug: revision got bumped and a
        "Revised Plan" message sent even though nothing changed)."""
        pf = tmp_path / "pending.json"
        lf = tmp_path / "weekly_meal_plan.json"
        monkeypatch.setattr(wmp, "PENDING_FILE",  str(pf))
        monkeypatch.setattr(wmp, "LOCKED_FILE",   str(lf))
        monkeypatch.setattr(wmp, "HOUSEHOLD_DIR", str(tmp_path))
        wmp.save_pending(sample_weekly_plan, revision=0)

        result = wmp.cmd_revise("swap monday breakfast for Ana to Oats")

        assert result.startswith("NEEDS_REVISION:")
        assert "save_meal_plan" in result
        assert "swap monday breakfast for Ana to Oats" in result

        # Must not have touched the pending file — revision stays 0.
        loaded = wmp.load_pending()
        assert loaded["revision"] == 0

    def test_max_revisions_asks_instead_of_locking(self, tmp_path, monkeypatch, sample_weekly_plan):
        """At MAX_REVISIONS a change request changes nothing and locks nothing."""
        pf = tmp_path / "pending.json"
        lf = tmp_path / "weekly_meal_plan.json"
        monkeypatch.setattr(wmp, "PENDING_FILE",  str(pf))
        monkeypatch.setattr(wmp, "LOCKED_FILE",   str(lf))
        monkeypatch.setattr(wmp, "HOUSEHOLD_DIR", str(tmp_path))
        wmp.save_pending(sample_weekly_plan, revision=wmp.MAX_REVISIONS)  # already at max

        result = wmp.cmd_revise("one more change please")

        assert result.startswith("MAX_REVISIONS_REACHED")
        assert "one more change please" in result
        assert not lf.exists()
        assert wmp.load_pending()["revision"] == wmp.MAX_REVISIONS

    def test_returns_message_when_no_pending(self, tmp_path, monkeypatch):
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "no_file.json"))
        result = wmp.cmd_revise("swap lunch")
        assert "No pending" in result


# ─── get_todays_meals_from_locked_plan ───────────────────────────────────────

class TestGetTodaysMealsFromLockedPlan:
    def _write_locked(self, tmp_path, monkeypatch, week_of: str, plan: dict):
        lf = tmp_path / "weekly_meal_plan.json"
        lf.write_text(json.dumps({
            "week_of": week_of,
            "locked_at": "2026-03-23T18:00:00",
            "locked_reason": "family_approved",
            "plan": plan
        }))
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(lf))

    def test_returns_none_when_no_locked_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(tmp_path / "no_file.json"))
        assert wmp.get_todays_meals_from_locked_plan() is None

    def test_returns_todays_meals_when_plan_is_current(self, tmp_path, monkeypatch, sample_weekly_plan):
        today = date.today()
        # Find current Monday
        monday = today - timedelta(days=today.weekday())
        self._write_locked(tmp_path, monkeypatch, monday.strftime("%Y-%m-%d"), sample_weekly_plan)
        result = wmp.get_todays_meals_from_locked_plan()
        assert result is not None
        assert "ana" in result
        assert "ben" in result
        assert "breakfast" in result["ana"]
        assert "lunch" in result["ben"]

    def test_returns_none_when_plan_is_from_different_week(self, tmp_path, monkeypatch, sample_weekly_plan):
        # Use a Monday far in the past
        old_monday = "2025-01-06"
        self._write_locked(tmp_path, monkeypatch, old_monday, sample_weekly_plan)
        assert wmp.get_todays_meals_from_locked_plan() is None

    def test_returns_none_on_corrupt_file(self, tmp_path, monkeypatch):
        lf = tmp_path / "weekly_meal_plan.json"
        lf.write_text("{invalid json{{")
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(lf))
        assert wmp.get_todays_meals_from_locked_plan() is None


# ─── get_meals_for_date ───────────────────────────────────────────────────────

class TestGetMealsForDate:
    def _write_locked(self, tmp_path, monkeypatch, week_of: str, plan: dict):
        lf = tmp_path / "weekly_meal_plan.json"
        lf.write_text(json.dumps({
            "week_of": week_of,
            "locked_at": "2026-07-19T21:05:31",
            "locked_reason": "family_approved",
            "plan": plan
        }))
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(lf))

    def test_returns_none_when_no_locked_file(self, tmp_path, monkeypatch):
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(tmp_path / "no_file.json"))
        assert wmp.get_meals_for_date("2026-07-20") is None

    def test_resolves_correct_weekday_for_given_date(self, tmp_path, monkeypatch, sample_weekly_plan):
        # Week of Monday 2026-07-20; Wednesday is 2026-07-22.
        self._write_locked(tmp_path, monkeypatch, "2026-07-20", sample_weekly_plan)
        result = wmp.get_meals_for_date("2026-07-22")
        assert result == sample_weekly_plan["wednesday"]

    def test_returns_none_when_date_outside_locked_week(self, tmp_path, monkeypatch, sample_weekly_plan):
        self._write_locked(tmp_path, monkeypatch, "2026-07-20", sample_weekly_plan)
        assert wmp.get_meals_for_date("2026-07-28") is None

    def test_invalid_date_string_returns_none(self, tmp_path, monkeypatch, sample_weekly_plan):
        self._write_locked(tmp_path, monkeypatch, "2026-07-20", sample_weekly_plan)
        assert wmp.get_meals_for_date("not-a-date") is None


# ─── 2026-11-28 audit ─────────────────────────────────────────────────────────

class TestNextWeeksApprovalKeepsThisWeek:
    """M1: locking next week's plan on a Sunday erased this week's, so the
    Sunday briefing fell back to suggestions."""

    def _mondays(self):
        today = date.today()
        this = today - timedelta(days=today.weekday())
        return this, this + timedelta(days=7)

    def test_this_weeks_sunday_survives(self, tmp_path, monkeypatch, sample_weekly_plan):
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(tmp_path / "weekly_meal_plan.json"))
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "pending.json"))
        this, nxt = self._mondays()
        next_plan = json.loads(json.dumps(sample_weekly_plan))
        next_plan["sunday"]["ana"]["breakfast"] = "Next week's oats"

        wmp.lock_plan(sample_weekly_plan, week_of=this.isoformat())
        wmp.lock_plan(next_plan, week_of=nxt.isoformat())

        sunday = (this + timedelta(days=6)).isoformat()
        next_sunday = (nxt + timedelta(days=6)).isoformat()
        assert wmp.get_meals_for_date(sunday) == sample_weekly_plan["sunday"]
        assert wmp.get_meals_for_date(next_sunday)["ana"]["breakfast"] == "Next week's oats"

    def test_a_single_plan_file_from_before_still_reads_and_is_kept(
            self, tmp_path, monkeypatch, sample_weekly_plan):
        lf = tmp_path / "weekly_meal_plan.json"
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(lf))
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "pending.json"))
        this, nxt = self._mondays()
        lf.write_text(json.dumps({"week_of": this.isoformat(), "locked_at": "x",
                                  "locked_reason": "family_approved",
                                  "plan": sample_weekly_plan}))
        wednesday = (this + timedelta(days=2)).isoformat()
        assert wmp.get_meals_for_date(wednesday) == sample_weekly_plan["wednesday"]

        wmp.lock_plan(sample_weekly_plan, week_of=nxt.isoformat())
        assert wmp.get_meals_for_date(wednesday) == sample_weekly_plan["wednesday"]
        data = json.loads(lf.read_text())
        assert data["week_of"] == nxt.isoformat()  # top level = newest lock
        assert set(data["weeks"]) == {this.isoformat(), nxt.isoformat()}

    def test_relocking_a_week_replaces_only_that_week(self, tmp_path, monkeypatch, sample_weekly_plan):
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(tmp_path / "weekly_meal_plan.json"))
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "pending.json"))
        this, nxt = self._mondays()
        wmp.lock_plan(sample_weekly_plan, week_of=this.isoformat())
        wmp.lock_plan(sample_weekly_plan, week_of=nxt.isoformat())
        revised = json.loads(json.dumps(sample_weekly_plan))
        revised["monday"]["ana"]["lunch"] = "Revised"
        wmp.lock_plan(revised, week_of=nxt.isoformat())
        assert wmp.get_meals_for_date(nxt.isoformat())["ana"]["lunch"] == "Revised"
        assert wmp.get_meals_for_date(this.isoformat()) == sample_weekly_plan["monday"]

    def test_old_weeks_are_pruned(self, tmp_path, monkeypatch, sample_weekly_plan):
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(tmp_path / "weekly_meal_plan.json"))
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "pending.json"))
        this, _ = self._mondays()
        old = (this - timedelta(days=70)).isoformat()
        wmp.lock_plan(sample_weekly_plan, week_of=old)
        wmp.lock_plan(sample_weekly_plan, week_of=this.isoformat())
        data = json.loads((tmp_path / "weekly_meal_plan.json").read_text())
        assert old not in data["weeks"]


class TestEmptyPlanIsRefused:
    """M2: save_meal_plan({}) then approve_meal_plan locked an empty week."""

    def test_empty_plan_rejected_and_nothing_staged(self, tmp_path, monkeypatch):
        import tools
        pending = tmp_path / "pending.json"
        monkeypatch.setattr(wmp, "PENDING_FILE", str(pending))
        result = tools.save_meal_plan(plan={})
        assert result.startswith("❌")
        assert not pending.exists()

    def test_validator_requires_days_and_every_kid(self, tmp_skill_dir):
        from features.meals.meal_tracker import MealTracker
        tracker = MealTracker(str(tmp_skill_dir))
        assert tracker.validate_plan({})["ok"] is False
        assert tracker.validate_plan({"monday": {}})["ok"] is False
        one_kid = {"monday": {"ana": {"breakfast": "Oats", "lunch": "Cheese sandwich"}}}
        res = tracker.validate_plan(one_kid)
        assert res["ok"] is False and any("ben" in e and "missing" in e for e in res["errors"])
        res = tracker.validate_plan({"funday": {}})
        assert res["ok"] is False and any("funday" in e for e in res["errors"])

    def test_an_empty_pending_plan_does_not_lock(self, tmp_path, monkeypatch):
        lf = tmp_path / "weekly_meal_plan.json"
        monkeypatch.setattr(wmp, "LOCKED_FILE", str(lf))
        monkeypatch.setattr(wmp, "PENDING_FILE", str(tmp_path / "pending.json"))
        wmp.save_pending({}, revision=0)
        result = wmp.cmd_approve()
        assert "nothing was locked" in result
        assert not lf.exists()
