from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from finguardsim.models import Case, DecisionProposal, RunRequest
from finguardsim.config import Settings
from finguardsim.store import Store
from finguardsim.workflow import Workflow, DecisionInput, ReviewInput, ReopenInput
from finguardsim.orchestrator import Orchestrator
from finguardsim.aggregation import aggregate
from test_analysis import sample_case


@pytest.fixture
def setup(tmp_path):
    store=Store(f'sqlite:///{tmp_path / "human.db"}')
    case=sample_case();store.add_case(case)
    flow=Workflow(store)
    orch=Orchestrator(store,Settings(),[])
    run=orch.create(case,RunRequest());run=orch.execute(run.run_id)
    assert run.status=='SUCCEEDED',run.error
    yield store,case,flow,run
    store.engine.dispose()


def payload(run,**kw):
    return DecisionInput(expected_revision=0,run_id=run.run_id,decision='MONITOR',decision_note='İzlenmesi gereken tekrarlanan sinyaller',
        override_reason='Eksik bilgi rutin süreçte tamamlanacak',monitoring_signals=['Tekrarlanan alarm'],reassessment_condition='Yeni alarm',**kw)


def test_override_snapshot_second_review_monitor_and_reopen(setup):
    store,case,flow,run=setup
    d=flow.decide(case,payload(run),'analyst-demo')
    assert d['override'] and d['snapshot']['run']['run_id']==run.run_id
    assert d['snapshot']['case']==run.case_snapshot
    state=flow.state(case)
    assert state['pending_second_review'] and state['revision']==1
    with pytest.raises(PermissionError):
        flow.review(case,ReviewInput(expected_revision=1,decision_id=d['decision_id'],result='APPROVE',review_note='Kontrol edildi'),'analyst-demo')
    flow.review(case,ReviewInput(expected_revision=1,decision_id=d['decision_id'],result='APPROVE',review_note='Kaynaklar kontrol edildi'),'reviewer-demo')
    assert flow.state(case)['status']=='MONITOR'
    flow.reopen(case,ReopenInput(expected_revision=2,reason='Yeni alarm gözlendi'),'analyst-demo')
    assert flow.state(case)['status']=='IN_REVIEW'
    record=flow.records(case)
    assert len(record['decisions'])==1 and len(record['reviews'])==1
    assert 'ANALYST_OVERRIDE_RECORDED' in [e['action'] for e in record['events']]
    assert 'CASE_REOPENED' in [e['action'] for e in record['events']]


def test_stale_write_rejected_without_adding_decision(setup):
    store,case,flow,run=setup
    flow.decide(case,payload(run),'analyst-demo')
    with pytest.raises(ValueError):flow.decide(case,payload(run),'analyst-demo')
    assert len(flow.records(case)['decisions'])==1


def test_override_reason_and_monitor_plan_required(setup):
    _,case,flow,run=setup
    p=payload(run);p.override_reason=''
    with pytest.raises(ValueError,match='gerekçe'):flow.decide(case,p,'analyst-demo')
    with pytest.raises(ValueError):DecisionInput(expected_revision=0,run_id=run.run_id,decision='MONITOR',decision_note='not')
    with pytest.raises(ValueError):DecisionInput(expected_revision=0,run_id=run.run_id,decision='FURTHER_REVIEW',decision_note='not')
    assert not flow.records(case)['decisions']


def test_reviewer_return_and_case_isolation(setup):
    store,case,flow,run=setup
    other=sample_case(case_id='other');store.add_case(other)
    with pytest.raises(ValueError):flow.decide(other,payload(run),'analyst-demo')
    d=flow.decide(case,payload(run),'analyst-demo')
    flow.review(case,ReviewInput(expected_revision=1,decision_id=d['decision_id'],result='RETURN',review_note='Ek açıklama gerekiyor'),'reviewer-demo')
    assert flow.state(case)['status']=='IN_REVIEW'


def test_legacy_outcomes_read_without_rewriting_original_meaning():
    d=DecisionProposal(recommendation='REVIEW',rationale='Historical',supporting_evidence_ids=['e'],opposing_evidence_ids=[],missing_information=[],alternative_explanations=[],policy_refs=[])
    assert d.recommendation=='FURTHER_REVIEW' and d.legacy_recommendation=='REVIEW'


def test_bank_visible_projection_omits_unobservable_edge(setup):
    store,case,_,_=setup
    raw=case.model_dump(mode='json')
    raw['transactions'].append({**raw['transactions'][0],'transaction_id':'external-edge','from_account':'B','to_account':'C'})
    case=Case.model_validate(raw)
    projected,context,_=aggregate(case,store,'bank_visible')
    assert 'external-edge' not in {t.transaction_id for t in projected.transactions}
    assert context['omitted_transaction_ids']==['external-edge']
    assert 'network.external_relationships' in projected.missing_fields


def test_previous_customer_identity_is_never_inferred_from_reused_account(setup):
    store,case,_,_=setup
    _,context,_=aggregate(case,store)
    assert not context['history_available'] and not context['history']


def test_current_fixture_monitor_is_separate_from_missing_information():
    from finguardsim.adapters import load_cases
    from finguardsim.config import ROOT
    from finguardsim.analysis import analyze_transactions,analyze_kyc,analyze_graph,rule_decision
    case=next(Case.model_validate(c) for c in load_cases(ROOT/'data') if c['case_id']=='FGS-008')
    assert rule_decision(case,[analyze_transactions(case),analyze_kyc(case),analyze_graph(case)],[]).recommendation=='MONITOR'


def test_history_requires_explicit_identity_and_asof_approved_decision(setup,monkeypatch):
    store,base,flow,run=setup
    raw=base.model_dump(mode='json');raw.update(case_id='history-source',customer_id='synthetic-customer')
    old=Case.model_validate(raw);store.add_case(old)
    orch=Orchestrator(store,Settings(),[])
    r=orch.execute(orch.create(old,RunRequest()).run_id)
    monkeypatch.setattr('finguardsim.workflow.utc',lambda:'2026-02-02T00:00:00+00:00')
    d=flow.decide(old,payload(r),'analyst-demo')
    flow.review(old,ReviewInput(expected_revision=1,decision_id=d['decision_id'],result='APPROVE',review_note='Tarihsel kontrollü onay'),'reviewer-demo')
    later=Case.model_validate({**raw,'case_id':'history-target','reviewed_at':'2026-03-01T00:00:00Z'})
    _,context,ev=aggregate(later,store)
    assert [h['case_id'] for h in context['history']]==['history-source']
    assert ev[0].source_refs==['history-source']
    before_approval=Case.model_validate({**raw,'case_id':'before-approval','reviewed_at':'2026-02-01T00:00:00Z'})
    assert aggregate(before_approval,store)[1]['history']==[]


def test_api_role_guards_workflow_and_research(tmp_path,monkeypatch):
    from finguardsim.app import create_app
    (tmp_path/'policies.json').write_text('[]')
    monkeypatch.setattr('finguardsim.app.load_cases',lambda _: [sample_case().model_dump(mode='json')])
    app=create_app(Settings(database_url=f'sqlite:///{tmp_path/"roles.db"}',data_dir=tmp_path))
    with TestClient(app) as client:
        assert client.get('/api/evaluation').status_code==403
        assert client.get('/api/evaluation',headers={'X-Demo-Actor':'researcher-demo'}).status_code==200
        assert client.post('/api/cases/test/runs',json={},headers={'X-Demo-Actor':'reviewer-demo'}).status_code==403
        r=client.post('/api/cases/test/runs',json={}).json()
        w=client.get('/api/cases/test/workspace').json()
        assert w['state']['status']=='IN_REVIEW'
        post={**payload(app.state.store.run(r['run_id'])).model_dump(mode='json'),'expected_revision':w['state']['revision']}
        assert client.post('/api/cases/test/decisions',json=post,headers={'X-Demo-Actor':'reviewer-demo'}).status_code==403
        response=client.post('/api/cases/test/decisions',json=post)
        assert response.status_code==201,response.text
        assert client.post('/api/cases/test/runs',json={}).status_code==409
