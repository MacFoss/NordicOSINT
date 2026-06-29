from urllib.parse import quote_plus

from app.models.investigation import InvestigationRequest, SearchCategory, SearchResult
from app.services.search.base import BaseSearchModule
from app.services.search.name_utils import profile_search_queries


class NordicDirectorySearch(BaseSearchModule):
    """Nordiske opplysningstjenester og telefonkataloger."""

    name = "nordic_directories"
    description = "1881, Eniro, Krak, Hitta og andre nordiske kataloger"

    DIRECTORIES = [
        {
            "source": "1881.no",
            "country": "NO",
            "url_template": "https://www.1881.no/?query={query}",
        },
        {
            "source": "Gulesider.no",
            "country": "NO",
            "url_template": "https://www.gulesider.no/{query}/personer",
        },
        {
            "source": "Eniro.se",
            "country": "SE",
            "url_template": "https://www.eniro.se/{query}/personer",
        },
        {
            "source": "Hitta.se",
            "country": "SE",
            "url_template": "https://www.hitta.se/sök?vad={query}",
        },
        {
            "source": "Krak.dk",
            "country": "DK",
            "url_template": "https://www.krak.dk/{query}/personer",
        },
        {
            "source": "118.dk",
            "country": "DK",
            "url_template": "https://www.118.dk/search/person?query={query}",
        },
        {
            "source": "Finder.fi",
            "country": "FI",
            "url_template": "https://www.finder.fi/search?what={query}",
        },
    ]

    async def search(self, request: InvestigationRequest) -> list[SearchResult]:
        results: list[SearchResult] = []
        queries = self._build_queries(request)

        for query in queries:
            encoded = quote_plus(query)
            slug = query.replace(" ", "+")
            for directory in self.DIRECTORIES:
                url = directory["url_template"].format(query=encoded if "?" in directory["url_template"] else slug)
                results.append(
                    SearchResult(
                        source=directory["source"],
                        category=SearchCategory.DIRECTORY,
                        title=f"Oppslag i {directory['source']}",
                        description=f"Søk etter «{query}» i {directory['source']} ({directory['country']})",
                        url=url,
                        query_used=query,
                        confidence="high" if query == request.full_name else "medium",
                    )
                )

        return results

    def _build_queries(self, request: InvestigationRequest) -> list[str]:
        queries = profile_search_queries(request.full_name)
        for phone in request.all_phones():
            queries.append(phone)
        for email in request.all_emails():
            queries.append(email)
        return list(dict.fromkeys(queries))
