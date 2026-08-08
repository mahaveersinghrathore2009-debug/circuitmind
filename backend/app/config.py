"""CircuitMind AI — local-first configuration.

Everything runs on the user's machine. Override via CIRCUITMIND_* env vars
or a backend/.env file. No cloud, no accounts, no telemetry.
"""
import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent.parent  # backend/

DATA_DIR = APP_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CIRCUITMIND_", env_file=".env", extra="ignore")

    app_name: str = "CircuitMind AI"
    version: str = "0.1.0"
    host: str = "127.0.0.1"
    port: int = 8123
    database_url: str = f"sqlite:///{DATA_DIR / 'circuitmind.db'}"

    # Local AI providers — both optional; a fully offline engine is the fallback.
    lm_studio_url: str = "http://127.0.0.1:1234"     # LM Studio OpenAI-compatible server
    lm_studio_model: str = "qwen2.5-3b-instruct"
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:3b"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,null"


settings = Settings()
