"""Mechanical integration run for the complete pilot; no accuracy labels or live LLM."""
from collections import Counter
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from finguardsim.amlsim import load_20k
from finguardsim.config import Settings
from finguardsim.models import Case
from finguardsim.orchestrator import Orchestrator
from finguardsim.retrieval import load_policies
from finguardsim.store import Store


def main():
    cases = [Case.model_validate(c) for c in load_20k(ROOT / "data" / "raw" / "amlsim-20k")]
    store = Store("sqlite:///./tmp/amlsim-mechanical.db")
    settings = Settings()
    orchestrator = Orchestrator(store, settings, load_policies(settings.data_dir / "policies.json"))
    from finguardsim.models import RunRequest
    results = []
    try:
        for case in cases:
            store.add_case(case)
        for i, case in enumerate(cases):
            for variant in ("B0", "B3"):
                run = orchestrator.execute(orchestrator.create(case, RunRequest(variant=variant, provider="demo")).run_id)
                results.append({"case_id": case.case_id, "variant": variant, "run_id": run.run_id,
                                "status": run.status, "error": run.error,
                                "recommendation": run.decision.recommendation if run.decision else None,
                                "duration_ms": run.duration_ms, "llm_calls": run.usage.calls})
            if (i + 1) % 20 == 0:
                print(f"Validated {i+1}/{len(cases)} cases", flush=True)
    finally:
        store.engine.dispose()
    report = {"dataset_id": "IBM-AMLSim-20K", "mode": "mechanical integration; controlled demo, no live LLM",
              "source_counts": {"accounts": 20000, "transactions": 120558}, "pilot_cases": len(cases),
              "attempted": len(results), "status_counts": dict(Counter(r["status"] for r in results)),
              "four_outcome_accuracy": None, "reference_status": "awaiting independent expert annotation",
              "limitation": "Successful execution and valid references do not establish decision correctness.",
              "runs": results}
    (ROOT / "artifacts" / "amlsim-validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "runs"}, ensure_ascii=False))
    if any(r["status"] != "SUCCEEDED" for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
