from collections import Counter

from finguardsim.graphs import build_graph, invoke_local
from finguardsim.models import Critique


def nodes(calls):
    names = ("load_case", "tools", "retrieve", "rule_decision", "single_agent", "transaction", "kyc", "network", "policy", "join_specialists",
             "investigator", "critic", "revision", "recommendation", "validate")
    def bind(name):
        def call(state):
            calls.append(name)
            if name == "critic":
                return {"critique": Critique(issues=["Kontrol"], unsupported_claims=[], overlooked_alternatives=[], requires_revision=True)}
            if name == "revision":
                return {"revision_count": 1}
            return {}
        return call
    return {name: bind(name) for name in names}


def test_critic_revision_is_bounded_and_goes_directly_to_recommendation():
    calls = []
    state = invoke_local(build_graph("B3", None, nodes(calls)), {"revision_count": 0})
    counts = Counter(calls)
    assert counts["critic"] == counts["revision"] == counts["investigator"] == 1
    assert calls[-3:] == ["revision", "recommendation", "validate"]
    assert state["revision_count"] == 1


def test_completed_revision_cannot_open_a_second_revision():
    calls = []
    invoke_local(build_graph("B3", None, nodes(calls)), {"revision_count": 1})
    assert "revision" not in calls
    assert calls[-2:] == ["recommendation", "validate"]


def test_local_graph_disables_environment_enabled_external_tracing(monkeypatch):
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "true")
    def forbidden(*args, **kwargs):
        raise AssertionError("External tracing client must not be created")
    monkeypatch.setattr("langsmith.client.Client", forbidden)
    calls = []
    invoke_local(build_graph("B0", None, nodes(calls)), {})
    assert calls[-1] == "validate"
