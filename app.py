# app.py — Main application window with sidebar navigation
import customtkinter as ctk
from theme import C, apply_theme, is_dark
import database as db

# Prevent auto DPI scaling that makes icons/fonts blow up in fullscreen
ctk.set_widget_scaling(1.0)
ctk.set_window_scaling(1.0)

NAV_ITEMS = [
    ("dashboard", "📊", "Dashboard"),
    ("habits",    "✅", "My Habits"),
    ("schedule",  "📅", "Schedule"),
    ("analytics", "📈", "Analytics"),
    ("insights",  "💡", "Insights"),
    ("settings",  "⚙️", "Settings"),
]


# ── Nav button ────────────────────────────────────────────────────────────────

class NavButton(ctk.CTkFrame):
    def __init__(self, parent, icon: str, label: str, command, **kwargs):
        super().__init__(parent, fg_color=C["transparent"],
                         corner_radius=6, cursor="hand2",
                         height=36, **kwargs)
        self.pack_propagate(False)   # lock to exactly 36 px — prevents emoji inflation
        self._active = False
        self._cmd = command

        # Left accent bar
        self._bar = ctk.CTkFrame(self, width=3, corner_radius=2,
                                 fg_color=C["transparent"])
        self._bar.pack(side="left", fill="y", pady=4, padx=(4, 0))

        # Icon — fixed small size, no scaling
        self.icon_lbl = ctk.CTkLabel(
            self, text=icon,
            font=ctk.CTkFont(size=13),
            text_color=C["text_sidebar"], fg_color=C["transparent"], width=24
        )
        self.icon_lbl.pack(side="left", padx=(8, 4))

        # Label
        self.text_lbl = ctk.CTkLabel(
            self, text=label,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=C["text_sidebar"], fg_color=C["transparent"], anchor="w"
        )
        self.text_lbl.pack(side="left", fill="x", expand=True)

        for w in (self, self._bar, self.icon_lbl, self.text_lbl):
            w.bind("<Button-1>", lambda e: self._cmd())
            w.bind("<Enter>", self._on_enter)
            w.bind("<Leave>", self._on_leave)

    def set_active(self, active: bool):
        self._active = active
        if active:
            self.configure(fg_color=C["bg_sidebar_a"])
            self._bar.configure(fg_color=C["accent_l"])
            self.icon_lbl.configure(fg_color=C["bg_sidebar_a"], text_color="#F5EFE6")
            self.text_lbl.configure(
                fg_color=C["bg_sidebar_a"], text_color="#F5EFE6",
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold")
            )
        else:
            self.configure(fg_color=C["transparent"])
            self._bar.configure(fg_color=C["transparent"])
            self.icon_lbl.configure(fg_color=C["transparent"],
                                    text_color=C["text_sidebar"])
            self.text_lbl.configure(
                fg_color=C["transparent"], text_color=C["text_sidebar"],
                font=ctk.CTkFont(family="Segoe UI", size=13)
            )

    def _on_enter(self, _):
        if not self._active:
            for w in (self, self._bar, self.icon_lbl, self.text_lbl):
                w.configure(fg_color=C["bg_sidebar_h"])

    def _on_leave(self, _):
        if not self._active:
            for w in (self, self._bar, self.icon_lbl, self.text_lbl):
                w.configure(fg_color=C["transparent"])


# ── Sidebar ───────────────────────────────────────────────────────────────────

class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, navigate_cb, toggle_theme_cb):
        super().__init__(parent, fg_color=C["bg_sidebar"], corner_radius=0, width=220)
        self.pack_propagate(False)
        self._navigate = navigate_cb
        self._toggle_theme = toggle_theme_cb
        self._buttons: dict[str, NavButton] = {}
        self._build()

    def _build(self):
        # Logo
        logo = ctk.CTkFrame(self, fg_color=C["transparent"])
        logo.pack(fill="x", padx=18, pady=(20, 2))

        ctk.CTkFrame(logo, width=8, height=8, corner_radius=4,
                     fg_color=C["accent_l"]).pack(side="left", pady=10)
        ctk.CTkLabel(
            logo, text="  HabitTracker",
            fg_color=C["transparent"],
            font=ctk.CTkFont(family="Segoe UI", size=17, weight="bold"),
            text_color=C["text_inv"]
        ).pack(side="left")

        ctk.CTkLabel(
            self, text="Build better routines",
            fg_color=C["transparent"],
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color=C["text3"]
        ).pack(anchor="w", padx=18, pady=(0, 10))

        ctk.CTkFrame(self, height=1, fg_color=C["bg_sidebar_a"]).pack(
            fill="x", padx=14, pady=(0, 6)
        )

        # Nav buttons
        for page, icon, label in NAV_ITEMS:
            btn = NavButton(self, icon, label, lambda p=page: self._navigate(p))
            btn.pack(fill="x", padx=8, pady=1)
            self._buttons[page] = btn

        # ── Footer: theme toggle + version
        ctk.CTkFrame(self, height=1, fg_color=C["bg_sidebar_a"]).pack(
            fill="x", padx=14, side="bottom", pady=(0, 0)
        )

        footer = ctk.CTkFrame(self, fg_color=C["transparent"])
        footer.pack(side="bottom", fill="x", padx=12, pady=(6, 12))

        # Theme toggle button
        self._theme_btn = ctk.CTkButton(
            footer,
            text="🌙  Dark Mode" if not is_dark() else "☀️  Light Mode",
            fg_color=C["bg_sidebar_a"], hover_color=C["bg_sidebar_h"],
            text_color=C["text_sidebar"], corner_radius=8, height=30,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            command=self._on_toggle_theme
        )
        self._theme_btn.pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(
            footer, text="v1.1  •  Local & Private",
            fg_color=C["transparent"],
            font=ctk.CTkFont(family="Segoe UI", size=10),
            text_color=C["text_sidebar"]
        ).pack()

    def set_active(self, page: str):
        for name, btn in self._buttons.items():
            btn.set_active(name == page)

    def _on_toggle_theme(self):
        self._toggle_theme()
        self._theme_btn.configure(
            text="🌙  Dark Mode" if not is_dark() else "☀️  Light Mode"
        )


# ── Main application window ───────────────────────────────────────────────────

class HabitTrackerApp(ctk.CTk):
    def __init__(self, db_path: str):
        super().__init__()
        self.db_path = db_path
        self._current_page = None
        self._current_page_name = "dashboard"

        # Load saved theme
        saved_theme = db.get_setting(db_path, "theme", "light")
        if saved_theme == "dark":
            apply_theme(dark=True)
            ctk.set_appearance_mode("Dark")
        else:
            ctk.set_appearance_mode("Light")

        self.title("HabitTracker")
        self.geometry("1200x800")
        self.minsize(960, 660)
        self.configure(fg_color=C["bg"])

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = Sidebar(self, self._navigate, self._toggle_theme)
        self.sidebar.grid(row=0, column=0, sticky="ns")

        self.content = ctk.CTkFrame(self, fg_color=C["bg"], corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self._pages: dict[str, ctk.CTkFrame] = {}
        self._init_pages()
        self._navigate("dashboard")

    def _init_pages(self):
        from page_dashboard import DashboardPage
        from page_habits    import HabitsPage
        from page_schedule  import SchedulePage
        from page_analytics import AnalyticsPage
        from page_insights  import InsightsPage
        from page_settings  import SettingsPage

        self._pages["dashboard"] = DashboardPage(
            self.content, self.db_path,
            on_add_habit=lambda: self._navigate("habits")
        )
        self._pages["habits"] = HabitsPage(
            self.content, self.db_path,
            on_changed=self._on_habits_changed
        )
        self._pages["schedule"] = SchedulePage(self.content, self.db_path)
        self._pages["analytics"] = AnalyticsPage(self.content, self.db_path)
        self._pages["insights"]  = InsightsPage(self.content, self.db_path)
        self._pages["settings"]  = SettingsPage(self.content, self.db_path)

    def _navigate(self, page: str):
        if self._current_page is not None:
            try:
                self._current_page.grid_forget()
            except Exception:
                pass
        p = self._pages[page]
        p.grid(row=0, column=0, sticky="nsew")
        self._current_page = p
        self._current_page_name = page
        self.sidebar.set_active(page)
        # Defer on_show so the widget is fully laid out first
        if hasattr(p, "on_show"):
            self.after(50, lambda pg=p: self._safe_on_show(pg))

    def _safe_on_show(self, page):
        try:
            page.on_show()
        except Exception as e:
            print(f"[on_show error] {e}")

    def _on_habits_changed(self):
        dash = self._pages.get("dashboard")
        if dash and hasattr(dash, "on_show"):
            self._safe_on_show(dash)

    def _toggle_theme(self):
        dark = not is_dark()
        apply_theme(dark)
        ctk.set_appearance_mode("Dark" if dark else "Light")
        db.set_setting(self.db_path, "theme", "dark" if dark else "light")

        # Recreate all pages with new theme colors
        for w in self.content.winfo_children():
            w.destroy()
        self._pages = {}
        self.configure(fg_color=C["bg"])
        self.content.configure(fg_color=C["bg"])
        self._init_pages()
        self._navigate(self._current_page_name)
