# page_analytics.py — Analytics with embedded matplotlib charts
from __future__ import annotations
import customtkinter as ctk
from datetime import date, timedelta
from theme import C, HABIT_COLORS
import database as db

try:
    import matplotlib
    matplotlib.use("TkAgg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    MATPLOTLIB_OK = True
except ImportError:
    MATPLOTLIB_OK = False

_FONT = "Segoe UI"


# ── Helpers ────────────────────────────────────────────────────────────────────
# NOTE: All color lookups use C["..."] directly (not module-level aliases)
#       so they pick up the live theme after light/dark toggle.

def _style_axes(ax, fig):
    bg = C["bg_card"]
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    ax.tick_params(colors=C["text2"], labelsize=9, length=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(C["divider"])
    ax.spines["bottom"].set_color(C["divider"])
    ax.yaxis.grid(True, color=C["divider"], linewidth=0.8, linestyle="--", alpha=0.7)
    ax.set_axisbelow(True)


def _chart_card(parent, title: str, dot_color: str = None):
    shadow = ctk.CTkFrame(parent, fg_color=C["border_dark"], corner_radius=14)
    card   = ctk.CTkFrame(shadow, fg_color=C["bg_card"], corner_radius=13)
    card.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

    hdr = ctk.CTkFrame(card, fg_color=C["transparent"])
    hdr.pack(fill="x", padx=14, pady=(12, 4))

    if dot_color:
        ctk.CTkFrame(hdr, width=8, height=8, corner_radius=4,
                     fg_color=dot_color).pack(side="left", padx=(0, 8))

    ctk.CTkLabel(
        hdr, text=title,
        font=ctk.CTkFont(family=_FONT, size=12, weight="bold"),
        text_color=C["text"], fg_color=C["transparent"]
    ).pack(side="left", anchor="w")

    return shadow, card


# ── Stat pills ─────────────────────────────────────────────────────────────────

def _make_stat_pills(parent, db_path: str, habits: list):
    row = ctk.CTkFrame(parent, fg_color=C["transparent"])
    row.columnconfigure((0, 1, 2), weight=1)

    avg_rate   = 0.0
    max_streak = 0
    if habits:
        rates      = [db.get_completion_rate(db_path, h["id"], 30) for h in habits]
        avg_rate   = sum(rates) / len(rates) if rates else 0
        streaks    = [db.get_streak(db_path, h["id"]) for h in habits]
        max_streak = max(streaks) if streaks else 0

    stats = [
        ("30d AVG RATE",  f"{int(avg_rate * 100)}%", C["accent"]),
        ("BEST STREAK",   f"{max_streak}d",           C["success"]),
        ("ACTIVE HABITS", str(len(habits)),            C["info"]),
    ]

    for i, (label, value, color) in enumerate(stats):
        pad = (0, 8) if i < 2 else 0
        pill_shadow = ctk.CTkFrame(row, fg_color=C["border_dark"], corner_radius=12)
        pill_shadow.grid(row=0, column=i, sticky="ew", padx=pad)
        pill = ctk.CTkFrame(pill_shadow, fg_color=C["bg_card"], corner_radius=11)
        pill.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

        inner = ctk.CTkFrame(pill, fg_color=C["transparent"])
        inner.pack(padx=16, pady=14)

        ctk.CTkLabel(
            inner, text=value,
            font=ctk.CTkFont(family=_FONT, size=22, weight="bold"),
            text_color=color, fg_color=C["transparent"]
        ).pack()
        ctk.CTkLabel(
            inner, text=label,
            font=ctk.CTkFont(family=_FONT, size=9, weight="bold"),
            text_color=C["text3"], fg_color=C["transparent"]
        ).pack()

    return row


# ── Line chart ─────────────────────────────────────────────────────────────────

def _make_line_chart(parent, daily_rates: list[tuple[str, float]]):
    shadow, card = _chart_card(parent, "Daily Completion Rate — last 30 days",
                                dot_color=C["accent"])
    if not daily_rates or not MATPLOTLIB_OK:
        ctk.CTkLabel(card, text="No data yet — start logging habits!",
                     font=ctk.CTkFont(family=_FONT, size=12),
                     text_color=C["text2"], fg_color=C["transparent"]
                     ).pack(pady=36)
        return shadow

    dates = [date.fromisoformat(d) for d, _ in daily_rates]
    rates = [r * 100 for _, r in daily_rates]

    fig, ax = plt.subplots(figsize=(7.5, 2.5))
    _style_axes(ax, fig)
    ax.fill_between(dates, rates, alpha=0.15, color=C["accent"])
    ax.plot(dates, rates, color=C["accent"], linewidth=2.5,
            solid_capstyle="round", solid_joinstyle="round")
    ax.set_ylim(0, 110)
    ax.set_ylabel("% completed", fontsize=9, color=C["text2"], labelpad=8)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0))
    for lbl in ax.get_xticklabels():
        lbl.set_rotation(30)
        lbl.set_ha("right")
    fig.tight_layout(pad=1.2)

    canvas = FigureCanvasTkAgg(fig, master=card)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=(0, 12))
    plt.close(fig)
    return shadow


# ── Bar chart ──────────────────────────────────────────────────────────────────

def _make_bar_chart(parent, habits: list, rates: list[float]):
    shadow, card = _chart_card(parent, "Completion by Habit — last 30 days",
                                dot_color=C["info"])
    if not habits or not MATPLOTLIB_OK:
        ctk.CTkLabel(card, text="No habits found.",
                     font=ctk.CTkFont(family=_FONT, size=12),
                     text_color=C["text2"], fg_color=C["transparent"]
                     ).pack(pady=36)
        return shadow

    names  = [h["name"] for h in habits]
    colors = [h.get("color", HABIT_COLORS[0]) for h in habits]
    pcts   = [r * 100 for r in rates]

    fig, ax = plt.subplots(figsize=(5.5, max(2.2, len(habits) * 0.52)))
    _style_axes(ax, fig)
    ax.spines["left"].set_visible(False)
    ax.yaxis.set_visible(False)

    y_pos = list(range(len(names)))
    bars  = ax.barh(y_pos, pcts, color=colors, height=0.50, zorder=3,
                    edgecolor="none", linewidth=0)
    ax.set_xlim(0, 115)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=10, color=C["text"])
    ax.tick_params(axis="y", length=0)
    ax.xaxis.grid(False)

    for bar, pct in zip(bars, pcts):
        ax.text(bar.get_width() + 2, bar.get_y() + bar.get_height() / 2,
                f"{int(pct)}%", va="center", ha="left", fontsize=9, color=C["text2"])

    fig.tight_layout(pad=1.2)
    canvas = FigureCanvasTkAgg(fig, master=card)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=(0, 12))
    plt.close(fig)
    return shadow


# ── Weekday chart ──────────────────────────────────────────────────────────────

def _make_weekday_chart(parent, day_rates: dict[str, float]):
    shadow, card = _chart_card(parent, "Average by Day of Week",
                                dot_color=C["warning"])
    if not day_rates or not MATPLOTLIB_OK:
        ctk.CTkLabel(card, text="No data yet.",
                     font=ctk.CTkFont(family=_FONT, size=12),
                     text_color=C["text2"], fg_color=C["transparent"]
                     ).pack(pady=36)
        return shadow

    days       = list(day_rates.keys())
    vals       = [v * 100 for v in day_rates.values()]
    today_wd   = date.today().weekday()
    bar_colors = [C["accent"] if i == today_wd else C["accent_l"] for i in range(7)]

    fig, ax = plt.subplots(figsize=(4.8, 2.4))
    _style_axes(ax, fig)
    ax.bar(list(range(len(days))), vals, color=bar_colors, width=0.56,
           zorder=3, edgecolor="none", linewidth=0)
    ax.set_xticks(list(range(len(days))))
    ax.set_xticklabels(days, fontsize=10)
    ax.set_ylim(0, 115)
    ax.set_ylabel("% completed", fontsize=9, color=C["text2"], labelpad=8)

    for xi, v in enumerate(vals):
        if v > 0:
            ax.text(xi, v + 3, f"{int(v)}%", ha="center", va="bottom",
                    fontsize=8, color=C["text2"])

    fig.tight_layout(pad=1.2)
    canvas = FigureCanvasTkAgg(fig, master=card)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=(0, 12))
    plt.close(fig)
    return shadow


# ── Heatmap ────────────────────────────────────────────────────────────────────

def _make_heatmap(parent, db_path: str):
    shadow, card = _chart_card(parent, "Activity Heatmap — last 16 weeks",
                                dot_color=C["success"])

    WEEKS = 16
    today = date.today()
    start = today - timedelta(days=today.weekday() + (WEEKS - 1) * 7)

    logs     = db.get_logs_range(db_path, start.isoformat(), today.isoformat())
    habits   = db.get_habits(db_path)
    n_habits = len(habits)

    day_done: dict[str, int] = {}
    for lg in logs:
        ds = lg["date"]
        day_done[ds] = day_done.get(ds, 0) + (1 if lg["completed"] else 0)

    CELL, GAP, LEFT_PAD, TOP_PAD = 16, 3, 34, 22
    cw = LEFT_PAD + WEEKS * (CELL + GAP) + 16
    ch = TOP_PAD + 7 * (CELL + GAP) + 16

    bg     = C["bg_card"]
    canvas = ctk.CTkCanvas(card, width=cw, height=ch,
                            bg=bg, highlightthickness=0)
    canvas.pack(padx=14, pady=(4, 14))

    for row, lbl in enumerate(["M", "T", "W", "T", "F", "S", "S"]):
        y = TOP_PAD + row * (CELL + GAP) + CELL // 2
        canvas.create_text(LEFT_PAD - 8, y, text=lbl, fill=C["text3"],
                            font=(_FONT, 8), anchor="e")

    def _cell_color(rate, is_future):
        if is_future:            return bg
        if rate is None or rate == 0: return C["progress_bg"]
        if rate < 0.34:          return "#C4A882"
        if rate < 0.67:          return "#A07850"
        return C["accent"]

    for week in range(WEEKS):
        for row in range(7):
            d  = start + timedelta(weeks=week, days=row)
            x1 = LEFT_PAD + week * (CELL + GAP)
            y1 = TOP_PAD + row * (CELL + GAP)
            is_future = d > today
            done = day_done.get(d.isoformat(), 0)
            rate = (done / n_habits) if n_habits and not is_future else None
            fill = _cell_color(rate, is_future)
            outline = C["accent"] if d == today else fill
            canvas.create_rectangle(x1, y1, x1 + CELL, y1 + CELL,
                                     fill=fill, outline=outline, width=1.5)
    return shadow


# ── Analytics page ─────────────────────────────────────────────────────────────

class AnalyticsPage(ctk.CTkScrollableFrame):
    def __init__(self, parent, db_path: str, **kw):
        super().__init__(
            parent, fg_color=C["bg"], corner_radius=0,
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["border_dark"], **kw
        )
        self.db_path = db_path
        self.columnconfigure(0, weight=1)
        self._content = None

    def on_show(self):
        try:
            if self._content:
                self._content.destroy()

            self._content = ctk.CTkFrame(self, fg_color=C["transparent"])
            self._content.grid(row=0, column=0, sticky="ew")
            self._content.columnconfigure(0, weight=1)

            # Page header
            hdr = ctk.CTkFrame(self._content, fg_color=C["transparent"])
            hdr.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 4))
            ctk.CTkLabel(
                hdr, text="Analytics",
                font=ctk.CTkFont(family=_FONT, size=22, weight="bold"),
                text_color=C["text"], fg_color=C["transparent"], anchor="w"
            ).pack(anchor="w")
            ctk.CTkLabel(
                hdr, text="Track your progress over time",
                font=ctk.CTkFont(family=_FONT, size=12),
                text_color=C["text3"], fg_color=C["transparent"], anchor="w"
            ).pack(anchor="w")

            if not MATPLOTLIB_OK:
                ctk.CTkLabel(
                    self._content,
                    text="⚠  matplotlib not installed.\nRun: pip install matplotlib",
                    font=ctk.CTkFont(family=_FONT, size=14),
                    text_color=C["warning"], fg_color=C["transparent"]
                ).grid(row=1, column=0, pady=40)
                return

            habits      = db.get_habits(self.db_path)
            daily_rates = db.get_daily_rates(self.db_path, days=30)

            # Stat pills — 3 equal columns, full width
            pills = _make_stat_pills(self._content, self.db_path, habits)
            pills.grid(row=1, column=0, sticky="ew", padx=24, pady=(12, 16))

            # Charts grid
            charts = ctk.CTkFrame(self._content, fg_color=C["transparent"])
            charts.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 24))
            charts.columnconfigure((0, 1), weight=1)

            # Line — full width
            line = _make_line_chart(charts, daily_rates)
            line.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))

            rates30 = [db.get_completion_rate(self.db_path, h["id"], 30) for h in habits]

            # Bar + weekday — side by side
            bar = _make_bar_chart(charts, habits, rates30)
            bar.grid(row=1, column=0, sticky="nsew", padx=(0, 6), pady=(0, 10))

            from insights_engine import analyse
            result = analyse(self.db_path, days=30)
            wd = _make_weekday_chart(charts, result["day_rates"])
            wd.grid(row=1, column=1, sticky="nsew", padx=(6, 0), pady=(0, 10))

            # Heatmap — full width
            hm = _make_heatmap(charts, self.db_path)
            hm.grid(row=2, column=0, columnspan=2, sticky="ew")

        except Exception as e:
            print(f"[Analytics on_show error] {e}")
