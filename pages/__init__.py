"""
pages/__init__.py — Re-exports all page builders.

Usage:
    from pages import build_dashboard, build_focus, build_files, build_settings
"""

from pages.dashboard import build_dashboard
from pages.focus     import build_focus
from pages.learn     import build_learn
from pages.settings  import build_settings

__all__ = ["build_dashboard", "build_focus", "build_learn", "build_settings"]