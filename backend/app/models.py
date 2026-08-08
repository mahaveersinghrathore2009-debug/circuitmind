"""SQLAlchemy models.

The circuit itself is stored as a structured JSON project specification
(board, components, connections) on the Project row — exactly the design's
"AI proposes, engine validates, structured data" principle. Components live
in a local library (built-in + user-created custom parts).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Project(Base):
    """A user project: structured circuit spec + generated firmware."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    board: Mapped[str] = mapped_column(String(40), default="arduino_uno")
    # Structured project specification (the single source of truth):
    # {"components": [...], "connections": [...], "canvas": {...}}
    circuit: Mapped[dict] = mapped_column(JSON, default=dict)
    # {"code": str, "language": str, "sync_hash": str, "mapping": {...}}
    firmware: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(16), default="active")  # draft|active|archived
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    messages: Mapped[list[ChatMessage]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class Component(Base):
    """A part in the local component library (built-in or custom)."""

    __tablename__ = "components"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    category: Mapped[str] = mapped_column(String(40), index=True)
    subcategory: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")
    component_type: Mapped[str] = mapped_column(String(16), default="builtin")  # builtin|custom
    manufacturer: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    version: Mapped[str] = mapped_column(String(16), default="1.0.0")
    author: Mapped[str] = mapped_column(String(80), default="CircuitMind")
    license: Mapped[str] = mapped_column(String(40), default="MIT")

    # Electrical / structural data used by the deterministic validation engine.
    pins: Mapped[list] = mapped_column(JSON, default=list)  # [{id,name,caps:[...],voltage,direction}]
    voltage_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    voltage_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_ma: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    interface: Mapped[str] = mapped_column(String(24), default="digital")
    needs_power: Mapped[bool] = mapped_column(Boolean, default=True)
    needs_driver: Mapped[bool] = mapped_column(Boolean, default=False)  # e.g. motors
    needs_resistor: Mapped[bool] = mapped_column(Boolean, default=False)  # e.g. LEDs
    sim_capable: Mapped[bool] = mapped_column(Boolean, default=False)
    sim_model: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    datasheet_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ChatMessage(Base):
    """One turn in a project's AI conversation."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    role: Mapped[str] = mapped_column(String(12), default="user")
    content: Mapped[str] = mapped_column(Text, default="")
    model: Mapped[str] = mapped_column(String(64), default="offline-engine")
    used_ai: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    project: Mapped[Optional[Project]] = relationship(back_populates="messages")
