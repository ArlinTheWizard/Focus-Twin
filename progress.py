"""
progress.py — Reading progress and XP management for FocusTwin.

Database-based progress storage for multi-user support.
Each user has separate progress tracking in the database.

XP rules:
  • 5 XP per new page read (pages already counted don't give XP again)
  • Milestone bonuses at 25 / 50 / 75 / 100 %:  50 / 150 / 300 / 600 XP
  • +20 XP streak bonus every day you read (maintained across calendar days)
"""

import datetime
import os
import db as focusdb

# Global current user ID for progress tracking
_current_user_id = None

def set_current_user_id(user_id: int):
    """Set the current user ID for progress tracking."""
    global _current_user_id
    _current_user_id = user_id

def get_current_user_id():
    """Get current user ID (set by main module)."""
    return _current_user_id

XP_PER_PAGE       = 5
MILESTONE_BONUSES = {25: 50, 50: 150, 75: 300, 100: 600}
STREAK_BONUS      = 20

# Enhanced leveling system
LEVEL_TITLES = [
    "Novice Reader", "Book Explorer", "Page Turner", "Story Seeker",
    "Literary Wanderer", "Chapter Master", "Book Connoisseur", "Reading Sage",
    "Knowledge Guardian", "Wisdom Keeper", "Literary Scholar", "Book Legend",
    "Reading Virtuoso", "Story Master", "Knowledge Architect", "Book Oracle",
    "Reading Luminary", "Literary Titan", "Wisdom Sovereign", "Book Immortal",
    "Reading Deity"
]

# Achievement system
ACHIEVEMENTS = {
    "first_page": {"name": "First Steps", "desc": "Read your first page", "xp": 10},
    "first_book": {"name": "Bookworm", "desc": "Complete your first book", "xp": 100},
    "streak_3": {"name": "Consistent Reader", "desc": "3-day reading streak", "xp": 50},
    "streak_7": {"name": "Dedicated Reader", "desc": "7-day reading streak", "xp": 150},
    "streak_30": {"name": "Reading Master", "desc": "30-day reading streak", "xp": 500},
    "pages_100": {"name": "Century Reader", "desc": "Read 100 pages total", "xp": 200},
    "pages_500": {"name": "Page Master", "desc": "Read 500 pages total", "xp": 500},
    "pages_1000": {"name": "Page Legend", "desc": "Read 1000 pages total", "xp": 1000},
    "speed_demon": {"name": "Speed Reader", "desc": "Read 50 pages in one day", "xp": 300},
    "marathon_reader": {"name": "Marathon Reader", "desc": "Read for 2 hours straight", "xp": 400},
}


# ── Public API ────────────────────────────────────────────────────────────────

def get_meta() -> dict:
    """Return the _meta dict (total_xp, streak_days, books_done, last_read)."""
    user_id = get_current_user_id()
    print(f"DEBUG: get_meta() - user_id = {user_id}")
    if not user_id:
        print("DEBUG: No user_id found, returning default meta")
        return {"total_xp": 0, "streak_days": 0, "last_read": None, "books_done": 0}
    
    meta = focusdb.get_user_progress_meta(user_id)
    print(f"DEBUG: meta from DB = {meta}")
    result = {
        "total_xp": meta.get("total_xp", 0),
        "streak_days": meta.get("streak_days", 0),
        "last_read": meta.get("last_read"),
        "books_done": meta.get("books_done", 0),
        "achievements": meta.get("achievements", "[]")
    }
    print(f"DEBUG: get_meta() returning = {result}")
    return result


def calculate_level(total_xp: int) -> dict:
    """Calculate level with exponential progression."""
    # Exponential leveling: 100 * (1.5^(level-1))
    level = 1
    xp_needed = 100
    total_needed = 100
    
    while total_xp >= total_needed:
        level += 1
        xp_needed = int(100 * (1.5 ** (level - 1)))
        total_needed += xp_needed
        if level > 50:  # Cap at level 50
            break
    
    # Calculate progress to next level
    prev_level_total = total_needed - xp_needed
    level_progress = (total_xp - prev_level_total) / xp_needed if xp_needed > 0 else 0
    
    return {
        "level": level,
        "xp_needed": xp_needed,
        "level_progress": level_progress,
        "title": LEVEL_TITLES[min(level - 1, len(LEVEL_TITLES) - 1)],
        "total_xp": total_xp
    }


def check_achievements(data: dict, book_id: str, page: int) -> list:
    """Check and return newly unlocked achievements."""
    meta = data.get("_meta", {})
    unlocked = data.get("_meta", {}).get("achievements", [])
    new_achievements = []
    
    total_pages_read = sum(book.get("page", 0) for book_id, book in data.items() if book_id != "_meta")
    
    # First page
    if total_pages_read >= 1 and "first_page" not in unlocked:
        new_achievements.append("first_page")
    
    # First book
    if meta.get("books_done", 0) >= 1 and "first_book" not in unlocked:
        new_achievements.append("first_book")
    
    # Streak achievements
    streak = meta.get("streak_days", 0)
    if streak >= 3 and "streak_3" not in unlocked:
        new_achievements.append("streak_3")
    if streak >= 7 and "streak_7" not in unlocked:
        new_achievements.append("streak_7")
    if streak >= 30 and "streak_30" not in unlocked:
        new_achievements.append("streak_30")
    
    # Page count achievements
    if total_pages_read >= 100 and "pages_100" not in unlocked:
        new_achievements.append("pages_100")
    if total_pages_read >= 500 and "pages_500" not in unlocked:
        new_achievements.append("pages_500")
    if total_pages_read >= 1000 and "pages_1000" not in unlocked:
        new_achievements.append("pages_1000")
    
    return new_achievements


def get_achievements() -> dict:
    """Get all achievements and their unlock status."""
    user_id = get_current_user_id()
    if not user_id:
        return {"unlocked": [], "locked": list(ACHIEVEMENTS.values())}
    
    meta = focusdb.get_user_progress_meta(user_id)
    import json
    unlocked = json.loads(meta.get("achievements", "[]"))
    return {
        "unlocked": [ACHIEVEMENTS[aid] for aid in unlocked if aid in ACHIEVEMENTS],
        "locked": [ACHIEVEMENTS[aid] for aid in ACHIEVEMENTS if aid not in unlocked]
    }


def get_book_progress(book_id: str) -> dict:
    """Return progress dict for a book, or zeroed defaults."""
    user_id = get_current_user_id()
    if not user_id:
        return {"page": 0, "total": 0, "xp": 0, "done": False, "milestones_hit": []}
    
    return focusdb.get_book_progress(user_id, book_id)


def set_total_pages(book_id: str, total: int):
    """Record how many pages the PDF has (called once after download)."""
    user_id = get_current_user_id()
    if user_id:
        focusdb.set_book_total_pages(user_id, book_id, total)


def record_page(book_id: str, page: int) -> dict:
    """
    Record that the user has reached `page` (0-indexed).
    Returns {xp_gained, milestone_bonus, milestone_pct, new_total_xp, completed, achievements, level_up}.
    """
    user_id = get_current_user_id()
    print(f"DEBUG: record_page({book_id}, {page}) - user_id = {user_id}")
    if not user_id:
        print("DEBUG: No user_id in record_page, returning empty result")
        return {"xp_gained": 0, "milestone_bonus": 0, "milestone_pct": None, "new_total_xp": 0, "completed": False, "achievements": [], "achievement_xp": 0, "level_up": False, "new_level": {}, "streak_bonus": False}
    
    # Get current progress
    meta = focusdb.get_user_progress_meta(user_id)
    book_progress = focusdb.get_book_progress(user_id, book_id)
    
    prev_page = book_progress["page"]
    total = book_progress["total"] or 1
    prev_level = calculate_level(meta.get("total_xp", 0))

    # XP for new pages only
    new_pages = max(0, page - prev_page)
    xp_gained = new_pages * XP_PER_PAGE

    # Milestone check
    milestone_bonus = 0
    milestone_pct = None
    milestones_hit = book_progress["milestones_hit"]
    pct_now = int((page + 1) / total * 100)
    for threshold, bonus in MILESTONE_BONUSES.items():
        if pct_now >= threshold and threshold not in milestones_hit:
            milestones_hit.append(threshold)
            milestone_bonus += bonus
            milestone_pct = threshold

    total_gained = xp_gained + milestone_bonus

    # Enhanced streak system
    today = datetime.date.today().isoformat()
    streak_bonus_earned = False
    if meta.get("last_read") != today:
        yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        if meta.get("last_read") == yesterday:
            new_streak = meta.get("streak_days", 0) + 1
        else:
            new_streak = 1
        focusdb.update_user_progress_meta(user_id, last_read=today, streak_days=new_streak)
        total_gained += STREAK_BONUS
        streak_bonus_earned = True
        meta["last_read"] = today
        meta["streak_days"] = new_streak

    # Completion
    completed = (page + 1) >= total
    if completed and not book_progress["done"]:
        new_books_done = meta.get("books_done", 0) + 1
        focusdb.update_user_progress_meta(user_id, books_done=new_books_done)
        total_gained += 200
        meta["books_done"] = new_books_done

    # Update book progress
    import json
    focusdb.sync_progress(user_id, book_id, page, total, book_progress["xp"] + xp_gained + milestone_bonus, completed, milestones_hit)

    # Update total XP
    new_total_xp = meta.get("total_xp", 0) + total_gained
    focusdb.update_user_progress_meta(user_id, total_xp=new_total_xp)
    meta["total_xp"] = new_total_xp

    # Check for new achievements
    new_achievements = []
    achievement_xp = 0
    total_pages_read = 0
    
    # Get all user's books to calculate total pages
    all_progress = focusdb.get_synced_progress(user_id)
    for book_id, progress in all_progress.items():
        total_pages_read += progress["page"]
    
    # Check achievements
    current_achievements = json.loads(meta.get("achievements", "[]"))
    
    if total_pages_read >= 1 and "first_page" not in current_achievements:
        new_achievements.append("first_page")
    if meta.get("books_done", 0) >= 1 and "first_book" not in current_achievements:
        new_achievements.append("first_book")
    if meta.get("streak_days", 0) >= 3 and "streak_3" not in current_achievements:
        new_achievements.append("streak_3")
    if meta.get("streak_days", 0) >= 7 and "streak_7" not in current_achievements:
        new_achievements.append("streak_7")
    if meta.get("streak_days", 0) >= 30 and "streak_30" not in current_achievements:
        new_achievements.append("streak_30")
    if total_pages_read >= 100 and "pages_100" not in current_achievements:
        new_achievements.append("pages_100")
    if total_pages_read >= 500 and "pages_500" not in current_achievements:
        new_achievements.append("pages_500")
    if total_pages_read >= 1000 and "pages_1000" not in current_achievements:
        new_achievements.append("pages_1000")

    # Update achievements
    if new_achievements:
        updated_achievements = current_achievements + [aid for aid in new_achievements if aid not in current_achievements]
        focusdb.update_user_progress_meta(user_id, achievements=updated_achievements)
        
        for achievement_id in new_achievements:
            if achievement_id in ACHIEVEMENTS:
                achievement_xp += ACHIEVEMENTS[achievement_id]["xp"]

    # Add achievement XP
    if achievement_xp > 0:
        total_gained += achievement_xp
        new_total_xp += achievement_xp
        focusdb.update_user_progress_meta(user_id, total_xp=new_total_xp)

    # Check for level up
    new_level = calculate_level(new_total_xp)
    level_up = new_level["level"] > prev_level["level"]

    result = {
        "xp_gained":       total_gained,
        "milestone_bonus": milestone_bonus,
        "milestone_pct":   milestone_pct,
        "new_total_xp":    new_total_xp,
        "completed":       completed,
        "achievements":    [ACHIEVEMENTS[aid] for aid in new_achievements if aid in ACHIEVEMENTS],
        "achievement_xp":  achievement_xp,
        "level_up":        level_up,
        "new_level":       new_level,
        "streak_bonus":    streak_bonus_earned,
    }
    print(f"DEBUG: record_page returning = {result}")
    return result


def get_cache_path(book_id: str) -> str:
    """Get cache path for PDF files (still uses local cache)."""
    CACHE_DIR = os.path.join(os.path.expanduser("~"), ".focustwin_cache")
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, f"{book_id}.pdf")


def is_cached(book_id: str) -> bool:
    """Check if PDF is cached locally."""
    p = get_cache_path(book_id)
    return os.path.isfile(p) and os.path.getsize(p) > 1024