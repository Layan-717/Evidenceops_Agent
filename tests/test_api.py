from fastapi.testclient import TestClient

from app.api.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_research_endpoint_rejects_short_question():
    response = client.post(
        "/research",
        json={"question": "short", "require_approval": True},
    )
    
    assert response.status_code == 422