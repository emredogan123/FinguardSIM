"""Explicit local LangGraph workflows. Persistence remains in Store/workflow.py."""
from typing import Any, TypedDict, Annotated

from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context


def merge_results(left, right):
    return {**left, **right}


GRAPH_VERSION = "seven-agent-3.0"


class AnalysisState(TypedDict, total=False):
    case: Any
    context: dict
    evidence: list
    policies: list
    expected: Any
    demo_specialists: list
    bundle: dict
    investigator: Any
    critique: Any
    revision_count: int
    specialist_results: Annotated[dict, merge_results]
    specialist_errors: Annotated[dict, merge_results]


def build_graph(variant, ablation, nodes):
    if variant not in {"B0", "B1", "B2", "B3"}:
        raise ValueError("Unknown graph variant")
    if ablation and (variant != "B3" or ablation not in {"no_graph", "no_rag"}):
        raise ValueError("Invalid graph ablation")
    graph = StateGraph(AnalysisState)
    route = ["load_case", "tools", "retrieve"]
    roles = ["transaction", "kyc"]
    if ablation != "no_graph":
        roles.append("network")
    if ablation != "no_rag":
        roles.append("policy")
    if variant == "B0":
        route += ["rule_decision", "validate"]
    elif variant == "B1":
        route += ["single_agent", "validate"]
    else:
        route += ["join_specialists", "investigator"]
        if variant == "B3":
            route += ["critic"]
        else:
            route += ["recommendation", "validate"]
    extra = ["revision", "recommendation", "validate"] if route[-1] == "critic" else []
    for name in dict.fromkeys(route + extra + (roles if variant in {"B2", "B3"} else [])):
        graph.add_node(name, nodes[name])
    graph.add_edge(START, route[0])
    for before, after in zip(route, route[1:]):
        if before == "retrieve" and after == "join_specialists":
            for role in roles:
                graph.add_edge("retrieve", role)
            graph.add_edge(roles, "join_specialists")
            continue
        graph.add_edge(before, after)
    if route[-1] == "critic":
        graph.add_conditional_edges("critic", lambda s: "revision" if s["critique"].requires_revision and not s.get("revision_count", 0) else "recommendation",
                                    {"revision": "revision", "recommendation": "recommendation"})
        graph.add_edge("revision", "recommendation")
        graph.add_edge("recommendation", "validate")
    graph.add_edge("validate", END)
    return graph.compile()


def invoke_local(graph, state, max_concurrency=2):
    # Disable automatic LangSmith tracing even if a host environment enables it.
    with tracing_context(enabled=False):
        return graph.invoke(state, config={"callbacks": [], "recursion_limit": 32,
                                          "max_concurrency": max(1, min(4, max_concurrency))})
