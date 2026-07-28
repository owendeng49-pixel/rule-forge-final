from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, asdict
from datetime import date, datetime
import re
from typing import Any


class RuleForgeError(ValueError):
    """Raised when a project or scenario cannot be evaluated safely."""


@dataclass
class ConditionResult:
    field: str
    operator: str
    expected: Any
    actual: Any
    passed: bool


@dataclass
class ActionResult:
    field: str
    operation: str
    value: Any
    before: Any
    after: Any


def _coerce_date(value: Any) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def evaluate_condition(actual: Any, operator: str, expected: Any = None) -> bool:
    """Evaluate one condition without dynamic code execution."""
    if operator == "exists":
        return actual is not None and actual != ""
    if operator == "not_exists":
        return actual is None or actual == ""
    if operator == "is_true":
        return actual is True
    if operator == "is_false":
        return actual is False

    if operator in {"before", "after"}:
        left, right = _coerce_date(actual), _coerce_date(expected)
        if left is None or right is None:
            return False
        return left < right if operator == "before" else left > right

    if operator == "between":
        if not isinstance(expected, (list, tuple)) or len(expected) != 2:
            return False
        try:
            return expected[0] <= actual <= expected[1]
        except TypeError:
            return False

    if operator == "regex":
        try:
            return re.search(str(expected), str(actual or "")) is not None
        except re.error:
            return False

    if operator in {"contains", "not_contains"}:
        try:
            result = expected in actual
        except TypeError:
            result = str(expected) in str(actual or "")
        return result if operator == "contains" else not result

    if operator in {"starts_with", "ends_with"}:
        text = str(actual or "")
        return text.startswith(str(expected)) if operator == "starts_with" else text.endswith(str(expected))

    if operator in {"in", "not_in"}:
        options = expected if isinstance(expected, (list, tuple, set)) else [expected]
        result = actual in options
        return result if operator == "in" else not result

    try:
        operations = {
            "eq": actual == expected,
            "neq": actual != expected,
            "gt": actual > expected,
            "gte": actual >= expected,
            "lt": actual < expected,
            "lte": actual <= expected,
        }
        return bool(operations.get(operator, False))
    except TypeError:
        return False


def _resolve_action_value(value: Any, context: dict[str, Any]) -> Any:
    if isinstance(value, dict) and "from_field" in value:
        return deepcopy(context.get(value["from_field"]))
    return deepcopy(value)


def apply_action(before: Any, operation: str, value: Any) -> Any:
    if operation == "set":
        return value
    if operation == "append":
        if isinstance(before, list):
            return [*before, value]
        if before in (None, ""):
            return [value]
        return f"{before}{value}"
    if operation == "increment":
        return (before or 0) + value
    if operation == "decrement":
        return (before or 0) - value
    if operation == "multiply":
        return (before or 0) * value
    raise RuleForgeError(f"Unsupported action operation: {operation}")


def validate_project(project: dict[str, Any]) -> None:
    if not isinstance(project, dict):
        raise RuleForgeError("Project must be an object.")
    if not isinstance(project.get("inputs", []), list) or not isinstance(project.get("rules", []), list):
        raise RuleForgeError("Project inputs and rules must be lists.")
    names = [item.get("name") for item in project.get("inputs", [])]
    if any(not name for name in names):
        raise RuleForgeError("Every input needs a name.")
    if len(names) != len(set(names)):
        raise RuleForgeError("Input names must be unique.")


def evaluate_project(project: dict[str, Any], scenario: dict[str, Any]) -> dict[str, Any]:
    validate_project(project)
    definitions = {item["name"]: item for item in project.get("inputs", [])}
    context: dict[str, Any] = {
        name: deepcopy(scenario.get(name, definition.get("default")))
        for name, definition in definitions.items()
    }
    # Preserve extra scenario fields because outputs can be fed into later rules.
    for key, value in scenario.items():
        context.setdefault(key, deepcopy(value))

    trace: list[dict[str, Any]] = []
    writes_by_priority: dict[tuple[int, str], tuple[str, Any]] = {}
    runtime_conflicts: list[dict[str, Any]] = []

    rules = sorted(
        (rule for rule in project.get("rules", []) if rule.get("enabled", True)),
        key=lambda rule: (int(rule.get("priority", 0)), str(rule.get("name", ""))),
    )

    for rule in rules:
        condition_results: list[ConditionResult] = []
        for condition in rule.get("conditions", []):
            actual = context.get(condition.get("field"))
            passed = evaluate_condition(actual, condition.get("operator", "eq"), condition.get("value"))
            condition_results.append(
                ConditionResult(
                    field=str(condition.get("field", "")),
                    operator=str(condition.get("operator", "eq")),
                    expected=condition.get("value"),
                    actual=deepcopy(actual),
                    passed=passed,
                )
            )

        mode = rule.get("match", "all")
        matched = all(result.passed for result in condition_results) if mode == "all" else any(
            result.passed for result in condition_results
        )
        if not condition_results:
            matched = True

        selected_actions = rule.get("actions", []) if matched else rule.get("else_actions", [])
        action_results: list[ActionResult] = []
        priority = int(rule.get("priority", 0))

        for action in selected_actions:
            field = str(action.get("field", ""))
            operation = str(action.get("operation", "set"))
            value = _resolve_action_value(action.get("value"), context)
            before = deepcopy(context.get(field))
            after = apply_action(before, operation, value)

            conflict_key = (priority, field)
            previous = writes_by_priority.get(conflict_key)
            if operation == "set" and previous and previous[1] != after:
                runtime_conflicts.append(
                    {
                        "field": field,
                        "priority": priority,
                        "first_rule": previous[0],
                        "second_rule": rule.get("name", rule.get("id", "Unnamed rule")),
                        "first_value": previous[1],
                        "second_value": after,
                    }
                )
            writes_by_priority[conflict_key] = (str(rule.get("name", rule.get("id", "Unnamed rule"))), deepcopy(after))
            context[field] = after
            action_results.append(ActionResult(field, operation, value, before, deepcopy(after)))

        trace.append(
            {
                "rule_id": rule.get("id"),
                "rule_name": rule.get("name", "Unnamed rule"),
                "priority": priority,
                "matched": matched,
                "conditions": [asdict(result) for result in condition_results],
                "actions": [asdict(result) for result in action_results],
            }
        )

    return {
        "outputs": context,
        "trace": trace,
        "runtime_conflicts": runtime_conflicts,
        "matched_rules": [entry["rule_id"] for entry in trace if entry["matched"]],
    }
