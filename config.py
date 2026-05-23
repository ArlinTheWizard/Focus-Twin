"""
config.py — App-wide constants, preferences, and persistence.
"""

import json
import os

APP_NAME   = "FocusTwin"
PREFS_FILE = os.path.join(os.path.expanduser("~"), ".focustwin_prefs.json")

DEFAULT_PREFS = {
    "theme":            "light",
    "accent":           "#6C63FF",
    "font_size":        14,
    "sidebar_expanded": True,
    "sidebar_width":    220,
    "compact_sidebar":  False,
    "show_labels":      True,
    "startup_page":     "dashboard",
    "clock_format":     "24h",
    # tracking
    "idle_threshold":   120,   # seconds before marking as idle
    "focus_window":     10,    # minutes used for rolling focus score
}

ACCENT_OPTIONS = [
    {"name": "Violet", "color": "#6C63FF"},
    {"name": "Coral",  "color": "#FF6B6B"},
    {"name": "Teal",   "color": "#43C6AC"},
    {"name": "Amber",  "color": "#F9A825"},
    {"name": "Rose",   "color": "#EC407A"},
    {"name": "Sky",    "color": "#29B6F6"},
    {"name": "Lime",   "color": "#9CCC65"},
    {"name": "Slate",  "color": "#78909C"},
]

NAV_ITEMS = [
    ("dashboard", "GRID_VIEW_ROUNDED",  "Dashboard"),
    ("focus",     "TRACK_CHANGES",      "Focus"),
    ("learn",     "MENU_BOOK_OUTLINED", "Learn"),
    ("contacts",  "CONTACT_MAIL_OUTLINED", "Contacts"),
    ("uploads",   "CLOUD_UPLOAD_OUTLINED", "Uploads"),
    ("files",     "FOLDER_OUTLINED",    "Files"),
]


def load_prefs() -> dict:
    try:
        with open(PREFS_FILE) as f:
            data = json.load(f)
            return {**DEFAULT_PREFS, **data}
    except Exception:
        return DEFAULT_PREFS.copy()


def save_prefs(prefs: dict) -> None:
    try:
        with open(PREFS_FILE, "w") as f:
            json.dump(prefs, f, indent=2)
    except Exception:
        pass

# language is added to DEFAULT_PREFS at runtime import — patch here:
DEFAULT_PREFS["language"] = "en"