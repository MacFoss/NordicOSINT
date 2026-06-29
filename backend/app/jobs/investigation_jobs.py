"""Bakgrunnsjobber for undersøkelser — lagres i Firestore."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.config import settings


class JobStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class InvestigationJob(BaseModel):
    job_id: str
    owner_uid: str
    status: JobStatus = JobStatus.pending
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    error: str | None = None
    investigation_id: str | None = None
    result_summary: dict[str, Any] | None = None
    full_result: dict[str, Any] | None = None


class JobStore:
    def __init__(self) -> None:
        self._memory: dict[str, InvestigationJob] = {}
        self._firestore = None

    def _collection(self):
        if self._firestore is None and settings.firebase_project_id:
            try:
                from google.cloud import firestore

                self._firestore = firestore.Client(project=settings.firebase_project_id)
            except Exception:
                self._firestore = False
        return self._firestore if self._firestore is not False else None

    async def create(self, owner_uid: str) -> InvestigationJob:
        job = InvestigationJob(job_id=str(uuid4()), owner_uid=owner_uid)
        self._memory[job.job_id] = job
        db = self._collection()
        if db:
            await asyncio.to_thread(
                db.collection("investigation_jobs").document(job.job_id).set,
                job.model_dump(),
            )
        return job

    async def update(self, job: InvestigationJob) -> None:
        job.updated_at = datetime.now(timezone.utc).isoformat()
        self._memory[job.job_id] = job
        db = self._collection()
        if db:
            await asyncio.to_thread(
                db.collection("investigation_jobs").document(job.job_id).update,
                job.model_dump(),
            )

    async def get(self, job_id: str) -> InvestigationJob | None:
        if job_id in self._memory:
            return self._memory[job_id]
        db = self._collection()
        if not db:
            return None
        doc = await asyncio.to_thread(
            db.collection("investigation_jobs").document(job_id).get
        )
        if not doc.exists:
            return None
        job = InvestigationJob(**doc.to_dict())
        self._memory[job_id] = job
        return job


job_store = JobStore()
