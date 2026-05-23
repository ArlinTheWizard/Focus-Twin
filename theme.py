"""
theme.py — Theme system for FocusTwin with light/dark mode support.
Provides centralized theme definitions and theme-aware color utilities.
"""

import flet as ft
from typing import Literal


# ─────────────────────────────────────────────────────────────────────────────
#  Theme Definitions
# ─────────────────────────────────────────────────────────────────────────────

ThemeMode = Literal["light", "dark", "system"]


class ThemeColors:
    """Theme color definitions for light and dark modes."""
    
    # Light Theme Colors
    LIGHT = {
        # Backgrounds
        "background_primary": "#FAFAFA",
        "background_secondary": "#FFFFFF",
        "background_tertiary": "#F5F5F7",
        "background_card": "#FFFFFF",
        
        # Text colors
        "text_primary": "#1C1C1E",
        "text_secondary": "#6B6B70",
        "text_tertiary": "#8E8E93",
        "text_disabled": "#C7C7CC",
        
        # Accent colors
        "accent_primary": "#6C63FF",
        "accent_secondary": "#4FD1C5",
        "accent_warning": "#F6B93B",
        "accent_error": "#FF5757",
        
        # Focus score colors
        "focus_excellent": "#4FD1C5",
        "focus_good": "#F6B93B",
        "focus_poor": "#FF5757",
        
        # Border colors
        "border_subtle": "rgba(0, 0, 0, 0.08)",
        "border_medium": "rgba(0, 0, 0, 0.12)",
        "border_strong": "rgba(0, 0, 0, 0.18)",
        
        # Shadows
        "shadow_subtle": "rgba(0, 0, 0, 0.08)",
        "shadow_medium": "rgba(0, 0, 0, 0.12)",
        "shadow_strong": "rgba(0, 0, 0, 0.16)",
    }
    
    # Dark Theme Colors (existing)
    DARK = {
        # Backgrounds
        "background_primary": "#0D0D0F",
        "background_secondary": "#111114",
        "background_tertiary": "#1A1A1F",
        "background_card": "#1A1A1E",
        
        # Text colors
        "text_primary": "#FFFFFF",
        "text_secondary": "#C1C1D8",
        "text_tertiary": "#7A7A8E",
        "text_disabled": "#7A7A8E",
        
        # Accent colors
        "accent_primary": "#7B72FF",
        "accent_secondary": "#4FD1C5",
        "accent_warning": "#F6B93B",
        "accent_error": "#FF5757",
        
        # Focus score colors
        "focus_excellent": "#4FD1C5",
        "focus_good": "#F6B93B",
        "focus_poor": "#FF5757",
        
        # Border colors
        "border_subtle": "rgba(255, 255, 255, 0.08)",
        "border_medium": "rgba(255, 255, 255, 0.12)",
        "border_strong": "rgba(255, 255, 255, 0.18)",
        
        # Shadows
        "shadow_subtle": "rgba(0, 0, 0, 0.15)",
        "shadow_medium": "rgba(0, 0, 0, 0.25)",
        "shadow_strong": "rgba(0, 0, 0, 0.35)",
    }


# ─────────────────────────────────────────────────────────────────────────────
#  Theme Provider
# ─────────────────────────────────────────────────────────────────────────────

class ThemeProvider:
    """Manages theme state and provides theme-aware colors."""
    
    def __init__(self, theme_mode: ThemeMode = "light"):
        self._theme_mode = theme_mode
        self._current_theme = self._resolve_theme(theme_mode)
    
    def _resolve_theme(self, mode: ThemeMode) -> dict:
        """Resolve the actual theme based on mode."""
        if mode == "system":
            # For system mode, we could detect OS theme preference
            # For now, default to light as it's the new default
            return ThemeColors.LIGHT
        elif mode == "light":
            return ThemeColors.LIGHT
        else:
            return ThemeColors.DARK
    
    def set_theme(self, mode: ThemeMode):
        """Set the theme mode."""
        self._theme_mode = mode
        self._current_theme = self._resolve_theme(mode)
    
    def get_theme_mode(self) -> ThemeMode:
        """Get the current theme mode."""
        return self._theme_mode
    
    def get_color(self, color_key: str) -> str:
        """Get a color from the current theme."""
        return self._current_theme.get(color_key, "#000000")
    
    def get_colors(self) -> dict:
        """Get all colors from the current theme."""
        return self._current_theme.copy()


# Global theme provider instance
_theme_provider = ThemeProvider()


def get_theme_provider() -> ThemeProvider:
    """Get the global theme provider instance."""
    return _theme_provider


def set_theme_mode(mode: ThemeMode):
    """Set the global theme mode."""
    _theme_provider.set_theme(mode)


def get_theme_mode() -> ThemeMode:
    """Get the current global theme mode."""
    return _theme_provider.get_theme_mode()


def get_color(color_key: str) -> str:
    """Get a color from the current theme."""
    return _theme_provider.get_color(color_key)


def get_theme_colors() -> dict:
    """Get all colors from the current theme."""
    return _theme_provider.get_colors()


# ─────────────────────────────────────────────────────────────────────────────
#  Theme-Aware Color Utilities
# ─────────────────────────────────────────────────────────────────────────────

def init_theme_from_prefs(prefs: dict):
    """Initialize theme from user preferences."""
    theme_mode = prefs.get("theme", "light")
    set_theme_mode(theme_mode)


def get_theme_for_prefs(prefs: dict) -> dict:
    """Get theme colors based on user preferences."""
    theme_mode = prefs.get("theme", "light")
    if theme_mode == "system":
        # For system mode, default to light
        return ThemeColors.LIGHT
    elif theme_mode == "light":
        return ThemeColors.LIGHT
    else:
        return ThemeColors.DARK


def get_accent_color(prefs: dict) -> str:
    """Get user's preferred accent color."""
    return prefs.get("accent", "#6C63FF")


def is_light_theme(prefs: dict) -> bool:
    """Check if current theme is light mode."""
    theme_mode = prefs.get("theme", "light")
    return theme_mode in ["light", "system"]


def is_dark_theme(prefs: dict) -> bool:
    """Check if current theme is dark mode."""
    return not is_light_theme(prefs)
