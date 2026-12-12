"""Run with PYTHONPATH=backend; writes versioned JSON schemas, no external service."""
import json
from pathlib import Path

from finguardsim.models import Case, DecisionProposal, Evidence, Run

target = Path(__file__).resolve().parents[1] / "docs" / "schemas"
target.mkdir(parents=True, exist_ok=True)
for model in (Case, Evidence, Run, DecisionProposal):
    (target / f"{model.__name__}.schema.json").write_text(
        json.dumps(model.model_json_schema(), ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Exported 4 schemas to {target}")
