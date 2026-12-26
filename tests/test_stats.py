"""Statistics must respect the weekdays a habit is scheduled for."""
import os
import sys
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database as db  # noqa: E402
import insights_engine  # noqa: E402

WED = date(2026, 12, 23)  # a Wednesday


@pytest.fixture
def path(tmp_path, monkeypatch):
    class FakeDate(date):
        @classmethod
        def today(cls):
            return cls(WED.year, WED.month, WED.day)

    monkeypatch.setattr(db, "date", FakeDate)
    monkeypatch.setattr(insights_engine, "date", FakeDate)
    p = str(tmp_path / "habits.db")
    db.init_db(p)
    return p


def mwf(path):
    return db.add_habit(path, "Gym", frequency="weekly", days="1,3,5")


def log_days(path, hid, *offsets):
    for n in offsets:
        db.set_log(path, hid, (WED - timedelta(days=n)).isoformat(), True)


def test_streak_skips_unscheduled_days(path):
    hid = mwf(path)
    log_days(path, hid, 0, 2, 5)  # Wed, Mon, Fri
    assert db.get_streak(path, hid) == 3


def test_streak_ends_at_a_missed_scheduled_day(path):
    hid = mwf(path)
    log_days(path, hid, 0, 5)  # Wed, Fri; Monday missed
    assert db.get_streak(path, hid) == 1


def test_today_not_done_yet_keeps_the_streak(path):
    hid = db.add_habit(path, "Read")
    log_days(path, hid, 1, 2)
    assert db.get_streak(path, hid) == 2
    stats = insights_engine.analyse(path, 30)["habit_stats"][hid]
    assert stats["current_streak"] == 2


def test_two_missed_days_end_a_daily_streak(path):
    hid = db.add_habit(path, "Read")
    log_days(path, hid, 2, 3)
    assert db.get_streak(path, hid) == 0


def test_perfect_part_week_habit_scores_100(path):
    hid = mwf(path)
    log_days(path, hid, *[n for n in range(30)
                          if (WED - timedelta(days=n)).isoweekday() in (1, 3, 5)])
    assert db.get_completion_rate(path, hid, 30) == 1.0
    result = insights_engine.analyse(path, 30)
    assert result["consistency_score"] == 100.0
    assert result["grade"] == "A"
    assert result["habit_stats"][hid]["missed_days"] == 0


def test_daily_rate_counts_only_habits_scheduled_that_day(path):
    daily = db.add_habit(path, "Read")
    mwf(path)
    log_days(path, daily, 1)  # Tuesday: only the daily habit is due
    assert dict(db.get_daily_rates(path, 7))["2026-12-22"] == 1.0


def test_weekday_rate_counts_days_never_logged(path):
    hid = db.add_habit(path, "Read")
    log_days(path, hid, 0)  # one Wednesday done out of two in the window
    assert insights_engine.analyse(path, 14)["day_rates"]["Wed"] == 0.5


def test_habits_due_on_a_date(path):
    daily, gym = db.add_habit(path, "Read"), mwf(path)
    tuesday = WED - timedelta(days=1)
    assert [h["id"] for h in db.get_habits_for_date(path, tuesday)] == [daily]
    assert [h["id"] for h in db.get_habits_for_date(path, WED)] == [daily, gym]
