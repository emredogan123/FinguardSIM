import pytest
from sqlalchemy.exc import IntegrityError

from finguardsim.config import Settings
from finguardsim.models import RunRequest
from finguardsim.orchestrator import Orchestrator
from finguardsim.store import Store
from test_analysis import sample_case


@pytest.fixture
def saved_run(tmp_path):
    store = Store(f"sqlite:///{tmp_path / 'integrity.db'}")
    case = sample_case()
    store.add_case(case)
    orchestrator = Orchestrator(store, Settings(), [])
    created = orchestrator.create(case, RunRequest(variant="B0"))
    run = orchestrator.execute(created.run_id)
    assert run.status == "SUCCEEDED"
    yield store, run
    store.engine.dispose()


def test_audit_history_cannot_be_hidden_by_truncating_snapshot(saved_run):
    store, run = saved_run
    original = store.run(run.run_id)
    run.audit = run.audit[:-1]
    with pytest.raises(ValueError, match="truncated"):
        store.save(run)
    assert store.run(run.run_id).audit == original.audit


def test_evidence_cannot_be_hidden_by_removing_snapshot_item(saved_run):
    store, run = saved_run
    original = store.run(run.run_id)
    run.evidence = run.evidence[1:]
    with pytest.raises(ValueError, match="removed"):
        store.save(run)
    assert store.run(run.run_id).evidence == original.evidence


def test_run_cannot_move_to_another_case(saved_run):
    store, run = saved_run
    run.case_id = "other-case"
    with pytest.raises(ValueError, match="case cannot"):
        store.save(run)
    assert store.run(run.run_id).case_id == "test"


def test_sqlite_enforces_case_reference_on_insert(tmp_path):
    store = Store(f"sqlite:///{tmp_path / 'foreign-key.db'}")
    try:
        case = sample_case()
        with pytest.raises(IntegrityError):
            Orchestrator(store, Settings(), []).create(case, RunRequest())
        assert not store.runs()
    finally:
        store.engine.dispose()
