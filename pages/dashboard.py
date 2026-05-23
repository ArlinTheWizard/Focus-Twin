"""
pages/dashboard.py — Dashboard screen for FocusTwin.
Shows focus stats, XP progress, reading streak, and active book card.
Modern design with enhanced visual hierarchy and interactions.
"""

import flet as ft
import progress as prog
from i18n import t
from ui_system import (
    Colors, Spacing, Typography, BorderRadius, Shadows,
    Animations, create_card, create_stat_card, create_section_header,
    get_accent_color, get_font_size
)
from theme import get_theme_for_prefs


def build_dashboard(prefs: dict) -> ft.Column:
    accent = prefs["accent"]
    fs     = prefs["font_size"]
    lang   = prefs.get("language", "en")

    meta = prog.get_meta()
    total_xp   = meta.get("total_xp",   0)
    streak     = meta.get("streak_days", 0)
    books_done = meta.get("books_done",  0)

    # Enhanced leveling system
    level_info = prog.calculate_level(total_xp)
    level = level_info["level"]
    level_title = level_info["title"]
    level_pct = level_info["level_progress"]
    level_xp_needed = level_info["xp_needed"]
    current_level_xp = total_xp - (level_xp_needed * (level - 1) if level > 1 else 0)

    # ── Focus data from tracker ───────────────────────────────────────────────────
    import tracker as trk
    snap = trk.tracker.snapshot() if trk.tracker else {
        "keystrokes": 0, "clicks": 0, "mouse_dist_px": 0.0,
        "idle_sec": 0, "session_sec": 0, "focus_score": 0,
        "active_app": "—", "app_times": {}, "buckets": [],
        "focus_sessions": [], "tracking_ok": False,
    }

    # Format focus score color
    def _score_color(score: int) -> str:
        if score >= 75:
            return "#43C6AC"
        if score >= 45:
            return "#F9A825"
        return "#FF6B6B"

    # Format duration
    def _fmt_duration(seconds: float) -> str:
        seconds = int(seconds)
        if seconds < 60:
            return f"{seconds}s"
        m, s = divmod(seconds, 60)
        if m < 60:
            return f"{m}m {s:02d}s"
        h, m = divmod(m, 60)
        return f"{h}h {m:02d}m"

    # Format distance
    def _fmt_dist(px: float) -> str:
        if px < 1000:
            return f"{int(px)} px"
        return f"{px / 1000:.1f} K px"

    # Create modern focus stat cards
    focus_cards = [
        (t("dashboard.focus_score", prefs), str(snap["focus_score"]), ft.Icons.CENTER_FOCUS_STRONG_OUTLINED, _score_color(snap["focus_score"])),
        (t("dashboard.session_time", prefs), _fmt_duration(snap["session_sec"]), ft.Icons.ACCESS_TIME, Colors.get(prefs, "accent_primary")),
        (t("dashboard.keystrokes", prefs), str(snap["keystrokes"]), ft.Icons.KEYBOARD, Colors.get(prefs, "accent_secondary")),
        (t("dashboard.mouse_activity", prefs), _fmt_dist(snap["mouse_dist_px"]), ft.Icons.MOUSE, Colors.get(prefs, "accent_warning")),
    ]

    cards = []
    for title, value, icon, color in focus_cards:
        cards.append(
            create_stat_card(
                title=title,
                value=value,
                icon=ft.Icon(icon, size=20, color=color),
                color=color,
                accent_color=get_accent_color(prefs),
                prefs=prefs,
            )
        )

    # ── XP card ───────────────────────────────────────────────────────────────
    xp_card = create_card(
        content=ft.Column(
            [
                ft.Row([
                    ft.Column([
                        ft.Row([
                            ft.Text(t("dashboard.level_label", prefs), size=Typography.TEXT_SM, color=Colors.get(prefs, "text_tertiary")),
                            ft.Text(f"{level}", size=Typography.TEXT_2XL, weight=Typography.WEIGHT_BOLD, color=get_accent_color(prefs)),
                        ], spacing=Spacing.XS),
                        ft.Text(level_title, size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_secondary")),
                    ], spacing=0, tight=True),
                    ft.Column([
                        ft.Text(f"{current_level_xp}/{level_xp_needed}", size=Typography.TEXT_SM,
                                color=Colors.get(prefs, "text_tertiary")),
                        ft.Container(
                            ft.Container(
                                height=6,
                                bgcolor=ft.Colors.with_opacity(0.2, get_accent_color(prefs)),
                                border_radius=BorderRadius.XS,
                            ),
                            bgcolor=Colors.get(prefs, "background_tertiary"),
                            border_radius=BorderRadius.XS,
                            width=120,
                        ),
                    ], spacing=Spacing.XS, horizontal_alignment=ft.CrossAxisAlignment.END),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Container(height=Spacing.SM),
                ft.Text(f"{total_xp} Total XP", size=Typography.TEXT_SM,
                        color=Colors.get(prefs, "text_tertiary")),
                ft.Divider(height=Spacing.SM, color=ft.Colors.TRANSPARENT),
                ft.Row([
                    ft.Column([
                        ft.Row([
                            ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT_OUTLINED, size=18, color=Colors.get(prefs, "accent_warning")),
                            ft.Text(str(streak), size=Typography.TEXT_XL,
                                    weight=Typography.WEIGHT_BOLD, color=Colors.get(prefs, "accent_warning")),
                        ], spacing=Spacing.XS),
                        ft.Text(
                            t("dashboard.streak_label", prefs),
                            size=Typography.TEXT_XS,
                            color=Colors.get(prefs, "text_tertiary"),
                        ),
                    ], spacing=2, tight=True,
                       horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Column([
                        ft.Row([
                            ft.Icon(ft.Icons.MENU_BOOK_OUTLINED, size=18, color=Colors.get(prefs, "accent_secondary")),
                            ft.Text(str(books_done), size=Typography.TEXT_XL,
                                    weight=Typography.WEIGHT_BOLD, color=Colors.get(prefs, "accent_secondary")),
                        ], spacing=Spacing.XS),
                        ft.Text(
                            t("dashboard.books_label", prefs),
                            size=Typography.TEXT_XS,
                            color=Colors.get(prefs, "text_tertiary"),
                        ),
                    ], spacing=2, tight=True,
                       horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ], spacing=Spacing.LG, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Divider(height=Spacing.SM, color=ft.Colors.TRANSPARENT),
                ft.ProgressBar(
                    value=level_pct,
                    color=get_accent_color(prefs),
                    bgcolor=Colors.get(prefs, "background_tertiary"),
                    height=6,
                    border_radius=BorderRadius.XS,
                ),
            ],
            spacing=0, tight=True,
        ),
        padding=Spacing.LG,
        accent_color=get_accent_color(prefs),
        prefs=prefs,
    )

    # ── Active books ──────────────────────────────────────────────────────────
    from pages.learn import BOOK_CATALOG
    active_books = []
    for book in BOOK_CATALOG:
        bp = prog.get_book_progress(book["id"])
        if bp.get("total", 0) > 0 and not bp.get("done", False):
            active_books.append((book, bp))

    active_cards = []
    for book, bp in active_books[:3]:
        page_n = bp.get("page", 0)
        total  = bp.get("total", 1)
        pct    = (page_n + 1) / max(1, total)
        active_cards.append(
            create_card(
                content=ft.Column([
                    ft.Row([
                        ft.Container(
                            ft.Icon(book["icon"], size=16, color=book["color"]),
                            bgcolor=ft.Colors.with_opacity(0.12, book["color"]),
                            border_radius=BorderRadius.SM,
                            padding=ft.padding.all(8),
                        ),
                        ft.Column([
                            ft.Text(book["title"], size=Typography.TEXT_BASE,
                                    weight=Typography.WEIGHT_SEMI_BOLD, color=Colors.get(prefs, "text_primary")),
                            ft.Text(book["author"], size=Typography.TEXT_XS,
                                    color=Colors.get(prefs, "text_tertiary")),
                        ], spacing=Spacing.XS, tight=True, expand=True),
                        ft.Text(f"{int(pct * 100)}%", size=Typography.TEXT_SM,
                                color=book["color"], weight=Typography.WEIGHT_SEMI_BOLD),
                    ], spacing=Spacing.SM, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.ProgressBar(
                        value=pct,
                        color=book["color"],
                        bgcolor=Colors.get(prefs, "background_tertiary"),
                        height=4,
                        border_radius=BorderRadius.XS,
                    ),
                ], spacing=Spacing.SM, tight=True),
                padding=Spacing.MD,
                accent_color=get_accent_color(prefs),
                prefs=prefs,
            )
        )

    reading_section = ft.Column([], spacing=Spacing.SM, tight=True) if active_cards else ft.Column([], tight=True)

    if active_cards:
        reading_section.controls = [
            create_section_header(
                t("dashboard.currently_reading_title", prefs),
                t("dashboard.currently_reading_subtitle", prefs),
                get_accent_color(prefs),
                prefs
            ),
            ft.Container(height=Spacing.SM),
            ft.Row(active_cards, spacing=Spacing.MD),
        ]


    col_controls = [
        create_section_header(
            t("dashboard.title", prefs),
            t("dashboard.subtitle", prefs),
            get_accent_color(prefs),
            prefs
        ),
        ft.Container(height=Spacing.MD),
        xp_card,
        ft.Container(height=Spacing.LG),
        ft.Row(cards, spacing=Spacing.MD),
    ]

    if active_cards:
        col_controls += [
            ft.Container(height=Spacing.XL),
            reading_section,
        ]

    
    return ft.Column(
        col_controls,
        spacing=Spacing.SM,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )