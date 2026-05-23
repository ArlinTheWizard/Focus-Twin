"""
db.py — SQLite database manager for FocusTwin.

Tables:
  users    — accounts with hashed passwords and profile data
  messages — contact/support messages sent by users
  progress_sync — cloud-style per-user reading progress rows

DB file: ~/.focustwin.db
"""

import hashlib
import os
import secrets
import sqlite3
import datetime

DB_PATH = os.path.join(os.path.expanduser("~"), ".focustwin.db")


# ─────────────────────────────────────────────────────────────────────────────
#  Connection
# ─────────────────────────────────────────────────────────────────────────────

def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    """Create all tables if they don't exist. Call once at startup."""
    with _conn() as con:
        con.executescript("""
        PRAGMA journal_mode=WAL;

        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    UNIQUE NOT NULL,
            email       TEXT    UNIQUE NOT NULL,
            pw_hash     TEXT    NOT NULL,
            salt        TEXT    NOT NULL,
            display_name TEXT   NOT NULL DEFAULT '',
            avatar_color TEXT   NOT NULL DEFAULT '#6C63FF',
            role        TEXT    NOT NULL DEFAULT 'user',
            created_at  TEXT    NOT NULL,
            last_login  TEXT
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token       TEXT    PRIMARY KEY,
            user_id     INTEGER NOT NULL,
            created_at  TEXT    NOT NULL,
            expires_at  TEXT    NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS messages (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            username    TEXT,
            subject     TEXT    NOT NULL,
            body        TEXT    NOT NULL,
            category    TEXT    NOT NULL DEFAULT 'general',
            status      TEXT    NOT NULL DEFAULT 'unread',
            sent_at     TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS progress_sync (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            book_id     TEXT    NOT NULL,
            page        INTEGER NOT NULL DEFAULT 0,
            total       INTEGER NOT NULL DEFAULT 0,
            xp          INTEGER NOT NULL DEFAULT 0,
            done        INTEGER NOT NULL DEFAULT 0,
            milestones  TEXT    NOT NULL DEFAULT '[]',
            synced_at   TEXT    NOT NULL,
            UNIQUE(user_id, book_id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS xp_events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            event_type  TEXT    NOT NULL,
            xp          INTEGER NOT NULL,
            note        TEXT,
            created_at  TEXT    NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS user_progress_meta (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL UNIQUE,
            total_xp    INTEGER NOT NULL DEFAULT 0,
            streak_days INTEGER NOT NULL DEFAULT 0,
            last_read   TEXT,
            books_done  INTEGER NOT NULL DEFAULT 0,
            achievements TEXT    NOT NULL DEFAULT '[]',
            created_at  TEXT    NOT NULL,
            updated_at  TEXT    NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS focus_sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            session_sec INTEGER NOT NULL DEFAULT 0,
            idle_sec    INTEGER NOT NULL DEFAULT 0,
            keystrokes  INTEGER NOT NULL DEFAULT 0,
            clicks      INTEGER NOT NULL DEFAULT 0,
            mouse_dist_px REAL NOT NULL DEFAULT 0.0,
            focus_score INTEGER NOT NULL DEFAULT 0,
            active_app  TEXT,
            app_times   TEXT,
            buckets     TEXT,
            created_at  TEXT    NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS file_uploads (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            original_name TEXT    NOT NULL,
            stored_name TEXT    NOT NULL,
            file_path   TEXT    NOT NULL,
            file_size   INTEGER NOT NULL,
            file_type   TEXT    NOT NULL,
            mime_type   TEXT    NOT NULL,
            upload_status TEXT    NOT NULL DEFAULT 'uploading',
            created_at  TEXT    NOT NULL,
            completed_at TEXT,
            error_message TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        """)

        # Migration: Add role column to existing users table if not present
        try:
            with _conn() as con:
                con.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
        except Exception:
            pass  # Column already exists

        # Migration: Add user_progress_meta table if not present
        try:
            with _conn() as con:
                con.execute("""
                CREATE TABLE IF NOT EXISTS user_progress_meta (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id     INTEGER NOT NULL UNIQUE,
                    total_xp    INTEGER NOT NULL DEFAULT 0,
                    streak_days INTEGER NOT NULL DEFAULT 0,
                    last_read   TEXT,
                    books_done  INTEGER NOT NULL DEFAULT 0,
                    achievements TEXT    NOT NULL DEFAULT '[]',
                    created_at  TEXT    NOT NULL,
                    updated_at  TEXT    NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );
                """)
        except Exception:
            pass  # Table already exists

        # Migration: Add milestones column to progress_sync table if not present
        try:
            with _conn() as con:
                con.execute("ALTER TABLE progress_sync ADD COLUMN milestones TEXT NOT NULL DEFAULT '[]'")
        except Exception:
            pass  # Column already exists


# ─────────────────────────────────────────────────────────────────────────────
#  Password utils
# ─────────────────────────────────────────────────────────────────────────────

def _hash_pw(password: str, salt: str) -> str:
    return hashlib.sha256((salt + password).encode()).hexdigest()


def _new_salt() -> str:
    return secrets.token_hex(16)


def _new_token() -> str:
    return secrets.token_hex(32)


# ─────────────────────────────────────────────────────────────────────────────
#  Users
# ─────────────────────────────────────────────────────────────────────────────

def register_user(username: str, email: str, password: str, display_name: str = "", role: str = "student") -> dict:
    """
    Create a new account.
    Returns {"ok": True, "user_id": N} or {"ok": False, "error": "..."}.
    """
    salt    = _new_salt()
    pw_hash = _hash_pw(password, salt)
    now     = datetime.datetime.utcnow().isoformat()
    dname   = display_name or username

    # pick a deterministic avatar color from username
    colors  = ["#6C63FF","#43C6AC","#F9A825","#FF6B6B","#EC407A","#29B6F6","#9CCC65","#78909C"]
    color   = colors[sum(ord(c) for c in username) % len(colors)]

    try:
        with _conn() as con:
            cur = con.execute(
                "INSERT INTO users (username, email, pw_hash, salt, display_name, avatar_color, role, created_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (username.strip().lower(), email.strip().lower(), pw_hash, salt, dname, color, role, now)
            )
            return {"ok": True, "user_id": cur.lastrowid}
    except sqlite3.IntegrityError as e:
        if "username" in str(e):
            return {"ok": False, "error": "username_taken"}
        if "email" in str(e):
            return {"ok": False, "error": "email_taken"}
        return {"ok": False, "error": str(e)}


def login_user(username_or_email: str, password: str) -> dict:
    """
    Verify credentials and create a session token.
    Returns {"ok": True, "token": "...", "user": {...}} or {"ok": False, "error": "..."}.
    """
    val = username_or_email.strip().lower()
    with _conn() as con:
        row = con.execute(
            "SELECT * FROM users WHERE username=? OR email=?", (val, val)
        ).fetchone()

    if not row:
        return {"ok": False, "error": "not_found"}

    if _hash_pw(password, row["salt"]) != row["pw_hash"]:
        return {"ok": False, "error": "wrong_password"}

    token = _new_token()
    now   = datetime.datetime.utcnow()
    exp   = (now + datetime.timedelta(days=30)).isoformat()

    with _conn() as con:
        con.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?,?,?,?)",
            (token, row["id"], now.isoformat(), exp)
        )
        con.execute(
            "UPDATE users SET last_login=? WHERE id=?",
            (now.isoformat(), row["id"])
        )

    return {"ok": True, "token": token, "user": dict(row)}


def get_user_by_token(token: str) -> dict | None:
    """Return user dict if token is valid and not expired, else None."""
    if not token:
        return None
    now = datetime.datetime.utcnow().isoformat()
    with _conn() as con:
        row = con.execute(
            "SELECT u.* FROM users u "
            "JOIN sessions s ON s.user_id = u.id "
            "WHERE s.token=? AND s.expires_at > ?",
            (token, now)
        ).fetchone()
    return dict(row) if row else None


def logout_token(token: str):
    with _conn() as con:
        con.execute("DELETE FROM sessions WHERE token=?", (token,))


def get_all_users() -> list:
    with _conn() as con:
        return [dict(r) for r in con.execute("SELECT * FROM users ORDER BY created_at DESC")]


# ─────────────────────────────────────────────────────────────────────────────
#  Messages
# ─────────────────────────────────────────────────────────────────────────────

def send_message(user_id: int | None, username: str, subject: str, body: str, category: str = "general") -> bool:
    now = datetime.datetime.utcnow().isoformat()
    try:
        with _conn() as con:
            con.execute(
                "INSERT INTO messages (user_id, username, subject, body, category, sent_at) "
                "VALUES (?,?,?,?,?,?)",
                (user_id, username, subject, body, category, now)
            )
        return True
    except Exception:
        return False


def get_messages(user_id: int | None = None, limit: int = 50) -> list:
    with _conn() as con:
        if user_id:
            rows = con.execute(
                "SELECT * FROM messages WHERE user_id=? ORDER BY sent_at DESC LIMIT ?",
                (user_id, limit)
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM messages ORDER BY sent_at DESC LIMIT ?", (limit,)
            ).fetchall()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
#  Progress sync
# ─────────────────────────────────────────────────────────────────────────────

def sync_progress(user_id: int, book_id: str, page: int, total: int, xp: int, done: bool, milestones: list):
    """Upsert reading progress for a user+book pair."""
    import json
    now = datetime.datetime.utcnow().isoformat()
    with _conn() as con:
        con.execute(
            """INSERT INTO progress_sync (user_id, book_id, page, total, xp, done, milestones, synced_at)
               VALUES (?,?,?,?,?,?,?,?)
               ON CONFLICT(user_id, book_id) DO UPDATE SET
                 page=excluded.page, total=excluded.total, xp=excluded.xp,
                 done=excluded.done, milestones=excluded.milestones, synced_at=excluded.synced_at""",
            (user_id, book_id, page, total, xp, int(done), json.dumps(milestones), now)
        )


def get_synced_progress(user_id: int) -> dict:
    """Return {book_id: {...}} dict for a user."""
    import json
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM progress_sync WHERE user_id=?", (user_id,)
        ).fetchall()
    result = {}
    for r in rows:
        result[r["book_id"]] = {
            "page":            r["page"],
            "total":           r["total"],
            "xp":              r["xp"],
            "done":            bool(r["done"]),
            "milestones_hit":  json.loads(r["milestones"]),
        }
    return result


# ─────────────────────────────────────────────────────────────────────────────
#  XP events
# ─────────────────────────────────────────────────────────────────────────────

def log_xp_event(user_id: int, event_type: str, xp: int, note: str = ""):
    now = datetime.datetime.utcnow().isoformat()
    with _conn() as con:
        con.execute(
            "INSERT INTO xp_events (user_id, event_type, xp, note, created_at) VALUES (?,?,?,?,?)",
            (user_id, event_type, xp, note, now)
        )


def get_xp_events(user_id: int, limit: int = 20) -> list:
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM xp_events WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
#  User Progress Meta
# ─────────────────────────────────────────────────────────────────────────────

def get_user_progress_meta(user_id: int) -> dict:
    """Return user progress meta row as dict, or defaults if not found."""
    with _conn() as con:
        row = con.execute(
            "SELECT * FROM user_progress_meta WHERE user_id = ?", (user_id,)
        ).fetchone()
        if row:
            return dict(row)
        else:
            # Create default entry
            now = datetime.datetime.utcnow().isoformat()
            con.execute(
                "INSERT INTO user_progress_meta (user_id, total_xp, streak_days, last_read, books_done, achievements, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (user_id, 0, 0, None, 0, "[]", now, now)
            )
            return {
                "id": None,
                "user_id": user_id,
                "total_xp": 0,
                "streak_days": 0,
                "last_read": None,
                "books_done": 0,
                "achievements": "[]",
                "created_at": now,
                "updated_at": now
            }

def save_focus_session(user_id: int, session_data: dict):
    """Save focus session data to database."""
    import json
    now = datetime.datetime.utcnow().isoformat()
    with _conn() as con:
        con.execute(
            """INSERT INTO focus_sessions 
               (user_id, session_sec, idle_sec, keystrokes, clicks, mouse_dist_px, 
                focus_score, active_app, app_times, buckets, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (user_id, 
             session_data.get("session_sec", 0),
             session_data.get("idle_sec", 0),
             session_data.get("keystrokes", 0),
             session_data.get("clicks", 0),
             session_data.get("mouse_dist_px", 0.0),
             session_data.get("focus_score", 0),
             session_data.get("active_app"),
             json.dumps(session_data.get("app_times", {})),
             json.dumps(session_data.get("buckets", [])),
             now)
        )

def get_focus_sessions(user_id: int, limit: int = 50) -> list:
    """Get recent focus sessions for a user."""
    import json
    with _conn() as con:
        rows = con.execute(
            "SELECT * FROM focus_sessions WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
        
        sessions = []
        for row in rows:
            session = dict(row)
            # Parse JSON fields
            session["app_times"] = json.loads(session.get("app_times", "{}"))
            session["buckets"] = json.loads(session.get("buckets", "[]"))
            sessions.append(session)
        
        return sessions

def get_focus_stats(user_id: int) -> dict:
    """Get aggregated focus statistics for a user."""
    with _conn() as con:
        # Get total stats
        total_row = con.execute(
            """SELECT 
                COUNT(*) as session_count,
                SUM(session_sec) as total_session_sec,
                SUM(idle_sec) as total_idle_sec,
                SUM(keystrokes) as total_keystrokes,
                SUM(clicks) as total_clicks,
                SUM(mouse_dist_px) as total_mouse_dist,
                AVG(focus_score) as avg_focus_score
               FROM focus_sessions WHERE user_id = ?""",
            (user_id,)
        ).fetchone()
        
        # Get most recent session
        recent_row = con.execute(
            "SELECT * FROM focus_sessions WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
            (user_id,)
        ).fetchone()
        
        stats = {
            "session_count": total_row["session_count"] or 0,
            "total_session_sec": total_row["total_session_sec"] or 0,
            "total_idle_sec": total_row["total_idle_sec"] or 0,
            "total_keystrokes": total_row["total_keystrokes"] or 0,
            "total_clicks": total_row["total_clicks"] or 0,
            "total_mouse_dist": total_row["total_mouse_dist"] or 0.0,
            "avg_focus_score": round(total_row["avg_focus_score"] or 0, 1),
        }
        
        if recent_row:
            import json
            recent = dict(recent_row)
            recent["app_times"] = json.loads(recent.get("app_times", "{}"))
            recent["buckets"] = json.loads(recent.get("buckets", "[]"))
            stats["recent_session"] = recent
        
        return stats

def update_user_progress_meta(user_id: int, total_xp: int = None, streak_days: int = None, 
                              last_read: str = None, books_done: int = None, achievements: list = None):
    """Update user progress meta fields."""
    import json
    now = datetime.datetime.utcnow().isoformat()
    
    # Build update query dynamically
    updates = []
    params = []
    
    if total_xp is not None:
        updates.append("total_xp=?")
        params.append(total_xp)
    if streak_days is not None:
        updates.append("streak_days=?")
        params.append(streak_days)
    if last_read is not None:
        updates.append("last_read=?")
        params.append(last_read)
    if books_done is not None:
        updates.append("books_done=?")
        params.append(books_done)
    if achievements is not None:
        updates.append("achievements=?")
        params.append(json.dumps(achievements))
    
    if not updates:
        return  # Nothing to update
    
    updates.append("updated_at=?")
    params.append(now)
    params.append(user_id)
    
    with _conn() as con:
        con.execute(
            f"UPDATE user_progress_meta SET {', '.join(updates)} WHERE user_id=?",
            params
        )


def get_book_progress(user_id: int, book_id: str) -> dict:
    """Get progress for a specific book for a user."""
    import json
    with _conn() as con:
        row = con.execute(
            "SELECT * FROM progress_sync WHERE user_id=? AND book_id=?", (user_id, book_id)
        ).fetchone()
        
        if row:
            return {
                "page": row["page"],
                "total": row["total"],
                "xp": row["xp"],
                "done": bool(row["done"]),
                "milestones_hit": json.loads(row["milestones"]),
            }
        else:
            return {"page": 0, "total": 0, "xp": 0, "done": False, "milestones_hit": []}


def set_book_total_pages(user_id: int, book_id: str, total: int):
    """Set total pages for a book for a user."""
    import json
    now = datetime.datetime.utcnow().isoformat()
    
    with _conn() as con:
        con.execute(
            """INSERT INTO progress_sync (user_id, book_id, page, total, xp, done, milestones, synced_at)
               VALUES (?,?,?,?,?,?,?,?)
               ON CONFLICT(user_id, book_id) DO UPDATE SET
                 total=excluded.total, synced_at=excluded.synced_at""",
            (user_id, book_id, 0, total, 0, 0, "[]", now)
        )


def create_file_upload(user_id: int, original_name: str, stored_name: str, 
                   file_path: str, file_size: int, file_type: str, mime_type: str) -> int:
    """Create a new file upload record."""
    now = datetime.datetime.utcnow().isoformat()
    
    with _conn() as con:
        cursor = con.execute(
            """INSERT INTO file_uploads 
               (user_id, original_name, stored_name, file_path, file_size, file_type, mime_type, upload_status, created_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (user_id, original_name, stored_name, file_path, file_size, file_type, mime_type, 'uploading', now)
        )
        return cursor.lastrowid


def update_upload_status(upload_id: int, status: str, error_message: str = None):
    """Update upload status and optionally error message."""
    now = datetime.datetime.utcnow().isoformat()
    
    with _conn() as con:
        con.execute(
            """UPDATE file_uploads 
               SET upload_status=?, completed_at=?, error_message=?
               WHERE id=?""",
            (status, now if status in ['completed', 'failed'] else None, error_message, upload_id)
        )


def get_user_uploads(user_id: int, limit: int = 50) -> list:
    """Get all file uploads for a user."""
    with _conn() as con:
        return con.execute(
            """SELECT * FROM file_uploads 
               WHERE user_id=? 
               ORDER BY created_at DESC 
               LIMIT ?""",
            (user_id, limit)
        ).fetchall()


def delete_upload(upload_id: int, user_id: int) -> bool:
    """Delete a file upload record and associated file."""
    with _conn() as con:
        # First get the file path to delete the actual file
        upload = con.execute(
            "SELECT file_path FROM file_uploads WHERE id=? AND user_id=?",
            (upload_id, user_id)
        ).fetchone()
        
        if upload and upload['file_path']:
            import os
            try:
                os.remove(upload['file_path'])
            except OSError:
                pass  # File might not exist
        
        # Delete the database record
        con.execute(
            "DELETE FROM file_uploads WHERE id=? AND user_id=?",
            (upload_id, user_id)
        )
        return True
    return False