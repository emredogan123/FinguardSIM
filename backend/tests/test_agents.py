from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from threading import Lock
from time import sleep

import httpx
import pytest
from pydantic import ValidationError

from finguardsim.agents import SPECIALISTS, load_rubric, payload_for, specialist_payload, validate_scope
from finguardsim.analysis import analyze_transactions, analyze_kyc, analyze_graph
from finguardsim.config import Settings
from finguardsim.llm import Provider
from finguardsim.models import Finding, RunRequest, Run
from finguardsim.orchestrator import Orchestrator
from finguardsim.prompting import DIRECTORY, freeze_prompts
from finguardsim.retrieval import policy_evidence
from finguardsim.store import Store
from test_analysis import sample_case
from test_retrieval import policy


@pytest.fixture
def runtime(tmp_path):
    store = Store(f"sqlite:///{tmp_path / 'agents.db'}")
    case = sample_case()
    store.add_case(case)
    yield store, case, Settings()
    store.engine.dispose()


def execute(runtime, variant="B3", ablation=None, provider_class=Provider):
    store, case, settings = runtime
    engine = Orchestrator(store, settings, [policy()], provider_class)
    run = engine.create(case, RunRequest(variant=variant, ablation=ablation))
    return engine.execute(run.run_id)


@pytest.mark.parametrize("variant,ablation,expected", [
    ("B0", None, 0), ("B1", None, 1), ("B2", None, 6), ("B3", None, 7),
    ("B3", "no_graph", 6), ("B3", "no_rag", 6)])
def test_seven_roles_and_call_topology(runtime, variant, ablation, expected):
    run = execute(runtime, variant, ablation)
    assert run.status == "SUCCEEDED", run.error
    roles = [e.details["role"] for e in run.audit if e.step == "demo_role"]
    assert len(roles) == expected + run.revision_count
    assert run.usage.calls == 0
    if variant in {"B2", "B3"}:
        active = [r for r in SPECIALISTS if not (r == "network" and ablation == "no_graph")
                  and not (r == "policy" and ablation == "no_rag")]
        assert [f.role for f in run.findings[:len(active)]] == active
    assert run.versions["prompt_files_sha256"] == freeze_prompts()[1]
    assert run.versions["protocol"] == "locked-comparison-3.0"


def test_scope_is_distinct_and_b1_receives_the_same_specialist_inputs(runtime):
    store, case, settings = runtime
    evidence = [analyze_transactions(case), analyze_kyc(case), analyze_graph(case)]
    passages = [policy()]
    evidence += policy_evidence(case, passages)
    state = {"case": case, "policies": passages}
    run = Orchestrator(store, settings, passages).create(case, RunRequest(variant="B1"))
    run.evidence = evidence
    b1 = payload_for("single_agent", state, run, load_rubric())
    for role in SPECIALISTS:
        scoped = specialist_payload(role, case, evidence, passages)
        assert b1["specialist_inputs"][role] == scoped
        assert "accounts" not in scoped["case"]
    tx = b1["specialist_inputs"]["transaction"]
    assert tx["allowed_evidence_ids"] == ["test:transactions"]
    assert tx["allowed_passage_ids"] == []
    network = b1["specialist_inputs"]["network"]
    assert all("profile" not in a for a in network["subgraph"]["accounts"])
    assert "monthly_income" not in str(b1["specialist_inputs"]["policy"]["indicators"])
    with pytest.raises(ValueError, match="visible scope"):
        validate_scope(Finding(role="transaction", summary="x", supporting_evidence_ids=["test:kyc"]), tx)


def test_no_rag_keeps_rubric_and_passages_can_be_cited_only_when_visible(runtime):
    captured = {}
    class Capturing(Provider):
        def complete(self, role, instruction, schema, payload, demo_factory):
            captured[role] = payload
            return super().complete(role, instruction, schema, payload, demo_factory)
    run = execute(runtime, ablation="no_rag", provider_class=Capturing)
    assert run.status == "SUCCEEDED", run.error
    assert "policy" not in captured
    assert captured["recommendation"]["local_research_rubric"]["kind"] == "local_research_rubric"
    assert captured["recommendation"]["allowed_passage_ids"] == []
    visible = {"allowed_evidence_ids": [], "allowed_passage_ids": ["P1"]}
    validate_scope(Finding(role="policy", summary="Source", supporting_evidence_ids=["P1"]), visible)


def test_failure_waits_for_parallel_specialists_and_stable_order(runtime):
    completed = []
    class Slow(Provider):
        def complete(self, role, *args):
            if role == "transaction":
                raise TimeoutError("controlled failure")
            if role in SPECIALISTS:
                sleep(0.04)
                completed.append(role)
            return super().complete(role, *args)
    run = execute(runtime, provider_class=Slow)
    assert run.status == "FAILED" and run.decision is None
    assert set(completed) == {"kyc", "network", "policy"}
    assert [f.role for f in run.findings] == ["kyc", "network", "policy"]
    assert run.audit[-1].step == "failed"


def test_globally_valid_reference_outside_specialist_scope_is_rejected(runtime):
    class WrongScope(Provider):
        def complete(self, role, *args):
            found = super().complete(role, *args)
            if role == "transaction":
                found.supporting_evidence_ids.append("test:kyc")
            return found
    run = execute(runtime, provider_class=WrongScope)
    assert run.status == "FAILED" and "visible scope" in run.error


def test_completion_order_does_not_change_finding_order_and_revision_is_once(runtime):
    finished = []
    class Delayed(Provider):
        def complete(self, role, *args):
            if role == "transaction":
                sleep(0.08)
            result = super().complete(role, *args)
            finished.append(role)
            if role == "critic":
                result.requires_revision = True
            return result
    run = execute(runtime, provider_class=Delayed)
    assert run.status == "SUCCEEDED", run.error
    assert finished.index("kyc") < finished.index("transaction")
    assert [f.role for f in run.findings[:4]] == list(SPECIALISTS)
    assert finished.count("critic") == finished.count("investigator_revision") == 1
    assert finished[-2:] == ["investigator_revision", "recommendation"]
    assert run.revision_count == 1


def test_prompt_hashes_are_actual_and_frozen_at_run_creation(runtime):
    prompts, hashes = freeze_prompts()
    assert hashes["transaction"] == sha256((DIRECTORY / "transaction.md").read_text(encoding="utf-8").encode()).hexdigest()
    assert prompts["policy"].role_sha256 == hashes["regulation"]
    store, case, settings = runtime
    run = Orchestrator(store, settings, []).create(case, RunRequest())
    run.versions["prompt_files_sha256"]["transaction"] = "changed"
    with pytest.raises(RuntimeError, match="Prompt files changed"):
        Provider(settings, run, lambda *a: None)


def test_parallel_provider_budget_is_atomic_and_usage_is_not_lost(runtime, monkeypatch):
    store, case, settings = runtime
    settings.api_key, settings.model = "fake-key", "fake-model"
    settings.max_calls, settings.max_parallel_agents = 3, 2
    run = Orchestrator(store, settings, []).create(case, RunRequest(provider="openai"))
    lock, active, maximum, requests = Lock(), 0, 0, 0
    result = Finding(role="transaction", summary="Controlled")
    class Client:
        def __init__(self, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def post(self, *args, **kwargs):
            nonlocal active, maximum, requests
            with lock:
                active += 1
                maximum = max(maximum, active)
                requests += 1
            sleep(0.04)
            with lock:
                active -= 1
            return httpx.Response(200, json={"status": "completed", "model": "fake-model",
                "usage": {"input_tokens": 11, "output_tokens": 7},
                "output": [{"content": [{"type": "output_text", "text": result.model_dump_json()}]}]})
    monkeypatch.setattr("finguardsim.llm.httpx.Client", Client)
    provider = Provider(settings, run, lambda *a: None)
    def call(_):
        try:
            return provider.complete("transaction", "", Finding, {}, lambda: {})
        except RuntimeError as exc:
            return str(exc)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(call, range(8)))
    assert requests == run.usage.calls == 3
    assert maximum == 2
    assert run.usage.input_tokens == 33 and run.usage.output_tokens == 21
    assert sum(isinstance(x, Finding) for x in results) == 3
    assert all(isinstance(x, Finding) or "budget" in x for x in results)


def test_new_requests_reject_duplicate_no_critic_but_old_runs_remain_readable(runtime):
    with pytest.raises(ValidationError):
        RunRequest(ablation="no_critic")
    run = execute(runtime)
    old = run.model_dump()
    old["ablation"] = "no_critic"
    assert Run.model_validate(old).ablation == "no_critic"
