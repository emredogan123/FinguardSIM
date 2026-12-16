from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Profile(StrictModel):
    occupation: str | None = None
    monthly_income: Decimal | None = Field(default=None, ge=0)
    income_currency: str | None = None
    source: str
    simulated: bool = False
    known_at: datetime | None = None


class Account(StrictModel):
    account_id: str
    label: str | None = None
    profile: Profile | None = None
    visibility: Literal["internal", "external", "unknown"] = "unknown"
    bank: str | None = None


class Transaction(StrictModel):
    transaction_id: str
    timestamp: datetime
    from_account: str
    to_account: str
    amount: Decimal = Field(gt=0)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    description: str = ""

    @field_validator("timestamp")
    @classmethod
    def timezone_required(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Timestamp must include a timezone")
        return value


class Case(StrictModel):
    case_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,100}$")
    alert_id: str = Field(min_length=1)
    dataset_id: str
    data_version: str
    subject_account_id: str
    accounts: list[Account] = Field(min_length=1)
    transactions: list[Transaction] = Field(min_length=1, max_length=10000)
    reviewed_at: datetime
    window_start: datetime
    window_end: datetime
    missing_fields: list[str] = Field(default_factory=list)
    simulated_context: list[str] = Field(default_factory=list)
    source: dict[str, Any] | str
    customer_id: str | None = None
    customer_segment: str | None = None
    rule_id: str | None = None
    rule_name: str | None = None
    trigger_description: str | None = None
    trigger_transactions: list[str] = Field(default_factory=list)
    alert_created_at: datetime | None = None

    @model_validator(mode="after")
    def validate_case(self) -> Case:
        ids = [a.account_id for a in self.accounts]
        txids = [t.transaction_id for t in self.transactions]
        if len(set(ids)) != len(ids) or len(set(txids)) != len(txids):
            raise ValueError("Duplicate account or transaction reference")
        if not set(self.trigger_transactions) <= set(txids):
            raise ValueError("Unknown trigger transaction")
        if self.subject_account_id not in ids:
            raise ValueError("Subject account is absent")
        for value in (self.reviewed_at, self.window_start, self.window_end):
            if value.tzinfo is None:
                raise ValueError("Case timestamps must include a timezone")
        if not self.window_start <= self.window_end <= self.reviewed_at:
            raise ValueError("Invalid review window")
        for tx in self.transactions:
            if tx.from_account not in ids or tx.to_account not in ids:
                raise ValueError("Unknown transaction account")
            if not self.window_start <= tx.timestamp <= self.window_end:
                raise ValueError("Transaction outside review window (future information rejected)")
        subject = next(a for a in self.accounts if a.account_id == self.subject_account_id)
        for account in self.accounts:
            known_at = account.profile.known_at if account.profile else None
            if known_at and (known_at.tzinfo is None or known_at > self.reviewed_at):
                raise ValueError("Profile information was not available at review time")
        for name in ("occupation", "monthly_income", "income_currency"):
            if subject.profile is None or getattr(subject.profile, name) is None:
                field = f"profile.{name}"
                if field not in self.missing_fields:
                    self.missing_fields.append(field)
        return self


class Evidence(StrictModel):
    evidence_id: str
    case_id: str
    kind: Literal["transaction", "kyc", "graph", "policy", "history"]
    producer: str
    source_refs: list[str]
    parameters: dict[str, Any] = Field(default_factory=dict)
    finding: dict[str, Any]
    status: Literal["OK", "MISSING", "ERROR"] = "OK"
    # Values calculated by tools are observations, never LLM-produced facts.
    category: Literal["observation", "source"] = "observation"


class Claim(StrictModel):
    text: str
    evidence_ids: list[str]
    interpretation: bool = True


class Finding(StrictModel):
    role: str
    summary: str
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    opposing_evidence_ids: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    alternative_explanations: list[str] = Field(default_factory=list)
    claims: list[Claim] = Field(default_factory=list)


class DecisionProposal(StrictModel):
    recommendation: Literal["CLOSE", "MONITOR", "FURTHER_REVIEW", "SEND_TO_COMPLIANCE"]
    legacy_recommendation: str | None = None
    rationale: str = Field(min_length=1)
    supporting_evidence_ids: list[str]
    opposing_evidence_ids: list[str]
    missing_information: list[str]
    alternative_explanations: list[str]
    policy_refs: list[str]
    monitoring_signals: list[str] = Field(default_factory=list)
    reassessment_condition: str | None = None

    @model_validator(mode="before")
    @classmethod
    def migrate_legacy(cls, value):
        if isinstance(value, dict) and value.get("recommendation") in ("REVIEW", "ESCALATE"):
            value = dict(value)
            value["legacy_recommendation"] = value["recommendation"]
            value["recommendation"] = {"REVIEW": "FURTHER_REVIEW", "ESCALATE": "SEND_TO_COMPLIANCE"}[value["recommendation"]]
        return value


class Critique(StrictModel):
    issues: list[str]
    unsupported_claims: list[str]
    overlooked_alternatives: list[str]
    requires_revision: bool
    supported_claims: list[str] = Field(default_factory=list)
    counter_evidence_ids: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    required_reanalysis: list[str] = Field(default_factory=list)


class Policy(StrictModel):
    policy_id: str
    title: str
    section: str
    jurisdiction: str
    version: str
    kind: str
    source_url: str
    text: str
    keywords: list[str]
    available_at: datetime | None = None


class RunRequest(StrictModel):
    variant: Literal["B0", "B1", "B2", "B3"] = "B3"
    provider: Literal["demo", "openai", "gemini"] = "demo"
    ablation: Literal["no_graph", "no_rag"] | None = None
    network_view: Literal["provided", "bank_visible"] = "provided"


class Usage(StrictModel):
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: Decimal | None = None


class AuditEvent(StrictModel):
    timestamp: datetime
    step: str
    details: dict[str, Any]


class Run(StrictModel):
    run_id: str
    case_id: str
    variant: str
    provider: str
    ablation: str | None = None
    status: Literal["RUNNING", "SUCCEEDED", "FAILED"]
    created_at: datetime
    completed_at: datetime | None = None
    error: str | None = None
    decision: DecisionProposal | None = None
    evidence: list[Evidence] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    critique: Critique | None = None
    audit: list[AuditEvent] = Field(default_factory=list)
    usage: Usage = Field(default_factory=Usage)
    duration_ms: float | None = None
    versions: dict[str, Any] = Field(default_factory=dict)
    revision_count: int = 0
    case_snapshot: dict[str, Any] = Field(default_factory=dict)
    context_snapshot: dict[str, Any] = Field(default_factory=dict)


def validate_references(case: Case, evidence: list[Evidence], findings: list[Finding],
                        decision: DecisionProposal, policies: list[Policy], previous_case_ids: set[str] | None = None) -> None:
    evidence_ids = {e.evidence_id for e in evidence}
    if len(evidence_ids) != len(evidence) or any(e.case_id != case.case_id for e in evidence):
        raise ValueError("Duplicate or cross-case evidence")
    source_ids = {t.transaction_id for t in case.transactions} | {a.account_id for a in case.accounts}
    policy_ids = {p.policy_id for p in policies}
    for e in evidence:
        if not set(e.source_refs) <= source_ids | policy_ids | (previous_case_ids or set()):
            raise ValueError("Unknown evidence source reference")
    for finding in findings:
        refs = finding.supporting_evidence_ids + finding.opposing_evidence_ids
        refs += [ref for claim in finding.claims for ref in claim.evidence_ids]
        if not set(refs) <= evidence_ids | policy_ids:
            raise ValueError("Unknown finding evidence reference")
    if not set(decision.supporting_evidence_ids + decision.opposing_evidence_ids) <= evidence_ids:
        raise ValueError("Unknown decision evidence reference")
    if not set(decision.policy_refs) <= policy_ids:
        raise ValueError("Unknown policy reference")
    required_missing = set(case.missing_fields)
    for item in evidence:
        required_missing.update(item.finding.get("missing_information", []))
    if not required_missing <= set(decision.missing_information):
        raise ValueError("Decision discarded known missing information")
    if not decision.supporting_evidence_ids:
        raise ValueError("Decision requires at least one supporting evidence reference")
    if decision.recommendation == "MONITOR" and (not decision.monitoring_signals or not (decision.reassessment_condition or "").strip()):
        raise ValueError("MONITOR requires monitoring signals and a reassessment condition")
