"""Seed the built-in component library into SQLite on first run."""
from __future__ import annotations

from sqlalchemy.orm import Session

from .data.components import COMPONENTS
from .models import Component


def seed_components(db: Session) -> int:
    existing = db.query(Component).filter(Component.component_type == "builtin").count()
    if existing:
        return 0
    count = 0
    for c in COMPONENTS:
        db.add(Component(
            slug=c["slug"],
            name=c["name"],
            category=c["category"],
            subcategory=c.get("subcategory"),
            description=c["description"],
            component_type="builtin",
            manufacturer=c.get("manufacturer", "Generic"),
            version="1.0.0",
            pins=c["pins"],
            voltage_min=c.get("voltage_min"),
            voltage_max=c.get("voltage_max"),
            current_ma=c.get("current_ma"),
            interface=c.get("interface", "digital"),
            needs_power=c.get("needs_power", True),
            needs_driver=c.get("needs_driver", False),
            needs_resistor=c.get("needs_resistor", False),
            sim_capable=c.get("sim_capable", False),
            datasheet_url=c.get("datasheet_url"),
        ))
        count += 1
    db.commit()
    return count
