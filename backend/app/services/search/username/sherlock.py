import asyncio
from typing import Optional

import httpx

from app.models.investigation import (
    InvestigationRequest,
    ResultType,
    SearchCategory,
    SearchResult,
)
from app.services.logging.investigation_logger import InvestigationLogger
from app.services.search.base import BaseSearchModule
from app.services.search.name_utils import username_candidates
from app.services.search.username.sites import USERNAME_SITES, UsernameSite
from app.config import settings


class UsernameProbeModule(BaseSearchModule):
    """
    Sherlock-inspirert brukernavn-sjekk.

    Tester om e-postens lokale del, navnevarianter eller telefon finnes
    som offentlig brukernavn/profil på utvalgte nettsteder.
    """

    name = "username_probe"
    description = (
        "Sherlock-stil: sjekker om brukernavn/e-post/telefon finnes som "
        "offentlig profil (sosiale medier, nordisk, voksen)"
    )

    async def search(
        self,
        request: InvestigationRequest,
        logger: Optional[InvestigationLogger] = None,
    ) -> list[SearchResult]:
        candidates = username_candidates(
            request.full_name,
            str(request.email) if request.email else None,
            request.phone,
        )
        if not candidates:
            return []

        results: list[SearchResult] = []
        hits: list[tuple[UsernameSite, str, str]] = []

        semaphore = asyncio.Semaphore(settings.username_probe_concurrency)
        timeout = httpx.Timeout(settings.account_probe_timeout)

        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; NordicOSINT/1.0)"},
        ) as client:

            async def check_site(site: UsernameSite, username: str):
                async with semaphore:
                    url = site.url.format(username)
                    try:
                        r = await client.get(url)
                        found = self._interpret_response(site, r)
                        status = "found" if found else "not_found"
                        if logger:
                            logger.log_probe(
                                self.name,
                                site.name,
                                status=status,
                                http_status=r.status_code,
                                response_preview=r.text[:200],
                                extra={"username": username, "url": url},
                            )
                        if found:
                            hits.append((site, username, url))
                    except Exception as exc:
                        if logger:
                            logger.log_probe(
                                self.name,
                                site.name,
                                status="error",
                                error=str(exc),
                                extra={"username": username},
                            )

            tasks = [
                check_site(site, username)
                for site in USERNAME_SITES
                for username in candidates
            ]
            await asyncio.gather(*tasks)

        by_group: dict[str, list] = {"social": [], "nordic": [], "adult": []}
        for site, username, url in hits:
            by_group[site.group].append((site, username, url))

        results.append(
            SearchResult(
                source="Sherlock (brukernavn)",
                category=SearchCategory.USERNAME_PROBE,
                result_type=ResultType.PROBE_SUMMARY,
                title=f"Brukernavn-sjekk — {len(hits)} profiler funnet",
                description=(
                    f"Testet {len(candidates)} brukernavn mot {len(USERNAME_SITES)} "
                    f"nettsteder. Sosial: {len(by_group['social'])}, "
                    f"Nordisk: {len(by_group['nordic'])}, "
                    f"Voksen: {len(by_group['adult'])}."
                ),
                query_used=", ".join(candidates),
                data={
                    "candidates": candidates,
                    "sites_checked": len(USERNAME_SITES),
                    "hits_by_group": {k: len(v) for k, v in by_group.items()},
                },
                confidence="high" if hits else "medium",
            )
        )

        group_labels = {
            "social": "Sosiale medier",
            "nordic": "Nordiske tjenester",
            "adult": "Vokseninnhold",
        }
        for group, items in by_group.items():
            for site, username, url in items:
                results.append(
                    SearchResult(
                        source=site.name,
                        category=SearchCategory.USERNAME_PROBE,
                        result_type=ResultType.FINDING,
                        title=f"Profil funnet: {site.name}",
                        description=(
                            f"Brukernavn «{username}» har offentlig profil på "
                            f"{site.name} ({group_labels[group]})"
                        ),
                        url=url,
                        query_used=username,
                        data={"site_group": group, "domain": site.domain},
                        confidence="high",
                    )
                )

        return results

    def _interpret_response(self, site: UsernameSite, response: httpx.Response) -> bool:
        if response.status_code in site.not_found_status:
            return False
        if response.status_code >= 400:
            return False
        text = response.text.lower()
        for marker in site.not_found_text:
            if marker.lower() in text:
                return False
        return response.status_code == 200
