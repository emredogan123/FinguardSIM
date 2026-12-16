"""Small, versioned lexical retrieval over the selected local corpus only."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .corpus_search import CORPUS_KINDS, CORPUS_RETRIEVAL_VERSION, search_corpus
from .models import Case, Evidence, Policy

RETRIEVAL_VERSION = "controlled-keyword-1.0"


def load_policies(path: Path) -> list[Policy]:
    policies = [Policy.model_validate(item) for item in json.loads(path.read_text(encoding="utf-8"))]
    ids = [p.policy_id for p in policies]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate policy ID")
    return policies


def _terms(value: str) -> set[str]:
    return set(re.findall(r"[\w]+", value.casefold()))


def retrieve(case: Case, evidence: list[Evidence], policies: list[Policy], limit: int = 3) -> list[Policy]:
    if not 0 <= limit <= 20:
        raise ValueError("Retrieval limit must be between 0 and 20")
    # Corpus passages (RETRIEVAL_COLLECTION=corpus) are ranked separately; see corpus_search.py.
    corpus = [p for p in policies if p.kind in CORPUS_KINDS]
    policies = [p for p in policies if p.kind not in CORPUS_KINDS]
    # Untrusted descriptions/source text never control retrieval or agent roles.
    query = {"transaction", "transfer", "evidence", "review"}
    if case.missing_fields:
        query.update({"missing", "unknown", "profile", "incomplete"})
    for item in evidence:
        if item.kind == "kyc":
            query.add("profile")
            if item.finding.get("material_mismatch"):
                query.add("income")
        elif item.kind == "graph":
            query.update(item.finding.get("patterns", []))
            if item.finding.get("patterns"):
                query.add("network")
    scored = []
    for policy in policies:
        if policy.available_at is not None:
            if policy.available_at.tzinfo is None:
                raise ValueError("Policy availability must include a timezone")
            if policy.available_at > case.reviewed_at:
                continue
        # Curated metadata, not arbitrary retrieved prose, determines ranking.
        keywords = set().union(*(_terms(word) for word in policy.keywords)) if policy.keywords else set()
        score = len(query & keywords)
        if score:
            scored.append((score, policy.policy_id, policy))
    curated = [item[2] for item in sorted(scored, key=lambda item: (-item[0], item[1]))[:limit]]
    return curated + search_corpus(case, evidence, corpus)


def _ranking(policy: Policy) -> tuple[str, dict]:
    if policy.kind in CORPUS_KINDS:
        return CORPUS_RETRIEVAL_VERSION, {
            "collection_only": True,
            "ranking": "BM25 over a query built only from tool indicators (corpus_search.indicators)"}
    return RETRIEVAL_VERSION, {"collection_only": True, "ranking": "curated keyword overlap"}


def policy_evidence(case: Case, policies: list[Policy]) -> list[Evidence]:
    return [Evidence(
        evidence_id=f"{case.case_id}:policy:{p.policy_id}", case_id=case.case_id,
        kind="policy", producer=f"retrieval/{_ranking(p)[0]}",
        source_refs=[p.policy_id], category="source",
        parameters=_ranking(p)[1],
        finding={"policy_id": p.policy_id, "title": p.title, "section": p.section,
                 "jurisdiction": p.jurisdiction, "version": p.version, "kind": p.kind,
                 "available_at": p.available_at.isoformat() if p.available_at else None,
                 "source_url": p.source_url, "text": p.text,
                 "support_status": "retrieved; semantic claim support requires separate assessment"},
    ) for p in policies]
