"""
pages/learn.py — Microlearning screen with modern design.
Enhanced visual hierarchy and improved user experience.

A 3-step wizard collects:
  1. Category  (productivity / mindset / tech / finance / health / creativity)
  2. Goal      (focus / habits / skills / calm)
  3. Daily time (5 / 15 / 30 / 60 min)

Then a matching algorithm picks the best short book from BOOK_CATALOG
and renders a rich book card with key ideas, a daily plan, and chapters.
"""

import flet as ft
from i18n import t
import progress as prog
from reader import open_reader
from ui_system import (
    Colors, Spacing, Typography, BorderRadius, Shadows,
    Animations, create_card, create_button, create_section_header,
    get_accent_color, get_font_size
)
from theme import get_theme_for_prefs


# ─────────────────────────────────────────────────────────────────────────────
#  Book catalog
# ─────────────────────────────────────────────────────────────────────────────

BOOK_CATALOG = [
    {
        "id": "deep_work",
        "title": "Deep Work",
        "author": "Cal Newport",
        "pages": 296,
        "color": "#6C63FF",
        "icon": ft.Icons.PSYCHOLOGY_OUTLINED,
        "tags": {"productivity", "focus", "skills"},
        "why_en": "Teaches you to cultivate distraction-free concentration—the exact skill FocusTwin helps you build.",
        "why_ro": "Te învață să cultivi concentrarea fără distracții — exact ce FocusTwin te ajută să construiești.",
        "ideas_en": [
            "Deep work is the ability to focus without distraction on cognitively demanding tasks.",
            "Shallow work is non-cognitively demanding, logistical-style tasks performed while distracted.",
            "The ability to do deep work is becoming rare and valuable simultaneously.",
        ],
        "ideas_ro": [
            "Munca profundă este capacitatea de a te concentra fără distracție pe sarcini cognitive.",
            "Munca superficială este sarcini logistice realizate în timp ce ești distras.",
            "Capacitatea de muncă profundă devine din ce în ce mai rară și mai valoroasă.",
        ],
        "chapters": ["Deep Work Is Valuable", "Deep Work Is Rare", "Deep Work Is Meaningful",
                     "Work Deeply", "Embrace Boredom", "Quit Social Media", "Drain the Shallows"],
    },
    {
        "id": "atomic_habits",
        "title": "Atomic Habits",
        "author": "James Clear",
        "pages": 320,
        "color": "#43C6AC",
        "icon": ft.Icons.LOOP,
        "tags": {"habits", "productivity", "mindset", "health"},
        "why_en": "Small, consistent changes compound into remarkable results — ideal for building a focus routine.",
        "why_ro": "Schimbările mici și consistente se transformă în rezultate remarcabile — ideal pentru rutina de focus.",
        "ideas_en": [
            "Habits are the compound interest of self-improvement.",
            "The 4 laws of behaviour change: make it obvious, attractive, easy, and satisfying.",
            "Identity-based habits are more durable than outcome-based habits.",
        ],
        "ideas_ro": [
            "Obiceiurile sunt dobânda compusă a auto-îmbunătățirii.",
            "Cele 4 legi ale schimbării comportamentului: evident, atractiv, ușor, satisfăcător.",
            "Obiceiurile bazate pe identitate sunt mai durabile decât cele bazate pe obiective.",
        ],
        "chapters": ["The Surprising Power of Atomic Habits", "Identity-Based Habits",
                     "The 4 Laws", "Make It Obvious", "Make It Attractive",
                     "Make It Easy", "Make It Satisfying"],
    },
    {
        "id": "thinking_fast_slow",
        "title": "Thinking, Fast and Slow",
        "author": "Daniel Kahneman",
        "pages": 499,
        "color": "#F9A825",
        "icon": ft.Icons.LIGHTBULB_OUTLINE,
        "tags": {"mindset", "skills", "focus"},
        "why_en": "Understanding System 1 vs System 2 thinking helps you recognise when you are in reactive vs focused mode.",
        "why_ro": "Înțelegerea gândirii Sistema 1 vs 2 te ajută să recunoști când ești în modul reactiv vs concentrat.",
        "ideas_en": [
            "System 1 is fast, automatic, and emotional; System 2 is slow, deliberate, and logical.",
            "Cognitive biases are systematic errors in thinking that affect our decisions.",
            "Overconfidence is the most dangerous bias in high-stakes decisions.",
        ],
        "ideas_ro": [
            "Sistema 1 este rapidă, automată și emoțională; Sistema 2 este lentă și deliberată.",
            "Biasurile cognitive sunt erori sistematice care ne afectează deciziile.",
            "Supraîncrederea este cel mai periculos bias în deciziile cu mize mari.",
        ],
        "chapters": ["Two Systems", "Attention and Effort", "The Lazy Controller",
                     "The Associative Machine", "Heuristics and Biases",
                     "Overconfidence", "Two Selves"],
    },
    {
        "id": "psychology_money",
        "title": "The Psychology of Money",
        "author": "Morgan Housel",
        "pages": 256,
        "color": "#FF6B6B",
        "icon": ft.Icons.ACCOUNT_BALANCE_OUTLINED,
        "tags": {"finance", "mindset", "habits"},
        "why_en": "Financial behaviour is driven more by psychology than maths — a short and powerful read.",
        "why_ro": "Comportamentul financiar este condus mai mult de psihologie decât de matematică.",
        "ideas_en": [
            "Wealth is what you don't spend — financial success is about behaviour, not intelligence.",
            "Tail events (rare outcomes) drive the majority of results in investing.",
            "Enough is the most powerful word in personal finance.",
        ],
        "ideas_ro": [
            "Averea este ceea ce nu cheltuiești — succesul financiar ține de comportament.",
            "Evenimentele de coadă (rare) conduc majoritatea rezultatelor în investiții.",
            "«Suficient» este cel mai puternic cuvânt în finanțele personale.",
        ],
        "chapters": ["No One's Crazy", "Luck & Risk", "Never Enough",
                     "Compounding", "Getting Wealthy vs Staying Wealthy",
                     "Tails, You Win", "Freedom"],
    },
    {
        "id": "why_we_sleep",
        "title": "Why We Sleep",
        "author": "Matthew Walker",
        "pages": 368,
        "color": "#29B6F6",
        "icon": ft.Icons.BEDTIME_OUTLINED,
        "tags": {"health", "habits", "focus"},
        "why_en": "Sleep is the single most effective thing you can do to reset your brain and boost focus.",
        "why_ro": "Somnul este cel mai eficient lucru pe care îl poți face pentru a-ți reseta creierul și a crește focusul.",
        "ideas_en": [
            "Sleep deprivation impairs cognition as severely as being legally drunk.",
            "REM sleep consolidates emotional memories and fosters creativity.",
            "A consistent sleep schedule is more important than total hours.",
        ],
        "ideas_ro": [
            "Privarea de somn afectează cogniția la fel de sever ca intoxicația alcoolică.",
            "Somnul REM consolidează memoriile emoționale și favorizează creativitatea.",
            "Un program de somn consistent este mai important decât numărul total de ore.",
        ],
        "chapters": ["To Sleep", "Caffeine, Jet Lag, and Melatonin",
                     "How and Why We Dream", "REM-Sleep Creativity",
                     "Sleep Deprivation and the Brain", "A New Vision for Sleep"],
    },
    {
        "id": "steal_like_artist",
        "title": "Steal Like an Artist",
        "author": "Austin Kleon",
        "pages": 160,
        "color": "#EC407A",
        "icon": ft.Icons.BRUSH_OUTLINED,
        "tags": {"creativity", "mindset", "skills"},
        "why_en": "A short, energising read on embracing influences and shipping creative work without fear.",
        "why_ro": "O lectură scurtă și energizantă despre a îmbrățișa influențele și a crea fără frică.",
        "ideas_en": [
            "All creative work builds on what came before — steal ideas, then make them your own.",
            "Creativity is about connections: the wider you read, the more you can combine.",
            "Share your work early and often — the internet rewards those who show up.",
        ],
        "ideas_ro": [
            "Orice muncă creativă se bazează pe ce a existat înainte — fură ideile, fă-le ale tale.",
            "Creativitatea ține de conexiuni: cu cât citești mai mult, cu atât poți combina mai mult.",
            "Împărtășește-ți munca devreme și des — internetul recompensează cei care apar.",
        ],
        "chapters": ["Steal Like an Artist", "Don't Wait Until You Know Who You Are",
                     "Write the Book You Want to Read", "Use Your Hands",
                     "Side Projects and Hobbies", "The Secret: Do Good Work",
                     "Geography Is No Longer Our Master", "Be Nice", "Be Boring", "Creativity Is Subtraction"],
    },
    {
        "id": "4hour_workweek",
        "title": "The 4-Hour Workweek",
        "author": "Tim Ferriss",
        "pages": 308,
        "color": "#9CCC65",
        "icon": ft.Icons.ACCESS_TIME_OUTLINED,
        "tags": {"productivity", "skills", "calm"},
        "why_en": "Challenges conventional productivity wisdom and offers frameworks for working smarter, not harder.",
        "why_ro": "Contestă înțelepciunea convențională despre productivitate și oferă cadre pentru a lucra mai inteligent.",
        "ideas_en": [
            "The 80/20 principle: 20% of causes produce 80% of results.",
            "Elimination before optimisation — stop doing unnecessary work first.",
            "Fear-setting: define your worst case, then plan for it to reduce anxiety.",
        ],
        "ideas_ro": [
            "Principiul 80/20: 20% din cauze produc 80% din rezultate.",
            "Eliminare înainte de optimizare — nu mai face mai întâi munca inutilă.",
            "Fear-setting: definește cel mai rău scenariu, planifică-l pentru a reduce anxietatea.",
        ],
        "chapters": ["D is for Definition", "E is for Elimination",
                     "A is for Automation", "L is for Liberation",
                     "Filling the Void", "The Top 13 Mistakes"],
    },
    {
        "id": "man_search_meaning",
        "title": "Man's Search for Meaning",
        "author": "Viktor Frankl",
        "pages": 200,
        "color": "#78909C",
        "icon": ft.Icons.SELF_IMPROVEMENT,
        "tags": {"mindset", "calm", "health"},
        "why_en": "A profound short book on finding purpose — powerful when stress and distraction threaten your focus.",
        "why_ro": "O carte scurtă profundă despre găsirea scopului — puternică când stresul îți amenință focusul.",
        "ideas_en": [
            "Meaning can be found in suffering, work, and love — even in the most extreme circumstances.",
            "Between stimulus and response, there is space — in that space lies our freedom to choose.",
            "Those who have a «why» to live can endure almost any «how».",
        ],
        "ideas_ro": [
            "Sensul poate fi găsit în suferință, muncă și dragoste — chiar și în circumstanțe extreme.",
            "Între stimul și răspuns există un spațiu — în acel spațiu constă libertatea noastră.",
            "Cei care au un «de ce» să trăiască pot suporta aproape orice «cum».",
        ],
        "chapters": ["Experiences in a Concentration Camp",
                     "Logotherapy in a Nutshell",
                     "The Case for Tragic Optimism"],
    },
]


# ─────────────────────────────────────────────────────────────────────────────
#  Matching algorithm
# ─────────────────────────────────────────────────────────────────────────────

_CATEGORY_TAGS = {
    "productivity": {"productivity"},
    "mindset":      {"mindset"},
    "tech":         {"skills", "productivity"},
    "finance":      {"finance"},
    "health":       {"health"},
    "creativity":   {"creativity"},
}

_GOAL_TAGS = {
    "focus":   {"focus"},
    "habits":  {"habits"},
    "skills":  {"skills"},
    "calm":    {"calm", "health"},
}

_TIME_MAX_PAGES = {
    "5":  200,
    "15": 320,
    "30": 400,
    "60": 999,
}


def _match_book(category: str, goal: str, time_key: str) -> dict:
    cat_tags  = _CATEGORY_TAGS.get(category, set())
    goal_tags = _GOAL_TAGS.get(goal, set())
    max_pages = _TIME_MAX_PAGES.get(time_key, 999)

    def score(book: dict) -> int:
        s  = len(book["tags"] & cat_tags) * 3
        s += len(book["tags"] & goal_tags) * 2
        if book["pages"] <= max_pages:
            s += 1
        return s

    ranked = sorted(BOOK_CATALOG, key=score, reverse=True)
    return ranked[0]


# ─────────────────────────────────────────────────────────────────────────────
#  Page builder
# ─────────────────────────────────────────────────────────────────────────────

def build_learn(prefs: dict, flet_page: ft.Page) -> ft.Column:
    accent = get_accent_color(prefs)
    fs = get_font_size(prefs)
    lang   = prefs.get("language", "en")
    theme_colors = get_theme_for_prefs(prefs)

    # ── Wizard state ─────────────────────────────────────────────────────────
    state = {"step": 0, "category": None, "goal": None, "time": None}

    # ── Content placeholder (we swap wizard steps inside) ────────────────────
    wizard_area = ft.Column(spacing=0, expand=True)

    # ── Helper: build a modern choice chip ──────────────────────────────────────
    def _chip(label: str, value: str, icon, on_select, sel_color: str) -> ft.Container:
        def _click(e):
            on_select(value)

        card = create_card(
            content=ft.Row(
                [
                    ft.Icon(icon, size=16, color=sel_color),
                    ft.Text(label, size=Typography.TEXT_BASE, color=theme_colors.get("text_primary")),
                ],
                spacing=Spacing.SM,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.padding.symmetric(horizontal=Spacing.LG, vertical=Spacing.MD),
            accent_color=accent,
            prefs=prefs,
        )
        card.on_click = _click
        return card

    def _question_step(prompt: str, chips: list, progress: float) -> ft.Column:
        return ft.Column(
            [
                # Modern progress bar
                create_card(
                    content=ft.Container(
                        ft.Container(
                            bgcolor=accent,
                            border_radius=BorderRadius.XS,
                            height=4,
                            width=int(progress * 520),  # 520 ≈ content width
                        ),
                    ),
                    padding=ft.padding.symmetric(horizontal=0, vertical=Spacing.XS),
                    hover_effect=False,
                    prefs=prefs,
                ),
                ft.Container(height=Spacing.LG),
                ft.Text(prompt, size=Typography.TEXT_XL, weight=Typography.WEIGHT_BOLD, color=theme_colors.get("text_primary")),
                ft.Container(height=Spacing.MD),
                ft.Column(chips, spacing=Spacing.SM),
            ],
            spacing=4,
            expand=True,
        )

    # ── Step builders ─────────────────────────────────────────────────────────

    def show_step1():
        state["step"] = 0
        opts = [
            ("productivity", ft.Icons.TRENDING_UP,      accent),
            ("mindset",      ft.Icons.PSYCHOLOGY_OUTLINED, "#F9A825"),
            ("tech",         ft.Icons.CODE_OUTLINED,    "#29B6F6"),
            ("finance",      ft.Icons.ACCOUNT_BALANCE_OUTLINED, "#43C6AC"),
            ("health",       ft.Icons.FAVORITE_BORDER,  "#FF6B6B"),
            ("creativity",   ft.Icons.BRUSH_OUTLINED,   "#EC407A"),
        ]
        chips = [
            _chip(t(f"learn.q1.opt.{k}", prefs), k, ic, _on_category, c)
            for k, ic, c in opts
        ]
        wizard_area.controls.clear()
        wizard_area.controls.append(
            _question_step(t("learn.q1.prompt", prefs), chips, 0.33)
        )
        try:
            wizard_area.update()
        except Exception:
            pass

    def _on_category(val: str):
        state["category"] = val
        show_step2()

    def show_step2():
        state["step"] = 1
        opts = [
            ("focus",  ft.Icons.CENTER_FOCUS_STRONG_OUTLINED, accent),
            ("habits", ft.Icons.LOOP,                         "#43C6AC"),
            ("skills", ft.Icons.SCHOOL_OUTLINED,              "#F9A825"),
            ("calm",   ft.Icons.SELF_IMPROVEMENT,             "#9CCC65"),
        ]
        chips = [
            _chip(t(f"learn.q2.opt.{k}", prefs), k, ic, _on_goal, c)
            for k, ic, c in opts
        ]

        def _back(e):
            show_step1()

        wizard_area.controls.clear()
        wizard_area.controls.append(
            ft.Column(
                [
                    ft.Container(
                        ft.Text(t("learn.btn.back", prefs), size=fs - 2,
                                color=ft.Colors.with_opacity(0.5, theme_colors.get("text_primary"))),
                        on_click=_back,
                        ink=True,
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=4, vertical=4),
                    ),
                    _question_step(t("learn.q2.prompt", prefs), chips, 0.66),
                ],
                spacing=8, expand=True,
            )
        )
        try:
            wizard_area.update()
        except Exception:
            pass

    def _on_goal(val: str):
        state["goal"] = val
        show_step3()

    def show_step3():
        state["step"] = 2
        opts = [
            ("5",  ft.Icons.COFFEE_OUTLINED,           "#FF6B6B"),
            ("15", ft.Icons.DIRECTIONS_WALK_OUTLINED,   "#F9A825"),
            ("30", ft.Icons.MENU_BOOK_OUTLINED,         accent),
            ("60", ft.Icons.LOCAL_LIBRARY_OUTLINED,     "#43C6AC"),
        ]
        chips = [
            _chip(t(f"learn.q3.opt.{k}", prefs), k, ic, _on_time, c)
            for k, ic, c in opts
        ]

        def _back(e):
            show_step2()

        wizard_area.controls.clear()
        wizard_area.controls.append(
            ft.Column(
                [
                    ft.Container(
                        ft.Text(t("learn.btn.back", prefs), size=fs - 2,
                                color=ft.Colors.with_opacity(0.5, theme_colors.get("text_primary"))),
                        on_click=_back,
                        ink=True,
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=4, vertical=4),
                    ),
                    _question_step(t("learn.q3.prompt", prefs), chips, 1.0),
                ],
                spacing=8, expand=True,
            )
        )
        try:
            wizard_area.update()
        except Exception:
            pass

    def _on_time(val: str):
        state["time"] = val
        show_result()

    def show_result():
        book     = _match_book(state["category"], state["goal"], state["time"])
        time_min = int(state["time"])
        pages    = book["pages"]
        days     = max(1, pages // max(1, time_min // 2))

        ideas    = book["ideas_ro"] if lang == "ro" else book["ideas_en"]
        why      = book["why_ro"]   if lang == "ro" else book["why_en"]

        # Daily plan
        chapters_per_day = max(1, len(book["chapters"]) // max(1, days // 7))
        plan_text = (
            f"{time_min} min/day  ·  ~{days} days  ·  ~{chapters_per_day} chapter(s)/day"
            if lang == "en" else
            f"{time_min} min/zi  ·  ~{days} zile  ·  ~{chapters_per_day} capitol(e)/zi"
        )

        def _restart(e):
            show_step1()

        # ── Book card ─────────────────────────────────────────────────────────
        header_bar = ft.Container(
            ft.Row(
                [
                    ft.Container(
                        ft.Icon(book["icon"], size=28, color=ft.Colors.WHITE),
                        bgcolor=book["color"],
                        border_radius=14,
                        width=56, height=56,
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Column(
                        [
                            ft.Text(book["title"], size=fs + 6,
                                    weight=ft.FontWeight.W_800, color=theme_colors.get("text_primary")),
                            ft.Text(book["author"], size=fs - 1,
                                    color=ft.Colors.with_opacity(0.5, theme_colors.get("text_primary"))),
                            ft.Row([
                                ft.Container(
                                    ft.Text(
                                        f"{book['pages']} p",
                                        size=fs - 3, color=ft.Colors.WHITE,
                                    ),
                                    bgcolor=ft.Colors.with_opacity(0.15, book["color"]),
                                    border_radius=6, padding=ft.padding.symmetric(horizontal=8, vertical=3),
                                ),
                                ft.Container(
                                    ft.Text(
                                        f"{len(book['chapters'])} {t('learn.book.chapters', prefs)}",
                                        size=fs - 3, color=ft.Colors.WHITE,
                                    ),
                                    bgcolor=ft.Colors.with_opacity(0.1, theme_colors.get("text_primary")),
                                    border_radius=6, padding=ft.padding.symmetric(horizontal=8, vertical=3),
                                ),
                            ], spacing=6),
                        ],
                        spacing=4, tight=True, expand=True,
                    ),
                ],
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            bgcolor=ft.Colors.with_opacity(0.06, theme_colors.get("text_primary")),
            border_radius=16,
            padding=ft.padding.symmetric(horizontal=24, vertical=20),
            border=ft.border.all(1, ft.Colors.with_opacity(0.1, book["color"])),
        )

        why_box = ft.Container(
            ft.Column([
                ft.Text(t("learn.book.why", prefs).upper(), size=fs - 3,
                        weight=ft.FontWeight.W_700,
                        color=ft.Colors.with_opacity(0.35, theme_colors.get("text_primary"))),
                ft.Divider(height=6, color=ft.Colors.TRANSPARENT),
                ft.Text(why, size=fs - 1, color=ft.Colors.with_opacity(0.75, theme_colors.get("text_primary"))),
            ], spacing=2, tight=True),
            bgcolor=ft.Colors.with_opacity(0.04, book["color"]),
            border_radius=12,
            padding=ft.padding.symmetric(horizontal=20, vertical=16),
            border=ft.border.all(1, ft.Colors.with_opacity(0.12, book["color"])),
        )

        plan_box = create_card(
            content=ft.Row([
                ft.Icon(ft.Icons.EVENT_NOTE_OUTLINED, size=16, color=book["color"]),
                ft.Column([
                    ft.Text(t("learn.book.daily_plan", prefs), size=Typography.TEXT_XS,
                            color=theme_colors.get("text_tertiary")),
                    ft.Text(plan_text, size=Typography.TEXT_BASE, weight=Typography.WEIGHT_SEMI_BOLD, color=theme_colors.get("text_primary")),
                ], spacing=Spacing.XS, tight=True),
            ], spacing=Spacing.SM, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
            hover_effect=False,
            prefs=prefs,
        )

        ideas_col = ft.Column(
            [
                ft.Text(t("learn.book.key_ideas", prefs), size=Typography.TEXT_XL,
                        weight=Typography.WEIGHT_SEMI_BOLD, color=theme_colors.get("text_primary")),
                ft.Container(height=Spacing.SM),
            ] + [
                create_card(
                    content=ft.Row([
                        ft.Container(bgcolor=book["color"], width=3, border_radius=BorderRadius.XS,
                                     height=None, expand=False),
                        ft.Container(width=Spacing.SM),
                        ft.Text(idea, size=Typography.TEXT_SM,
                                color=theme_colors.get("text_tertiary"), expand=True),
                    ], vertical_alignment=ft.CrossAxisAlignment.START),
                    padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
                    hover_effect=False,
                    prefs=prefs,
                )
                for idea in ideas
            ],
            spacing=Spacing.XS, tight=True,
        )

        chapters_col = ft.Column(
            [
                ft.Text(t("learn.book.chapters", prefs), size=Typography.TEXT_XL,
                        weight=Typography.WEIGHT_SEMI_BOLD, color=theme_colors.get("text_primary")),
                ft.Container(height=Spacing.SM),
            ] + [
                create_card(
                    content=ft.Row([
                        ft.Text(f"{i+1:02d}", size=Typography.TEXT_XS, width=28,
                                color=theme_colors.get("text_tertiary")),
                        ft.Text(ch, size=Typography.TEXT_SM,
                                color=theme_colors.get("text_tertiary"), expand=True),
                    ], spacing=Spacing.SM),
                    padding=ft.padding.symmetric(horizontal=Spacing.MD, vertical=Spacing.SM),
                    hover_effect=False,
                    prefs=prefs,
                )
                for i, ch in enumerate(book["chapters"])
            ],
            spacing=Spacing.XS, tight=True,
        )

        # Progress indicator for already-started books
        book_prog = prog.get_book_progress(book["id"])
        saved_page = book_prog.get("page", 0)
        saved_total = book_prog.get("total", 0)
        saved_xp   = book_prog.get("xp", 0)
        has_progress = saved_total > 0 and saved_page > 0

        progress_badge = create_card(
            content=ft.Row([
                ft.Icon(ft.Icons.BOOKMARK_OUTLINED, size=12, color=book["color"]),
                ft.Text(
                    f"p.{saved_page + 1}/{saved_total}  ·  {saved_xp} XP"
                    if lang == "en" else
                    f"p.{saved_page + 1}/{saved_total}  ·  {saved_xp} XP",
                    size=Typography.TEXT_XS, color=theme_colors.get("text_tertiary")),
            ], spacing=Spacing.XS),
            padding=ft.padding.symmetric(horizontal=Spacing.SM, vertical=Spacing.XS),
            hover_effect=False,
            prefs=prefs,
        )
        progress_badge.visible = has_progress

        def _open_reader(e):
            open_reader(
                book      = book,
                prefs     = prefs,
                area      = wizard_area,
                on_back   = lambda: show_result(),
                flet_page = flet_page,
            )

        bottom_row = ft.Row(
            [
                ft.TextButton(
                    content=ft.Row([
                        ft.Icon(ft.Icons.REFRESH_OUTLINED, size=14, color=theme_colors.get("text_tertiary")),
                        ft.Text(
                            t("learn.btn.restart", prefs),
                            size=Typography.TEXT_SM,
                            color=theme_colors.get("text_tertiary"),
                            weight=Typography.WEIGHT_MEDIUM,
                        ),
                    ], spacing=Spacing.XS),
                    on_click=_restart,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=BorderRadius.SM),
                        padding=ft.padding.symmetric(horizontal=Spacing.SM, vertical=Spacing.XS),
                        overlay_color=ft.Colors.with_opacity(0.1, theme_colors.get("text_tertiary")),
                    ),
                ),
                ft.Container(expand=True),
                progress_badge,
                ft.Container(width=Spacing.SM),
                ft.ElevatedButton(
                    content=ft.Row([
                        ft.Icon(ft.Icons.MENU_BOOK_OUTLINED, size=16, color=ft.Colors.WHITE),
                        ft.Text(
                            t("learn.book.continue", prefs) if has_progress
                            else t("learn.book.start", prefs),
                            size=Typography.TEXT_BASE,
                            color=ft.Colors.WHITE,
                            weight=Typography.WEIGHT_SEMI_BOLD,
                        ),
                    ], spacing=Spacing.SM),
                    bgcolor=book["color"],
                    on_click=_open_reader,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=BorderRadius.SM),
                        padding=ft.padding.symmetric(horizontal=Spacing.LG, vertical=Spacing.MD),
                        elevation=3,
                        shadow_color=ft.Colors.with_opacity(0.3, book["color"]),
                    ),
                ),
            ]
        )

        wizard_area.controls.clear()
        wizard_area.controls.append(
            ft.Column(
                [
                    header_bar,
                    ft.Container(height=Spacing.MD),
                    why_box,
                    ft.Container(height=Spacing.MD),
                    plan_box,
                    ft.Container(height=Spacing.LG),
                    ft.Row(
                        [
                            ft.Column([ideas_col],    expand=True, spacing=Spacing.XS),
                            ft.Container(width=Spacing.MD),
                            ft.Column([chapters_col], expand=True, spacing=Spacing.XS),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Container(height=Spacing.LG),
                    bottom_row,
                    ft.Container(height=Spacing.XL),
                ],
                spacing=4,
                scroll=ft.ScrollMode.AUTO,
                expand=True,
            )
        )
        try:
            wizard_area.update()
        except Exception:
            pass

    # ── Initial render ────────────────────────────────────────────────────────
    show_step1()

    return ft.Column(
        [
            ft.Text(t("learn.title", prefs), size=Typography.TEXT_3XL,
                    weight=Typography.WEIGHT_EXTRA_BOLD, color=theme_colors.get("text_primary")),
            ft.Text(t("learn.subtitle", prefs), size=Typography.TEXT_BASE,
                    color=theme_colors.get("text_tertiary")),
            ft.Container(height=Spacing.LG),
            wizard_area,
        ],
        spacing=Spacing.SM,
        expand=True,
    )