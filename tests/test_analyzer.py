from app.core.analyzer import analyze_project


def test_sample_detects_conflicting_discount(shipping_project):
    analysis = analyze_project(shipping_project)
    assert any(item["code"] == "same-priority-conflict" for item in analysis["findings"])


def test_impossible_numeric_rule_is_unreachable():
    project = {
        "inputs": [{"name": "age", "type": "number", "default": 18}],
        "rules": [{"id": "bad", "name": "Impossible", "priority": 1, "match": "all", "conditions": [{"field": "age", "operator": "gt", "value": 20}, {"field": "age", "operator": "lt", "value": 10}], "actions": [{"field": "ok", "operation": "set", "value": True}]}],
    }
    analysis = analyze_project(project)
    assert any(item["code"] == "unreachable-rule" for item in analysis["findings"])


def test_unknown_field_is_reported():
    project = {"inputs": [], "rules": [{"id": "r", "name": "R", "conditions": [{"field": "missing", "operator": "eq", "value": 1}], "actions": [{"field": "out", "operation": "set", "value": 1}]}]}
    analysis = analyze_project(project)
    assert any(item["code"] == "unknown-field" for item in analysis["findings"])


def test_duplicate_rule_is_reported():
    rule = {"id": "one", "name": "Same", "conditions": [], "actions": [{"field": "x", "operation": "set", "value": 1}]}
    project = {"inputs": [], "rules": [rule, {**rule, "id": "two"}]}
    analysis = analyze_project(project)
    codes = [item["code"] for item in analysis["findings"]]
    assert "duplicate-name" in codes
    assert "duplicate-rule" in codes


def test_dependency_cycle_is_reported():
    project = {
        "inputs": [{"name": "a", "type": "number", "default": 0}, {"name": "b", "type": "number", "default": 0}],
        "rules": [
            {"id": "a-to-b", "name": "A to B", "conditions": [{"field": "a", "operator": "gt", "value": 0}], "actions": [{"field": "b", "operation": "set", "value": 1}]},
            {"id": "b-to-a", "name": "B to A", "conditions": [{"field": "b", "operator": "gt", "value": 0}], "actions": [{"field": "a", "operation": "set", "value": 1}]},
        ],
    }
    analysis = analyze_project(project)
    assert any(item["code"] == "dependency-cycle" for item in analysis["findings"])
