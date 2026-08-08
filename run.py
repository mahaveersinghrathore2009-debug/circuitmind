"""CircuitMind AI — start the backend.

    py run.py            → http://127.0.0.1:8123  (API docs at /docs)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

import uvicorn  # noqa: E402

from app.config import settings  # noqa: E402

if __name__ == "__main__":
    print(f"\n  [CM] CircuitMind AI v{settings.version}")
    print(f"  API:      http://{settings.host}:{settings.port}")
    print(f"  Docs:     http://{settings.host}:{settings.port}/docs")
    print(f"  DB:       {settings.database_url}\n")
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=True)
