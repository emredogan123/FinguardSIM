"""Versioned evidence aggregation and bounded, as-of previous-case retrieval."""
from .models import Case, Evidence


def aggregate(case, store, network_view="provided"):
    # No customer identity is inferred from an account number reused by a fixture.
    history=[]
    if case.customer_id:
        for other in store.cases():
            if other.case_id==case.case_id or other.dataset_id!=case.dataset_id or other.customer_id!=case.customer_id or other.reviewed_at>=case.reviewed_at:
                continue
            from .workflow import Workflow
            record=Workflow(store).records(other)
            for d in record["decisions"]:
                from datetime import datetime
                approved=[r for r in record["reviews"] if r["decision_id"]==d["decision_id"] and r["result"]=="APPROVE" and datetime.fromisoformat(r["created_at"])<=case.reviewed_at]
                if approved and datetime.fromisoformat(d["created_at"])<=case.reviewed_at:
                    history.append({"case_id":other.case_id,"alert_id":other.alert_id,"reviewed_at":other.reviewed_at.isoformat(),
                        "outcome":d["decision"],"analyst_note":d["decision_note"],"decision_id":d["decision_id"],
                        "evidence_ids":d["snapshot"]["run"]["decision"]["supporting_evidence_ids"]})
                    break
    history=sorted(history,key=lambda x:x["reviewed_at"],reverse=True)[:20]
    raw=case.model_dump(mode="json")
    removed=[]
    if network_view=="bank_visible":
        internal={a.account_id for a in case.accounts if a.visibility=="internal"}|{case.subject_account_id}
        visible=[t for t in raw["transactions"] if t["from_account"] in internal or t["to_account"] in internal]
        removed=[t["transaction_id"] for t in raw["transactions"] if t not in visible]
        raw["transactions"]=visible
        raw["trigger_transactions"]=[t for t in raw["trigger_transactions"] if t not in removed]
        if removed:
            raw["missing_fields"]=sorted(set(raw["missing_fields"]+["network.external_relationships"]))
        case=Case.model_validate(raw)
    context={"aggregator_version":"case-aggregator-2.0","network_view":network_view,
        "omitted_transaction_ids":removed,"history":history,"history_available":bool(case.customer_id),
        "history_limit":20,"as_of":case.reviewed_at.isoformat(),
        "alert":{"rule_id":case.rule_id,"rule_name":case.rule_name,"description":case.trigger_description,
                 "trigger_transactions":case.trigger_transactions,"created_at":case.alert_created_at.isoformat() if case.alert_created_at else None},
        "unknown_context":[name for name in ("customer_id","rule_id","rule_name","trigger_description","customer_segment") if getattr(case,name) is None]}
    history_evidence=[]
    if history:
        history_evidence=[Evidence(evidence_id=f"{case.case_id}:history",case_id=case.case_id,kind="history",producer="previous-case-retrieval/2.0",
            source_refs=[h["case_id"] for h in history],parameters={"as_of":context["as_of"],"same_customer_and_dataset":True},finding={"previous_cases":history})]
    return case,context,history_evidence
