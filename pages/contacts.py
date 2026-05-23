"""
pages/contacts.py — Contacts & messaging screen with refined design.

Users can send support/feedback/general messages saved to SQLite.
They can also view their own message history.
"""

import datetime
import flet as ft
import db
from i18n import t
from ui_system import (
    Colors, Spacing, Typography, BorderRadius, Shadows,
    Animations, create_card, create_button, create_section_header,
    get_accent_color, get_font_size
)
from theme import get_theme_for_prefs


def build_contacts(prefs: dict, user: dict | None) -> ft.Column:
    accent = get_accent_color(prefs)
    fs = get_font_size(prefs)
    lang = prefs.get("language", "en")
    theme_colors = get_theme_for_prefs(prefs)

    user_id = user["id"] if user else None
    username = user["display_name"] if user else t("contacts.guest", prefs)

    # ── Category options ──────────────────────────────────────────────────────
    CATEGORIES = [
        ("general", ft.Icons.CHAT_BUBBLE_OUTLINE, theme_colors.get("accent_primary"), t("contacts.cat_general", prefs)),
        ("feedback", ft.Icons.RATE_REVIEW_OUTLINED, theme_colors.get("accent_secondary"), t("contacts.cat_feedback", prefs)),
        ("support", ft.Icons.HELP_OUTLINE, theme_colors.get("accent_warning"), t("contacts.cat_support", prefs)),
        ("bug", ft.Icons.BUG_REPORT_OUTLINED, theme_colors.get("accent_error"), t("contacts.cat_bug", prefs)),
    ]

    # ── State ─────────────────────────────────────────────────────────────────
    sel_cat = ["general"]
    tab_state = ["compose"]  # "compose" | "inbox"

    # ── Refs for compose form ─────────────────────────────────────────────────
    _subject = ft.TextField(
        label=t("contacts.subject", prefs),
        border_radius=BorderRadius.SM,
        bgcolor=theme_colors.get("background_tertiary"),
        border_color=theme_colors.get("border_subtle"),
        focused_border_color=accent,
        color=theme_colors.get("text_primary"),
        label_style=ft.TextStyle(color=theme_colors.get("text_tertiary")),
        text_size=Typography.TEXT_BASE,
        cursor_color=theme_colors.get("text_primary"),
    )
    _body = ft.TextField(
        label=t("contacts.message", prefs),
        multiline=True,
        min_lines=4,
        max_lines=8,
        border_radius=BorderRadius.SM,
        bgcolor=theme_colors.get("background_tertiary"),
        border_color=theme_colors.get("border_subtle"),
        focused_border_color=accent,
        color=theme_colors.get("text_primary"),
        label_style=ft.TextStyle(color=theme_colors.get("text_tertiary")),
        text_size=Typography.TEXT_BASE,
        cursor_color=theme_colors.get("text_primary"),
    )
    _status = ft.Text("", size=Typography.TEXT_XS, color=theme_colors.get("accent_secondary"), visible=False)
    _cat_row = ft.Row(spacing=Spacing.SM)

    # ── Category chips ────────────────────────────────────────────────────────
    def _rebuild_cat_chips():
        _cat_row.controls.clear()
        for key, icon, color, label in CATEGORIES:
            is_sel = sel_cat[0] == key
            _cat_row.controls.append(
                ft.Container(
                    ft.Row([
                        ft.Icon(icon, size=12,
                                color=theme_colors.get("text_primary") if is_sel
                                else theme_colors.get("text_tertiary")),
                        ft.Text(label, size=Typography.TEXT_XS,
                                color=theme_colors.get("text_primary") if is_sel
                                else theme_colors.get("text_tertiary")),
                    ], spacing=Spacing.XS),
                    bgcolor=color if is_sel else theme_colors.get("background_tertiary"),
                    border_radius=BorderRadius.SM,
                    padding=ft.padding.symmetric(horizontal=Spacing.SM, vertical=Spacing.XS),
                    border=ft.border.all(1, color if is_sel
                                        else theme_colors.get("border_subtle")),
                    on_click=lambda e, k=key: _select_cat(k),
                    ink=True,
                )
            )
        try:
            _cat_row.update()
        except Exception:
            pass

    def _select_cat(key: str):
        sel_cat[0] = key
        _rebuild_cat_chips()

    _rebuild_cat_chips()

    # ── Send handler ──────────────────────────────────────────────────────────
    def _send(e):
        subj = _subject.value.strip()
        body = _body.value.strip()
        if not subj or not body:
            _status.value = t("contacts.err_empty", prefs)
            _status.color = theme_colors.get("accent_error")
            _status.visible = True
            try:
                _status.update()
            except Exception:
                pass
            return

        ok = db.send_message(user_id, username, subj, body, sel_cat[0])
        if ok:
            _subject.value = ""
            _body.value = ""
            _status.value = t("contacts.sent_ok", prefs)
            _status.color = theme_colors.get("accent_secondary")
            _status.visible = True
            try:
                _subject.update()
                _body.update()
                _status.update()
            except Exception:
                pass
        else:
            _status.value = t("contacts.err_send", prefs)
            _status.color = theme_colors.get("accent_error")
            _status.visible = True
            try:
                _status.update()
            except Exception:
                pass

    # ── Compose tab ───────────────────────────────────────────────────────────
    def _compose_view() -> ft.Column:
        sender_row = create_card(
            content=ft.Row([
                ft.Container(
                    ft.Text(
                        (username[0].upper() if username else "?"),
                        size=Typography.TEXT_BASE, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary"),
                    ),
                    bgcolor=user["avatar_color"] if user else accent,
                    border_radius=BorderRadius.LG,
                    width=32, height=32,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column([
                    ft.Text(username, size=Typography.TEXT_BASE,
                            weight=Typography.WEIGHT_SEMI_BOLD, color=theme_colors.get("text_primary")),
                    ft.Text(user["email"] if user else t("contacts.guest_note", prefs),
                            size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
                ], spacing=Spacing.XS, tight=True),
            ], spacing=Spacing.SM, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
            hover_effect=False,
            prefs=prefs,
        )

        return ft.Column(
            [
                ft.Text(t("contacts.compose_title", prefs), size=Typography.TEXT_XL,
                        weight=Typography.WEIGHT_SEMI_BOLD, color=theme_colors.get("text_primary")),
                ft.Container(height=Spacing.MD),
                sender_row,
                ft.Container(height=Spacing.MD),
                ft.Text(t("contacts.category", prefs), size=Typography.TEXT_SM,
                        color=theme_colors.get("text_tertiary"), weight=Typography.WEIGHT_MEDIUM),
                ft.Container(height=Spacing.XS),
                _cat_row,
                ft.Container(height=Spacing.MD),
                _subject,
                _body,
                _status,
                ft.Container(height=Spacing.SM),
                ft.ElevatedButton(
                    content=ft.Row([
                        ft.Icon(ft.Icons.SEND_OUTLINED, size=16, color=ft.Colors.WHITE),
                        ft.Text(
                            t("contacts.send_btn", prefs),
                            size=Typography.TEXT_BASE,
                            color=ft.Colors.WHITE,
                            weight=Typography.WEIGHT_SEMI_BOLD,
                        ),
                    ], spacing=Spacing.SM),
                    bgcolor=accent,
                    on_click=_send,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=BorderRadius.SM),
                        padding=ft.padding.symmetric(horizontal=Spacing.LG, vertical=Spacing.MD),
                        elevation=3,
                        shadow_color=ft.Colors.with_opacity(0.3, accent),
                    ),
                ),
            ],
            spacing=Spacing.SM,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        )

    # ── Inbox tab ─────────────────────────────────────────────────────────────
    def _inbox_view() -> ft.Column:
        msgs = db.get_messages(user_id, limit=30)

        cat_colors = {k: c for k, _, c, _ in CATEGORIES}
        cat_icons  = {k: i for k, i, _, _ in CATEGORIES}

        if not msgs:
            return ft.Column(
                [
                    create_card(
                        content=ft.Column([
                            ft.Icon(ft.Icons.INBOX_OUTLINED, size=48,
                                    color=theme_colors.get("text_tertiary")),
                            ft.Text(t("contacts.inbox_empty", prefs), size=Typography.TEXT_BASE,
                                    color=theme_colors.get("text_tertiary"),
                                    text_align=ft.TextAlign.CENTER),
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                           alignment=ft.MainAxisAlignment.CENTER,
                           spacing=Spacing.MD),
                        padding=Spacing.XL,
                        hover_effect=False,
                        prefs=prefs,
                    ),
                ],
                expand=True,
            )

        rows = []
        for m in msgs:
            cat   = m.get("category", "general")
            color = cat_colors.get(cat, "#6C63FF")
            icon  = cat_icons.get(cat,  ft.Icons.CHAT_BUBBLE_OUTLINE)
            sent  = m.get("sent_at", "")[:16].replace("T", "  ")
            rows.append(
                create_card(
                    content=ft.Column([
                        ft.Row([
                            ft.Container(
                                ft.Icon(icon, size=12, color=color),
                                bgcolor=ft.Colors.with_opacity(0.12, color),
                                border_radius=BorderRadius.SM, padding=Spacing.XS,
                            ),
                            ft.Text(m["subject"], size=Typography.TEXT_BASE,
                                    weight=Typography.WEIGHT_SEMI_BOLD,
                                    color=theme_colors.get("text_primary"), expand=True),
                            ft.Text(sent, size=Typography.TEXT_XS,
                                    color=theme_colors.get("text_tertiary")),
                        ], spacing=Spacing.SM, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        ft.Text(m["body"], size=Typography.TEXT_SM,
                                color=theme_colors.get("text_tertiary"),
                                max_lines=2),
                    ], spacing=Spacing.XS, tight=True),
                    padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
                    hover_effect=False,
                    prefs=prefs,
                )
            )

        return ft.Column(
            [
                ft.Text(t("contacts.inbox_title", prefs), size=Typography.TEXT_XL,
                        weight=Typography.WEIGHT_SEMI_BOLD, color=theme_colors.get("text_primary")),
                ft.Container(height=Spacing.MD),
                ft.Column(rows, spacing=Spacing.SM, scroll=ft.ScrollMode.AUTO, expand=True)
            ],
            spacing=Spacing.SM,
            expand=True,
        )

    # ── Tab switcher ──────────────────────────────────────────────────────────
    content_area = ft.Column(expand=True)

    def _show_compose():
        tab_state[0] = "compose"
        content_area.controls.clear()
        content_area.controls.append(_compose_view())
        _rebuild_tab_btns()
        try:
            content_area.update()
        except Exception:
            pass

    def _show_inbox():
        tab_state[0] = "inbox"
        content_area.controls.clear()
        content_area.controls.append(_inbox_view())
        _rebuild_tab_btns()
        try:
            content_area.update()
        except Exception:
            pass

    tab_bar = ft.Row(spacing=8)

    def _rebuild_tab_btns():
        tab_bar.controls.clear()
        for key, label, handler in [
            ("compose", t("contacts.tab_compose", prefs), _show_compose),
            ("inbox",   t("contacts.tab_inbox",   prefs), _show_inbox),
        ]:
            is_active = tab_state[0] == key
            tab_bar.controls.append(
                ft.Container(
                    ft.Text(label, size=Typography.TEXT_BASE,
                            color=theme_colors.get("text_primary") if is_active
                            else theme_colors.get("text_tertiary"),
                            weight=Typography.WEIGHT_SEMI_BOLD if is_active else Typography.WEIGHT_NORMAL),
                    on_click=lambda e, h=handler: h(),
                    border_radius=BorderRadius.SM,
                    padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
                    bgcolor=ft.Colors.with_opacity(0.1, accent) if is_active
                            else theme_colors.get("background_tertiary"),
                    border=ft.border.all(1, ft.Colors.with_opacity(0.15, accent) if is_active
                                         else theme_colors.get("border_subtle")),
                    ink=True,
                )
            )
        try:
            tab_bar.update()
        except Exception:
            pass

    _rebuild_tab_btns()
    _show_compose()

    return ft.Column(
        [
            ft.Text(t("contacts.title", prefs), size=Typography.TEXT_3XL,
                    weight=Typography.WEIGHT_EXTRA_BOLD, color=theme_colors.get("text_primary")),
            ft.Text(t("contacts.subtitle", prefs), size=Typography.TEXT_BASE,
                    color=theme_colors.get("text_tertiary")),
            ft.Container(height=Spacing.LG),
            tab_bar,
            ft.Container(height=Spacing.MD),
            content_area,
        ],
        spacing=Spacing.SM,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )