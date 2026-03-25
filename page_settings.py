# page_settings.py — Application settings
from __future__ import annotations
import customtkinter as ctk
import tkinter.filedialog as fd
import tkinter.messagebox as mb
from theme import C, is_dark
import database as db
import schedule_engine as sch

_FONT = "Segoe UI"


class SettingsPage(ctk.CTkScrollableFrame):
    def __init__(self, parent, db_path: str, **kw):
        super().__init__(
            parent, fg_color=C["bg"], corner_radius=0,
            scrollbar_button_color=C["border"],
            scrollbar_button_hover_color=C["border_dark"], **kw
        )
        self.db_path = db_path
        self.columnconfigure(0, weight=1)
        self._built = False

    def on_show(self):
        try:
            if not self._built:
                self._build()
                self._built = True
        except Exception as e:
            print(f"[SettingsPage on_show error] {e}")

    def _build(self):
        # Page header
        hdr = ctk.CTkFrame(self, fg_color=C["transparent"])
        hdr.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 4))
        ctk.CTkLabel(hdr, text="Settings",
                     font=ctk.CTkFont(family=_FONT, size=22, weight="bold"),
                     text_color=C["text"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w")
        ctk.CTkLabel(hdr, text="Personalise your HabitTracker experience",
                     font=ctk.CTkFont(family=_FONT, size=12),
                     text_color=C["text3"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w")

        body = ctk.CTkFrame(self, fg_color=C["transparent"])
        body.grid(row=1, column=0, sticky="ew", padx=24, pady=(4, 24))
        body.columnconfigure(0, weight=1)

        # ── Profile ────────────────────────────────────────────────────────
        self._section(body, "👤  Profile", row=0)
        profile = self._shadow_card(body, row=1)

        self._row_label(profile, "Your name", "Shown in the dashboard greeting")
        name_saved = db.get_setting(self.db_path, "user_name", "")
        self._name_var = ctk.StringVar(value=name_saved)

        name_row = ctk.CTkFrame(profile, fg_color=C["transparent"])
        name_row.pack(fill="x", padx=16, pady=(0, 18))
        ctk.CTkEntry(
            name_row, textvariable=self._name_var,
            placeholder_text="e.g. Alex",
            height=38, corner_radius=9,
            fg_color=C["bg_deep"], border_color=C["border"],
            text_color=C["text"], border_width=1
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(
            name_row, text="Save",
            fg_color=C["accent"], hover_color=C["accent_h"],
            text_color="#FFFFFF", corner_radius=9, height=38, width=80,
            font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
            command=self._save_name
        ).pack(side="left")

        # ── Data ───────────────────────────────────────────────────────────
        self._section(body, "💾  Data", row=2)
        data = self._shadow_card(body, row=3)

        self._row_label(data, "Export to CSV", "Download the last 90 days of logs")
        ctk.CTkButton(
            data, text="📥  Export CSV",
            fg_color=C["bg_deep"], hover_color=C["border"],
            text_color=C["text"], border_width=1, border_color=C["border"],
            corner_radius=9, height=38, width=160,
            command=self._export_csv
        ).pack(anchor="w", padx=16, pady=(0, 4))

        ctk.CTkFrame(data, height=1, fg_color=C["divider"]).pack(fill="x", padx=16, pady=8)

        self._row_label(data, "Data location", "Your habits are stored locally at:")
        ctk.CTkLabel(
            data, text=self.db_path,
            font=ctk.CTkFont(family="Courier New", size=11),
            text_color=C["text2"], fg_color=C["bg_deep"],
            corner_radius=7
        ).pack(fill="x", padx=16, pady=(0, 18))

        # ── Analysis window ────────────────────────────────────────────────
        self._section(body, "📊  Analysis Window", row=4)
        analysis = self._shadow_card(body, row=5)

        self._row_label(analysis, "Insights period",
                        "Number of days used for Insights analysis")
        period_saved = db.get_setting(self.db_path, "analysis_days", "30")
        ctk.CTkOptionMenu(
            analysis,
            values=["7 days", "14 days", "30 days", "60 days", "90 days"],
            variable=ctk.StringVar(value=f"{period_saved} days"),
            fg_color=C["bg_deep"], button_color=C["accent"],
            button_hover_color=C["accent_h"], text_color=C["text"],
            dropdown_fg_color=C["bg_card"],
            font=ctk.CTkFont(family=_FONT, size=13),
            command=self._save_period
        ).pack(anchor="w", padx=16, pady=(0, 18))

        # ── Appearance ─────────────────────────────────────────────────────
        self._section(body, "🎨  Appearance", row=6)
        appear = self._shadow_card(body, row=7)

        self._row_label(appear, "Theme", "Switch between light and dark mode")
        theme_row = ctk.CTkFrame(appear, fg_color=C["transparent"])
        theme_row.pack(anchor="w", padx=16, pady=(0, 18))
        self._theme_var = ctk.StringVar(value="Dark" if is_dark() else "Light")
        ctk.CTkSegmentedButton(
            theme_row,
            values=["Light", "Dark"],
            variable=self._theme_var,
            fg_color=C["bg_deep"],
            selected_color=C["accent"],
            selected_hover_color=C["accent_h"],
            unselected_color=C["bg_deep"],
            unselected_hover_color=C["bg_hover"],
            text_color=C["text"],
            font=ctk.CTkFont(family=_FONT, size=12),
            command=self._apply_theme
        ).pack(side="left")

        # ── OpenRouter API Key ──────────────────────────────────────────────
        self._section(body, "🤖  AI Schedule  (OpenRouter)", row=8)
        ai_card = self._shadow_card(body, row=9)

        self._row_label(ai_card, "OpenRouter API Key",
                        "Used by the AI Schedule Planner page")
        key_saved = db.get_setting(self.db_path, "openrouter_key", sch.DEFAULT_API_KEY)
        self._or_key_var = ctk.StringVar(value=key_saved)

        key_row = ctk.CTkFrame(ai_card, fg_color=C["transparent"])
        key_row.pack(fill="x", padx=16, pady=(0, 18))
        ctk.CTkEntry(
            key_row, textvariable=self._or_key_var,
            show="•", height=38, corner_radius=9,
            fg_color=C["bg_deep"], border_color=C["border"],
            text_color=C["text"], border_width=1
        ).pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(
            key_row, text="Save",
            fg_color=C["accent"], hover_color=C["accent_h"],
            text_color="#FFFFFF", corner_radius=9, height=38, width=80,
            font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
            command=self._save_or_key
        ).pack(side="left")

        # ── About ──────────────────────────────────────────────────────────
        self._section(body, "ℹ️  About", row=10)
        about = self._shadow_card(body, row=11)

        ctk.CTkLabel(about, text="HabitTracker",
                     font=ctk.CTkFont(family=_FONT, size=15, weight="bold"),
                     text_color=C["text"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w", padx=16, pady=(18, 2))

        # Version pill
        pill_row = ctk.CTkFrame(about, fg_color=C["transparent"])
        pill_row.pack(anchor="w", padx=16, pady=(0, 4))
        pill = ctk.CTkFrame(pill_row, fg_color=C["accent_bg"], corner_radius=10)
        pill.pack(side="left")
        ctk.CTkLabel(pill, text="v1.0",
                     font=ctk.CTkFont(family=_FONT, size=11, weight="bold"),
                     text_color=C["accent"], fg_color=C["transparent"]
                     ).pack(padx=10, pady=4)

        for line in [
            "Built with Python + CustomTkinter",
            "Inspired by the structure-first philosophy of MindForm",
            "All data stored locally — your habits are private.",
        ]:
            ctk.CTkLabel(about, text=line,
                         font=ctk.CTkFont(family=_FONT, size=12),
                         text_color=C["text2"], fg_color=C["transparent"], anchor="w"
                         ).pack(anchor="w", padx=16, pady=(0, 2))
        ctk.CTkFrame(about, height=16, fg_color=C["transparent"]).pack()

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _section(self, parent, text: str, row: int):
        frame = ctk.CTkFrame(parent, fg_color=C["transparent"])
        frame.grid(row=row, column=0, sticky="w", pady=(24, 6))
        ctk.CTkFrame(frame, width=3, fg_color=C["accent"],
                     corner_radius=2).pack(side="left", fill="y", padx=(0, 10))
        ctk.CTkLabel(frame, text=text,
                     font=ctk.CTkFont(family=_FONT, size=14, weight="bold"),
                     text_color=C["text"], fg_color=C["transparent"]
                     ).pack(side="left")

    def _shadow_card(self, parent, row: int) -> ctk.CTkFrame:
        shadow = ctk.CTkFrame(parent, fg_color=C["border_dark"], corner_radius=14)
        shadow.grid(row=row, column=0, sticky="ew")
        card = ctk.CTkFrame(shadow, fg_color=C["bg_card"], corner_radius=13)
        card.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))
        card.columnconfigure(0, weight=1)
        return card

    def _row_label(self, parent, title: str, subtitle: str):
        ctk.CTkLabel(parent, text=title,
                     font=ctk.CTkFont(family=_FONT, size=13, weight="bold"),
                     text_color=C["text"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w", padx=16, pady=(16, 0))
        ctk.CTkLabel(parent, text=subtitle,
                     font=ctk.CTkFont(family=_FONT, size=11),
                     text_color=C["text3"], fg_color=C["transparent"], anchor="w"
                     ).pack(anchor="w", padx=16, pady=(1, 6))

    # ── Actions ───────────────────────────────────────────────────────────────

    def _save_name(self):
        db.set_setting(self.db_path, "user_name", self._name_var.get().strip())
        mb.showinfo("Saved", "Name saved successfully!")

    def _export_csv(self):
        path = fd.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="habit_export.csv",
            title="Export Habits as CSV"
        )
        if path:
            db.export_csv(self.db_path, path)
            mb.showinfo("Exported", f"Data exported to:\n{path}")

    def _save_period(self, value: str):
        db.set_setting(self.db_path, "analysis_days", value.split()[0])

    def _apply_theme(self, value: str):
        # Delegate to app-level toggle if theme actually changed
        dark = (value == "Dark")
        if dark != is_dark():
            # Find the root HabitTrackerApp and call its toggle
            root = self.winfo_toplevel()
            if hasattr(root, "_toggle_theme"):
                root._toggle_theme()

    def _save_or_key(self):
        key = self._or_key_var.get().strip()
        if key:
            db.set_setting(self.db_path, "openrouter_key", key)
            mb.showinfo("Saved", "OpenRouter API key saved!")
