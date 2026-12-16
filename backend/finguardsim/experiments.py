"""Locked-case comparison runner. Reference labels never enter the orchestration path."""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import statistics
from typing import Any

from .config import ROOT, Settings
from .models import Case, Run, RunRequest, validate_references
from .orchestrator import Orchestrator
from .corpus_search import load_collection, redact_local_texts, retrieval_info
from .store import Store

LABELS = ("CLOSE", "MONITOR", "FURTHER_REVIEW", "SEND_TO_COMPLIANCE")
VARIANTS = [("B0", None), ("B1", None), ("B2", None), ("B3", None),
            ("B3", "no_critic"), ("B3", "no_graph"), ("B3", "no_rag")]
PROTOCOL_VERSION = "locked-comparison-2.0"


def sha256_json(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def variant_key(run: Run) -> str:
    return run.variant + (f"/{run.ablation}" if run.ablation else "")


def _rate(numerator: int, denominator: int) -> dict[str, Any]:
    return {"numerator": numerator, "denominator": denominator,
            "value": numerator / denominator if denominator else None}


def _distribution(values: list[float]) -> dict[str, Any]:
    return {"count": len(values), "sum": sum(values),
            "mean": statistics.mean(values) if values else None,
            "median": statistics.median(values) if values else None,
            "min": min(values) if values else None,
            "max": max(values) if values else None}


def read_manifest(path: Path, split: str) -> tuple[dict, list[str], dict[str, str]]:
    manifest = json.loads(path.read_text(encoding="utf-8-sig"))
    case_ids = manifest["splits"][split]
    if not case_ids or len(set(case_ids)) != len(case_ids):
        raise ValueError("Locked case list must be nonempty and contain no duplicates")
    dev, test = set(manifest["splits"].get("dev", [])), set(manifest["splits"].get("test", []))
    if dev & test:
        raise ValueError("Development and test case lists must be disjoint")
    references = {}
    for case_id in case_ids:
        if case_id not in manifest.get("references", {}):
            raise ValueError(f"Missing independent reference decision for {case_id}; annotate before measuring accuracy")
        entry = manifest["references"][case_id]
        label = entry["recommendation"] if isinstance(entry, dict) else entry
        if label not in LABELS:
            raise ValueError(f"Invalid reference label for {case_id}")
        references[case_id] = label
    return manifest, case_ids, references


def read_annotations(path: Path | None) -> list[dict]:
    if path is None:
        return []
    annotations = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(annotations, list):
        raise ValueError("Annotations must be a list of {run_id, claims: [...]} records")
    if len({a["run_id"] for a in annotations}) != len(annotations):
        raise ValueError("Duplicate annotation run ID")
    for record in annotations:
        if not isinstance(record.get("claims"), list):
            raise ValueError("Annotation claims must be an array")
        for claim in record["claims"]:
            for field in ("supported", "evidence_correct", "policy_relevant", "policy_supports_claim"):
                if field in claim and claim[field] is not None and not isinstance(claim[field], bool):
                    raise ValueError(f"Annotation {field} must be boolean or null")
    return annotations


def _semantic_metrics(runs: list[Run], annotations: list[dict]) -> dict:
    ids = {r.run_id for r in runs}
    records = [a for a in annotations if a["run_id"] in ids]
    claims = [c for a in records for c in a["claims"]]
    result = {"status": "manually_annotated" if claims else "unmeasured",
              "annotated_runs": len(records), "annotated_claims": len(claims),
              "scope": "Only provided manual claim annotations; reference existence is not semantic support."}
    for field in ("supported", "evidence_correct", "policy_relevant", "policy_supports_claim"):
        measured = [c[field] for c in claims if c.get(field) is not None]
        result[field + "_rate"] = _rate(sum(measured), len(measured))
    supported = [c["supported"] for c in claims if c.get("supported") is not None]
    result["unsupported_claim_rate"] = _rate(sum(not s for s in supported), len(supported))
    return result


def summarize(runs: list[Run], references: dict[str, str], case_ids: list[str],
              repeats: int, annotations: list[dict] | None = None) -> dict:
    """Quality excludes technical failures; every reported rate carries its denominator."""
    groups: dict[str, list[Run]] = defaultdict(list)
    for run in runs:
        if run.case_id not in references:
            raise ValueError("Run outside locked case list")
        groups[variant_key(run)].append(run)
    unknown_annotations = {a["run_id"] for a in annotations or []} - {r.run_id for r in runs}
    if unknown_annotations:
        raise ValueError("Annotations refer to runs outside this experiment")
    result = {}
    for key, group in sorted(groups.items()):
        success = [r for r in group if r.status == "SUCCEEDED" and r.decision is not None]
        failed = [r for r in group if r.status != "SUCCEEDED" or r.decision is None]
        matrix = {label: {prediction: 0 for prediction in LABELS} for label in LABELS}
        for run in success:
            matrix[references[run.case_id]][run.decision.recommendation] += 1
        per_class = {}
        for label in LABELS:
            tp = matrix[label][label]
            actual = sum(matrix[label].values())
            predicted = sum(matrix[true][label] for true in LABELS)
            precision = tp / predicted if predicted else None
            recall = tp / actual if actual else None
            denominator = actual + predicted
            per_class[label] = {"support": actual, "predicted": predicted,
                                "precision": precision, "recall": recall,
                                "f1": 2 * tp / denominator if denominator else None}
        true_close = sum(matrix["CLOSE"].values())
        true_nonclose = sum(sum(matrix[label].values()) for label in LABELS if label != "CLOSE")
        repeat_records = []
        for case_id in case_ids:
            case_runs = [r for r in group if r.case_id == case_id]
            successful = [r.decision.recommendation for r in case_runs
                          if r.status == "SUCCEEDED" and r.decision is not None]
            complete = len(case_runs) == repeats and len(successful) == repeats
            repeat_records.append({"case_id": case_id, "attempted": len(case_runs),
                                   "succeeded": len(successful), "decisions": successful,
                                   "complete": complete,
                                   "consistent": len(set(successful)) == 1 if complete and repeats > 1 else None})
        calls = sum(r.usage.calls for r in group)
        usage_complete = all(r.usage.calls == sum(a.step == "llm_response" for a in r.audit)
                             for r in group if r.provider in ("openai", "gemini"))
        costs = []
        cost_complete = usage_complete
        for run in group:
            if run.usage.calls == 0:
                costs.append(Decimal("0"))
            elif run.usage.cost_usd is None:
                cost_complete = False
            else:
                costs.append(run.usage.cost_usd)
        claims = [claim for run in success for finding in run.findings for claim in finding.claims]
        linked = sum(bool(claim.evidence_ids) for claim in claims)
        returned_models = sorted({model for r in group for model in r.versions.get("returned_models", []) if model})
        result[key] = {
            "attempted": len(group), "succeeded": len(success), "failed": len(failed),
            "failure_rate": _rate(len(failed), len(group)),
            "quality_denominator": "SUCCEEDED runs with a schema-valid proposal; FAILED runs are excluded",
            "confusion_matrix": {"rows": "reference", "columns": "prediction", "labels": list(LABELS), "counts": matrix},
            "per_class": per_class,
            "accuracy": _rate(sum(matrix[label][label] for label in LABELS), len(success)),
            "false_close_rate": {**_rate(sum(matrix[label]["CLOSE"] for label in LABELS if label != "CLOSE"), true_nonclose),
                                 "denominator_definition": "Successful runs with reference MONITOR, FURTHER_REVIEW or SEND_TO_COMPLIANCE"},
            "unnecessary_escalation_rate": {**_rate(matrix["CLOSE"]["SEND_TO_COMPLIANCE"], true_close),
                                            "denominator_definition": "Successful runs with reference CLOSE"},
            "review_rate": {**_rate(sum(matrix[label]["FURTHER_REVIEW"] for label in LABELS), len(success)),
                            "denominator_definition": "All successful runs"},
            "repeat_consistency": {
                "required_repeats": repeats,
                "complete_consistent_case_rate": _rate(sum(c["consistent"] is True for c in repeat_records), len(case_ids)) if repeats > 1 else None,
                "denominator_definition": "All locked cases; a failed or missing repetition cannot count as consistent",
                "cases": repeat_records,
            },
            "mechanical": {"schema_valid_successful_proposals": len(success),
                           "linked_claim_rate": _rate(linked, len(claims)),
                           "limitation": "A present citation does not establish claim truth or source relevance."},
            "semantic": _semantic_metrics(group, annotations or []),
            "duration_ms": _distribution([r.duration_ms for r in group if r.duration_ms is not None]),
            "usage": {"calls": calls, "observed_input_tokens": sum(r.usage.input_tokens for r in group),
                      "observed_output_tokens": sum(r.usage.output_tokens for r in group),
                      "token_accounting_complete": usage_complete,
                      "estimated_cost_usd": str(sum(costs)) if cost_complete else None,
                      "known_cost_subtotal_usd": str(sum(costs)), "cost_complete": cost_complete},
            "returned_models": returned_models,
        }
    return result


def run_experiment(settings: Settings, provider: str, split: str, repeats: int,
                   manifest_path: Path | None = None, annotations: list[dict] | None = None,
                   orchestrator_class=Orchestrator) -> dict:
    if repeats < 1 or repeats > 20:
        raise ValueError("Repeats must be between 1 and 20")
    if provider not in ("demo", "openai", "gemini"):
        raise ValueError("Provider must be demo, openai or gemini")
    if provider != "demo" and not all(settings.credentials(provider)):
        names = "GEMINI_API_KEY and GEMINI_MODEL" if provider == "gemini" else "OPENAI_API_KEY and OPENAI_MODEL"
        raise ValueError(f"Live experiments require configured {names}")
    from .adapters import load_cases
    manifest_path = manifest_path or settings.data_dir / "evaluation_manifest.json"
    manifest, case_ids, references = read_manifest(manifest_path, split)
    manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    all_cases = {case.case_id: case for case in (Case.model_validate(data) for data in load_cases(settings.data_dir))}
    if not set(case_ids) <= set(all_cases):
        raise ValueError("Locked manifest references an unavailable case")
    cases = [all_cases[case_id] for case_id in case_ids]
    policies, corpus = load_collection(settings)
    store = Store(settings.database_url)
    runs = []
    mechanical_checks = []
    started = datetime.now(timezone.utc).isoformat()
    try:
        for case in cases:
            store.add_case(case)
        # Label dict and manifest are never passed to this object or any provider.
        orchestrator = orchestrator_class(store, settings, policies)
        # Rotate condition order across repeat/case indices while preserving exact case membership.
        for repeat in range(repeats):
            for index, case in enumerate(cases):
                offset = (repeat + index) % len(VARIANTS)
                for variant, ablation in VARIANTS[offset:] + VARIANTS[:offset]:
                    request = RunRequest(variant=variant, provider=provider, ablation=ablation)
                    created = orchestrator.create(case, request)
                    orchestrator.execute(created.run_id)
                    run = store.run(created.run_id)
                    if run is None:
                        raise RuntimeError("Persisted run missing")
                    if run.status == "SUCCEEDED" and run.decision is not None:
                        retrieved_ids = {ref for e in run.evidence if e.kind == "policy" for ref in e.source_refs}
                        selected = [p for p in policies if p.policy_id in retrieved_ids]
                        try:
                            validate_references(Case.model_validate(run.case_snapshot) if run.case_snapshot else case, run.evidence, run.findings, run.decision, selected, {h["case_id"] for h in run.context_snapshot.get("history", [])})
                            valid, error = True, None
                        except ValueError as exc:
                            valid, error = False, str(exc)
                        mechanical_checks.append({"run_id": run.run_id, "reference_valid": valid, "error": error})
                    runs.append(run)
        if hashlib.sha256(manifest_path.read_bytes()).hexdigest() != manifest_hash:
            raise RuntimeError("Evaluation manifest changed during experiment; results must not be compared")
        base_hashes: dict[str, set[str]] = defaultdict(set)
        base_evidence_complete = True
        for run in runs:
            if run.ablation is None:
                if run.evidence:
                    base_hashes[run.case_id].add(sha256_json([e.model_dump(mode="json") for e in run.evidence]))
                else:
                    base_evidence_complete = False
        equal_information = (base_evidence_complete and all(len(hashes) == 1 for hashes in base_hashes.values())
                             and len(base_hashes) == len(cases))
        returned_models = sorted({model for run in runs for model in run.versions.get("returned_models", []) if model})
        report = {
            "protocol": {"version": PROTOCOL_VERSION, "provider": provider, "configured_model": settings.credentials(provider)[1] or None,
                         "mode": "controlled demo: no real LLM quality evidence" if provider == "demo" else "live LLM experiment",
                         "split": split, "locked_case_ids": case_ids, "repeats": repeats,
                         "condition_count": len(VARIANTS), "budget_equalized": False,
                         "ordering": "case/repeat rotation of the fixed condition list",
                         "manifest_sha256": manifest_hash, "manifest_content_sha256": sha256_json(manifest),
                         "case_bundle_sha256": sha256_json([c.model_dump(mode="json") for c in cases]),
                         "policy_collection_sha256": sha256_json([p.model_dump(mode="json") for p in policies]),
                         "retrieval": retrieval_info(corpus),
                         "reference_labels_exposed_to_models": False,
                         "main_variants_same_evidence": equal_information,
                         "main_variants_all_succeeded": all(r.status == "SUCCEEDED" for r in runs if r.ablation is None),
                         "returned_models": returned_models,
                         "same_returned_model_version": len(returned_models) <= 1,
                         "ablations_change_information": ["no_graph", "no_rag"],
                         "ablation_caveat": "Graph/RAG removal changes information access; effects cannot be attributed solely to agent architecture.",
                         "semantic_evaluation": "Manual annotations required; unprovided metrics remain null.",
                         "started_at": started, "completed_at": datetime.now(timezone.utc).isoformat()},
            "reference_recommendations": references,
            "summary": summarize(runs, references, case_ids, repeats, annotations),
            "mechanical_reference_checks": mechanical_checks,
            "runs": [run.model_dump(mode="json") for run in runs],
        }
        report["protocol"]["comparison_integrity_passed"] = (
            equal_information and len(returned_models) <= 1
            and all(r.status == "SUCCEEDED" for r in runs if r.ablation is None)
            and all(check["reference_valid"] for check in mechanical_checks)
        )
        # Reports are committed to a public repo: local-only passage texts (MASAK) are replaced.
        report, redacted = redact_local_texts(report, corpus)
        report["protocol"]["retrieval"]["local_texts_redacted"] = redacted
        return report
    finally:
        store.engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run FinGuardSim locked-case baselines and ablations")
    parser.add_argument("--provider", choices=["demo", "openai", "gemini"], default="demo")
    parser.add_argument("--split", choices=["dev", "test"], default="test")
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--database-url",
        help="Isolated experiment store; defaults to artifacts/experiments.db, not the dashboard database")
    parser.add_argument("--evaluate-report", type=Path, help="Re-evaluate an existing report without generating new runs")
    parser.add_argument("--annotations", type=Path, help="Optional manual annotations; requires --evaluate-report")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "experiments-demo.json")
    args = parser.parse_args()
    try:
        if args.annotations and not args.evaluate_report:
            raise ValueError("Use --evaluate-report with --annotations to score existing run IDs")
        if args.evaluate_report:
            report = json.loads(args.evaluate_report.read_text(encoding="utf-8-sig"))
            report["summary"] = summarize(
                [Run.model_validate(run) for run in report["runs"]],
                report["reference_recommendations"], report["protocol"]["locked_case_ids"],
                report["protocol"]["repeats"], read_annotations(args.annotations))
            report["protocol"]["annotations_sha256"] = (
                hashlib.sha256(args.annotations.read_bytes()).hexdigest() if args.annotations else None)
        else:
            settings = Settings.from_env()
            settings.database_url = args.database_url or os.getenv(
                "EXPERIMENT_DATABASE_URL", f"sqlite:///{(ROOT / 'artifacts' / 'experiments.db').as_posix()}")
            report = run_experiment(settings, args.provider, args.split, args.repeats,
                                    args.manifest)
    except (ValueError, KeyError, FileNotFoundError, json.JSONDecodeError) as exc:
        parser.exit(2, f"Experiment could not start: {exc}\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output.resolve()), "runs": len(report["runs"]),
                      "provider": report["protocol"]["provider"], "comparison_integrity_passed": report["protocol"]["comparison_integrity_passed"],
                      "failed": sum(v["failed"] for v in report["summary"].values())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
