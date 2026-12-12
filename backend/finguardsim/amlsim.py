"""Bounded cases from IBM's frozen 20K sample; ground-truth node labels are not read."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
import csv
import hashlib
import json
from pathlib import Path

DATASET_ID = "IBM-AMLSim-20K"
ADAPTER_VERSION = "amlsim-20k-1.0"


def digest_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_20k(directory: Path) -> list[dict]:
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["sha256"].items():
        if Path(name).name != name or digest_file(directory / name) != expected:
            raise ValueError("AMLSim 20K source checksum mismatch: " + name)
    # Read only account identifiers, never fraud membership or fraudStep.
    with (directory / "nodes.csv").open(encoding="utf-8", newline="") as stream:
        node_ids = {row["nodeid"] for row in csv.DictReader(stream)}
    with (directory / "transactions.csv").open(encoding="utf-8", newline="") as stream:
        rows = []
        for index, row in enumerate(csv.DictReader(stream), 1):
            if row["sourceNodeId"] not in node_ids or row["targetNodeId"] not in node_ids:
                raise ValueError("AMLSim 20K transaction refers to unknown account")
            if Decimal(row["value"]) <= 0:
                raise ValueError("AMLSim 20K amount must be positive")
            rows.append({"id": f"A20-TX-{index:06d}", "from": row["sourceNodeId"],
                         "to": row["targetNodeId"], "amount": row["value"], "step": int(row["time"])})
    if len(node_ids) != manifest["source_counts"]["accounts"] or len(rows) != manifest["source_counts"]["transactions"]:
        raise ValueError("AMLSim 20K source counts mismatch")
    cfg = manifest["case_builder"]
    base = datetime.fromisoformat(manifest["step_base_date"].replace("Z", "+00:00"))
    step_seconds = manifest["step_seconds"]
    cases, used = [], set()
    for end in cfg["window_ends"]:
        start = max(0, end - cfg["window_steps"] + 1)
        window = [r for r in rows if start <= r["step"] <= end]
        incoming, outgoing, incident = defaultdict(set), defaultdict(set), defaultdict(list)
        for r in window:
            if r["from"] != r["to"]:
                incoming[r["to"]].add(r["from"])
                outgoing[r["from"]].add(r["to"])
            incident[r["from"]].append(r)
            if r["to"] != r["from"]:
                incident[r["to"]].append(r)
        eligible = [n for n in incident if n not in used
                    and max(len(incoming[n]), len(outgoing[n])) >= cfg["minimum_counterparties"]
                    and len(incoming[n] | outgoing[n]) <= cfg["max_direct_counterparties"]
                    and len(incident[n]) <= cfg["max_subject_transactions"]]
        # Labels, balances, amounts and typology are not used for sampling.
        eligible.sort(key=lambda n: hashlib.sha256(f"{cfg['selection_seed']}:{end}:{n}".encode()).hexdigest())
        for subject in eligible[:cfg["cases_per_window"]]:
            used.add(subject)
            direct = incoming[subject] | outgoing[subject] | {subject}
            extra = Counter()
            for r in window:
                if r["from"] in direct and r["to"] not in direct:
                    extra[r["to"]] += 1
                if r["to"] in direct and r["from"] not in direct:
                    extra[r["from"]] += 1
            ranked = sorted(extra, key=lambda n: (-extra[n], int(n)))
            visible = direct | set(ranked[:max(0, cfg["max_accounts"] - len(direct))])
            subject_ids = {r["id"] for r in incident[subject]}
            induced = [r for r in window if r["from"] in visible and r["to"] in visible and r["id"] not in subject_ids]
            induced.sort(key=lambda r: (-r["step"], r["id"]))
            selected = incident[subject] + induced[:cfg["max_transactions"] - len(incident[subject])]
            selected.sort(key=lambda r: (r["step"], r["id"]))
            # Do not display isolated accounts left after the edge cap.
            accounts = {n for r in selected for n in (r["from"], r["to"])} | {subject}
            case_id = f"A20-{len(cases)+1:03d}"
            window_end = base + timedelta(seconds=(end + 1) * step_seconds, microseconds=-1)
            cases.append({
                "case_id": case_id, "alert_id": f"FGS-A20-{len(cases)+1:03d}",
                "dataset_id": DATASET_ID, "data_version": manifest["version"] + ":" + ADAPTER_VERSION,
                "subject_account_id": subject, "customer_id": None,
                "accounts": [{"account_id": n, "label": f"Hesap {n}", "profile": None,
                              "visibility": "unknown", "bank": None} for n in sorted(accounts, key=int)],
                "transactions": [{"transaction_id": r["id"],
                                  "timestamp": (base + timedelta(seconds=r["step"] * step_seconds)).isoformat(),
                                  "from_account": r["from"], "to_account": r["to"],
                                  "amount": r["amount"], "currency": "XXX", "description": ""} for r in selected],
                "reviewed_at": manifest["reviewed_at"], "alert_created_at": window_end.isoformat(),
                "window_start": (base + timedelta(seconds=start * step_seconds)).isoformat(),
                "window_end": window_end.isoformat(),
                "rule_id": "FGS-COUNTERPARTY-5", "rule_name": "Çoklu karşı taraf",
                "trigger_description": f"FinGuardSim kuralı: {cfg['window_steps']} simülasyon adımında en az {cfg['minimum_counterparties']} farklı gönderici veya alıcı. Gözlenen: {len(incoming[subject])} gönderici, {len(outgoing[subject])} alıcı. IBM tarafından sağlanmış alarm veya suç etiketi değildir.",
                "trigger_transactions": sorted(subject_ids),
                "missing_fields": ["profile.occupation", "profile.monthly_income", "profile.income_currency",
                                   "transaction.currency", "coverage.external_transactions", "coverage.network_boundary"],
                "simulated_context": [
                    "İşlemler IBM AMLSim tarafından üretilmiş sentetik veridir. Alarm FinGuardSim tarafından gözlenen işlemlerden oluşturuldu.",
                    "Kaynakta para birimi yoktur; XXX belirsiz nominal birimdir. Zaman adımının takvime eşlemesi adaptör varsayımıdır.",
                    "Müşteri kimliği, gelir, meslek ve banka sahipliği kaynakta doğrulanmadığı için atanmadı.",
                    "Penceredeki tüm özne işlemleri korundu. Çevre ağı açık hesap/işlem sınırlarıyla kısmi gösterilir; banka görünürlüğü bilinmiyor."],
                "source": {"type": "published_synthetic_dataset", "url": manifest["repository_url"],
                           "version": manifest["version"], "license": manifest["license"],
                           "sha256": {k: manifest["sha256"][k] for k in ("nodes.csv", "transactions.csv")},
                           "adapter": ADAPTER_VERSION, "alarm_origin": "FinGuardSim deterministic rule",
                           "withheld_fields": ["isFraud", "fraudStep"],
                           "row_reference": "A20-TX-N identifies the 1-based data row in transactions.csv",
                           "scope": {"start_step": start, "end_step": end,
                                     "window_transactions": len(window), "subject_transactions": len(subject_ids),
                                     "two_hop_candidate_accounts": len(direct) + len(extra),
                                     "included_accounts": len(accounts), "included_transactions": len(selected),
                                     "omitted_induced_transactions": max(0, len(induced) - (len(selected) - len(subject_ids))),
                                     "max_accounts": cfg["max_accounts"], "max_transactions": cfg["max_transactions"]}}})
    return cases
