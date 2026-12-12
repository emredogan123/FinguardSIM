from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import PlainTextResponse

from .adapters import load_cases
from .config import ROOT, Settings
from .models import AuditEvent, Case, Run, RunRequest
from .orchestrator import Orchestrator, now
from .retrieval import load_policies
from .store import Store


def create_app(settings: Settings | None = None):
    settings = settings or Settings.from_env()
    store = Store(settings.database_url)
    policies = load_policies(settings.data_dir / "policies.json")
    orchestrator = Orchestrator(store, settings, policies)

    @asynccontextmanager
    async def lifespan(app):
        for data in load_cases(settings.data_dir):
            store.add_case(Case.model_validate(data))
        # A local worker cannot resume an interrupted network call safely.
        for run in store.runs():
            if run.status == "RUNNING":
                run.status, run.error, run.completed_at = "FAILED", "Process interrupted; start a new run", now()
                run.decision = None
                run.audit.append(AuditEvent(timestamp=now(), step="interrupted", details={"error": run.error}))
                store.save(run)
        yield
        store.engine.dispose()

    app = FastAPI(title="FinGuardSim", version="0.1.0", lifespan=lifespan)
    app.state.store, app.state.orchestrator = store, orchestrator
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

    @app.get("/api/health")
    def health():
        return {"status": "ok", "research_prototype": True}

    @app.get("/api/config")
    def config():
        return {"providers": [{"id": "demo", "label": "Kontrollü demo (LLM yok)", "available": True, "reason": None},
                              {"id": "openai", "label": "OpenAI", "available": bool(settings.api_key and settings.model),
                               "reason": None if settings.api_key and settings.model else "Backend API anahtarı ve model yapılandırılmadı"}],
                "default_provider": settings.default_provider, "model": settings.model or None}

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
    def start(case_id: str, request: RunRequest, background: BackgroundTasks):
        case = require_case(case_id)
        if request.variant != "B0" and request.provider == "openai" and not (settings.api_key and settings.model):
            raise HTTPException(422, "Canlı LLM yapılandırılmadı; demo kullanabilir veya backend .env ayarlayabilirsiniz")
        try:
            run = orchestrator.create(case, request)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        background.add_task(orchestrator.execute, run.run_id)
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

    @app.get("/api/research-rubric", response_class=PlainTextResponse)
    def research_rubric():
        return (ROOT / "docs" / "review-rubric.md").read_text(encoding="utf-8")

    dist = ROOT / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")
    return app


# uvicorn finguardsim.app:create_app --factory
