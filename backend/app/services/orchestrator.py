import asyncio
import inspect
import time
import uuid
from datetime import datetime, timezone

from app.models.investigation import (
    InvestigationRequest,
    InvestigationResponse,
    ResultType,
    SearchCategory,
    SearchResult,
)
from app.services.logging.investigation_logger import InvestigationLogger
from app.services.search.api.google_cse import GoogleCSEModule
from app.services.search.api.hibp import HIBPModule
from app.services.search.email.account_probe import EmailAccountProbeModule
from app.services.search.email.analysis import EmailAnalysisModule
from app.services.search.nordic.brreg import BrregModule
from app.services.search.nordic.directories import NordicDirectorySearch
from app.services.search.nordic.lovdata import LovdataModule
from app.services.search.nordic.marketplaces import NordicMarketplaceSearch
from app.services.search.nordic.proff import ProffModule
from app.services.search.phone.analysis import PhoneAnalysisModule
from app.services.search.social.authenticated import AuthenticatedSocialModule
from app.services.search.social.media import SocialMediaSearch
from app.services.search.social.socint_collection import SocintCollectionModule
from app.services.search.media.image_search import ImageSearchModule
from app.services.search.media.video_search import VideoSearchModule
from app.services.search.contact.discovery import ContactDiscoveryModule
from app.services.search.username.maigret_probe import MaigretProbeModule
from app.services.search.web.google_dorks import WebSearchModule
from app.services.media.metadata import MediaFile, save_uploads
from app.services.sessions.session_store import session_store


class InvestigationOrchestrator:
    """Kjører alle søkemoduler parallelt med logging og funn-ekstraksjon."""

    MODULES = [
        MaigretProbeModule(),
        EmailAccountProbeModule(),
        BrregModule(),
        ProffModule(),
        LovdataModule(),
        ImageSearchModule(),
        VideoSearchModule(),
        AuthenticatedSocialModule(),
        HIBPModule(),
        GoogleCSEModule(),
        PhoneAnalysisModule(),
        EmailAnalysisModule(),
        NordicMarketplaceSearch(),
        NordicDirectorySearch(),
        SocialMediaSearch(),
        SocintCollectionModule(),
        ContactDiscoveryModule(),
        WebSearchModule(),
    ]

    async def run(
        self,
        request: InvestigationRequest,
        media_files: list[MediaFile] | None = None,
    ) -> InvestigationResponse:
        investigation_id = str(uuid.uuid4())
        logger = InvestigationLogger(investigation_id)
        sessions = session_store.merge(request.sessions)
        uploads = media_files or []

        if uploads:
            save_uploads(investigation_id, uploads)
            logger.log_event(
                "media_uploaded",
                files=[{"name": f.filename, "type": f.content_type, "size": len(f.data)} for f in uploads],
            )

        logger.log_event(
            "investigation_start",
            subject={
                "full_name": request.full_name,
                "email": request.primary_email(),
                "emails": request.all_emails(),
                "phone": request.primary_phone(),
                "phones": request.all_phones(),
                "media_files": len(uploads),
                "has_sessions": bool(
                    sessions.linkedin or sessions.facebook or sessions.instagram
                ),
            },
        )

        async def run_module(module):
            start = time.monotonic()
            logger.log_module_start(module.name)
            try:
                sig = inspect.signature(module.search)
                kwargs = {}
                if "logger" in sig.parameters:
                    kwargs["logger"] = logger
                if "sessions" in sig.parameters:
                    kwargs["sessions"] = sessions
                if "media_files" in sig.parameters:
                    kwargs["media_files"] = uploads
                results = await module.search(request, **kwargs)
                duration = (time.monotonic() - start) * 1000
                logger.log_module_end(module.name, len(results), duration)
                return results
            except Exception as exc:
                logger.log_module_error(module.name, str(exc))
                return [
                    SearchResult(
                        source=module.name,
                        category=SearchCategory.WEB_SEARCH,
                        result_type=ResultType.ERROR,
                        title="Modulfeil",
                        description=str(exc),
                        confidence="low",
                    )
                ]

        module_results = await asyncio.gather(
            *[run_module(m) for m in self.MODULES]
        )

        all_results: list[SearchResult] = []
        for batch in module_results:
            all_results.extend(batch)

        findings = [r for r in all_results if r.result_type == ResultType.FINDING]
        summary = self._build_summary(all_results, findings)

        logger.log_event(
            "investigation_complete",
            total_results=len(all_results),
            findings=len(findings),
        )

        return InvestigationResponse(
            investigation_id=investigation_id,
            timestamp=datetime.now(timezone.utc),
            subject={
                "full_name": request.full_name,
                "email": request.primary_email(),
                "emails": request.all_emails(),
                "phone": request.primary_phone(),
                "phones": request.all_phones(),
                "notes": request.notes,
                "media_files": len(uploads),
            },
            results=all_results,
            findings=findings,
            summary=summary,
            consent_logged=True,
            log_file=logger.relative_path,
        )

    def _build_summary(
        self, results: list[SearchResult], findings: list[SearchResult]
    ) -> dict:
        by_category: dict[str, int] = {}
        by_type: dict[str, int] = {}
        for r in results:
            by_category[r.category.value] = by_category.get(r.category.value, 0) + 1
            by_type[r.result_type.value] = by_type.get(r.result_type.value, 0) + 1

        return {
            "total_results": len(results),
            "findings_count": len(findings),
            "by_category": by_category,
            "by_result_type": by_type,
            "modules_run": len(self.MODULES),
            "has_api_results": any(
                r.result_type == ResultType.FINDING
                and r.source not in ("Maigret", "Sherlock (brukernavn)",)
                for r in results
            ),
        }

    def list_modules(self) -> list[dict]:
        return [{"name": m.name, "description": m.description} for m in self.MODULES]
