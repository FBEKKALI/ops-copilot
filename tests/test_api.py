from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ask_returns_grounded_answer():
    response = client.post("/ask", json={"question": "What should I do for damaged delivery?"})
    assert response.status_code == 200
    assert response.json()["grounded"] is True
    assert response.json()["evidence"][0]["source"] == "returns_policy.md"


def test_classify_endpoint():
    response = client.post("/tickets/classify", json={"text": "Urgent refund, charged twice"})
    assert response.status_code == 200
    assert response.json()["category"] == "refund"
    assert response.json()["priority"] == "high"
