"""
files.py — File browser page with download functionality.
"""

import os
from typing import List, Dict

import flet as ft
import requests
import db
from ui_system import (
    Colors, Typography, Spacing, BorderRadius, Shadows,
    create_card, create_button, get_accent_color, get_font_size
)
import i18n
from theme import get_theme_for_prefs


# ─────────────────────────────────────────────────────────────────────────────
#  Helper functions
# ─────────────────────────────────────────────────────────────────────────────

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format."""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    size = float(size_bytes)
    
    while size >= 1024.0 and i < len(size_names) - 1:
        size /= 1024.0
        i += 1
    
    return f"{size:.1f} {size_names[i]}"


def get_file_icon(file_type: str) -> str:
    """Get appropriate icon for file type."""
    if file_type.startswith('image/'):
        return ft.Icons.IMAGE
    elif file_type.startswith('video/'):
        return ft.Icons.VIDEO_FILE
    elif file_type.startswith('audio/'):
        return ft.Icons.AUDIO_FILE
    elif file_type in ['application/pdf']:
        return ft.Icons.PICTURE_AS_PDF
    elif file_type in ['text/plain', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']:
        return ft.Icons.DESCRIPTION
    elif file_type in ['application/zip', 'application/x-rar-compressed']:
        return ft.Icons.FOLDER_ZIP
    else:
        return ft.Icons.INSERT_DRIVE_FILE_OUTLINED


# ─────────────────────────────────────────────────────────────────────────────
#  Files page builder
# ─────────────────────────────────────────────────────────────────────────────

def build_files(page, prefs: dict, user: dict, admin_server_url: str = None) -> ft.Column:
    """Build the file browser page."""
    accent = get_accent_color(prefs)
    fs = get_font_size(prefs)
    lang = prefs.get("language", "en")
    theme_colors = get_theme_for_prefs(prefs)
    user_id = user["id"] if user else None
    
    # UI components
    files_list = ft.Column([], spacing=Spacing.SM, scroll=ft.ScrollMode.AUTO, expand=True)
    
    # Progress indicator
    progress_ring = ft.ProgressRing(
        visible=False,
        color=accent,
        width=24,
        height=24,
    )
    
    # Status messages
    status_text = ft.Text(
        "",
        size=Typography.TEXT_SM,
        color=theme_colors.get("text_tertiary"),
        text_align=ft.TextAlign.CENTER,
    )

    # Error display
    error_container = ft.Container(
        content=ft.Column([], spacing=Spacing.XS),
        visible=False,
        bgcolor=theme_colors.get("accent_error"),
        border_radius=BorderRadius.SM,
        padding=ft.padding.all(Spacing.MD),
    )
    
    # ── Event handlers ──────────────────────────────────────────────────────────────
    
    def load_files():
        """Load files from the database."""
        if not user_id:
            show_error(i18n.t("files.err_login", prefs))
            return
        
        try:
            # Get all files from database (not just user's own)
            with db._conn() as con:
                uploads = [dict(r) for r in con.execute(
                    "SELECT f.*, u.username FROM file_uploads f "
                    "LEFT JOIN users u ON u.id=f.user_id "
                    "ORDER BY f.created_at DESC"
                ).fetchall()]
            
            files_list.controls = [
                create_file_item(upload, admin_server_url, page)
                for upload in uploads
            ]
            
            if not uploads:
                files_list.controls = [
                    ft.Text(
                        i18n.t("files.no_files", prefs),
                        size=Typography.TEXT_BASE,
                        color=theme_colors.get("text_tertiary"),
                        text_align=ft.TextAlign.CENTER,
                    )
                ]
            
            update_ui()
        except Exception as e:
            show_error(f"{i18n.t('files.err_loading', prefs)}: {str(e)}")
    
    def download_file(file_id: int, original_name: str):
        """Download a file from the admin server."""
        if not admin_server_url:
            show_error(i18n.t("files.err_admin", prefs))
            return
        
        try:
            progress_ring.visible = True
            status_text.value = f"{i18n.t('files.downloading', prefs)} {original_name}..."
            update_ui()
            
            download_url = f"{admin_server_url}/api/files/{file_id}/download"
            response = requests.get(download_url, stream=True)
            
            if response.status_code == 404:
                show_error(i18n.t("files.not_found", prefs))
                progress_ring.visible = False
                update_ui()
                return
            
            response.raise_for_status()
            
            # Save file to downloads directory
            downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
            os.makedirs(downloads_dir, exist_ok=True)
            save_path = os.path.join(downloads_dir, original_name)
            
            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            progress_ring.visible = False
            status_text.value = f"{i18n.t('files.downloaded', prefs)} {original_name}"
            update_ui()
            
        except requests.exceptions.RequestException as e:
            show_error(f"{i18n.t('files.download_failed', prefs)}: {str(e)}")
            progress_ring.visible = False
            update_ui()
        except Exception as e:
            show_error(f"{i18n.t('files.err_download', prefs)}: {str(e)}")
            progress_ring.visible = False
            update_ui()
    
    def show_error(message: str):
        """Display error message."""
        error_container.content.controls = [
            ft.Text(
                message,
                size=Typography.TEXT_SM,
                color=ft.Colors.WHITE,
                weight=Typography.WEIGHT_MEDIUM,
            )
        ]
        error_container.visible = True
        update_ui()
    
    def update_ui():
        """Update UI components."""
        page.update()
    
    def create_file_item(upload: Dict, server_url: str, page) -> ft.Container:
        """Create UI item for a file."""
        file_icon = get_file_icon(upload["mime_type"])
        status_color = (
            theme_colors.get("accent_primary") if upload["upload_status"] == "completed"
            else theme_colors.get("accent_warning") if upload["upload_status"] == "uploading"
            else theme_colors.get("accent_error")
        )

        download_btn = ft.IconButton(
            icon=ft.Icons.DOWNLOAD_OUTLINED,
            icon_color=accent,
            tooltip=i18n.t("files.download", prefs),
            on_click=lambda _: download_file(upload['id'], upload['original_name']),
        )

        # Disable download if file is not completed
        if upload["upload_status"] != "completed":
            download_btn.icon_color = theme_colors.get("text_tertiary")
            download_btn.tooltip = i18n.t("files.not_ready", prefs)
            download_btn.on_click = None

        return create_card(
            content=ft.Row([
                ft.Container(
                    ft.Icon(file_icon, size=24, color=status_color),
                    width=40,
                    height=40,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Container(width=Spacing.SM),
                ft.Column([
                    ft.Text(
                        upload["original_name"],
                        size=Typography.TEXT_BASE,
                        color=theme_colors.get("text_primary"),
                        weight=Typography.WEIGHT_MEDIUM,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Text(
                        f"{format_file_size(upload['file_size'])} • {upload['mime_type']} • {upload['upload_status']}",
                        size=Typography.TEXT_SM,
                        color=theme_colors.get("text_tertiary"),
                    ),
                ], expand=True, spacing=Spacing.XS),
                download_btn,
            ], spacing=Spacing.SM, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
            prefs=prefs,
        )
    
    # Initial load
    load_files()
    
    # ── Layout assembly ──────────────────────────────────────────────────────────────
    return ft.Column([
        # Header
        ft.Row([
            ft.Icon(ft.Icons.FOLDER_OUTLINED, size=28, color=accent),
            ft.Container(width=Spacing.SM),
            ft.Column([
                ft.Text(
                    i18n.t("files.title", prefs),
                    size=Typography.TEXT_2XL,
                    color=theme_colors.get("text_primary"),
                    weight=Typography.WEIGHT_BOLD,
                ),
                ft.Text(
                    i18n.t("files.subtitle", prefs),
                    size=Typography.TEXT_BASE,
                    color=theme_colors.get("text_secondary"),
                ),
            ], spacing=Spacing.XS, expand=True),
        ], spacing=Spacing.MD),

        # Status bar
        ft.Container(
            content=ft.Row([progress_ring, status_text], spacing=Spacing.SM),
            alignment=ft.Alignment.CENTER,
        ),

        # Error display
        error_container,

        # Files list header
        ft.Container(height=Spacing.MD),
        ft.Row([
            ft.Text(
                i18n.t("files.all_files", prefs),
                size=Typography.TEXT_XL,
                color=theme_colors.get("text_primary"),
                weight=Typography.WEIGHT_SEMI_BOLD,
            ),
            ft.TextButton(
                content=ft.Row(
                    [
                        ft.Icon(ft.Icons.REFRESH_OUTLINED),
                        ft.Text(i18n.t("files.refresh", prefs)),
                    ],
                    tight=True,
                ),
                on_click=lambda _: load_files(),
            ),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),

        # Files list
        create_card(
            content=files_list,
            padding=ft.padding.all(Spacing.MD),
            prefs=prefs,
        ),
    ], spacing=Spacing.MD, expand=True)
