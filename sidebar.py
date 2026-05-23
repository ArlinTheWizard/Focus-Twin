"""
sidebar.py — Left navigation sidebar with user chip and logout.
Modern design with enhanced interactions and visual hierarchy.
"""

import datetime
import flet as ft
from config import NAV_ITEMS
from i18n import t
from ui_system import (
    Colors, Spacing, Typography, BorderRadius, 
    Animations, create_card, get_accent_color
)
from theme import get_theme_for_prefs


def build_sidebar(
    prefs:           dict,
    current_page:    list,
    clock_text:      ft.Text,
    on_nav:          callable,
    on_settings_nav: callable,
    user:            dict | None = None,
    on_logout:       callable    = None,
) -> ft.Container:

    compact  = prefs.get("compact_sidebar", False)
    show_lbl = prefs.get("show_labels", True)
    accent   = get_accent_color(prefs)
    width    = 64 if compact or not show_lbl else 220
    
    # Filter nav items based on user role
    user_role = user.get("role", "student") if user else "student"
    filtered_nav_items = [
        (k, ic, lbl) for k, ic, lbl in NAV_ITEMS 
        if not (k == "uploads" and user_role == "student")
    ]

    # ── Logo ──────────────────────────────────────────────────────────────────
    logo = create_card(
        content=ft.Row(
            [
                ft.Container(
                    ft.Image(src="logo.jpg", width=32, height=32),
                    bgcolor=accent,
                    border_radius=BorderRadius.SM,
                    width=32, height=32, alignment=ft.Alignment.CENTER,
                    shadow=ft.BoxShadow(
                        spread_radius=0,
                        blur_radius=4,
                        color=f"{accent}40",
                        offset=ft.Offset(0, 1),
                    ),
                ),
                *([] if compact or not show_lbl else [
                    ft.Text("FocusTwin", size=Typography.TEXT_BASE, weight=Typography.WEIGHT_BOLD,
                            color=Colors.get(prefs, "text_primary")),
                ]),
            ],
            spacing=Spacing.SM,
            alignment=ft.MainAxisAlignment.CENTER if compact or not show_lbl
                       else ft.MainAxisAlignment.START,
        ),
        padding=ft.padding.only(left=Spacing.MD, right=Spacing.MD, top=Spacing.LG, bottom=Spacing.MD),
        hover_effect=False,
        prefs=prefs,
    )

    # ── Nav button factory ────────────────────────────────────────────────────
    def _nav_btn(key: str, icon_name: str) -> ft.Container:
        is_active = current_page[0] == key
        icon_attr = getattr(ft.Icons, icon_name, ft.Icons.CIRCLE_OUTLINED)
        label     = t(f"nav.{key}", prefs)

        # Modern button styling
        if is_active:
            icon_color = accent
            text_color = Colors.get(prefs, "text_primary")
            text_weight = Typography.WEIGHT_SEMI_BOLD
            icon_bg = ft.Colors.with_opacity(0.15, accent)
            button_bg = ft.Colors.with_opacity(0.08, accent)
        else:
            icon_color = Colors.get(prefs, "text_tertiary")
            text_color = Colors.get(prefs, "text_tertiary")
            text_weight = Typography.WEIGHT_NORMAL
            icon_bg = ft.Colors.TRANSPARENT
            button_bg = ft.Colors.TRANSPARENT

        return ft.Container(
            content=ft.Row(
                [
                    ft.Container(
                        ft.Icon(icon_attr, size=18, color=icon_color),
                        bgcolor=icon_bg,
                        border_radius=BorderRadius.SM,
                        padding=ft.padding.all(8),
                        animate=Animations.FAST,
                    ),
                    *([] if compact or not show_lbl else [
                        ft.Text(label, size=Typography.TEXT_SM,
                                color=text_color,
                                weight=text_weight),
                    ]),
                ],
                spacing=Spacing.SM,
                alignment=ft.MainAxisAlignment.START if not compact and show_lbl
                          else ft.MainAxisAlignment.CENTER,
            ),
            on_click=lambda e, k=key: on_nav(k),
            border_radius=BorderRadius.MD,
            padding=ft.padding.symmetric(horizontal=Spacing.SM, vertical=Spacing.XS),
            bgcolor=button_bg,
            animate=Animations.FAST,
            margin=ft.margin.symmetric(horizontal=Spacing.SM, vertical=Spacing.XS),
        )

    nav_buttons = [_nav_btn(k, ic) for k, ic, _ in filtered_nav_items]

    # ── Settings button ───────────────────────────────────────────────────────
    is_settings = current_page[0] == "settings"
    
    # Apply same styling as navigation buttons
    if is_settings:
        icon_color = accent
        text_color = Colors.get(prefs, "text_primary")
        text_weight = Typography.WEIGHT_SEMI_BOLD
        icon_bg = ft.Colors.with_opacity(0.15, accent)
        button_bg = ft.Colors.with_opacity(0.08, accent)
    else:
        icon_color = Colors.get(prefs, "text_tertiary")
        text_color = Colors.get(prefs, "text_tertiary")
        text_weight = Typography.WEIGHT_NORMAL
        icon_bg = ft.Colors.TRANSPARENT
        button_bg = ft.Colors.TRANSPARENT
    
    settings_btn = ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    ft.Icon(ft.Icons.SETTINGS_OUTLINED, size=18, color=icon_color),
                    bgcolor=icon_bg,
                    border_radius=BorderRadius.SM,
                    padding=ft.padding.all(8),
                    animate=Animations.FAST,
                ),
                *([] if compact or not show_lbl else [
                    ft.Text(t("nav.settings", prefs), size=Typography.TEXT_SM,
                            color=text_color,
                            weight=text_weight),
                ]),
            ],
            spacing=Spacing.SM,
            alignment=ft.MainAxisAlignment.START if not compact and show_lbl
                      else ft.MainAxisAlignment.CENTER,
        ),
        on_click=lambda e: on_settings_nav(),
        border_radius=BorderRadius.MD,
        padding=ft.padding.symmetric(horizontal=Spacing.SM, vertical=Spacing.XS),
        bgcolor=button_bg,
        animate=Animations.FAST,
        margin=ft.margin.symmetric(horizontal=Spacing.SM, vertical=Spacing.XS),
    )

    # ── User chip (bottom) ────────────────────────────────────────────────────
    if user:
        avatar_letter = (user.get("display_name") or user.get("username") or "?")[0].upper()
        avatar_color  = user.get("avatar_color", accent)
        display       = user.get("display_name") or user.get("username", "")

        if compact or not show_lbl:
            user_chip = create_card(
                content=ft.Container(
                    ft.Text(avatar_letter, size=Typography.TEXT_SM, weight=Typography.WEIGHT_BOLD,
                            color=Colors.get(prefs, "text_primary")),
                    bgcolor=avatar_color,
                    border_radius=BorderRadius.LG,
                    width=28, height=28, alignment=ft.Alignment.CENTER,
                    tooltip=display,
                    shadow=ft.BoxShadow(
                        spread_radius=0,
                        blur_radius=4,
                        color=f"{avatar_color}40",
                        offset=ft.Offset(0, 1),
                    ),
                ),
                padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
                hover_effect=False,
                prefs=prefs,
            )
        else:
            user_chip = create_card(
                content=ft.Row(
                    [
                        ft.Container(
                            ft.Text(avatar_letter, size=Typography.TEXT_SM, weight=Typography.WEIGHT_BOLD,
                                    color=Colors.get(prefs, "text_primary")),
                            bgcolor=avatar_color,
                            border_radius=BorderRadius.LG,
                            width=32, height=32, alignment=ft.Alignment.CENTER,
                            shadow=ft.BoxShadow(
                                spread_radius=0,
                                blur_radius=4,
                                color=f"{avatar_color}40",
                                offset=ft.Offset(0, 1),
                            ),
                        ),
                        ft.Column(
                            [
                                ft.Text(display, size=Typography.TEXT_SM,
                                        weight=Typography.WEIGHT_SEMI_BOLD,
                                        color=Colors.get(prefs, "text_primary"),
                                        max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                ft.Text(t("sidebar.logout", prefs),
                                        size=Typography.TEXT_XS,
                                        color=Colors.get(prefs, "text_tertiary")),
                            ],
                            spacing=0, tight=True, expand=True,
                        ),
                    ],
                    spacing=Spacing.SM,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
                hover_effect=True,
                prefs=prefs,
            )
            if on_logout:
                user_chip.on_click = lambda e: on_logout()
                user_chip.tooltip = t("sidebar.logout", prefs)
    else:
        guest_label = t("sidebar.guest", prefs)
        user_chip = create_card(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.PERSON_OUTLINE, size=16,
                            color=Colors.get(prefs, "text_tertiary")),
                    *([] if compact or not show_lbl else [
                        ft.Text(guest_label, size=Typography.TEXT_SM,
                                color=Colors.get(prefs, "text_tertiary")),
                    ]),
                ],
                spacing=Spacing.SM,
                alignment=ft.MainAxisAlignment.CENTER if compact or not show_lbl
                          else ft.MainAxisAlignment.START,
            ),
            padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
            hover_effect=False,
            prefs=prefs,
        )

    # ── Clock ─────────────────────────────────────────────────────────────────
    clock_row = ft.Container(
        clock_text,
        padding=ft.padding.only(left=Spacing.LG, bottom=Spacing.MD, top=Spacing.XS),
        visible=not compact and show_lbl,
    )

    return ft.Container(
        width=width,
        bgcolor=Colors.get(prefs, "background_secondary"),
        border=ft.border.only(
            right=ft.BorderSide(1, Colors.get(prefs, "border_subtle"))
        ),
        content=ft.Column(
            [
                logo,
                ft.Column(nav_buttons, spacing=Spacing.XS, tight=True),
                ft.Container(expand=True),
                ft.Container(
                    ft.Divider(height=1, color=Colors.get(prefs, "border_subtle")),
                    padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
                ),
                settings_btn,
                ft.Container(height=Spacing.SM),
                user_chip,
                ft.Container(height=Spacing.SM),
                clock_row,
            ],
            spacing=0, expand=True,
        ),
        animate_size=Animations.NORMAL,
    )