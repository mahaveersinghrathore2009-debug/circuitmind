"""Circuit routes — validation engine and validated AI actions."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.planner import apply_action
from ..boards import BOARDS
from ..core.validation import validate_circuit
from ..database import get_db
from ..models import Component
from ..schemas import CircuitSpec, ValidationReport

router = APIRouter(prefix="/api/v1", tags=["circuits"])


def _custom_components(db: Session) -> list[dict]:
    rows = db.query(Component).filter(Component.component_type == "custom").all()
    return [{"slug": r.slug, "name": r.name, "category": r.category, "pins": r.pins,
             "voltage_min": r.voltage_min, "voltage_max": r.voltage_max,
             "interface": r.interface, "needs_power": r.needs_power,
             "needs_driver": r.needs_driver, "needs_resistor": r.needs_resistor}
            for r in rows]


@router.post("/circuits/validate", response_model=ValidationReport)
def validate(spec: CircuitSpec, db: Session = Depends(get_db)):
    return validate_circuit(
        spec.board,
        [c.model_dump() for c in spec.components],
        spec.model_dump_conns(),
        _custom_components(db),
    )


class ActionBody(BaseModel):
    circuit: CircuitSpec
    action: dict


class TickBody(BaseModel):
    circuit: CircuitSpec
    t: float = 0.0
    inputs: dict = {}


@router.post("/simulations/tick")
def simulation_tick(body: TickBody, db: Session = Depends(get_db)):
    """Run the virtual simulator for one instant of virtual time."""
    from ..simulation.engine import simulate_tick

    return simulate_tick(
        body.circuit.board,
        [c.model_dump() for c in body.circuit.components],
        body.circuit.model_dump_conns(),
        body.t,
        body.inputs,
        _custom_components(db),
    )


@router.post("/circuits/actions")
def action(body: ActionBody, db: Session = Depends(get_db)):
    """Apply one validated action (ADD_COMPONENT, CONNECT_PINS, ...)."""
    result = apply_action(
        {"board": body.circuit.board,
         "components": [c.model_dump() for c in body.circuit.components],
         "connections": body.circuit.model_dump_conns()},
        body.action,
        _custom_components(db),
    )
    return result


@router.get("/boards")
def list_boards():
    return [{"id": bid, "name": b["name"], "voltage": b["voltage"],
             "pwm_pins": b.get("pwm_pins", []), "i2c": b.get("i2c"), "rows": b["rows"]}
            for bid, b in BOARDS.items()]


@router.get("/boards/{board_id}")
def get_board(board_id: str):
    b = BOARDS.get(board_id)
    if not b:
        raise HTTPException(404, "Unknown board")
    return {"id": board_id, **b}
