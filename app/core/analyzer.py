from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from typing import Any


def _finding(code: str, severity: str, title: str, message: str, **details: Any) -> dict[str, Any]:
    return {"code": code, "severity": severity, "title": title, "message": message, "details": details}


def _condition_impossible(conditions: list[dict[str, Any]]) -> tuple[bool, str]:
    by_field: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for condition in conditions:
        by_field[str(condition.get("field", ""))].append(condition)

    for field, items in by_field.items():
        equals = [item.get("value") for item in items if item.get("operator") == "eq"]
        if len(set(map(repr, equals))) > 1:
            return True, f"{field} is required to equal multiple different values."

        lower: tuple[float, bool] | None = None
        upper: tuple[float, bool] | None = None
        for item in items:
            op, value = item.get("operator"), item.get("value")
            if not isinstance(value, (int, float)):
                continue
            if op in {"gt", "gte"}:
                candidate = (float(value), op == "gte")
                if lower is None or candidate[0] > lower[0] or (candidate[0] == lower[0] and not candidate[1]):
                    lower = candidate
            if op in {"lt", "lte"}:
                candidate = (float(value), op == "lte")
                if upper is None or candidate[0] < upper[0] or (candidate[0] == upper[0] and not candidate[1]):
                    upper = candidate
        if lower and upper:
            if lower[0] > upper[0] or (lower[0] == upper[0] and not (lower[1] and upper[1])):
                return True, f"{field} has incompatible lower and upper limits."
    return False, ""


def _rules_may_overlap(left: dict[str, Any], right: dict[str, Any]) -> bool:
    if left.get("match", "all") != "all" or right.get("match", "all") != "all":
        return True
    left_eq = {c.get("field"): c.get("value") for c in left.get("conditions", []) if c.get("operator") == "eq"}
    right_eq = {c.get("field"): c.get("value") for c in right.get("conditions", []) if c.get("operator") == "eq"}
    for field in set(left_eq) & set(right_eq):
        if left_eq[field] != right_eq[field]:
            return False
    return True


def _dependency_cycles(project: dict[str, Any]) -> list[list[str]]:
    graph: dict[str, set[str]] = defaultdict(set)
    for rule in project.get("rules", []):
        sources = {str(c.get("field")) for c in rule.get("conditions", []) if c.get("field")}
        for action in [*rule.get("actions", []), *rule.get("else_actions", [])]:
            target = action.get("field")
            if not target:
                continue
            value = action.get("value")
            if isinstance(value, dict) and value.get("from_field"):
                sources.add(str(value["from_field"]))
            for source in sources:
                if source != target:
                    graph[source].add(str(target))

    cycles: list[list[str]] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def walk(node: str, path: list[str]) -> None:
        if node in visiting:
            start = path.index(node)
            cycle = path[start:] + [node]
            if cycle not in cycles:
                cycles.append(cycle)
            return
        if node in visited:
            return
        visiting.add(node)
        path.append(node)
        for child in graph.get(node, set()):
            walk(child, path)
        path.pop()
        visiting.remove(node)
        visited.add(node)

    for node in list(graph):
        walk(node, [])
    return cycles


def analyze_project(project: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    inputs = {item.get("name") for item in project.get("inputs", [])}
    rules = [rule for rule in project.get("rules", []) if rule.get("enabled", True)]
    used_fields: set[str] = set()

    seen_names: set[str] = set()
    fingerprints: dict[str, str] = {}

    for rule in rules:
        name = str(rule.get("name", "Unnamed rule"))
        if name in seen_names:
            findings.append(_finding("duplicate-name", "warning", "Duplicate rule name", f'More than one rule is named "{name}".', rule=name))
        seen_names.add(name)

        fingerprint = repr(
            (
                rule.get("match", "all"),
                sorted((c.get("field"), c.get("operator"), repr(c.get("value"))) for c in rule.get("conditions", [])),
                sorted((a.get("field"), a.get("operation"), repr(a.get("value"))) for a in rule.get("actions", [])),
            )
        )
        if fingerprint in fingerprints:
            findings.append(_finding("duplicate-rule", "warning", "Duplicate rule", f'"{name}" duplicates "{fingerprints[fingerprint]}".', rule=name))
        fingerprints[fingerprint] = name

        impossible, reason = _condition_impossible(rule.get("conditions", [])) if rule.get("match", "all") == "all" else (False, "")
        if impossible:
            findings.append(_finding("unreachable-rule", "error", "Rule can never match", f'"{name}" is unreachable because {reason}', rule=name))

        for condition in rule.get("conditions", []):
            field = str(condition.get("field", ""))
            used_fields.add(field)
            if field and field not in inputs:
                findings.append(_finding("unknown-field", "error", "Unknown condition field", f'"{name}" checks "{field}", which is not defined as an input.', rule=name, field=field))
        for action in [*rule.get("actions", []), *rule.get("else_actions", [])]:
            field = str(action.get("field", ""))
            used_fields.add(field)
            if not field:
                findings.append(_finding("missing-action-field", "error", "Action is missing an output", f'"{name}" contains an action without a target field.', rule=name))

    for input_name in sorted(name for name in inputs if name and name not in used_fields):
        findings.append(_finding("unused-input", "info", "Unused input", f'"{input_name}" is defined but no rule reads or writes it.', field=input_name))

    for index, left in enumerate(rules):
        for right in rules[index + 1 :]:
            if int(left.get("priority", 0)) != int(right.get("priority", 0)) or not _rules_may_overlap(left, right):
                continue
            left_sets = {a.get("field"): a.get("value") for a in left.get("actions", []) if a.get("operation", "set") == "set"}
            right_sets = {a.get("field"): a.get("value") for a in right.get("actions", []) if a.get("operation", "set") == "set"}
            for field in set(left_sets) & set(right_sets):
                if left_sets[field] != right_sets[field]:
                    findings.append(
                        _finding(
                            "same-priority-conflict",
                            "error",
                            "Conflicting outcomes",
                            f'"{left.get("name")}" and "{right.get("name")}" can both set "{field}" to different values at the same priority.',
                            rules=[left.get("name"), right.get("name")],
                            field=field,
                        )
                    )

    for cycle in _dependency_cycles(project):
        findings.append(_finding("dependency-cycle", "warning", "Dependency cycle", " → ".join(cycle), fields=cycle))

    severity_order = {"error": 0, "warning": 1, "info": 2}
    findings.sort(key=lambda item: (severity_order[item["severity"]], item["title"]))
    counts = {severity: sum(1 for item in findings if item["severity"] == severity) for severity in severity_order}
    return {"findings": deepcopy(findings), "counts": counts, "score": max(0, 100 - counts["error"] * 18 - counts["warning"] * 7 - counts["info"] * 2)}
