from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup

from app.models.investigation import (
    InvestigationRequest,
    ResultType,
    SearchCategory,
    SearchResult,
)
from app.services.logging.investigation_logger import InvestigationLogger
from app.services.search.base import BaseSearchModule
from app.services.search.name_utils import name_parts, profile_search_queries
from app.services.sessions.session_store import session_store


class AuthenticatedSocialModule(BaseSearchModule):
    """
    Søk med brukerens innloggede sesjon (cookies fra nettleser).

    Gir rikere resultater fra LinkedIn/Facebook når cookies er konfigurert.
    """

    name = "authenticated_social"
    description = "Innlogget søk på sosiale medier (krever cookies)"

    async def search(
        self,
        request: InvestigationRequest,
        logger: Optional[InvestigationLogger] = None,
        sessions=None,
    ) -> list[SearchResult]:
        merged = sessions or session_store.merge(request.sessions)
        results: list[SearchResult] = []

        if merged.linkedin:
            results.extend(
                await self._linkedin_search(request.full_name, merged.linkedin, logger)
            )
        else:
            results.append(
                SearchResult(
                    source="LinkedIn (innlogget)",
                    category=SearchCategory.SOCIAL_MEDIA,
                    result_type=ResultType.METADATA,
                    title="LinkedIn-cookies ikke konfigurert",
                    description=(
                        "Lim inn LinkedIn-cookies under «Sesjoner» for automatisk "
                        "personsøk med innlogget sesjon."
                    ),
                    confidence="low",
                )
            )

        return results

    async def _linkedin_search(
        self, name: str, cookie: str, logger: Optional[InvestigationLogger]
    ) -> list[SearchResult]:
        results: list[SearchResult] = []
        queries = profile_search_queries(name)
        search_term = queries[0] if queries else name
        encoded = quote_plus(search_term)
        first, last = name_parts(name)

        def _matches_profile(text: str) -> bool:
            text_l = text.lower()
            if first and last:
                return first.lower() in text_l and last.lower() in text_l
            return any(p.lower() in text_l for p in name.split() if len(p) > 2)

        async with httpx.AsyncClient(
            timeout=20.0,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                "Cookie": cookie,
                "Accept-Language": "nb-NO,nb;q=0.9",
            },
        ) as client:
            r = await client.get(
                f"https://www.linkedin.com/search/results/people/?keywords={encoded}",
            )
            if logger:
                logger.log_probe(
                    self.name, "linkedin_people",
                    status="ok" if r.status_code == 200 else "error",
                    http_status=r.status_code,
                    response_preview=r.text[:400],
                )

            if r.status_code != 200:
                results.append(
                    SearchResult(
                        source="LinkedIn (innlogget)",
                        category=SearchCategory.SOCIAL_MEDIA,
                        result_type=ResultType.ERROR,
                        title="LinkedIn-søk feilet",
                        description=f"HTTP {r.status_code} — cookies kan være utløpt",
                        confidence="low",
                    )
                )
                return results

            if "authwall" in str(r.url) or "login" in str(r.url):
                results.append(
                    SearchResult(
                        source="LinkedIn (innlogget)",
                        category=SearchCategory.SOCIAL_MEDIA,
                        result_type=ResultType.ERROR,
                        title="LinkedIn-sesjon utløpt",
                        description="Oppdater LinkedIn-cookies og prøv igjen",
                        confidence="low",
                    )
                )
                return results

            soup = BeautifulSoup(r.text, "html.parser")
            for link in soup.select("a[href*='/in/']"):
                href = link.get("href", "")
                text = link.get_text(strip=True)
                if not text or len(text) < 3:
                    continue
                if not _matches_profile(text):
                    continue
                url = href if href.startswith("http") else f"https://www.linkedin.com{href}"
                results.append(
                    SearchResult(
                        source="LinkedIn",
                        category=SearchCategory.SOCIAL_MEDIA,
                        result_type=ResultType.FINDING,
                        title=text[:100],
                        description=f"Personprofil funnet via innlogget søk etter «{search_term}»",
                        url=url,
                        query_used=search_term,
                        snippet=text,
                        confidence="high",
                    )
                )

        if not results:
            results.append(
                SearchResult(
                    source="LinkedIn (innlogget)",
                    category=SearchCategory.SOCIAL_MEDIA,
                    result_type=ResultType.METADATA,
                    title="Ingen LinkedIn-profiler funnet",
                    description=f"Ingen profiler matchet «{name}» med gjeldende sesjon",
                    query_used=name,
                    confidence="medium",
                )
            )

        return results[:15]
