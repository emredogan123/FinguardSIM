from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import PlainTextResponse

from .adapters import load_cases
from .config import ROOT, Settings
from .models import AuditEvent, Case, Run, RunRequest
from .orchestrator import Orchestrator, now
from .retrieval import load_policies
from .store import Store
from .workflow import Workflow, PERSONAS, DecisionInput, ReviewInput, ReopenInput
from .aggregation import aggregate


def create_app(settings: Settings | None = None):
    settings = settings or Settings.from_env()
    store = Store(settings.database_url)
    policies = load_policies(settings.data_dir / "policies.json")
    orchestrator = Orchestrator(store, settings, policies)
    workflow = Workflow(store)

    @asynccontextmanager
    async def lifespan(app):
        for data in load_cases(settings.data_dir):
            store.add_case(Case.model_validate(data))
        for case in store.cases():
            workflow.state(case)
        # A local worker cannot resume an interrupted network call safely.
        for run in store.runs():
            if run.status == "RUNNING":
                run.status, run.error, run.completed_at = "FAILED", "Process interrupted; start a new run", now()
                run.decision = None
                run.audit.append(AuditEvent(timestamp=now(), step="interrupted", details={"error": run.error}))
                store.save(run)
            if run.status != "RUNNING":
                workflow.analysis_state(store.case(run.case_id),run,"system")
        yield
        store.engine.dispose()

    app = FastAPI(title="FinGuardSim", version="0.1.0", lifespan=lifespan)
    app.state.store, app.state.orchestrator = store, orchestrator
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-Demo-Actor"])

    def actor(x_demo_actor: str = Header(default="analyst-demo")):
        if x_demo_actor not in PERSONAS:
            raise HTTPException(403, "Geçersiz demo kimliği")
        return x_demo_actor

    def mutate(action, *args):
        try:
            return action(*args)
        except PermissionError as exc:
            raise HTTPException(403,str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(409,str(exc)) from exc

    @app.get("/api/health")
    def health():
        return {"status": "ok", "research_prototype": True}

    @app.get("/api/config")
    def config():
        return {"providers": [{"id": "demo", "label": "Kontrollü demo (LLM yok)", "available": True, "reason": None},
                              {"id": "openai", "label": "OpenAI", "available": bool(settings.api_key and settings.model),
                               "reason": None if settings.api_key and settings.model else "Backend API anahtarı ve model yapılandırılmadı"},
                              {"id": "gemini", "label": "Google Gemini", "available": bool(settings.gemini_api_key and settings.gemini_model),
                               "reason": None if settings.gemini_api_key and settings.gemini_model else "GEMINI_API_KEY yerel .env dosyasına eklenmeli"}],
                "default_provider": settings.default_provider, "model": settings.model or None,
                "gemini_model": settings.gemini_model or None,
                "primary_dataset": settings.primary_dataset, "datasets": dataset_catalog(),
                "identity_mode":"local_demo_not_authentication", "personas":PERSONAS,
                "architecture_version":"2.0"}

    def dataset_catalog():
        groups = {}
        names = {"IBM-AMLSim-20K": "IBM AMLSim · 20K", "IBM-AMLSim-legacy-sample": "IBM AMLSim · küçük örnek",
                 "FinGuardSim-controlled": "Kontrollü test vakaları"}
        for c in store.cases():
            entry = groups.setdefault(c.dataset_id, {"id": c.dataset_id, "label": names.get(c.dataset_id, c.dataset_id),
                "case_count": 0, "primary": c.dataset_id == settings.primary_dataset})
            entry["case_count"] += 1
        manifest_path = settings.data_dir / "raw" / "amlsim-20k" / "manifest.json"
        if "IBM-AMLSim-20K" in groups and manifest_path.exists():
            import json
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            groups["IBM-AMLSim-20K"].update(source_counts=manifest["source_counts"],
                source_url=manifest["repository_url"], version=manifest["version"],
                alarm_origin="FinGuardSim kuralları", decision_quality_status="Henüz bağımsız etiketlenmedi")
        return sorted(groups.values(), key=lambda g: (not g["primary"], g["label"]))

    @app.get("/api/datasets")
    def datasets():
        return {"primary_dataset": settings.primary_dataset, "datasets": dataset_catalog()}

    @app.get("/api/cases", response_model=list[Case])
    def cases():
        return store.cases()

    def require_case(case_id):
        case = store.case(case_id)
        if case is None:
            raise HTTPException(404, "Vaka bulunamadı")
        return case

    @app.get("/api/cases/{case_id}", response_model=Case)
    def case(case_id: str):
        return require_case(case_id)

    @app.post("/api/cases", response_model=Case, status_code=201)
    def import_case(case: Case):
        try:
            store.add_case(case)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return case

    @app.get("/api/cases/{case_id}/runs", response_model=list[Run])
    def case_runs(case_id: str):
        require_case(case_id)
        return store.runs(case_id)

    @app.post("/api/cases/{case_id}/runs", response_model=Run, status_code=202)
    def start(case_id: str, request: RunRequest, background: BackgroundTasks, who=Depends(actor)):
        case = require_case(case_id)
        if PERSONAS[who]["role"] not in ("analyst","researcher"):
            raise HTTPException(403,"Bu rol analiz başlatamaz")
        state = workflow.state(case)
        if state["pending_second_review"] or state["status"] in ("ANALYZING", "CLOSED", "MONITOR", "COMPLIANCE_REVIEW"):
            raise HTTPException(409, "Önce incelemeyi sonuçlandırın veya vakayı yeniden açın")
        if request.variant != "B0" and request.provider != "demo" and not all(settings.credentials(request.provider)):
            raise HTTPException(422, "Canlı LLM yapılandırılmadı; demo kullanabilir veya backend .env ayarlayabilirsiniz")
        try:
            run = orchestrator.create(case, request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        try:
            workflow.analysis_state(case,run,who,start=True)
        except ValueError as exc:
            run.status="FAILED";run.error=str(exc);run.completed_at=now();store.save(run)
            raise HTTPException(409,str(exc)) from exc
        def execute():
            result=orchestrator.execute(run.run_id)
            workflow.analysis_state(case,result,who)
        background.add_task(execute)
        return run

    @app.get("/api/runs/{run_id}", response_model=Run)
    def run(run_id: str):
        result = store.run(run_id)
        if result is None:
            raise HTTPException(404, "Çalıştırma bulunamadı")
        return result

    @app.get("/api/policies")
    def policy_list():
        return policies

    @app.get("/api/queues")
    def queues():
        result=[]
        for c in store.cases():
            state=workflow.state(c)
            runs=store.runs(c.case_id)
            latest=runs[0] if runs else None
            result.append({"case":c,"state":state,"latest_run":{
                "run_id":latest.run_id,"status":latest.status,"created_at":latest.created_at,
                "recommendation":latest.decision.recommendation if latest.decision else None} if latest else None})
        return result

    @app.get("/api/cases/{case_id}/workspace")
    def workspace(case_id: str):
        c=require_case(case_id)
        _,context,_=aggregate(c,store)
        return {**workflow.records(c),"case":c,"context":context}

    @app.post("/api/cases/{case_id}/decisions",status_code=201)
    def analyst_decision(case_id: str, payload: DecisionInput, who=Depends(actor)):
        return mutate(workflow.decide,require_case(case_id),payload,who)

    @app.post("/api/cases/{case_id}/reviews",status_code=201)
    def second_review(case_id: str,payload: ReviewInput,who=Depends(actor)):
        return mutate(workflow.review,require_case(case_id),payload,who)

    @app.post("/api/cases/{case_id}/reopen")
    def reopen(case_id: str,payload: ReopenInput,who=Depends(actor)):
        return mutate(workflow.reopen,require_case(case_id),payload,who)

    @app.get("/api/evaluation")
    def evaluation(who=Depends(actor)):
        if PERSONAS[who]["role"]!="researcher":
            raise HTTPException(403,"Bu ekran araştırmacı rolüne aittir")
        import json
        report_file=ROOT/"artifacts"/"experiments-v3-demo.json"
        report=json.loads(report_file.read_text(encoding="utf-8")) if report_file.exists() else None
        decisions=[];reviews=[];events=[]
        for c in store.cases():
            record=workflow.records(c)
            decisions+=record["decisions"];reviews+=record["reviews"];events+=record["events"]
        return {"dataset_id":"FinGuardSim-controlled", "amlsim_decision_quality":{"status":"awaiting_independent_annotation","accuracy":None},
                "protocol":report["protocol"] if report else None,"summary":report["summary"] if report else {},
                "human_metrics":{"decisions":len(decisions),"overrides":sum(d["override"] for d in decisions),
                                 "accepted":sum(not d["override"] for d in decisions),
                                 "returned_reviews":sum(r["result"]=="RETURN" for r in reviews),
                                 "reopened":sum(e["action"]=="CASE_REOPENED" for e in events),
                                 "information_collection_time":None,"human_report_writing_time":None}}

    @app.get("/api/research-rubric", response_class=PlainTextResponse)
    def research_rubric():
        return (ROOT / "docs" / "review-rubric-v2.md").read_text(encoding="utf-8")

    dist = ROOT / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
    return app


# uvicorn finguardsim.app:create_app --factory
