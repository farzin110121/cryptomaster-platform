from dataclasses import replace

from fastapi.testclient import TestClient

from finance_manager.main import app
from finance_manager.config import settings
import finance_manager.main as main_module
import finance_manager.db as db_module


def test_api_auth_and_position_flow(tmp_path, monkeypatch):
    test_settings = replace(
        settings,
        api_token="test-secret",
        database_path=str(tmp_path / "test.sqlite3"),
    )
    monkeypatch.setattr(main_module, "settings", test_settings)
    monkeypatch.setattr(db_module, "settings", test_settings)

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/portfolio/summary").status_code == 401
        headers = {"Authorization": "Bearer test-secret"}
        invalid = client.post(
            "/portfolio/positions",
            headers=headers,
            json={"asset": "BTC", "quantity": 0},
        )
        assert invalid.status_code == 422

        created = client.post(
            "/portfolio/positions",
            headers=headers,
            json={"asset": "btc", "quantity": 0.25},
        )
        assert created.status_code == 200
        assert created.json()["status"] == "saved"

        summary = client.get("/portfolio/summary", headers=headers)
        assert summary.status_code == 200
        payload = summary.json()
        assert payload["positions"][0]["asset"] == "BTC"
        assert payload["positions"][0]["price_available"] is False
        assert payload["positions"][0]["value_usd"] is None
        assert payload["positions"][0]["weight"] is None
        assert payload["total_valued_usd"] == 0
