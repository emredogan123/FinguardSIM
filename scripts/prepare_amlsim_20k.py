"""Install the pinned public IBM archive. Safe extraction of three explicit files only."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
REVISION = "7338a4bcb1af9bcfea2201ad7daccfe2a4d569ca"
ARCHIVE_SHA256 = "f187bc5784223cdee137ac603164f7183fd58f114090f39e2a12543b6bf48319"
URL = f"https://raw.githubusercontent.com/IBM/AMLSim/{REVISION}/sample/20K_fanin200cycle200.tgz"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, help="Already downloaded archive; otherwise fetch fixed IBM URL")
    args = parser.parse_args()
    target = ROOT / "data" / "raw" / "amlsim-20k"
    target.mkdir(parents=True, exist_ok=True)
    archive = target / "source.tgz"
    raw = args.archive.read_bytes() if args.archive else urllib.request.urlopen(URL, timeout=60).read()
    if hashlib.sha256(raw).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("IBM AMLSim archive checksum mismatch")
    archive.write_bytes(raw)
    with tarfile.open(archive) as source:
        for name in ("nodes.csv", "transactions.csv", "metadata.txt"):
            member = source.getmember("20K_fanin200cycle200/" + name)
            if not member.isfile() or member.size > 10_000_000:
                raise ValueError("Unexpected archive member")
            with source.extractfile(member) as stream:
                (target / name).write_bytes(stream.read())
    shutil.copyfile(ROOT / "data" / "raw" / "amlsim" / "LICENSE", target / "LICENSE")
    manifest = {"format": "amlsim-20k-published", "version": REVISION,
                "repository_url": f"https://github.com/IBM/AMLSim/tree/{REVISION}",
                "archive_url": URL, "license": "Apache-2.0", "retrieved_on": "2026-12-12",
                "source_counts": {"accounts": 20000, "transactions": 120558},
                "reviewed_at": "2026-12-12T12:00:00Z", "step_base_date": "2017-01-01T00:00:00Z",
                "step_seconds": 86400, "time_mapping": "Explicit display convention, not verified original calendar time",
                "sha256": {name: hashlib.sha256((target / name).read_bytes()).hexdigest()
                           for name in ("source.tgz", "nodes.csv", "transactions.csv", "metadata.txt", "LICENSE")},
                "case_builder": {"selection_seed": "finguardsim-pilot-1", "window_ends": [29, 59, 89, 119, 149],
                                 "window_steps": 30, "cases_per_window": 20, "minimum_counterparties": 5,
                                 "max_direct_counterparties": 18, "max_subject_transactions": 70,
                                 "max_accounts": 24, "max_transactions": 100}}
    (target / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sys.path.insert(0, str(ROOT / "backend"))
    from finguardsim.amlsim import load_20k
    from finguardsim.models import Case
    cases = [Case.model_validate(c) for c in load_20k(target)]
    if len(cases) != 100:
        raise ValueError("Pilot must contain 100 distinct subjects")
    # Separate proposal for expert annotation. No fraud label -> four-outcome conversion.
    plan = {"dataset_id": "IBM-AMLSim-20K", "status": "awaiting_independent_annotation",
            "splits": {"dev": [c.case_id for i, c in enumerate(cases) if i % 2 == 0],
                       "test": [c.case_id for i, c in enumerate(cases) if i % 2 == 1]},
            "references": {}, "selection": manifest["case_builder"],
            "limitations": ["No four-outcome reference decisions yet. Decision accuracy is unmeasured.",
                            "Each account appears as subject once; connected accounts may still overlap across splits."]}
    plan_path = ROOT / "data" / "amlsim_evaluation_manifest.json"
    if not plan_path.exists():
        plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"accounts": 20000, "transactions": 120558, "pilot_cases": len(cases),
                      "max_case_transactions": max(len(c.transactions) for c in cases),
                      "max_case_accounts": max(len(c.accounts) for c in cases)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
