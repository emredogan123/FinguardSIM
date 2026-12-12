import json

import pytest
from fastapi.testclient import TestClient

from finguardsim.config import Settings
from test_analysis import sample_case


@pytest.fixture
def app(tmp_path, monkeypatch):
    # Source adapters are integration-tested independently. Keep API fixtures locked.
    from finguardsim.app import create_app
    (tmp_path / "policies.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr("finguardsim.app.load_cases", lambda _: [sample_case().model_dump(mode="json")])
    return create_app(Settings(database_url=f"sqlite:///{tmp_path / 'api.db'}", data_dir=tmp_path))


def test_end_to_end_api_and_run_history(app):
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        cases = client.get("/api/cases").json()
        assert len(cases) == 1
        assert client.get("/api/cases/absent").status_code == 404
        created = client.post("/api/cases/test/runs", json={"variant": "B3", "provider": "demo"})
        assert created.status_code == 202
        assert created.json()["status"] == "RUNNING"
        run = client.get("/api/runs/" + created.json()["run_id"]).json()
        assert run["status"] == "SUCCEEDED", run.get("error")
        assert run["decision"] and run["evidence"] and run["audit"]
        second = client.post("/api/cases/test/runs", json={"variant": "B0"}).json()
        assert second["run_id"] != run["run_id"]
        assert len(client.get("/api/cases/test/runs").json()) == 2
        assert client.get("/api/runs/absent").status_code == 404


def test_malformed_input_live_unavailable_and_conflict(app):
    with TestClient(app) as client:
        assert client.post("/api/cases", json={"case_id": "broken"}).status_code == 422
        original = sample_case().model_dump(mode="json")
        original["transactions"][0]["amount"] = "-3"
        assert client.post("/api/cases", json=original).status_code == 422
        changed = sample_case().model_dump(mode="json")
        changed["alert_id"] = "changed"
        assert client.post("/api/cases", json=changed).status_code == 409
        assert client.post("/api/cases/test/runs", json={"provider": "openai"}).status_code == 422
        assert client.post("/api/cases/test/runs", json={"variant": "B1", "ablation": "no_graph"}).status_code == 422
        assert client.post("/api/cases/test/runs", json={"variant": "B4"}).status_code == 422
        config = client.get("/api/config").json()
        assert not config["providers"][1]["available"]
        assert "api_key" not in json.dumps(config)


def test_process_restart_marks_incomplete_run_failed(app):
    with TestClient(app) as client:
        from finguardsim.models import RunRequest
        run = app.state.orchestrator.create(app.state.store.case("test"), RunRequest())
    with TestClient(app) as client:
        failed = client.get("/api/runs/" + run.run_id).json()
        assert failed["status"] == "FAILED" and failed["decision"] is None
        assert failed["audit"][-1]["step"] == "interrupted"
