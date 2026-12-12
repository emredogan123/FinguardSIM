from datetime import datetime, timezone
from decimal import Decimal
import json

import pytest

from finguardsim.config import Settings
from finguardsim.experiments import read_annotations, read_manifest, run_experiment, summarize
from finguardsim.models import AuditEvent, DecisionProposal, Run, Usage


def make_run(case_id, prediction=None, *, variant="B1", status="SUCCEEDED", run_id=None):
    decision = None if prediction is None else DecisionProposal(
        recommendation=prediction, rationale="Controlled summary-metric fixture",
        supporting_evidence_ids=[], opposing_evidence_ids=[], missing_information=[],
        alternative_explanations=[], policy_refs=[])
    return Run(run_id=run_id or f"{case_id}-{prediction}-{variant}", case_id=case_id,
               variant=variant, provider="demo", status=status, created_at=datetime.now(timezone.utc),
               decision=decision, duration_ms=10)


def test_confusion_matrix_rates_and_failures_have_explicit_denominators():
    references = {"a": "CLOSE", "b": "FURTHER_REVIEW", "c": "SEND_TO_COMPLIANCE_REVIEW", "d": "SEND_TO_COMPLIANCE_REVIEW"}
    runs = [make_run("a", "SEND_TO_COMPLIANCE_REVIEW"), make_run("b", "CLOSE"),
            make_run("c", "FURTHER_REVIEW"), make_run("d", status="FAILED")]
    result = summarize(runs, references, list(references), 1)["B1"]
    assert result["attempted"] == 4
    assert result["succeeded"] == 3
    assert result["failed"] == 1
    assert result["false_close_rate"]["numerator"] == 1
    assert result["false_close_rate"]["denominator"] == 2
    assert result["false_close_rate"]["value"] == .5
    assert result["unnecessary_compliance_referral_rate"]["denominator"] == 1
    assert result["further_review_rate"]["denominator"] == 3
    assert result["further_review_rate"]["numerator"] == 1
    assert result["monitor_rate"]["numerator"] == 0
    assert result["unnecessary_compliance_referral_rate"]["numerator"] == 1
    assert result["confusion_matrix"]["counts"]["FURTHER_REVIEW"]["CLOSE"] == 1
    assert result["semantic"]["status"] == "unmeasured"
    assert result["semantic"]["unsupported_claim_rate"]["value"] is None


def test_absent_classes_and_all_failure_quality_are_unknown_not_zero():
    result = summarize([make_run("a", status="FAILED")], {"a": "CLOSE"}, ["a"], 1)["B1"]
    assert result["accuracy"]["value"] is None
    assert result["per_class"]["CLOSE"]["recall"] is None
    assert result["false_close_rate"]["denominator"] == 0
    assert result["repeat_consistency"]["complete_consistent_case_rate"] is None


def test_repeat_consistency_needs_all_repetitions_successful():
    runs = [make_run("a", "CLOSE", run_id="a1"), make_run("a", "CLOSE", run_id="a2"),
            make_run("b", "MONITOR", run_id="b1"), make_run("b", status="FAILED", run_id="b2")]
    result = summarize(runs, {"a": "CLOSE", "b": "MONITOR"}, ["a", "b"], 2)["B1"]
    rate = result["repeat_consistency"]["complete_consistent_case_rate"]
    assert rate == {"numerator": 1, "denominator": 2, "value": .5}
    assert result["repeat_consistency"]["cases"][1]["consistent"] is None


def test_unknown_live_cost_and_partial_usage_are_not_reported_as_zero():
    run = make_run("a", status="FAILED")
    run.provider = "openai"
    run.usage = Usage(calls=1)
    summary = summarize([run], {"a": "CLOSE"}, ["a"], 1)["B1"]
    assert summary["usage"]["estimated_cost_usd"] is None
    assert summary["usage"]["token_accounting_complete"] is False
    assert summary["usage"]["cost_complete"] is False
    run.usage = Usage(calls=1, input_tokens=100, output_tokens=10, cost_usd=Decimal("0.002"))
    run.audit = [AuditEvent(timestamp=datetime.now(timezone.utc), step="llm_response", details={})]
    summary = summarize([run], {"a": "CLOSE"}, ["a"], 1)["B1"]
    assert summary["usage"]["estimated_cost_usd"] == "0.002"
    assert summary["usage"]["token_accounting_complete"] is True


def test_manual_semantic_scores_are_separate_from_mechanical_citations(tmp_path):
    run = make_run("a", "CLOSE", run_id="a")
    annotations = [{"run_id": "a", "claims": [
        {"supported": True, "evidence_correct": True, "policy_relevant": None},
        {"supported": False, "evidence_correct": True, "policy_supports_claim": False},
    ]}]
    result = summarize([run], {"a": "CLOSE"}, ["a"], 1, annotations)["B1"]
    assert result["semantic"]["unsupported_claim_rate"]["value"] == .5
    assert result["semantic"]["evidence_correct_rate"]["value"] == 1
    assert result["semantic"]["policy_relevant_rate"]["value"] is None
    assert result["semantic"]["policy_supports_claim_rate"]["value"] == 0
    path = tmp_path / "annotations.json"
    path.write_text(json.dumps([{ "run_id": "a", "claims": [{"supported": "yes"}]}]), encoding="utf-8")
    with pytest.raises(ValueError, match="boolean"):
        read_annotations(path)
    with pytest.raises(ValueError, match="outside this experiment"):
        summarize([run], {"a": "CLOSE"}, ["a"], 1, [{"run_id": "unknown", "claims": []}])


def test_manifest_enforces_dev_test_separation_and_existing_labels(tmp_path):
    path = tmp_path / "manifest.json"
    manifest = {"splits": {"dev": ["a"], "test": ["b"]}, "references": {"b": {"recommendation": "FURTHER_REVIEW"}}}
    path.write_text(json.dumps(manifest), encoding="utf-8")
    _, ids, references = read_manifest(path, "test")
    assert ids == ["b"]
    assert references == {"b": "FURTHER_REVIEW"}
    manifest["splits"]["dev"] = ["b"]
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="disjoint"):
        read_manifest(path, "test")


def test_live_experiment_fails_before_start_without_credentials(tmp_path):
    settings = Settings(data_dir=tmp_path, api_key="", model="")
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        run_experiment(settings, "openai", "test", 2)


def test_cli_isolates_experiment_store_from_dashboard_database(tmp_path, monkeypatch):
    from finguardsim import experiments
    captured = []
    monkeypatch.delenv("EXPERIMENT_DATABASE_URL", raising=False)
    monkeypatch.setattr(Settings, "from_env", lambda: Settings(database_url="sqlite:///dashboard.db"))
    def fake_experiment(settings, *_args):
        captured.append(settings.database_url)
        return {"protocol": {"provider": "demo", "comparison_integrity_passed": True}, "runs": [], "summary": {}}
    monkeypatch.setattr(experiments, "run_experiment", fake_experiment)
    monkeypatch.setattr("sys.argv", ["experiments", "--output", str(tmp_path / "report.json")])
    experiments.main()
    assert captured[0] != "sqlite:///dashboard.db"
    assert captured[0].endswith("/artifacts/experiments.db")
