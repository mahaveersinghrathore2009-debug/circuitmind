"""CircuitMind AI — local-first electronics project builder.

Idea → Design → Wire → Simulate → Code → Build → Learn.
Everything runs on the user's machine. No accounts, no cloud, no telemetry.
"""
import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import Base, SessionLocal, engine
from .routers import ai, circuits, components, projects
from .seed import seed_components

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("circuitmind")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seeded = seed_components(db)
    if seeded:
        log.info("Seeded %d built-in components", seeded)
    from .ai.provider import ai_status
    status = ai_status()
    log.info("AI provider: %s", status["provider"])
    log.info("CircuitMind ready at http://%s:%d  (docs at /docs)", settings.host, settings.port)
    yield


app = FastAPI(
    title="CircuitMind AI",
    description="Local-first visual electronics project builder with an AI copilot.",
    version=settings.version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (components.router, circuits.router, projects.router, ai.router):
    app.include_router(router)


# ── packaged / self-contained web  ───────────────────────────────────────

_WEB_DIR: Path | None = None


def _resolve_web_dir() -> None:
    """Resolve the built SPA directory once at startup."""
    global _WEB_DIR
    if getattr(sys, "frozen", False):
        d = Path(sys._MEIPASS) / "web"
    elif os.environ.get("CIRCUITMIND_SERVE_WEB") == "1":
        d = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
    else:
        _WEB_DIR = None
        return
    _WEB_DIR = d if (d / "index.html").is_file() else None


_resolve_web_dir()


@app.get("/")
def root():
    if _WEB_DIR is not None:
        return FileResponse(str(_WEB_DIR / "index.html"), media_type="text/html")
    return {
        "app": settings.app_name,
        "version": settings.version,
        "tagline": "Idea → Design → Wire → Simulate → Code → Build → Learn",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    from .ai.provider import ai_status
    return {"status": "ok", "version": settings.version, "ai": ai_status()}


def _mount_spa(app: FastAPI) -> None:
    """Catch-all for the SPA and its assets, registered LAST so API routes,
    Swagger and /health take precedence."""
    if _WEB_DIR is None:
        return
    web_dir = _WEB_DIR  # capture in closure — stable after startup

    @app.get("/{full_path:path}")
    async def ui_spa(full_path: str):
        # Guard against path traversal: only serve content under web_dir
        requested = (web_dir / full_path).resolve()
        try:
            requested.relative_to(web_dir.resolve())
        except ValueError:
            return FileResponse(str(web_dir / "index.html"), media_type="text/html")
        if requested.is_file() and requested.suffix != "":
            return FileResponse(str(requested))
        return FileResponse(str(web_dir / "index.html"), media_type="text/html")


# Gate: frozen exe or CIRCUITMIND_SERVE_WEB=1 (for packaging/testing)
if getattr(sys, "frozen", False) or os.environ.get("CIRCUITMIND_SERVE_WEB") == "1":
    _mount_spa(app)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.host, port=settings.port)
