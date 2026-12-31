from fastapi.testclient import TestClient
from finance_manager.main import app
from finance_manager.config import settings

def test_api_auth_and_position_flow(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "api_token", "test-secret")
    monkeypatch.setattr(settings, "database_path", str(tmp_path / "test.sqlite3"))
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/portfolio/summary").status_code == 401
        headers = {"Authorization": "Bearer test-secret"}
        invalid = client.post("/portfolio/positions", headers=headers,
                              json={"asset":"BTC","quantity":0})
        assert invalid.status_code == 422
        created = client.post("/portfolio/positions", headers=headers,
                              json={"asset":"btc","quantity":0.25})
        assert created.status_code == 200
        assert created.json()["status"] == "saved"
        summary = client.get("/portfolio/summary", headers=headers)
        assert summary.status_code == 200
        assert summary.json()["positions"][0]["asset"] == "BTC"
        assert summary.json()["positions"][0]["price_available"] is False
        assert summary.json()["total_valued_usd"] == 0
