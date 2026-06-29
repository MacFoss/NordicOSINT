"""Kjører undersøkelser i bakgrunnen (Cloud Run / lokal)."""

from __future__ import annotations

import logging

from app.jobs.investigation_jobs import JobStatus, job_store
from app.models.investigation import InvestigationRequest
from app.services.orchestrator import InvestigationOrchestrator

logger = logging.getLogger(__name__)
orchestrator = InvestigationOrchestrator()


async def run_investigation_job(job_id: str, request: InvestigationRequest, owner_uid: str) -> None:
    job = await job_store.get(job_id)
    if not job:
        return

    job.status = JobStatus.running
    await job_store.update(job)

    try:
        response = await orchestrator.run(request)
        job.status = JobStatus.completed
        job.investigation_id = response.investigation_id
        job.result_summary = {
            "total_results": response.summary.get("total_results", 0),
            "findings_count": response.summary.get("findings_count", 0),
            "modules_run": response.summary.get("modules_run", 0),
        }
        job.full_result = response.model_dump(mode="json")
        await job_store.update(job)
        logger.info("Jobb %s fullført (%s treff)", job_id, response.summary.findings_count)
    except Exception as exc:
        logger.exception("Jobb %s feilet", job_id)
        job.status = JobStatus.failed
        job.error = str(exc)
        await job_store.update(job)
