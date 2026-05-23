"""
auth.py — Session persistence for FocusTwin.

Saves the active login token to ~/.focustwin_session so users
stay logged in across app restarts.
"""

import json
import os

SESSION_FILE = os.path.join(os.path.expanduser("~"), ".focustwin_session")


def load_session() -> str | None:
    """Return saved token or None."""
    try:
        with open(SESSION_FILE) as f:
            data = json.load(f)
            return data.get("token")
    except Exception:
        return None


def save_session(token: str):
    try:
        with open(SESSION_FILE, "w") as f:
            json.dump({"token": token}, f)
    except Exception:
        pass


def clear_session():
    try:
        os.remove(SESSION_FILE)
    except Exception:
        pass