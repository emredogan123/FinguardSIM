"""Integration checks against the original, pinned IBM sample on disk."""
import csv
import json
import shutil
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from finguardsim.adapters import load_amlsim_sample, load_cases
from finguardsim.analysis import analyze_graph, analyze_kyc, analyze_transactions, rule_decision
from finguardsim.models import Case

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
NATIVE_DIR = DATA_DIR / "raw" / "amlsim"


@pytest.fixture
def manifest():
    return json.loads((NATIVE_DIR / "manifest.json").read_text(encoding="utf-8-sig"))


@pytest.fixture
def native_cases(manifest):
    return [Case.model_validate(item) for item in load_amlsim_sample(NATIVE_DIR, manifest)]


def test_pinned_original_sample_has_two_alerts_and_valid_case_counts(manifest, native_cases):
    assert manifest["version"] == "7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca"
    assert {c.case_id: len(c.transactions) for c in native_cases} == {"AMLSIM-0": 45, "AMLSIM-1": 26}
    assert {c.case_id: c.subject_account_id for c in native_cases} == {"AMLSIM-0": "25", "AMLSIM-1": "24"}
    all_cases = [Case.model_validate(item) for item in load_cases(DATA_DIR)]
    assert len(all_cases) == 110
    assert len({c.case_id for c in all_cases}) == 110


def test_every_original_amount_edge_and_source_type_is_preserved(native_cases):
    with (NATIVE_DIR / "tx.csv").open(encoding="utf-8-sig", newline="") as stream:
        originals = {f"AMLSIM-TX-{row['TXN_ID']}": row for row in csv.DictReader(stream)}
    for case in native_cases:
        for tx in case.transactions:
            row = originals[tx.transaction_id]
            assert tx.from_account == row["ACCOUNT_ID"]
            assert tx.to_account == row["COUNTER_PARTY_ACCOUNT_NUM"]
            assert tx.amount == Decimal(row["TXN_AMOUNT_ORIG"])
            assert tx.description == row["TXN_SOURCE_TYPE_CODE"]
        graph = analyze_graph(case)
        assert graph.source_refs == sorted(t.transaction_id for t in case.transactions)
        assert set(graph.source_refs) <= set(originals)
        flow = analyze_transactions(case)
        assert set(flow.source_refs) == {
            t.transaction_id for t in case.transactions
            if case.subject_account_id in (t.from_account, t.to_account)
        }


def test_native_ground_truth_is_withheld_from_serialized_case(native_cases):
    # Metadata lists omitted column NAMES for transparency, never their values.
    blocked = {"ALERT_TEXT", "CHECK_NAME", "Escalated_To_Case_Investigation", "suspicious", "isFraud", "modelID"}
    for case in native_cases:
        serialized = case.model_dump_json()
        for key in blocked:
            assert f'"{key}":' not in serialized
        assert '"cycle"' not in serialized
        assert '"YES"' not in serialized
        assert set(case.source["withheld_fields"]) == blocked
        assert all(account.profile is None for account in case.accounts)


def test_original_alert_date_limits_transactions_even_for_retrospective_review(native_cases):
    base = datetime(2017, 1, 1, tzinfo=timezone.utc)
    for case in native_cases:
        cutoff = datetime.strptime(case.source["original_alert_date"], "%Y%m%d").replace(tzinfo=timezone.utc)
        assert case.window_end == cutoff + timedelta(days=1) - timedelta(microseconds=1)
        assert case.reviewed_at.year == 2026
        assert all(tx.timestamp <= case.window_end for tx in case.transactions)
        with (NATIVE_DIR / "tx.csv").open(encoding="utf-8-sig", newline="") as stream:
            expected_ids = {
                f"AMLSIM-TX-{row['TXN_ID']}" for row in csv.DictReader(stream)
                if base + timedelta(days=int(row["start"])) <= case.window_end
            }
        assert {tx.transaction_id for tx in case.transactions} == expected_ids
    earlier = next(c for c in native_cases if c.case_id == "AMLSIM-1")
    assert "AMLSIM-TX-79" not in {tx.transaction_id for tx in earlier.transactions}


def test_unknown_currency_profile_and_external_coverage_remain_explicit(native_cases):
    required_missing = {"profile.occupation", "profile.monthly_income", "profile.income_currency",
                        "transaction.currency", "coverage.external_transactions"}
    for case in native_cases:
        assert required_missing <= set(case.missing_fields)
        assert {tx.currency for tx in case.transactions} == {"XXX"}
        assert any("XXX" in text and "gerçek para birimi" in text for text in case.simulated_context)
        kyc = analyze_kyc(case)
        assert kyc.finding["monthly_income"] is None
        assert kyc.finding["income_ratio"] is None
        assert kyc.status == "MISSING"
        decision = rule_decision(case, [analyze_transactions(case), kyc, analyze_graph(case)], [])
        assert required_missing <= set(decision.missing_information)
        assert decision.recommendation == "FURTHER_REVIEW"


def test_original_source_checksum_corruption_is_rejected(tmp_path, manifest):
    copied = tmp_path / "amlsim"
    shutil.copytree(NATIVE_DIR, copied)
    with (copied / "tx.csv").open("ab") as stream:
        stream.write(b"\ncorrupted-source-row")
    with pytest.raises(ValueError, match="checksum mismatch: tx.csv"):
        load_amlsim_sample(copied, manifest)


@pytest.mark.parametrize("field,value", [("tx_count", "2"), ("end", "999")])
def test_legacy_aggregates_are_not_misrepresented_as_individual_transfers(tmp_path, manifest, field, value):
    copied = tmp_path / "amlsim"
    shutil.copytree(NATIVE_DIR, copied)
    csv_path = copied / "tx.csv"
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    rows[0][field] = value
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    # Deliberately disable the checksum ONLY for this malformed-input unit case.
    altered = deepcopy(manifest)
    altered["sha256"] = {}
    with pytest.raises(ValueError, match="not an individual transfer"):
        load_amlsim_sample(copied, altered)
