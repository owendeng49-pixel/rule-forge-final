from app.core.engine import RuleForgeError, apply_action, evaluate_condition, evaluate_project, validate_project


def test_numeric_conditions():
    assert evaluate_condition(50, "gte", 50)
    assert evaluate_condition(51, "gt", 50)
    assert not evaluate_condition(49, "gte", 50)


def test_text_and_membership_conditions():
    assert evaluate_condition("WELCOME10", "contains", "COME")
    assert evaluate_condition("premium", "in", ["premium", "employee"])
    assert evaluate_condition("abc", "regex", "^a")


def test_boolean_and_exists_conditions():
    assert evaluate_condition(True, "is_true")
    assert evaluate_condition(False, "is_false")
    assert evaluate_condition("value", "exists")
    assert evaluate_condition("", "not_exists")


def test_date_conditions():
    assert evaluate_condition("2026-01-01", "before", "2026-02-01")
    assert evaluate_condition("2026-03-01", "after", "2026-02-01")


def test_actions():
    assert apply_action(3, "increment", 2) == 5
    assert apply_action(3, "decrement", 2) == 1
    assert apply_action(3, "multiply", 2) == 6
    assert apply_action([1], "append", 2) == [1, 2]


def test_priority_override(shipping_project):
    result = evaluate_project(shipping_project, {"order_total": 80, "customer_type": "regular", "coupon": "", "oversized": True})
    assert result["outputs"]["shipping_cost"] == 18


def test_runtime_conflict(shipping_project):
    result = evaluate_project(shipping_project, {"order_total": 60, "customer_type": "employee", "coupon": "WELCOME10", "oversized": False})
    assert result["outputs"]["discount_percent"] in {10, 20}
    assert len(result["runtime_conflicts"]) == 1


def test_trace_explains_rules(shipping_project):
    result = evaluate_project(shipping_project, {"order_total": 60})
    assert len(result["trace"]) == len(shipping_project["rules"])
    assert all("matched" in item for item in result["trace"])


def test_project_validation_rejects_duplicate_inputs():
    project = {"inputs": [{"name": "x"}, {"name": "x"}], "rules": []}
    try:
        validate_project(project)
    except RuleForgeError as exc:
        assert "unique" in str(exc)
    else:
        raise AssertionError("Expected validation failure")
