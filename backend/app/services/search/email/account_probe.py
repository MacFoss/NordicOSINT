import asyncio
from typing import Optional

import httpx

from app.config import settings
from app.models.investigation import (
    InvestigationRequest,
    ResultType,
    SearchCategory,
    SearchResult,
)
from app.services.logging.investigation_logger import InvestigationLogger
from app.services.search.base import BaseSearchModule
from app.services.search.email.probes import ALL_PROBES
from app.services.search.email.probes.base import ProbeStatus


class EmailAccountProbeModule(BaseSearchModule):
    """
    Sherlock/holehe-inspirert e-postkontosjekk.

    Kjører parallell registrerings-/innloggingsvalidering mot utvalgte
    tjenester for å avdekke om e-postadressen er i bruk — uten å sende
    varsler til målpersonen (ingen passord-reset).
    """

    name = "email_account_probe"
    description = (
        "Automatisk kontosjekk på tvers av sosiale medier, markedsplasser "
        "og tjenester (Sherlock/holehe-inspirert)"
    )

    async def search(
        self,
        request: InvestigationRequest,
        logger: Optional[InvestigationLogger] = None,
    ) -> list[SearchResult]:
        emails = request.all_emails()
        if not emails:
            return [
                SearchResult(
                    source="E-postkontosjekk",
                    category=SearchCategory.ACCOUNT_PROBE,
                    result_type=ResultType.METADATA,
                    title="E-post kreves",
                    description="Legg inn minst én e-postadresse for å kjøre kontosjekk",
                    confidence="low",
                )
            ]

        results: list[SearchResult] = []
        for email in emails:
            results.extend(await self._probe_email(email, logger))
        return results

    async def _probe_email(
        self,
        email: str,
        logger: Optional[InvestigationLogger] = None,
    ) -> list[SearchResult]:
        results: list[SearchResult] = []
        probe_results = await self._run_probes(email, logger)

        found = [(d, p) for d, p in probe_results if p.status == ProbeStatus.FOUND]
        not_found = [(d, p) for d, p in probe_results if p.status == ProbeStatus.NOT_FOUND]
        rate_limited = [(d, p) for d, p in probe_results if p.status == ProbeStatus.RATE_LIMITED]
        errors = [(d, p) for d, p in probe_results if p.status == ProbeStatus.ERROR]

        results.append(
            SearchResult(
                source="E-postkontosjekk",
                category=SearchCategory.ACCOUNT_PROBE,
                result_type=ResultType.PROBE_SUMMARY,
                title=f"Kontosjekk fullført — {len(found)} treff av {len(ALL_PROBES)} tjenester",
                description=(
                    f"Fant registrert konto på {len(found)} tjeneste(r). "
                    f"{len(not_found)} uten treff, {len(rate_limited)} rate-begrenset, "
                    f"{len(errors)} feilet. Se loggfil for detaljer."
                ),
                query_used=email,
                data={
                    "probes_run": len(ALL_PROBES),
                    "found": len(found),
                    "not_found": len(not_found),
                    "rate_limited": len(rate_limited),
                    "errors": len(errors),
                    "services_found": [p.service for _, p in found],
                },
                confidence="high",
            )
        )

        for probe_def, probe in found:
            results.append(self._probe_to_result(probe_def, probe, email, is_found=True))

        return results

    async def _run_probes(
        self, email: str, logger: Optional[InvestigationLogger]
    ) -> list[tuple]:
        semaphore = asyncio.Semaphore(settings.account_probe_concurrency)
        timeout = httpx.Timeout(settings.account_probe_timeout)

        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={"Accept-Language": "nb-NO,nb;q=0.9,en;q=0.8"},
        ) as client:

            async def run_one(probe_def):
                async with semaphore:
                    try:
                        result = await probe_def.checker(email, client)
                        if logger:
                            logger.log_probe(
                                self.name,
                                probe_def.name,
                                status=result.status.value,
                                extra={
                                    "domain": probe_def.domain,
                                    "method": result.method,
                                    **result.extra,
                                },
                            )
                        return (probe_def, result)
                    except Exception as exc:
                        if logger:
                            logger.log_probe(
                                self.name,
                                probe_def.name,
                                status="error",
                                error=str(exc),
                            )
                        from app.services.search.email.probes.base import (
                            ProbeResult,
                            ProbeStatus,
                        )

                        return (
                            probe_def,
                            ProbeResult(
                                service=probe_def.name,
                                domain=probe_def.domain,
                                status=ProbeStatus.ERROR,
                                method="unknown",
                                extra={"error": str(exc)},
                            ),
                        )

            return await asyncio.gather(*[run_one(p) for p in ALL_PROBES])

    def _probe_to_result(
        self,
        probe_def,
        probe,
        email: str,
        *,
        is_found: bool,
        note: Optional[str] = None,
    ) -> SearchResult:
        if is_found:
            title = f"Konto funnet på {probe.service}"
            description = f"E-postadressen er registrert på {probe.service} ({probe.domain})"
            confidence = "high"
            result_type = ResultType.FINDING
        else:
            title = f"{probe.service} — {note or 'ingen data'}"
            description = f"Kunne ikke bekrefte konto på {probe.service}"
            confidence = "low"
            result_type = ResultType.ERROR

        if probe.recovery_hint:
            description += f". Gjenopprettingshint: {probe.recovery_hint}"

        return SearchResult(
            source=probe.service,
            category=SearchCategory.ACCOUNT_PROBE,
            result_type=result_type,
            title=title,
            description=description,
            url=probe.profile_url,
            query_used=email,
            data={
                "status": probe.status.value,
                "method": probe.method,
                "domain": probe.domain,
                "probe_category": probe_def.category,
                "recovery_hint": probe.recovery_hint,
                "phone_hint": probe.phone_hint,
                **probe.extra,
            },
            confidence=confidence,
        )
