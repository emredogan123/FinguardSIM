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
                            "architecture": "human-in-the-loop-2.0", "network_view": request.network_view,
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
        try:
            case = self.store.case(run.case_id)
            if case is None:
                raise ValueError("Case no longer exists")
            case, context, history_evidence = aggregate(case, self.store, run.versions.get("network_view", "provided"))
            run.case_snapshot = case.model_dump(mode="json")
            run.context_snapshot = context
            audit("CASE_DATA_COLLECTED", {"context":context,"snapshot_sha256":digest(run.case_snapshot)})
            audit("case_validated", {"case_id": case.case_id, "missing_fields": case.missing_fields,
                                     "case_sha256": digest(case.model_dump(mode="json"))})
            tools = [analyze_transactions, analyze_kyc]
            if run.ablation != "no_graph":
                tools.append(analyze_graph)
            with ThreadPoolExecutor(max_workers=3) as executor:
                run.evidence = list(executor.map(lambda tool: tool(case), tools))
            for item in run.evidence:
                audit("tool_result", item.model_dump(mode="json"))
            policies = [] if run.ablation == "no_rag" else retrieve(case, run.evidence, self.policies)
            run.evidence += policy_evidence(case, policies) + history_evidence
            audit("retrieval", {"algorithm": "controlled-keyword-1.0", "sources": [p.model_dump(mode="json") for p in policies],
                                "no_supporting_source": not bool(policies),
                                "ablation_changes_information": run.ablation in ("no_graph", "no_rag")})
            expected = rule_decision(case, run.evidence, policies)
            demo_specialists = rule_findings(case, run.evidence)
            bundle = {"case": case.model_dump(mode="json"),
                      "evidence": [e.model_dump(mode="json") for e in run.evidence],
                      "policies": [p.model_dump(mode="json") for p in policies],
                      "context": context,
                      "required_missing_information": sorted(set(case.missing_fields) | {
                          field for e in run.evidence for field in e.finding.get("missing_information", [])})}
            provider = self.provider_class(self.settings, run, audit)
            if run.variant == "B0":
                run.findings = demo_specialists
                run.decision = expected
                audit("rule_baseline", {"rubric": RULE_VERSION, "llm_calls": 0})
            elif run.variant == "B1":
                run.decision = provider.complete("single_agent", "Assess the complete evidence bundle and produce the final proposal.",
                    DecisionProposal, bundle, lambda: expected.model_dump())
            else:
                # Transaction/network are deterministic tools, not extra LLM agents.
                run.findings.extend(f for f in demo_specialists if f.role in ("Transaction Analysis", "Network / Graph Analysis"))
                roles = [("kyc", "Compare observed behaviour to known customer profile")]
                if run.ablation != "no_rag":
                    roles.append(("policy", "Assess applicability and limits of retrieved policy excerpts"))
                for role, instruction in roles:
                    relevant = [e for e in run.evidence if e.kind == role]
                    def demo_specialist(role=role, relevant=relevant):
                        found = next(iter(rule_findings(case, relevant)), None)
                        return (found or Finding(role=role, summary="Kontrollü demo: araç/kaynak gözlemleri incelendi.",
                            supporting_evidence_ids=[e.evidence_id for e in relevant],
                            missing_information=list(case.missing_fields),
                            alternative_explanations=list(expected.alternative_explanations),
                            claims=[Claim(text="Araç gözlemi", evidence_ids=[e.evidence_id]) for e in relevant])).model_dump()
                    finding = provider.complete(role, instruction + "; retain ALL known missing fields. Return a role finding.",
                                                Finding, bundle, demo_specialist)
                    finding.role = role
                    run.findings.append(finding)
                    audit("specialist_finding", finding.model_dump(mode="json"))
                def demo_investigator():
                    return Finding(role="investigator", summary=expected.rationale,
                        supporting_evidence_ids=expected.supporting_evidence_ids,
                        opposing_evidence_ids=expected.opposing_evidence_ids,
                        missing_information=expected.missing_information,
                        alternative_explanations=expected.alternative_explanations,
                        claims=[Claim(text=expected.rationale, evidence_ids=expected.supporting_evidence_ids)]).model_dump()
                bundle["specialist_findings"] = [f.model_dump(mode="json") for f in run.findings]
                investigator = provider.complete("investigator", "Synthesize support, counter-evidence, missing facts and hypothetical alternatives. Do not finalize guilt.",
                                                   Finding, bundle, demo_investigator)
                investigator.role = "investigator"
                run.findings.append(investigator)
                audit("investigator", investigator.model_dump(mode="json"))
                if run.variant == "B3" and run.ablation != "no_critic":
                    bundle["investigator"] = investigator.model_dump(mode="json")
                    mechanical = mechanical_critique(case, run.evidence, investigator)
                    critique = provider.complete("critic", "Audit unsupported factual claims, contradictions, missed legitimate hypotheses and certainty with missing information. Return issues only; add no facts.",
                                                  Critique, bundle, lambda: mechanical.model_dump())
                    # Deterministic reference checks cannot be waived by an LLM.
                    critique.issues = list(dict.fromkeys(critique.issues + mechanical.issues))
                    critique.unsupported_claims = list(dict.fromkeys(critique.unsupported_claims + mechanical.unsupported_claims))
                    critique.overlooked_alternatives = list(dict.fromkeys(critique.overlooked_alternatives + mechanical.overlooked_alternatives))
                    critique.requires_revision = critique.requires_revision or mechanical.requires_revision
                    if not set(critique.counter_evidence_ids) <= {e.evidence_id for e in run.evidence}:
                        raise ValueError("Unknown critic evidence reference")
                    run.critique = critique
                    audit("critic", critique.model_dump(mode="json"))
                    bundle["critique"] = critique.model_dump(mode="json")
                    if critique.requires_revision:
                        run.revision_count = 1
                        investigator = provider.complete("investigator_revision", "Revise once using the critique. Remove unsupported claims and preserve missing fields. No new facts.",
                            Finding, bundle, demo_investigator)
                        investigator.role = "investigator_revision"
                        run.findings.append(investigator)
                        audit("revision", investigator.model_dump(mode="json"))
                        bundle["revised_investigator"] = investigator.model_dump(mode="json")
                run.decision = provider.complete("recommendation", "Produce CLOSE / MONITOR / FURTHER_REVIEW / SEND_TO_COMPLIANCE proposal from evidence and critique. MONITOR requires explicit signals and reassessment condition. Never decide legal reporting. Preserve uncertainty and source limits.",
                                                 DecisionProposal, bundle, lambda: expected.model_dump())
            validate_references(case, run.evidence, run.findings, run.decision, policies, {h['case_id'] for h in context['history']})
            audit("proposal_validated", {"decision": run.decision.model_dump(mode="json"),
                                         "revision_count": run.revision_count,
                                         "semantic_support": "not established by reference existence; evaluate separately"})
            run.status = "SUCCEEDED"
        except Exception as exc:
            run.status = "FAILED"
            run.decision = None
            # API keys are never interpolated into errors; HTTP adapter suppresses response bodies.
            run.error = f"{type(exc).__name__}: {str(exc)[:1600]}"
            for key in (self.settings.api_key, self.settings.gemini_api_key):
                if key:
                    run.error = run.error.replace(key, "[REDACTED]")
            audit("failed", {"error": run.error})
        finally:
            run.completed_at = now()
            run.duration_ms = round((perf_counter() - start) * 1000, 3)
            self.store.save(run)
        return run
