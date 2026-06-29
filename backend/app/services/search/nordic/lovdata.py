import re
from typing import Optional
from app.services.search.url_utils import phrase_delimit, phrase_search_url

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


class LovdataModule(BaseSearchModule):
    """Søk i Lovdata etter rettsavgjørelser som nevner navnet."""

    name = "lovdata"
    description = "Søk i Lovdata rettsavgjørelser etter personnavn"

    SEARCH_URL = "https://lovdata.no/sok/"

    async def search(
        self,
        request: InvestigationRequest,
        logger: Optional[InvestigationLogger] = None,
    ) -> list[SearchResult]:
        name = request.full_name
        results: list[SearchResult] = []
        link_url = phrase_search_url(self.SEARCH_URL, name)
        results.append(
            SearchResult(
                source="Lovdata",
                category=SearchCategory.LEGAL,
                result_type=ResultType.LINK,
                title="Søk i Lovdata",
                description=f"Manuelt søk etter «{name}» i Lovdata",
                url=link_url,
                query_used=name,
                confidence="high",
            )
        )

        async with httpx.AsyncClient(
            timeout=20.0,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; NordicOSINT/1.0)",
                "Accept-Language": "nb-NO,nb;q=0.9",
            },
        ) as client:
            r = await client.get(
                self.SEARCH_URL,
                params={"q": phrase_delimit(name)},
            )
            if logger:
                logger.log_probe(
                    self.name, "sok",
                    status="ok" if r.status_code == 200 else "error",
                    http_status=r.status_code,
                    response_preview=r.text[:400],
                )

            if r.status_code == 200:
                results.extend(self._parse_results(r.text, name))

            if not results:
                r2 = await client.get(
                    "https://lovdata.no/register/avgjørelser",
                    params={"q": name},
                )
                if logger:
                    logger.log_probe(
                        self.name, "register",
                        status="ok" if r2.status_code == 200 else "error",
                        http_status=r2.status_code,
                    )
                if r2.status_code == 200:
                    results.extend(self._parse_results(r2.text, name))

        if len(results) == 1:
            results.append(
                SearchResult(
                    source="Lovdata",
                    category=SearchCategory.LEGAL,
                    result_type=ResultType.METADATA,
                    title="Ingen automatiske treff i Lovdata",
                    description=f"Bruk Lovdata-lenken for manuell gjennomgang av «{name}»",
                    url=link_url,
                    query_used=name,
                    confidence="medium",
                )
            )

        return results[:21]

    def _parse_results(self, html: str, query: str) -> list[SearchResult]:
        soup = BeautifulSoup(html, "html.parser")
        results: list[SearchResult] = []
        query_parts = [p.lower() for p in query.split() if len(p) > 2]

        for link in soup.select("a[href*='/dokument/'], a[href*='avgjørelse'], a[href*='avgjoerelse']"):
            href = link.get("href", "")
            title = link.get_text(strip=True)
            if not title or len(title) < 5:
                continue
            title_lower = title.lower()
            if query_parts and not any(p in title_lower for p in query_parts):
                parent_text = link.parent.get_text(" ", strip=True).lower() if link.parent else ""
                if not any(p in parent_text for p in query_parts):
                    continue

            url = href if href.startswith("http") else f"https://lovdata.no{href}"
            snippet_el = link.find_parent(["article", "li", "div"])
            snippet = snippet_el.get_text(" ", strip=True)[:400] if snippet_el else title

            results.append(
                SearchResult(
                    source="Lovdata",
                    category=SearchCategory.LEGAL,
                    result_type=ResultType.FINDING,
                    title=title[:150],
                    description=f"Rettsavgjørelse med mulig treff på «{query}»",
                    url=url,
                    snippet=snippet,
                    query_used=query,
                    confidence="medium",
                )
            )

        for heading in soup.select("h2, h3, h4, .result-title, .search-result-title"):
            text = heading.get_text(strip=True)
            if len(text) < 8:
                continue
            if query_parts and not any(p in text.lower() for p in query_parts):
                continue
            link = heading.find("a", href=True) or heading.find_parent("a", href=True)
            url = None
            if link:
                href = link["href"]
                url = href if href.startswith("http") else f"https://lovdata.no{href}"
            results.append(
                SearchResult(
                    source="Lovdata",
                    category=SearchCategory.LEGAL,
                    result_type=ResultType.FINDING,
                    title=text[:150],
                    description="Mulig rettskilde-treff",
                    url=url,
                    snippet=text,
                    query_used=query,
                    confidence="medium",
                )
            )

        seen: set[str] = set()
        unique: list[SearchResult] = []
        for r in results:
            if r.title not in seen:
                seen.add(r.title)
                unique.append(r)
        return unique
