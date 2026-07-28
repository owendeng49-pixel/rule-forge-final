import json

from app.core.exporter import export_javascript, export_json, export_python
from app.core.generator import capture_baselines, generate_tests, run_tests


def test_generate_tests_is_bounded(shipping_project):
    tests = generate_tests(shipping_project, limit=25)
    assert 1 < len(tests) <= 25
    assert {test["category"] for test in tests} >= {"default", "boundary"}


def test_capture_and_run_baselines(shipping_project):
    tests = capture_baselines(shipping_project, generate_tests(shipping_project, limit=10))
    results = run_tests(shipping_project, tests)
    assert results["failed"] == 0
    assert results["passed"] == len(tests)


def test_regression_detects_changed_rule(shipping_project):
    tests = capture_baselines(shipping_project, generate_tests(shipping_project, limit=20))
    shipping_project["rules"][0]["actions"][0]["value"] = 99
    results = run_tests(shipping_project, tests)
    assert results["failed"] > 0


def test_json_export_is_valid(shipping_project):
    assert json.loads(export_json(shipping_project))["name"] == shipping_project["name"]


def test_python_export_compiles_and_runs(shipping_project):
    source = export_python(shipping_project)
    namespace = {}
    exec(compile(source, "generated.py", "exec"), namespace)
    output = namespace["evaluate"]({"order_total": 80, "oversized": True})
    assert output["shipping_cost"] == 18


def test_javascript_export_contains_evaluator(shipping_project):
    source = export_javascript(shipping_project)
    assert "export function evaluate" in source
    assert "eval(" not in source
