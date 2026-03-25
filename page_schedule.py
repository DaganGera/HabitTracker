# page_schedule.py — AI-powered schedule planner via OpenRouter
from __future__ import annotations
import re
import queue
import customtkinter as ctk
from theme import C, HABIT_COLORS, HABIT_EMOJIS
import database as db
import schedule_engine as sch

_FONT = "Segoe UI"

_PLACEHOLDER = (
    "Paste your goals as a paragraph, bullet list, or CSV.\n"
    "You can include time constraints too.\n\n"
    "Examples:\n"
    "  • Wake up at 6 AM\n"
    "  • Exercise 45 mins every morning\n"
    "  • Deep work block 9 AM – 12 PM\n"
    "  • Learn Spanish 30 mins daily\n"
    "  • Read for 20 mins before bed\n"
    "  • Weekly: 3×gym, 1×long run, 1×rest day"
)


# ── Habit Picker Dialog ────────────────────────────────────────────────────────

class HabitPickerDialog(ctk.CTkToplevel):
    """Select which schedule activities to add as trackable habits."""

    def __init__(self, parent, db_path: str, habit_names: list[str], on_saved=None):
        super().__init__(parent)
        self.db_path  = db_path
        self._names   = habit_names
        self._on_saved = on_saved
        self._vars: list[ctk.BooleanVar] = []

        self.title("Add Habits from Schedule")
        self.geometry("480x560")
        self.resizable(False, False)
        self.configure(fg_color=C["bg"])
        self.grab_set()
        self.focus()
        self._build()

    def _build(self):
        ctk.CTkFrame(self, height=4, fg_color=C["accent"], corner_radius=0).pack(fill="x")

        # Header
        hdr = ctk.CTkFrame(self, fg_color=C["transparent"])
        hdr.pack(fill="x", padx=20, pady=(16, 4))
        ctk.CTkLabel(hdr, text="➕  Add as Habits",
                     font=ctk.CTkFont(family=_FONT, size=16, weight="bold"),
                     text_color=C["text"], fg_color=C["transparent"]
                     ).pack(anchor="w")
        ctk.CTkLabel(hdr, text="Select activities from your schedule to track as daily habits",
                     font=ctk.CTkFont(family=_FONT, size=11),
                     text_color=C["text3"], fg_color=C["transparent"]
                     ).pack(anchor="w")

        ctk.CTkFrame(self, height=1, fg_color=C["border"]).pack(fill="x", padx=20, pady=(10, 0))

        # Scrollable list
        scroll = ctk.CTkScrollableFrame(
            self, fg_color=C["transparent"],
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["border_dark"]
        )
        scroll.pack(fill="both", expand=True, padx=20, pady=8)

        # Select all toggle
        self._all_var = ctk.BooleanVar(value=True)
        all_row = ctk.CTkFrame(scroll, fg_color=C["transparent"])
        all_row.pack(fill="x", pady=(4, 10))
        ctk.CTkCheckBox(
            all_row, text="",
            variable=self._all_var,
            fg_color=C["accent"], hover_color=C["accent_h"],
            width=20, checkbox_width=18, checkbox_height=18,
            command=self._toggle_all
        ).pack(side="left", padx=(4, 6))
        ctk.CTkLabel(
            all_row, text="Select / deselect all",
            font=ctk.CTkFont(family=_FONT, size=11),
            text_color=C["text2"], fg_color=C["transparent"], anchor="w"
        ).pack(side="left")

        ctk.CTkFrame(scroll, height=1, fg_color=C["border"]).pack(fill="x", pady=(0, 8))

        for name in self._names:
            var = ctk.BooleanVar(value=True)
            self._vars.append(var)
            row = ctk.CTkFrame(scroll, fg_color=C["transparent"])
            row.pack(fill="x", pady=2)
            cb = ctk.CTkCheckBox(
                row, text="",
                variable=var,
                fg_color=C["accent"], hover_color=C["accent_h"],
                width=20, checkbox_width=18, checkbox_height=18,
            )
            cb.pack(side="left", padx=(4, 6))
            ctk.CTkLabel(
                row, text=name,
                font=ctk.CTkFont(family=_FONT, size=12),
                text_color=C["text"], fg_color=C["transparent"],
                anchor="w", wraplength=380
            ).pack(side="left", fill="x", expand=True)

        # Footer
        ctk.CTkFrame(self, height=1, fg_color=C["border"]).pack(fill="x")
        foot = ctk.CTkFrame(self, fg_color=C["bg_card"], height=64)
        foot.pack(fill="x")
        foot.pack_propagate(False)

        ctk.CTkButton(
            foot, text="Cancel",
            fg_color=C["transparent"], hover_color=C["bg_hover"],
            text_color=C["text2"], border_width=1, border_color=C["border"],
            corner_radius=9, height=38, width=120,
            command=self.destroy
        ).pack(side="left", padx=(20, 8), pady=13)

        ctk.CTkButton(
            foot, text="✓  Add Selected Habits",
            fg_color=C["accent"], hover_color=C["accent_h"],
            text_color="#FFFFFF", corner_radius=9, height=38,
            font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
            command=self._save
        ).pack(side="right", padx=(8, 20), pady=13)

    def _toggle_all(self):
        val = self._all_var.get()
        for v in self._vars:
            v.set(val)

    def _save(self):
        added = 0
        existing = {h["name"].lower() for h in db.get_habits(self.db_path)}
        for name, var in zip(self._names, self._vars):
            if var.get() and name.lower() not in existing:
                color = HABIT_COLORS[added % len(HABIT_COLORS)]
                icon  = HABIT_EMOJIS[added % len(HABIT_EMOJIS)]
                db.add_habit(self.db_path, name, "",
                             color=color, icon=icon,
                             frequency="daily", days="1,2,3,4,5,6,7")
                added += 1
        if self._on_saved:
            self._on_saved(added)
        self.destroy()


# ── Schedule page ──────────────────────────────────────────────────────────────

class SchedulePage(ctk.CTkScrollableFrame):
    def __init__(self, parent, db_path: str, **kw):
        super().__init__(
            parent, fg_color=C["bg"], corner_radius=0,
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["border_dark"], **kw
        )
        self.db_path   = db_path
        self._q: queue.Queue[str | None] = queue.Queue()
        self._running  = False
        self._built    = False
        self.columnconfigure(0, weight=1)

    def on_show(self):
        try:
            if not self._built:
                self._build()
                self._built = True
            else:
                saved_key = db.get_setting(self.db_path, "openrouter_key", sch.DEFAULT_API_KEY)
                if saved_key and hasattr(self, "_api_key_var"):
                    self._api_key_var.set(saved_key)
        except Exception as e:
            print(f"[SchedulePage on_show error] {e}")

    def _build(self):
        # ── Header ────────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color=C["transparent"])
        hdr.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 0))
        ctk.CTkLabel(
            hdr, text="AI Schedule Planner",
            font=ctk.CTkFont(family=_FONT, size=22, weight="bold"),
            text_color=C["text"], fg_color=C["transparent"], anchor="w"
        ).pack(anchor="w")
        ctk.CTkLabel(
            hdr, text="Describe your goals — the AI builds a time-blocked schedule and can add them as trackable habits",
            font=ctk.CTkFont(family=_FONT, size=12),
            text_color=C["text3"], fg_color=C["transparent"], anchor="w"
        ).pack(anchor="w")

        body = ctk.CTkFrame(self, fg_color=C["transparent"])
        body.grid(row=1, column=0, sticky="ew", padx=24, pady=(16, 24))
        body.columnconfigure(0, weight=1)

        # ── Input card ────────────────────────────────────────────────────────
        in_shadow = ctk.CTkFrame(body, fg_color=C["border_dark"], corner_radius=16)
        in_shadow.pack(fill="x", pady=(0, 16))
        in_card = ctk.CTkFrame(in_shadow, fg_color=C["bg_card"], corner_radius=15)
        in_card.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

        ctk.CTkFrame(in_card, width=4, fg_color=C["accent"],
                     corner_radius=2).pack(side="left", fill="y")

        in_inner = ctk.CTkFrame(in_card, fg_color=C["transparent"])
        in_inner.pack(side="left", fill="both", expand=True, padx=18, pady=16)

        ctk.CTkLabel(
            in_inner, text="YOUR GOALS & CONSTRAINTS",
            font=ctk.CTkFont(family=_FONT, size=10, weight="bold"),
            text_color=C["text3"], fg_color=C["transparent"], anchor="w"
        ).pack(anchor="w", pady=(0, 6))

        self._goals_box = ctk.CTkTextbox(
            in_inner, height=140, corner_radius=10,
            fg_color=C["bg_deep"], border_color=C["border"], border_width=1,
            text_color=C["text"], font=ctk.CTkFont(family=_FONT, size=13),
            wrap="word"
        )
        self._goals_box.pack(fill="x", pady=(0, 12))
        self._goals_box.insert("end", _PLACEHOLDER)
        self._goals_box.bind("<FocusIn>", self._clear_placeholder)

        # Controls row
        ctrl = ctk.CTkFrame(in_inner, fg_color=C["transparent"])
        ctrl.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(ctrl, text="Model:",
                     font=ctk.CTkFont(family=_FONT, size=12),
                     text_color=C["text2"], fg_color=C["transparent"]
                     ).pack(side="left", padx=(0, 6))

        self._model_var = ctk.StringVar(value=sch.MODELS[0])
        ctk.CTkOptionMenu(
            ctrl, values=sch.MODELS, variable=self._model_var, width=260,
            fg_color=C["bg_deep"], button_color=C["accent"],
            button_hover_color=C["accent_h"], text_color=C["text"],
            dropdown_fg_color=C["bg_card"],
            font=ctk.CTkFont(family=_FONT, size=12)
        ).pack(side="left", padx=(0, 16))

        ctk.CTkButton(
            ctrl, text="✕ Clear",
            fg_color=C["transparent"], hover_color=C["bg_hover"],
            text_color=C["text2"], border_width=1, border_color=C["border"],
            corner_radius=8, height=34, width=76,
            command=self._clear
        ).pack(side="right", padx=(8, 0))

        self._gen_btn = ctk.CTkButton(
            ctrl, text="✨  Generate Schedule",
            fg_color=C["accent"], hover_color=C["accent_h"],
            text_color="#FFFFFF", corner_radius=10, height=34, width=196,
            font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
            command=self._start_generation
        )
        self._gen_btn.pack(side="right")

        # API key row
        key_row = ctk.CTkFrame(in_inner, fg_color=C["transparent"])
        key_row.pack(fill="x", pady=(4, 0))
        ctk.CTkLabel(key_row, text="OpenRouter Key:",
                     font=ctk.CTkFont(family=_FONT, size=11),
                     text_color=C["text3"], fg_color=C["transparent"]
                     ).pack(side="left", padx=(0, 8))

        saved_key = db.get_setting(self.db_path, "openrouter_key", sch.DEFAULT_API_KEY)
        self._api_key_var = ctk.StringVar(value=saved_key)
        ctk.CTkEntry(
            key_row, textvariable=self._api_key_var,
            show="•", height=30, corner_radius=8,
            fg_color=C["bg_deep"], border_color=C["border"],
            text_color=C["text"], border_width=1
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(
            key_row, text="Save",
            fg_color=C["bg_deep"], hover_color=C["border"],
            text_color=C["text2"], border_width=1, border_color=C["border"],
            corner_radius=8, height=30, width=70,
            command=self._save_key
        ).pack(side="left")

        # ── Output card ───────────────────────────────────────────────────────
        out_shadow = ctk.CTkFrame(body, fg_color=C["border_dark"], corner_radius=16)
        out_shadow.pack(fill="x")
        out_card = ctk.CTkFrame(out_shadow, fg_color=C["bg_card"], corner_radius=15)
        out_card.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

        # Dark header band
        out_hdr = ctk.CTkFrame(out_card, fg_color=C["bg_sidebar_a"], corner_radius=0)
        out_hdr.pack(fill="x")
        ctk.CTkLabel(out_hdr, text="📅  Generated Schedule",
                     font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
                     text_color=C["text_inv"], fg_color=C["transparent"]
                     ).pack(side="left", padx=16, pady=10)

        self._status_lbl = ctk.CTkLabel(
            out_hdr, text="Ready",
            font=ctk.CTkFont(family=_FONT, size=11),
            text_color=C["text3"], fg_color=C["transparent"]
        )
        self._status_lbl.pack(side="left", padx=8)

        # "Add as Habits" button — shown after generation
        self._add_habits_btn = ctk.CTkButton(
            out_hdr, text="➕  Add as Habits",
            fg_color=C["accent"], hover_color=C["accent_h"],
            text_color="#FFFFFF", corner_radius=7, height=28, width=150,
            font=ctk.CTkFont(family=_FONT, size=11, weight="bold"),
            command=self._open_habit_picker,
            state="disabled"
        )
        self._add_habits_btn.pack(side="right", padx=16, pady=8)

        self._output_box = ctk.CTkTextbox(
            out_card, height=300, corner_radius=0,
            fg_color=C["bg_card"], border_width=0,
            text_color=C["text"], font=ctk.CTkFont(family=_FONT, size=13),
            wrap="word", state="disabled"
        )
        self._output_box.pack(fill="both", expand=True, padx=4, pady=(4, 0))

        ctk.CTkLabel(
            out_card,
            text="Powered by OpenRouter · After generating, click ➕ Add as Habits to track them",
            font=ctk.CTkFont(family=_FONT, size=10),
            text_color=C["text3"], fg_color=C["transparent"]
        ).pack(anchor="w", padx=16, pady=(4, 12))

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _clear_placeholder(self, _):
        current = self._goals_box.get("1.0", "end").strip()
        if current == _PLACEHOLDER.strip():
            self._goals_box.delete("1.0", "end")

    def _clear(self):
        self._goals_box.delete("1.0", "end")
        self._set_output("")
        self._status_lbl.configure(text="Ready", text_color=C["text3"])
        self._add_habits_btn.configure(state="disabled")

    def _save_key(self):
        key = self._api_key_var.get().strip()
        if key:
            db.set_setting(self.db_path, "openrouter_key", key)

    def _start_generation(self):
        if self._running:
            return
        goals = self._goals_box.get("1.0", "end").strip()
        if not goals or goals == _PLACEHOLDER.strip():
            self._set_output("⚠  Please enter your goals first.")
            return
        api_key = self._api_key_var.get().strip()
        if not api_key:
            self._set_output("⚠  Please enter your OpenRouter API key.")
            return

        self._running = True
        self._add_habits_btn.configure(state="disabled")
        self._gen_btn.configure(state="disabled", text="⏳  Generating…")
        self._status_lbl.configure(text="Generating…", text_color=C["warning"])
        self._set_output("")
        self._save_key()

        sch.generate_schedule(
            goals, api_key,
            model=self._model_var.get(),
            on_token=lambda t: self._q.put(t),
            on_done=lambda _: self._q.put(None),
            on_error=lambda e: (self._q.put(f"\n\n⚠  {e}"), self._q.put(None)),
        )
        self._poll()

    def _poll(self):
        if not self.winfo_exists():
            return
        try:
            while True:
                item = self._q.get_nowait()
                if item is None:
                    self._running = False
                    self._gen_btn.configure(state="normal", text="✨  Generate Schedule")
                    self._status_lbl.configure(text="Done ✓", text_color=C["success"])
                    self._add_habits_btn.configure(state="normal")  # unlock Add as Habits
                    return
                self._append_output(item)
        except queue.Empty:
            pass
        self.after(30, self._poll)

    def _set_output(self, text: str):
        self._output_box.configure(state="normal")
        self._output_box.delete("1.0", "end")
        if text:
            self._output_box.insert("end", text)
        self._output_box.configure(state="disabled")

    def _append_output(self, token: str):
        self._output_box.configure(state="normal")
        self._output_box.insert("end", token)
        self._output_box.see("end")
        self._output_box.configure(state="disabled")

    # ── Habit extraction ──────────────────────────────────────────────────────

    def _extract_habit_names(self, text: str) -> list[str]:
        """Parse schedule text and return candidate habit names."""
        habits = []
        seen   = set()

        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue

            # Match: "6:00 AM - Activity" OR "6:00 AM – 7:00 AM · Activity"
            m = re.match(
                r'^\d{1,2}:\d{2}\s*(?:AM|PM)?\s*[-–]\s*'
                r'(?:\d{1,2}:\d{2}\s*(?:AM|PM)?\s*[·\-–]\s*)?'
                r'(.+)',
                line, re.IGNORECASE
            )
            if m:
                name = m.group(1)
            # Match: "• Activity name" or "- Activity name" or "* Activity"
            elif re.match(r'^[•\-\*]\s+\S', line):
                name = re.sub(r'^[•\-\*]\s+', '', line)
            # Match: "**Activity**" markdown bold
            elif re.match(r'^\*\*.+\*\*', line):
                name = re.sub(r'\*\*', '', line)
            else:
                continue

            # Clean up: remove trailing duration/notes, markdown, extra whitespace
            name = re.sub(r'\s*\(.*?\)', '', name)          # remove (30 min) etc.
            name = re.sub(r'\s*\[.*?\]', '', name)          # remove [optional]
            name = re.sub(r'\*+', '', name)                  # remove **
            name = re.sub(r'\s{2,}', ' ', name).strip()
            name = name.rstrip(' -–:.,')

            # Skip headings, too short, or duplicates
            if (len(name) < 4 or len(name) > 60
                    or name.upper() == name              # ALL CAPS heading
                    or name.lower() in seen):
                continue

            seen.add(name.lower())
            habits.append(name)

        return habits[:30]  # cap at 30 items

    def _open_habit_picker(self):
        text = self._output_box.get("1.0", "end").strip()
        if not text:
            return
        names = self._extract_habit_names(text)
        if not names:
            import tkinter.messagebox as mb
            mb.showinfo("No habits found",
                        "Couldn't extract activities from the schedule.\n"
                        "Try a more structured format (e.g. '6:00 AM - Exercise').")
            return
        HabitPickerDialog(self, self.db_path, names, on_saved=self._habits_saved)

    def _habits_saved(self, count: int):
        import tkinter.messagebox as mb
        mb.showinfo("Habits Added",
                    f"✓ {count} habit{'s' if count != 1 else ''} added to My Habits!")
