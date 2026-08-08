"""Project routes — CRUD, circuit storage, firmware sync, BOM, build guide."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..core.validation import validate_circuit
from ..data.components import TEMPLATES
from ..database import get_db
from ..firmware.arduino import generate_arduino, is_out_of_date
from ..models import ChatMessage, Component, Project
from ..schemas import (
    BuildStep,
    FirmwareResult,
    PlanResult,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
    ValidationReport,
)
from ..services.bom import bom_to_csv, generate_bom
from ..services.build_guide import generate_build_guide
from .circuits import _custom_components

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


def _project_or_404(db: Session, pid: int) -> Project:
    p = db.get(Project, pid)
    if not p:
        raise HTTPException(404, "Project not found")
    return p


@router.get("", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.updated_at.desc()).all()


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(body: ProjectCreate, db: Session = Depends(get_db)):
    circuit = {"components": [], "connections": []}
    if body.template and body.template in TEMPLATES:
        tpl = TEMPLATES[body.template]
        circuit = {"components": tpl["components"], "connections": tpl["connections"]}
        body = ProjectCreate(name=body.name or tpl["name"], description=body.description or tpl["explanation"],
                             board=tpl["board"], template=body.template)
    p = Project(name=body.name, description=body.description, board=body.board, circuit=circuit)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.get("/templates")
def list_templates():
    return [{"slug": s, "name": t["name"], "board": t["board"], "explanation": t["explanation"]}
            for s, t in TEMPLATES.items()]


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    return _project_or_404(db, project_id)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, body: ProjectUpdate, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    data = body.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    db.delete(p)
    db.commit()
    return Response(status_code=204)


@router.post("/{project_id}/validate", response_model=ValidationReport)
def validate_project(project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    return validate_circuit(p.board, p.circuit.get("components", []), p.circuit.get("connections", []),
                            _custom_components(db))


@router.post("/{project_id}/firmware", response_model=FirmwareResult)
def project_firmware(project_id: int, db: Session = Depends(get_db)):
    """Generate firmware for the project's current circuit and save it.

    If the wiring changed since the last generation, out_of_date=true —
    that is the code ↔ circuit synchronization signal the UI shows.
    """
    p = _project_or_404(db, project_id)
    result = generate_arduino(p.board, p.circuit.get("components", []), p.circuit.get("connections", []),
                              _custom_components(db))
    result["out_of_date"] = is_out_of_date(p.firmware, p.board, p.circuit.get("components", []),
                                           p.circuit.get("connections", []))
    p.firmware = result
    db.commit()
    return result


@router.get("/{project_id}/bom")
def project_bom(project_id: int, format: str = "json", db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    lines = generate_bom(p.board, p.circuit.get("components", []), _custom_components(db))
    if format == "csv":
        return Response(content=bom_to_csv(lines), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="bom-{p.id}.csv"'})
    return {"items": lines, "total": sum(l["qty"] for l in lines)}


@router.get("/{project_id}/build-guide", response_model=list[BuildStep])
def project_build_guide(project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    return generate_build_guide(p.board, p.circuit.get("components", []), p.circuit.get("connections", []),
                                _custom_components(db))


@router.get("/{project_id}/messages")
def project_messages(project_id: int, db: Session = Depends(get_db)):
    _project_or_404(db, project_id)
    rows = db.query(ChatMessage).filter(ChatMessage.project_id == project_id).order_by(ChatMessage.created_at).all()
    return [{"role": m.role, "content": m.content, "model": m.model, "created_at": m.created_at.isoformat()} for m in rows]


@router.post("/{project_id}/messages")
def add_message(project_id: int, role: str = "user", content: str = "", db: Session = Depends(get_db)):
    _project_or_404(db, project_id)
    m = ChatMessage(project_id=project_id, role=role, content=content)
    db.add(m)
    db.commit()
    return {"ok": True}


def save_plan_as_project(name: str, description: str, board: str, components: list[dict],
                         connections: list[dict], explanation: str, db: Session) -> Project:
    p = Project(name=name, description=explanation or description, board=board,
                circuit={"components": json.loads(json.dumps(components)),
                         "connections": json.loads(json.dumps(connections))})
    db.add(p)
    db.commit()
    db.refresh(p)
    return p
