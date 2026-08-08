"""Planner + validated-actions tests.

Tested property: the planner's output must always be a valid circuit,
even when it comes from templates, and every action is validated.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai.planner import apply_action, plan_project  # noqa: E402
from app.ai.provider import OfflineProvider  # noqa: E402


def test_plant_watering_idea_plans_valid_project():
    plan = plan_project("I want an automatic plant watering system", OfflineProvider())
    assert plan["board"] == "arduino_uno"
    assert plan["components"]
    assert plan["connections"]
    assert plan["validation"]["valid"] is True, plan["validation"]["issues"]
    parts = {c["part"] for c in plan["components"]}
    assert "soil_moisture" in parts and "pump" in parts


def test_dustbin_idea_matches():
    plan = plan_project("smart dustbin that opens automatically", OfflineProvider())
    assert plan["name"] == "Automatic Smart Dustbin"
    assert plan["validation"]["valid"] is True


def test_unknown_idea_returns_empty_valid_project():
    plan = plan_project("flying toaster repair machine", OfflineProvider())
    assert plan["components"] == []
    assert plan["validation"]["valid"] is True


def test_add_component_action_validated():
    circuit = {"board": "arduino_uno", "components": [], "connections": []}
    res = apply_action(circuit, {"op": "ADD_COMPONENT", "id": "c1", "part": "led", "ref": "D1"})
    assert res["error"] is None
    assert len(res["circuit"]["components"]) == 1


def test_remove_component_removes_wires():
    circuit = {"board": "arduino_uno",
               "components": [{"id": "c1", "part": "led", "ref": "D1"}],
               "connections": [{"id": "w1", "from": {"component": "c1", "pin": "anode"},
                                "to": {"component": "board", "pin": "D13"}}]}
    res = apply_action(circuit, {"op": "REMOVE_COMPONENT", "id": "c1"})
    assert res["circuit"]["connections"] == []
    assert res["circuit"]["components"] == []


def test_bad_action_rejected():
    circuit = {"board": "arduino_uno", "components": [], "connections": []}
    res = apply_action(circuit, {"op": "DELETE_EVERYTHING"})
    assert res["error"] and "Unknown action" in res["error"]


def test_all_templates_are_valid():
    """Every built-in template must pass the validation engine."""
    from app.data.components import TEMPLATES

    from app.core.validation import validate_circuit

    for slug, tpl in TEMPLATES.items():
        report = validate_circuit(tpl["board"], tpl["components"], tpl["connections"])
        assert report["valid"] is True, f"{slug}: {[i['message'] for i in report['issues']]}"
