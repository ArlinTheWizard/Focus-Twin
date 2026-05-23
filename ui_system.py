"""
ui_system.py — Modern design system for FocusTwin.
Provides consistent styling, animations, and component patterns.
"""

import flet as ft
from theme import get_theme_for_prefs, get_accent_color


# ─────────────────────────────────────────────────────────────────────────────
#  Design Tokens
# ─────────────────────────────────────────────────────────────────────────────

class Colors:
    """Modern color palette with semantic naming - theme-aware."""
    
    @staticmethod
    def get(prefs: dict, color_key: str) -> str:
        """Get a theme-aware color based on user preferences."""
        theme_colors = get_theme_for_prefs(prefs)
        return theme_colors.get(color_key, "#000000")
    
    # Legacy static properties for backward compatibility (dark theme defaults)
    BACKGROUND_PRIMARY = "#0D0D0F"
    BACKGROUND_SECONDARY = "#111114"
    BACKGROUND_TERTIARY = "#1A1A1F"
    BACKGROUND_CARD = "#1A1A1E"
    
    # Text colors - improved contrast hierarchy
    TEXT_PRIMARY = "#FFFFFF"
    TEXT_SECONDARY = "#C1C1D8"
    TEXT_TERTIARY = "#7A7A8E"
    TEXT_DISABLED = "#7A7A8E"
    
    # Accent colors - refined for sharper appearance
    ACCENT_PRIMARY = "#7B72FF"
    ACCENT_SECONDARY = "#4FD1C5"
    ACCENT_WARNING = "#F6B93B"
    ACCENT_ERROR = "#FF5757"
    
    # Focus score colors - enhanced contrast
    FOCUS_EXCELLENT = "#4FD1C5"
    FOCUS_GOOD = "#F6B93B"
    FOCUS_POOR = "#FF5757"
    
    # Border colors - more defined edges
    BORDER_SUBTLE = "rgba(255, 255, 255, 0.08)"
    BORDER_MEDIUM = "rgba(255, 255, 255, 0.12)"
    BORDER_STRONG = "rgba(255, 255, 255, 0.18)"


class Spacing:
    """Consistent spacing scale with refined values for tighter, more precise alignment."""
    
    XS = 3
    SM = 6
    MD = 12
    LG = 20
    XL = 28
    XXL = 40
    
    # Component specific - tightened for precision
    CARD_PADDING = 16
    SECTION_GAP = 24
    CARD_GAP = 12
    BUTTON_PADDING = 10


class Typography:
    """Typography scale with clear hierarchy."""
    
    # Typography - Refined for crisper, professional appearance
    TEXT_XS = 11
    TEXT_SM = 13
    TEXT_BASE = 15
    TEXT_LG = 17
    TEXT_XL = 20
    TEXT_2XL = 26
    TEXT_3XL = 34
    TEXT_4XL = 42
    
    WEIGHT_LIGHT = ft.FontWeight.W_300
    WEIGHT_NORMAL = ft.FontWeight.W_400
    WEIGHT_MEDIUM = ft.FontWeight.W_500
    WEIGHT_SEMI_BOLD = ft.FontWeight.W_600
    WEIGHT_BOLD = ft.FontWeight.W_700
    WEIGHT_EXTRA_BOLD = ft.FontWeight.W_800


class BorderRadius:
    """Consistent border radius values - Sharpened for cleaner, more precise edges."""
    
    XS = 2
    SM = 4
    MD = 8
    LG = 12
    XL = 16
    XXL = 20
    ROUND = 50


class Shadows:
    """Modern shadow system for depth."""
    
    SUBTLE = ft.BoxShadow(
        spread_radius=0,
        blur_radius=8,
        color="rgba(0, 0, 0, 0.15)",
        offset=ft.Offset(0, 2),
    )
    
    MEDIUM = ft.BoxShadow(
        spread_radius=0,
        blur_radius=16,
        color="rgba(0, 0, 0, 0.25)",
        offset=ft.Offset(0, 4),
    )
    
    STRONG = ft.BoxShadow(
        spread_radius=0,
        blur_radius=24,
        color="rgba(0, 0, 0, 0.35)",
        offset=ft.Offset(0, 8),
    )


class Animations:
    """Consistent animation curves and durations."""
    
    FAST = ft.Animation(150, ft.AnimationCurve.EASE_OUT)
    NORMAL = ft.Animation(250, ft.AnimationCurve.EASE_OUT)
    SLOW = ft.Animation(350, ft.AnimationCurve.EASE_OUT)
    
    CURVE_EASE = ft.AnimationCurve.EASE_OUT
    CURVE_EASE_IN = ft.AnimationCurve.EASE_IN
    CURVE_EASE_IN_OUT = ft.AnimationCurve.EASE_IN_OUT


# ─────────────────────────────────────────────────────────────────────────────
#  Component Factory Functions
# ─────────────────────────────────────────────────────────────────────────────

def create_card(content: ft.Control, padding: int = Spacing.MD, accent_color: str = None, hover_effect: bool = True, prefs: dict = None):
    """Create a modern card with enhanced interaction states."""
    if prefs is None:
        prefs = {}
    
    if accent_color is None:
        accent_color = get_accent_color(prefs)
    
    card = ft.Container(
        content=content,
        padding=padding,
        bgcolor=Colors.get(prefs, "background_secondary"),
        border_radius=BorderRadius.MD,
        border=ft.border.all(1, Colors.get(prefs, "border_subtle")),
        shadow=Shadows.SUBTLE,
    )
    
    if hover_effect:
        card.animate = ft.Animation(duration=200, curve=ft.AnimationCurve.EASE_OUT)
        card.on_hover = lambda e: _update_card_hover(card, e, accent_color, prefs)
    
    return card

def _update_card_hover(card, e, accent_color, prefs: dict = None):
    """Update card appearance on hover."""
    if prefs is None:
        prefs = {}
    
    if e.data == "true":
        card.border = ft.border.all(1, Colors.get(prefs, "border_medium"))
        card.shadow = Shadows.MEDIUM
        card.bgcolor = Colors.get(prefs, "background_tertiary")
    else:
        card.border = ft.border.all(1, Colors.get(prefs, "border_subtle"))
        card.shadow = Shadows.SUBTLE
        card.bgcolor = Colors.get(prefs, "background_secondary")
    card.update()

def create_button(
    text: str,
    on_click: callable,
    icon: ft.Icon | None = None,
    variant: str = "primary",  # primary, secondary, outline, ghost
    size: str = "medium",  # small, medium, large
    disabled: bool = False,
    accent_color: str = None,
    prefs: dict = None,
) -> ft.Container:
    """Create a modern button with enhanced interaction states."""
    
    if prefs is None:
        prefs = {}
    
    if accent_color is None:
        accent_color = get_accent_color(prefs)
    
    # Size configurations - refined for precision
    sizes = {
        "small": {"padding": ft.padding.symmetric(6, 10), "text_size": 11, "icon_size": 12},
        "medium": {"padding": ft.padding.symmetric(8, 14), "text_size": 13, "icon_size": 14},
        "large": {"padding": ft.padding.symmetric(10, 18), "text_size": 15, "icon_size": 16},
    }
    size_config = sizes.get(size, sizes["medium"])
    
    # Variant configurations - enhanced contrast
    variants = {
        "primary": {
            "bgcolor": accent_color,
            "text_color": ft.Colors.WHITE,
            "border": ft.border.all(1, accent_color),
            "hover_bgcolor": _lighten_color(accent_color, 0.1),
            "active_bgcolor": _lighten_color(accent_color, -0.1),
        },
        "secondary": {
            "bgcolor": Colors.get(prefs, "background_tertiary"),
            "text_color": accent_color,
            "border": ft.border.all(1, Colors.get(prefs, "border_medium")),
            "hover_bgcolor": Colors.get(prefs, "background_card"),
            "active_bgcolor": Colors.get(prefs, "background_secondary"),
        },
        "outline": {
            "bgcolor": ft.Colors.TRANSPARENT,
            "text_color": accent_color,
            "border": ft.border.all(1, accent_color),
            "hover_bgcolor": ft.Colors.with_opacity(0.1, accent_color),
            "active_bgcolor": ft.Colors.with_opacity(0.2, accent_color),
        },
        "ghost": {
            "bgcolor": ft.Colors.TRANSPARENT,
            "text_color": Colors.get(prefs, "text_secondary"),
            "border": ft.border.all(1, ft.Colors.TRANSPARENT),
            "hover_bgcolor": Colors.get(prefs, "background_tertiary"),
            "active_bgcolor": Colors.get(prefs, "background_secondary"),
        },
    }
    variant_config = variants.get(variant, variants["primary"])
    
    # Build button content
    content_parts = []
    if icon:
        content_parts.append(ft.Icon(icon.name, size=size_config["icon_size"], color=variant_config["text_color"]))
    content_parts.append(ft.Text(text, size=size_config["text_size"], color=variant_config["text_color"], weight=Typography.WEIGHT_MEDIUM))
    
    button_content = ft.Row(
        content_parts,
        spacing=4 if icon else 0,
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    
    button = ft.Container(
        content=button_content,
        padding=size_config["padding"],
        bgcolor=variant_config["bgcolor"] if not disabled else ft.Colors.with_opacity(0.3, variant_config["bgcolor"]),
        border_radius=BorderRadius.SM,
        border=variant_config["border"],
        ink=True,
        on_click=on_click if not disabled else None,
        animate=ft.Animation(duration=150, curve=ft.AnimationCurve.EASE_OUT),
    )
    
    # Enhanced hover states
    if not disabled:
        button.on_hover = lambda e: _update_button_hover(button, e, variant_config)
    
    return button

def _update_button_hover(button, e, variant_config):
    """Update button appearance on hover."""
    if e.data == "true":
        button.bgcolor = variant_config["hover_bgcolor"]
        button.shadow = Shadows.SUBTLE
    else:
        button.bgcolor = variant_config["bgcolor"]
        button.shadow = None
    button.update()

def _lighten_color(color: str, amount: float) -> str:
    """Lighten or darken a color by a small amount."""
    # Simple color adjustment for hover states
    if amount > 0:  # Lighten
        return color.replace("FF", "FF").replace("6C63FF", "8B84FF").replace("43C6AC", "5ED5C0").replace("F9A825", "FBB940").replace("FF6B6B", "FF7C7C")
    else:  # Darken
        return color.replace("FF", "FF").replace("6C63FF", "5D54E6").replace("43C6AC", "3AB59F").replace("F9A825", "E89915").replace("FF6B6B", "E55555")
    return color

def create_stat_card(
    title: str,
    value: str,
    icon: ft.Icon,
    color: str,
    accent_color: str = None,
    prefs: dict = None,
) -> ft.Container:
    """Create a modern statistics card."""
    
    if prefs is None:
        prefs = {}
    
    if accent_color is None:
        accent_color = get_accent_color(prefs)
    
    return create_card(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Container(
                            content=icon,
                            bgcolor=ft.Colors.with_opacity(0.12, color),
                            border_radius=BorderRadius.SM,
                            padding=ft.padding.all(8),
                        ),
                        ft.Text(
                            title,
                            size=Typography.TEXT_SM,
                            color=Colors.get(prefs, "text_tertiary"),
                            weight=Typography.WEIGHT_MEDIUM,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(height=Spacing.SM),
                ft.Text(
                    value,
                    size=Typography.TEXT_3XL,
                    color=Colors.get(prefs, "text_primary"),
                    weight=Typography.WEIGHT_BOLD,
                ),
            ],
            spacing=0,
            tight=True,
        ),
        padding=Spacing.LG,
        accent_color=accent_color,
        prefs=prefs,
    )


def create_section_header(
    title: str,
    subtitle: str = "",
    accent_color: str = None,
    prefs: dict = None,
) -> ft.Column:
    """Create a consistent section header."""
    
    if prefs is None:
        prefs = {}
    
    if accent_color is None:
        accent_color = get_accent_color(prefs)
    
    content = [
        ft.Text(
            title,
            size=Typography.TEXT_2XL,
            color=Colors.get(prefs, "text_primary"),
            weight=Typography.WEIGHT_BOLD,
        ),
    ]
    
    if subtitle:
        content.append(
            ft.Text(
                subtitle,
                size=Typography.TEXT_BASE,
                color=Colors.get(prefs, "text_secondary"),
            )
        )
    
    return ft.Column(
        content,
        spacing=Spacing.XS,
        tight=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
#  Interaction Handlers
# ─────────────────────────────────────────────────────────────────────────────

def _handle_card_hover(e: ft.ControlEvent, card: ft.Container, accent_color: str):
    """Handle card hover effects."""
    if e.data == "true":
        card.shadow = Shadows.MEDIUM
        card.border = ft.border.all(1, ft.Colors.with_opacity(0.3, accent_color))
    else:
        card.shadow = Shadows.SUBTLE
        card.border = ft.border.all(0, ft.Colors.TRANSPARENT)
    card.update()


def _handle_button_hover(
    e: ft.ControlEvent, 
    button: ft.Container, 
    variant: str, 
    accent_color: str
):
    """Handle button hover effects."""
    if variant == "ghost":
        if e.data == "true":
            button.bgcolor = Colors.BACKGROUND_TERTIARY
        else:
            button.bgcolor = ft.Colors.TRANSPARENT
    elif variant == "outline":
        if e.data == "true":
            button.bgcolor = ft.Colors.with_opacity(0.1, accent_color)
        else:
            button.bgcolor = ft.Colors.TRANSPARENT
    else:
        if e.data == "true":
            button.border = ft.border.all(1, ft.Colors.with_opacity(0.5, accent_color))
        else:
            button.border = ft.border.all(1, ft.Colors.TRANSPARENT)
    button.update()


# ─────────────────────────────────────────────────────────────────────────────
#  Utility Functions
# ─────────────────────────────────────────────────────────────────────────────

def get_accent_color(prefs: dict) -> str:
    """Get user's preferred accent color."""
    return prefs.get("accent", "#6C63FF")


def get_font_size(prefs: dict) -> int:
    """Get user's preferred font size."""
    return prefs.get("font_size", Typography.TEXT_BASE)


def create_gradient_overlay(
    colors: list[str],
    begin: ft.Alignment = ft.Alignment(-1, -1),
    end: ft.Alignment = ft.Alignment(1, 1),
) -> ft.Gradient:
    """Create a gradient overlay for modern effects."""
    return ft.LinearGradient(
        begin=begin,
        end=end,
        colors=colors,
    )
