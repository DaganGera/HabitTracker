# theme.py — Design system: colors, fonts, shared constants
import platform

FONT_FAMILY = "Segoe UI" if platform.system() == "Windows" else "Helvetica"

# ── Light palette ─────────────────────────────────────────────────────────────
_C_LIGHT = {
    "bg":            "#E8E3D8",
    "bg_card":       "#F5F1EA",
    "bg_card_alt":   "#EDE8E0",
    "bg_hover":      "#DDD8CE",
    "bg_deep":       "#D5D0C5",
    "bg_sidebar":    "#111110",
    "bg_sidebar_h":  "#1C1C1A",
    "bg_sidebar_a":  "#262622",
    "text":          "#1A1814",
    "text2":         "#5A5449",
    "text3":         "#968D82",
    "text_inv":      "#F0EDE6",
    "text_sidebar":  "#C8C4BC",
    "accent":        "#8C6039",
    "accent_h":      "#724D2C",
    "accent_l":      "#C8A87A",
    "accent_bg":     "#F2E8DC",
    "success":       "#3A7850",
    "success_bg":    "#E5F2EB",
    "warning":       "#B87828",
    "warning_bg":    "#FBF0DC",
    "danger":        "#A84040",
    "danger_bg":     "#F9E8E8",
    "info":          "#3A6898",
    "info_bg":       "#E5EEF5",
    "border":        "#CCC7BC",
    "border_dark":   "#B8B3A8",
    "divider":       "#E2DDD4",
    "progress_bg":   "#DDD8CE",
    "transparent":   "transparent",
}

# ── Dark palette ──────────────────────────────────────────────────────────────
_C_DARK = {
    "bg":            "#1A1918",
    "bg_card":       "#242220",
    "bg_card_alt":   "#2C2A28",
    "bg_hover":      "#322E2A",
    "bg_deep":       "#141312",
    "bg_sidebar":    "#0D0D0C",
    "bg_sidebar_h":  "#181716",
    "bg_sidebar_a":  "#222018",
    "text":          "#EDE9E3",
    "text2":         "#A89E94",
    "text3":         "#6A625A",
    "text_inv":      "#EDE9E3",
    "text_sidebar":  "#B0A89E",
    "accent":        "#C8904A",
    "accent_h":      "#A8702A",
    "accent_l":      "#D8A870",
    "accent_bg":     "#2A2010",
    "success":       "#4A9860",
    "success_bg":    "#162416",
    "warning":       "#C89030",
    "warning_bg":    "#2A2010",
    "danger":        "#C85050",
    "danger_bg":     "#2A1818",
    "info":          "#5090C8",
    "info_bg":       "#181E2A",
    "border":        "#3A3630",
    "border_dark":   "#282420",
    "divider":       "#302C28",
    "progress_bg":   "#2A2620",
    "transparent":   "transparent",
}

# Mutable global — all pages import and reference this dict
C: dict = _C_LIGHT.copy()
_dark_mode: bool = False


def apply_theme(dark: bool) -> None:
    """Update C in-place so all existing imports see the new colors."""
    global _dark_mode
    _dark_mode = dark
    C.update(_C_DARK if dark else _C_LIGHT)


def is_dark() -> bool:
    return _dark_mode


# ── Habit palette ──────────────────────────────────────────────────────────────
HABIT_COLORS = [
    "#8C6039", "#3A7850", "#3A6898", "#8B5A8B",
    "#B87828", "#5A7A8B", "#7A5A3A", "#3A7A6A",
    "#A84040", "#6A5A8B",
]

HABIT_EMOJIS = [
    "💪", "🏃", "🧘", "📚", "💧", "🥗", "😴",
    "🎯", "✍️", "🎵", "🧹", "💊", "🙏", "🌟",
    "🔥", "❤️", "🎨", "🏋️", "🚴", "🧠",
]


def font(size: int, weight: str = "normal") -> tuple:
    return (FONT_FAMILY, size, weight)


def bold(size: int) -> tuple:
    return font(size, "bold")
