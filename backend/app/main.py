import json
from typing import Any, Optional

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.config import settings
from app.jobs.investigation_jobs import job_store
from app.jobs.worker import run_investigation_job
from app.middleware.firebase_auth import get_current_user
from app.models.investigation import InvestigationRequest, InvestigationResponse, SessionCookies
from app.models.maigret_options import MaigretOptions
from app.services.media.metadata import MediaFile
from app.services.orchestrator import InvestigationOrchestrator
from app.services.reporting.pdf_report import build_investigation_pdf
from app.services.sessions.session_store import session_store

app = FastAPI(
    title="Nordic OSINT",
    description="Bakgrunnssjekk-verktøy for jobbsøkere med samtykke — fokus på nordiske tjenester",
    version="0.4.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = InvestigationOrchestrator()
MAX_BYTES = settings.max_upload_size_mb * 1024 * 1024


def _owner_uid(user: dict[str, Any] | None) -> str:
    if user and user.get("uid"):
        return str(user["uid"])
    return "local"


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "nordic-osint",
        "firebase_auth": settings.require_firebase_auth,
        "project": settings.firebase_project_id or None,
    }


@app.get("/api/modules")
async def list_modules():
    return {"modules": orchestrator.list_modules()}


@app.get("/api/sessions")
async def get_sessions():
    sessions = session_store.load()
    return {
        "linkedin": bool(sessions.linkedin),
        "facebook": bool(sessions.facebook),
        "instagram": bool(sessions.instagram),
    }


@app.put("/api/sessions")
async def save_sessions(sessions: SessionCookies):
    session_store.save(sessions)
    return {"saved": True}


@app.post("/api/investigate", response_model=InvestigationResponse)
async def investigate(
    request: InvestigationRequest,
    user: dict[str, Any] | None = Depends(get_current_user),
):
    if not request.consent_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Skriftlig samtykke fra kandidaten er påkrevd før undersøkelse",
        )
    _ = _owner_uid(user)
    return await orchestrator.run(request)


@app.post("/api/investigate/report")
async def generate_investigation_report(
    response: InvestigationResponse,
    user: dict[str, Any] | None = Depends(get_current_user),
):
    """Generer profesjonell PDF-rapport fra fullført undersøkelse."""
    _ = _owner_uid(user)
    pdf_bytes = build_investigation_pdf(response)
    filename = f"nordic-osint-{response.investigation_id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/jobs/investigate")
async def investigate_async(
    request: InvestigationRequest,
    background_tasks: BackgroundTasks,
    user: dict[str, Any] | None = Depends(get_current_user),
):
    """Start undersøkelse i bakgrunnen — nyttig for Maigret og tunge prober i skyen."""
    if not request.consent_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Skriftlig samtykke fra kandidaten er påkrevd før undersøkelse",
        )

    owner = _owner_uid(user)
    job = await job_store.create(owner)
    background_tasks.add_task(run_investigation_job, job.job_id, request, owner)
    return {"job_id": job.job_id, "status": job.status}


@app.get("/api/jobs/{job_id}")
async def get_job_status(
    job_id: str,
    user: dict[str, Any] | None = Depends(get_current_user),
):
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Fant ikke jobben")

    owner = _owner_uid(user)
    if settings.require_firebase_auth and job.owner_uid != owner:
        raise HTTPException(status_code=403, detail="Ingen tilgang til denne jobben")

    return job.model_dump()


@app.post("/api/investigate/upload", response_model=InvestigationResponse)
async def investigate_with_media(
    full_name: str = Form(...),
    consent_confirmed: bool = Form(...),
    email: Optional[str] = Form(None),
    emails_json: Optional[str] = Form(None),
    phone: Optional[str] = Form(None),
    phones_json: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    sessions_json: Optional[str] = Form(None),
    maigret_json: Optional[str] = Form(None),
    files: list[UploadFile] = File(default=[]),
):
    if not consent_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Skriftlig samtykke fra kandidaten er påkrevd før undersøkelse",
        )

    sessions = None
    if sessions_json:
        sessions = SessionCookies(**json.loads(sessions_json))

    maigret_opts = None
    if maigret_json:
        maigret_opts = MaigretOptions(**json.loads(maigret_json))

    extra_emails = json.loads(emails_json) if emails_json else []
    extra_phones = json.loads(phones_json) if phones_json else []

    request = InvestigationRequest(
        full_name=full_name,
        email=email or None,
        emails=extra_emails,
        phone=phone or None,
        phones=extra_phones,
        notes=notes or None,
        consent_confirmed=consent_confirmed,
        sessions=sessions,
        maigret=maigret_opts,
    )

    media_files: list[MediaFile] = []
    for upload in files:
        data = await upload.read()
        if len(data) > MAX_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Filen {upload.filename} er for stor (maks {settings.max_upload_size_mb} MB)",
            )
        media_files.append(
            MediaFile(
                filename=upload.filename or "unknown",
                content_type=upload.content_type or "application/octet-stream",
                data=data,
            )
        )

    return await orchestrator.run(request, media_files=media_files or None)
