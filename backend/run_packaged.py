"""Entry point for PyInstaller-packaged CircuitMind AI (.exe).

When the exe starts, it auto-opens the user's browser. The frontend is
served from the bundled web/ directory (the built Vite SPA).
"""
from __future__ import annotations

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
    if getattr(sys, "frozen", False):
        threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        log_level="info",
        reload=False,
    )