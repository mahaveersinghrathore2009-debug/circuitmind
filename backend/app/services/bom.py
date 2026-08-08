"""Bill of Materials — derived deterministically from the circuit."""
from __future__ import annotations

import csv
import io

from ..core.circuit import build_lib

OPTIONAL_PARTS = {"resistor", "capacitor", "push_button", "switch"}


def generate_bom(board: str, components: list[dict], custom_components: list[dict] | None = None) -> list[dict]:
    lib = build_lib(custom_components)
    counts: dict[str, dict] = {}
    for inst in components:
        comp = lib.get(inst.get("part", ""))
        if not comp:
            continue
        key = inst.get("part")
        entry = counts.setdefault(key, {
            "part": key,
            "name": comp["name"],
            "category": comp["category"],
            "qty": 0,
            "required": key not in OPTIONAL_PARTS,
            "notes": comp.get("description", "")[:80],
        })
        entry["qty"] += 1

    lines = sorted(counts.values(), key=lambda l: l["category"])
    # The board itself is always in the BOM.
    if not any(l["part"] == board for l in lines):
        b = lib.get(board)
        lines.insert(0, {"part": board, "name": b["name"] if b else board, "category": "board", "qty": 1, "required": True, "notes": "Microcontroller board"})
    return lines


def bom_to_csv(lines: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Part", "Name", "Category", "Qty", "Required", "Notes"])
    for l in lines:
        writer.writerow([l["part"], l["name"], l["category"], l["qty"], "Yes" if l["required"] else "Optional", l["notes"]])
    return buf.getvalue()
