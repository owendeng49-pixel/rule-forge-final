from __future__ import annotations

from copy import deepcopy
from itertools import product
from typing import Any

from .engine import evaluate_project


def _unique(values: list[Any]) -> list[Any]:
    seen: set[str] = set()
    result: list[Any] = []
    for value in values:
        key = repr(value)
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result


def _candidates(definition: dict[str, Any], project: dict[str, Any]) -> list[Any]:
    name = definition["name"]
    kind = definition.get("type", "text")
    values = [definition.get("default")]
    if kind == "boolean":
        values.extend([False, True])
    elif kind == "select":
        values.extend(definition.get("options", []))
    elif kind == "number":
        values.extend([0, 1, -1])
    elif kind == "text":
        values.extend(["", "sample"])

    for rule in project.get("rules", []):
        for condition in rule.get("conditions", []):
            if condition.get("field") != name:
                continue
            value = condition.get("value")
            op = condition.get("operator")
            values.append(value)
            if isinstance(value, (int, float)) and op in {"gt", "gte", "lt", "lte", "eq"}:
                values.extend([value - 1, value + 1])
            if op in {"in", "not_in"} and isinstance(value, list):
                values.extend(value)
    return _unique(values)[:8]


def generate_tests(project: dict[str, Any], limit: int = 40) -> list[dict[str, Any]]:
    inputs = project.get("inputs", [])
    defaults = {item["name"]: deepcopy(item.get("default")) for item in inputs}
    tests: list[dict[str, Any]] = [{"name": "Default scenario", "category": "default", "scenario": defaults}]

    for definition in inputs:
        name = definition["name"]
        for value in _candidates(definition, project):
            scenario = deepcopy(defaults)
            scenario[name] = value
            tests.append({"name": f"{name} = {value!r}", "category": "boundary", "scenario": scenario})

    # Bounded pairwise combinations: enough to expose interactions without explosion.
    candidate_map = {item["name"]: _candidates(item, project)[:4] for item in inputs}
    names = list(candidate_map)
    for left_index, left_name in enumerate(names):
        for right_name in names[left_index + 1 :]:
            for left_value, right_value in product(candidate_map[left_name], candidate_map[right_name]):
                scenario = deepcopy(defaults)
                scenario[left_name] = left_value
                scenario[right_name] = right_value
                tests.append(
                    {
                        "name": f"{left_name} + {right_name}",
                        "category": "pairwise",
                        "scenario": scenario,
                    }
                )
                if len(tests) >= limit:
                    return tests[:limit]
    return tests[:limit]


def capture_baselines(project: dict[str, Any], tests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    captured = []
    for test in tests:
        item = deepcopy(test)
        item["expected"] = evaluate_project(project, item.get("scenario", {}))["outputs"]
        captured.append(item)
    return captured


def run_tests(project: dict[str, Any], tests: list[dict[str, Any]]) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    reached_rules: set[str] = set()
    all_rules = {str(rule.get("id")) for rule in project.get("rules", []) if rule.get("enabled", True)}

    for test in tests:
        evaluation = evaluate_project(project, test.get("scenario", {}))
        reached_rules.update(str(rule_id) for rule_id in evaluation["matched_rules"] if rule_id)
        expected = test.get("expected")
        passed = expected is None or evaluation["outputs"] == expected
        results.append(
            {
                "name": test.get("name", "Unnamed test"),
                "category": test.get("category", "custom"),
                "passed": passed,
                "expected": expected,
                "actual": evaluation["outputs"],
            }
        )

    passed_count = sum(1 for item in results if item["passed"])
    coverage = round((len(reached_rules & all_rules) / len(all_rules) * 100), 1) if all_rules else 100.0
    return {
        "results": results,
        "passed": passed_count,
        "failed": len(results) - passed_count,
        "coverage": coverage,
        "reached_rules": sorted(reached_rules),
    }
