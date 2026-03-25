# page_habits.py — Habit management (add / edit / delete)
from __future__ import annotations
import customtkinter as ctk
from theme import C, HABIT_COLORS, HABIT_EMOJIS
import database as db

_FONT = "Segoe UI"


# ── Habit Dialog ───────────────────────────────────────────────────────────────

class HabitDialog(ctk.CTkToplevel):
    """Modal dialog for creating or editing a habit."""

    DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    def __init__(self, parent, db_path: str, habit: dict | None = None, on_save=None):
        super().__init__(parent)
        self.db_path = db_path
        self._habit = habit
        self._on_save = on_save
        self._selected_color = habit["color"] if habit else HABIT_COLORS[0]
        self._selected_icon  = habit["icon"]  if habit else HABIT_EMOJIS[0]
        self._color_btns: list[ctk.CTkFrame] = []
        self._icon_cells: list[ctk.CTkFrame] = []
        self._day_vars:   list[ctk.BooleanVar] = []
        self._day_btns:   list[ctk.CTkButton] = []

        self.title("Edit Habit" if habit else "New Habit")
        self.geometry("520x700")
        self.resizable(False, False)
        self.configure(fg_color=C["bg"])
        self.grab_set()
        self.focus()
        self._build()

    def _build(self):
        ctk.CTkFrame(self, height=4, fg_color=C["accent"], corner_radius=0).pack(fill="x")

        hdr = ctk.CTkFrame(self, fg_color=C["transparent"])
        hdr.pack(fill="x", padx=24, pady=(18, 4))
        ctk.CTkLabel(
            hdr, text="✏️" if self._habit else "➕",
            font=ctk.CTkFont(size=22), fg_color=C["transparent"]
        ).pack(side="left", padx=(0, 10))
        titles = ctk.CTkFrame(hdr, fg_color=C["transparent"])
        titles.pack(side="left")
        ctk.CTkLabel(
            titles, text="Edit Habit" if self._habit else "New Habit",
            font=ctk.CTkFont(family=_FONT, size=18, weight="bold"),
            text_color=C["text"], fg_color=C["transparent"]
        ).pack(anchor="w")
        ctk.CTkLabel(
            titles,
            text="Update details below" if self._habit else "Set up your habit below",
            font=ctk.CTkFont(family=_FONT, size=11),
            text_color=C["text3"], fg_color=C["transparent"]
        ).pack(anchor="w")

        ctk.CTkFrame(self, height=1, fg_color=C["border"]).pack(fill="x", padx=24, pady=(12, 0))

        scroll = ctk.CTkScrollableFrame(
            self, fg_color=C["transparent"],
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["border_dark"]
        )
        scroll.pack(fill="both", expand=True, padx=24, pady=(4, 0))

        self._label(scroll, "HABIT NAME *")
        self._name_var = ctk.StringVar(value=self._habit["name"] if self._habit else "")
        ctk.CTkEntry(
            scroll, textvariable=self._name_var,
            placeholder_text="e.g. Morning Exercise",
            height=38, corner_radius=9,
            fg_color=C["bg_card"], border_color=C["border"],
            text_color=C["text"], border_width=1
        ).pack(fill="x", pady=(4, 12))

        self._label(scroll, "DESCRIPTION (OPTIONAL)")
        self._desc_var = ctk.StringVar(
            value=self._habit.get("description", "") if self._habit else "")
        ctk.CTkEntry(
            scroll, textvariable=self._desc_var,
            placeholder_text="e.g. 20 minute walk or run",
            height=38, corner_radius=9,
            fg_color=C["bg_card"], border_color=C["border"],
            text_color=C["text"], border_width=1
        ).pack(fill="x", pady=(4, 12))

        self._label(scroll, "COLOUR")
        color_row = ctk.CTkFrame(scroll, fg_color=C["transparent"])
        color_row.pack(fill="x", pady=(6, 12))
        for col in HABIT_COLORS:
            swatch = ctk.CTkFrame(
                color_row, width=34, height=34, corner_radius=17,
                fg_color=col, cursor="hand2", border_width=0, border_color="#FFFFFF"
            )
            swatch.pack(side="left", padx=4)
            swatch.pack_propagate(False)
            swatch.bind("<Button-1>", lambda e, c=col: self._pick_color(c))
            self._color_btns.append(swatch)
        self._update_color_selection()

        self._label(scroll, "ICON")
        icon_grid = ctk.CTkFrame(scroll, fg_color=C["transparent"])
        icon_grid.pack(fill="x", pady=(6, 12))
        for i, emoji in enumerate(HABIT_EMOJIS):
            cell = ctk.CTkFrame(
                icon_grid, width=40, height=40, corner_radius=8,
                fg_color=C["transparent"], cursor="hand2"
            )
            cell.grid(row=i // 10, column=i % 10, padx=2, pady=2)
            cell.grid_propagate(False)
            lbl = ctk.CTkLabel(cell, text=emoji,
                               font=ctk.CTkFont(size=20), fg_color=C["transparent"])
            lbl.place(relx=0.5, rely=0.5, anchor="center")
            cell.bind("<Button-1>", lambda e, em=emoji: self._pick_icon(em))
            lbl.bind("<Button-1>",  lambda e, em=emoji: self._pick_icon(em))
            self._icon_cells.append(cell)
        self._update_icon_selection()

        self._label(scroll, "FREQUENCY")
        self._freq_var = ctk.StringVar(
            value=self._habit.get("frequency", "daily") if self._habit else "daily")
        freq_row = ctk.CTkFrame(scroll, fg_color=C["transparent"])
        freq_row.pack(fill="x", pady=(6, 4))
        for val, lbl_text in [("daily", "Every day"), ("weekly", "Specific days")]:
            ctk.CTkRadioButton(
                freq_row, text=lbl_text,
                variable=self._freq_var, value=val,
                fg_color=C["accent"], hover_color=C["accent_h"],
                text_color=C["text"], command=self._on_freq_change
            ).pack(side="left", padx=(0, 24))

        saved_days: set[str] = set()
        if self._habit:
            saved_days = set(self._habit.get("days", "1,2,3,4,5,6,7").split(","))
        for i in range(7):
            is_on = (str(i + 1) in saved_days) if self._habit else True
            self._day_vars.append(ctk.BooleanVar(value=is_on))

        self._days_frame = ctk.CTkFrame(scroll, fg_color=C["transparent"])
        for i, day in enumerate(self.DAYS):
            is_on = self._day_vars[i].get()
            btn = ctk.CTkButton(
                self._days_frame, text=day,
                width=54, height=32, corner_radius=16,
                fg_color=C["accent"]     if is_on else C["bg_card"],
                hover_color=C["accent_h"] if is_on else C["bg_hover"],
                text_color="#FFFFFF"     if is_on else C["text2"],
                border_width=1,
                border_color=C["accent"] if is_on else C["border"],
                font=ctk.CTkFont(family=_FONT, size=11, weight="bold"),
                command=lambda idx=i: self._toggle_day(idx)
            )
            btn.pack(side="left", padx=3, pady=(6, 4))
            self._day_btns.append(btn)
        self._on_freq_change()

        ctk.CTkFrame(self, height=1, fg_color=C["border"]).pack(fill="x")
        foot = ctk.CTkFrame(self, fg_color=C["bg_card"], height=64)
        foot.pack(fill="x")
        foot.pack_propagate(False)
        ctk.CTkButton(
            foot, text="Cancel",
            fg_color=C["transparent"], hover_color=C["bg_hover"],
            text_color=C["text2"], border_width=1, border_color=C["border"],
            corner_radius=9, height=38, width=130,
            command=self.destroy
        ).pack(side="left", padx=(24, 8), pady=13)
        ctk.CTkButton(
            foot, text="Save Habit  ✓",
            fg_color=C["accent"], hover_color=C["accent_h"],
            text_color="#FFFFFF", corner_radius=9, height=38,
            font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
            command=self._save
        ).pack(side="right", padx=(8, 24), pady=13)

    def _label(self, parent, text: str):
        ctk.CTkLabel(
            parent, text=text,
            font=ctk.CTkFont(family=_FONT, size=10, weight="bold"),
            text_color=C["text3"], fg_color=C["transparent"], anchor="w"
        ).pack(anchor="w", pady=(4, 0))

    def _pick_color(self, color: str):
        self._selected_color = color
        self._update_color_selection()

    def _update_color_selection(self):
        for swatch, col in zip(self._color_btns, HABIT_COLORS):
            swatch.configure(border_width=3 if col == self._selected_color else 0,
                             border_color="#FFFFFF")

    def _pick_icon(self, emoji: str):
        self._selected_icon = emoji
        self._update_icon_selection()

    def _update_icon_selection(self):
        for cell, em in zip(self._icon_cells, HABIT_EMOJIS):
            cell.configure(
                fg_color=C["accent_l"] if em == self._selected_icon else C["transparent"])

    def _toggle_day(self, idx: int):
        new_val = not self._day_vars[idx].get()
        self._day_vars[idx].set(new_val)
        btn = self._day_btns[idx]
        if new_val:
            btn.configure(fg_color=C["accent"],   hover_color=C["accent_h"],
                          text_color="#FFFFFF",    border_color=C["accent"])
        else:
            btn.configure(fg_color=C["bg_card"],  hover_color=C["bg_hover"],
                          text_color=C["text2"],   border_color=C["border"])

    def _on_freq_change(self):
        if self._freq_var.get() == "weekly":
            self._days_frame.pack(fill="x", pady=(0, 10))
        else:
            self._days_frame.pack_forget()

    def _save(self):
        name = self._name_var.get().strip()
        if not name:
            return
        desc = self._desc_var.get().strip()
        freq = self._freq_var.get()
        days = (
            ",".join(str(i + 1) for i, v in enumerate(self._day_vars) if v.get())
            or "1,2,3,4,5,6,7"
        ) if freq == "weekly" else "1,2,3,4,5,6,7"

        if self._habit:
            db.update_habit(
                self.db_path, self._habit["id"],
                name=name, description=desc,
                color=self._selected_color, icon=self._selected_icon,
                frequency=freq, days=days
            )
        else:
            db.add_habit(
                self.db_path, name, desc,
                color=self._selected_color, icon=self._selected_icon,
                frequency=freq, days=days
            )
        if self._on_save:
            self._on_save()
        self.destroy()


# ── Delete confirmation ────────────────────────────────────────────────────────

class DeleteDialog(ctk.CTkToplevel):
    def __init__(self, parent, habit_name: str, on_confirm):
        super().__init__(parent)
        self.title("Delete Habit")
        self.geometry("380x210")
        self.resizable(False, False)
        self.configure(fg_color=C["bg"])
        self.grab_set()
        self.focus()

        ctk.CTkFrame(self, height=4, fg_color=C["danger"], corner_radius=0).pack(fill="x")
        ctk.CTkLabel(
            self, text="🗑  Delete Habit?",
            font=ctk.CTkFont(family=_FONT, size=15, weight="bold"),
            text_color=C["text"], fg_color=C["transparent"]
        ).pack(pady=(18, 6))
        ctk.CTkLabel(
            self,
            text=f'"{habit_name}" and all its logs will be\npermanently deleted.',
            font=ctk.CTkFont(family=_FONT, size=12),
            text_color=C["text2"], fg_color=C["transparent"], justify="center"
        ).pack(pady=(0, 18))

        btn_row = ctk.CTkFrame(self, fg_color=C["transparent"])
        btn_row.pack(fill="x", padx=24)
        ctk.CTkButton(
            btn_row, text="Cancel",
            fg_color=C["bg_card"], hover_color=C["bg_hover"],
            text_color=C["text"], border_width=1, border_color=C["border"],
            corner_radius=8, height=36,
            command=self.destroy
        ).pack(side="left", expand=True, fill="x", padx=(0, 8))
        ctk.CTkButton(
            btn_row, text="Delete",
            fg_color=C["danger"], hover_color="#8A3333",
            text_color="#FFFFFF", corner_radius=8, height=36,
            command=lambda: (on_confirm(), self.destroy())
        ).pack(side="left", expand=True, fill="x")


# ── Compact Habit Card ─────────────────────────────────────────────────────────

class HabitCard(ctk.CTkFrame):
    """Compact 72px habit row with 7-day history, streak, and completion rate."""

    def __init__(self, parent, habit: dict, last7: list,
                 rate30: float, streak: int,
                 on_edit, on_delete, **kw):
        color = habit.get("color", HABIT_COLORS[0])
        super().__init__(
            parent, fg_color=C["bg_card"],
            corner_radius=10, border_width=1, border_color=C["border"],
            height=72, **kw
        )
        self.pack_propagate(False)

        # Left color stripe
        ctk.CTkFrame(self, width=5, fg_color=color,
                     corner_radius=2).pack(side="left", fill="y")

        # Icon
        ctk.CTkLabel(
            self, text=habit.get("icon", "🌟"),
            font=ctk.CTkFont(size=16), fg_color=C["transparent"], width=36
        ).pack(side="left", padx=(10, 2))

        # Info: name + 7-day dots + streak
        info = ctk.CTkFrame(self, fg_color=C["transparent"])
        info.pack(side="left", fill="both", expand=True, padx=(4, 0))

        ctk.CTkLabel(
            info, text=habit["name"],
            font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
            text_color=C["text"], fg_color=C["transparent"], anchor="w"
        ).pack(anchor="w", pady=(12, 2))

        stats = ctk.CTkFrame(info, fg_color=C["transparent"])
        stats.pack(anchor="w", pady=(0, 12))
        ctk.CTkLabel(
            stats, text="7d  ",
            font=ctk.CTkFont(family=_FONT, size=9),
            text_color=C["text3"], fg_color=C["transparent"]
        ).pack(side="left")
        for done in last7:
            fill = color if done is True else (C["border_dark"] if done is False else C["progress_bg"])
            dot = ctk.CTkFrame(stats, width=9, height=9, corner_radius=4, fg_color=fill)
            dot.pack(side="left", padx=1)
            dot.pack_propagate(False)
        ctk.CTkLabel(
            stats, text=f"  🔥 {streak}d",
            font=ctk.CTkFont(family=_FONT, size=10),
            text_color=C["text2"], fg_color=C["transparent"]
        ).pack(side="left", padx=(6, 0))

        # Right: % + edit/delete
        right = ctk.CTkFrame(self, fg_color=C["transparent"])
        right.pack(side="right", padx=(0, 12))

        pct = int(rate30 * 100)
        pct_color = (C["success"] if pct >= 75 else
                     C["warning"] if pct >= 40 else
                     C["danger"])
        ctk.CTkLabel(
            right, text=f"{pct}%",
            font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
            text_color=pct_color, fg_color=C["transparent"]
        ).pack(pady=(0, 4))

        btn_row = ctk.CTkFrame(right, fg_color=C["transparent"])
        btn_row.pack()
        ctk.CTkButton(
            btn_row, text="✏",
            fg_color=C["transparent"], hover_color=C["bg_hover"],
            text_color=C["text3"], width=26, height=26,
            corner_radius=6, border_width=0,
            font=ctk.CTkFont(size=12), command=on_edit
        ).pack(side="left", padx=1)
        ctk.CTkButton(
            btn_row, text="🗑",
            fg_color=C["transparent"], hover_color=C["danger_bg"],
            text_color=C["text3"], width=26, height=26,
            corner_radius=6, border_width=0,
            font=ctk.CTkFont(size=12), command=on_delete
        ).pack(side="left", padx=1)


# ── Habits page ────────────────────────────────────────────────────────────────

class HabitsPage(ctk.CTkScrollableFrame):
    def __init__(self, parent, db_path: str, on_changed=None, **kw):
        super().__init__(
            parent, fg_color=C["bg"], corner_radius=0,
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["border_dark"],
            **kw
        )
        self.db_path = db_path
        self._on_changed = on_changed
        self.columnconfigure(0, weight=1)
        self._header_built = False
        self._cards_frame = None

    def on_show(self):
        try:
            if not self._header_built:
                self._build_header()
                self._header_built = True
            self._rebuild_cards()
        except Exception as e:
            print(f"[HabitsPage on_show error] {e}")

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=C["transparent"])
        hdr.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 0))
        hdr.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr, text="My Habits",
            font=ctk.CTkFont(family=_FONT, size=22, weight="bold"),
            text_color=C["text"], fg_color=C["transparent"], anchor="w"
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            hdr, text="Manage and track all your habits",
            font=ctk.CTkFont(family=_FONT, size=12),
            text_color=C["text3"], fg_color=C["transparent"], anchor="w"
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkButton(
            hdr, text="+ Add Habit",
            fg_color=C["accent"], hover_color=C["accent_h"],
            text_color="#FFFFFF", corner_radius=8,
            font=ctk.CTkFont(family=_FONT, size=12, weight="bold"),
            height=36, width=120,
            command=self._open_add
        ).grid(row=0, column=1, rowspan=2, sticky="e")

    def _rebuild_cards(self):
        if self._cards_frame:
            self._cards_frame.destroy()

        self._cards_frame = ctk.CTkFrame(self, fg_color=C["transparent"])
        self._cards_frame.grid(row=1, column=0, sticky="ew", padx=24, pady=(14, 24))
        self._cards_frame.columnconfigure(0, weight=1)

        habits = db.get_habits(self.db_path)

        if not habits:
            empty = ctk.CTkFrame(
                self._cards_frame, fg_color=C["bg_card"],
                corner_radius=12, border_width=1, border_color=C["border"]
            )
            empty.grid(row=0, column=0, sticky="ew")
            ctk.CTkLabel(empty, text="✅", font=ctk.CTkFont(size=34),
                         fg_color=C["transparent"]).pack(pady=(28, 8))
            ctk.CTkLabel(
                empty, text="No habits yet — add your first one!",
                font=ctk.CTkFont(family=_FONT, size=13),
                text_color=C["text2"], fg_color=C["transparent"]
            ).pack(pady=(0, 28))
            return

        for i, habit in enumerate(habits):
            last7  = db.get_last7(self.db_path, habit["id"])
            rate30 = db.get_completion_rate(self.db_path, habit["id"], days=30)
            streak = db.get_streak(self.db_path, habit["id"])
            HabitCard(
                self._cards_frame, habit, last7, rate30, streak,
                on_edit=lambda h=habit: self._open_edit(h),
                on_delete=lambda h=habit: self._confirm_delete(h)
            ).grid(row=i, column=0, sticky="ew", pady=3)

    def _open_add(self):
        HabitDialog(self, self.db_path, on_save=self._saved)

    def _open_edit(self, habit: dict):
        HabitDialog(self, self.db_path, habit=habit, on_save=self._saved)

    def _confirm_delete(self, habit: dict):
        DeleteDialog(self, habit["name"],
                     on_confirm=lambda: self._delete(habit["id"]))

    def _delete(self, habit_id: int):
        db.delete_habit(self.db_path, habit_id)
        self._saved()

    def _saved(self):
        self._rebuild_cards()
        if self._on_changed:
            self._on_changed()
