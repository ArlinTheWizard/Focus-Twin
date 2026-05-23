"""
pages/settings.py — Settings / customisation screen with refined design.
"""

import flet as ft
from config import ACCENT_OPTIONS, save_prefs
from i18n import t
from ui_system import (
    Colors, Spacing, Typography, BorderRadius, Shadows,
    Animations, create_card, create_button, create_section_header,
    get_accent_color, get_font_size
)
from theme import is_light_theme


def build_settings(prefs: dict, on_change, user: dict = None) -> ft.Column:
    accent = get_accent_color(prefs)
    fs = get_font_size(prefs)

    # ── Helpers ──────────────────────────────────────────────────────────────

    def section(title: str, controls: list) -> ft.Column:
        return ft.Column(
            [
                create_section_header(title, "", accent, prefs),
                ft.Container(height=Spacing.SM),
                ft.Column(controls, spacing=Spacing.XS, tight=True),
            ],
            spacing=Spacing.SM,
        )

    def row_toggle(label: str, subtitle: str, key: str) -> ft.Container:
        def on_toggle(e):
            prefs[key] = e.control.value
            save_prefs(prefs)
            on_change()

        return create_card(
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(label,    size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM),
                            ft.Text(subtitle, size=Typography.TEXT_XS, color=Colors.get(prefs, "text_tertiary")),
                        ],
                        expand=True,
                        spacing=Spacing.XS,
                        tight=True,
                    ),
                    ft.Switch(value=prefs.get(key, False), active_color=accent, on_change=on_toggle),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
            hover_effect=False,
            prefs=prefs,
        )

    # ── Accent colour picker ─────────────────────────────────────────────────

    def _set_accent(color: str):
        prefs["accent"] = color
        save_prefs(prefs)
        on_change()

    accent_dots = []
    for opt in ACCENT_OPTIONS:
        is_selected = opt["color"] == accent
        accent_dots.append(
            ft.Container(
                ft.Container(
                    bgcolor=opt["color"],
                    width=24,
                    height=24,
                    border_radius=BorderRadius.LG,
                    border=ft.border.all(3, Colors.get(prefs, "text_primary")) if is_selected else None,
                    tooltip=opt["name"],
                ),
                on_click=lambda e, c=opt["color"]: _set_accent(c),
                border_radius=BorderRadius.LG,
                padding=Spacing.XS,
            )
        )

    accent_row = create_card(
        content=ft.Row(
            [
                ft.Text(t("settings.accent", prefs), size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM, expand=True),
                ft.Row(accent_dots, spacing=Spacing.XS),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    # ── Theme selector ────────────────────────────────────────────────────────

    def _set_theme(theme_mode: str):
        prefs["theme"] = theme_mode
        save_prefs(prefs)
        on_change()

    theme_options = [
        ft.Radio(
            value="light",
            label=t("settings.theme_light", prefs) if t("settings.theme_light", prefs) != "settings.theme_light" else "Light",
            fill_color=accent,
            label_style=ft.TextStyle(size=Typography.TEXT_XS, color=Colors.get(prefs, "text_primary")),
        ),
        ft.Radio(
            value="dark",
            label=t("settings.theme_dark", prefs) if t("settings.theme_dark", prefs) != "settings.theme_dark" else "Dark",
            fill_color=accent,
            label_style=ft.TextStyle(size=Typography.TEXT_XS, color=Colors.get(prefs, "text_primary")),
        ),
        ft.Radio(
            value="system",
            label=t("settings.theme_system", prefs) if t("settings.theme_system", prefs) != "settings.theme_system" else "System",
            fill_color=accent,
            label_style=ft.TextStyle(size=Typography.TEXT_XS, color=Colors.get(prefs, "text_primary")),
        ),
    ]

    theme_row = create_card(
        content=ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(t("settings.theme", prefs) if t("settings.theme", prefs) != "settings.theme" else "Theme", size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM),
                        ft.Text(t("settings.theme_sub", prefs) if t("settings.theme_sub", prefs) != "settings.theme_sub" else "Choose your preferred theme", size=Typography.TEXT_XS, color=Colors.get(prefs, "text_tertiary")),
                    ],
                    expand=True, spacing=Spacing.XS, tight=True,
                ),
                ft.RadioGroup(
                    value=prefs.get("theme", "light"),
                    on_change=lambda e: _set_theme(e.control.value),
                    content=ft.Column(theme_options, spacing=Spacing.XS, tight=True),
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    # ── Font size slider ─────────────────────────────────────────────────────

    fs_label = ft.Text(
        f"{fs}px",
        size=Typography.TEXT_SM,
        color=Colors.get(prefs, "text_tertiary"),
        weight=Typography.WEIGHT_MEDIUM,
    )

    def on_font_slide(e):
        prefs["font_size"] = int(e.control.value)
        fs_label.value = f"{prefs['font_size']}px"
        fs_label.update()
        save_prefs(prefs)

    def on_font_slide_end(e):
        on_change()

    font_slider = create_card(
        content=ft.Row(
            [
                ft.Text(t("settings.font_size", prefs), size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM, expand=True),
                ft.Row(
                    [
                        ft.Slider(
                            min=11,
                            max=20,
                            value=fs,
                            divisions=9,
                            active_color=accent,
                            width=160,
                            on_change=on_font_slide,
                            on_change_end=on_font_slide_end,
                        ),
                        fs_label,
                    ],
                    spacing=Spacing.SM,
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    # ── Startup page dropdown ────────────────────────────────────────────────

    def on_startup(e):
        # Ensure value exists
        if e.control.value:
            prefs["startup_page"] = e.control.value
            save_prefs(prefs)
            print(f"Startup page updated to: {e.control.value}")

    # Define options separately for cleaner code
    page_options = [
        ft.dropdown.Option("dashboard", t("nav.dashboard", prefs)),
        ft.dropdown.Option("focus", t("nav.focus", prefs)),
        ft.dropdown.Option("learn", t("nav.learn", prefs)),
        ft.dropdown.Option("contacts", t("nav.contacts", prefs)),
    ]

    startup_row = create_card(
        content=ft.Row(
            [
                ft.Text(
                    t("settings.startup", prefs),
                    size=Typography.TEXT_BASE,
                    color=Colors.get(prefs, "text_primary"),
                    weight=Typography.WEIGHT_MEDIUM,
                    expand=True
                ),
                ft.Dropdown(
                    # Get current pref, default to 'dashboard' if none
                    value=prefs.get("startup_page", "dashboard"),
                    width=160,
                    options=page_options,
                    bgcolor=Colors.get(prefs, "background_tertiary"),
                    border_color=Colors.get(prefs, "border_subtle"),
                    focused_border_color=accent,
                    color=Colors.get(prefs, "text_primary"),
                    text_size=Typography.TEXT_XS,
                    on_select=on_startup,
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    # ── Clock format radio ───────────────────────────────────────────────────

    def on_clock(e):
        prefs["clock_format"] = e.control.value
        save_prefs(prefs)

    clock_row = create_card(
        content=ft.Row(
            [
                ft.Text(t("settings.clock", prefs), size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM, expand=True),
                ft.RadioGroup(
                    value=prefs.get("clock_format", "24h"),
                    on_change=on_clock,
                    content=ft.Row(
                        [
                            ft.Radio(
                                value="12h",
                                label=t("settings.clock_12h", prefs),
                                fill_color=accent,
                                label_style=ft.TextStyle(size=Typography.TEXT_XS, color=Colors.get(prefs, "text_primary")),
                            ),
                            ft.Radio(
                                value="24h",
                                label=t("settings.clock_24h", prefs),
                                fill_color=accent,
                                label_style=ft.TextStyle(size=Typography.TEXT_XS, color=Colors.get(prefs, "text_primary")),
                            ),
                        ],
                        spacing=Spacing.SM,
                    ),
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    # ── Language picker ───────────────────────────────────────────────────────

    def on_language(e):
        prefs["language"] = e.control.value
        save_prefs(prefs)
        on_change()

    language_row = create_card(
        content=ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(t("settings.language", prefs), size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM),
                        ft.Text(t("settings.language_sub", prefs), size=Typography.TEXT_XS,
                                color=Colors.get(prefs, "text_tertiary")),
                    ],
                    expand=True, spacing=Spacing.XS, tight=True,
                ),
                ft.RadioGroup(
                    value=prefs.get("language", "en"),
                    on_change=on_language,
                    content=ft.Row(
                        [
                            ft.Radio(
                                value="en", label=t("settings.lang_en", prefs), fill_color=accent,
                                label_style=ft.TextStyle(size=Typography.TEXT_XS, color=Colors.get(prefs, "text_primary")),
                            ),
                            ft.Radio(
                                value="ro", label=t("settings.lang_ro", prefs), fill_color=accent,
                                label_style=ft.TextStyle(size=Typography.TEXT_XS, color=Colors.get(prefs, "text_primary")),
                            ),
                        ],
                        spacing=Spacing.SM,
                    ),
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    # ── Tracker settings ──────────────────────────────────────────────────────

    idle_label = ft.Text(
        f"{prefs.get('idle_threshold', 120)}s",
        size=Typography.TEXT_SM,
        color=Colors.get(prefs, "text_tertiary"),
        weight=Typography.WEIGHT_MEDIUM,
    )

    def on_idle_slide(e):
        prefs["idle_threshold"] = int(e.control.value)
        idle_label.value = f"{prefs['idle_threshold']}s"
        idle_label.update()
        save_prefs(prefs)

    def on_idle_slide_end(e):
        on_change()

    idle_row = create_card(
        content=ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(t("settings.idle_threshold", prefs), size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM),
                        ft.Text(t("settings.idle_sub", prefs),
                                size=Typography.TEXT_XS, color=Colors.get(prefs, "text_tertiary")),
                    ],
                    expand=True, spacing=Spacing.XS, tight=True,
                ),
                ft.Row(
                    [
                        ft.Slider(
                            min=30, max=300,
                            value=prefs.get("idle_threshold", 120),
                            divisions=9,
                            active_color=accent,
                            width=160,
                            on_change=on_idle_slide,
                            on_change_end=on_idle_slide_end,
                        ),
                        idle_label,
                    ],
                    spacing=Spacing.SM,
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    win_label = ft.Text(
        f"{prefs.get('focus_window', 10)} min",
        size=Typography.TEXT_SM,
        color=Colors.get(prefs, "text_tertiary"),
        weight=Typography.WEIGHT_MEDIUM,
    )

    def on_win_slide(e):
        prefs["focus_window"] = int(e.control.value)
        win_label.value = f"{prefs['focus_window']} min"
        win_label.update()
        save_prefs(prefs)

    def on_win_slide_end(e):
        on_change()

    window_row = create_card(
        content=ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(t("settings.focus_window", prefs), size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM),
                        ft.Text(t("settings.focus_window_sub", prefs),
                                size=Typography.TEXT_XS, color=Colors.get(prefs, "text_tertiary")),
                    ],
                    expand=True, spacing=Spacing.XS, tight=True,
                ),
                ft.Row(
                    [
                        ft.Slider(
                            min=5, max=30,
                            value=prefs.get("focus_window", 10),
                            divisions=5,
                            active_color=accent,
                            width=160,
                            on_change=on_win_slide,
                            on_change_end=on_win_slide_end,
                        ),
                        win_label,
                    ],
                    spacing=Spacing.SM,
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    # ── Admin server ──────────────────────────────────────────────────────────
    import admin_server

    _admin_port_field = ft.TextField(
        value=str(prefs.get("admin_port", 5050)),
        width=90,
        text_align=ft.TextAlign.CENTER,
        bgcolor=Colors.get(prefs, "background_tertiary"),
        border_color=Colors.get(prefs, "border_subtle"),
        focused_border_color=accent,
        color=Colors.get(prefs, "text_primary"),
        text_size=Typography.TEXT_XS,
        border_radius=BorderRadius.SM,
        height=36,
        content_padding=ft.padding.symmetric(horizontal=Spacing.XS, vertical=Spacing.XS),
    )
    _admin_pass_field = ft.TextField(
        value=prefs.get("admin_pass", "focustwin"),
        password=True,
        can_reveal_password=True,
        expand=True,
        bgcolor=Colors.get(prefs, "background_tertiary"),
        border_color=Colors.get(prefs, "border_subtle"),
        focused_border_color=accent,
        color=Colors.get(prefs, "text_primary"),
        text_size=Typography.TEXT_XS,
        border_radius=BorderRadius.SM,
        height=36,
        content_padding=ft.padding.symmetric(horizontal=Spacing.XS, vertical=Spacing.XS),
    )
    _admin_url_text = ft.Text(
        admin_server.get_url() if admin_server.is_running() else t("settings.admin_stopped", prefs),
        size=Typography.TEXT_XS,
        color=Colors.get(prefs, "text_tertiary"),
    )
    _admin_btn_label = ft.Text(
        t("settings.admin_stop", prefs) if admin_server.is_running()
        else t("settings.admin_start", prefs),
        size=Typography.TEXT_XS, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_SEMI_BOLD,
    )
    _admin_dot = ft.Container(
        bgcolor=Colors.get(prefs, "accent_secondary") if admin_server.is_running() else Colors.get(prefs, "accent_error"),
        width=6, height=6, border_radius=BorderRadius.SM,
    )

    def _toggle_admin(e):
        if admin_server.is_running():
            admin_server.stop()
            _admin_dot.bgcolor      = Colors.get(prefs, "accent_error")
            _admin_btn_label.value  = t("settings.admin_start", prefs)
            _admin_url_text.value   = t("settings.admin_stopped", prefs)
        else:
            try:
                port = int(_admin_port_field.value or 5050)
            except ValueError:
                port = 5050
            pw = _admin_pass_field.value.strip() or "focustwin"
            prefs["admin_port"] = port
            prefs["admin_pass"] = pw
            save_prefs(prefs)
            admin_server.start(port=port, admin_pass=pw)
            _admin_dot.bgcolor     = Colors.get(prefs, "accent_secondary")
            _admin_btn_label.value = t("settings.admin_stop", prefs)
            _admin_url_text.value  = admin_server.get_url()
        try:
            _admin_dot.update()
            _admin_btn_label.update()
            _admin_url_text.update()
        except Exception:
            pass

    admin_header = create_card(
        content=ft.Row(
            [
                ft.Column(
                    [
                        ft.Row([_admin_dot,
                                ft.Text(t("settings.admin_title", prefs),
                                        size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM)], spacing=Spacing.SM),
                        _admin_url_text,
                    ],
                    expand=True, spacing=Spacing.XS, tight=True,
                ),
                ft.Container(
                    _admin_btn_label,
                    bgcolor=ft.Colors.with_opacity(0.1, accent),
                    border_radius=BorderRadius.SM,
                    padding=ft.padding.symmetric(horizontal=Spacing.SM, vertical=Spacing.XS),
                    border=ft.border.all(1, ft.Colors.with_opacity(0.2, accent)),
                    on_click=_toggle_admin,
                    ink=True,
                ),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    admin_port_row = create_card(
        content=ft.Row(
            [
                ft.Column([
                    ft.Text(t("settings.admin_port", prefs), size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM),
                    ft.Text(t("settings.admin_port_sub", prefs), size=Typography.TEXT_XS,
                            color=Colors.get(prefs, "text_tertiary")),
                ], expand=True, spacing=Spacing.XS, tight=True),
                _admin_port_field,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    admin_pass_row = create_card(
        content=ft.Row(
            [
                ft.Column([
                    ft.Text(t("settings.admin_pass", prefs), size=Typography.TEXT_BASE, color=Colors.get(prefs, "text_primary"), weight=Typography.WEIGHT_MEDIUM),
                    ft.Text(t("settings.admin_pass_sub", prefs), size=Typography.TEXT_XS,
                            color=Colors.get(prefs, "text_tertiary")),
                ], expand=True, spacing=Spacing.XS, tight=True),
                _admin_pass_field,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
        hover_effect=False,
        prefs=prefs,
    )

    # ── Assemble ─────────────────────────────────────────────────────────────

    controls = [
        ft.Text(t("settings.title", prefs), size=Typography.TEXT_3XL, weight=Typography.WEIGHT_EXTRA_BOLD, color=Colors.get(prefs, "text_primary")),
        ft.Text(
            t("settings.subtitle", prefs),
            size=Typography.TEXT_BASE,
            color=Colors.get(prefs, "text_tertiary"),
        ),
        ft.Container(height=Spacing.LG),
        section("Appearance", [theme_row, accent_row, font_slider]),
        ft.Container(height=Spacing.MD),
        section(
            "Sidebar",
            [
                row_toggle(t("settings.labels",  prefs), t("settings.labels_sub",  prefs), "show_labels"),
            ],
        ),
        ft.Container(height=Spacing.MD),
        section(t("settings.focus_tracking", prefs), [idle_row, window_row]),
        ft.Container(height=Spacing.MD),
        section(t("settings.general", prefs), [startup_row, language_row]),
    ]

    # Add admin section only for admin users
    if user and user.get("role") == "admin":
        controls.extend([
            ft.Container(height=Spacing.MD),
            section(t("settings.admin_server", prefs), [admin_header, admin_port_row, admin_pass_row]),
        ])

    return ft.Column(
        controls,
        spacing=Spacing.SM,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )