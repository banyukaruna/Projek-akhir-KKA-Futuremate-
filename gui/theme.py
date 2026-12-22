"""CustomTkinter theme adapter for the shared FutureMate palettes."""

import customtkinter as ctk

from shared.theme_palette import DEFAULT_THEME, THEMES, get_theme as _get_theme


# Compatibility with older modules that import COLORS directly.
COLORS = THEMES[DEFAULT_THEME].copy()


def get_theme(name=None):
    """Get the named palette, falling back to the default theme."""
    return _get_theme(DEFAULT_THEME if name is None else name)


def set_theme(name):
    """Update COLORS and the CustomTkinter appearance mode at runtime."""
    new_colors = get_theme(name).copy()
    COLORS.clear()
    COLORS.update(new_colors)
    ctk.set_appearance_mode("light" if name == "light" else "dark")
    return COLORS


def apply_theme(name=None):
    """Set CustomTkinter appearance settings and update the shared COLORS."""
    theme = get_theme(name)
    ctk.set_appearance_mode("light" if name == "light" else "dark")
    ctk.set_default_color_theme("blue")
    COLORS.clear()
    COLORS.update(theme)
