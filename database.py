# database.py — SQLite wrapper for HabitTracker
import sqlite3
import os
from datetime import date, timedelta
from contextlib import contextmanager


# ── DB path ───────────────────────────────────────────────────────────────────

def get_db_path() -> str:
    base = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
    db_dir = os.path.join(base, "HabitTracker")
    os.makedirs(db_dir, exist_ok=True)
    return os.path.join(db_dir, "habits.db")


# ── Connection helper ─────────────────────────────────────────────────────────

@contextmanager
def _conn(db_path: str):
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


# ── Schema ────────────────────────────────────────────────────────────────────

def init_db(db_path: str) -> None:
    with _conn(db_path) as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS habits (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            description TEXT    DEFAULT '',
            color       TEXT    DEFAULT '#7C5C3E',
            icon        TEXT    DEFAULT '🌟',
            frequency   TEXT    DEFAULT 'daily',
            days        TEXT    DEFAULT '1,2,3,4,5,6,7',
            sort_order  INTEGER DEFAULT 0,
            is_active   INTEGER DEFAULT 1,
            created_at  TEXT    DEFAULT (date('now'))
        );

        CREATE TABLE IF NOT EXISTS habit_logs (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id  INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
            date      TEXT    NOT NULL,
            completed INTEGER DEFAULT 0,
            UNIQUE(habit_id, date)
        );

        CREATE TABLE IF NOT EXISTS daily_entries (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            date   TEXT    UNIQUE NOT NULL,
            mood   INTEGER DEFAULT 0,
            energy INTEGER DEFAULT 0,
            notes  TEXT    DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS settings (
            key   TEXT PRIMARY KEY,
            value TEXT
        );
        """)


# ── Habits CRUD ───────────────────────────────────────────────────────────────

def get_habits(db_path: str, active_only: bool = True) -> list[dict]:
    sql = "SELECT * FROM habits"
    if active_only:
        sql += " WHERE is_active = 1"
    sql += " ORDER BY sort_order, id"
    with _conn(db_path) as con:
        rows = con.execute(sql).fetchall()
    return [dict(r) for r in rows]


def scheduled_weekdays(habit: dict) -> set[int]:
    """ISO weekdays (1=Mon … 7=Sun) a habit is due on."""
    if habit.get("frequency", "daily") == "daily":
        return set(range(1, 8))
    days = {int(d) for d in (habit.get("days") or "").split(",") if d.strip().isdigit()}
    return days & set(range(1, 8)) or set(range(1, 8))


def is_scheduled(habit: dict, day: date) -> bool:
    return day.isoweekday() in scheduled_weekdays(habit)


def get_habits_for_date(db_path: str, day: date) -> list[dict]:
    """Active habits that are due on the given day."""
    return [h for h in get_habits(db_path) if is_scheduled(h, day)]


def add_habit(db_path: str, name: str, description: str = "",
              color: str = "#7C5C3E", icon: str = "🌟",
              frequency: str = "daily", days: str = "1,2,3,4,5,6,7") -> int:
    with _conn(db_path) as con:
        cur = con.execute(
            "INSERT INTO habits (name, description, color, icon, frequency, days) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (name, description, color, icon, frequency, days)
        )
        return cur.lastrowid


def update_habit(db_path: str, habit_id: int, **kwargs) -> None:
    allowed = {"name", "description", "color", "icon", "frequency", "days",
               "sort_order", "is_active"}
    fields = {k: v for k, v in kwargs.items() if k in allowed}
    if not fields:
        return
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    with _conn(db_path) as con:
        con.execute(
            f"UPDATE habits SET {set_clause} WHERE id = ?",
            (*fields.values(), habit_id)
        )


def delete_habit(db_path: str, habit_id: int) -> None:
    with _conn(db_path) as con:
        con.execute("DELETE FROM habits WHERE id = ?", (habit_id,))


# ── Habit logging ─────────────────────────────────────────────────────────────

def set_log(db_path: str, habit_id: int, log_date: str, completed: bool) -> None:
    with _conn(db_path) as con:
        con.execute(
            "INSERT INTO habit_logs (habit_id, date, completed) VALUES (?, ?, ?) "
            "ON CONFLICT(habit_id, date) DO UPDATE SET completed = excluded.completed",
            (habit_id, log_date, int(completed))
        )


def get_logs_for_date(db_path: str, log_date: str) -> dict[int, bool]:
    """Returns {habit_id: completed_bool} for a given date."""
    with _conn(db_path) as con:
        rows = con.execute(
            "SELECT habit_id, completed FROM habit_logs WHERE date = ?",
            (log_date,)
        ).fetchall()
    return {r["habit_id"]: bool(r["completed"]) for r in rows}


def get_logs_range(db_path: str, start: str, end: str) -> list[dict]:
    with _conn(db_path) as con:
        rows = con.execute(
            "SELECT * FROM habit_logs WHERE date >= ? AND date <= ? ORDER BY date",
            (start, end)
        ).fetchall()
    return [dict(r) for r in rows]


# ── Statistics helpers ────────────────────────────────────────────────────────

def _habit_and_done_dates(db_path: str, habit_id: int) -> tuple[dict, set[str]]:
    with _conn(db_path) as con:
        habit = con.execute("SELECT * FROM habits WHERE id = ?", (habit_id,)).fetchone()
        rows = con.execute(
            "SELECT date FROM habit_logs WHERE habit_id = ? AND completed = 1",
            (habit_id,)
        ).fetchall()
    return (dict(habit) if habit else {}), {r["date"] for r in rows}


def get_completion_rate(db_path: str, habit_id: int, days: int = 30) -> float:
    """Share of the scheduled days in the last N calendar days that were done (0.0–1.0)."""
    habit, done = _habit_and_done_dates(db_path, habit_id)
    today = date.today()
    due = [d for d in (today - timedelta(days=n) for n in range(days))
           if is_scheduled(habit, d)]
    if not due:
        return 0.0
    return sum(d.isoformat() in done for d in due) / len(due)


def get_daily_rates(db_path: str, days: int = 30) -> list[tuple[str, float]]:
    """List of (date_str, share of that day's scheduled habits done) for the last N days."""
    habits = get_habits(db_path)
    if not habits:
        return []

    end = date.today()
    start = end - timedelta(days=days - 1)
    done = {(lg["habit_id"], lg["date"])
            for lg in get_logs_range(db_path, start.isoformat(), end.isoformat())
            if lg["completed"]}

    result = []
    for n in range(days):
        d = start + timedelta(days=n)
        ds = d.isoformat()
        due = [h["id"] for h in habits if is_scheduled(h, d)]
        rate = sum((hid, ds) in done for hid in due) / len(due) if due else 0.0
        result.append((ds, rate))
    return result


def current_streak(habit: dict, done: set[str], today: date) -> int:
    """
    Scheduled days done in a row, up to today. Days the habit is not scheduled
    for are skipped, and today only counts once it is done.
    """
    if not done:
        return 0
    first = date.fromisoformat(min(done))
    streak = 0
    d = today
    while d >= first:
        if is_scheduled(habit, d):
            if d.isoformat() in done:
                streak += 1
            elif d != today:
                break
        d -= timedelta(days=1)
    return streak


def get_streak(db_path: str, habit_id: int) -> int:
    """Current streak for a habit, counted in scheduled days."""
    habit, done = _habit_and_done_dates(db_path, habit_id)
    return current_streak(habit, done, date.today())


def get_last7(db_path: str, habit_id: int) -> list[bool | None]:
    """List of 7 bools for the last 7 days, oldest first — None means not logged."""
    end = date.today()
    start = end - timedelta(days=6)
    with _conn(db_path) as con:
        rows = con.execute(
            "SELECT date, completed FROM habit_logs "
            "WHERE habit_id = ? AND date >= ? AND date <= ?",
            (habit_id, start.isoformat(), end.isoformat())
        ).fetchall()
    log_map = {r["date"]: bool(r["completed"]) for r in rows}
    result = []
    d = start
    while d <= end:
        ds = d.isoformat()
        result.append(log_map.get(ds, None))
        d += timedelta(days=1)
    return result


# ── Daily entry ───────────────────────────────────────────────────────────────

def save_daily_entry(db_path: str, entry_date: str, mood: int = 0,
                     energy: int = 0, notes: str = "") -> None:
    with _conn(db_path) as con:
        con.execute(
            "INSERT INTO daily_entries (date, mood, energy, notes) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(date) DO UPDATE SET mood=excluded.mood, "
            "energy=excluded.energy, notes=excluded.notes",
            (entry_date, mood, energy, notes)
        )


def get_daily_entry(db_path: str, entry_date: str) -> dict:
    with _conn(db_path) as con:
        row = con.execute(
            "SELECT * FROM daily_entries WHERE date = ?", (entry_date,)
        ).fetchone()
    return dict(row) if row else {"date": entry_date, "mood": 0, "energy": 0, "notes": ""}


# ── Settings ──────────────────────────────────────────────────────────────────

def get_setting(db_path: str, key: str, default: str = "") -> str:
    with _conn(db_path) as con:
        row = con.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(db_path: str, key: str, value: str) -> None:
    with _conn(db_path) as con:
        con.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value)
        )


# ── Data export ───────────────────────────────────────────────────────────────

def export_csv(db_path: str, out_path: str) -> None:
    import csv
    habits = get_habits(db_path)
    end = date.today()
    start = end - timedelta(days=89)  # 90 days
    logs = get_logs_range(db_path, start.isoformat(), end.isoformat())

    habit_map = {h["id"]: h["name"] for h in habits}
    log_map: dict[tuple, bool] = {}
    for lg in logs:
        log_map[(lg["habit_id"], lg["date"])] = bool(lg["completed"])

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        header = ["Date"] + [h["name"] for h in habits]
        writer.writerow(header)
        d = start
        while d <= end:
            ds = d.isoformat()
            row = [ds] + [
                "1" if log_map.get((h["id"], ds), False) else "0"
                for h in habits
            ]
            writer.writerow(row)
            d += timedelta(days=1)
