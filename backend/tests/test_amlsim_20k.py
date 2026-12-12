import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import shutil

import pytest
from fastapi.testclient import TestClient

from finguardsim.amlsim import load_20k, DATASET_ID
from finguardsim.app import create_app
from finguardsim.config import ROOT, Settings
from finguardsim.experiments import read_manifest
from finguardsim.models import Case

RAW = ROOT / "data" / "raw" / "amlsim-20k"


@pytest.fixture(scope="module")
def cases():
    return [Case.model_validate(c) for c in load_20k(RAW)]


def test_source_integrity_and_pilot_bounds(cases):
    manifest = json.loads((RAW / "manifest.json").read_text())
    assert manifest["source_counts"] == {"accounts": 20000, "transactions": 120558}
    assert len(cases) == 100 and len({c.subject_account_id for c in cases}) == 100
    assert {c.dataset_id for c in cases} == {DATASET_ID}
    assert {c.source["scope"]["end_step"] for c in cases} == {29, 59, 89, 119, 149}
    assert all(len(c.accounts) <= 24 and len(c.transactions) <= 100 for c in cases)
    assert all(c.source["alarm_origin"] == "FinGuardSim deterministic rule" for c in cases)
    assert load_20k(RAW) == load_20k(RAW)


def test_all_subject_transactions_and_original_amounts_are_preserved(cases):
    with (RAW / "transactions.csv").open(newline="") as stream:
        original = list(csv.DictReader(stream))
    by_subject = {}
    for i, row in enumerate(original, 1):
        for subject in {row["sourceNodeId"], row["targetNodeId"]}:
            by_subject.setdefault(subject, []).append((i, row))
    for case in cases:
        scope = case.source["scope"]
        expected = {f"A20-TX-{i:06d}" for i, row in by_subject[case.subject_account_id]
                    if scope["start_step"] <= int(row["time"]) <= scope["end_step"]}
        actual = {t.transaction_id for t in case.transactions
                  if case.subject_account_id in (t.from_account, t.to_account)}
        assert actual == expected == set(case.trigger_transactions)
        for tx in case.transactions:
            row = original[int(tx.transaction_id.removeprefix("A20-TX-")) - 1]
            assert tx.amount == Decimal(row["value"])
            assert (tx.from_account, tx.to_account) == (row["sourceNodeId"], row["targetNodeId"])
            assert scope["start_step"] <= int(row["time"]) <= scope["end_step"]
            assert tx.timestamp <= case.window_end <= case.reviewed_at


def test_no_ground_truth_or_invented_kyc_enters_model_cases(cases):
    for c in cases:
        serialized = c.model_dump_json()
        assert '"isFraud":' not in serialized and '"fraudStep":' not in serialized
        assert '"is_sar":' not in serialized and '"alert_type":' not in serialized
        assert c.customer_id is None
        assert all(a.profile is None and a.bank is None and a.visibility == "unknown" for a in c.accounts)
        assert {t.currency for t in c.transactions} == {"XXX"}
        assert "transaction.currency" in c.missing_fields and "coverage.network_boundary" in c.missing_fields


def test_changing_ground_truth_does_not_change_selection_or_transactions(tmp_path, cases):
    shutil.copytree(RAW, tmp_path / "raw")
    target = tmp_path / "raw"
    with (target / "nodes.csv").open(newline="") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    for row in rows:
        row["isFraud"], row["fraudStep"] = "1", "0"
    with (target / "nodes.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)
    manifest = json.loads((target / "manifest.json").read_text())
    manifest["sha256"]["nodes.csv"] = hashlib.sha256((target / "nodes.csv").read_bytes()).hexdigest()
    (target / "manifest.json").write_text(json.dumps(manifest))
    changed = [Case.model_validate(c) for c in load_20k(target)]
    assert [(c.case_id, c.subject_account_id, c.transactions) for c in changed] == [(c.case_id, c.subject_account_id, c.transactions) for c in cases]


def test_corrupted_source_is_rejected(tmp_path):
    shutil.copytree(RAW, tmp_path / "raw")
    with (tmp_path / "raw" / "transactions.csv").open("ab") as stream:
        stream.write(b"\nchanged")
    with pytest.raises(ValueError, match="checksum mismatch"):
        load_20k(tmp_path / "raw")


def test_unannotated_amlsim_cannot_report_four_outcome_accuracy():
    with pytest.raises(ValueError, match="reference|Reference"):
        read_manifest(ROOT / "data" / "amlsim_evaluation_manifest.json", "test")


def test_api_defaults_to_amlsim_and_keeps_fixtures_available(tmp_path):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'primary.db'}")
    with TestClient(create_app(settings)) as client:
        data = client.get("/api/datasets").json()
        assert data["primary_dataset"] == DATASET_ID
        primary = next(d for d in data["datasets"] if d["primary"])
        assert primary["case_count"] == 100 and primary["source_counts"]["transactions"] == 120558
        assert any(d["id"] == "FinGuardSim-controlled" for d in data["datasets"])
        case = client.get("/api/cases/A20-001").json()
        assert case["source"]["alarm_origin"] == "FinGuardSim deterministic rule"
        result = client.post("/api/cases/A20-001/runs", json={"variant": "B3", "provider": "demo"})
        assert result.status_code == 202
        run = client.get("/api/runs/" + result.json()["run_id"]).json()
        assert run["status"] == "SUCCEEDED", run["error"]
        assert client.get("/api/config").json()["primary_dataset"] == DATASET_ID
