"""Transactional human workflow. Demo identities are not production authentication."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Literal
from uuid import uuid4

from pydantic import Field, model_validator, field_validator
from sqlalchemy import Column, ForeignKey, Integer, JSON, String, select, update
from sqlalchemy.orm import Session

from .models import StrictModel
from .store import Base, CaseRow, RunRow

PERSONAS = {
    "analyst-demo": {"role": "analyst", "name": "Demo Analist"},
    "reviewer-demo": {"role": "reviewer", "name": "Demo İkinci İnceleyici"},
    "compliance-demo": {"role": "compliance", "name": "Demo Uyum Uzmanı"},
    "researcher-demo": {"role": "researcher", "name": "Demo Araştırmacı"},
}
OUTCOMES = Literal["CLOSE", "MONITOR", "FURTHER_REVIEW", "SEND_TO_COMPLIANCE"]


class StateRow(Base):
    __tablename__ = "case_workflows"
    case_id = Column(String(100), ForeignKey("cases.case_id"), primary_key=True)
    revision = Column(Integer, nullable=False)
    data = Column(JSON, nullable=False)


class HumanRow(Base):
    __tablename__ = "human_decisions"
    decision_id = Column(String(100), primary_key=True)
    case_id = Column(String(100), ForeignKey("cases.case_id"), nullable=False, index=True)
    data = Column(JSON, nullable=False)


class ReviewRow(Base):
    __tablename__ = "second_reviews"
    review_id = Column(String(100), primary_key=True)
    decision_id = Column(String(100), ForeignKey("human_decisions.decision_id"), nullable=False)
    data = Column(JSON, nullable=False)


class JournalRow(Base):
    __tablename__ = "case_events"
    event_id = Column(String(100), primary_key=True)
    case_id = Column(String(100), ForeignKey("cases.case_id"), nullable=False, index=True)
    data = Column(JSON, nullable=False)


class DecisionInput(StrictModel):
    expected_revision: int = Field(ge=0)
    run_id: str
    decision: OUTCOMES
    decision_note: str = Field(min_length=3, max_length=12000)
    override_reason: str = Field(default="", max_length=4000)
    monitoring_signals: list[str] = Field(default_factory=list)
    next_review_at: datetime | None = None
    reassessment_condition: str = ""
    information_needed: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_plan(self):
        if not self.decision_note.strip():
            raise ValueError("Analist gerekçesi zorunludur")
        if self.next_review_at and (self.next_review_at.tzinfo is None or self.next_review_at <= datetime.now(timezone.utc)):
            raise ValueError("İzleme tarihi gelecekte ve saat dilimli olmalıdır")
        if self.decision == "MONITOR" and (not any(s.strip() for s in self.monitoring_signals) or not (self.next_review_at or self.reassessment_condition.strip())):
            raise ValueError("İzlenecek sinyal ve yeniden değerlendirme tarihi/koşulu zorunludur")
        if self.decision == "FURTHER_REVIEW" and not any(s.strip() for s in self.information_needed):
            raise ValueError("İstenen ek bilgi belirtilmelidir")
        return self


class ReviewInput(StrictModel):
    expected_revision: int = Field(ge=0)
    decision_id: str
    result: Literal["APPROVE", "RETURN"]
    review_note: str = Field(min_length=3, max_length=4000)

    @field_validator('review_note')
    @classmethod
    def meaningful_note(cls,value):
        if len(value.strip())<3:raise ValueError('İnceleme notu zorunludur')
        return value.strip()


class ReopenInput(StrictModel):
    expected_revision: int = Field(ge=0)
    reason: str = Field(min_length=3, max_length=4000)

    @field_validator('reason')
    @classmethod
    def meaningful_reason(cls,value):
        if len(value.strip())<3:raise ValueError('Yeniden açma gerekçesi zorunludur')
        return value.strip()


def utc():
    return datetime.now(timezone.utc).isoformat()


def state_default(case):
    return {"case_id": case.case_id, "status": "NEW", "assigned_analyst": None,
            "created_at": utc(), "updated_at": utc(), "current_decision_id": None,
            "pending_second_review": False, "monitoring_plan": None, "information_needed": []}


class Workflow:
    def __init__(self, store):
        self.store = store
        Base.metadata.create_all(store.engine)

    def state(self, case):
        with Session(self.store.engine) as s, s.begin():
            row = s.get(StateRow, case.case_id)
            if row is None:
                data = state_default(case)
                s.add(StateRow(case_id=case.case_id, revision=0, data=data))
                self.event(s, case.case_id, "system", "CASE_CREATED", {"data_version": case.data_version})
                return {**data, "revision": 0}
            return {**row.data, "revision": row.revision}

    def event(self, session, case_id, actor, action, details):
        event = {"event_id": str(uuid4()), "case_id": case_id, "actor": actor, "action": action,
                 "timestamp": utc(), "input_refs": details.get("input_refs", []),
                 "output_refs": details.get("output_refs", []), "details": details}
        session.add(JournalRow(event_id=event["event_id"], case_id=case_id, data=event))

    def commit_state(self, s, case_id, revision, data):
        data["updated_at"] = utc()
        changed = s.execute(update(StateRow).where(StateRow.case_id == case_id, StateRow.revision == revision)
                            .values(revision=revision+1, data=data)).rowcount
        if changed != 1:
            raise ValueError("Vaka değişti; yenileyip tekrar deneyin")

    def analysis_state(self, case, run, actor, start=False):
        self.state(case)
        with Session(self.store.engine) as s,s.begin():
            row=s.get(StateRow,case.case_id);data=dict(row.data)
            if start:
                if data['pending_second_review'] or data['status'] in ('ANALYZING','CLOSED','MONITOR','COMPLIANCE_REVIEW'):
                    raise ValueError('Vaka şu anda analiz başlatmaya uygun değil')
                data.update(status='ANALYZING',active_run_id=run.run_id)
                if PERSONAS.get(actor,{}).get('role')=='analyst':
                    data['assigned_analyst']=actor
            elif data.get('active_run_id')!=run.run_id:
                return
            else:
                data.update(status='IN_REVIEW',active_run_id=None)
            self.commit_state(s,case.case_id,row.revision,data)
            self.event(s,case.case_id,actor,'ANALYSIS_STARTED' if start else ('RECOMMENDATION_CREATED' if run.status=='SUCCEEDED' else 'ANALYSIS_FAILED'),
                       {'input_refs':[case.case_id], 'output_refs':[run.run_id], 'data_version':case.data_version,
                        'model_or_tool_version':run.versions})

    def records(self, case):
        state = self.state(case)
        with Session(self.store.engine) as s:
            decisions = [r.data for r in s.scalars(select(HumanRow).where(HumanRow.case_id == case.case_id))]
            ids = [d["decision_id"] for d in decisions]
            reviews = [r.data for r in s.scalars(select(ReviewRow).where(ReviewRow.decision_id.in_(ids)))] if ids else []
            events = [r.data for r in s.scalars(select(JournalRow).where(JournalRow.case_id == case.case_id))]
        return {"state": state, "decisions": sorted(decisions,key=lambda d:d["created_at"],reverse=True),
                "reviews": sorted(reviews,key=lambda d:d["created_at"],reverse=True),
                "events": sorted(events,key=lambda d:d["timestamp"])}

    def decide(self, case, payload, actor):
        if PERSONAS[actor]["role"] != "analyst":
            raise PermissionError("Yalnız analist karar kaydedebilir")
        self.state(case)
        with Session(self.store.engine) as s, s.begin():
            state = s.get(StateRow, case.case_id)
            if state.revision != payload.expected_revision or state.data["pending_second_review"] or state.data['status'] not in ('NEW','IN_REVIEW','INFORMATION_NEEDED'):
                raise ValueError("Vaka değişti veya ikinci inceleme bekliyor")
            runrow = s.get(RunRow, payload.run_id)
            if runrow is None or runrow.case_id != case.case_id:
                raise ValueError("Başka vakaya ait/geçersiz run")
            from .models import Run
            run = Run.model_validate(runrow.data)
            if run.status != "SUCCEEDED" or run.decision is None:
                raise ValueError("Başarılı sistem önerisi olmadan karar kaydedilemez")
            override = payload.decision != run.decision.recommendation
            if override and len(payload.override_reason.strip()) < 3:
                raise ValueError("Sistem önerisinden farklı karar için gerekçe zorunludur")
            snapshot = {"case": run.case_snapshot or case.model_dump(mode="json"),
                        "run": run.model_dump(mode="json"), "context": run.context_snapshot}
            record = {**payload.model_dump(mode="json"), "decision_id": str(uuid4()), "case_id": case.case_id,
                      "analyst_id": actor, "system_recommendation": run.decision.recommendation,
                      "override": override, "created_at": utc(), "snapshot": snapshot,
                      "snapshot_sha256": sha256(json.dumps(snapshot,sort_keys=True).encode()).hexdigest()}
            s.add(HumanRow(decision_id=record["decision_id"],case_id=case.case_id,data=record))
            data = dict(state.data)
            data.update(status="PENDING_REVIEW", assigned_analyst=actor, current_decision_id=record["decision_id"],
                        pending_second_review=True, information_needed=payload.information_needed,
                        monitoring_plan={"signals": payload.monitoring_signals, "next_review_at": record["next_review_at"],
                                         "condition": payload.reassessment_condition} if payload.decision=="MONITOR" else None)
            self.commit_state(s,case.case_id,payload.expected_revision,data)
            self.event(s,case.case_id,actor,"ANALYST_DECISION_RECORDED", {"input_refs":[run.run_id],"output_refs":[record["decision_id"]],"snapshot_sha256":record["snapshot_sha256"],"override":override})
            if override:
                self.event(s,case.case_id,actor,"ANALYST_OVERRIDE_RECORDED", {"decision_id":record["decision_id"],"reason":payload.override_reason})
        return record

    def review(self, case, payload, actor):
        if PERSONAS[actor]["role"] != "reviewer":
            raise PermissionError("Yalnız ikinci inceleyici onay verebilir")
        with Session(self.store.engine) as s, s.begin():
            state=s.get(StateRow,case.case_id)
            if state is None or state.revision!=payload.expected_revision or not state.data["pending_second_review"] or state.data["current_decision_id"]!=payload.decision_id:
                raise ValueError("İnceleme kaydı güncel değil")
            d=s.get(HumanRow,payload.decision_id).data
            if d["analyst_id"]==actor:
                raise PermissionError("Analist kendi kararını onaylayamaz")
            record={**payload.model_dump(),"review_id":str(uuid4()),"reviewer_id":actor,"created_at":utc()}
            s.add(ReviewRow(review_id=record["review_id"],decision_id=payload.decision_id,data=record))
            data=dict(state.data)
            data["pending_second_review"]=False
            data["status"]={"CLOSE":"CLOSED","MONITOR":"MONITOR","FURTHER_REVIEW":"INFORMATION_NEEDED","SEND_TO_COMPLIANCE":"COMPLIANCE_REVIEW"}[d["decision"]] if payload.result=="APPROVE" else "IN_REVIEW"
            self.commit_state(s,case.case_id,payload.expected_revision,data)
            self.event(s,case.case_id,actor,"SECOND_REVIEW_COMPLETED",{"input_refs":[payload.decision_id],"output_refs":[record["review_id"]],"result":payload.result,"snapshot_sha256":d["snapshot_sha256"]})
            self.event(s,case.case_id,actor,{"CLOSED":"CASE_CLOSED","MONITOR":"CASE_SET_TO_MONITOR","INFORMATION_NEEDED":"INFORMATION_REQUIRED","COMPLIANCE_REVIEW":"CASE_SENT_TO_COMPLIANCE"}.get(data["status"],"REANALYSIS_REQUESTED"),{"review_id":record["review_id"]})
        return record

    def reopen(self, case, payload, actor):
        if PERSONAS[actor]["role"] not in ("analyst","compliance"):
            raise PermissionError("Bu rol vakayı yeniden açamaz")
        with Session(self.store.engine) as s,s.begin():
            state=s.get(StateRow,case.case_id)
            if state is None or state.revision!=payload.expected_revision or state.data["pending_second_review"] or state.data["status"] not in ("MONITOR","CLOSED","INFORMATION_NEEDED","COMPLIANCE_REVIEW"):
                raise ValueError("Vaka yeniden açılabilir durumda değil")
            data=dict(state.data);data["status"]="IN_REVIEW"
            self.commit_state(s,case.case_id,payload.expected_revision,data)
            self.event(s,case.case_id,actor,"CASE_REOPENED",{"reason":payload.reason,"previous_decision_id":data["current_decision_id"]})
        return self.state(case)
