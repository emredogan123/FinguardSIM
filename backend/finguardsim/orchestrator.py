from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from time import perf_counter
from uuid import uuid4

from .analysis import (analyze_graph, analyze_kyc, analyze_transactions,
                       rule_decision, rule_findings, RULE_VERSION, TOOL_VERSION)
from .config import Settings
from .llm import PROMPT_VERSION, Provider
from .models import (AuditEvent, Case, Claim, Critique, DecisionProposal, Finding,
                     Run, RunRequest, validate_references)
from .retrieval import policy_evidence, retrieve
from .aggregation import aggregate
from .graphs import build_graph, invoke_local


def now():
    return datetime.now(timezone.utc)


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def mechanical_critique(case: Case, evidence, investigator: Finding) -> Critique:
    ids = {e.evidence_id for e in evidence}
    unsupported = [c.text for c in investigator.claims if not c.evidence_ids or not set(c.evidence_ids) <= ids]
    issues = []
    required_missing = set(case.missing_fields)
    for item in evidence:
        required_missing.update(item.finding.get("missing_information", []))
    missing = required_missing - set(investigator.missing_information)
    if missing:
        issues.append("Bilinen eksik bilgiler korunmadı: " + ", ".join(sorted(missing)))
    if any(term in investigator.summary.lower() for term in ("kesin suçlu", "certainly guilty", "proven criminal")):
        issues.append("Mevcut kanıtın ötesinde kesin suç isnadı")
    alternatives = [] if investigator.alternative_explanations else [
        "Meşru faaliyet / hesaplar arası aktarım olasılığı doğrulanacak bir hipotez olarak değerlendirilmelidir."]
    return Critique(issues=issues, unsupported_claims=unsupported,
                    overlooked_alternatives=alternatives,
                    supported_claims=[c.text for c in investigator.claims if c.evidence_ids and set(c.evidence_ids)<=ids],
                    counter_evidence_ids=investigator.opposing_evidence_ids,
                    missing_information=sorted(required_missing),
                    required_reanalysis=issues + unsupported,
                    requires_revision=bool(issues or unsupported or alternatives))


class Orchestrator:
    def __init__(self, store, settings: Settings, policies, provider_class=Provider):
        self.store, self.settings, self.policies = store, settings, policies
        self.provider_class = provider_class

    def create(self, case: Case, request: RunRequest) -> Run:
        if request.variant == "B0" and request.ablation:
            raise ValueError("Ablations are defined for B3 only")
        if request.ablation and request.variant != "B3":
            raise ValueError("Ablations are defined for B3 only")
        run = Run(run_id=str(uuid4()), case_id=case.case_id, variant=request.variant,
                  provider="rules" if request.variant == "B0" else request.provider,
                  ablation=request.ablation, status="RUNNING", created_at=now(),
                  versions={"app": "0.1.0", "tools": TOOL_VERSION, "rubric": RULE_VERSION, "prompt": PROMPT_VERSION,
                            "model": (self.settings.credentials(request.provider)[1] or None) if request.variant != "B0" else None,
                            "dataset": case.dataset_id, "data_version": case.data_version,
                            "case_sha256": digest(case.model_dump(mode="json")),
                            "policies_sha256": digest([p.model_dump(mode="json") for p in self.policies]),
                            "mode": "rules" if request.variant == "B0" else request.provider,
                            "architecture": "human-in-the-loop-2.0", "engine": "langgraph", "graph_version": "v2-parity-1", "network_view": request.network_view,
                            "budget": {"max_calls": self.settings.max_calls,
                                       "max_output_tokens_per_call": self.settings.max_output_tokens,
                                       "max_input_chars_per_call": self.settings.max_input_chars},
                            "prices_usd_per_million": {"input": self.settings.prices(request.provider)[0] or None,
                                                       "output": self.settings.prices(request.provider)[1] or None}})
        self.store.save(run)
        return run

    def execute(self, run_id: str):
        run = self.store.run(run_id)
        if run is None or run.status != "RUNNING":
            return
        start = perf_counter()
        def audit(step, details):
            run.audit.append(AuditEvent(timestamp=now(), step=step, details=details))
            self.store.save(run)
        runtime = _Execution(self, run, audit)
        try:
            graph = build_graph(run.variant, run.ablation, runtime.nodes())
            invoke_local(graph, {"revision_count": 0})
            run.status = "SUCCEEDED"
        except Exception as exc:
            run.status, run.decision = "FAILED", None
            run.error = f"{type(exc).__name__}: {str(exc)}"
            for key in (self.settings.api_key, self.settings.gemini_api_key):
                if key:
                    run.error = run.error.replace(key, "[REDACTED]")
            run.error = run.error[:1600]
            audit("failed", {"error": run.error})
        finally:
            run.completed_at = now()
            run.duration_ms = round((perf_counter() - start) * 1000, 3)
            self.store.save(run)
        return run


class _Execution:
    def __init__(self, orchestrator, run, audit):
        self.owner, self.run, self.audit = orchestrator, run, audit
        self.provider = None

    def nodes(self):
        names = ("load_case", "tools", "retrieve", "rule_decision", "single_agent", "specialists",
                 "investigator", "critic", "revision", "recommendation", "validate")
        def bind(name):
            def call(state):
                self.audit("graph_node", {"node": name, "graph_version": "v2-parity-1"})
                return getattr(self, name)(state)
            return call
        return {name: bind(name) for name in names}

    def load_case(self, state):
        case = self.owner.store.case(self.run.case_id)
        if case is None:
            raise ValueError("Case no longer exists")
        case, context, history_evidence = aggregate(case, self.owner.store, self.run.versions.get("network_view", "provided"))
        self.history_evidence = history_evidence
        self.run.case_snapshot = case.model_dump(mode="json")
        self.run.context_snapshot = context
        self.audit("CASE_DATA_COLLECTED", {"context": context, "snapshot_sha256": digest(self.run.case_snapshot)})
        self.audit("case_validated", {"case_id": case.case_id, "missing_fields": case.missing_fields,
                                      "case_sha256": digest(case.model_dump(mode="json"))})
        return {"case": case, "context": context}

    def tools(self, state):
        tools = [analyze_transactions, analyze_kyc]
        if self.run.ablation != "no_graph":
            tools.append(analyze_graph)
        with ThreadPoolExecutor(max_workers=3) as executor:
            self.run.evidence = list(executor.map(lambda tool: tool(state["case"]), tools))
        for item in self.run.evidence:
            self.audit("tool_result", item.model_dump(mode="json"))
        return {"evidence": self.run.evidence}

    def retrieve(self, state):
        case = state["case"]
        policies = [] if self.run.ablation == "no_rag" else retrieve(case, self.run.evidence, self.owner.policies)
        self.run.evidence += policy_evidence(case, policies) + self.history_evidence
        self.audit("retrieval", {"algorithm": "controlled-keyword-1.0", "sources": [p.model_dump(mode="json") for p in policies],
                                 "no_supporting_source": not bool(policies),
                                 "ablation_changes_information": self.run.ablation in ("no_graph", "no_rag")})
        expected = rule_decision(case, self.run.evidence, policies)
        bundle = {"case": case.model_dump(mode="json"), "evidence": [e.model_dump(mode="json") for e in self.run.evidence],
                  "policies": [p.model_dump(mode="json") for p in policies], "context": state["context"],
                  "required_missing_information": sorted(set(case.missing_fields) | {
                      field for e in self.run.evidence for field in e.finding.get("missing_information", [])})}
        self.provider = self.owner.provider_class(self.owner.settings, self.run, self.audit)
        return {"policies": policies, "expected": expected, "demo_specialists": rule_findings(case, self.run.evidence),
                "bundle": bundle, "evidence": self.run.evidence}

    def rule_decision(self, state):
        self.run.findings = state["demo_specialists"]
        self.run.decision = state["expected"]
        self.audit("rule_baseline", {"rubric": RULE_VERSION, "llm_calls": 0})
        return {}

    def single_agent(self, state):
        self.run.decision = self.provider.complete("single_agent", "Assess the complete evidence bundle and produce the final proposal.",
            DecisionProposal, state["bundle"], lambda: state["expected"].model_dump())
        return {}

    def specialists(self, state):
        self.run.findings.extend(f for f in state["demo_specialists"] if f.role in ("Transaction Analysis", "Network / Graph Analysis"))
        roles = [("kyc", "Compare observed behaviour to known customer profile")]
        if self.run.ablation != "no_rag":
            roles.append(("policy", "Assess applicability and limits of retrieved policy excerpts"))
        for role, instruction in roles:
            relevant = [e for e in self.run.evidence if e.kind == role]
            def demo_specialist(role=role, relevant=relevant):
                found = next(iter(rule_findings(state["case"], relevant)), None)
                return (found or Finding(role=role, summary="Kontrollü demo: araç/kaynak gözlemleri incelendi.",
                    supporting_evidence_ids=[e.evidence_id for e in relevant], missing_information=list(state["case"].missing_fields),
                    alternative_explanations=list(state["expected"].alternative_explanations),
                    claims=[Claim(text="Araç gözlemi", evidence_ids=[e.evidence_id]) for e in relevant])).model_dump()
            finding = self.provider.complete(role, instruction + "; retain ALL known missing fields. Return a role finding.",
                                             Finding, state["bundle"], demo_specialist)
            finding.role = role
            self.run.findings.append(finding)
            self.audit("specialist_finding", finding.model_dump(mode="json"))
        state["bundle"]["specialist_findings"] = [f.model_dump(mode="json") for f in self.run.findings]
        return {"bundle": state["bundle"]}

    def demo_investigator(self, state):
        expected = state["expected"]
        return Finding(role="investigator", summary=expected.rationale,
            supporting_evidence_ids=expected.supporting_evidence_ids, opposing_evidence_ids=expected.opposing_evidence_ids,
            missing_information=expected.missing_information, alternative_explanations=expected.alternative_explanations,
            claims=[Claim(text=expected.rationale, evidence_ids=expected.supporting_evidence_ids)]).model_dump()

    def investigator(self, state):
        finding = self.provider.complete("investigator", "Synthesize support, counter-evidence, missing facts and hypothetical alternatives. Do not finalize guilt.",
            Finding, state["bundle"], lambda: self.demo_investigator(state))
        finding.role = "investigator"
        self.run.findings.append(finding)
        self.audit("investigator", finding.model_dump(mode="json"))
        return {"investigator": finding}

    def critic(self, state):
        bundle = {**state["bundle"], "investigator": state["investigator"].model_dump(mode="json")}
        mechanical = mechanical_critique(state["case"], self.run.evidence, state["investigator"])
        critique = self.provider.complete("critic", "Audit unsupported factual claims, contradictions, missed legitimate hypotheses and certainty with missing information. Return issues only; add no facts.",
            Critique, bundle, lambda: mechanical.model_dump())
        critique.issues = list(dict.fromkeys(critique.issues + mechanical.issues))
        critique.unsupported_claims = list(dict.fromkeys(critique.unsupported_claims + mechanical.unsupported_claims))
        critique.overlooked_alternatives = list(dict.fromkeys(critique.overlooked_alternatives + mechanical.overlooked_alternatives))
        critique.requires_revision = critique.requires_revision or mechanical.requires_revision
        if not set(critique.counter_evidence_ids) <= {e.evidence_id for e in self.run.evidence}:
            raise ValueError("Unknown critic evidence reference")
        self.run.critique = critique
        self.audit("critic", critique.model_dump(mode="json"))
        bundle["critique"] = critique.model_dump(mode="json")
        return {"bundle": bundle, "critique": critique}

    def revision(self, state):
        self.run.revision_count = 1
        finding = self.provider.complete("investigator_revision", "Revise once using the critique. Remove unsupported claims and preserve missing fields. No new facts.",
            Finding, state["bundle"], lambda: self.demo_investigator(state))
        finding.role = "investigator_revision"
        self.run.findings.append(finding)
        self.audit("revision", finding.model_dump(mode="json"))
        bundle = {**state["bundle"], "revised_investigator": finding.model_dump(mode="json")}
        return {"bundle": bundle, "investigator": finding, "revision_count": 1}

    def recommendation(self, state):
        self.run.decision = self.provider.complete("recommendation", "Produce CLOSE / MONITOR / FURTHER_REVIEW / SEND_TO_COMPLIANCE proposal from evidence and critique. MONITOR requires explicit signals and reassessment condition. Never decide legal reporting. Preserve uncertainty and source limits.",
            DecisionProposal, state["bundle"], lambda: state["expected"].model_dump())
        return {}

    def validate(self, state):
        validate_references(state["case"], self.run.evidence, self.run.findings, self.run.decision, state["policies"],
                            {h["case_id"] for h in state["context"].get("history", [])})
        self.audit("proposal_validated", {"decision": self.run.decision.model_dump(mode="json"),
            "revision_count": self.run.revision_count, "semantic_support": "not established by reference existence; evaluate separately"})
        return {}
