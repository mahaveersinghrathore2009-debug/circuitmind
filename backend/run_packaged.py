"""Entry point for CircuitMind AI when serving the built UI.

Used by the PyInstaller .exe and by start.bat (source installs). When the
app starts it auto-opens the user's browser. The frontend is served from
frontend/dist (or the bundled web/ directory when frozen).
"""
from __future__ import annotations

import os
import sys
import threading
import time
import webbrowser

import uvicorn  # noqa: F401 — PyInstaller traces this at the top level

from app.config import settings
from app.main import app


def _open_browser() -> None:
    time.sleep(1.5)
    webbrowser.open(f"http://{settings.host}:{settings.port}")


if __name__ == "__main__":
    # Open the browser for the exe and for source installs (start.bat)
    if getattr(sys, "frozen", False) or os.environ.get("CIRCUITMIND_SERVE_WEB") == "1":
        threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        log_level="info",
        reload=False,
    )