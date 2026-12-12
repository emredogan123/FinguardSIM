"""Explicit adapters for frozen fixtures and original AMLSim alert CSV exports.

Native benchmark labels (is_sar/alert_type) are never added to the case package.
The adapter does not infer occupation, income or ownership from those labels.
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def load_amlsim(directory: Path, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Import documented AMLSim alert exports; require explicit time/currency maps.

    Currency is metadata, not silently assumed USD. Integer simulation steps must
    have an explicitly declared base date and step duration in the manifest.
    """
    csv_path = directory / manifest.get("file", "alert_transactions.csv")
    raw = csv_path.read_bytes()
    expected = manifest.get("sha256")
    if expected and hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("AMLSim source checksum mismatch")
    groups: dict[str, list[dict[str, str]]] = {}
    for row in csv.DictReader(raw.decode("utf-8-sig").splitlines()):
        if not row.get("alert_id") or row["alert_id"] == "-1":
            continue
        groups.setdefault(row["alert_id"], []).append(row)
    cases = []
    for alert_id, rows in sorted(groups.items()):
        transactions = []
        for row in rows:
            stamp = row["tran_timestamp"]
            if stamp.replace(".", "", 1).isdigit():
                base = datetime.fromisoformat(manifest["step_base_date"].replace("Z", "+00:00"))
                timestamp = base + timedelta(seconds=float(stamp) * manifest["step_seconds"])
            else:
                timestamp = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                if timestamp.tzinfo is None:
                    if not manifest.get("naive_timestamp_timezone") == "UTC":
                        raise ValueError("AMLSim timezone is unknown; supply explicit mapping")
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
            currency = row.get("currency") or row.get("tran_crncy") or manifest.get("currency")
            if not currency:
                raise ValueError("AMLSim export has no currency; explicit manifest mapping required")
            transactions.append({
                "transaction_id": f"AMLSIM-TX-{row['tran_id']}",
                "timestamp": timestamp.isoformat(), "from_account": str(row["orig_acct"]),
                "to_account": str(row["bene_acct"]), "amount": row["base_amt"],
                "currency": currency, "description": row.get("tx_type", ""),
            })
        timestamps = sorted(t["timestamp"] for t in transactions)
        accounts = sorted({t[key] for t in transactions for key in ("from_account", "to_account")})
        # Alert CSV does not designate a customer-under-review. A deterministic
        # first origin is explicit adapter context, never a benchmark fact.
        subject = transactions[0]["from_account"]
        reviewed = manifest.get("reviewed_at", timestamps[-1])
        cases.append({
            "case_id": f"AMLSIM-{alert_id}", "alert_id": f"AMLSIM-ALERT-{alert_id}",
            "dataset_id": "IBM-AMLSim", "data_version": manifest["version"],
            "subject_account_id": subject,
            "accounts": [{"account_id": a, "label": f"Hesap {a}", "profile": None} for a in accounts],
            "transactions": transactions, "reviewed_at": reviewed,
            "window_start": timestamps[0], "window_end": timestamps[-1],
            "missing_fields": ["profile.occupation", "profile.monthly_income", "profile.income_currency"],
            "simulated_context": manifest.get("simulated_context", []) + [
                "İncelenen özne hesabı adaptör tarafından ilk gönderici olarak seçildi; özgün AMLSim alanı değildir."
            ],
            "source": {"url": manifest["source_url"], "file": csv_path.name,
                       "sha256": hashlib.sha256(raw).hexdigest(),
                       "license": manifest["license"], "adapter": "amlsim-alert-csv-1.0",
                       "withheld_fields": ["is_sar", "alert_type"],
                       "review_time_note": manifest.get("review_time_note", "Original transaction timestamps retained")},
        })
    return cases


def load_cases(data_dir: Path) -> list[dict[str, Any]]:
    cases_path = data_dir / "cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8-sig")) if cases_path.exists() else []
    native = data_dir / "raw" / "amlsim" / "manifest.json"
    if native.exists():
        manifest = json.loads(native.read_text(encoding="utf-8-sig"))
        loader = load_amlsim_sample if manifest.get("format") == "legacy-sample" else load_amlsim
        cases.extend(loader(native.parent, manifest))
    published = data_dir / "raw" / "amlsim-20k"
    if (published / "manifest.json").exists():
        from .amlsim import load_20k
        cases.extend(load_20k(published))
    return cases


def load_amlsim_sample(directory: Path, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Small original IBM sample, kept distinct from current AMLSim CSV schema.

    The old sample has no currency or KYC. Its simulation-day mapping and one
    nominal amount unit are explicit adapter context rather than source facts.
    """
    for name, expected in manifest.get("sha256", {}).items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"AMLSim source checksum mismatch: {name}")
    with (directory / "tx.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    with (directory / "alerts.csv").open(encoding="utf-8-sig", newline="") as stream:
        alerts = list(csv.DictReader(stream))
    base = datetime.fromisoformat(manifest["step_base_date"].replace("Z", "+00:00"))
    cases = []
    for alert in alerts:
        original_date = datetime.strptime(alert["EVENT_DATE"], "%Y%m%d").replace(tzinfo=timezone.utc)
        end = original_date + timedelta(days=1) - timedelta(microseconds=1)
        subject = alert["ACCOUNT_ID"]
        transactions = []
        for row in rows:
            if row["tx_count"] != "1" or row["start"] != row["end"]:
                raise ValueError("Legacy aggregated transaction is not an individual transfer")
            timestamp = base + timedelta(days=int(row["start"]))
            if timestamp > end:
                continue
            transactions.append({
                "transaction_id": f"AMLSIM-TX-{row['TXN_ID']}", "timestamp": timestamp.isoformat(),
                "from_account": row["ACCOUNT_ID"], "to_account": row["COUNTER_PARTY_ACCOUNT_NUM"],
                "amount": row["TXN_AMOUNT_ORIG"], "currency": manifest["currency"],
                "description": row["TXN_SOURCE_TYPE_CODE"],
            })
        # Supplied sample is a small observed network, not all bank history.
        # Retain all observed sample edges available by original alert date.
        account_ids = sorted({t[k] for t in transactions for k in ("from_account", "to_account")} | {subject})
        cases.append({
            "case_id": f"AMLSIM-{alert['ALERT_KEY']}", "alert_id": f"AMLSIM-ALERT-{alert['ALERT_KEY']}",
            "dataset_id": "IBM-AMLSim-legacy-sample", "data_version": manifest["version"],
            "subject_account_id": subject,
            "accounts": [{"account_id": a, "label": f"Hesap {a}", "profile": None} for a in account_ids],
            "transactions": transactions, "reviewed_at": manifest["reviewed_at"],
            "window_start": base.isoformat(), "window_end": end.isoformat(),
            "missing_fields": ["profile.occupation", "profile.monthly_income", "profile.income_currency",
                               "transaction.currency", "coverage.external_transactions"],
            "simulated_context": [
                "Özgün CSV para birimi içermez. XXX tek tanımsız nominal birim olarak adaptörce atanmıştır; gerçek para birimi veya dönüşüm değildir.",
                "Simülasyon start günü 2017-01-01 UTC + gün olarak takvime eşlendi; tarih eşlemesi adaptör bağlamıdır.",
                "2017 alarmı 2026-11-03 tarihinde geriye dönük incelenir; alarm tarihinden sonraki işlemler dahil değildir."
            ],
            "source": {"type": "original_benchmark_sample", "url": manifest["source_url"],
                       "license": manifest["license"], "version": manifest["version"],
                       "sha256": manifest["sha256"], "original_alert_date": alert["EVENT_DATE"],
                       "adapter": "amlsim-legacy-sample-1.0", "scope": "Original small sample only; external coverage unknown",
                       "withheld_fields": ["ALERT_TEXT", "CHECK_NAME", "Escalated_To_Case_Investigation", "suspicious", "isFraud", "modelID"],
                       "nominal_currency": manifest["currency"]},
        })
    return cases
