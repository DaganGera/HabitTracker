# page_dashboard.py — Daily habit log + today's overview
from __future__ import annotations
import customtkinter as ctk
from datetime import date, timedelta, datetime
from theme import C, HABIT_COLORS
import database as db


# ── Week strip ────────────────────────────────────────────────────────────────

class WeekStrip(ctk.CTkFrame):
    DAY_FULL = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    def __init__(self, parent, daily_rates: list[tuple[str, float]], **kw):
        super().__init__(parent, fg_color=C["transparent"], **kw)
        today = date.today()
        start = today - timedelta(days=today.weekday())

        for i in range(7):
            d = start + timedelta(days=i)
            ds = d.isoformat()
            rate = next((r for dt, r in daily_rates if dt == ds), None)
            is_today = d == today
            is_future = d > today

            col = ctk.CTkFrame(self, fg_color=C["transparent"])
            col.pack(side="left", padx=6)

            ctk.CTkLabel(
                col, text=self.DAY_FULL[i],
                font=ctk.CTkFont(family="Segoe UI", size=10,
                                 weight="bold" if is_today else "normal"),
                text_color=C["accent"] if is_today else C["text3"],
                fg_color=C["transparent"]
            ).pack()

            if is_future:
                fill, bw = C["progress_bg"], 0
            elif rate is None or rate == 0:
                fill, bw = C["border_dark"], 2 if is_today else 0
            elif rate >= 1.0:
                fill, bw = C["success"], 2 if is_today else 0
            elif rate >= 0.5:
                fill, bw = C["warning"], 2 if is_today else 0
            else:
                fill, bw = C["danger"], 2 if is_today else 0

            circle = ctk.CTkFrame(
                col, width=34, height=34, corner_radius=17,
                fg_color=fill,
                border_width=bw,
                border_color=C["accent"] if is_today else fill
            )
            circle.pack(pady=(4, 0))
            circle.pack_propagate(False)

            if not is_future and rate is not None:
                ctk.CTkLabel(
                    circle, text=f"{int(rate * 100)}",
                    font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold"),
                    text_color="#FFFFFF" if rate >= 0.5 else C["text2"],
                    fg_color=C["transparent"]
                ).place(relx=0.5, rely=0.5, anchor="center")


# ── Habit row ─────────────────────────────────────────────────────────────────

class HabitRow(ctk.CTkFrame):
    """Compact 62px habit row with inline edit/delete actions."""

    def __init__(self, parent, habit: dict, completed: bool,
                 on_toggle, on_edit=None, on_delete=None, **kw):
        color = habit.get("color", HABIT_COLORS[0])
        bg    = C["bg_card_alt"] if completed else C["bg_card"]
        bdr   = C["border_dark"]  if completed else C["border"]

        super().__init__(parent, fg_color=bg, corner_radius=10,
                         border_width=1, border_color=bdr,
                         height=62, **kw)
        self.pack_propagate(False)   # ← locks row to exactly 62 px tall
        self._habit     = habit
        self._completed = completed
        self._on_toggle = on_toggle
        self._color     = color
        self._bg        = bg

        # ── Left color stripe
        ctk.CTkFrame(self, width=5, fg_color=color,
                     corner_radius=2).pack(side="left", fill="y")

        # ── Emoji icon  (size 16 — renders crisply at native DPI)
        icon_lbl = ctk.CTkLabel(
            self, text=habit.get("icon", "🌟"),
            font=ctk.CTkFont(size=16),
            fg_color=C["transparent"], width=34
        )
        icon_lbl.pack(side="left", padx=(10, 2))

        # ── Name + subtitle stack
        info = ctk.CTkFrame(self, fg_color=C["transparent"])
        info.pack(side="left", fill="both", expand=True, padx=(4, 0))

        self._name_lbl = ctk.CTkLabel(
            info, text=habit["name"],
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color=C["text2"] if completed else C["text"],
            fg_color=C["transparent"], anchor="w"
        )
        self._name_lbl.pack(anchor="w", pady=(12, 1))

        desc = habit.get("description", "")
        freq = habit.get("frequency", "daily")
        sub  = desc if desc else ("Every day" if freq == "daily" else "Selected days")
        ctk.CTkLabel(
            info, text=sub,
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color=C["text3"], fg_color=C["transparent"], anchor="w"
        ).pack(anchor="w", pady=(0, 12))

        # ── Inline action buttons (edit / delete)
        actions = ctk.CTkFrame(self, fg_color=C["transparent"])
        actions.pack(side="right", padx=(0, 6))

        if on_edit:
            ctk.CTkButton(
                actions, text="✏",
                fg_color=C["transparent"], hover_color=C["bg_hover"],
                text_color=C["text3"], width=28, height=28,
                corner_radius=6, border_width=0,
                font=ctk.CTkFont(size=13),
                command=on_edit
            ).pack(side="left", padx=2)

        if on_delete:
            ctk.CTkButton(
                actions, text="🗑",
                fg_color=C["transparent"], hover_color=C["danger_bg"],
                text_color=C["text3"], width=28, height=28,
                corner_radius=6, border_width=0,
                font=ctk.CTkFont(size=13),
                command=on_delete
            ).pack(side="left", padx=2)

        # ── Checkbox
        self._cb_var = ctk.BooleanVar(value=completed)
        self._cb = ctk.CTkCheckBox(
            self, text="", variable=self._cb_var,
            width=26, height=26, checkbox_width=24, checkbox_height=24,
            corner_radius=5, border_width=2,
            fg_color=color, hover_color=color,
            border_color=C["border_dark"], checkmark_color="#FFFFFF",
            command=self._toggle
        )
        self._cb.pack(side="right", padx=(4, 14))

        for w in (self, icon_lbl, info):
            w.bind("<Button-1>", lambda e: self._toggle())
            w.bind("<Enter>", lambda e: self.configure(fg_color=C["bg_hover"]))
            w.bind("<Leave>", lambda e: self.configure(
                fg_color=C["bg_card_alt"] if self._completed else C["bg_card"]
            ))

    def _toggle(self):
        self._completed = not self._completed
        self._cb_var.set(self._completed)
        self._on_toggle(self._habit["id"], self._completed)
        if self._completed:
            self.configure(fg_color=C["bg_card_alt"], border_color=C["border_dark"])
            self._name_lbl.configure(text_color=C["text2"])
        else:
            self.configure(fg_color=C["bg_card"], border_color=C["border"])
            self._name_lbl.configure(text_color=C["text"])


# ── Dashboard page ────────────────────────────────────────────────────────────

class DashboardPage(ctk.CTkScrollableFrame):
    def __init__(self, parent, db_path: str, on_add_habit=None, **kw):
        super().__init__(
            parent, fg_color=C["bg"], corner_radius=0,
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["border_dark"], **kw
        )
        self.db_path = db_path
        self._on_add_habit = on_add_habit
        self.columnconfigure(0, weight=1)
        self._stats_frame = None
        self._habits_section = None
        self._build_header()

    def _build_header(self):
        self._hdr = ctk.CTkFrame(self, fg_color=C["transparent"])
        self._hdr.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 0))
        self._hdr.columnconfigure(0, weight=1)

        now = date.today()
        hr = datetime.now().hour
        self._greeting_word = (
            "Good morning" if hr < 12 else
            "Good afternoon" if hr < 17 else
            "Good evening"
        )

        self._greeting_lbl = ctk.CTkLabel(
            self._hdr, text=self._greeting_word + "!",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=C["text"], fg_color=C["transparent"], anchor="w"
        )
        self._greeting_lbl.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            self._hdr,
            text=f"{now.strftime('%A')}, {now.strftime('%B')} {now.day}, {now.year}",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=C["text3"], fg_color=C["transparent"], anchor="w"
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

    def on_show(self):
        try:
            name = db.get_setting(self.db_path, "user_name", "")
            self._greeting_lbl.configure(
                text=self._greeting_word + (f", {name}!" if name else "!")
            )
            self._refresh_stats()
            self._refresh_habits()
        except Exception as e:
            print(f"[Dashboard on_show error] {e}")

    def _refresh_stats(self):
        if self._stats_frame:
            self._stats_frame.destroy()

        self._stats_frame = ctk.CTkFrame(self, fg_color=C["transparent"])
        self._stats_frame.grid(row=1, column=0, sticky="ew", padx=24, pady=(16, 0))
        self._stats_frame.columnconfigure((0, 1), weight=1)

        today = date.today().isoformat()
        habits = db.get_habits_for_date(self.db_path, date.today())
        logs = db.get_logs_for_date(self.db_path, today)

        total = len(habits)
        done = sum(1 for h in habits if logs.get(h["id"], False))
        frac = done / total if total else 0.0
        pct = int(frac * 100)
        pct_color = (C["success"] if pct >= 80 else
                     C["warning"] if pct >= 50 else
                     C["danger"] if pct > 0 else C["text3"])

        # ── Progress card — editorial layout with shadow
        prog_shadow = ctk.CTkFrame(self._stats_frame, fg_color=C["border_dark"],
                                   corner_radius=15)
        prog_shadow.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=4)

        prog_card = ctk.CTkFrame(prog_shadow, fg_color=C["bg_card"], corner_radius=14)
        prog_card.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

        # Left cognac stripe
        ctk.CTkFrame(prog_card, width=4, fg_color=C["accent"],
                     corner_radius=2).pack(side="left", fill="y", pady=0)

        inner = ctk.CTkFrame(prog_card, fg_color=C["transparent"])
        inner.pack(side="left", fill="both", expand=True, padx=16, pady=14)
        inner.columnconfigure(1, weight=1)

        # Big % number
        ctk.CTkLabel(
            inner, text=f"{pct}%",
            font=ctk.CTkFont(family="Segoe UI", size=34, weight="bold"),
            text_color=pct_color, fg_color=C["transparent"], anchor="w"
        ).grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 16))

        right = ctk.CTkFrame(inner, fg_color=C["transparent"])
        right.grid(row=0, column=1, sticky="ew")

        ctk.CTkLabel(
            right, text="TODAY'S PROGRESS",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=C["text3"], fg_color=C["transparent"], anchor="w"
        ).pack(anchor="w")

        bar = ctk.CTkProgressBar(right, height=10, corner_radius=5,
                                  fg_color=C["progress_bg"], progress_color=pct_color)
        bar.pack(fill="x", pady=(8, 8))
        bar.set(frac)

        ctk.CTkLabel(
            right,
            text=f"{done} of {total} habit{'s' if total != 1 else ''} completed",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=C["text2"], fg_color=C["transparent"], anchor="w"
        ).pack(anchor="w")

        # ── Week card — shadow
        week_shadow = ctk.CTkFrame(self._stats_frame, fg_color=C["border_dark"],
                                   corner_radius=15)
        week_shadow.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=4)

        week_card = ctk.CTkFrame(week_shadow, fg_color=C["bg_card"], corner_radius=14)
        week_card.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

        ctk.CTkLabel(
            week_card, text="THIS WEEK",
            font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            text_color=C["text3"], fg_color=C["transparent"]
        ).pack(anchor="w", padx=18, pady=(14, 4))

        daily_rates = db.get_daily_rates(self.db_path, days=30)
        WeekStrip(week_card, daily_rates).pack(anchor="w", padx=14, pady=(2, 14))

    def _refresh_habits(self):
        if self._habits_section:
            self._habits_section.destroy()

        self._habits_section = ctk.CTkFrame(self, fg_color=C["transparent"])
        self._habits_section.grid(row=2, column=0, sticky="ew", padx=24, pady=(20, 24))
        self._habits_section.columnconfigure(0, weight=1)

        today = date.today().isoformat()
        habits = db.get_habits_for_date(self.db_path, date.today())
        logs = db.get_logs_for_date(self.db_path, today)

        # Section header
        hdr = ctk.CTkFrame(self._habits_section, fg_color=C["transparent"])
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        hdr.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr, text="Today's Habits",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color=C["text"], fg_color=C["transparent"], anchor="w"
        ).grid(row=0, column=0, sticky="w")

        if habits:
            done_count = sum(1 for h in habits if logs.get(h["id"], False))
            pill = ctk.CTkFrame(hdr, fg_color=C["accent_bg"], corner_radius=10)
            pill.grid(row=0, column=1, sticky="e")
            ctk.CTkLabel(
                pill, text=f"{done_count}/{len(habits)} done",
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color=C["accent"], fg_color=C["transparent"]
            ).pack(padx=12, pady=5)

        if not habits:
            rest_day = bool(db.get_habits(self.db_path))
            empty = ctk.CTkFrame(self._habits_section, fg_color=C["bg_card"],
                                 corner_radius=14, border_width=1,
                                 border_color=C["border"])
            empty.grid(row=1, column=0, sticky="ew")
            ctk.CTkLabel(empty, text="🌱", font=ctk.CTkFont(size=40),
                         fg_color=C["transparent"]).pack(pady=(36, 8))
            ctk.CTkLabel(
                empty, text="Nothing scheduled today" if rest_day else "No habits yet",
                font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
                text_color=C["text"], fg_color=C["transparent"]
            ).pack()
            ctk.CTkLabel(
                empty,
                text="Your habits are back on their next scheduled day." if rest_day
                else "Add your first habit to start building better routines.",
                font=ctk.CTkFont(family="Segoe UI", size=12),
                text_color=C["text2"], fg_color=C["transparent"]
            ).pack(pady=(4, 0))
            ctk.CTkButton(
                empty, text="+ Add Habit" if rest_day else "+ Add First Habit",
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                fg_color=C["accent"], hover_color=C["accent_h"],
                text_color="#FFFFFF", corner_radius=8, height=38,
                command=self._on_add_habit
            ).pack(pady=(18, 36))
            return

        for i, habit in enumerate(habits):
            completed = logs.get(habit["id"], False)
            HabitRow(
                self._habits_section, habit, completed,
                on_toggle=self._toggle_habit,
                on_edit=lambda h=habit: self._open_edit(h),
                on_delete=lambda h=habit: self._confirm_delete(h),
            ).grid(row=i + 1, column=0, sticky="ew", pady=3)

    def _toggle_habit(self, habit_id: int, completed: bool):
        today = date.today().isoformat()
        db.set_log(self.db_path, habit_id, today, completed)
        self._refresh_stats()

    def _open_edit(self, habit: dict):
        from page_habits import HabitDialog
        HabitDialog(self, self.db_path, habit=habit,
                    on_save=lambda: (self._refresh_stats(), self._refresh_habits()))

    def _confirm_delete(self, habit: dict):
        from page_habits import DeleteDialog
        DeleteDialog(self, habit["name"],
                     on_confirm=lambda: self._delete_habit(habit["id"]))

    def _delete_habit(self, habit_id: int):
        db.delete_habit(self.db_path, habit_id)
        self._refresh_stats()
        self._refresh_habits()
