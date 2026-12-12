from copy import deepcopy
from decimal import Decimal

import pytest
from pydantic import ValidationError

from finguardsim.analysis import (analyze_graph, analyze_kyc, analyze_transactions,
                                rule_decision, rule_findings)
from finguardsim.models import Case, DecisionProposal, validate_references


def sample_case(**updates):
    raw = {
        "case_id": "test", "alert_id": "existing-alert", "dataset_id": "controlled-tests",
        "data_version": "1", "subject_account_id": "S",
        "accounts": [{"account_id": "S", "profile": {"occupation": "employee", "monthly_income": "3000", "income_currency": "USD", "source": "test", "simulated": True}},
                     {"account_id": "A"}, {"account_id": "B"}, {"account_id": "C"}],
        "transactions": [
            {"transaction_id": "t1", "timestamp": "2026-01-02T00:00:00Z", "from_account": "A", "to_account": "S", "amount": "100.10", "currency": "USD"},
            {"transaction_id": "t2", "timestamp": "2026-01-03T00:00:00Z", "from_account": "S", "to_account": "B", "amount": "40.05", "currency": "USD"},
            {"transaction_id": "t3", "timestamp": "2026-01-04T00:00:00Z", "from_account": "C", "to_account": "S", "amount": "500", "currency": "EUR"},
        ],
        "reviewed_at": "2026-01-31T00:00:00Z", "window_start": "2026-01-01T00:00:00Z",
        "window_end": "2026-01-31T00:00:00Z", "source": "controlled synthetic unit fixture",
        "simulated_context": ["All profile and transactions are synthetic tests."],
    }
    raw.update(updates)
    return Case.model_validate(raw)


def test_exact_totals_currency_separation_and_source_trace():
    case = sample_case()
    evidence = analyze_transactions(case)
    values = evidence.finding["per_currency"]
    assert Decimal(values["USD"]["incoming"]) == Decimal("100.10")
    assert Decimal(values["USD"]["outgoing"]) == Decimal("40.05")
    assert Decimal(values["USD"]["net"]) == Decimal("60.05")
    assert Decimal(values["EUR"]["incoming"]) == Decimal("500")
    assert values["EUR"]["pass_through_ratio"] == "0"
    assert evidence.source_refs == ["t1", "t2", "t3"]
    assert "total_amount" not in evidence.finding


def test_self_transfer_is_not_external_inflow_or_outflow():
    case = sample_case()
    row = case.transactions[0].model_copy(update={"transaction_id": "self", "from_account": "S", "to_account": "S"})
    case = Case.model_validate({**case.model_dump(), "transactions": [row]})
    flow = analyze_transactions(case).finding["per_currency"]["USD"]
    assert flow["incoming"] == flow["outgoing"] == "0"
    assert flow["self_transfer"] == "100.10"
    assert flow["pass_through_ratio"] is None
    assert analyze_graph(case).finding["subject_in_cycle"] is False


def test_unknown_income_is_not_zero_and_decision_keeps_missing_fields():
    case = sample_case(accounts=[{"account_id": n} for n in "SABC"])
    kyc = analyze_kyc(case)
    assert kyc.status == "MISSING"
    assert kyc.finding["monthly_income"] is None
    assert kyc.finding["observed_incoming"] is None
    evidence = [analyze_transactions(case), kyc, analyze_graph(case)]
    decision = rule_decision(case, evidence, [])
    assert decision.recommendation == "FURTHER_REVIEW"
    assert set(case.missing_fields) <= set(decision.missing_information)


def test_income_uses_observed_period_and_matching_currency_only():
    case = sample_case(window_end="2026-01-16T00:00:00Z")
    finding = analyze_kyc(case).finding
    assert Decimal(finding["expected_income_for_window"]) == Decimal("1500")
    assert Decimal(finding["observed_incoming"]) == Decimal("100.10")
    assert finding["material_mismatch"] is False


def test_zero_declared_income_is_known_but_ratio_is_undefined():
    case = sample_case()
    case.accounts[0].profile.monthly_income = Decimal("0")
    finding = analyze_kyc(case).finding
    assert finding["monthly_income"] == "0"
    assert finding["income_ratio"] is None
    assert finding["comparison_status"] == "partial_currency"
    assert finding["material_mismatch"] is True


def test_uncompared_currency_is_missing_context_not_legitimate_zero():
    case = sample_case()
    evidence = [analyze_transactions(case), analyze_kyc(case), analyze_graph(case)]
    assert "profile.expected_activity.EUR" in evidence[1].finding["missing_information"]
    assert evidence[1].finding["uncompared_currencies"] == ["EUR"]
    assert rule_decision(case, evidence, []).recommendation == "FURTHER_REVIEW"


def test_future_profile_context_cannot_leak_into_review():
    raw = sample_case().model_dump(mode="json")
    raw["accounts"][0]["profile"]["known_at"] = "2026-11-03T00:00:00Z"
    with pytest.raises(ValidationError, match="not available at review time"):
        Case.model_validate(raw)


def test_directed_cycle_has_real_witness_and_no_invented_edges():
    case = sample_case()
    raw = case.model_dump(mode="json")
    raw["transactions"].append({"transaction_id": "t4", "timestamp": "2026-01-05T00:00:00Z", "from_account": "B", "to_account": "A", "amount": "20", "currency": "USD"})
    case = Case.model_validate(raw)
    evidence = analyze_graph(case)
    assert evidence.finding["subject_in_cycle"] is True
    assert set(evidence.finding["cycle_accounts"]) == {"S", "A", "B"}
    assert set(evidence.finding["cycle_transaction_ids"]) == {"t1", "t2", "t4"}
    assert evidence.finding["fan_in"] == 2
    assert evidence.finding["fan_out"] == 1
    assert evidence == analyze_graph(case)


def test_compound_graph_and_high_pass_through_goes_to_compliance_with_missing_context_preserved():
    raw = sample_case().model_dump(mode="json")
    raw["accounts"] = [{"account_id": n} for n in ["S", "A", "B", "C", "D", "E", "F"]]
    raw["transactions"] = []
    for i, (sender, receiver, amount) in enumerate([
        ("A", "S", "100"), ("B", "S", "100"), ("C", "S", "100"),
        ("S", "D", "90"), ("S", "E", "90"), ("S", "F", "90"),
    ]):
        raw["transactions"].append({"transaction_id": f"f{i}", "timestamp": "2026-01-02T00:00:00Z", "from_account": sender, "to_account": receiver, "amount": amount, "currency": "USD"})
    case = Case.model_validate(raw)
    evidence = [analyze_transactions(case), analyze_kyc(case), analyze_graph(case)]
    decision = rule_decision(case, evidence, [])
    assert decision.recommendation == "SEND_TO_COMPLIANCE_REVIEW"
    assert case.missing_fields
    assert set(case.missing_fields) <= set(decision.missing_information)
    validate_references(case, evidence, rule_findings(case, evidence), decision, [])


def test_single_unexplained_indicator_with_full_context_is_monitor():
    raw = sample_case().model_dump(mode="json")
    raw["transactions"] = [
        {"transaction_id": f"m{i}", "timestamp": "2026-01-02T00:00:00Z", "from_account": sender,
         "to_account": "S", "amount": "50", "currency": "USD"}
        for i, sender in enumerate("ABC")
    ]
    case = Case.model_validate(raw)
    evidence = [analyze_transactions(case), analyze_kyc(case), analyze_graph(case)]
    assert evidence[2].finding["patterns"] == ["fan_in"]
    decision = rule_decision(case, evidence, [])
    assert decision.missing_information == []
    assert decision.recommendation == "MONITOR"


def test_graph_ablation_is_further_review_and_explicit_missing_analysis():
    case = sample_case()
    decision = rule_decision(case, [analyze_transactions(case), analyze_kyc(case)], [])
    assert decision.recommendation == "FURTHER_REVIEW"
    assert "analysis.graph" in decision.missing_information


def test_future_information_and_unknown_accounts_are_rejected():
    case = sample_case()
    raw = case.model_dump(mode="json")
    raw["transactions"][0]["timestamp"] = "2026-02-01T00:00:00Z"
    with pytest.raises(ValidationError, match="outside review window"):
        Case.model_validate(raw)
    raw = case.model_dump(mode="json")
    raw["transactions"][0]["to_account"] = "invented"
    with pytest.raises(ValidationError, match="Unknown transaction account"):
        Case.model_validate(raw)


def test_invalid_and_cross_case_evidence_refs_rejected():
    case = sample_case()
    evidence = [analyze_transactions(case), analyze_kyc(case), analyze_graph(case)]
    decision = rule_decision(case, evidence, [])
    bad = decision.model_copy(update={"supporting_evidence_ids": ["other:transactions"]})
    with pytest.raises(ValueError, match="Unknown decision evidence"):
        validate_references(case, evidence, [], bad, [])
    evidence[0].case_id = "other"
    with pytest.raises(ValueError, match="cross-case"):
        validate_references(case, evidence, [], decision, [])


def test_technical_error_cannot_be_decision():
    with pytest.raises(ValidationError):
        DecisionProposal(recommendation="FAILED", rationale="error", supporting_evidence_ids=[], opposing_evidence_ids=[], missing_information=[], alternative_explanations=[], policy_refs=[])
