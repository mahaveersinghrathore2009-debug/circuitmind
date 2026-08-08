"""Component library routes — built-in + custom parts."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Component
from ..schemas import ComponentCreate, ComponentOut

router = APIRouter(prefix="/api/v1/components", tags=["components"])


@router.get("", response_model=list[ComponentOut])
def list_components(
    category: str | None = None,
    search: str | None = None,
    component_type: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(Component)
    if category:
        q = q.filter(Component.category == category)
    if component_type:
        q = q.filter(Component.component_type == component_type)
    if search:
        like = f"%{search}%"
        q = q.filter(or_(Component.name.ilike(like), Component.slug.ilike(like), Component.description.ilike(like)))
    return q.order_by(Component.category, Component.name).all()


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    rows = db.query(Component.category).distinct().all()
    return [r[0] for r in rows]


@router.get("/{component_id}", response_model=ComponentOut)
def get_component(component_id: int, db: Session = Depends(get_db)):
    c = db.get(Component, component_id)
    if not c:
        raise HTTPException(404, "Component not found")
    return c


@router.post("", response_model=ComponentOut, status_code=201)
def create_component(body: ComponentCreate, db: Session = Depends(get_db)):
    """Custom Component Creator — the user's own part, validated on save."""
    if not body.pins:
        raise HTTPException(422, "A component needs at least one pin")
    if len({p.id for p in body.pins}) != len(body.pins):
        raise HTTPException(422, "Pin ids must be unique")

    slug = "".join(ch for ch in body.name.lower().replace(" ", "_") if ch.isalnum() or ch == "_") or "custom"
    base, n = slug, 1
    while db.query(Component).filter(Component.slug == slug).first():
        n += 1
        slug = f"{base}_{n}"

    c = Component(
        slug=slug,
        name=body.name,
        category=body.category,
        subcategory=body.subcategory,
        description=body.description,
        component_type="custom",
        manufacturer=body.manufacturer,
        version=body.version,
        author=body.author,
        pins=[p.model_dump() for p in body.pins],
        voltage_min=body.voltage_min,
        voltage_max=body.voltage_max,
        current_ma=body.current_ma,
        interface=body.interface,
        needs_power=body.needs_power,
        needs_driver=body.needs_driver,
        needs_resistor=body.needs_resistor,
        sim_capable=body.sim_capable,
        datasheet_url=body.datasheet_url,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return c
