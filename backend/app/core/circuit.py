"""Helpers for the structured project specification.

The circuit is pure data: {board, components: [{id, part, ref, ...}],
connections: [{id, from: {component, pin}, to: {component, pin}}]}.
The AI produces proposed actions; the validation engine decides what sticks.
"""
from __future__ import annotations

from .. import boards as boards_mod
from ..data.components import as_library


def build_lib(custom_components: list[dict] | None = None) -> dict[str, dict]:
    """Library slug -> component dict (built-in + custom from the DB)."""
    lib = as_library()
    for cc in custom_components or []:
        if isinstance(cc, dict) and cc.get("slug"):
            lib[cc["slug"]] = cc
    return lib


def component_pins(component: dict) -> dict[str, dict]:
    """pin id -> pin dict for one library component."""
    return {p["id"]: p for p in (component.get("pins") or [])}


def board_pin(board_id: str, pin_id: str) -> dict | None:
    return boards_mod.find_pin(board_id, pin_id)


def instance_by_id(components: list[dict], cid: str) -> dict | None:
    for c in components:
        if c.get("id") == cid:
            return c
    return None


def endpoint_kind(lib: dict, board_id: str, components: list[dict], ref: dict) -> tuple[str, dict | None, dict | None]:
    """Resolve a PinRef -> (kind, owner, pin). kind is 'board' or 'component'."""
    if ref["component"] == "board":
        pin = board_pin(board_id, ref["pin"])
        return "board", None, pin
    inst = instance_by_id(components, ref["component"])
    if inst is None:
        return "missing", None, None
    comp = lib.get(inst.get("part", ""))
    pins = component_pins(comp) if comp else {}
    return "component", comp, pins.get(ref["pin"])
