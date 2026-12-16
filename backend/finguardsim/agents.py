"""Explicit information boundaries for the seven research roles."""
import json

from .config import ROOT

SPECIALISTS = ("transaction", "kyc", "network", "policy")
KINDS = {"transaction": {"transaction"}, "kyc": {"kyc", "transaction"},
         "network": {"graph"}, "policy": {"policy", "transaction", "kyc", "graph"}}


def load_rubric():
    return json.loads((ROOT / "data" / "review_rubric.json").read_text(encoding="utf-8"))


def specialist_payload(role, case, evidence, policies):
    meta = {key: value for key, value in case.model_dump(mode="json").items()
            if key in {"case_id", "subject_account_id", "window_start", "window_end", "reviewed_at", "missing_fields"}}
    relevant = [e for e in evidence if e.kind in KINDS[role]]
    payload = {"case": meta, "allowed_evidence_ids": [e.evidence_id for e in relevant],
               "allowed_passage_ids": [p.policy_id for p in policies] if role == "policy" else [],
               "required_missing_information": sorted(set(case.missing_fields) | {
                   f for e in relevant for f in e.finding.get("missing_information", [])})}
    if role == "policy":
        # Policy interprets indicator outputs; it does not receive raw accounts or transactions.
        fields = {"transaction": {"per_currency", "temporal_limitation"},
                  "kyc": {"material_mismatch", "comparison_status", "missing_information", "limitation"},
                  "graph": {"patterns", "subject_in_cycle", "fan_in", "fan_out"}}
        payload["indicators"] = [{"evidence_id": e.evidence_id, "kind": e.kind,
                                  "finding": {k: v for k, v in e.finding.items() if k in fields[e.kind]}}
                                 for e in relevant if e.kind != "policy"]
        payload["passages"] = [p.model_dump(mode="json") for p in policies]
    else:
        payload["evidence"] = [e.model_dump(mode="json") for e in relevant]
    if role == "transaction":
        payload["alarm"] = {key: getattr(case, key) for key in
                            ("alert_id", "rule_id", "rule_name", "trigger_description", "trigger_transactions")}
    if role == "network":
        payload["subgraph"] = {"accounts": [a.model_dump(mode="json", exclude={"profile"}) for a in case.accounts],
                               "transactions": [t.model_dump(mode="json", exclude={"description"}) for t in case.transactions]}
    return payload


def payload_for(role, state, run, rubric):
    case, policies = state["case"], state["policies"]
    if role in SPECIALISTS:
        return specialist_payload(role, case, run.evidence, policies)
    base = {"case": {"case_id": case.case_id, "missing_fields": case.missing_fields},
            "allowed_evidence_ids": [e.evidence_id for e in run.evidence],
            "allowed_passage_ids": [p.policy_id for p in policies],
            "required_missing_information": sorted(set(case.missing_fields) | {
                f for e in run.evidence for f in e.finding.get("missing_information", [])})}
    catalog = [{"evidence_id": e.evidence_id, "kind": e.kind, "status": e.status, "source_refs": e.source_refs}
               for e in run.evidence]
    if role == "single_agent":
        roles = [r for r in SPECIALISTS if not (r == "network" and run.ablation == "no_graph")
                 and not (r == "policy" and run.ablation == "no_rag")]
        base["specialist_inputs"] = {r: specialist_payload(r, case, run.evidence, policies) for r in roles}
        base["local_research_rubric"] = rubric
        base["history"] = [e.model_dump(mode="json") for e in run.evidence if e.kind == "history"]
    else:
        base["evidence_catalog"] = catalog
        base["specialist_findings"] = [f.model_dump(mode="json") for f in run.findings if f.role in SPECIALISTS]
        if role in {"investigator", "investigator_revision"}:
            base["history"] = [e.model_dump(mode="json") for e in run.evidence if e.kind == "history"]
        if "investigator" in state:
            base["investigator"] = state["investigator"].model_dump(mode="json")
        if "critique" in state:
            base["critique"] = state["critique"].model_dump(mode="json")
        if role == "critic":
            base["evidence"] = [e.model_dump(mode="json") for e in run.evidence]
            base["passages"] = [p.model_dump(mode="json") for p in policies]
        if role == "recommendation":
            base["local_research_rubric"] = rubric
    return base


def validate_scope(finding, payload):
    refs = finding.supporting_evidence_ids + finding.opposing_evidence_ids
    refs += [ref for claim in finding.claims for ref in claim.evidence_ids]
    if not set(refs) <= set(payload["allowed_evidence_ids"]) | set(payload["allowed_passage_ids"]):
        raise ValueError("Agent cited a reference outside its visible scope")
