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

    habit_stats = _per_habit_stats(db_path, habits, logs, start, days)
    day_rates = _day_of_week_rates(habits, logs, start, end)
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

def _per_habit_stats(db_path: str, habits, logs, start: date, days: int) -> dict:
    # Build a lookup: {habit_id: {date: completed}}
    log_map: dict[int, dict[str, bool]] = defaultdict(dict)
    for lg in logs:
        log_map[lg["habit_id"]][lg["date"]] = bool(lg["completed"])

    stats = {}
    for h in habits:
        hid = h["id"]
        done = {ds for ds, completed in log_map[hid].items() if completed}
        due = [d for d in (start + timedelta(days=n) for n in range(days))
               if db.is_scheduled(h, d)]
        done_due = [d for d in due if d.isoformat() in done]
        missed = len(due) - len(done_due)
        rate = len(done_due) / len(due) if due else 0.0

        # Longest streak in window, counted in scheduled days
        longest = run = 0
        for d in due:
            run = run + 1 if d.isoformat() in done else 0
            longest = max(longest, run)

        streak = db.get_streak(db_path, hid)
        longest = max(longest, streak)

        stats[hid] = {
            "rate": rate,
            "completed_days": len(done_due),
            "missed_days": missed,
            "current_streak": streak,
            "longest_streak": longest,
        }
    return stats


# ── Day-of-week analysis ──────────────────────────────────────────────────────

def _count_due_and_done(habits, logs, start: date, end: date):
    """Yield (day, habits due, habits done) for each day from start to end."""
    done = {(lg["habit_id"], lg["date"]) for lg in logs if lg["completed"]}
    d = start
    while d <= end:
        due = [h["id"] for h in habits if db.is_scheduled(h, d)]
        yield d, len(due), sum((hid, d.isoformat()) in done for hid in due)
        d += timedelta(days=1)


def _day_of_week_rates(habits, logs, start: date, end: date) -> dict[str, float]:
    """Share of scheduled habits done on each weekday, including days never logged."""
    day_done: dict[int, int] = defaultdict(int)
    day_total: dict[int, int] = defaultdict(int)

    for d, due, done in _count_due_and_done(habits, logs, start, end):
        day_total[d.weekday()] += due
        day_done[d.weekday()] += done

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
    half = 14

    recent_start = end - timedelta(days=half - 1)
    prev_start = end - timedelta(days=2 * half - 1)
    prev_end = recent_start - timedelta(days=1)

    def _rate(s: date, e: date) -> float:
        counts = list(_count_due_and_done(habits, logs, s, e))
        due = sum(c[1] for c in counts)
        return sum(c[2] for c in counts) / due if due else 0.0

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
