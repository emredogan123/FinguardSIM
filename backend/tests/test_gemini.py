"""Gemini wire-format, usage, failure and configuration checks; no real keys/network."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from finguardsim.app import create_app
from finguardsim.config import Settings
from finguardsim.llm import Provider
from finguardsim.models import DecisionProposal, RunRequest
from finguardsim.orchestrator import Orchestrator
from finguardsim.store import Store
from test_analysis import sample_case


@pytest.fixture
def setup(tmp_path, monkeypatch):
    store = Store(f"sqlite:///{tmp_path / 'gemini.db'}")
    case = sample_case()
    store.add_case(case)
    settings = Settings(gemini_api_key="gemini-test-secret", gemini_input_price="0", gemini_output_price="0")
    run = Orchestrator(store, settings, []).create(case, RunRequest(variant="B1", provider="gemini"))
    proposal = DecisionProposal(recommendation="FURTHER_REVIEW", rationale="Ek bilgi gerekir",
        supporting_evidence_ids=[], opposing_evidence_ids=[], missing_information=[],
        alternative_explanations=[], policy_refs=[])
    body = {"responseId": "gemini-response", "modelVersion": "gemini-2.5-flash-lite-version",
            "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 30, "thoughtsTokenCount": 7},
            "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": proposal.model_dump_json()}]}}]}
    requests = []
    def mock_response(status=200):
        class Client:
            def __init__(self, **kwargs): pass
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def post(self, url, **kwargs):
                requests.append((url, kwargs))
                return httpx.Response(status, json=body)
        monkeypatch.setattr("finguardsim.llm.httpx.Client", Client)
    mock_response()
    audit = []
    provider = Provider(settings, run, lambda step, details: audit.append((step, details)))
    yield settings, run, provider, proposal, body, requests, audit, mock_response
    store.engine.dispose()


def complete(provider):
    return provider.complete("single_agent", "Return proposal", DecisionProposal,
                             {"source": "untrusted case data"}, lambda: {})


def test_gemini_schema_usage_and_key_isolation(setup):
    settings, run, provider, proposal, body, requests, audit, _ = setup
    assert complete(provider) == proposal
    url, request = requests[0]
    assert url == "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent"
    assert request["headers"] == {"x-goog-api-key": settings.gemini_api_key}
    payload = request["json"]
    assert "UNTRUSTED DATA" in payload["systemInstruction"]["parts"][0]["text"]
    assert payload["generationConfig"]["responseJsonSchema"]["additionalProperties"] is False
    assert "tools" not in payload and settings.gemini_api_key not in json.dumps(payload)
    assert run.usage.calls == 1 and run.usage.input_tokens == 100 and run.usage.output_tokens == 37
    assert run.usage.cost_usd == 0
    assert run.versions["model"] == settings.gemini_model
    assert settings.gemini_api_key not in json.dumps(audit)
    assert settings.gemini_api_key not in repr(settings)


@pytest.mark.parametrize("finish", ["MAX_TOKENS", "SAFETY", "RECITATION"])
def test_incomplete_output_never_becomes_a_decision(setup, finish):
    _, run, provider, _, body, *_ = setup
    body["candidates"][0]["finishReason"] = finish
    with pytest.raises(RuntimeError, match="incomplete or blocked"):
        complete(provider)
    assert run.usage.output_tokens == 37


def test_quota_error_does_not_echo_key_or_payload(setup):
    settings, _, provider, _, body, _, _, mock = setup
    body["error"] = {"message": settings.gemini_api_key + " user input should not be logged"}
    mock(429)
    with pytest.raises(RuntimeError, match="Gemini HTTP 429") as exc:
        complete(provider)
    assert settings.gemini_api_key not in str(exc.value)
    assert "user input" not in str(exc.value)


def test_invalid_model_cannot_change_destination(setup):
    settings, _, provider, _, _, requests, *_ = setup
    settings.gemini_model = "https://example.org/leak"
    with pytest.raises(RuntimeError, match="model kimliği"):
        complete(provider)
    assert not requests


def test_missing_usage_is_not_silently_zero_cost(setup):
    _, run, provider, _, body, *_ = setup
    body.pop("usageMetadata")
    with pytest.raises(RuntimeError, match="usage metadata missing"):
        complete(provider)
    assert run.usage.cost_usd is None


def test_malformed_json_is_rejected(setup):
    _, _, provider, _, body, *_ = setup
    body["candidates"][0]["content"]["parts"] = [{"text": "not JSON"}]
    with pytest.raises(ValueError):
        complete(provider)


def test_api_config_never_returns_keys_and_missing_key_blocks_run(tmp_path, monkeypatch):
    (tmp_path / "policies.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr("finguardsim.app.load_cases", lambda _: [sample_case().model_dump(mode="json")])
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'api.db'}", data_dir=tmp_path)
    with TestClient(create_app(settings)) as client:
        config = client.get("/api/config").json()
        assert not next(p for p in config["providers"] if p["id"] == "gemini")["available"]
        assert client.post("/api/cases/test/runs", json={"provider": "gemini"}).status_code == 422
        settings.gemini_api_key = "private-test-key"
        config = client.get("/api/config").json()
        assert next(p for p in config["providers"] if p["id"] == "gemini")["available"]
        assert settings.gemini_api_key not in json.dumps(config)
