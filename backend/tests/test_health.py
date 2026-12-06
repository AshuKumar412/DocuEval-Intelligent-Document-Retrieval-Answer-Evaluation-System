"""Phase 1 health endpoint tests."""


def test_root_endpoint(client):
    resp = client.get("/")
    assert resp.status_code == 200
    data = resp.json()
    assert data["app"] == "DocuEval"
    assert data["health"] == "/api/v1/health"


def test_health_endpoint(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["app_name"] == "DocuEval"
    assert "timestamp" in data


def test_dependencies_health_endpoint(client):
    resp = client.get("/api/v1/health/dependencies")
    assert resp.status_code == 200
    data = resp.json()
    assert "overall_status" in data
    assert "sqlite" in data["dependencies"]
    assert data["dependencies"]["sqlite"]["status"] == "healthy"
    assert "chromadb" in data["dependencies"]
    assert data["dependencies"]["chromadb"]["status"] == "healthy"
