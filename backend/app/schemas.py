"""Pydantic schemas for the CircuitMind API (v1)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


# ---------- Component library ----------

class PinDef(BaseModel):
    id: str
    name: str = ""
    caps: list[str] = Field(default_factory=list)  # power_5v|power_3v3|ground|digital_*|analog_*|pwm|i2c_*|spi_*|uart_*
    voltage: Optional[float] = None
    direction: str = "io"  # in|out|io|power|ground


class ComponentOut(BaseModel):
    id: int
    slug: str
    name: str
    category: str
    subcategory: Optional[str] = None
    description: str = ""
    component_type: str = "builtin"
    manufacturer: Optional[str] = None
    version: str = "1.0.0"
    author: str = "CircuitMind"
    pins: list[PinDef] = Field(default_factory=list)
    voltage_min: Optional[float] = None
    voltage_max: Optional[float] = None
    current_ma: Optional[float] = None
    interface: str = "digital"
    needs_power: bool = True
    needs_driver: bool = False
    needs_resistor: bool = False
    sim_capable: bool = False
    datasheet_url: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ComponentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    category: str = Field(default="custom")
    subcategory: Optional[str] = None
    description: str = ""
    manufacturer: Optional[str] = None
    version: str = "1.0.0"
    author: str = "Me"
    pins: list[PinDef] = Field(default_factory=list)
    voltage_min: Optional[float] = None
    voltage_max: Optional[float] = None
    current_ma: Optional[float] = None
    interface: str = "digital"
    needs_power: bool = True
    needs_driver: bool = False
    needs_resistor: bool = False
    sim_capable: bool = False
    datasheet_url: Optional[str] = None


# ---------- Circuit / structured project specification ----------

class PinRef(BaseModel):
    """A reference to one pin: component id (or "board") + pin id."""
    component: str = Field(min_length=1)
    pin: str = Field(min_length=1)


class CanvasItem(BaseModel):
    id: str
    x: float = 0
    y: float = 0
    rotation: int = 0


class CircuitComponent(BaseModel):
    id: str = Field(min_length=1)          # instance id, e.g. "c1"
    part: str = Field(min_length=1)        # library slug, e.g. "led"
    ref: str = Field(default="")           # designator, e.g. "LED1"
    value: Optional[str] = None
    canvas: CanvasItem = Field(default_factory=lambda: CanvasItem(id=""))


class Connection(BaseModel):
    id: str = Field(default="")
    from_: PinRef = Field(alias="from")
    to: PinRef


class CircuitSpec(BaseModel):
    board: str = "arduino_uno"
    components: list[CircuitComponent] = Field(default_factory=list)
    connections: list[Connection] = Field(default_factory=list)

    def model_dump_conns(self) -> list[dict]:
        return [c.model_dump(by_alias=True) for c in self.connections]


# ---------- Validation ----------

class ValidationIssue(BaseModel):
    code: str
    severity: Literal["error", "warning", "info"]
    message: str
    fix: str = ""
    where: str = ""


class ValidationReport(BaseModel):
    valid: bool
    score: int = 100
    issues: list[ValidationIssue] = Field(default_factory=list)
    summary: str = ""


# ---------- Firmware ----------

class FirmwareResult(BaseModel):
    language: str = "arduino"
    code: str = ""
    mapping: dict[str, str] = Field(default_factory=dict)  # ref -> pin name
    sync_hash: str = ""
    out_of_date: bool = False


# ---------- BOM / build guide ----------

class BomLine(BaseModel):
    part: str
    name: str
    category: str
    qty: int = 1
    required: bool = True
    notes: str = ""


class BuildStep(BaseModel):
    step: int
    text: str
    from_ref: str = ""
    from_pin: str = ""
    to_ref: str = ""
    to_pin: str = ""


# ---------- AI ----------

class PlanRequest(BaseModel):
    idea: str = Field(min_length=3, max_length=2000)
    project_name: Optional[str] = None


class PlanResult(BaseModel):
    project_id: Optional[int] = None
    board: str
    name: str
    explanation: str = ""
    components: list[CircuitComponent] = Field(default_factory=list)
    connections: list[Connection] = Field(default_factory=list)
    validation: ValidationReport
    ai: str = "offline-engine"


class ExplainRequest(BaseModel):
    topic: str = Field(min_length=1)  # component slug, pin, connection or free text
    circuit: Optional[CircuitSpec] = None


class ExplainResult(BaseModel):
    what: str = ""
    why: str = ""
    how: str = ""
    if_removed: str = ""
    mistakes: str = ""
    ai: str = "offline-engine"


class ChatTurn(BaseModel):
    role: str
    content: str
    created_at: Optional[datetime] = None


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str = ""
    board: str = "arduino_uno"
    circuit: dict[str, Any] = Field(default_factory=dict)
    firmware: dict[str, Any] = Field(default_factory=dict)
    status: str = "active"
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectCreate(BaseModel):
    name: str = Field(default="Untitled Project", max_length=160)
    description: str = ""
    board: str = "arduino_uno"
    template: Optional[str] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    board: Optional[str] = None
    circuit: Optional[dict[str, Any]] = None
    firmware: Optional[dict[str, Any]] = None
    status: Optional[str] = None
