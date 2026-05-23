"""
tracker.py — Background input tracker for FocusTwin.

Collects:
  • Keystrokes per minute
  • Mouse clicks and movement distance
  • Idle time (seconds since last input event)
  • Active app/process name (via psutil)
  • Per-minute activity buckets for the hourly chart

Focus score algorithm (0–100):
  Uses a rolling window (default 10 min):
    active_ratio  = active_seconds / window_seconds          → 0.0–1.0
    burst_penalty = variance of per-minute counts (jitter)   → 0.0–1.0
    flow_bonus    = +10 if last sustained block ≥ 20 min
    score = active_ratio*65 + (1-burst_penalty)*25 + flow_bonus
"""

import math
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, List, Optional

import psutil

# Import database for saving focus data
try:
    import db as focusdb
    _db_available = True
except Exception:
    _db_available = False

# pynput is imported lazily so the app still loads on headless CI/build envs
_pynput_ok = False
try:
    from pynput import keyboard as _kb, mouse as _ms
    _pynput_ok = True
except Exception:
    pass


# ─────────────────────────────────────────────────────────────────────────────
#  Data structures
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class MinuteBucket:
    """Activity counts for one calendar minute."""
    minute: int          # unix timestamp floored to the minute
    keystrokes: int = 0
    clicks:     int = 0
    mouse_dist: float = 0.0   # pixels


@dataclass
class FocusSession:
    """A continuous focus block (no idle gap > threshold)."""
    start: float
    end:   float

    @property
    def duration_min(self) -> float:
        return (self.end - self.start) / 60


class InputTracker:
    """Thread-safe input event aggregator."""

    # How many minutes of fine-grained buckets to keep
    BUCKET_HISTORY = 60

    def __init__(self, idle_threshold: int = 120, focus_window_min: int = 10):
        self.idle_threshold   = idle_threshold
        self.focus_window_sec = focus_window_min * 60

        # Raw counters (session totals)
        self._lock             = threading.Lock()
        self._keystrokes       = 0
        self._clicks           = 0
        self._mouse_dist       = 0.0
        self._last_event_time  = time.time()
        self._session_start    = time.time()
        self._last_mouse_pos: Optional[tuple] = None

        # Rolling per-minute buckets (deque of MinuteBucket)
        self._buckets: Deque[MinuteBucket] = deque(maxlen=self.BUCKET_HISTORY)
        self._current_bucket: Optional[MinuteBucket] = None

        # Completed focus sessions today
        self._focus_sessions: List[FocusSession] = []
        self._current_focus_start: Optional[float] = time.time()

        # Active app tracking
        self._active_app   = "Unknown"
        self._app_times: dict = {}   # app_name → seconds

        self._running  = False
        self._listeners = []
        
        # Periodic saving
        self._last_save_time = time.time()
        self._save_interval = 300  # Save every 5 minutes

    # ── Public read API (thread-safe snapshots) ────────────────────────────

    def snapshot(self) -> dict:
        now = time.time()
        with self._lock:
            idle      = now - self._last_event_time
            session   = now - self._session_start
            buckets   = list(self._buckets)
            sessions  = list(self._focus_sessions)
            app_times = dict(self._app_times)
            ks        = self._keystrokes
            cl        = self._clicks
            md        = self._mouse_dist
            app       = self._active_app

        focus = self._compute_focus(now, idle, buckets, sessions)
        
        # Periodic save to database
        if now - self._last_save_time > self._save_interval:
            self._save_current_session(now, idle, session, ks, cl, md, focus, app, app_times, buckets)
            self._last_save_time = now

        return {
            "keystrokes":     ks,
            "clicks":         cl,
            "mouse_dist_px":  md,
            "idle_sec":       idle,
            "session_sec":    session,
            "focus_score":    focus,
            "active_app":     app,
            "app_times":      app_times,
            "buckets":        buckets,          # list[MinuteBucket]
            "focus_sessions": sessions,
            "tracking_ok":    _pynput_ok,
        }

    def _save_current_session(self, now: float, idle_sec: float, session_sec: float, 
                          keystrokes: int, clicks: int, mouse_dist_px: float, 
                          focus_score: int, active_app: str, app_times: dict, buckets: list):
        """Save current focus session data to database."""
        if not _db_available:
            return
            
        try:
            # Get current user ID from progress module
            import progress as prog
            user_id = prog.get_current_user_id()
            if not user_id:
                return
                
            session_data = {
                "session_sec": int(session_sec),
                "idle_sec": int(idle_sec),
                "keystrokes": keystrokes,
                "clicks": clicks,
                "mouse_dist_px": mouse_dist_px,
                "focus_score": focus_score,
                "active_app": active_app,
                "app_times": app_times,
                "buckets": [{"minute": b.minute, "keystrokes": b.keystrokes, 
                           "clicks": b.clicks, "mouse_dist": b.mouse_dist} 
                          for b in buckets]
            }
            
            focusdb.save_focus_session(user_id, session_data)
        except Exception as e:
            # Silently fail to avoid disrupting tracking
            print(f"Failed to save focus session: {e}")

    # ── Focus score algorithm ─────────────────────────────────────────────

    def _compute_focus(
        self,
        now:      float,
        idle:     float,
        buckets:  List[MinuteBucket],
        sessions: List[FocusSession],
    ) -> int:
        window = self.focus_window_sec
        cutoff = now - window

        # Filter buckets inside rolling window
        win_buckets = [b for b in buckets if b.minute >= cutoff]

        if not win_buckets:
            # No data yet — return idle-based estimate
            return max(0, 50 - int(idle // 30 * 5))

        # Active seconds = minutes with any event
        active_minutes = sum(
            1 for b in win_buckets if b.keystrokes + b.clicks + b.mouse_dist > 0
        )
        window_minutes = max(1, window / 60)
        active_ratio   = active_minutes / window_minutes          # 0–1

        # Burst penalty: coefficient of variation of per-minute keystroke counts
        counts = [b.keystrokes + b.clicks for b in win_buckets]
        mean   = sum(counts) / len(counts) if counts else 0
        if mean > 0:
            variance    = sum((c - mean) ** 2 for c in counts) / len(counts)
            cv          = math.sqrt(variance) / mean              # 0–∞
            burst_pen   = min(1.0, cv / 2.0)                     # cap at 1
        else:
            burst_pen = 1.0

        # Flow bonus: longest recent focus session ≥ 20 min
        flow_bonus = 0
        if sessions:
            longest = max(s.duration_min for s in sessions[-5:])
            if longest >= 20:
                flow_bonus = 10
            elif longest >= 10:
                flow_bonus = 5

        # Idle penalty on top
        idle_pen = min(30, int(idle // 30) * 5) if idle > 60 else 0

        score = (active_ratio * 65) + ((1 - burst_pen) * 25) + flow_bonus - idle_pen
        return max(0, min(100, round(score)))

    # ── Event handlers (called from pynput listener threads) ─────────────

    def _touch(self):
        """Record that input happened right now."""
        now = time.time()
        with self._lock:
            prev_idle = now - self._last_event_time
            self._last_event_time = now

            # If we were idle > threshold, close the previous focus session
            if prev_idle > self.idle_threshold and self._current_focus_start is not None:
                self._focus_sessions.append(
                    FocusSession(start=self._current_focus_start, end=now - prev_idle)
                )
                self._current_focus_start = now
                # Keep only today's sessions
                if len(self._focus_sessions) > 100:
                    self._focus_sessions.pop(0)

            self._ensure_bucket(now)

    def _ensure_bucket(self, now: float):
        minute_ts = int(now // 60) * 60
        if self._current_bucket is None or self._current_bucket.minute != minute_ts:
            if self._current_bucket is not None:
                self._buckets.append(self._current_bucket)
            self._current_bucket = MinuteBucket(minute=minute_ts)

    def _on_key_press(self, key):
        self._touch()
        with self._lock:
            self._keystrokes += 1
            if self._current_bucket:
                self._current_bucket.keystrokes += 1

    def _on_mouse_click(self, x, y, button, pressed):
        if pressed:
            self._touch()
            with self._lock:
                self._clicks += 1
                if self._current_bucket:
                    self._current_bucket.clicks += 1

    def _on_mouse_move(self, x, y):
        with self._lock:
            if self._last_mouse_pos is not None:
                dx = x - self._last_mouse_pos[0]
                dy = y - self._last_mouse_pos[1]
                dist = math.sqrt(dx * dx + dy * dy)
                if dist > 3:   # ignore micro-jitter
                    self._mouse_dist += dist
                    if self._current_bucket:
                        self._current_bucket.mouse_dist += dist
                    self._last_event_time = time.time()
            self._last_mouse_pos = (x, y)

    # ── App tracker (polling, separate thread) ────────────────────────────

    def _poll_active_app(self):
        last_app  = None
        last_time = time.time()

        while self._running:
            time.sleep(2)
            try:
                # Best-effort: find foreground process via psutil
                # On Windows this works well; on Linux it's approximate
                procs = sorted(
                    psutil.process_iter(["pid", "name", "status"]),
                    key=lambda p: p.info.get("status") == "running",
                    reverse=True,
                )
                # Filter to GUI-likely processes
                candidates = [
                    p for p in procs
                    if p.info.get("status") == "running"
                    and p.info.get("name") not in ("python3", "python", "flet", "")
                ]
                app_name = candidates[0].info["name"] if candidates else "Unknown"
            except Exception:
                app_name = "Unknown"

            now = time.time()
            with self._lock:
                if last_app and last_app != app_name:
                    self._app_times[last_app] = (
                        self._app_times.get(last_app, 0) + (now - last_time)
                    )
                self._active_app = app_name
                last_app  = app_name
                last_time = now

    # ── Lifecycle ─────────────────────────────────────────────────────────

    def start(self):
        if self._running:
            return
        self._running = True

        # App polling thread (always runs, no display needed)
        t = threading.Thread(target=self._poll_active_app, daemon=True)
        t.start()

        if not _pynput_ok:
            return   # no display — tracking unavailable

        try:
            kb_listener = _kb.Listener(on_press=self._on_key_press)
            ms_listener = _ms.Listener(
                on_click=self._on_mouse_click,
                on_move=self._on_mouse_move,
            )
            kb_listener.start()
            ms_listener.start()
            self._listeners = [kb_listener, ms_listener]
        except Exception:
            pass   # fail silently on headless / permission-denied envs

    def stop(self):
        self._running = False
        for l in self._listeners:
            try:
                l.stop()
            except Exception:
                pass


# ─────────────────────────────────────────────────────────────────────────────
#  Module-level singleton (created in main.py, imported elsewhere)
# ─────────────────────────────────────────────────────────────────────────────
tracker: Optional[InputTracker] = None