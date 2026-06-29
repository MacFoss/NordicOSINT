import re
from typing import Optional
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.models.investigation import (
    InvestigationRequest,
    ResultType,
    SearchCategory,
    SearchResult,
)
from app.services.logging.investigation_logger import InvestigationLogger
from app.services.search.base import BaseSearchModule


class ProffModule(BaseSearchModule):
    """Automatisk søk på Proff.no etter person og roller."""

    name = "proff"
    description = "Søk i Proff.no etter person, roller og bedrifter"

    async def search(
        self,
        request: InvestigationRequest,
        logger: Optional[InvestigationLogger] = None,
    ) -> list[SearchResult]:
        name = request.full_name
        results: list[SearchResult] = []
        encoded = quote_plus(name)
        results.append(
            SearchResult(
                source="Proff.no",
                category=SearchCategory.REGISTRY,
                result_type=ResultType.LINK,
                title="Rollesøk på Proff.no",
                description=f"Manuelt søk etter «{name}» i Proff rollesøk",
                url=f"https://www.proff.no/rollesøk?q={encoded}",
                query_used=name,
                confidence="high",
            )
        )

        if settings.proff_api_key:
            api_results = await self._search_api(name, logger)
            if api_results:
                results.extend(api_results)
                return results[:16]

        web_results = await self._search_web(name, logger)
        results.extend(web_results)

        if len(results) == 1:
            results.append(
                SearchResult(
                    source="Proff.no",
                    category=SearchCategory.REGISTRY,
                    result_type=ResultType.METADATA,
                    title="Ingen automatiske treff på Proff.no",
                    description=f"Bruk rollesøk-lenken for manuell gjennomgang av «{name}»",
                    url=f"https://www.proff.no/rollesøk?q={encoded}",
                    query_used=name,
                    confidence="medium",
                )
            )
        return results

    async def _search_api(
        self, name: str, logger: Optional[InvestigationLogger]
    ) -> list[SearchResult]:
        results: list[SearchResult] = []
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(
                "https://api.proff.no/api/persons/search/NO",
                params={"name": name},
                headers={"Authorization": f"Token {settings.proff_api_key}"},
            )
            if logger:
                logger.log_probe(
                    self.name, "api_search",
                    status="ok" if r.status_code == 200 else "error",
                    http_status=r.status_code,
                    response_preview=r.text[:300],
                )
            if r.status_code != 200:
                return []
            for person in r.json().get("persons", r.json() if isinstance(r.json(), list) else []):
                if isinstance(person, dict):
                    results.append(self._person_to_result(person, name))
        return results

    async def _search_web(
        self, name: str, logger: Optional[InvestigationLogger]
    ) -> list[SearchResult]:
        results: list[SearchResult] = []
        encoded = quote_plus(name)

        async with httpx.AsyncClient(
            timeout=15.0,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; NordicOSINT/1.0)",
                "Accept-Language": "nb-NO,nb;q=0.9",
            },
        ) as client:
            for path, label in [
                (f"https://www.proff.no/rollesøk?q={encoded}", "rollesøk"),
                (f"https://www.proff.no/roller?q={encoded}", "roller"),
            ]:
                try:
                    r = await client.get(path)
                    if logger:
                        logger.log_probe(
                            self.name, label,
                            status="ok",
                            http_status=r.status_code,
                            response_preview=r.text[:300],
                        )
                    if r.status_code != 200:
                        continue
                    parsed = self._parse_proff_html(r.text, name)
                    results.extend(parsed)
                except Exception as exc:
                    if logger:
                        logger.log_probe(self.name, label, status="error", error=str(exc))

        seen: set[str] = set()
        unique: list[SearchResult] = []
        for r in results:
            key = r.title + (r.url or "")
            if key not in seen:
                seen.add(key)
                unique.append(r)
        return unique[:15]

    def _parse_proff_html(self, html: str, query: str) -> list[SearchResult]:
        soup = BeautifulSoup(html, "html.parser")
        results: list[SearchResult] = []

        for link in soup.select("a[href*='/roller/'], a[href*='/person/'], a[href*='/selskap/']"):
            href = link.get("href", "")
            text = link.get_text(strip=True)
            if not text or len(text) < 3:
                continue
            if not any(part.lower() in text.lower() for part in query.split() if len(part) > 2):
                continue
            url = href if href.startswith("http") else f"https://www.proff.no{href}"
            results.append(
                SearchResult(
                    source="Proff.no",
                    category=SearchCategory.REGISTRY,
                    result_type=ResultType.FINDING,
                    title=text[:120],
                    description=f"Treff på Proff.no for «{query}»",
                    url=url,
                    query_used=query,
                    snippet=text[:200],
                    confidence="medium",
                )
            )

        for card in soup.select("[data-testid], .search-result, .SearchResult"):
            text = card.get_text(" ", strip=True)
            if len(text) < 10:
                continue
            if not any(part.lower() in text.lower() for part in query.split() if len(part) > 2):
                continue
            link = card.find("a", href=True)
            url = None
            if link:
                href = link["href"]
                url = href if href.startswith("http") else f"https://www.proff.no{href}"
            results.append(
                SearchResult(
                    source="Proff.no",
                    category=SearchCategory.REGISTRY,
                    result_type=ResultType.FINDING,
                    title=text[:80],
                    description=f"Treff på Proff.no",
                    url=url,
                    snippet=text[:300],
                    query_used=query,
                    confidence="medium",
                )
            )

        return results

    def _person_to_result(self, person: dict, query: str) -> SearchResult:
        name = person.get("name", person.get("navn", "Ukjent"))
        person_id = person.get("id", person.get("personId", ""))
        roles = person.get("roles", person.get("roller", []))
        role_text = ", ".join(
            r.get("title", r.get("rolle", "")) for r in roles[:5] if isinstance(r, dict)
        )
        return SearchResult(
            source="Proff.no (API)",
            category=SearchCategory.REGISTRY,
            result_type=ResultType.FINDING,
            title=name,
            description=f"Roller: {role_text}" if role_text else "Person funnet via Proff API",
            url=f"https://www.proff.no/roller/person/{person_id}" if person_id else None,
            query_used=query,
            data=person,
            confidence="high",
        )
