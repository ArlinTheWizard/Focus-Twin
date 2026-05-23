"""
pages/login.py — Login / Register screen for FocusTwin.

Rebuilds the inner form on mode-switch so Flet layout updates correctly.
"""

import flet as ft
import db
import auth as auth_mod
from i18n import t
from theme import get_theme_for_prefs, is_light_theme


def build_login(prefs: dict, on_success: callable) -> ft.Container:
    fs     = prefs["font_size"]
    accent = prefs["accent"]
    theme_colors = get_theme_for_prefs(prefs)
    is_light = is_light_theme(prefs)

    mode       = ["login"]
    form_col   = ft.Column(spacing=10, tight=True,
                           horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    error_text = ft.Text("", size=fs - 2, color=theme_colors.get("accent_error", "#FF5757"),
                         text_align=ft.TextAlign.CENTER, visible=False)

    # ── Field factory ─────────────────────────────────────────────────────────
    def _field(label: str, password: bool = False, hint: str = "") -> ft.TextField:
        text_color = theme_colors.get("text_primary", "#FFFFFF")
        border_color = theme_colors.get("border_subtle", "rgba(255, 255, 255, 0.08)")
        bg_color = theme_colors.get("background_tertiary", "#1A1A1F")
        
        return ft.TextField(
            label=label,
            hint_text=hint,
            password=password,
            can_reveal_password=password,
            border_radius=10,
            bgcolor=bg_color,
            border_color=border_color,
            focused_border_color=accent,
            color=text_color,
            label_style=ft.TextStyle(color=theme_colors.get("text_tertiary", "#7A7A8E")),
            hint_style=ft.TextStyle(color=theme_colors.get("text_tertiary", "#7A7A8E")),
            text_size=fs,
            cursor_color=text_color,
        )

    def _show_error(msg: str):
        error_text.value   = msg
        error_text.visible = bool(msg)
        try:
            error_text.update()
        except Exception:
            pass

    # ── Submit logic ──────────────────────────────────────────────────────────
    # These refs are replaced each time _build_form() is called
    _fields: dict = {}

    def _submit(e):
        user = (_fields.get("username") or ft.TextField()).value.strip()
        pw   = (_fields.get("password") or ft.TextField()).value.strip()

        if not user or not pw:
            _show_error(t("auth.err_empty", prefs)); return

        if mode[0] == "register":
            email = (_fields.get("email") or ft.TextField()).value.strip()
            disp  = (_fields.get("display") or ft.TextField()).value.strip()
            if not email:
                _show_error(t("auth.err_email", prefs)); return
            if len(pw) < 6:
                _show_error(t("auth.err_pw_short", prefs)); return
            res = db.register_user(user, email, pw, disp)
            if not res["ok"]:
                key = {"username_taken": "auth.err_username_taken",
                       "email_taken":    "auth.err_email_taken"}.get(res["error"], "auth.err_generic")
                _show_error(t(key, prefs)); return
            res = db.login_user(user, pw)
        else:
            res = db.login_user(user, pw)

        if not res["ok"]:
            key = {"not_found":      "auth.err_not_found",
                   "wrong_password": "auth.err_wrong_pw"}.get(res["error"], "auth.err_generic")
            _show_error(t(key, prefs)); return

        auth_mod.save_session(res["token"])
        on_success(res["user"], res["token"])

    # ── Form builder (called on every mode switch) ────────────────────────────
    def _build_form():
        _fields.clear()
        _show_error("")

        is_reg = mode[0] == "register"

        _fields["username"] = _field(t("auth.username", prefs))
        _fields["password"] = _field(t("auth.password", prefs), password=True)

        if is_reg:
            _fields["display"] = _field(t("auth.display_name", prefs))
            _fields["email"]   = _field(t("auth.email", prefs))

        title    = t("auth.register_title"    if is_reg else "auth.login_title",    prefs)
        subtitle = t("auth.register_subtitle" if is_reg else "auth.login_subtitle", prefs)
        btn_lbl  = t("auth.register_btn"      if is_reg else "auth.login_btn",      prefs)
        sw_lbl   = t("auth.have_account"      if is_reg else "auth.no_account",     prefs)
        sw_btn   = t("auth.login_link"        if is_reg else "auth.register_link",  prefs)

        sw_text = ft.GestureDetector(
            content=ft.Text(sw_btn, size=fs - 2, color=accent,
                           weight=ft.FontWeight.W_600),
            on_tap=_toggle
        )

        field_list = []
        if is_reg:
            field_list.append(_fields["display"])
        field_list.append(_fields["username"])
        if is_reg:
            field_list.append(_fields["email"])
        field_list.append(_fields["password"])

        form_col.controls = [
            ft.Text(title,    size=fs + 10, weight=ft.FontWeight.W_800, color=theme_colors.get("text_primary", "#FFFFFF")),
            ft.Text(subtitle, size=fs - 1,  color=theme_colors.get("text_secondary", "#C1C1D8")),
            ft.Divider(height=18, color=ft.Colors.TRANSPARENT),
            *field_list,
            ft.Divider(height=2,  color=ft.Colors.TRANSPARENT),
            error_text,
            ft.Divider(height=6,  color=ft.Colors.TRANSPARENT),
            ft.Container(
                content=ft.Text(btn_lbl, size=fs, color=ft.Colors.WHITE,
                                weight=ft.FontWeight.W_600, text_align=ft.TextAlign.CENTER),
                bgcolor=accent,
                border_radius=10,
                padding=ft.padding.symmetric(horizontal=0, vertical=14),
                alignment=ft.Alignment.CENTER,
                on_click=_submit,
                ink=True,
            ),
            ft.Divider(height=14, color=ft.Colors.TRANSPARENT),
            ft.Row(
                [
                    ft.Text(sw_lbl, size=fs - 2,
                            color=theme_colors.get("text_tertiary", "#7A7A8E")),
                    sw_text,
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=6,
            ),
        ]
        try:
            form_col.update()
        except Exception:
            pass

    def _toggle(e):
        mode[0] = "register" if mode[0] == "login" else "login"
        _build_form()

    _build_form()

    # ── Static logo ───────────────────────────────────────────────────────────
    logo = ft.Row(
        [
            ft.Container(
                ft.Image(src="logo.jpg", width=44, height=44),
                bgcolor=accent, border_radius=12,
                width=44, height=44, alignment=ft.Alignment.CENTER,
            ),
            ft.Column(
                [
                    ft.Text("FocusTwin", size=fs + 2, weight=ft.FontWeight.W_800,
                            color=theme_colors.get("text_primary", "#FFFFFF")),
                    ft.Text("Productivity redefined.", size=fs - 3,
                            color=theme_colors.get("text_tertiary", "#7A7A8E")),
                ],
                spacing=0, tight=True,
            ),
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    card = ft.Container(
        content=ft.Column(
            [
                logo,
                ft.Divider(height=28, color=ft.Colors.TRANSPARENT),
                form_col,
            ],
            spacing=0,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        width=400,
        bgcolor=theme_colors.get("background_card", "#1A1A1E"),
        border_radius=22,
        padding=ft.padding.symmetric(horizontal=38, vertical=36),
        border=ft.border.all(1, theme_colors.get("border_subtle", "rgba(255, 255, 255, 0.08)")),
    )

    # ── Decorative background blobs ───────────────────────────────────────────
    blob1 = ft.Container(
        bgcolor=ft.Colors.with_opacity(0.06, accent),
        border_radius=999,
        width=340, height=340,
        left=-80, top=-60,
    )
    blob2 = ft.Container(
        bgcolor=ft.Colors.with_opacity(0.04, "#43C6AC"),
        border_radius=999,
        width=260, height=260,
        right=-60, bottom=-40,
    )

    return ft.Container(
        content=ft.Stack(
            [
                blob1,
                blob2,
                ft.Container(
                    content=ft.Column(
                        [card],
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        expand=True,
                    ),
                    expand=True,
                    alignment=ft.Alignment.CENTER,
                ),
            ],
            expand=True,
            alignment=ft.Alignment.CENTER,
        ),
        expand=True,
        bgcolor=theme_colors.get("background_primary", "#0D0D0F"),
    )