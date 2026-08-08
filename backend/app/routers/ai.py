"""AI routes — planner, explainer, chat, status."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..ai.explain import explain_topic
from ..ai.planner import plan_project
from ..ai.provider import ai_status, detect_provider
from ..core.validation import validate_circuit
from ..database import get_db
from ..models import ChatMessage, Project
from ..schemas import ExplainRequest, ExplainResult, PlanRequest, PlanResult
from .circuits import _custom_components
from .projects import save_plan_as_project

log = logging.getLogger("circuitmind.ai")

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


@router.get("/status")
def status():
    return ai_status()


@router.post("/plan", response_model=PlanResult)
def plan(body: PlanRequest, db: Session = Depends(get_db)):
    """Idea → validated project. The AI proposes; the engine validates."""
    provider = detect_provider()
    plan = plan_project(body.idea, provider, _custom_components(db))

    project = save_plan_as_project(
        name=body.project_name or plan["name"],
        description=body.idea,
        board=plan["board"],
        components=plan["components"],
        connections=plan["connections"],
        explanation=plan["explanation"],
        db=db,
    )
    db.add(ChatMessage(project_id=project.id, role="user", content=body.idea, used_ai=False))
    db.add(ChatMessage(project_id=project.id, role="assistant", content=plan["explanation"],
                       model=plan["ai"], used_ai=plan["ai"] != "offline-engine"))
    db.commit()

    return PlanResult(
        project_id=project.id,
        board=plan["board"],
        name=plan["name"],
        explanation=plan["explanation"],
        components=plan["components"],
        connections=plan["connections"],
        validation=plan["validation"],
        ai=plan["ai"],
    )


@router.post("/explain", response_model=ExplainResult)
def explain(body: ExplainRequest, db: Session = Depends(get_db)):
    provider = detect_provider()
    circuit = None
    if body.circuit:
        circuit = {"board": body.circuit.board,
                   "components": [c.model_dump() for c in body.circuit.components],
                   "connections": body.circuit.model_dump_conns()}
    result = explain_topic(body.topic, provider, circuit, _custom_components(db))
    return result


@router.post("/projects/{project_id}/chat")
def project_chat(project_id: int, message: str, db: Session = Depends(get_db)):
    """Ask about a specific project. Deterministic answer + optional LLM context."""
    p = db.get(Project, project_id)
    if not p:
        return {"error": "Project not found"}
    provider = detect_provider()
    report = validate_circuit(p.board, p.circuit.get("components", []), p.circuit.get("connections", []),
                              _custom_components(db))
    db.add(ChatMessage(project_id=project_id, role="user", content=message, used_ai=False))
    if provider.name != "offline-engine":
        try:
            answer = provider.generate(
                "You are CircuitMind's project assistant. Be brief and beginner-friendly.",
                f"Project: {p.name}. Circuit report: {report['summary']}. Question: {message}",
                temperature=0.4, max_tokens=400,
            )
            model, used_ai = provider.name, True
        except Exception:
            log.warning("LLM chat failed, using offline fallback")
            answer, model, used_ai = _offline_answer(report), "offline-engine", False
    else:
        answer, model, used_ai = _offline_answer(report), "offline-engine", False
    db.add(ChatMessage(project_id=project_id, role="assistant", content=answer, model=model, used_ai=used_ai))
    db.commit()
    return {"reply": answer, "model": model}


def _offline_answer(report) -> str:
    return (
        f"Here's what I know about this project (offline engine): {report['summary']} "
        "Ask me to 'explain' any component in the inspector for more detail."
    )
