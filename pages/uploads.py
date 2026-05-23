"""
uploads.py — File upload screen with drag-and-drop.
"""

import os
import uuid
import mimetypes
import tkinter as tk
from tkinter import filedialog
from pathlib import Path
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
#  Configuration
# ─────────────────────────────────────────────────────────────────────────────

# File upload constraints
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
ALLOWED_EXTENSIONS = {
    # Documents
    '.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt',
    # Images
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp',
    # Archives
    '.zip', '.rar', '.7z', '.tar', '.gz',
    # Spreadsheets
    '.xls', '.xlsx', '.csv',
    # Presentations
    '.ppt', '.pptx',
}

# Storage configuration
UPLOAD_DIR = "D:/files"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ─────────────────────────────────────────────────────────────────────────────
#  Helper functions
# ─────────────────────────────────────────────────────────────────────────────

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


def validate_file(file_path: str, file_name: str, prefs: dict) -> Dict[str, any]:
    """Validate file against size and type constraints."""
    file_ext = Path(file_name).suffix.lower()
    
    # Check file extension
    if file_ext not in ALLOWED_EXTENSIONS:
        return {
            "valid": False,
            "error": i18n.t("uploads.err_type", prefs).format(ext=file_ext),
            "error_type": "type"
        }
    
    # Check file size
    try:
        file_size = os.path.getsize(file_path)
        if file_size > MAX_FILE_SIZE:
            return {
                "valid": False,
                "error": i18n.t("uploads.err_size", prefs).format(size=format_file_size(MAX_FILE_SIZE)),
                "error_type": "size"
            }
    except OSError:
        return {
            "valid": False,
            "error": i18n.t("uploads.err_access", prefs),
            "error_type": "access"
        }
    
    return {"valid": True}


def generate_stored_filename(original_name: str) -> str:
    """Generate unique filename for storage."""
    file_ext = Path(original_name).suffix
    unique_id = str(uuid.uuid4())
    return f"{unique_id}{file_ext}"


# ─────────────────────────────────────────────────────────────────────────────
#  Upload page builder
# ─────────────────────────────────────────────────────────────────────────────

def build_uploads(page, prefs: dict, user: dict) -> ft.Column:
    """Build the file upload screen."""
    accent = get_accent_color(prefs)
    fs = get_font_size(prefs)
    lang = prefs.get("language", "en")
    theme_colors = get_theme_for_prefs(prefs)
    user_id = user["id"] if user else None
    username = user["display_name"] if user else "Guest"
    user_role = user.get("role", "student") if user else "student"

    # Check if user is allowed to upload (teacher or admin only)
    if user_role == "student":
        return ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color=theme_colors.get("accent_error")),
                ft.Container(width=Spacing.MD),
                ft.Column([
                    ft.Text(
                        i18n.t("uploads.access_denied", prefs),
                        size=Typography.TEXT_2XL,
                        color=theme_colors.get("text_primary"),
                        weight=Typography.WEIGHT_BOLD,
                    ),
                    ft.Text(
                        i18n.t("uploads.access_denied_msg", prefs),
                        size=Typography.TEXT_BASE,
                        color=theme_colors.get("text_secondary"),
                    ),
                ], spacing=Spacing.SM),
            ], spacing=Spacing.MD, vertical_alignment=ft.CrossAxisAlignment.START),
        ], spacing=Spacing.MD, expand=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    
    # State management
    upload_state = {
        "files": [],
        "uploading": False,
        "progress": {},
        "errors": []
    }
    
    # UI components
    def pick_files_clicked():
        """Handle file picker click using tkinter file dialog."""
        try:
            # Hide the root tkinter window
            root = tk.Tk()
            root.withdraw()
            
            # Open file dialog
            file_paths = filedialog.askopenfilenames(
                title=i18n.t("uploads.select_files", prefs),
                filetypes=[
                    (i18n.t("uploads.all_files", prefs), "*.*"),
                    (i18n.t("uploads.documents", prefs), "*.pdf;*.doc;*.docx;*.txt;*.rtf;*.odt"),
                    (i18n.t("uploads.images", prefs), "*.jpg;*.jpeg;*.png;*.gif;*.bmp;*.svg;*.webp"),
                    (i18n.t("uploads.archives", prefs), "*.zip;*.rar;*.7z;*.tar;*.gz"),
                    (i18n.t("uploads.spreadsheets", prefs), "*.xls;*.xlsx;*.csv"),
                    (i18n.t("uploads.presentations", prefs), "*.ppt;*.pptx"),
                ]
            )
            
            # Destroy the root window
            root.destroy()
            
            # Process selected files
            if file_paths:
                process_files(list(file_paths), upload_state, user_id, page)
        except Exception:
            pass  # Silent fail for better UX
    
    drag_target = ft.DragTarget(
        group="files",
        content=ft.GestureDetector(
            content=ft.Container(
                content=ft.Column([
                    ft.Icon(
                        ft.Icons.CLOUD_UPLOAD_OUTLINED,
                        size=48,
                        color=theme_colors.get("text_tertiary"),
                    ),
                    ft.Container(height=Spacing.SM),
                    ft.Text(
                        i18n.t("uploads.drag_drop", prefs),
                        size=Typography.TEXT_BASE,
                        color=theme_colors.get("text_secondary"),
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        f"{i18n.t('uploads.max_size', prefs)}: {format_file_size(MAX_FILE_SIZE)}",
                        size=Typography.TEXT_SM,
                        color=theme_colors.get("text_tertiary"),
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=Spacing.XS),
                padding=ft.padding.all(Spacing.XL),
                border=ft.border.all(2, theme_colors.get("text_tertiary")),
                border_radius=BorderRadius.MD,
                bgcolor=theme_colors.get("background_secondary"),
            ),
            on_tap=lambda _: pick_files_clicked(),
            on_hover=lambda e: update_drag_area_hover(e, drag_target),
        ),
        on_accept=lambda e: handle_file_drop(e.data, upload_state, user_id, page),
    )
    
    # File picker button

    
    browse_button = ft.ElevatedButton(
        content=ft.Row([
            ft.Icon(ft.Icons.FOLDER_OPEN, size=16, color=ft.Colors.WHITE),
            ft.Text(
                i18n.t("uploads.browse", prefs),
                size=Typography.TEXT_BASE,
                color=ft.Colors.WHITE,
                weight=Typography.WEIGHT_SEMI_BOLD,
            ),
        ], spacing=Spacing.SM),
        bgcolor=accent,
        on_click=lambda _: pick_files_clicked(),
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=BorderRadius.SM),
            padding=ft.padding.symmetric(horizontal=Spacing.LG, vertical=Spacing.MD),
            elevation=3,
            shadow_color=ft.Colors.with_opacity(0.3, accent),
        ),
    )
    
    # Uploads list
    uploads_list = ft.Column([], spacing=Spacing.SM, scroll=ft.ScrollMode.AUTO, expand=True)
    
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
    
    def update_drag_area_hover(e, drag_target_component):
        """Update drag area appearance on hover."""
        container = drag_target_component.content.content
        if e.data == "true":  # Mouse entered
            container.border = ft.border.all(2, accent)
            container.bgcolor = ft.Colors.with_opacity(0.1, accent)
        else:  # Mouse left
            container.border = ft.border.all(2, theme_colors.get("text_tertiary"))
            container.bgcolor = theme_colors.get("background_secondary")
        page.update()
    
    def handle_file_drop(files_data, state, uid, page):
        """Handle drag-and-drop file upload."""
        if not files_data:
            return
            
        files = []
        for file_data in files_data:
            if hasattr(file_data, 'path'):
                files.append(file_data.path)
        
        process_files(files, state, uid, page)
    
    def process_files(file_paths: List[str], state, uid, page):
        """Process and validate uploaded files."""
        if state["uploading"]:
            return
        
        valid_files = []
        errors = []
        
        for file_path in file_paths:
            file_name = os.path.basename(file_path)
            validation = validate_file(file_path, file_name, prefs)
            
            if validation["valid"]:
                valid_files.append({
                    "path": file_path,
                    "name": file_name,
                    "size": os.path.getsize(file_path),
                    "mime": mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
                })
            else:
                errors.append(f"{file_name}: {validation['error']}")
        
        if errors:
            show_errors(errors, state, page)
        
        if valid_files:
            upload_files(valid_files, state, uid, page)
    
    def upload_files(files: List[Dict], state, uid, page):
        """Upload valid files with progress tracking."""
        state["uploading"] = True
        state["errors"] = []
        update_ui(page)
        
        for i, file_info in enumerate(files):
            upload_single_file(file_info, state, uid, page, i)
        
        # After all files are uploaded, reload the list
        state["uploading"] = False
        load_uploads(uid, uploads_list, page)
        update_ui(page)
    
    def upload_single_file(file_info: Dict, state, uid, page, index: int):
        """Upload a single file with progress tracking."""
        try:
            # Create database record
            stored_name = generate_stored_filename(file_info["name"])
            file_path = os.path.join(UPLOAD_DIR, stored_name)
            
            upload_id = db.create_file_upload(
                uid,
                file_info["name"],
                stored_name,
                file_path,
                file_info["size"],
                Path(file_info["name"]).suffix,
                file_info["mime"]
            )
            
            # Copy file to destination
            import shutil
            shutil.copy2(file_info["path"], file_path)
            
            # Complete upload
            db.update_upload_status(upload_id, "completed")
            
        except Exception as e:
            db.update_upload_status(upload_id, "failed", str(e))
            state["errors"].append(f"{file_info['name']}: {i18n.t('uploads.upload_failed', prefs)}")
            update_ui(page)
    
    def show_errors(errors: List[str], state, page):
        """Display error messages."""
        state["errors"] = errors
        error_container.content.controls = [
            ft.Text(
                error,
                size=Typography.TEXT_SM,
                color=ft.Colors.WHITE,
                weight=Typography.WEIGHT_MEDIUM,
            )
            for error in errors
        ]
        error_container.visible = True
        update_ui(page)
    
    def load_uploads(uid: int, list_component, page):
        """Load and display user's uploaded files."""
        try:
            uploads = db.get_user_uploads(uid)
            list_component.controls = [
                create_upload_item(upload, lambda u_id, f_id=upload['id']: delete_upload(u_id, f_id, list_component, page))
                for upload in uploads
            ]
        except Exception:
            list_component.controls = [
                ft.Text(
                    i18n.t("uploads.error_loading", prefs),
                    size=Typography.TEXT_BASE,
                    color=theme_colors.get("accent_error"),
                )
            ]
        update_ui(page)
    
    def delete_upload(uid: int, upload_id: int, list_component, page):
        """Delete an uploaded file."""
        try:
            if db.delete_upload(upload_id, uid):
                load_uploads(uid, list_component, page)
        except Exception:
            pass  # Handle silently for UX
    
    def update_ui(page):
        """Update UI components based on current state."""
        progress_ring.visible = upload_state["uploading"]
        status_text.value = (
            i18n.t("uploads.uploading", prefs) if upload_state["uploading"] 
            else i18n.t("uploads.files_ready", prefs).format(count=len(upload_state.get('files', [])))
        )
        
        if not upload_state["uploading"] and not upload_state["errors"]:
            error_container.visible = False
            error_container.content.controls.clear()
        
        page.update()
    
    def create_upload_item(upload: Dict, on_delete: callable) -> ft.Container:
        """Create UI item for an uploaded file."""
        file_icon = get_file_icon(upload["mime_type"])
        status_color = (
            theme_colors.get("accent_primary") if upload["upload_status"] == "completed"
            else theme_colors.get("accent_warning") if upload["upload_status"] == "uploading"
            else theme_colors.get("accent_error")
        )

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
                        f"{format_file_size(upload['file_size'])} • {upload['upload_status']}",
                        size=Typography.TEXT_SM,
                        color=theme_colors.get("text_tertiary"),
                    ),
                ], expand=True, spacing=Spacing.XS),
                ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    icon_color=theme_colors.get("text_tertiary"),
                    on_click=lambda _: on_delete(),
                    tooltip=i18n.t("uploads.delete_file", prefs),
                ),
            ], spacing=Spacing.SM, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
            prefs=prefs,
        )
    
    # Initial load
    load_uploads(user_id, uploads_list, page)
    
    # ── Layout assembly ──────────────────────────────────────────────────────────────
    return ft.Column([
        # Header
        ft.Row([
            ft.Icon(ft.Icons.CLOUD_UPLOAD_OUTLINED, size=28, color=accent),
            ft.Container(width=Spacing.SM),
            ft.Column([
                ft.Text(
                    i18n.t("uploads.title", prefs),
                    size=Typography.TEXT_2XL,
                    color=theme_colors.get("text_primary"),
                    weight=Typography.WEIGHT_BOLD,
                ),
                ft.Text(
                    i18n.t("uploads.subtitle", prefs),
                    size=Typography.TEXT_BASE,
                    color=theme_colors.get("text_secondary"),
                ),
            ], spacing=Spacing.XS, expand=True),
        ], spacing=Spacing.MD),

        ft.Container(height=Spacing.LG),

        # Upload area
        create_card(
            content=ft.Column([
                drag_target,
                ft.Container(height=Spacing.MD),
                ft.Row([
                    browse_button,
                    ft.Container(
                        content=ft.Row([progress_ring, status_text], spacing=Spacing.SM),
                        alignment=ft.Alignment.CENTER,
                    ),
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ], spacing=Spacing.SM),
            padding=ft.padding.all(Spacing.LG),
            prefs=prefs,
        ),

        # Error display
        error_container,

        # Uploads list header
        ft.Container(height=Spacing.MD),
        ft.Row([
            ft.Text(
                i18n.t("uploads.your_files", prefs),
                size=Typography.TEXT_XL,
                color=theme_colors.get("text_primary"),
                weight=Typography.WEIGHT_SEMI_BOLD,
            ),
            ft.TextButton(
                content=ft.Row(
                    [
                        ft.Icon(ft.Icons.REFRESH_OUTLINED),
                        ft.Text(i18n.t("uploads.refresh", prefs)),
                    ],
                    tight=True,
                ),
                on_click=lambda _: load_uploads(user_id, uploads_list, page),
            ),
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),

        # Uploads list
        create_card(
            content=uploads_list,
            padding=ft.padding.all(Spacing.MD),
            prefs=prefs,
        ),
    ], spacing=Spacing.MD, expand=True)
