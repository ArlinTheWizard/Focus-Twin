"""
pages/focus.py — Focus analytics screen with modern design.
Enhanced visual hierarchy and improved user experience.

build_focus(prefs) returns (ft.Column, update_fn).

  • ft.Column  — the static layout; add this to content_area ONCE.
  • update_fn(snap) — call this every N seconds to push new data into
    the existing controls without rebuilding the entire tree.

Focus score algorithm lives in tracker.py (InputTracker._compute_focus).
"""

import math
import time

import flet as ft

import tracker as trk
from i18n import t
from ui_system import (
    Colors, Spacing, Typography, BorderRadius, Shadows,
    Animations, create_card, create_stat_card, create_section_header,
    get_accent_color, get_font_size
)
from theme import get_theme_for_prefs

# Import database for loading focus data
try:
    import db as focusdb
    _db_available = True
except Exception:
    _db_available = False


# ─────────────────────────────────────────────────────────────────────────────
#  Pure helpers (stateless)
# ─────────────────────────────────────────────────────────────────────────────

def _fmt_duration(seconds: float) -> str:
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    m, s = divmod(seconds, 60)
    if m < 60:
        return f"{m}m {s:02d}s"
    h, m = divmod(m, 60)
    return f"{h}h {m:02d}m"


def _fmt_dist(px: float) -> str:
    if px < 1000:
        return f"{int(px)} px"
    return f"{px / 1000:.1f} K px"


def _score_color(score: int) -> str:
    if score >= 75:
        return "#43C6AC"
    if score >= 45:
        return "#F9A825"
    return "#FF6B6B"


def _score_label(score: int, prefs: dict) -> str:
    if score >= 80: return t("focus.score.deep",       prefs)
    if score >= 60: return t("focus.score.focused",    prefs)
    if score >= 40: return t("focus.score.moderate",   prefs)
    if score >= 20: return t("focus.score.distracted", prefs)
    return              t("focus.score.idle",      prefs)


def _tips(snap: dict, prefs: dict) -> list:
    tips = []
    idle     = snap["idle_sec"]
    ks       = snap["keystrokes"]
    score    = snap["focus_score"]
    sess     = snap["session_sec"]
    sessions = snap["focus_sessions"]

    if idle > 300:
        tips.append(t("focus.tip.idle",       prefs))
    if score < 40:
        tips.append(t("focus.tip.low_score",  prefs))
    if sessions and max((s.duration_min for s in sessions), default=0) < 10:
        tips.append(t("focus.tip.pomodoro",   prefs))
    if ks > 0 and sess > 0 and (ks / max(1, sess / 60)) > 300:
        tips.append(t("focus.tip.high_keys",  prefs))
    if score >= 75:
        tips.append(t("focus.tip.great",      prefs))
    if not snap["tracking_ok"]:
        tips.append(t("focus.tip.no_tracking",prefs))
    if not tips:
        tips.append(t("focus.tip.default",    prefs))
    return tips[:3]


def _ring_svg(score: int, size: int = 160) -> str:
    """Return an SVG data-URI string for the score ring."""
    color = _score_color(score)
    r = 68
    cx = cy = size / 2
    circ  = 2 * math.pi * r
    dash  = circ * score / 100
    gap   = circ - dash
    return (
        f"data:image/svg+xml,"
        f'<svg width="{size}" height="{size}" xmlns="http://www.w3.org/2000/svg">'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
        f'stroke="rgba(255,255,255,0.07)" stroke-width="10"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
        f'stroke="{color}" stroke-width="10" stroke-linecap="round" '
        f'stroke-dasharray="{dash:.1f} {gap:.1f}" '
        f'transform="rotate(-90 {cx} {cy})"/>'
        f'</svg>'
    )


def _agg_buckets(buckets, slots: int = 12, slot_sec: int = 300) -> list:
    """Aggregate MinuteBuckets into `slots` fixed-width time slots."""
    now = time.time()
    agg = [0.0] * slots
    for b in buckets:
        age = now - b.minute
        idx = int(age // slot_sec)
        if 0 <= idx < slots:
            agg[slots - 1 - idx] += b.keystrokes + b.clicks + b.mouse_dist / 100
    return agg


def _empty_snap() -> dict:
    return {
        "keystrokes": 0, "clicks": 0, "mouse_dist_px": 0.0,
        "idle_sec": 0, "session_sec": 0, "focus_score": 0,
        "active_app": "—", "app_times": {}, "buckets": [],
        "focus_sessions": [], "tracking_ok": False,
    }


# ─────────────────────────────────────────────────────────────────────────────
#  build_focus — returns (Column, update_fn)
# ─────────────────────────────────────────────────────────────────────────────

def build_focus(prefs: dict):
    """
    Build the Focus page once with modern design.
    Returns (ft.Column, update_fn) where update_fn(snap) refreshes data
    in-place without rebuilding the widget tree.
    """
    accent = get_accent_color(prefs)
    fs = get_font_size(prefs)
    theme_colors = get_theme_for_prefs(prefs)

    snap = trk.tracker.snapshot() if trk.tracker else _empty_snap()
    
    # Load historical data from database
    historical_stats = {}
    historical_sessions = []
    if _db_available:
        try:
            # Get current user ID from progress module
            import progress as prog
            user_id = prog.get_current_user_id()
            if user_id:
                historical_stats = focusdb.get_focus_stats(user_id)
                historical_sessions = focusdb.get_focus_sessions(user_id, limit=10)
        except Exception as e:
            print(f"Failed to load focus data: {e}")

    # ── Refs — controls we will mutate on each tick ───────────────────────────
    # Modern tracking badge
    _badge_dot   = ft.Container(
        bgcolor=theme_colors.get("accent_secondary") if snap["tracking_ok"] else theme_colors.get("accent_error"),
        width=8, height=8, border_radius=BorderRadius.SM,
        animate=Animations.FAST,
    )
    _badge_text  = ft.Text(
        t("focus.tracking_active" if snap["tracking_ok"] else "focus.tracking_unavailable", prefs),
        size=Typography.TEXT_XS,
        color=theme_colors.get("text_secondary"),
        weight=Typography.WEIGHT_MEDIUM,
    )

    # Modern ring with enhanced styling
    _ring_img    = ft.Image(src=_ring_svg(snap["focus_score"]), width=180, height=180)
    _score_num   = ft.Text(
        str(snap["focus_score"]),
        size=Typography.TEXT_4XL, weight=Typography.WEIGHT_EXTRA_BOLD,
        color=theme_colors.get("text_primary"), text_align=ft.TextAlign.CENTER,
    )
    _score_lbl   = ft.Text(
        _score_label(snap["focus_score"], prefs),
        size=Typography.TEXT_BASE,
        color=_score_color(snap["focus_score"]),
        text_align=ft.TextAlign.CENTER,
        weight=Typography.WEIGHT_SEMI_BOLD,
    )

    # Session / idle with modern styling
    _session_val = ft.Text(
        _fmt_duration(snap["session_sec"]),
        size=Typography.TEXT_XL, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary"),
    )
    _idle_val    = ft.Text(
        _fmt_duration(snap["idle_sec"]),
        size=Typography.TEXT_BASE, weight=Typography.WEIGHT_SEMI_BOLD,
        color=_score_color(snap["focus_score"]),
    )

    # Modern stat card value texts
    _ks_val   = ft.Text(str(snap["keystrokes"]), size=Typography.TEXT_2XL, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary"))
    _cl_val   = ft.Text(str(snap["clicks"]),     size=Typography.TEXT_2XL, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary"))
    _md_val   = ft.Text(_fmt_dist(snap["mouse_dist_px"]), size=Typography.TEXT_2XL, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary"))
    _kpm_val  = ft.Text("0",                     size=Typography.TEXT_2XL, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary"))

    # Modern activity chart bars (12 slots)
    SLOTS = 12
    CHART_H = 80
    _bar_containers = [
        ft.Container(
            bgcolor=ft.Colors.with_opacity(0.18, accent),
            width=14,
            height=3,
            border_radius=BorderRadius.SM,
            animate=Animations.FAST,
        )
        for _ in range(SLOTS)
    ]
    _bar_cols = [
        ft.Column(
            [ft.Container(expand=True), _bar_containers[i]],
            height=CHART_H, spacing=0, tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        )
        for i in range(SLOTS)
    ]

    # Modern tips column
    _tips_col = ft.Column(spacing=Spacing.SM, tight=True)

    # Modern sessions list
    _sessions_col = ft.Column(spacing=Spacing.XS, tight=True)

    # Modern app times list
    _app_col = ft.Column(spacing=Spacing.XS, tight=True)

    # ── Layout helpers ────────────────────────────────────────────────────────
    def _sec_label(key: str) -> ft.Text:
        return ft.Text(
            t(key, prefs).upper(),
            size=fs - 3, weight=ft.FontWeight.W_700,
            color=ft.Colors.with_opacity(0.3, theme_colors.get("text_primary", "#FFFFFF")),
        )

    def _stat_card(val_ref, icon, color: str, label_key: str) -> ft.Container:
        return create_card(
            content=ft.Column(
                [
                    ft.Container(
                        ft.Icon(icon, size=18, color=color),
                        bgcolor=ft.Colors.with_opacity(0.12, color),
                        border_radius=BorderRadius.SM, padding=ft.padding.all(8), width=38, height=38,
                    ),
                    val_ref,
                    ft.Text(t(label_key, prefs), size=Typography.TEXT_SM,
                            color=theme_colors.get("text_tertiary"), weight=Typography.WEIGHT_MEDIUM),
                ],
                spacing=Spacing.XS, tight=True,
            ),
            padding=Spacing.MD,
            accent_color=accent,
            prefs=prefs,
        )

    # ── Modern static layout (built once) ───────────────────────────────────────
    header = create_section_header(
        t("focus.title", prefs),
        t("focus.subtitle", prefs),
        accent,
        prefs
    )

    # Modern tracking badge
    tracking_badge = create_card(
        content=ft.Row([_badge_dot, _badge_text], spacing=Spacing.XS,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
        padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.XS),
        hover_effect=False,
        prefs=prefs,
    )

    score_row = create_card(
        content=ft.Row(
            [
                ft.Stack(
                    [
                        ft.Container(content=_ring_img, width=180, height=180),
                        ft.Container(
                            content=ft.Column(
                                [_score_num, _score_lbl],
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=Spacing.XS, tight=True,
                            ),
                            width=180, height=180,
                            alignment=ft.Alignment.CENTER,
                        ),
                    ],
                    width=180, height=180,
                ),
                ft.VerticalDivider(width=1, color=theme_colors.get("border_subtle")),
                ft.Container(
                    ft.Column(
                        [
                            ft.Text(t("focus.current_session", prefs), size=Typography.TEXT_SM,
                                    color=theme_colors.get("text_tertiary")),
                            _session_val,
                            ft.Container(height=Spacing.SM),
                            ft.Text(t("focus.idle_for", prefs), size=Typography.TEXT_SM,
                                    color=theme_colors.get("text_tertiary")),
                            _idle_val,
                        ],
                        spacing=Spacing.XS, tight=True,
                    ),
                    expand=True,
                    padding=ft.padding.only(left=Spacing.LG),
                ),
            ],
            spacing=Spacing.LG,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=Spacing.XL,
        accent_color=accent,
        prefs=prefs,
    )

    stat_row = ft.Row(
        [
            _stat_card(_ks_val,  ft.Icons.KEYBOARD_OUTLINED, theme_colors.get("accent_primary"), "focus.keystrokes"),
            _stat_card(_cl_val,  ft.Icons.ADS_CLICK,         theme_colors.get("accent_error"), "focus.clicks"),
            _stat_card(_md_val,  ft.Icons.OPEN_WITH,         theme_colors.get("accent_secondary"), "focus.mouse_travel"),
            _stat_card(_kpm_val, ft.Icons.SPEED,             theme_colors.get("accent_warning"), "focus.keys_min"),
        ],
        spacing=Spacing.SM,
    )

    chart_container = create_card(
        content=ft.Column(
            [
                ft.Row(_bar_cols, spacing=Spacing.XS, expand=True),
                ft.Container(height=Spacing.XS),
                ft.Row(
                    [
                        ft.Text("60m", size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
                        ft.Container(expand=True),
                        ft.Text("30m", size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
                        ft.Container(expand=True),
                        ft.Text(t("focus.chart.now", prefs), size=Typography.TEXT_XS,
                                color=theme_colors.get("text_secondary")),
                    ]
                ),
            ],
            spacing=Spacing.XS, tight=True,
        ),
        padding=Spacing.LG,
        accent_color=accent,
        prefs=prefs,
    )

    sessions_card = create_card(
        content=_sessions_col,
        padding=Spacing.MD,
        accent_color=accent,
        prefs=prefs,
    )

    app_card = create_card(
        content=_app_col,
        padding=Spacing.MD,
        accent_color=accent,
        prefs=prefs,
    )

    tips_card = create_card(
        content=_tips_col,
        padding=Spacing.LG,
        accent_color=accent,
        prefs=prefs,
    )
    tips_card.bgcolor = ft.Colors.with_opacity(0.05, accent)

    # Enhanced historical stats section
    def _create_session_card(session: dict) -> ft.Container:
        """Create a simplified session card for focus history."""
        session_date = session.get("created_at", "")
        focus_score = session.get("focus_score", 0)
        session_sec = session.get("session_sec", 0)

        # Format date to be more user-friendly
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(session_date.replace('Z', '+00:00'))
            date_str = dt.strftime("%b %d at %H:%M")
        except:
            date_str = t("focus.recent_session", prefs)

        # Focus score color and label
        if focus_score >= 75:
            score_color = theme_colors.get("accent_secondary")
            score_label = "🎯 Excellent"
        elif focus_score >= 45:
            score_color = theme_colors.get("accent_warning")
            score_label = "👍 Good"
        else:
            score_color = theme_colors.get("accent_error")
            score_label = "⚠️ Needs Focus"

        return ft.Container(
            content=ft.Row([
                ft.Column([
                    ft.Text(date_str, size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
                    ft.Text(f"{_fmt_duration(session_sec)}", size=Typography.TEXT_SM,
                           color=theme_colors.get("text_primary"), weight=Typography.WEIGHT_MEDIUM),
                ], spacing=Spacing.XS, tight=True),
                ft.Column([
                    ft.Text(score_label, size=Typography.TEXT_XS, color=score_color,
                           weight=Typography.WEIGHT_MEDIUM),
                    ft.Text(f"Score: {focus_score}", size=Typography.TEXT_XS,
                           color=theme_colors.get("text_tertiary")),
                ], spacing=Spacing.XS, tight=True, horizontal_alignment=ft.CrossAxisAlignment.END),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            padding=ft.padding.symmetric(horizontal=Spacing.SM, vertical=Spacing.XS),
            bgcolor=ft.Colors.with_opacity(0.03, theme_colors.get("background_secondary")),
            border_radius=BorderRadius.SM,
            border=ft.border.all(1, ft.Colors.with_opacity(0.1, theme_colors.get("border_subtle"))),
        )
    
    # Build session cards
    session_cards = []
    for session in historical_sessions[:5]:  # Show last 5 sessions
        session_cards.append(_create_session_card(session))
    
    # Calculate focus trends and insights
    def _calculate_focus_insights(sessions: list) -> dict:
        """Calculate insights from focus sessions."""
        if not sessions:
            return {
                "trend": "no_data",
                "trend_color": theme_colors.get("text_tertiary"),
                "trend_icon": ft.Icons.INFO_OUTLINED,
                "best_session": None,
                "productivity_score": 0,
                "consistency": 0,
                "recommendation": "Start tracking your focus sessions to see insights"
            }

        # Calculate trend (last 3 vs previous sessions)
        recent_avg = sum(s.get("focus_score", 0) for s in sessions[:3]) / min(3, len(sessions))
        if len(sessions) > 3:
            previous_avg = sum(s.get("focus_score", 0) for s in sessions[3:6]) / min(3, len(sessions) - 3)
            if recent_avg > previous_avg + 5:
                trend = "improving"
                trend_color = theme_colors.get("accent_secondary")
                trend_icon = ft.Icons.TRENDING_UP_OUTLINED
            elif recent_avg < previous_avg - 5:
                trend = "declining"
                trend_color = theme_colors.get("accent_error")
                trend_icon = ft.Icons.TRENDING_DOWN_OUTLINED
            else:
                trend = "stable"
                trend_color = theme_colors.get("accent_warning")
                trend_icon = ft.Icons.TRENDING_FLAT_OUTLINED
        else:
            trend = "insufficient_data"
            trend_color = theme_colors.get("text_tertiary")
            trend_icon = ft.Icons.INFO_OUTLINED
        
        # Find best session
        best_session = max(sessions, key=lambda s: s.get("focus_score", 0))
        
        # Calculate productivity score (0-100)
        avg_score = sum(s.get("focus_score", 0) for s in sessions) / len(sessions)
        productivity_score = min(100, int(avg_score * 1.2))  # Scale to 0-100
        
        # Calculate consistency (standard deviation)
        if len(sessions) > 1:
            variance = sum((s.get("focus_score", 0) - avg_score) ** 2 for s in sessions) / len(sessions)
            std_dev = variance ** 0.5
            consistency = max(0, 100 - int(std_dev * 2))  # Lower std dev = higher consistency
        else:
            consistency = 100
        
        # Generate recommendation
        if productivity_score >= 80:
            recommendation = "Excellent focus! Keep up the great work."
        elif productivity_score >= 60:
            recommendation = "Good focus levels. Try to minimize distractions."
        elif productivity_score >= 40:
            recommendation = "Consider taking regular breaks to maintain focus."
        else:
            recommendation = "Try the Pomodoro technique to improve focus."
        
        return {
            "trend": trend,
            "trend_color": trend_color,
            "trend_icon": trend_icon,
            "best_session": best_session,
            "productivity_score": productivity_score,
            "consistency": consistency,
            "recommendation": recommendation
        }
    
    insights = _calculate_focus_insights(historical_sessions)
    
    # Enhanced historical stats section with better layout
    historical_stats_card = create_card(
        content=ft.Column([
            ft.Text(t("focus.historical_stats", prefs), size=Typography.TEXT_BASE,
                    color=theme_colors.get("text_secondary"), weight=Typography.WEIGHT_SEMI_BOLD),
            ft.Container(height=Spacing.SM),
            # Main stats row
            ft.Row([
                ft.Column([
                    ft.Text(str(historical_stats.get("session_count", 0)),
                           size=Typography.TEXT_2XL, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary")),
                    ft.Text(t("focus.sessions", prefs), size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
                ], spacing=Spacing.XS, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Column([
                    ft.Text(_fmt_duration(historical_stats.get("total_session_sec", 0)),
                           size=Typography.TEXT_2XL, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary")),
                    ft.Text(t("focus.total_time", prefs), size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
                ], spacing=Spacing.XS, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Column([
                    ft.Text(f"{historical_stats.get('avg_focus_score', 0)}",
                           size=Typography.TEXT_2XL, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary")),
                    ft.Text(t("focus.avg_focus", prefs), size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
                ], spacing=Spacing.XS, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            ], spacing=Spacing.LG, alignment=ft.MainAxisAlignment.SPACE_AROUND),
            ft.Container(height=Spacing.MD),
            # Simple insights section
            ft.Row([
                ft.Column([
                    ft.Icon(insights["trend_icon"], size=14, color=insights["trend_color"]),
                    ft.Text(insights["trend"].replace("_", " ").title() if insights["trend"] != "no_data" else t("focus.no_data", prefs),
                           size=Typography.TEXT_XS, color=insights["trend_color"], weight=Typography.WEIGHT_MEDIUM),
                ], spacing=Spacing.XS, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Column([
                    ft.Text(f"{insights['productivity_score']}%",
                           size=Typography.TEXT_XS, color=theme_colors.get("text_primary"), weight=Typography.WEIGHT_MEDIUM),
                    ft.Text(t("focus.productivity", prefs), size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
                ], spacing=Spacing.XS, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Column([
                    ft.Text(f"{insights['consistency']}%",
                           size=Typography.TEXT_XS, color=theme_colors.get("text_primary"), weight=Typography.WEIGHT_MEDIUM),
                    ft.Text(t("focus.consistency", prefs), size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
                ], spacing=Spacing.XS, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            ], spacing=Spacing.MD, alignment=ft.MainAxisAlignment.SPACE_AROUND),
            ft.Container(height=Spacing.MD),
            # Recommendation
            ft.Container(
                ft.Column([
                    ft.Text("💡 " + insights["recommendation"], size=Typography.TEXT_XS,
                           color=theme_colors.get("text_primary")),
                ], spacing=Spacing.XS, tight=True),
                bgcolor=ft.Colors.with_opacity(0.05, theme_colors.get("accent_warning")),
                border_radius=BorderRadius.SM,
                padding=Spacing.SM,
            ),
            ft.Container(height=Spacing.MD),
            # Recent sessions (simplified)
            ft.Text(t("focus.recent_focus_sessions", prefs), size=Typography.TEXT_SM,
                    color=theme_colors.get("text_secondary"), weight=Typography.WEIGHT_SEMI_BOLD),
            ft.Container(height=Spacing.XS),
            ft.Column(session_cards[:3], spacing=Spacing.XS) if session_cards else
            ft.Text(t("focus.no_sessions_yet", prefs), size=Typography.TEXT_XS,
                   color=theme_colors.get("text_tertiary"), italic=True),
        ], spacing=Spacing.SM, tight=True),
        padding=Spacing.LG,
        accent_color=accent,
        prefs=prefs,
    )

    # Modern final layout
    column = ft.Column(
        [
            header,
            tracking_badge,
            ft.Container(height=Spacing.LG),
            score_row,
            ft.Container(height=Spacing.LG),
            stat_row,
            ft.Container(height=Spacing.LG),
            create_section_header(t("focus.pattern", prefs), t("focus.pattern_sub", prefs), accent, prefs),
            ft.Container(height=Spacing.SM),
            chart_container,
            ft.Container(height=Spacing.LG),
            ft.Row(
                [
                    ft.Column(
                        [create_section_header(t("focus.recent_sessions", prefs), t("focus.recent_sessions_sub", prefs), accent, prefs),
                         ft.Container(height=Spacing.SM),
                         sessions_card],
                        expand=True, spacing=0,
                    ),
                    ft.Container(width=Spacing.MD),
                    ft.Column(
                        [create_section_header(t("focus.app_activity", prefs), t("focus.app_activity_sub", prefs), accent, prefs),
                         ft.Container(height=Spacing.SM),
                         app_card],
                        expand=True, spacing=0,
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            ft.Container(height=Spacing.LG),
            historical_stats_card if historical_stats else None,
            ft.Container(height=Spacing.LG),
            create_section_header(t("focus.personalized_tips", prefs), t("focus.personalized_tips_sub", prefs), accent, prefs),
            ft.Container(height=Spacing.SM),
            tips_card,
            ft.Container(height=Spacing.XL),
        ],
        spacing=Spacing.SM,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

    # ── Populate initial data ─────────────────────────────────────────────────
    def _populate(s: dict):
        """Push snapshot `s` into all refs and call .update() on each."""
        score = s["focus_score"]
        color = _score_color(score)

        # Badge
        _badge_dot.bgcolor  = "#43C6AC" if s["tracking_ok"] else "#FF6B6B"
        _badge_text.value   = t("focus.tracking_active" if s["tracking_ok"]
                                else "focus.tracking_unavailable", prefs)

        # Ring
        _ring_img.src       = _ring_svg(score)
        _score_num.value    = str(score)
        _score_lbl.value    = _score_label(score, prefs)
        _score_lbl.color    = color

        # Session / idle
        _session_val.value  = _fmt_duration(s["session_sec"])
        _idle_val.value     = _fmt_duration(s["idle_sec"])
        _idle_val.color     = color

        # Stat cards
        kpm = s["keystrokes"] / max(1, s["session_sec"] / 60)
        _ks_val.value   = str(s["keystrokes"])
        _cl_val.value   = str(s["clicks"])
        _md_val.value   = _fmt_dist(s["mouse_dist_px"])
        _kpm_val.value  = f"{kpm:.0f}"

        # Chart bars
        agg     = _agg_buckets(s["buckets"], SLOTS)
        max_val = max(agg) if any(a > 0 for a in agg) else 1
        for i, val in enumerate(agg):
            ratio  = val / max_val
            bar_h  = max(3, int(ratio * CHART_H))
            is_now = i == SLOTS - 1
            bc     = accent if is_now else ft.Colors.with_opacity(0.3 + ratio * 0.4, accent)
            _bar_containers[i].height = bar_h
            _bar_containers[i].bgcolor = bc

        # Sessions
        _sessions_col.controls.clear()
        sessions = s["focus_sessions"]
        if not sessions:
            _sessions_col.controls.append(
                ft.Container(
                    ft.Text(t("focus.no_sessions", prefs), size=fs - 2,
                            color=ft.Colors.with_opacity(0.35, theme_colors.get("text_primary")), italic=True),
                    padding=ft.padding.symmetric(horizontal=16, vertical=14),
                )
            )
        else:
            for sess in reversed(sessions[-5:]):
                mins      = sess.duration_min
                sc        = _score_color(min(100, int(mins * 4)))
                start_str = time.strftime("%H:%M", time.localtime(sess.start))
                end_str   = time.strftime("%H:%M", time.localtime(sess.end))
                _sessions_col.controls.append(
                    ft.Container(
                        ft.Column(
                            [
                                ft.Row([
                                    ft.Text(f"{start_str} – {end_str}", size=fs - 2,
                                            color=theme_colors.get("text_primary"), expand=True),
                                    ft.Text(f"{mins:.0f} min", size=fs - 2,
                                            color=sc, weight=ft.FontWeight.W_600),
                                ]),
                                ft.Container(
                                    ft.Container(bgcolor=sc, border_radius=3, expand=True),
                                    bgcolor=ft.Colors.with_opacity(0.08, theme_colors.get("text_primary")),
                                    border_radius=3, height=4,
                                ),
                            ],
                            spacing=6, tight=True,
                        ),
                        padding=ft.padding.symmetric(horizontal=16, vertical=10),
                        border=ft.border.only(
                            bottom=ft.BorderSide(1, ft.Colors.with_opacity(0.06, theme_colors.get("text_primary")))
                        ),
                    )
                )

        # App times
        _app_col.controls.clear()
        app_times = s["app_times"]
        if not app_times:
            _app_col.controls.append(
                ft.Container(
                    ft.Text(t("focus.no_apps", prefs), size=fs - 2,
                            color=ft.Colors.with_opacity(0.3, theme_colors.get("text_primary")), italic=True),
                    padding=ft.padding.symmetric(horizontal=16, vertical=12),
                )
            )
        else:
            sorted_apps = sorted(app_times.items(), key=lambda x: x[1], reverse=True)[:6]
            total = sum(v for _, v in sorted_apps) or 1
            app_colors = ["#6C63FF","#43C6AC","#F9A825","#FF6B6B","#EC407A","#29B6F6"]
            for i, (app, secs) in enumerate(sorted_apps):
                pct = secs / total
                c   = app_colors[i % len(app_colors)]
                _app_col.controls.append(
                    ft.Container(
                        ft.Row([
                            ft.Container(bgcolor=c, width=8, height=8, border_radius=4),
                            ft.Text(app, size=fs - 2, color=theme_colors.get("text_primary"), expand=True),
                            ft.Text(_fmt_duration(secs), size=fs - 3,
                                    color=ft.Colors.with_opacity(0.5, theme_colors.get("text_primary"))),
                            ft.Text(f"{pct*100:.0f}%", size=fs - 3,
                                    color=ft.Colors.with_opacity(0.4, theme_colors.get("text_primary")),
                                    width=34, text_align=ft.TextAlign.RIGHT),
                        ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=ft.padding.symmetric(horizontal=16, vertical=10),
                        border=ft.border.only(
                            bottom=ft.BorderSide(1, ft.Colors.with_opacity(0.06, theme_colors.get("text_primary")))
                        ),
                    )
                )

        # Tips
        _tips_col.controls.clear()
        for tip in _tips(s, prefs):
            _tips_col.controls.append(
                ft.Row([
                    ft.Icon(ft.Icons.LIGHTBULB_OUTLINE, size=14, color=accent),
                    ft.Text(tip, size=fs - 2,
                            color=ft.Colors.with_opacity(0.75, theme_colors.get("text_primary")), expand=True),
                ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.START)
            )

    _populate(snap)

    # ── Updater returned to main.py ───────────────────────────────────────────
    def update_fn():
        """Called by the refresh loop in main.py — pulls fresh data and patches refs."""
        s = trk.tracker.snapshot() if trk.tracker else _empty_snap()
        _populate(s)
        # Batch-update all mutable refs
        for ctrl in [
            _badge_dot, _badge_text,
            _ring_img, _score_num, _score_lbl,
            _session_val, _idle_val,
            _ks_val, _cl_val, _md_val, _kpm_val,
            _sessions_col, _app_col, _tips_col,
            *_bar_containers,
        ]:
            try:
                ctrl.update()
            except Exception:
                pass

    return column, update_fn