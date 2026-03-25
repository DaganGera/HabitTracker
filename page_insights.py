# page_insights.py — Automated analysis + AI Coach
from __future__ import annotations
import queue
import threading
import customtkinter as ctk
from theme import C
import database as db
import insights_engine as engine
import slm_engine as slm

_FONT = "Segoe UI"


# ── Helpers ────────────────────────────────────────────────────────────────────

def _grade_color(grade: str) -> str:
    return {"A": C["success"], "B": "#4A8A5A", "C": C["warning"],
            "D": "#B07030", "F": C["danger"], "–": C["text3"]
            }.get(grade, C["text3"])


def _section_hdr(parent, text: str):
    frame = ctk.CTkFrame(parent, fg_color=C["transparent"])
    frame.pack(fill="x", pady=(18, 8))
    ctk.CTkFrame(frame, width=3, fg_color=C["accent"],
                 corner_radius=2).pack(side="left", fill="y", padx=(0, 10))
    ctk.CTkLabel(frame, text=text,
                 font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
                 text_color=C["text"], fg_color=C["transparent"]
                 ).pack(side="left", anchor="w")


# ── Metric tiles ──────────────────────────────────────────────────────────────

def _metric_tiles(parent, result: dict):
    row = ctk.CTkFrame(parent, fg_color=C["transparent"])
    row.columnconfigure((0, 1, 2, 3), weight=1)

    best  = result.get("best_day",  "—")
    worst = result.get("worst_day", "—")
    total = result["total_habits"]

    tiles = [
        ("HABITS",      str(total),             C["accent"]),
        ("GRADE",       result["grade"],         _grade_color(result["grade"])),
        ("BEST DAY",    best or "—",            C["success"]),
        ("HARDEST DAY", worst or "—",           C["warning"]),
    ]

    for i, (label, value, color) in enumerate(tiles):
        pad = (0, 8) if i < 3 else 0
        tile_shadow = ctk.CTkFrame(row, fg_color=C["border_dark"], corner_radius=12)
        tile_shadow.grid(row=0, column=i, sticky="ew", padx=pad)
        tile = ctk.CTkFrame(tile_shadow, fg_color=C["bg_card"], corner_radius=11)
        tile.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

        ctk.CTkLabel(tile, text=value,
                     font=ctk.CTkFont(family=_FONT, size=20, weight="bold"),
                     text_color=color, fg_color=C["transparent"]
                     ).pack(padx=14, pady=(12, 2))
        ctk.CTkLabel(tile, text=label,
                     font=ctk.CTkFont(family=_FONT, size=9, weight="bold"),
                     text_color=C["text3"], fg_color=C["transparent"]
                     ).pack(padx=14, pady=(0, 10))

    return row


# ── AI Coach card ─────────────────────────────────────────────────────────────

class AICoachCard(ctk.CTkFrame):
    """
    AI coaching card. Ollama is checked only when the user clicks Generate —
    never on page load — so the Insights page always opens instantly.
    """

    def __init__(self, parent, result: dict, habits: list, **kw):
        super().__init__(parent, fg_color=C["bg_card"],
                         corner_radius=14, border_width=1,
                         border_color=C["border"], **kw)
        self._result  = result
        self._habits  = habits
        self._gen_q:  queue.Queue = queue.Queue()
        self._running = False
        self._build()

    def _build(self):
        # Dark header band
        hdr_bg = ctk.CTkFrame(self, fg_color=C["bg_sidebar_a"], corner_radius=0)
        hdr_bg.pack(fill="x")
        hdr = ctk.CTkFrame(hdr_bg, fg_color=C["transparent"])
        hdr.pack(fill="x", padx=16, pady=12)

        ctk.CTkLabel(hdr, text="🤖  AI Coach",
                     font=ctk.CTkFont(family=_FONT, size=14, weight="bold"),
                     text_color=C["text_inv"], fg_color=C["transparent"]
                     ).pack(side="left")

        self._btn = ctk.CTkButton(
            hdr, text="▶  Generate",
            fg_color=C["accent"], hover_color=C["accent_h"],
            text_color="#FFFFFF", corner_radius=8, height=32, width=110,
            font=ctk.CTkFont(family=_FONT, size=12, weight="bold"),
            command=self._start_generation
        )
        self._btn.pack(side="right")

        # Body
        body = ctk.CTkFrame(self, fg_color=C["transparent"])
        body.pack(fill="x")

        self._textbox = ctk.CTkTextbox(
            body, height=160, corner_radius=8,
            fg_color=C["bg_deep"], border_color=C["border"], border_width=1,
            text_color=C["text"], font=ctk.CTkFont(family=_FONT, size=13),
            wrap="word", state="normal"
        )
        self._textbox.insert(
            "end",
            "Click ▶ Generate to receive personalised coaching based on your habit data.\n\n"
            "Requires Ollama running locally (ollama.ai)."
        )
        self._textbox.configure(state="disabled")
        self._textbox.pack(fill="x", padx=16, pady=(12, 8))

        ctk.CTkLabel(
            body,
            text="Powered by Ollama  •  fully private  •  no internet required",
            font=ctk.CTkFont(family=_FONT, size=10),
            text_color=C["text3"], fg_color=C["transparent"]
        ).pack(anchor="w", padx=16, pady=(0, 14))

    # ── Generation (Ollama check happens here, not on page load) ─────────────

    def _start_generation(self):
        if self._running:
            return
        self._running = True
        self._btn.configure(state="disabled", text="⏳  Checking…")
        self._set_text("")
        # Check Ollama + stream in one background thread
        threading.Thread(target=self._check_and_generate, daemon=True).start()
        self._poll_gen()

    def _check_and_generate(self):
        try:
            if not slm.is_running():
                self._gen_q.put(
                    "⚠  Ollama is not running.\n\n"
                    "To use AI Coach:\n"
                    "  1. Install from  https://ollama.ai\n"
                    "  2. Start it:     ollama serve\n"
                    "  3. Pull a model: ollama pull llama3.2\n"
                    "  4. Click ▶ Generate again"
                )
                self._gen_q.put(None)
                return
            models = slm.get_models()
            if not models:
                self._gen_q.put(
                    "⚠  No models installed.\n\n"
                    "Run:  ollama pull llama3.2\n"
                    "Then click ▶ Generate again."
                )
                self._gen_q.put(None)
                return
            slm.generate_async(
                slm.build_prompt(self._result, self._habits),
                models[0],
                on_token=lambda t: self._gen_q.put(t),
                on_done=lambda _: self._gen_q.put(None),
                on_error=lambda e: (self._gen_q.put(f"\n\n⚠  {e}"), self._gen_q.put(None)),
            )
        except Exception as e:
            self._gen_q.put(f"\n\n⚠  Unexpected error: {e}")
            self._gen_q.put(None)

    def _poll_gen(self):
        if not self.winfo_exists():
            return
        try:
            while True:
                item = self._gen_q.get_nowait()
                if item is None:
                    self._running = False
                    self._btn.configure(state="normal", text="▶  Regenerate")
                    return
                self._append_text(item)
        except queue.Empty:
            pass
        self.after(30, self._poll_gen)

    def _set_text(self, text: str):
        if self._textbox.winfo_exists():
            self._textbox.configure(state="normal")
            self._textbox.delete("1.0", "end")
            if text:
                self._textbox.insert("end", text)
            self._textbox.configure(state="disabled")

    def _append_text(self, token: str):
        if self._textbox.winfo_exists():
            self._textbox.configure(state="normal")
            self._textbox.insert("end", token)
            self._textbox.see("end")
            self._textbox.configure(state="disabled")


# ── Habit chip ────────────────────────────────────────────────────────────────

class HabitChip(ctk.CTkFrame):
    def __init__(self, parent, habit: dict, stat: dict,
                 bg: str, accent: str, label: str, **kw):
        super().__init__(parent, fg_color=bg,
                         corner_radius=10, border_width=1, border_color=accent, **kw)
        left = ctk.CTkFrame(self, fg_color=C["transparent"])
        left.pack(side="left", padx=(14, 0), pady=10, fill="both", expand=True)

        ctk.CTkLabel(left,
                     text=f"{habit.get('icon', '🌟')}  {habit['name']}",
                     font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
                     text_color=C["text"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w")

        rate   = stat.get("rate", 0)
        streak = stat.get("current_streak", 0)
        ctk.CTkLabel(left,
                     text=f"{int(rate * 100)}% completion  •  🔥 {streak}-day streak",
                     font=ctk.CTkFont(family=_FONT, size=11),
                     text_color=C["text2"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w")

        ctk.CTkLabel(self, text=label,
                     font=ctk.CTkFont(family=_FONT, size=10, weight="bold"),
                     text_color=accent, fg_color=C["transparent"]
                     ).pack(side="right", padx=14)


# ── Day bar strip ─────────────────────────────────────────────────────────────

class DayBar(ctk.CTkFrame):
    DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    def __init__(self, parent, day_rates: dict, **kw):
        super().__init__(parent, fg_color=C["transparent"], **kw)
        for day in self.DAYS:
            rate  = day_rates.get(day, 0.0)
            col   = ctk.CTkFrame(self, fg_color=C["transparent"])
            col.pack(side="left", padx=7)

            bar_h   = max(4, int(56 * rate))
            space_h = 56 - bar_h
            ctk.CTkFrame(col, height=space_h, fg_color=C["transparent"]).pack()

            bar_color = (C["success"]  if rate >= 0.75 else
                         C["warning"]  if rate >= 0.50 else
                         C["danger"]   if rate > 0    else C["progress_bg"])
            ctk.CTkFrame(col, width=34, height=bar_h,
                         corner_radius=4, fg_color=bar_color).pack()

            ctk.CTkLabel(col, text=f"{int(rate * 100)}%",
                         font=ctk.CTkFont(family=_FONT, size=9),
                         text_color=C["text2"], fg_color=C["transparent"]).pack()
            ctk.CTkLabel(col, text=day,
                         font=ctk.CTkFont(family=_FONT, size=10),
                         text_color=C["text2"], fg_color=C["transparent"]).pack()


# ── Recommendation card ───────────────────────────────────────────────────────

class RecCard(ctk.CTkFrame):
    ICONS = ["💡", "🎯", "📌", "⚡", "🔍", "🌱", "🏆", "✨"]

    def __init__(self, parent, text: str, idx: int, **kw):
        super().__init__(parent, fg_color=C["bg_card"],
                         corner_radius=10, border_width=1,
                         border_color=C["border"], **kw)
        ctk.CTkLabel(self, text=self.ICONS[idx % len(self.ICONS)],
                     font=ctk.CTkFont(size=18),
                     fg_color=C["transparent"], width=34
                     ).pack(side="left", padx=(12, 4), pady=12)
        ctk.CTkLabel(self, text=text,
                     font=ctk.CTkFont(family=_FONT, size=12),
                     text_color=C["text"], fg_color=C["transparent"],
                     wraplength=900, justify="left", anchor="w"
                     ).pack(side="left", fill="both", expand=True,
                            padx=(0, 14), pady=12)


# ── Insights page ─────────────────────────────────────────────────────────────

class InsightsPage(ctk.CTkScrollableFrame):
    def __init__(self, parent, db_path: str, **kw):
        super().__init__(
            parent, fg_color=C["bg"], corner_radius=0,
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["border_dark"], **kw
        )
        self.db_path  = db_path
        self.columnconfigure(0, weight=1)
        self._content = None

    def on_show(self):
        try:
            if self._content:
                self._content.destroy()
            self._content = ctk.CTkFrame(self, fg_color=C["transparent"])
            self._content.grid(row=0, column=0, sticky="ew")
            self._content.columnconfigure(0, weight=1)
            self._build(self._content)
        except Exception as e:
            print(f"[InsightsPage on_show error] {e}")

    def _build(self, parent):
        # Page header
        hdr = ctk.CTkFrame(parent, fg_color=C["transparent"])
        hdr.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 0))
        ctk.CTkLabel(hdr, text="Insights",
                     font=ctk.CTkFont(family=_FONT, size=22, weight="bold"),
                     text_color=C["text"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w")
        ctk.CTkLabel(hdr, text="Automated analysis of your habit patterns",
                     font=ctk.CTkFont(family=_FONT, size=12),
                     text_color=C["text3"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w")

        body = ctk.CTkFrame(parent, fg_color=C["transparent"])
        body.grid(row=1, column=0, sticky="ew", padx=24, pady=(14, 24))
        body.columnconfigure(0, weight=1)

        habits = db.get_habits(self.db_path)
        result = engine.analyse(self.db_path, days=30)

        # ── Score card
        gc = _grade_color(result["grade"])
        sc_shadow = ctk.CTkFrame(body, fg_color=C["border_dark"], corner_radius=16)
        sc_shadow.pack(fill="x", pady=(0, 4))
        sc = ctk.CTkFrame(sc_shadow, fg_color=C["bg_card"], corner_radius=15)
        sc.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

        circle = ctk.CTkFrame(sc, width=76, height=76, corner_radius=38, fg_color=gc)
        circle.pack(side="left", padx=(18, 14), pady=18)
        circle.pack_propagate(False)
        ctk.CTkLabel(circle, text=result["grade"],
                     font=ctk.CTkFont(family=_FONT, size=30, weight="bold"),
                     text_color="#FFFFFF", fg_color=gc
                     ).place(relx=0.5, rely=0.5, anchor="center")

        info = ctk.CTkFrame(sc, fg_color=C["transparent"])
        info.pack(side="left", fill="both", expand=True, pady=18)
        ctk.CTkLabel(info, text="CONSISTENCY SCORE",
                     font=ctk.CTkFont(family=_FONT, size=10, weight="bold"),
                     text_color=C["text3"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w")
        ctk.CTkLabel(info, text=f"{result['consistency_score']:.1f}%",
                     font=ctk.CTkFont(family=_FONT, size=24, weight="bold"),
                     text_color=C["text"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w")
        trend_map = {"improving": ("↗ Improving", C["success"]),
                     "declining": ("↘ Declining", C["danger"]),
                     "stable":    ("→ Stable",    C["text2"]),
                     "neutral":   ("– No data",   C["text3"])}
        tt, tc = trend_map.get(result["trend"], ("–", C["text3"]))
        total  = result["total_habits"]
        ctk.CTkLabel(info,
                     text=f"{tt}  •  {total} habit{'s' if total != 1 else ''}  •  last {result['days_analysed']}d",
                     font=ctk.CTkFont(family=_FONT, size=12),
                     text_color=tc, fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w", pady=(4, 0))

        # ── 4 metric tiles
        tiles = _metric_tiles(body, result)
        tiles.pack(fill="x", pady=(12, 0))

        # ── AI Coach (async — non-blocking)
        _section_hdr(body, "🤖  AI Coach  (local SLM)")
        AICoachCard(body, result, habits).pack(fill="x")

        # ── Strong habits
        if result["strong_habits"]:
            _section_hdr(body, "✅  Your Strengths")
            for h in result["strong_habits"]:
                stat = result["habit_stats"].get(h["id"], {})
                HabitChip(body, h, stat, bg=C["success_bg"],
                          accent=C["success"], label="STRONG").pack(fill="x", pady=3)

        # ── Needs attention
        if result["weak_habits"]:
            _section_hdr(body, "⚠  Needs Attention")
            for h in result["weak_habits"]:
                stat = result["habit_stats"].get(h["id"], {})
                HabitChip(body, h, stat, bg=C["warning_bg"],
                          accent=C["warning"], label="LOW").pack(fill="x", pady=3)

        # ── Building momentum
        if result["medium_habits"]:
            _section_hdr(body, "📈  Building Momentum")
            for h in result["medium_habits"]:
                stat = result["habit_stats"].get(h["id"], {})
                HabitChip(body, h, stat, bg=C["info_bg"],
                          accent=C["info"], label="GROWING").pack(fill="x", pady=3)

        # ── Weekly pattern
        _section_hdr(body, "📅  Weekly Pattern")
        day_shadow = ctk.CTkFrame(body, fg_color=C["border_dark"], corner_radius=14)
        day_shadow.pack(fill="x")
        day_card = ctk.CTkFrame(day_shadow, fg_color=C["bg_card"], corner_radius=13)
        day_card.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

        best, worst = result.get("best_day"), result.get("worst_day")
        if best or worst:
            note = "  •  ".join(filter(None, [
                f"Best: {best}"    if best  else None,
                f"Hardest: {worst}" if worst else None
            ]))
            ctk.CTkLabel(day_card, text=note,
                         font=ctk.CTkFont(family=_FONT, size=11),
                         text_color=C["text2"], fg_color=C["transparent"]
                         ).pack(anchor="w", padx=18, pady=(12, 0))

        DayBar(day_card, result["day_rates"]).pack(anchor="w", padx=14, pady=(6, 16))

        # ── Recommendations
        if result["recommendations"]:
            _section_hdr(body, "🧭  Recommendations")
            for i, rec in enumerate(result["recommendations"]):
                RecCard(body, rec, i).pack(fill="x", pady=3)

        # ── Habit detail table
        if habits:
            _section_hdr(body, "📊  Habit Details — last 30 days")
            tbl_shadow = ctk.CTkFrame(body, fg_color=C["border_dark"], corner_radius=14)
            tbl_shadow.pack(fill="x")
            tbl = ctk.CTkFrame(tbl_shadow, fg_color=C["bg_card"], corner_radius=13)
            tbl.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

            hdr_row = ctk.CTkFrame(tbl, fg_color=C["bg_hover"])
            hdr_row.pack(fill="x")
            ctk.CTkFrame(tbl, height=1, fg_color=C["border"]).pack(fill="x")

            for col_name, w in [("Habit", 220), ("Completion", 100),
                                 ("Streak", 110), ("Best", 110), ("Missed", 100)]:
                ctk.CTkLabel(hdr_row, text=col_name, width=w,
                             font=ctk.CTkFont(family=_FONT, size=11, weight="bold"),
                             text_color=C["text3"], fg_color=C["transparent"], anchor="w"
                             ).pack(side="left", padx=14, pady=9)

            for i, h in enumerate(habits):
                stat    = result["habit_stats"].get(h["id"], {})
                row_bg  = C["bg_card"] if i % 2 == 0 else C["bg_card_alt"]
                row     = ctk.CTkFrame(tbl, fg_color=row_bg)
                row.pack(fill="x")
                vals = [
                    (f"{h.get('icon', '')}  {h['name']}", 220),
                    (f"{int(stat.get('rate', 0) * 100)}%",     100),
                    (f"🔥 {stat.get('current_streak', 0)}d",   110),
                    (f"{stat.get('longest_streak', 0)}d",       110),
                    (f"{stat.get('missed_days', 0)}d",          100),
                ]
                for txt, w in vals:
                    ctk.CTkLabel(row, text=txt, width=w,
                                 font=ctk.CTkFont(family=_FONT, size=12),
                                 text_color=C["text"], fg_color=C["transparent"], anchor="w"
                                 ).pack(side="left", padx=14, pady=9)
