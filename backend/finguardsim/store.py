from pathlib import Path

from sqlalchemy import JSON, Column, ForeignKey, Integer, String, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Session

from .models import Case, Run


class Base(DeclarativeBase):
    pass


class CaseRow(Base):
    __tablename__ = "cases"
    case_id = Column(String(100), primary_key=True)
    data = Column(JSON, nullable=False)


class RunRow(Base):
    __tablename__ = "runs"
    run_id = Column(String(100), primary_key=True)
    case_id = Column(String(100), ForeignKey("cases.case_id"), nullable=False, index=True)
    data = Column(JSON, nullable=False)


class EvidenceRow(Base):
    __tablename__ = "evidence"
    run_id = Column(String(100), ForeignKey("runs.run_id"), primary_key=True)
    evidence_id = Column(String(200), primary_key=True)
    data = Column(JSON, nullable=False)


class AuditRow(Base):
    __tablename__ = "audit"
    run_id = Column(String(100), ForeignKey("runs.run_id"), primary_key=True)
    sequence = Column(Integer, primary_key=True)
    data = Column(JSON, nullable=False)


class Store:
    def __init__(self, database_url: str):
        if database_url.startswith("sqlite:///") and database_url != "sqlite:///:memory:":
            Path(database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        kwargs = {"connect_args": {"check_same_thread": False}} if database_url.startswith("sqlite") else {}
        if database_url == "sqlite:///:memory:":
            from sqlalchemy.pool import StaticPool
            kwargs["poolclass"] = StaticPool
        self.engine = create_engine(database_url, **kwargs)
        if database_url.startswith("sqlite"):
            @event.listens_for(self.engine, "connect")
            def enable_foreign_keys(connection, _record):
                cursor = connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
        Base.metadata.create_all(self.engine)

    def add_case(self, case: Case) -> bool:
        data = case.model_dump(mode="json")
        with Session(self.engine) as session, session.begin():
            existing = session.get(CaseRow, case.case_id)
            if existing:
                if Case.model_validate(existing.data).model_dump(mode="json") != data:
                    raise ValueError("Case ID already exists with different data; use a new version/ID")
                return False
            session.add(CaseRow(case_id=case.case_id, data=data))
            return True

    def cases(self) -> list[Case]:
        with Session(self.engine) as session:
            return [Case.model_validate(r.data) for r in session.scalars(select(CaseRow).order_by(CaseRow.case_id))]

    def case(self, case_id: str) -> Case | None:
        with Session(self.engine) as session:
            row = session.get(CaseRow, case_id)
            return Case.model_validate(row.data) if row else None

    def save(self, run: Run) -> None:
        # Append-only audit/evidence rows; snapshot and rows commit atomically.
        with Session(self.engine) as session, session.begin():
            row = session.get(RunRow, run.run_id)
            if row is None:
                session.add(RunRow(run_id=run.run_id, case_id=run.case_id, data=run.model_dump(mode="json")))
                session.flush()
            else:
                if row.case_id != run.case_id:
                    raise ValueError("Run case cannot be rewritten")
                existing_sequences = list(session.scalars(
                    select(AuditRow.sequence).where(AuditRow.run_id == run.run_id)))
                if any(sequence >= len(run.audit) for sequence in existing_sequences):
                    raise ValueError("Audit history cannot be truncated")
                existing_ids = set(session.scalars(
                    select(EvidenceRow.evidence_id).where(EvidenceRow.run_id == run.run_id)))
                incoming_ids = {item.evidence_id for item in run.evidence}
                if not existing_ids <= incoming_ids:
                    raise ValueError("Evidence history cannot be removed")
                row.data = run.model_dump(mode="json")
            for index, event in enumerate(run.audit):
                old = session.get(AuditRow, (run.run_id, index))
                value = event.model_dump(mode="json")
                if old is None:
                    session.add(AuditRow(run_id=run.run_id, sequence=index, data=value))
                elif old.data != value:
                    raise ValueError("Audit history cannot be rewritten")
            for evidence in run.evidence:
                old = session.get(EvidenceRow, (run.run_id, evidence.evidence_id))
                value = evidence.model_dump(mode="json")
                if old is None:
                    session.add(EvidenceRow(run_id=run.run_id, evidence_id=evidence.evidence_id, data=value))
                elif old.data != value:
                    raise ValueError("Evidence cannot be rewritten")

    def run(self, run_id: str) -> Run | None:
        with Session(self.engine) as session:
            row = session.get(RunRow, run_id)
            return Run.model_validate(row.data) if row else None

    def runs(self, case_id: str | None = None) -> list[Run]:
        with Session(self.engine) as session:
            query = select(RunRow)
            if case_id:
                query = query.where(RunRow.case_id == case_id)
            rows = [Run.model_validate(row.data) for row in session.scalars(query)]
            return sorted(rows, key=lambda r: r.created_at, reverse=True)
