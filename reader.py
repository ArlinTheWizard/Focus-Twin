"""
pages/reader.py — In-app PDF reader for FocusTwin.

Flow:
  1. Check if PDF is cached; if not, show download screen.
  2. Render current page via PyMuPDF → base64 PNG → ft.Image.
  3. Track page changes → record_page() → XP toast.
  4. Return to book card via on_back callback.
"""

import base64
import os
import threading

import flet as ft
import fitz  # PyMuPDF

import progress as prog
from i18n import t
from pdf_loader import download_pdf, load_pdf_link


# ─────────────────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _page_to_b64(doc: fitz.Document, page_idx: int, width: int = 900) -> str:
    page = doc[page_idx]
    scale = width / page.rect.width
    mat   = fitz.Matrix(scale, scale)
    pix   = page.get_pixmap(matrix=mat, alpha=False)
    return base64.b64encode(pix.tobytes("png")).decode()


def _pct(page: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return min(1.0, (page + 1) / total)


# ─────────────────────────────────────────────────────────────────────────────
#  XP Toast
# ─────────────────────────────────────────────────────────────────────────────

def _xp_toast(page: ft.Page, msg: str, color: str = "#43C6AC"):
    """Show a short snackbar-style XP notification."""
    page.snack_bar = ft.SnackBar(
        content=ft.Text(msg, color=ft.Colors.WHITE),
        bgcolor=color,
        duration=2500,
    )
    page.snack_bar.open = True
    try:
        page.update()
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────────────────────
#  Download screen
# ─────────────────────────────────────────────────────────────────────────────

def _build_download_screen(
    book:        dict,
    prefs:       dict,
    area:        ft.Column,
    on_ready:    callable,  # called when PDF is ready on disk
    flet_page:   ft.Page,
):
    fs     = prefs["font_size"]
    accent = prefs["accent"]
    url    = load_pdf_link(book["id"])

    # Status refs
    _status_text = ft.Text("", size=fs - 1, color=ft.Colors.with_opacity(0.6, ft.Colors.WHITE))
    _prog_bar    = ft.ProgressBar(value=0, color=accent, bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE))
    _prog_row    = ft.Container(_prog_bar, visible=False)
    _btn_row     = ft.Row([])

    cache_path = prog.get_cache_path(book["id"])

    def _on_progress(pct: float, msg: str):
        _status_text.value = msg
        if pct >= 0:
            _prog_bar.value = pct / 100
        else:
            _prog_bar.value = None  # indeterminate
        _prog_row.visible = True
        try:
            _status_text.update()
            _prog_bar.update()
            _prog_row.update()
        except Exception:
            pass

    def _on_done(success: bool, error: str):
        if success:
            _status_text.value = t("reader.ready", prefs)
            try:
                _status_text.update()
            except Exception:
                pass
            on_ready()
        else:
            _status_text.value = f"{t('reader.error', prefs)}: {error}"
            _prog_row.visible  = False
            try:
                _status_text.update()
                _prog_row.update()
            except Exception:
                pass

    def _start_download(e):
        if not url:
            _status_text.value = t("reader.no_link", prefs)
            try:
                _status_text.update()
            except Exception:
                pass
            return
        _btn_row.controls.clear()
        try:
            _btn_row.update()
        except Exception:
            pass
        download_pdf(book["id"], url, cache_path, _on_progress, _on_done)

    # ── No link configured ────────────────────────────────────────────────────
    if not url:
        body = ft.Column(
            [
                ft.Icon(ft.Icons.LINK_OFF_OUTLINED, size=48,
                        color=ft.Colors.with_opacity(0.3, ft.Colors.WHITE)),
                ft.Text(t("reader.no_link", prefs), size=fs,
                        color=ft.Colors.with_opacity(0.6, ft.Colors.WHITE),
                        text_align=ft.TextAlign.CENTER),
                ft.Text(t("reader.add_link_hint", prefs), size=fs - 2,
                        color=ft.Colors.with_opacity(0.35, ft.Colors.WHITE),
                        text_align=ft.TextAlign.CENTER),
                ft.Container(
                    ft.Text("book_links.json", size=fs - 2,
                            color=accent, font_family="monospace"),
                    bgcolor=ft.Colors.with_opacity(0.08, accent),
                    border_radius=6,
                    padding=ft.padding.symmetric(horizontal=12, vertical=6),
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=14,
            expand=True,
        )
    else:
        _btn_row.controls.append(
            ft.Container(
                ft.Row([
                    ft.Icon(ft.Icons.DOWNLOAD_OUTLINED, size=18, color=ft.Colors.WHITE),
                    ft.Text(t("reader.download", prefs), size=fs - 1,
                            color=ft.Colors.WHITE, weight=ft.FontWeight.W_600),
                ], spacing=10),
                bgcolor=accent,
                border_radius=10,
                padding=ft.padding.symmetric(horizontal=24, vertical=14),
                on_click=_start_download,
                ink=True,
            )
        )
        body = ft.Column(
            [
                ft.Container(
                    ft.Icon(book["icon"], size=48, color=book["color"]),
                    bgcolor=ft.Colors.with_opacity(0.1, book["color"]),
                    border_radius=20,
                    padding=20,
                ),
                ft.Text(book["title"], size=fs + 6, weight=ft.FontWeight.W_700,
                        color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text(t("reader.download_prompt", prefs), size=fs - 1,
                        color=ft.Colors.with_opacity(0.5, ft.Colors.WHITE),
                        text_align=ft.TextAlign.CENTER),
                _btn_row,
                _prog_row,
                _status_text,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=16,
            expand=True,
        )

    area.controls.clear()
    area.controls.append(body)
    try:
        area.update()
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────────────────────
#  Reader screen
# ─────────────────────────────────────────────────────────────────────────────

def _build_reader_screen(
    book:       dict,
    prefs:      dict,
    area:       ft.Column,
    on_back:    callable,
    flet_page:  ft.Page,
):
    fs     = prefs["font_size"]
    accent = prefs["accent"]
    lang   = prefs.get("language", "en")

    cache_path = prog.get_cache_path(book["id"])
    doc        = fitz.open(cache_path)
    total      = len(doc)

    # Restore saved page
    saved      = prog.get_book_progress(book["id"])
    prog.set_total_pages(book["id"], total)
    cur_page   = [max(0, min(saved.get("page", 0), total - 1))]

    # ── Refs ─────────────────────────────────────────────────────────────────
    _page_img    = ft.Image(
        src=_page_to_b64(doc, cur_page[0]),
        fit=ft.BoxFit.CONTAIN,
        expand=True,
    )
    _page_label  = ft.Text(
        f"{cur_page[0] + 1} / {total}",
        size=fs - 1,
        color=ft.Colors.with_opacity(0.55, ft.Colors.WHITE),
    )
    _prog_bar    = ft.ProgressBar(
        value=_pct(cur_page[0], total),
        color=accent,
        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.WHITE),
    )
    _xp_label    = ft.Text(
        f"{saved.get('xp', 0)} XP",
        size=fs - 2,
        color=accent,
        weight=ft.FontWeight.W_600,
    )
    _pct_label   = ft.Text(
        f"{int(_pct(cur_page[0], total) * 100)}%",
        size=fs - 2,
        color=ft.Colors.with_opacity(0.4, ft.Colors.WHITE),
    )

    # ── Page navigation ───────────────────────────────────────────────────────
    def _go_to(idx: int):
        idx = max(0, min(idx, total - 1))
        cur_page[0] = idx

        # Render page in background thread to keep UI responsive
        def _render():
            b64 = _page_to_b64(doc, idx)
            _page_img.src = b64
            result = prog.record_page(book["id"], idx)
            _page_label.value = f"{idx + 1} / {total}"
            _prog_bar.value   = _pct(idx, total)
            _pct_label.value  = f"{int(_pct(idx, total) * 100)}%"
            _xp_label.value   = f"{result['new_total_xp']} XP"
            try:
                _page_img.update()
                _page_label.update()
                _prog_bar.update()
                _pct_label.update()
                _xp_label.update()
            except Exception:
                pass
            # Enhanced XP toast with achievements and level-ups
            if result["xp_gained"] > 0:
                msg = f"+{result['xp_gained']} XP"
                
                # Add achievement notifications
                if result.get("achievements"):
                    for achievement in result["achievements"]:
                        msg += f"  🏆 {achievement['name']}"
                
                # Add level up notification
                if result.get("level_up"):
                    new_level = result["new_level"]["level"]
                    title = result["new_level"]["title"]
                    msg += f"  ⬆️ LEVEL UP! Lv.{new_level} - {title}"
                
                # Add milestone bonus
                if result["milestone_pct"]:
                    pct = result["milestone_pct"]
                    bonus = result["milestone_bonus"]
                    label = f"{pct}%" if lang == "en" else f"{pct}%"
                    msg += f"  🏆 {label} {t('reader.milestone', prefs)} (+{bonus} XP)"
                
                # Add streak bonus
                if result.get("streak_bonus"):
                    msg += f"  🔥 Streak bonus! (+{prog.STREAK_BONUS} XP)"
                
                # Add completion bonus
                if result["completed"]:
                    msg = f"🎉 {t('reader.completed', prefs)}  {msg}"
                
                # Choose toast color based on significance
                toast_color = "#FFD700" if result.get("level_up") else (
                    "#9CCC65" if result["milestone_pct"] or result.get("achievements") else "#43C6AC"
                )
                
                _xp_toast(flet_page, msg, toast_color)

        threading.Thread(target=_render, daemon=True).start()

    def _prev(e): _go_to(cur_page[0] - 1)
    def _next(e): _go_to(cur_page[0] + 1)

    def _on_key(e: ft.KeyboardEvent):
        if e.key == "Arrow Right" or e.key == "Page Down":
            _go_to(cur_page[0] + 1)
        elif e.key == "Arrow Left" or e.key == "Page Up":
            _go_to(cur_page[0] - 1)

    flet_page.on_keyboard_event = _on_key

    # ── Jump-to-page input ────────────────────────────────────────────────────
    _jump_field = ft.TextField(
        value=str(cur_page[0] + 1),
        width=60,
        text_align=ft.TextAlign.CENTER,
        bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.WHITE),
        border_color=ft.Colors.with_opacity(0.12, ft.Colors.WHITE),
        focused_border_color=accent,
        color=ft.Colors.WHITE,
        text_size=fs - 2,
        content_padding=ft.padding.symmetric(horizontal=8, vertical=4),
    )

    def _on_jump(e):
        try:
            _go_to(int(_jump_field.value) - 1)
        except ValueError:
            pass

    _jump_field.on_submit = _on_jump

    # ── Nav bar ───────────────────────────────────────────────────────────────
    def _nav_btn(icon, handler, tooltip: str) -> ft.Container:
        return ft.Container(
            ft.Icon(icon, size=20, color=ft.Colors.with_opacity(0.75, ft.Colors.WHITE)),
            on_click=handler,
            ink=True,
            border_radius=8,
            padding=ft.padding.symmetric(horizontal=12, vertical=8),
            bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.WHITE),
            tooltip=tooltip,
        )

    def _on_back_click(e):
        doc.close()
        flet_page.on_keyboard_event = None
        on_back()

    top_bar = ft.Container(
        ft.Row(
            [
                ft.Container(
                    ft.Row([
                        ft.Icon(ft.Icons.ARROW_BACK_IOS_ROUNDED, size=14,
                                color=ft.Colors.with_opacity(0.5, ft.Colors.WHITE)),
                        ft.Text(t("reader.back", prefs), size=fs - 2,
                                color=ft.Colors.with_opacity(0.5, ft.Colors.WHITE)),
                    ], spacing=6),
                    on_click=_on_back_click,
                    ink=True,
                    border_radius=8,
                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                ),
                ft.Container(expand=True),
                ft.Text(book["title"], size=fs - 1,
                        weight=ft.FontWeight.W_600,
                        color=ft.Colors.with_opacity(0.6, ft.Colors.WHITE)),
                ft.Container(expand=True),
                ft.Row([
                    ft.Icon(ft.Icons.STAR_OUTLINED, size=14, color=accent),
                    _xp_label,
                ], spacing=4),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.WHITE),
        border_radius=12,
        padding=ft.padding.symmetric(horizontal=16, vertical=10),
        border=ft.border.only(
            bottom=ft.BorderSide(1, ft.Colors.with_opacity(0.06, ft.Colors.WHITE))
        ),
    )

    bottom_bar = ft.Container(
        ft.Row(
            [
                _nav_btn(ft.Icons.FIRST_PAGE_ROUNDED,    lambda e: _go_to(0),        t("reader.first", prefs)),
                _nav_btn(ft.Icons.CHEVRON_LEFT_ROUNDED,  _prev,                      t("reader.prev",  prefs)),
                ft.Container(expand=True),
                _jump_field,
                ft.Text(f"/ {total}", size=fs - 2,
                        color=ft.Colors.with_opacity(0.35, ft.Colors.WHITE)),
                _page_label,
                ft.Text("·", size=fs - 2, color=ft.Colors.with_opacity(0.25, ft.Colors.WHITE)),
                _pct_label,
                ft.Container(expand=True),
                _nav_btn(ft.Icons.CHEVRON_RIGHT_ROUNDED, _next,                      t("reader.next",  prefs)),
                _nav_btn(ft.Icons.LAST_PAGE_ROUNDED,     lambda e: _go_to(total - 1),t("reader.last",  prefs)),
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.padding.symmetric(horizontal=8, vertical=10),
        border=ft.border.only(
            top=ft.BorderSide(1, ft.Colors.with_opacity(0.06, ft.Colors.WHITE))
        ),
    )

    progress_row = ft.Container(
        ft.Column(
            [
                _prog_bar,
            ],
            spacing=0, tight=True,
        ),
        padding=ft.padding.symmetric(horizontal=0, vertical=0),
    )

    page_view = ft.Container(
        content=_page_img,
        expand=True,
        bgcolor="#1A1A1E",
        border_radius=8,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        padding=ft.padding.symmetric(horizontal=16, vertical=8),
    )

    reader_col = ft.Column(
        [
            top_bar,
            progress_row,
            page_view,
            bottom_bar,
        ],
        spacing=0,
        expand=True,
    )

    area.controls.clear()
    area.controls.append(reader_col)
    try:
        area.update()
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────────────────────
#  Public entry-point
# ─────────────────────────────────────────────────────────────────────────────

def open_reader(
    book:       dict,
    prefs:      dict,
    area:       ft.Column,   # the wizard_area Column from learn.py
    on_back:    callable,    # called when user taps ← Back
    flet_page:  ft.Page,
):
    """
    Entry-point called from learn.py when user taps 'Start Reading'.
    If the PDF is cached → go straight to reader.
    Otherwise → show download screen, then open reader when done.
    """
    cache_path = prog.get_cache_path(book["id"])

    if prog.is_cached(book["id"]):
        _build_reader_screen(book, prefs, area, on_back, flet_page)
    else:
        _build_download_screen(
            book, prefs, area,
            on_ready=lambda: _build_reader_screen(book, prefs, area, on_back, flet_page),
            flet_page=flet_page,
        )