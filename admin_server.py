"""
admin_server.py — Remote web admin panel for FocusTwin.

Starts a Flask HTTP server in a background thread.
Access from any browser on your network: http://<your-ip>:<port>

Protected by HTTP Basic Auth (admin / password set in config).
"""

import hashlib
import json
import threading
from functools import wraps

from flask import Flask, Response, jsonify, render_template_string, request, session, redirect, url_for

import db as focusdb


users = focusdb.get_all_users()

# ─────────────────────────────────────────────────────────────────────────────
#  Server state
# ─────────────────────────────────────────────────────────────────────────────

_server_thread: threading.Thread | None = None
_flask_app: Flask | None = None
_running = False
_host    = "0.0.0.0"
_port    = 5050
_admin_user = "admin"
_admin_pass = "focustwin"   # change this in Settings


# ─────────────────────────────────────────────────────────────────────────────
#  Basic Auth
# ─────────────────────────────────────────────────────────────────────────────

def _check_auth(username: str, password: str) -> bool:
    return username == _admin_user and password == _admin_pass


def _require_admin_user(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        try:
            # Check if user is logged in via session
            if 'admin_user_id' not in session:
                return redirect('/login')
            
            # Verify user is admin
            user_id = session['admin_user_id']
            with focusdb._conn() as con:
                user = con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            
            if not user or user["role"] != "admin":
                session.clear()
                return redirect('/login')
            
            return f(*args, **kwargs)
        except Exception as e:
            # Log the error and return a simple error message
            print(f"Admin auth error: {e}")
            return Response(f"Internal Server Error: {str(e)}", 500)
    return decorated


# ─────────────────────────────────────────────────────────────────────────────
#  HTML template (dark, matches app aesthetic)
# ─────────────────────────────────────────────────────────────────────────────

_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>FocusTwin Admin</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:#0D0D0F;color:#e8e8ec;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;font-size:14px;min-height:100vh}
  a{color:#6C63FF;text-decoration:none}
  a:hover{text-decoration:underline}

  /* Layout */
  .sidebar{position:fixed;top:0;left:0;width:220px;height:100vh;background:#111114;border-right:1px solid rgba(255,255,255,.07);padding:24px 0;display:flex;flex-direction:column;gap:4px}
  .logo{padding:0 18px 20px;font-size:15px;font-weight:800;color:#fff;display:flex;align-items:center;gap:10px}
  .logo-icon{background:#6C63FF;border-radius:8px;width:32px;height:32px;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:900}
  .nav-item{display:flex;align-items:center;gap:10px;padding:9px 18px;border-radius:10px;margin:0 8px;cursor:pointer;color:rgba(255,255,255,.45);transition:.15s}
  .nav-item:hover,.nav-item.active{background:rgba(108,99,255,.08);color:#fff}
  .nav-item.active{color:#6C63FF}
  .content{margin-left:220px;padding:36px;min-height:100vh}

  /* Cards */
  .page-title{font-size:24px;font-weight:800;color:#fff;margin-bottom:4px}
  .page-sub{color:rgba(255,255,255,.38);font-size:13px;margin-bottom:28px}
  .stat-row{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:28px}
  .stat{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.08);border-radius:14px;padding:20px 22px}
  .stat-val{font-size:28px;font-weight:800;color:#fff;margin-bottom:4px}
  .stat-lbl{font-size:12px;color:rgba(255,255,255,.4)}

  /* Table */
  .table-card{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);border-radius:14px;overflow:hidden;margin-bottom:24px}
  .table-head{padding:16px 20px;border-bottom:1px solid rgba(255,255,255,.07);display:flex;align-items:center;justify-content:space-between}
  .table-head h3{font-size:14px;font-weight:600;color:#fff}
  table{width:100%;border-collapse:collapse}
  th{text-align:left;padding:10px 20px;font-size:11px;font-weight:700;letter-spacing:1.1px;color:rgba(255,255,255,.3);border-bottom:1px solid rgba(255,255,255,.06)}
  td{padding:12px 20px;font-size:13px;color:rgba(255,255,255,.75);border-bottom:1px solid rgba(255,255,255,.05)}
  tr:last-child td{border-bottom:none}
  tr:hover td{background:rgba(255,255,255,.03)}

  /* Badge */
  .badge{display:inline-flex;align-items:center;padding:3px 10px;border-radius:20px;font-size:11px;font-weight:600}
  .badge-purple{background:rgba(108,99,255,.18);color:#6C63FF}
  .badge-teal{background:rgba(67,198,172,.18);color:#43C6AC}
  .badge-coral{background:rgba(255,107,107,.18);color:#FF6B6B}
  .badge-amber{background:rgba(249,168,37,.18);color:#F9A825}

  /* Form */
  .form-card{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);border-radius:14px;padding:24px;margin-bottom:24px;max-width:520px}
  label{display:block;font-size:12px;color:rgba(255,255,255,.4);margin-bottom:6px;margin-top:14px}
  input,select,textarea{width:100%;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:8px;padding:10px 14px;color:#fff;font-size:14px;outline:none;transition:.15s}
  input:focus,select:focus,textarea:focus{border-color:#6C63FF}
  textarea{resize:vertical;min-height:80px}
  .btn{display:inline-flex;align-items:center;gap:8px;padding:10px 20px;border-radius:8px;font-size:14px;font-weight:600;cursor:pointer;border:none;transition:.15s}
  .btn-primary{background:#6C63FF;color:#fff}
  .btn-primary:hover{background:#5a52d5}
  .btn-danger{background:rgba(255,107,107,.15);color:#FF6B6B;border:1px solid rgba(255,107,107,.25)}
  .btn-danger:hover{background:rgba(255,107,107,.25)}
  .mt{margin-top:16px}
  .flash{padding:12px 16px;border-radius:8px;margin-bottom:16px;font-size:13px}
  .flash-ok{background:rgba(67,198,172,.12);border:1px solid rgba(67,198,172,.25);color:#43C6AC}
  .flash-err{background:rgba(255,107,107,.12);border:1px solid rgba(255,107,107,.25);color:#FF6B6B}
  .empty{text-align:center;padding:40px;color:rgba(255,255,255,.25);font-size:13px}
  .progress-bar-bg{background:rgba(255,255,255,.08);border-radius:3px;height:6px;overflow:hidden;min-width:80px}
  .progress-bar-fill{height:100%;border-radius:3px;background:#6C63FF;transition:.3s}
</style>
</head>
<body>

<div class="sidebar">
  <div class="logo"><div class="logo-icon">FT</div>FocusTwin</div>
  <a href="/" class="nav-item {{active_dashboard}}">📊 Dashboard</a>
  <a href="/users" class="nav-item {{active_users}}">👤 Users</a>
  <a href="/messages" class="nav-item {{active_messages}}">✉️ Messages</a>
  <a href="/uploads" class="nav-item {{active_uploads}}">📁 Uploads</a>
  <a href="/progress" class="nav-item {{active_progress}}">📚 Progress</a>
  <div style="margin-top: auto; padding: 18px;">
    <a href="/logout" style="display: flex; align-items: center; gap: 10px; padding: 9px 18px; border-radius: 10px; color: rgba(255,255,255,0.45); text-decoration: none; transition: 0.15s;" 
       onmouseover="this.style.background='rgba(255,255,255,0.08)'; this.style.color='#fff'" 
       onmouseout="this.style.background='transparent'; this.style.color='rgba(255,255,255,0.45)'">
      🚪 Logout
    </a>
  </div>
</div>

<div class="content">
  {% if flash_ok %}<div class="flash flash-ok">{{ flash_ok }}</div>{% endif %}
  {% if flash_err %}<div class="flash flash-err">{{ flash_err }}</div>{% endif %}
  {% block content %}{% endblock %}
</div>
</body>
</html>"""


def _page(active: str, body: str, flash_ok: str = "", flash_err: str = "") -> str:
    nav_keys = ["dashboard", "users", "messages", "uploads", "progress"]
    html = _HTML
    for k in nav_keys:
        html = html.replace(f"{{{{active_{k}}}}}", "active" if k == active else "")
    html = html.replace("{% if flash_ok %}", "" if not flash_ok else "")
    html = html.replace("{% endif %}", "")
    html = html.replace("{% if flash_err %}", "" if not flash_err else "")
    html = html.replace("{% endif %}", "")
    html = html.replace("{{ flash_ok }}", flash_ok)
    html = html.replace("{{ flash_err }}", flash_err)
    html = html.replace("{% block content %}{% endblock %}", body)
    return html


# ─────────────────────────────────────────────────────────────────────────────
#  Routes
# ─────────────────────────────────────────────────────────────────────────────

def _make_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "focustwin-admin-secret"

    # ── Login Page ───────────────────────────────────────────────────────────
    @app.route("/login", methods=["GET", "POST"])
    def login():
        try:
            if request.method == "POST":
                username = request.form.get("username", "").strip()
                password = request.form.get("password", "").strip()
                
                if not username or not password:
                    return _login_page("Username and password are required")
                
                # Authenticate user using the same logic as main app
                result = focusdb.login_user(username, password)
                if not result["ok"]:
                    return _login_page("Invalid credentials")
                
                user = result["user"]
                if user["role"] != "admin":
                    return _login_page("Access denied. Admin role required.")
                
                # Store user in session
                session['admin_user_id'] = user['id']
                session['admin_username'] = user['username']
                return redirect('/')
            
            return _login_page()
        except Exception as e:
            print(f"Login error: {e}")
            return _login_page(f"Login error: {str(e)}")

    def _login_page(error=""):
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>FocusTwin Admin Login</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:#0D0D0F;color:#e8e8ec;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;font-size:14px;min-height:100vh;display:flex;align-items:center;justify-content:center}}
  .login-card{{background:#111114;border:1px solid rgba(255,255,255,.07);border-radius:22px;padding:40px;width:400;box-shadow:0 20px 40px rgba(0,0,0,.5)}}
  .logo{{display:flex;align-items:center;gap:12px;margin-bottom:32px}}
  .logo-icon{{background:#6C63FF;border-radius:8px;width:32px;height:32px;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:900;color:#fff}}
  .logo-text{{font-size:15px;font-weight:800;color:#fff}}
  h2{{color:#fff;font-size:24px;font-weight:800;margin-bottom:8px}}
  .subtitle{{color:rgba(255,255,255,.38);font-size:13px;margin-bottom:32px}}
  label{{display:block;font-size:12px;color:rgba(255,255,255,.4);margin-bottom:6px}}
  input{{width:100%;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:8px;padding:12px 14px;color:#fff;font-size:14px;outline:none;transition:.15s;margin-bottom:16px}}
  input:focus{{border-color:#6C63FF}}
  .btn{{width:100%;background:#6C63FF;color:#fff;border:none;border-radius:10px;padding:14px;font-size:14px;font-weight:600;cursor:pointer;transition:.15s}}
  .btn:hover{{background:#5a52d5}}
  .error{{background:rgba(255,107,107,.12);border:1px solid rgba(255,107,107,.25);color:#FF6B6B;padding:12px;border-radius:8px;font-size:13px;margin-bottom:16px}}
</style>
</head>
<body>
<div class="login-card">
  <div class="logo">
    <div class="logo-icon">FT</div>
    <div class="logo-text">FocusTwin</div>
  </div>
  <h2>Admin Login</h2>
  <p class="subtitle">Enter your admin credentials to access the control panel</p>
  
  <form method="POST">
    {'<div class="error">' + error + '</div>' if error else ''}
    <label>Username</label>
    <input type="text" name="username" required autofocus>
    <label>Password</label>
    <input type="password" name="password" required>
    <button type="submit" class="btn">Sign In</button>
  </form>
</div>
</body>
</html>"""

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect('/login')

    # ── Dashboard ─────────────────────────────────────────────────────────────
    @app.route("/")
    @_require_admin_user
    def index():
        with focusdb._conn() as con:
            users_count   = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            msgs_count    = con.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
            progress_count= con.execute("SELECT COUNT(*) FROM progress_sync").fetchone()[0]
            recent_users  = [dict(r) for r in con.execute(
                "SELECT username, display_name, email, created_at, last_login "
                "FROM users ORDER BY created_at DESC LIMIT 5").fetchall()]
            recent_msgs   = [dict(r) for r in con.execute(
                "SELECT username, subject, category, sent_at "
                "FROM messages ORDER BY sent_at DESC LIMIT 5").fetchall()]

        def _row(u):
            login = u.get("last_login") or "—"
            return f"""<tr>
              <td><strong>{u['username']}</strong></td>
              <td>{u.get('display_name','')}</td>
              <td>{u.get('email','')}</td>
              <td>{u['created_at'][:16]}</td>
              <td>{login[:16] if login != '—' else '—'}</td>
            </tr>"""

        def _mrow(m):
            cat = m.get("category","general")
            colors = {"general":"badge-purple","feedback":"badge-teal","support":"badge-amber","bug":"badge-coral"}
            return f"""<tr>
              <td>{m.get('username','—')}</td>
              <td>{m['subject']}</td>
              <td><span class="badge {colors.get(cat,'badge-purple')}">{cat}</span></td>
              <td>{m['sent_at'][:16]}</td>
            </tr>"""

        body = f"""
        <div class="page-title">Dashboard</div>
        <div class="page-sub">FocusTwin database overview</div>
        <div class="stat-row">
          <div class="stat"><div class="stat-val">{users_count}</div><div class="stat-lbl">USERS</div></div>
          <div class="stat"><div class="stat-val">{msgs_count}</div><div class="stat-lbl">MESSAGES</div></div>
          <div class="stat"><div class="stat-val">{progress_count}</div><div class="stat-lbl">PROGRESS ROWS</div></div>
        </div>

        <div class="table-card">
          <div class="table-head"><h3>Recent Users</h3><a href="/users">View all →</a></div>
          <table><thead><tr><th>USERNAME</th><th>DISPLAY</th><th>EMAIL</th><th>JOINED</th><th>LAST LOGIN</th></tr></thead>
          <tbody>{"".join(_row(u) for u in recent_users) or '<tr><td colspan=5 class=empty>No users yet</td></tr>'}</tbody></table>
        </div>

        <div class="table-card">
          <div class="table-head"><h3>Recent Messages</h3><a href="/messages">View all →</a></div>
          <table><thead><tr><th>FROM</th><th>SUBJECT</th><th>CATEGORY</th><th>SENT</th></tr></thead>
          <tbody>{"".join(_mrow(m) for m in recent_msgs) or '<tr><td colspan=4 class=empty>No messages yet</td></tr>'}</tbody></table>
        </div>
        """
        return _page("dashboard", body)

    # ── Users ─────────────────────────────────────────────────────────────────
    @app.route("/users", methods=["GET", "POST"])
    @_require_admin_user
    def users():
        flash_ok = flash_err = ""

        if request.method == "POST":
            action = request.form.get("action")
            uid    = request.form.get("user_id")
            if action == "delete" and uid:
                try:
                    with focusdb._conn() as con:
                        con.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
                        con.execute("DELETE FROM progress_sync WHERE user_id=?", (uid,))
                        con.execute("DELETE FROM xp_events WHERE user_id=?", (uid,))
                        con.execute("DELETE FROM messages WHERE user_id=?", (uid,))
                        con.execute("DELETE FROM users WHERE id=?", (uid,))
                    flash_ok = f"User #{uid} deleted."
                except Exception as e:
                    flash_err = str(e)
            elif action == "create":
                uname = request.form.get("username","").strip()
                email = request.form.get("email","").strip()
                pw    = request.form.get("password","").strip()
                disp  = request.form.get("display_name","").strip()
                role  = request.form.get("role","user").strip()
                if uname and email and pw:
                    res = focusdb.register_user(uname, email, pw, disp, role)
                    if res["ok"]:
                        flash_ok = f"User '{uname}' created (ID {res['user_id']}, role: {role})."
                    else:
                        flash_err = f"Error: {res['error']}"
                else:
                    flash_err = "Username, email and password are required."

        all_users = focusdb.get_all_users()

        def _urow(u):
            login = u.get("last_login") or "—"
            dot   = f'<div style="width:8px;height:8px;border-radius:4px;background:{u.get("avatar_color","#6C63FF")};display:inline-block;margin-right:6px"></div>'
            role_badge = f'<span class="badge badge-purple" style="margin-left:6px">{u.get("role","user")}</span>'
            return f"""<tr>
              <td>{u['id']}</td>
              <td>{dot}<strong>{u['username']}</strong></td>
              <td>{u.get('display_name','')}</td>
              <td>{u.get('email','')}</td>
              <td>{role_badge}</td>
              <td>{u['created_at'][:16]}</td>
              <td>{login[:16] if login!='—' else '—'}</td>
              <td>
                <form method="POST" onsubmit="return confirm('Delete this user?')">
                  <input type="hidden" name="action" value="delete">
                  <input type="hidden" name="user_id" value="{u['id']}">
                  <button class="btn btn-danger" type="submit">Delete</button>
                </form>
              </td>
            </tr>"""

        body = f"""
        <div class="page-title">Users</div>
        <div class="page-sub">{len(all_users)} registered account(s)</div>

        <div class="form-card">
          <h3 style="color:#fff;margin-bottom:4px">Create User</h3>
          <p style="color:rgba(255,255,255,.35);font-size:12px">Add a new account directly from the admin panel</p>
          <form method="POST">
            <input type="hidden" name="action" value="create">
            <label>Username</label><input name="username" required>
            <label>Email</label><input name="email" type="email" required>
            <label>Display name (optional)</label><input name="display_name">
            <label>Role</label>
            <select name="role">
              <option value="student">Student</option>
              <option value="teacher">Teacher</option>
              <option value="admin">Admin</option>
            </select>
            <label>Password</label><input name="password" type="password" required>
            <div class="mt"><button class="btn btn-primary" type="submit">Create account</button></div>
          </form>
        </div>

        <div class="table-card">
          <div class="table-head"><h3>All Users</h3></div>
          <table><thead><tr><th>ID</th><th>USERNAME</th><th>DISPLAY</th><th>EMAIL</th><th>ROLE</th><th>JOINED</th><th>LAST LOGIN</th><th></th></tr></thead>
          <tbody>{"".join(_urow(u) for u in all_users) or '<tr><td colspan=7 class=empty>No users yet</td></tr>'}</tbody>
        </table></div>
        """
        return _page("users", body, flash_ok, flash_err)

    # ── Messages ──────────────────────────────────────────────────────────────
    @app.route("/messages", methods=["GET", "POST"])
    @_require_admin_user
    def messages():
        flash_ok = flash_err = ""
        if request.method == "POST":
            mid = request.form.get("msg_id")
            if mid:
                try:
                    with focusdb._conn() as con:
                        con.execute("DELETE FROM messages WHERE id=?", (mid,))
                    flash_ok = f"Message #{mid} deleted."
                except Exception as e:
                    flash_err = str(e)

        cat_filter = request.args.get("cat", "")
        with focusdb._conn() as con:
            if cat_filter:
                rows = [dict(r) for r in con.execute(
                    "SELECT * FROM messages WHERE category=? ORDER BY sent_at DESC", (cat_filter,)
                ).fetchall()]
            else:
                rows = [dict(r) for r in con.execute(
                    "SELECT * FROM messages ORDER BY sent_at DESC"
                ).fetchall()]

        cat_colors = {"general":"badge-purple","feedback":"badge-teal","support":"badge-amber","bug":"badge-coral"}
        cats = ["general","feedback","support","bug"]
        filter_links = " ".join(
            f'<a href="/messages?cat={c}" style="margin-right:8px"><span class="badge {cat_colors[c]}">{c}</span></a>'
            for c in cats
        )

        def _mrow(m):
            cat = m.get("category","general")
            return f"""<tr>
              <td>{m['id']}</td>
              <td>{m.get('username','—')}</td>
              <td><span class="badge {cat_colors.get(cat,'badge-purple')}">{cat}</span></td>
              <td><strong>{m['subject']}</strong><br><span style="color:rgba(255,255,255,.4);font-size:12px">{m['body'][:120]}</span></td>
              <td>{m['sent_at'][:16]}</td>
              <td>
                <form method="POST">
                  <input type="hidden" name="msg_id" value="{m['id']}">
                  <button class="btn btn-danger" type="submit">Delete</button>
                </form>
              </td>
            </tr>"""

        body = f"""
        <div class="page-title">Messages</div>
        <div class="page-sub">Filter: <a href="/messages">All</a> &nbsp; {filter_links}</div>
        <div class="table-card">
          <div class="table-head"><h3>{len(rows)} message(s)</h3></div>
          <table><thead><tr><th>ID</th><th>FROM</th><th>CATEGORY</th><th>CONTENT</th><th>SENT</th><th></th></tr></thead>
          <tbody>{"".join(_mrow(m) for m in rows) or '<tr><td colspan=6 class=empty>No messages</td></tr>'}</tbody>
        </table></div>
        """
        return _page("messages", body, flash_ok, flash_err)

    # ── Progress ──────────────────────────────────────────────────────────────
    @app.route("/progress")
    @_require_admin_user
    def progress():
        with focusdb._conn() as con:
            rows = [dict(r) for r in con.execute(
                "SELECT p.*, u.username FROM progress_sync p "
                "LEFT JOIN users u ON u.id=p.user_id "
                "ORDER BY p.synced_at DESC"
            ).fetchall()]

        def _prow(r):
            pct  = int((r['page']+1) / max(1, r['total']) * 100) if r['total'] else 0
            done = "✅" if r['done'] else ""
            bar  = f'<div class="progress-bar-bg"><div class="progress-bar-fill" style="width:{pct}%"></div></div>'
            return f"""<tr>
              <td>{r.get('username','—')}</td>
              <td>{r['book_id']}</td>
              <td>{r['page']+1} / {r['total']}</td>
              <td>{bar} {pct}%</td>
              <td>{r['xp']} XP</td>
              <td>{done}</td>
              <td>{r['synced_at'][:16]}</td>
            </tr>"""

        body = f"""
        <div class="page-title">Reading Progress</div>
        <div class="page-sub">{len(rows)} progress row(s) across all users</div>
        <div class="table-card">
          <div class="table-head"><h3>All Progress</h3></div>
          <table><thead><tr><th>USER</th><th>BOOK</th><th>PAGE</th><th>PROGRESS</th><th>XP</th><th>DONE</th><th>SYNCED</th></tr></thead>
          <tbody>{"".join(_prow(r) for r in rows) or '<tr><td colspan=7 class=empty>No progress data</td></tr>'}</tbody>
        </table></div>
        """
        return _page("progress", body)

    # ── Uploads ──────────────────────────────────────────────────────────────
    @app.route("/uploads", methods=["GET", "POST"])
    @_require_admin_user
    def uploads():
        flash_ok = flash_err = ""
        if request.method == "POST":
            upload_id = request.form.get("upload_id")
            if upload_id:
                try:
                    with focusdb._conn() as con:
                        # Get file path before deleting
                        upload = con.execute(
                            "SELECT file_path FROM file_uploads WHERE id=?",
                            (upload_id,)
                        ).fetchone()
                        
                        if upload and upload['file_path']:
                            import os
                            try:
                                os.remove(upload['file_path'])
                            except OSError:
                                pass
                        
                        # Delete database record
                        con.execute("DELETE FROM file_uploads WHERE id=?", (upload_id,))
                    flash_ok = f"Upload #{upload_id} deleted."
                except Exception as e:
                    flash_err = str(e)

        with focusdb._conn() as con:
            rows = [dict(r) for r in con.execute(
                "SELECT f.*, u.username FROM file_uploads f "
                "LEFT JOIN users u ON u.id=f.user_id "
                "ORDER BY f.created_at DESC"
            ).fetchall()]

        def _format_size(size_bytes):
            if size_bytes == 0:
                return "0 B"
            size_names = ["B", "KB", "MB", "GB"]
            i = 0
            size = float(size_bytes)
            while size >= 1024.0 and i < len(size_names) - 1:
                size /= 1024.0
                i += 1
            return f"{size:.1f} {size_names[i]}"

        def _urow(r):
            status_colors = {
                "completed": "badge-teal",
                "uploading": "badge-amber",
                "failed": "badge-coral"
            }
            status_badge = f'<span class="badge {status_colors.get(r["upload_status"], "badge-purple")}">{r["upload_status"]}</span>'
            return f"""<tr>
              <td>{r['id']}</td>
              <td>{r.get('username','—')}</td>
              <td><strong>{r['original_name']}</strong><br><span style="color:rgba(255,255,255,.4);font-size:12px">{r['stored_name']}</span></td>
              <td>{_format_size(r['file_size'])}</td>
              <td>{r['mime_type']}</td>
              <td>{status_badge}</td>
              <td>{r['created_at'][:16]}</td>
              <td>
                <form method="POST" onsubmit="return confirm('Delete this upload?')">
                  <input type="hidden" name="upload_id" value="{r['id']}">
                  <button class="btn btn-danger" type="submit">Delete</button>
                </form>
              </td>
            </tr>"""

        body = f"""
        <div class="page-title">File Uploads</div>
        <div class="page-sub">{len(rows)} upload(s) across all users</div>
        <div class="table-card">
          <div class="table-head"><h3>All Uploads</h3></div>
          <table><thead><tr><th>ID</th><th>USER</th><th>FILE</th><th>SIZE</th><th>TYPE</th><th>STATUS</th><th>UPLOADED</th><th></th></tr></thead>
          <tbody>{"".join(_urow(r) for r in rows) or '<tr><td colspan=8 class=empty>No uploads yet</td></tr>'}</tbody>
        </table></div>
        """
        return _page("uploads", body, flash_ok, flash_err)

    # ── Files API ──────────────────────────────────────────────────────────────
    @app.route("/api/files")
    @_require_admin_user
    def api_files():
        """Get list of all files in the database."""
        with focusdb._conn() as con:
            rows = [dict(r) for r in con.execute(
                "SELECT f.*, u.username FROM file_uploads f "
                "LEFT JOIN users u ON u.id=f.user_id "
                "ORDER BY f.created_at DESC"
            ).fetchall()]
        return jsonify(rows)

    @app.route("/api/files/<int:file_id>/download")
    @_require_admin_user
    def api_download_file(file_id):
        """Download a file by ID."""
        with focusdb._conn() as con:
            upload = con.execute(
                "SELECT * FROM file_uploads WHERE id=?",
                (file_id,)
            ).fetchone()
        
        if not upload:
            return Response("File not found", 404)
        
        upload = dict(upload)
        file_path = upload['file_path']
        
        # Check if file exists
        import os
        if not os.path.exists(file_path):
            return Response("File not found on disk", 404)
        
        # Stream the file
        def generate():
            with open(file_path, 'rb') as f:
                while chunk := f.read(8192):
                    yield chunk
        
        return Response(
            generate(),
            mimetype=upload['mime_type'],
            headers={
                'Content-Disposition': f'attachment; filename="{upload["original_name"]}"',
                'Content-Length': str(upload['file_size'])
            }
        )

    # ── JSON API ──────────────────────────────────────────────────────────────
    @app.route("/api/stats")
    @_require_admin_user
    def api_stats():
        with focusdb._conn() as con:
            return jsonify({
                "users":    con.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "messages": con.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
                "progress": con.execute("SELECT COUNT(*) FROM progress_sync").fetchone()[0],
            })

    return app


# ─────────────────────────────────────────────────────────────────────────────
#  Lifecycle
# ─────────────────────────────────────────────────────────────────────────────

def start(host: str = "0.0.0.0", port: int = 5050,
          admin_user: str = "admin", admin_pass: str = "focustwin"):
    global _server_thread, _flask_app, _running, _host, _port, _admin_user, _admin_pass
    if _running:
        return
    _host       = host
    _port       = port
    _admin_user = admin_user
    _admin_pass = admin_pass
    _flask_app  = _make_app()
    _running    = True

    import logging
    log = logging.getLogger("werkzeug")
    log.setLevel(logging.ERROR)   # suppress request logs in the Flet console

    def _run():
        _flask_app.run(host=_host, port=_port, use_reloader=False, threaded=True)

    _server_thread = threading.Thread(target=_run, daemon=True)
    _server_thread.start()


def stop():
    global _running
    _running = False
    # Flask dev server can't be cleanly stopped from outside — it exits with the process


def is_running() -> bool:
    return _running and (_server_thread is not None and _server_thread.is_alive())


def get_url() -> str:
    import socket
    try:
        hostname = socket.gethostbyname(socket.gethostname())
    except Exception:
        hostname = "localhost"
    return f"http://{hostname}:{_port}"