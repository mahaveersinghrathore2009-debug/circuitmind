"""AI Provider interface.

CircuitMind is not hard-wired to one AI. The default is LM Studio (local,
free, offline). If no local server is running, a deterministic offline engine
takes over so the app is always fully functional.

   AIProvider (interface)
      ├── LMStudioProvider   (http://127.0.0.1:1234, OpenAI-compatible)
      ├── OllamaProvider     (http://127.0.0.1:11434)
      └── OfflineProvider    (rule-based fallback, zero dependencies)
"""
from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod

import httpx

from ..config import settings

log = logging.getLogger("circuitmind.ai")


class AIProvider(ABC):
    name: str = "ai"

    @abstractmethod
    def generate(self, system: str, user: str, *, temperature: float = 0.2, max_tokens: int = 1200) -> str:
        """Return raw text completion."""

    def generate_json(self, system: str, user: str, *, temperature: float = 0.0) -> dict | None:
        text = self.generate(system, user, temperature=temperature)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # tolerate ```json fences
            start, end = text.find("{"), text.rfind("}")
            if start >= 0 and end > start:
                try:
                    return json.loads(text[start : end + 1])
                except json.JSONDecodeError:
                    pass
            log.warning("AI returned non-JSON: %.120s", text)
            return None


class LMStudioProvider(AIProvider):
    name = "lm-studio"

    def __init__(self, url: str | None = None, model: str | None = None):
        self.url = (url or settings.lm_studio_url).rstrip("/")
        self.model = model or settings.lm_studio_model

    def generate(self, system: str, user: str, *, temperature: float = 0.2, max_tokens: int = 1200) -> str:
        resp = httpx.post(
            f"{self.url}/v1/chat/completions",
            json={
                "model": self.model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


class OllamaProvider(AIProvider):
    name = "ollama"

    def __init__(self, url: str | None = None, model: str | None = None):
        self.url = (url or settings.ollama_url).rstrip("/")
        self.model = self._discover_model() or model or settings.ollama_model

    def _discover_model(self) -> str | None:
        """Use whatever model is actually installed on the user's machine."""
        try:
            resp = httpx.get(f"{self.url}/api/tags", timeout=3)
            resp.raise_for_status()
            models = [m.get("name", "") for m in resp.json().get("models", [])]
            if not models:
                return None
            for m in models:  # prefer a model in the configured family
                if settings.ollama_model.split(":")[0] in m:
                    return m
            return models[0]
        except Exception:
            return None

    def generate(self, system: str, user: str, *, temperature: float = 0.2, max_tokens: int = 1200) -> str:
        resp = httpx.post(
            f"{self.url}/api/chat",
            json={
                "model": self.model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "stream": False,
                "options": {"temperature": temperature, "num_predict": max_tokens},
            },
            timeout=300,
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]


class OfflineProvider(AIProvider):
    """Deterministic fallback. Used when no local model server is running."""

    name = "offline-engine"

    def generate(self, system: str, user: str, *, temperature: float = 0.2, max_tokens: int = 1200) -> str:
        return ""


def _probe(url: str, path: str = "", timeout: float = 1.2) -> bool:
    try:
        httpx.get(url + path, timeout=timeout).raise_for_status()
        return True
    except Exception:
        return False


def detect_provider() -> AIProvider:
    """Pick the best available provider: LM Studio → Ollama → offline."""
    if _probe(settings.lm_studio_url):
        try:
            p = LMStudioProvider()
            p.generate("Reply with exactly: OK", "ping", max_tokens=5)
            return p
        except Exception:
            log.debug("LM Studio reachable but not serving completions")
    # Probe the real Ollama API, not just the port.
    if _probe(settings.ollama_url, path="/api/version"):
        return OllamaProvider()
    return OfflineProvider()


def ai_status() -> dict:
    lm = _probe(settings.lm_studio_url)
    ol = _probe(settings.ollama_url, path="/api/version")
    if lm:
        try:
            p = LMStudioProvider()
            p.generate("Reply with exactly: OK", "ping", max_tokens=5)
            return {"provider": "lm-studio", "url": settings.lm_studio_url, "model": settings.lm_studio_model, "available": True}
        except Exception:
            pass
    if ol:
        try:
            p = OllamaProvider()
            return {"provider": "ollama", "url": settings.ollama_url, "model": p.model, "available": True}
        except Exception:
            pass
    return {"provider": "offline-engine", "url": None, "model": None, "available": True}
