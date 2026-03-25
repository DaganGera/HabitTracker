# insights_engine.py — Rule-based analysis engine for HabitTracker
from __future__ import annotations
from datetime import date, timedelta
from collections import defaultdict
import database as db

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


# ── Main entry point ──────────────────────────────────────────────────────────

def analyse(db_path: str, days: int = 30) -> dict:
    """
    Runs the full analysis over the last `days` calendar days.
    Returns a rich dict consumed by the Insights page.
    """
    habits = db.get_habits(db_path)
    if not habits:
        return _empty_result()

    end = date.today()
    start = end - timedelta(days=days - 1)
    logs = db.get_logs_range(db_path, start.isoformat(), end.isoformat())

    habit_stats = _per_habit_stats(habits, logs, start, end, days)
    day_rates = _day_of_week_rates(logs, start, end)
    trend = _trend(logs, habits, end)
    overall = _consistency_score(habit_stats)
    grade = _grade(overall)

    strong = [h for h in habits if habit_stats[h["id"]]["rate"] >= 0.75]
    weak = [h for h in habits if habit_stats[h["id"]]["rate"] < 0.40]
    medium = [h for h in habits
              if 0.40 <= habit_stats[h["id"]]["rate"] < 0.75]

    worst_day = min(day_rates, key=day_rates.get) if day_rates else None
    best_day = max(day_rates, key=day_rates.get) if day_rates else None

    recs = _recommendations(
        habits, habit_stats, day_rates, trend, overall, worst_day
    )

    return {
        "consistency_score": overall,
        "grade": grade,
        "total_habits": len(habits),
        "strong_habits": strong,
        "weak_habits": weak,
        "medium_habits": medium,
        "habit_stats": habit_stats,
        "day_rates": day_rates,
        "best_day": best_day,
        "worst_day": worst_day,
        "trend": trend,
        "recommendations": recs,
        "days_analysed": days,
    }


# ── Per-habit statistics ──────────────────────────────────────────────────────

def _per_habit_stats(habits, logs, start: date, end: date, days: int) -> dict:
    # Build a lookup: {habit_id: {date: completed}}
    log_map: dict[int, dict[str, bool]] = defaultdict(dict)
    for lg in logs:
        log_map[lg["habit_id"]][lg["date"]] = bool(lg["completed"])

    stats = {}
    for h in habits:
        hid = h["id"]
        completed_dates = {
            ds for ds, done in log_map[hid].items() if done
        }
        missed = days - len(completed_dates)
        rate = len(completed_dates) / days

        # Current streak
        streak = 0
        d = end
        while True:
            if log_map[hid].get(d.isoformat()):
                streak += 1
                d -= timedelta(days=1)
            else:
                break

        # Longest streak in window
        longest = 0
        run = 0
        cur = start
        while cur <= end:
            if log_map[hid].get(cur.isoformat()):
                run += 1
                longest = max(longest, run)
            else:
                run = 0
            cur += timedelta(days=1)

        stats[hid] = {
            "rate": rate,
            "completed_days": len(completed_dates),
            "missed_days": missed,
            "current_streak": streak,
            "longest_streak": longest,
        }
    return stats


# ── Day-of-week analysis ──────────────────────────────────────────────────────

def _day_of_week_rates(logs, start: date, end: date) -> dict[str, float]:
    """Average completion fraction for each weekday across all habits."""
    day_done: dict[int, int] = defaultdict(int)
    day_total: dict[int, int] = defaultdict(int)

    for lg in logs:
        d = date.fromisoformat(lg["date"])
        wd = d.weekday()  # 0=Mon … 6=Sun
        day_total[wd] += 1
        if lg["completed"]:
            day_done[wd] += 1

    rates = {}
    for i, name in enumerate(DAY_NAMES):
        total = day_total[i]
        rates[name] = (day_done[i] / total) if total else 0.0
    return rates


# ── Trend detection ───────────────────────────────────────────────────────────

def _trend(logs, habits, end: date) -> str:
    """Compare last-14-day rate vs previous-14-day rate."""
    if not habits:
        return "neutral"
    n = len(habits)
    half = 14

    recent_start = end - timedelta(days=half - 1)
    prev_start = end - timedelta(days=2 * half - 1)
    prev_end = recent_start - timedelta(days=1)

    def _rate(s: date, e: date) -> float:
        cnt = sum(
            1 for lg in logs
            if lg["completed"]
            and s.isoformat() <= lg["date"] <= e.isoformat()
        )
        denom = half * n
        return cnt / denom if denom else 0.0

    r = _rate(recent_start, end)
    p = _rate(prev_start, prev_end)

    if r > p + 0.08:
        return "improving"
    if r < p - 0.08:
        return "declining"
    return "stable"


# ── Consistency score ─────────────────────────────────────────────────────────

def _consistency_score(habit_stats: dict) -> float:
    if not habit_stats:
        return 0.0
    rates = [s["rate"] for s in habit_stats.values()]
    return round(sum(rates) / len(rates) * 100, 1)


def _grade(score: float) -> str:
    if score >= 80:
        return "A"
    if score >= 65:
        return "B"
    if score >= 50:
        return "C"
    if score >= 35:
        return "D"
    return "F"


# ── Recommendations ───────────────────────────────────────────────────────────

def _recommendations(habits, habit_stats, day_rates, trend, score, worst_day) -> list[str]:
    recs = []

    # Trend
    if trend == "improving":
        recs.append("Your consistency has been improving over the last two weeks — keep the momentum going!")
    elif trend == "declining":
        recs.append("Your completion rate has dipped recently. Try picking just one habit to focus on for the next 7 days.")

    # Habit load
    if len(habits) > 7:
        recs.append(f"You're tracking {len(habits)} habits. Research suggests 3–5 habits is the sweet spot for sustainable progress. Consider archiving lower-priority habits.")
    elif len(habits) == 0:
        recs.append("Add your first habit to start tracking your progress!")

    # Weak habits
    weak = [h for h in habits if habit_stats[h["id"]]["rate"] < 0.40]
    for h in weak[:2]:
        rate = int(habit_stats[h["id"]]["rate"] * 100)
        recs.append(
            f'"{h["name"]}" has a {rate}% completion rate. '
            "Consider making it smaller or pairing it with an existing routine."
        )

    # Day pattern
    if worst_day and day_rates.get(worst_day, 1.0) < 0.5:
        rate = int(day_rates[worst_day] * 100)
        recs.append(
            f"You complete fewer habits on {worst_day}s ({rate}%). "
            "Try reducing your habit load on that day or preparing the night before."
        )

    # Perfect score nudge
    if score >= 80:
        recs.append("Excellent consistency! Consider adding a challenging new habit to keep growing.")
    elif score == 0:
        recs.append("Start small — even completing one habit daily builds a powerful foundation.")

    # Streak encouragement
    long_streaks = [
        (h, habit_stats[h["id"]]["current_streak"])
        for h in habits
        if habit_stats[h["id"]]["current_streak"] >= 7
    ]
    if long_streaks:
        top = max(long_streaks, key=lambda x: x[1])
        recs.append(
            f'You\'re on a {top[1]}-day streak for "{top[0]["name"]}" — '
            "structure is doing its job!"
        )

    return recs or ["Keep logging your habits daily — patterns emerge after 2+ weeks of data."]


# ── Empty state ───────────────────────────────────────────────────────────────

def _empty_result() -> dict:
    return {
        "consistency_score": 0.0,
        "grade": "–",
        "total_habits": 0,
        "strong_habits": [],
        "weak_habits": [],
        "medium_habits": [],
        "habit_stats": {},
        "day_rates": {d: 0.0 for d in DAY_NAMES},
        "best_day": None,
        "worst_day": None,
        "trend": "neutral",
        "recommendations": ["Add your first habit to get started!"],
        "days_analysed": 30,
    }
