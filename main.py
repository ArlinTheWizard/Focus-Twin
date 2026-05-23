"""
main.py — FocusTwin entry point.
Auth gate → main app with sidebar, pages, tracker, and focus auto-refresh.
"""

import asyncio
import datetime
import os

import flet as ft

import auth as auth_mod
import db
import tracker as trk
from config  import APP_NAME, load_prefs, save_prefs
from sidebar import build_sidebar
from pages   import build_dashboard, build_focus, build_learn, build_settings
from pages.login    import build_login
from pages.contacts import build_contacts
from pages.uploads  import build_uploads
from pages.files    import build_files
from theme import get_theme_for_prefs, is_light_theme

FOCUS_REFRESH_SEC = 5


# ─────────────────────────────────────────────────────────────────────────────
#  Clock
# ─────────────────────────────────────────────────────────────────────────────

def _now_str(prefs: dict) -> str:
    fmt = "%H:%M"
    return datetime.datetime.now().strftime(fmt)


async def _clock_loop(clock_text: ft.Text, prefs: dict):
    while True:
        await asyncio.sleep(30)
        clock_text.value = _now_str(prefs)
        try:
            clock_text.update()
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────────────────────
#  Focus live-refresh loop
# ─────────────────────────────────────────────────────────────────────────────

async def _focus_refresh_loop(current_page: list, focus_updater: list):
    while True:
        await asyncio.sleep(FOCUS_REFRESH_SEC)
        if current_page[0] == "focus" and focus_updater[0] is not None:
            try:
                focus_updater[0]()
            except Exception:
                pass


# ─────────────────────────────────────────────────────────────────────────────
#  App
# ─────────────────────────────────────────────────────────────────────────────

def main(page: ft.Page):
    prefs = load_prefs()

    # ── Init DB and tracker ───────────────────────────────────────────────────
    db.init_db()

    trk.tracker = trk.InputTracker(
        idle_threshold   = prefs.get("idle_threshold", 120),
        focus_window_min = prefs.get("focus_window",   10),
    )
    trk.tracker.start()

    # ── Window ────────────────────────────────────────────────────────────────
    page.title             = APP_NAME
    logo_path = os.path.join(os.path.dirname(__file__), "logo.jpg")
    if os.path.exists(logo_path):
        page.window.icon = logo_path
    page.window.width      = 1100
    page.window.height     = 700
    page.window.min_width  = 820
    page.window.min_height = 560
    page.padding           = 0
    theme_colors = get_theme_for_prefs(prefs)
    page.bgcolor           = theme_colors.get("background_primary", "#0D0D0F")

    # ── Shared state ──────────────────────────────────────────────────────────
    current_user  = [None]      # dict | None
    current_token = [None]      # str  | None
    current_page  = [prefs.get("startup_page", "dashboard")]
    focus_updater = [None]

    # ── Clock ─────────────────────────────────────────────────────────────────
    clock_text = ft.Text(
        _now_str(prefs),
        size=11,
        color=ft.Colors.with_opacity(0.3, ft.Colors.BLACK if is_light_theme(prefs) else ft.Colors.WHITE),
    )

    # ── Main layout refs ──────────────────────────────────────────────────────
    sidebar_wrapper = ft.Container()
    content_area    = ft.Container(
        expand=True,
        padding=ft.padding.only(top=32, right=36, bottom=32, left=36),
    )
    root_view = ft.Row(
        [sidebar_wrapper, content_area],
        spacing=0, expand=True,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    # ── Page router ───────────────────────────────────────────────────────────
    def render_page():
        focus_updater[0] = None
        p = current_page[0]

        if p == "dashboard":
            content_area.content = build_dashboard(prefs)
        elif p == "focus":
            col, upd = build_focus(prefs)
            content_area.content = col
            focus_updater[0]     = upd
        elif p == "learn":
            content_area.content = build_learn(prefs, page)
        elif p == "contacts":
            content_area.content = build_contacts(prefs, current_user[0])
        elif p == "uploads":
            content_area.content = build_uploads(page, prefs, current_user[0])
        elif p == "files":
            import admin_server
            admin_url = admin_server.get_url() if admin_server.is_running() else None
            content_area.content = build_files(page, prefs, current_user[0], admin_url)
        elif p == "settings":
            content_area.content = build_settings(prefs, on_settings_change, current_user[0])

        try:
            content_area.update()
        except Exception:
            pass

    # ── Sidebar refresh ───────────────────────────────────────────────────────
    def refresh_sidebar():
        sidebar_wrapper.content = build_sidebar(
            prefs           = prefs,
            current_page    = current_page,
            clock_text      = clock_text,
            on_nav          = on_nav,
            on_settings_nav = on_settings_nav,
            user            = current_user[0],
            on_logout       = on_logout,
        )
        try:
            sidebar_wrapper.update()
        except Exception:
            pass

    # ── Navigation ────────────────────────────────────────────────────────────
    def on_nav(key: str):
        current_page[0] = key
        refresh_sidebar()
        render_page()

    def on_settings_nav():
        current_page[0] = "settings"
        refresh_sidebar()
        render_page()

    def on_settings_change():
        if trk.tracker:
            trk.tracker.idle_threshold   = prefs.get("idle_threshold", 120)
            trk.tracker.focus_window_sec = prefs.get("focus_window", 10) * 60
        refresh_sidebar()

        # Update page background color when theme changes
        old_theme = getattr(page, "_last_theme", None)
        new_theme = prefs.get("theme", "light")
        page._last_theme = new_theme

        if old_theme and old_theme != new_theme:
            # Theme changed - update page background color
            theme_colors = get_theme_for_prefs(prefs)
            page.bgcolor = theme_colors.get("background_primary", "#0D0D0F")
            page.update()

        render_page()

    # ── Auth ──────────────────────────────────────────────────────────────────
    def is_admin() -> bool:
        """Check if current user has admin role"""
        user = current_user[0]
        return user and user.get("role") == "admin"

    def show_login():
        page.controls.clear()
        page.add(build_login(prefs, on_login_success))
        page.update()

    def on_login_success(user: dict, token: str):
        current_user[0]  = user
        current_token[0] = token
        # Set user ID in progress module for database operations
        import progress as prog
        prog.set_current_user_id(user["id"])
        # Sync cloud progress into local progress file
        _sync_from_db(user["id"])
        show_main_app()

    def on_logout():
        if current_token[0]:
            db.logout_token(current_token[0])
            auth_mod.clear_session()
        current_user[0]  = None
        current_token[0] = None
        # Clear user ID in progress module
        import progress as prog
        prog.set_current_user_id(None)
        show_login()

    def _sync_from_db(user_id: int):
        """Initialize user progress meta if not exists (now DB-based)."""
        # Database system handles this automatically, no sync needed
        pass

    # ── Main app shell ────────────────────────────────────────────────────────
    def show_main_app():
        page.controls.clear()
        page.add(root_view)
        page.update()
        refresh_sidebar()
        render_page()
        # start background tasks (idempotent guard with a simple flag)
        if not getattr(page, "_tasks_started", False):
            page._tasks_started = True
            page.run_task(_clock_loop, clock_text, prefs)
            page.run_task(_focus_refresh_loop, current_page, focus_updater)

    # ── Window close ──────────────────────────────────────────────────────────
    def on_window_event(e):
        if e.data == "close":
            # push local progress to DB for logged-in user
            if current_user[0]:
                _push_progress_to_db(current_user[0]["id"])
            if trk.tracker:
                trk.tracker.stop()

    def _push_progress_to_db(user_id: int):
        """No longer needed - progress is saved directly to database."""
        pass

    page.window.on_event = on_window_event

    # ── Boot: try to resume session ───────────────────────────────────────────
    saved_token = auth_mod.load_session()
    if saved_token:
        user = db.get_user_by_token(saved_token)
        if user:
            current_user[0]  = user
            current_token[0] = saved_token
            # Set user ID in progress module for database operations
            import progress as prog
            prog.set_current_user_id(user["id"])
            _sync_from_db(user["id"])
            show_main_app()
            return

    show_login()


ft.app(target=main)