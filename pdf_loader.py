"""
pdf_loader.py — Downloads PDFs from Google Drive or direct URLs.

Handles:
  • Google Drive share links  (drive.google.com/file/d/{id}/view)
  • Google Drive direct links (drive.google.com/uc?id={id})
  • Any direct HTTPS PDF URL

Usage:
    from pdf_loader import load_pdf_link, download_pdf

    url = load_pdf_link("atomic_habits")   # reads book_links.json
    ok, msg = download_pdf("atomic_habits", url, on_progress=cb)
"""

import json
import os
import re
import threading
import urllib.request
import urllib.parse

LINKS_FILE = os.path.join(os.path.dirname(__file__), "book_links.json")


def load_pdf_link(book_id: str) -> str:
    """Return the configured URL for book_id, or '' if not set."""
    try:
        with open(LINKS_FILE) as f:
            data = json.load(f)
        return data.get(book_id, "")
    except Exception:
        return ""


def _gdrive_direct(url: str) -> str:
    """Convert any Google Drive share URL to a direct-download URL."""
    # Pattern: /file/d/{id}/
    m = re.search(r"/file/d/([a-zA-Z0-9_-]+)", url)
    if m:
        fid = m.group(1)
        return f"https://drive.google.com/uc?export=download&id={fid}&confirm=t"
    # Pattern: id={id}
    m = re.search(r"[?&]id=([a-zA-Z0-9_-]+)", url)
    if m:
        fid = m.group(1)
        return f"https://drive.google.com/uc?export=download&id={fid}&confirm=t"
    return url


def download_pdf(
    book_id:     str,
    url:         str,
    cache_path:  str,
    on_progress: callable = None,   # on_progress(pct: float, msg: str)
    on_done:     callable = None,   # on_done(success: bool, error: str)
):
    """
    Download PDF in a background thread.
    Calls on_progress(pct 0-100, status_str) periodically.
    Calls on_done(True, "") or on_done(False, error_msg) when finished.
    """

    def _run():
        try:
            direct = _gdrive_direct(url) if "drive.google.com" in url else url

            if on_progress:
                on_progress(0, "Connecting…")

            req = urllib.request.Request(
                direct,
                headers={
                    "User-Agent": "Mozilla/5.0",
                    "Accept": "application/pdf,*/*",
                },
            )

            # Google Drive large-file confirm cookie handling
            with urllib.request.urlopen(req, timeout=30) as resp:
                content_type = resp.headers.get("Content-Type", "")
                # If Google returns HTML (virus-scan gate), try confirm param
                if "html" in content_type and "drive.google.com" in direct:
                    m = re.search(r"/file/d/([a-zA-Z0-9_-]+)", url)
                    if not m:
                        m = re.search(r"[?&]id=([a-zA-Z0-9_-]+)", url)
                    if m:
                        fid = m.group(1)
                        direct = (
                            f"https://drive.google.com/uc"
                            f"?export=download&id={fid}&confirm=t&uuid=1"
                        )
                        req  = urllib.request.Request(direct, headers={"User-Agent": "Mozilla/5.0"})
                        resp = urllib.request.urlopen(req, timeout=60)

                total = int(resp.headers.get("Content-Length", 0))
                downloaded = 0
                chunk = 65536  # 64 KB

                tmp_path = cache_path + ".tmp"
                with open(tmp_path, "wb") as f:
                    while True:
                        buf = resp.read(chunk)
                        if not buf:
                            break
                        f.write(buf)
                        downloaded += len(buf)
                        if on_progress and total:
                            pct = downloaded / total * 100
                            mb  = downloaded / 1_048_576
                            on_progress(pct, f"{mb:.1f} MB / {total/1_048_576:.1f} MB")
                        elif on_progress:
                            mb = downloaded / 1_048_576
                            on_progress(-1, f"{mb:.1f} MB downloaded…")

            os.replace(tmp_path, cache_path)

            if on_progress:
                on_progress(100, "Done")
            if on_done:
                on_done(True, "")

        except Exception as exc:
            if on_done:
                on_done(False, str(exc))

    t = threading.Thread(target=_run, daemon=True)
    t.start()