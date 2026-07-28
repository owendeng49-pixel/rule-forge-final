HEADERS = {"X-RuleForge-Client": "web"}


def create_project(client):
    response = client.post("/api/projects", headers=HEADERS, json={"name": "Test policy", "description": "API test", "template_id": "shipping"})
    assert response.status_code == 201
    return response.json()


def test_home_and_health(client):
    home = client.get("/")
    assert home.status_code == 200
    assert "RuleForge" in home.text
    health = client.get("/health")
    assert health.json()["status"] == "ok"


def test_security_headers(client):
    response = client.get("/")
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src" in response.headers["content-security-policy"]


def test_mutations_require_client_header(client):
    response = client.post("/api/projects", json={"name": "Blocked"})
    assert response.status_code == 403


def test_project_crud(client):
    project = create_project(client)
    listed = client.get("/api/projects").json()
    assert len(listed) == 1
    project["name"] = "Updated"
    response = client.put(f"/api/projects/{project['id']}", headers=HEADERS, json={"name": project["name"], "description": project["description"], "definition": project["definition"], "tests": [], "version": project["version"]})
    assert response.status_code == 200
    assert response.json()["version"] == 2
    assert client.delete(f"/api/projects/{project['id']}", headers=HEADERS).status_code == 204


def test_optimistic_concurrency(client):
    project = create_project(client)
    body = {"name": project["name"], "description": project["description"], "definition": project["definition"], "tests": [], "version": project["version"]}
    assert client.put(f"/api/projects/{project['id']}", headers=HEADERS, json=body).status_code == 200
    assert client.put(f"/api/projects/{project['id']}", headers=HEADERS, json=body).status_code == 409


def test_analysis_simulation_and_tests(client):
    project = create_project(client)
    project_id = project["id"]
    analysis = client.post(f"/api/projects/{project_id}/analyze").json()
    assert analysis["counts"]["error"] >= 1
    simulation = client.post(f"/api/projects/{project_id}/simulate", json={"scenario": {"order_total": 80, "oversized": True}}).json()
    assert simulation["outputs"]["shipping_cost"] == 18
    tests = client.post(f"/api/projects/{project_id}/tests/generate").json()["tests"]
    captured = client.post(f"/api/projects/{project_id}/tests/capture", json={"tests": tests[:5]}).json()["tests"]
    results = client.post(f"/api/projects/{project_id}/tests/run", json={"tests": captured}).json()
    assert results["failed"] == 0


def test_exports(client):
    project = create_project(client)
    for format_name in ["python", "javascript", "json"]:
        response = client.get(f"/api/projects/{project['id']}/export/{format_name}")
        assert response.status_code == 200
        assert "attachment" in response.headers["content-disposition"]
